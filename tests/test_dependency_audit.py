import importlib.util
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec = importlib.util.spec_from_file_location("apktool_audit", Path(__file__).resolve().parents[1] / "scripts/apktool-audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class DependencyAuditTests(unittest.TestCase):
    def test_archive_inventory_requires_verified_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            jar = Path(tmp) / "test.jar"
            with zipfile.ZipFile(jar, "w") as z:
                z.writestr("META-INF/LICENSE", "fixture")
                z.writestr("com/test/foo/Bar.class", b"fixture")
            with self.assertRaises(ValueError):
                audit.archive_inventory(jar)
            with patch.object(audit, "APKTOOL_SHA256", hashlib.sha256(jar.read_bytes()).hexdigest()):
                report = audit.archive_inventory(jar)
            self.assertEqual(report["notice_paths"], ["META-INF/LICENSE"])
            self.assertEqual(report["dependency_metadata"]["META-INF/LICENSE"], "fixture")
            self.assertEqual(report["entries"][0]["git_blob_sha1"], hashlib.sha1(b"blob 7\0fixture", usedforsecurity=False).hexdigest())
            self.assertEqual(report["class_namespaces"], {"com/test/foo": 1})

    def test_prebuilt_source_match_fails_closed(self):
        entries = [{"path": path, "git_blob_sha1": h} for path, h in audit.PREBUILT_GIT_BLOBS.items()]
        self.assertEqual(audit.verify_prebuilt_source({"entries": entries})["status"], "MATCH")
        with self.assertRaises(ValueError):
            audit.verify_prebuilt_source({"entries": entries[:-1]})

    def test_bom_requires_cli_and_complete_coordinates(self):
        with self.assertRaises(ValueError):
            audit.maven_components({"components": []})
        cli = {"group": "org.apktool", "name": "apktool-cli", "version": "2.12.1"}
        self.assertEqual(audit.maven_components({"components": [cli]})[0]["package"], "org.apktool:apktool-cli")
        with self.assertRaises(ValueError):
            audit.maven_components({"components": [cli, {"name": "missing-group"}]})

    def test_osv_rejects_incomplete_or_paginated_response(self):
        components = [{"package": "org.apktool:apktool-cli", "version": "2.12.1"}]
        for results in ([], [{"next_page_token": "more"}]):
            response = io.BytesIO(json.dumps({"results": results}).encode())
            with patch.object(audit.urllib.request, "urlopen", return_value=response):
                with self.assertRaises(ValueError):
                    audit.query_osv(components)
        response = io.BytesIO(b'{"results":[{}]}')
        with patch.object(audit.urllib.request, "urlopen", return_value=response):
            self.assertEqual(audit.query_osv(components)[0]["advisories"], [])


if __name__ == "__main__":
    unittest.main()
