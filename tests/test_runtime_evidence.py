import unittest
from dexora import core, pipeline

def xml(mode='DEFAULT',size='28.0',name='Dexora Fixture',package=core.PACKAGE):
    return f'<hierarchy><node text="{name}"/><node text="MODE: {mode}" package="{package}" content-desc="DEXORA_TEXT_SIZE_PX={size}"/><node text="UNCHANGED: READY"/></hierarchy>'

class RuntimeEvidenceTests(unittest.TestCase):
    def test_original_size(self):
        self.assertEqual(pipeline.verify_ui(xml(),False,320,1.0)['actual_px'],28)
    def test_patched_size(self):
        self.assertEqual(pipeline.verify_ui(xml('LARGE','48.0','Dexora Verified'),True,320,1.0)['actual_px'],48)
    def test_wrong_size(self):
        with self.assertRaises(core.Rejected): pipeline.verify_ui(xml(size='29.0'),False,320,1.0)
    def test_wrong_package(self):
        with self.assertRaises(core.Rejected): pipeline.verify_ui(xml(package='other'),False,320,1.0)
    def test_wrong_scale(self):
        with self.assertRaises(core.Rejected): pipeline.verify_ui(xml(),False,320,1.2)
    def test_wrong_label(self):
        with self.assertRaises(core.Rejected): pipeline.verify_ui(xml(name='Other'),False,320,1.0)
