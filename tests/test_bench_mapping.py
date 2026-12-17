import unittest
from pathlib import Path

from dexora.bench import mapping, truth

R8 = Path(__file__).parent / 'data' / 'r8'


def load(n):
    return mapping.parse((R8 / f'mapping-{n}.txt').read_text(encoding='utf-8'))


class MappingTests(unittest.TestCase):
    def test_parse_r8_metadata_and_inline_frames(self):
        m = load('v1')
        self.assertEqual(m.classes['com.ex.Service'], 'a.a')
        helper = [x for x in m.methods if x.orig_name == 'helper']
        self.assertEqual(len(helper), 1)
        self.assertTrue(helper[0].inlined)
        self.assertEqual(helper[0].orig_class, 'com.ex.Util')
        load_ = [x for x in m.methods if x.orig_name == 'load' and not x.inlined]
        self.assertEqual({(x.obf_class, x.obf_name) for x in load_}, {('a.a', 'a')})
        self.assertFalse(any(x.orig_name == 'name' for x in m.methods))  # fields skipped
        self.assertTrue(all(x.synthesized for x in m.methods if x.orig_class == 'com.ex.Gen'))

    def test_descriptor_conversion(self):
        self.assertEqual(mapping.java_to_desc('int', ['java.lang.String[]', 'long']), '([Ljava/lang/String;J)I')
        self.assertEqual(mapping.java_to_desc('void', []), '()V')
        self.assertEqual(mapping.java_to_desc('boolean[][]', ['com.ex.Repo']), '(Lcom/ex/Repo;)[[Z')

    def test_obfuscated_member(self):
        m = load('v1')
        x = next(x for x in m.methods if x.orig_name == 'load' and not x.inlined)
        self.assertEqual(mapping.obf_member(m, x), 'La/a;->a(La/b;I)Ljava/lang/String;')


class TruthTests(unittest.TestCase):
    def setUp(self):
        self.m1, self.m2 = load('v1'), load('v2')
        # v2 source still declares inlinedLater (inlined in the build) and Service.stripped? no: stripped absent.
        self.src2 = {('com.ex.Service', n) for n in ('load', 'isReady', 'sizeChanges', 'inlinedLater', 'dup')} | {('com.ex.Other', 'moveMe')}
        self.labels = truth.label_pair(self.m1, self.m2, self.src2)

    def L(self, obf):
        return self.labels[obf]

    def test_label_matchable(self):
        lab = self.L('La/a;->a(La/b;I)Ljava/lang/String;')
        self.assertEqual((lab.kind, lab.v2_member), ('matchable', 'Lb/x;->q(Lb/z;I)Ljava/lang/String;'))
        self.assertEqual(self.L('La/a;->b()Z').v2_member, 'Lb/x;->r()Z')

    def test_label_changed_signature(self):
        self.assertEqual(self.L('La/a;->c(I)V').kind, 'changed')
        self.assertEqual(self.L('La/a;->j(J)V').kind, 'changed')  # moved to another class, same name+desc

    def test_label_deleted_needs_source_absence(self):
        self.assertEqual(self.L('La/a;->d()V').kind, 'deleted')      # gone from mapping and source
        self.assertEqual(self.L('La/a;->f()V').kind, 'deleted')      # stripped: absent from source too
        no_src = truth.label_pair(self.m1, self.m2, None)
        self.assertEqual(no_src['La/a;->d()V'].kind, 'no_truth')

    def test_label_inlined_but_in_source_is_no_truth(self):
        self.assertEqual(self.L('La/a;->e()V').kind, 'no_truth')

    def test_label_duplicate_identity_is_no_truth(self):
        self.assertEqual(self.L('La/a;->h()V').kind, 'no_truth')
        self.assertEqual(self.L('La/a;->i()V').kind, 'no_truth')

    def test_truth_excludes_kotlin_synthetics(self):
        self.assertEqual(self.L('La/a;->g([Ljava/lang/String;)V').kind, 'no_truth')
        for cls, name in [('a.B', 'lambda$x$0'), ('a.B', 'access$000'), ('a.B-$$ExternalSyntheticLambda0', 'run'),
                          ('a.B$WhenMappings', '<clinit>'), ('a.B', 'foo$default'), ('a.B$$Lambda$1', 'run')]:
            self.assertTrue(truth.is_synthetic(cls, name), (cls, name))
        self.assertFalse(truth.is_synthetic('com.ex.Service', 'load'))
        self.assertEqual(self.L('La/c;-><clinit>()V').kind, 'no_truth')
        self.assertEqual(self.L('La/d;->a()V').kind, 'no_truth')  # R8-synthesized

    def test_inlined_frames_not_labelled(self):
        self.assertNotIn('La/a;->a()V', self.labels)  # Util.helper inlined frame shares obf name; not a v1 method


if __name__ == '__main__':
    unittest.main()
