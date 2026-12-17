"""Collect reviewable dependency evidence; never claim the shaded JAR equals the Maven graph."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import sys
import urllib.request
import zipfile

APKTOOL_SHA256 = "66cf4524a4a45a7f56567d08b2c9b6ec237bcdd78cee69fd4a59c8a0243aeafa"


# Git blob identities of upstream prebuilt files at v2.12.1; verified via tag contents API.
PREBUILT_GIT_BLOBS = {
    "prebuilt/android-framework.jar": "a18ac2103c9165cf3f45b174af5572780b7b5f88",
    "prebuilt/linux/aapt": "ef14966ac75a3dc05393583d010fc33a0b532e58",
    "prebuilt/linux/aapt2": "b8f1e663b045fa787ab3de2b398312b2dcd3ebc5",
    "prebuilt/linux/aapt2_64": "b1ff7b5e133242c92436cb766d297e3d2e10d4a0",
    "prebuilt/linux/aapt_64": "6129b00aa8b0c426800599b01815b4eb64f2d15c",
    "prebuilt/macosx/aapt2_64": "88af01dd30a0ed6167d82cdad8ce999f443954ad",
    "prebuilt/macosx/aapt_64": "77de7b24477da6b2c0e0ce250760ed99f063e476",
    "prebuilt/windows/aapt.exe": "c50197f4670cfcd9522211d8a48a0cfb5460340c",
    "prebuilt/windows/aapt2.exe": "d8152ee3a2f86cfd91e0eb7259cce2c07bf0d583",
    "prebuilt/windows/aapt2_64.exe": "dc1329816861d07172241f11914d76eba1abe958",
    "prebuilt/windows/aapt_64.exe": "3c9e54b7748a70917c46c6889fa87af27a671293",
}

def verify_prebuilt_source(inventory):
    found = {e["path"]: e["git_blob_sha1"] for e in inventory["entries"] if e["path"].startswith("prebuilt/")}
    if found != PREBUILT_GIT_BLOBS:
        raise ValueError("Released prebuilt assets differ from tagged upstream Git blobs")
    return {"status": "MATCH", "upstream_tag": "v2.12.1", "git_blobs": found}

# Version markers observed in the exact v2.12.1 prebuilt bytes. They identify statically linked
# components by self-reported version strings; they are not a complete static-link manifest.
NATIVE_MARKERS = {
    "expat": re.compile(rb"expat_(\d+\.\d+\.\d+)"),
    "libpng": re.compile(rb"libpng version (\d+\.\d+\.\d+)"),
    "zlib": re.compile(rb"deflate (\d+\.\d+\.\d+(?:\.\d+)?) Copyright"),
    "clang": re.compile(rb"clang version (\d+\.\d+\.\d+)"),
}
STATIC_RUNTIME_MARKERS = {
    "glibc_static": b"GLIBC_PRIVATE",
    "ubuntu_eglibc": b"launchpad.net/ubuntu/+source/eglibc",
    "mingw_w64": b"Mingw-w64 runtime failure",
}
AAPT1 = {"expat": ["2.5.0"], "libpng": ["1.6.39"], "zlib": ["1.2.13"]}
AAPT2 = {"expat": ["2.6.4"], "libpng": ["1.6.44"], "zlib": ["1.3.0.1"]}
LINUX = ["glibc_static", "ubuntu_eglibc"]
EXPECTED_NATIVE = {
    "prebuilt/linux/aapt": {**AAPT1, "clang": ["17.0.2"], "runtime": LINUX},
    "prebuilt/linux/aapt_64": {**AAPT1, "clang": ["17.0.2"], "runtime": LINUX},
    "prebuilt/linux/aapt2": {**AAPT2, "clang": ["20.0.0"], "runtime": LINUX},
    "prebuilt/linux/aapt2_64": {**AAPT2, "clang": ["20.0.0"], "runtime": LINUX},
    "prebuilt/macosx/aapt_64": {**AAPT1, "clang": [], "runtime": []},
    "prebuilt/macosx/aapt2_64": {**AAPT2, "clang": [], "runtime": []},
    "prebuilt/windows/aapt.exe": {**AAPT1, "clang": [], "runtime": ["mingw_w64"]},
    "prebuilt/windows/aapt_64.exe": {**AAPT1, "clang": [], "runtime": ["mingw_w64"]},
    "prebuilt/windows/aapt2.exe": {**AAPT2, "clang": [], "runtime": ["mingw_w64"]},
    "prebuilt/windows/aapt2_64.exe": {**AAPT2, "clang": [], "runtime": ["mingw_w64"]},
}


def native_fingerprint(data):
    found = {name: sorted({m.decode() for m in rx.findall(data)}) for name, rx in NATIVE_MARKERS.items()}
    found["runtime"] = [name for name, marker in STATIC_RUNTIME_MARKERS.items() if marker in data]
    return found


def native_fingerprints(jar):
    """Fingerprint embedded native tools by reading bytes only; never extracts or executes them."""
    with zipfile.ZipFile(jar) as archive:
        found = {name: native_fingerprint(archive.read(name)) for name in EXPECTED_NATIVE if name in archive.namelist()}
    if found != EXPECTED_NATIVE:
        drift = sorted(k for k in set(found) | set(EXPECTED_NATIVE) if found.get(k) != EXPECTED_NATIVE.get(k))
        raise ValueError(f"Embedded native component markers drifted: {drift}")
    return {"status": "MATCH", "method": "byte-string version markers; not a linker manifest", "assets": found}


def archive_inventory(jar):
    with jar.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != APKTOOL_SHA256:
        raise ValueError("Unexpected Apktool archive digest")
    with zipfile.ZipFile(jar) as archive:
        members = []
        namespaces = Counter()
        metadata = {}
        for name in sorted(archive.namelist()):
            if name.endswith("/"):
                continue
            data = archive.read(name)
            members.append({
                "path": name, "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "git_blob_sha1": hashlib.sha1(f"blob {len(data)}\0".encode() + data, usedforsecurity=False).hexdigest(),
            })
            leaf = name.rsplit("/", 1)[-1].upper()
            if leaf in ("POM.PROPERTIES", "POM.XML") or leaf.startswith(("LICENSE", "NOTICE", "COPYING", "DEPENDENCIES")):
                if len(data) > 512 * 1024:
                    raise ValueError(f"Oversized dependency metadata: {name}")
                metadata[name] = data.decode("utf-8", errors="replace")
            if name.endswith(".class"):
                namespaces["/".join(name.split("/")[:3])] += 1
        return {
            "sha256": digest, "entries": members,
            "class_namespaces": dict(sorted(namespaces.items())),
            "dependency_metadata": metadata,
            "notice_paths": [m["path"] for m in members if any(s in m["path"].upper() for s in ("LICENSE", "NOTICE", "COPYING", "DEPENDENCIES", "POM.PROPERTIES", "POM.XML"))],
            "embedded_binary_paths": [m["path"] for m in members if m["path"].startswith("prebuilt/") or m["path"].lower().endswith((".jar", ".so", ".dll", ".exe", ".dylib"))],
        }


def maven_components(bom):
    components = []
    for component in bom.get("components", []):
        if not all(component.get(k) for k in ("group", "name", "version")):
            raise ValueError("Incomplete component coordinates")
        components.append({
            "package": component["group"] + ":" + component["name"],
            "version": component["version"],
            "licenses": component.get("licenses", []),
            "purl": component.get("purl"),
        })
    if not any(c["package"] == "org.apktool:apktool-cli" and c["version"] == "2.12.1" for c in components):
        raise ValueError("Published CLI dependency missing from BOM")
    return components


def query_osv(components):
    queries = [
        {"package": {"ecosystem": "Maven", "name": c["package"]}, "version": c["version"]}
        for c in components
    ]
    request = urllib.request.Request(
        "https://api.osv.dev/v1/querybatch",
        data=json.dumps({"queries": queries}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        results = json.load(response)["results"]
    if len(results) != len(components) or any(r.get("next_page_token") for r in results):
        raise ValueError("Incomplete OSV response")
    return [{**c, "advisories": r.get("vulns", [])} for c, r in zip(components, results)]


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main():
    jar, bom, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    inventory = archive_inventory(jar)
    write_json(out / "archive-inventory.json", inventory)
    write_json(out / "prebuilt-source-match.json", verify_prebuilt_source(inventory))
    write_json(out / "native-fingerprints.json", native_fingerprints(jar))
    components = maven_components(json.loads(bom.read_text(encoding="utf-8")))
    write_json(out / "maven-components.json", components)
    write_json(out / "osv-results.json", query_osv(components))
    print("Evidence collected. Human/agent review must reconcile archive contents, licenses and advisory applicability.")


if __name__ == "__main__":
    main()
