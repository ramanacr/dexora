import pathlib, tempfile, unittest, zipfile, stat
from dexora import core

SMALI=''' .ignored
.class public final Lcom/dexora/fixture/MainActivity;
.super Landroid/app/Activity;
.method private static useLargeText()Z
    .registers 1
    .line 10
    const/4 v0, 0x0
    return v0
.end method
.method public other()Z
    .registers 1
    const/4 v0, 0x0
    return v0
.end method
'''.replace(' .ignored\n','')
class CoreTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=pathlib.Path(self.temp.name); self.smali=self.root/'smali/com/dexora/fixture/MainActivity.smali'; self.smali.parent.mkdir(parents=True); self.smali.write_text(SMALI)
        self.xml=self.root/'res/values/strings.xml'; self.xml.parent.mkdir(parents=True); self.xml.write_text('<resources><string name="app_name">Dexora Fixture</string><string name="other">Keep</string></resources>')
        self.man=self.root/'AndroidManifest.xml'; self.man.write_text('<manifest package="com.dexora.fixture"/>')
    def reject(self,s):
        with self.assertRaises(core.Rejected): core.change_method(s,0,1)
    def test_exact_patch(self): self.assertEqual(core.change_method(SMALI,0,1),SMALI.replace('const/4 v0, 0x0','const/4 v0, 0x1',1))
    def test_wrong_class(self): self.reject(SMALI.replace('fixture/MainActivity;','fixture/Other;'))
    def test_missing(self): self.reject(SMALI.replace('useLargeText','otherMethod'))
    def test_duplicate(self): self.reject(SMALI+SMALI)
    def test_wrong_constant(self): self.reject(SMALI.replace('0x0','0x1',1))
    def test_wrong_return(self): self.reject(SMALI.replace('return v0','return v1',1))
    def test_unexpected_instruction(self): self.reject(SMALI.replace('return v0','nop\n    return v0',1))
    def test_branch(self): self.reject(SMALI.replace('return v0',':label\n    return v0',1))
    def test_patch_and_verify(self):
        m=core.apply(self.root); core.verify(self.root,m,True); self.assertIn('Keep',self.xml.read_text())
    def test_roundtrip_preconditions(self):
        m=core.apply(self.root,apply_patch=False); core.verify(self.root,m,False); self.assertEqual(self.smali.read_text(),SMALI)
    def test_wrong_package(self):
        self.man.write_text('<manifest package="other"/>')
        with self.assertRaises(core.Rejected): core.apply(self.root)
    def test_permissions(self):
        self.man.write_text('<manifest package="com.dexora.fixture"><uses-permission/></manifest>')
        with self.assertRaises(core.Rejected): core.apply(self.root)
    def test_manifest_changed(self):
        m=core.apply(self.root); self.man.write_text('<manifest package="com.dexora.fixture"><application/></manifest>')
        with self.assertRaises(core.Rejected): core.verify(self.root,m,True)
    def test_resource_precondition_no_write(self):
        self.xml.write_text('<resources><string name="app_name">Other</string></resources>')
        with self.assertRaises(core.Rejected): core.apply(self.root)
        self.assertEqual(self.smali.read_text(),SMALI)
    def test_duplicate_resource(self):
        (self.xml.parent/'duplicate.xml').write_text(self.xml.read_text())
        with self.assertRaises(core.Rejected): core.apply(self.root)
    def test_snapshot_detects_unrelated_changes(self):
        old=core.content_snapshot(self.root); self.smali.write_text(SMALI.replace("other()Z","changed()Z")); self.assertNotEqual(old,core.content_snapshot(self.root))
    def test_snapshot_xml_format_independent(self):
        old=core.content_snapshot(self.root); self.xml.write_text(self.xml.read_text().replace("><",">\n<")); self.assertEqual(old,core.content_snapshot(self.root))
    def archive(self,extra=()):
        p=self.root/'fixture.zip'
        with zipfile.ZipFile(p,'w') as z:
            for name in ('AndroidManifest.xml','classes.dex','resources.arsc'): z.writestr(name,b'placeholder')
            for name in extra: z.writestr(name,b'placeholder')
        return p
    def test_inventory(self): self.assertEqual(core.inventory(self.archive())['entries'],3)
    def test_traversal(self):
        with self.assertRaises(core.Rejected): core.inventory(self.archive(['../escape']))
    def test_case_collision(self):
        with self.assertRaises(core.Rejected): core.inventory(self.archive(['CLASSES.DEX']))
    def test_multidex(self):
        with self.assertRaises(core.Rejected): core.inventory(self.archive(['classes2.dex']))
    def test_native(self):
        with self.assertRaises(core.Rejected): core.inventory(self.archive(['lib/x86/libx.so']))
    def test_symlink(self):
        i=zipfile.ZipInfo('link'); i.create_system=3; i.external_attr=(stat.S_IFLNK|0o777)<<16
        with self.assertRaises(core.Rejected): core.inventory(self.archive([i]))

if __name__=='__main__': unittest.main()
