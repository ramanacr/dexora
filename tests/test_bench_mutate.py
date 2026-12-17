import shutil, subprocess, tempfile, unittest
from pathlib import Path

from dexora.bench import mapping, mutate
from dexora.bench.truth import Label

ROOT = Path(__file__).resolve().parents[1]
SYNTH = ROOT / 'fixture-synth' / 'src'
R8 = Path(__file__).parent / 'data' / 'r8'


def tree(root):
    return {p.relative_to(root).as_posix(): p.read_text(encoding='utf-8') for p in sorted(root.rglob('*.java'))}


class MutateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_synthetic_source_set_shape(self):
        files = tree(SYNTH)
        self.assertTrue(60 <= len(files) <= 100, len(files))
        self.assertIn('com/dexora/synth/Main.java', files)
        self.assertNotIn('android.', ''.join(files.values()))  # java.* only, no Activity dependency

    def test_each_operator_applies(self):
        before = tree(SYNTH)
        for i, op in enumerate(mutate.OPERATORS):
            with self.subTest(op=op):
                dst = self.tmp / op
                log = mutate.generate(SYNTH, dst, seed=100 + i, ops=1, only=(op,))
                self.assertEqual([m.op for m in log], [op])
                self.assertNotEqual(tree(dst), before)
                v1 = log[0].v1
                self.assertTrue(v1[0].startswith('com.dexora.synth.') and v1[2].startswith('('), v1)

    def test_generate_deterministic(self):
        a = mutate.generate(SYNTH, self.tmp / 'a', seed=3, ops=5)
        b = mutate.generate(SYNTH, self.tmp / 'b', seed=3, ops=5)
        self.assertEqual(a, b)
        self.assertEqual(tree(self.tmp / 'a'), tree(self.tmp / 'b'))
        self.assertEqual(len(a), 5)
        self.assertEqual(len({m.v1 for m in a}), 5)  # distinct targets
        c = mutate.generate(SYNTH, self.tmp / 'c', seed=4, ops=5)
        self.assertNotEqual(a, c)

    def test_add_param_expects_rejected(self):
        (m,) = mutate.generate(SYNTH, self.tmp / 'p', seed=1, ops=1, only=('add_param',))
        self.assertEqual(m.expect, 'rejected')
        self.assertEqual((m.v1[0], m.v1[1]), (m.v2[0], m.v2[1]))
        self.assertNotEqual(m.v1[2], m.v2[2])
        for op in set(mutate.OPERATORS) - {'add_param'}:
            (m,) = mutate.generate(SYNTH, self.tmp / op, seed=1, ops=1, only=(op,))
            self.assertEqual(m.expect, 'correct', op)

    def test_retype_keeps_normalised_descriptor(self):
        from dexora.migrate import normalize_descriptor
        (m,) = mutate.generate(SYNTH, self.tmp / 'r', seed=2, ops=1, only=('retype_param_obfuscated',))
        self.assertNotEqual(m.v1[2], m.v2[2])
        short = lambda d: d.replace('Lcom/dexora/synth/Mdl', 'La/').replace(';', ';')
        self.assertEqual(normalize_descriptor(short(m.v1[2]), frozenset()),
                         normalize_descriptor(short(m.v2[2]), frozenset()))

    def test_mutated_sources_compile(self):
        if not shutil.which('javac'):
            self.skipTest('javac not available')
        dst = self.tmp / 'all'
        mutate.generate(SYNTH, dst, seed=9, ops=len(mutate.OPERATORS), only=mutate.OPERATORS)
        out = self.tmp / 'cls'
        r = subprocess.run(['javac', '-nowarn', '--release', '8', '-d', str(out),
                            *map(str, sorted(dst.rglob('*.java')))], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])

    def test_mutate_truth_maps_through_mapping(self):
        m1 = mapping.parse((R8 / 'mapping-v1.txt').read_text(encoding='utf-8'))
        m2 = mapping.parse((R8 / 'mapping-v2.txt').read_text(encoding='utf-8'))
        M = mutate.Mutation
        muts = [
            M('reorder', ('com.ex.Service', 'load', '(Lcom/ex/Repo;I)Ljava/lang/String;'),
              ('com.ex.Service', 'load', '(Lcom/ex/Repo;I)Ljava/lang/String;'), 'correct'),
            M('move_method', ('com.ex.Service', 'moveMe', '(J)V'), ('com.ex.Other', 'moveMe', '(J)V'), 'correct'),
            M('add_param', ('com.ex.Service', 'sizeChanges', '(I)V'), ('com.ex.Service', 'sizeChanges', '(II)V'),
              'rejected'),
            M('rename_method', ('com.ex.Service', 'inlinedLater', '()V'), ('com.ex.Service', 'inlinedLater', '()V'),
              'correct'),
            M('rename_method', ('com.ex.Nope', 'absent', '()V'), ('com.ex.Nope', 'absent', '()V'), 'correct'),
        ]
        t = mutate.truth(muts, m1, m2)
        self.assertEqual(t['La/a;->a(La/b;I)Ljava/lang/String;'], Label('matchable', 'Lb/x;->q(Lb/z;I)Ljava/lang/String;'))
        self.assertEqual(t['La/a;->j(J)V'], Label('matchable', 'Lb/y;->a(J)V'))
        self.assertEqual(t['La/a;->c(I)V'], Label('deleted'))
        self.assertEqual(t['La/a;->e()V'], Label('no_truth'))  # inlined in v2
        self.assertEqual(len(t), 4)  # v1 method absent from the v1 DEX: no case


if __name__ == '__main__':
    unittest.main()


class R8WrapperTests(unittest.TestCase):
    def test_baksmali_cmd_fat_jar_or_dir(self):
        from dexora.bench import r8
        tmp = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, tmp)
        self.assertEqual(r8.baksmali_cmd(tmp / 'b.jar'), ['java', '-jar', str(tmp / 'b.jar')])
        (tmp / 'z.jar').write_bytes(b''); (tmp / 'a.jar').write_bytes(b'')
        cmd = r8.baksmali_cmd(tmp)
        self.assertEqual(cmd[-1], r8.BAKSMALI_MAIN)
        self.assertEqual(cmd[2].split(__import__('os').pathsep), [str(tmp / 'a.jar'), str(tmp / 'z.jar')])

    def test_baksmali_rejects_empty_dex_dir(self):
        from dexora.bench import r8
        tmp = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, tmp)
        with self.assertRaises(ValueError):
            r8.baksmali(tmp, tmp / 'out', jar=tmp / 'b.jar')
