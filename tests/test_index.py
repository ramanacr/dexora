"""P1 index tests against the synthetic decoded tree (and the real CI-captured tree when present)."""
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from dexora import index

DATA = Path(__file__).resolve().parent / 'data'
SYNTHETIC = DATA / 'synthetic-decoded'
REAL = DATA / 'fixture-decoded'
CLS = 'Lcom/dexora/fixture/MainActivity;'


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)

    def open(self, db):
        con = index.connect(db)
        self.addCleanup(con.close)
        return con

    def build(self, tree=SYNTHETIC, name='a.db'):
        db = self.tmp / name
        digest = index.build(tree, db)
        return db, digest

    def test_summary_and_manifest(self):
        db, _ = self.build()
        con = self.open(db)
        s = index.summary(con)
        self.assertEqual((s['package'], s['label'], s['min_sdk'], s['target_sdk'], s['version_code']),
                         ('com.dexora.fixture', 'Dexora Fixture', '23', '35', '1'))
        self.assertEqual(con.execute('SELECT name, kind, exported FROM components').fetchall(),
                         [('com.dexora.fixture.MainActivity', 'activity', 'true')])
        self.assertEqual(con.execute('SELECT * FROM permissions').fetchall(), [])
        self.assertIn(('com.dexora.fixture.MainActivity', 'action', 'android.intent.action.MAIN'),
                      con.execute('SELECT * FROM intent_filters').fetchall())

    def test_methods_shapes_and_refs(self):
        db, _ = self.build()
        con = self.open(db)
        self.assertEqual(index.methods_by_shape(con, 'Z', 'const/4 0x0|return'), [(CLS, 'useLargeText()Z')])
        self.assertEqual(index.callers(con, CLS + '->useLargeText()Z'), [(CLS, 'onCreate(Landroid/os/Bundle;)V')])
        self.assertEqual(index.string_usages(con, 'MODE: LARGE'), [(CLS, 'onCreate(Landroid/os/Bundle;)V')])
        # Strings containing '#' are not truncated as comments; annotation payloads are not code.
        self.assertEqual(len(index.string_usages(con, 'MODE: DEFAULT # not a comment')), 1)
        self.assertEqual(index.string_usages(con, 'MODE: IGNORED'), [])
        usage = index.resource_usages(con, 'string', 'app_name')
        self.assertEqual(usage['code'], [(CLS, 'onCreate(Landroid/os/Bundle;)V')])
        self.assertEqual(usage['xml'], [('AndroidManifest.xml', 'application', 'android:label')])
        self.assertEqual(con.execute("SELECT id, value FROM resources WHERE name='app_name'").fetchone(), (0x7f010000, 'Dexora Fixture'))
        ops = [r[0] for r in con.execute("""SELECT opcode FROM instructions i JOIN methods m ON m.id=i.method_id
                                            WHERE m.name='onCreate' ORDER BY idx""")]
        self.assertNotIn('.annotation', ops)
        self.assertEqual(ops[0], 'invoke-super')
        self.assertEqual(ops[-1], 'return-void')

    def test_deterministic_digest_and_no_overwrite(self):
        db1, d1 = self.build(name='1.db')
        db2, d2 = self.build(name='2.db')
        self.assertEqual(d1, d2)
        self.assertEqual(index.digest(db1), d1)
        with self.assertRaises(index.IndexError_):
            index.build(SYNTHETIC, db1)

    def test_content_change_changes_digest(self):
        tree = self.tmp / 'tree'
        shutil.copytree(SYNTHETIC, tree)
        _, before = self.build(tree, 'b.db')
        p = tree / 'res/values/strings.xml'
        p.write_text(p.read_text().replace('Dexora Fixture', 'Dexora Verified'))
        db, after = self.build(tree, 'c.db')
        self.assertNotEqual(before, after)
        self.assertEqual(index.summary(self.open(db))['label'], 'Dexora Verified')

    def test_apk_file_name_does_not_change_digest(self):
        tree = self.tmp / 'renamed'
        shutil.copytree(SYNTHETIC, tree)
        y = tree / 'apktool.yml'
        y.write_text(y.read_text().replace('apkFileName: original.apk', 'apkFileName: roundtrip.apk'))
        self.assertEqual(self.build(tree, 'r.db')[1], self.build(SYNTHETIC, 's.db')[1])

    def test_read_only_connection(self):
        db, _ = self.build()
        con = self.open(db)
        with self.assertRaises(sqlite3.OperationalError):
            con.execute('DELETE FROM methods')

    def test_rejects_unsafe_or_malformed_input(self):
        cases = {
            'dtd': ('res/values/strings.xml', '<?xml version="1.0"?><!DOCTYPE r [<!ENTITY x "y">]><resources/>'),
            'malformed': ('res/values/strings.xml', '<resources><string name="a">'),
            'two-classes': ('smali/com/dexora/fixture/MainActivity.smali', '.class LA;\n.class LB;\n'),
            'unterminated': ('smali/com/dexora/fixture/MainActivity.smali', '.class LA;\n.method a()V\n'),
            'duplicate-resource': ('res/values/dupe.xml', '<resources><string name="app_name">x</string></resources>'),
        }
        for name, (rel, text) in cases.items():
            with self.subTest(name):
                tree = self.tmp / name
                shutil.copytree(SYNTHETIC, tree)
                (tree / rel).write_text(text)
                with self.assertRaises(index.IndexError_):
                    index.build(tree, self.tmp / f'{name}.db')
                self.assertFalse((self.tmp / f'{name}.db').exists())

    def test_rejects_symlink(self):
        tree = self.tmp / 'link'
        shutil.copytree(SYNTHETIC, tree)
        try:
            (tree / 'res/values/evil.xml').symlink_to('/etc/hostname')
        except (OSError, NotImplementedError):
            self.skipTest('symlinks unavailable')
        with self.assertRaises(index.IndexError_):
            index.build(tree, self.tmp / 'l.db')

    def test_synthetic_tree_matches_fixture_expectations(self):
        db, _ = self.build()
        self.assertEqual(index.fixture_facts(self.open(db)), index.expected_fixture_facts(False))

    def test_copy_text_tree_excludes_binaries(self):
        tree = self.tmp / 'src'
        shutil.copytree(SYNTHETIC, tree)
        (tree / 'original').mkdir(); (tree / 'original/AndroidManifest.xml').write_bytes(b'\x03\x00binary')
        (tree / 'build').mkdir(); (tree / 'build/x').write_text('x')
        index.copy_text_tree(tree, self.tmp / 'copy')
        copied = sorted(p.relative_to(self.tmp / 'copy').as_posix() for p in (self.tmp / 'copy').rglob('*') if p.is_file())
        self.assertEqual(copied, ['AndroidManifest.xml', 'apktool.yml', 'res/values/public.xml', 'res/values/strings.xml',
                                  'smali/com/dexora/fixture/MainActivity.smali'])

    def test_cli(self):
        db = self.tmp / 'cli.db'
        index.main(['build', str(SYNTHETIC), str(db)])
        self.assertTrue(db.is_file())

    @unittest.skipUnless((REAL / 'AndroidManifest.xml').is_file(), 'real decoded fixture not captured')
    def test_real_decoded_fixture(self):
        db, _ = self.build(REAL, 'real.db')
        con = self.open(db)
        self.assertEqual(index.summary(con)['label'], 'Dexora Fixture')
        self.assertEqual(index.methods_by_shape(con, 'Z', 'const/4 0x0|return'), [(CLS, 'useLargeText()Z')])
        self.assertEqual(index.callers(con, CLS + '->useLargeText()Z'), [(CLS, 'onCreate(Landroid/os/Bundle;)V')])
        for text in ('MODE: LARGE', 'MODE: DEFAULT', 'UNCHANGED: READY'):
            self.assertEqual(index.string_usages(con, text), [(CLS, 'onCreate(Landroid/os/Bundle;)V')])
        self.assertEqual(index.resource_usages(con, 'string', 'app_name')['xml'], [('AndroidManifest.xml', 'application', 'android:label')])


if __name__ == '__main__':
    unittest.main()
