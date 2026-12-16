"""Collect reviewable dependency evidence; never claim the shaded JAR equals the Maven graph."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys
import urllib.request
import zipfile

APKTOOL_SHA256 = "66cf4524a4a45a7f56567d08b2c9b6ec237bcdd78cee69fd4a59c8a0243aeafa"


def archive_inventory(jar):
    with jar.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != APKTOOL_SHA256:
        raise ValueError("Unexpected Apktool archive digest")
    with zipfile.ZipFile(jar) as archive:
        members = []
        namespaces = Counter()
        for name in sorted(archive.namelist()):
            if name.endswith("/"):
                continue
            data = archive.read(name)
            members.append({"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            if name.endswith(".class"):
                namespaces["/".join(name.split("/")[:3])] += 1
        return {
            "sha256": digest, "entries": members,
            "class_namespaces": dict(sorted(namespaces.items())),
            "notice_paths": [m["path"] for m in members if any(s in m["path"].upper() for s in ("LICENSE", "NOTICE", "COPYING", "DEPENDENCIES", "POM.PROPERTIES", "POM.XML"))],
            "embedded_binary_paths": [m["path"] for m in members if "aapt" in m["path"].lower() or m["path"].lower().endswith((".jar", ".so", ".dll", ".exe", ".dylib"))],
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
    write_json(out / "archive-inventory.json", archive_inventory(jar))
    components = maven_components(json.loads(bom.read_text(encoding="utf-8")))
    write_json(out / "maven-components.json", components)
    write_json(out / "osv-results.json", query_osv(components))
    print("Evidence collected. Human/agent review must reconcile archive contents, licenses and advisory applicability.")


if __name__ == "__main__":
    main()
