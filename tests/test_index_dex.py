import tempfile, unittest
from pathlib import Path

from dexora import index

DATA = Path(__file__).parent / 'data'
DEX = DATA / 'dex-smali'


class DexIndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / 'i.db'

    def _con(self):
        con = index.connect(self.db); self.addCleanup(con.close); return con

    def test_build_dex_indexes_methods_and_refs(self):
        index.build_dex(DEX / 'ok', self.db)
        con = self._con()
        self.assertEqual(con.execute('SELECT COUNT(*) FROM methods').fetchone()[0], 3)
        self.assertEqual(con.execute("SELECT COUNT(*) FROM refs WHERE kind='invoke' AND target='Lb/b;->c(Ljava/lang/String;)V'").fetchone()[0], 1)
        self.assertEqual(con.execute("SELECT value FROM meta WHERE key='kind'").fetchone()[0], 'dex')
        self.assertEqual(con.execute('SELECT package FROM app').fetchone()[0], '<dex>')

    def test_build_dex_multidex_and_duplicate_class(self):
        with self.assertRaises(index.IndexError_):
            index.build_dex(DEX / 'dup', self.db)

    def test_dex_index_unicode_strings(self):
        index.build_dex(DEX / 'ok', self.db)
        got = {t for (t,) in self._con().execute("SELECT target FROM refs WHERE kind='string'")}
        self.assertEqual(got, {'café "quoted"'})

    def test_unescape_joins_surrogate_pairs_and_keeps_lone_ones_storable(self):
        # baksmali writes non-BMP characters as UTF-16 escape pairs and may emit unpaired surrogates (real apps do).
        self.assertEqual(index._unescape('\\ud83d\\ude00 ok'), '\U0001F600 ok')
        lone = index._unescape('a\\ud83db')
        self.assertEqual(lone, 'a\\ud83db')  # kept as its escape text: lossless and valid UTF-8
        lone.encode('utf-8')

    def test_build_dex_limits(self):
        with self.assertRaises(index.IndexError_):
            index.build_dex(DEX / 'ok', self.db, max_files=1)
        with self.assertRaises(index.IndexError_):
            index.build_dex(DEX / 'ok', Path(self.tmp.name) / 'j.db', max_file_bytes=10)

    def test_build_dex_deterministic(self):
        d1 = index.build_dex(DEX / 'ok', self.db)
        self.assertEqual(index.build_dex(DEX / 'ok', Path(self.tmp.name) / 'k.db'), d1)

    def test_build_defaults_unchanged(self):
        index.build(DATA / 'fixture-decoded', self.db)
        self.assertEqual(index.fixture_facts(self._con()), index.expected_fixture_facts(False))

    def test_refs_method_index_exists(self):
        index.build_dex(DEX / 'ok', self.db)
        names = {r[0] for r in self._con().execute("SELECT name FROM sqlite_master WHERE type='index'")}
        self.assertIn('refs_method', names)


if __name__ == '__main__':
    unittest.main()
