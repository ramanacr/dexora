"""Preflight evidence tests. No Android tools or device required."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dexora import core, pipeline


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.out = self.root / 'output'
        self.args = ['--apktool-jar', str(self.root / 'missing.jar'), '--output', str(self.out)]

    def report(self):
        return json.loads((self.out / 'report.json').read_text())

    def test_missing_sdk_records_failure(self):
        with patch.dict('os.environ', {}, clear=True):
            with self.assertRaises(core.Rejected):
                pipeline.main(self.args)
        report = self.report()
        self.assertEqual(report['status'], 'FAILED_OR_INCOMPLETE')
        self.assertEqual(report['phase'], 'preflight')
        self.assertEqual(report['error'], 'Android SDK path required')
        self.assertEqual(report['runtime'], 'NOT_RUN')

    def test_missing_sdk_binary_records_failure(self):
        with self.assertRaises(FileNotFoundError):
            pipeline.main(self.args + ['--sdk', str(self.root / 'sdk')])
        self.assertEqual(self.report()['error_type'], 'FileNotFoundError')
        self.assertEqual(self.report()['stages'], {})

    def test_physical_device_is_rejected_before_tool_execution(self):
        with patch.object(pipeline, 'run') as run:
            with self.assertRaisesRegex(core.Rejected, 'dedicated emulator'):
                pipeline.main(self.args + ['--sdk', str(self.root / 'sdk'), '--emulator', 'physical-device'])
        run.assert_not_called()
        self.assertEqual(self.report()['phase'], 'preflight')

    def test_unverified_apktool_is_rejected_before_execution(self):
        sdk = self.root / 'sdk'
        for name in ('platforms/android-35/android.jar', 'build-tools/35.0.0/lib/d8.jar', 'build-tools/35.0.0/lib/apksigner.jar'):
            f = sdk / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b'fixture')
        (self.root / 'missing.jar').write_bytes(b'unverified')
        with patch.object(pipeline, 'binary', return_value=self.root / 'unused'), patch.object(pipeline, 'run') as run:
            with self.assertRaisesRegex(core.Rejected, 'Unverified Apktool'):
                pipeline.main(self.args + ['--sdk', str(sdk)])
        run.assert_not_called()
        self.assertEqual(self.report()['phase'], 'preflight')

    def test_existing_output_is_preserved(self):
        self.out.mkdir()
        previous = self.out / 'report.json'
        previous.write_text('previous evidence')
        with self.assertRaises(FileExistsError):
            pipeline.main(self.args)
        self.assertEqual(previous.read_text(), 'previous evidence')


if __name__ == '__main__':
    unittest.main()
