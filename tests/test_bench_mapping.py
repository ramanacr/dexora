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

    def test_parse_class_merge_wrapper(self):
        # R8 8.7 horizontal class merging: the moved method is an inline frame under a synthesized wrapper frame
        # (original line 0). The wrapper is collapsed: the inner frame is the real method, the wrapper is dropped.
        text = """com.dexora.synth.Svc00 -> a.c:
    1:24:long com.dexora.synth.Svc02.saveBadge02(int,java.lang.String):21:21 -> A0
    1:24:long a.Svc00.saveBadge02(int,java.lang.String):0 -> A0
      # {"id":"com.android.tools.r8.synthesized"}
    25:26:long com.dexora.synth.Svc02.saveBadge02(int,java.lang.String):25:25 -> A0
    25:26:long a.Svc00.saveBadge02(int,java.lang.String):0 -> A0
    27:28:void com.dexora.synth.Ut00.mix0(int):3:3 -> A0
    27:28:long com.dexora.synth.Svc02.saveBadge02(int,java.lang.String):26:26 -> A0
    27:28:long a.Svc00.saveBadge02(int,java.lang.String):0 -> A0
    1:5:int com.dexora.synth.Svc00.loadUser00(int):10:14 -> B
"""
        m = mapping.parse(text)
        real = [(x.orig_class, x.orig_name, x.inlined) for x in m.methods if not x.inlined]
        self.assertEqual(set(real), {('com.dexora.synth.Svc02', 'saveBadge02', False),
                                     ('com.dexora.synth.Svc00', 'loadUser00', False)})
        self.assertFalse(any(x.orig_class == 'a.Svc00' for x in m.methods))
        mix = [x for x in m.methods if x.orig_name == 'mix0']
        self.assertTrue(mix and all(x.inlined for x in mix))
        x = next(x for x in m.methods if x.orig_name == 'saveBadge02')
        self.assertEqual(mapping.obf_member(m, x), 'La/c;->A0(ILjava/lang/String;)J')

    def test_parse_class_merge_wrapper_with_merged_types(self):
        # The wrapper's descriptor uses merged classes and carries the residual signature.
        text = """com.dexora.synth.Mdl04 -> a.a:
com.dexora.synth.Svc00 -> a.c:
    1:29:int a.Svc00.loadTrack05(a.Mdl00,a.Mdl00,int):0 -> S
      # {"id":"com.android.tools.r8.synthesized"}
      # {"id":"com.android.tools.r8.residualsignature","signature":"(La/a;La/a;I)I"}
    30:31:int com.dexora.synth.Svc05.loadTrack05(com.dexora.synth.Mdl04,com.dexora.synth.Mdl06,int):9:9 -> S
    30:31:int a.Svc00.loadTrack05(a.Mdl00,a.Mdl00,int):0 -> S
"""
        m = mapping.parse(text)
        real = [x for x in m.methods if not x.inlined and not x.synthesized]
        self.assertEqual([(x.orig_class, x.orig_name) for x in real], [('com.dexora.synth.Svc05', 'loadTrack05')])
        self.assertEqual(mapping.obf_member(m, real[0]), 'La/c;->S(La/a;La/a;I)I')
        # a later line range of the same method without a wrapper frame gets the same residual member
        m = mapping.parse(text + "    32:33:int com.dexora.synth.Svc05.loadTrack05(com.dexora.synth.Mdl04,"
                                 "com.dexora.synth.Mdl06,int):10:10 -> S\n")
        members = {mapping.obf_member(m, x) for x in m.methods if not x.inlined and not x.synthesized}
        self.assertEqual(members, {'La/c;->S(La/a;La/a;I)I'})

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

    def test_label_deleted_needs_v1_source_presence(self):
        # Library code is never in the app's source: its absence from v2 source proves nothing. Deletion needs
        # the method declared in v1's source and absent from v2's.
        src1 = {('com.ex.Service', 'gone')}
        lab = truth.label_pair(self.m1, self.m2, self.src2, src1)
        self.assertEqual(lab['La/a;->d()V'].kind, 'deleted')
        self.assertEqual(lab['La/a;->f()V'].kind, 'no_truth')   # not visible in v1 source either
        self.assertEqual(lab['La/a;->a(La/b;I)Ljava/lang/String;'].kind, 'matchable')  # unaffected

    def test_same_signature_newcomer_makes_deletion_ambiguous(self):
        # v2 adds a new ()V method to Service: `gone()` may have been renamed to it, or replaced by it. Names cannot
        # tell, so the case has no truth (for every strategy) instead of "the right answer is to reject".
        text = (R8 / 'mapping-v2.txt').read_text(encoding='utf-8').replace(
            '    12:12:void dup():90:90 -> h\n', '    12:12:void dup():90:90 -> h\n    13:13:void renamedGone():50:50 -> s\n')
        m2 = mapping.parse(text)
        src1 = {('com.ex.Service', 'gone')}
        lab = truth.label_pair(self.m1, m2, self.src2, src1)
        self.assertEqual(lab['La/a;->d()V'].kind, 'no_truth')
        self.assertEqual(truth.label_pair(self.m1, self.m2, self.src2, src1)['La/a;->d()V'].kind, 'deleted')

    def test_method_of_a_moved_class_is_not_deleted(self):
        # Service moved (here: became a nested class of another file) and its own types moved with it, so the
        # descriptor changes too. A same-named method in a same-named v2 class means the class moved: no truth.
        text = (R8 / 'mapping-v2.txt').read_text(encoding='utf-8').replace(
            'com.ex.Service -> b.x:', 'com.ex.vm.Model$Service -> b.x:').replace(
            'void com.ex.Service.inlinedLater()', 'void com.ex.vm.Model$Service.inlinedLater()').replace(
            '    12:12:void dup():90:90 -> h\n', '    12:12:void dup():90:90 -> h\n    13:13:void gone(int):50:50 -> t\n')
        m2 = mapping.parse(text)
        src1 = {('com.ex.Service', 'gone')}
        self.assertEqual(truth.label_pair(self.m1, m2, self.src2, src1)['La/a;->d()V'].kind, 'no_truth')

    def test_same_named_method_elsewhere_does_not_hide_a_deletion(self):
        text = (R8 / 'mapping-v2.txt').read_text(encoding='utf-8').replace(
            '    1:1:void moveMe(long):100:100 -> a\n', '    1:1:void moveMe(long):100:100 -> a\n    2:2:void gone(int):5:5 -> b\n')
        m2 = mapping.parse(text)
        src1 = {('com.ex.Service', 'gone')}
        self.assertEqual(truth.label_pair(self.m1, m2, self.src2, src1)['La/a;->d()V'].kind, 'deleted')

    def test_dollar_names_are_compiler_made(self):
        for name in ('setupTabs$lambda$2$1', 'write$Self$commons_release', 'setOnScroll$gallery_24_fossRelease'):
            self.assertTrue(truth.is_synthetic('a.B', name), name)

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
        # Compiler-numbered identities: Kotlin lambdas and members of anonymous/local classes are renumbered
        # between releases, so their name says nothing about which method survived.
        for cls, name in [('a.B', 'getSizes$lambda$0'), ('a.B', 'onClick$lambda-3'), ('a.B$1', 'run'),
                          ('a.B$load$2', 'invokeSuspend'), ('a.B$load$2$1', '<init>')]:
            self.assertTrue(truth.is_synthetic(cls, name), (cls, name))
        for cls, name in [('a.B$Companion', 'of'), ('a.B$Inner', 'run'), ('a.B', 'v2Lambda'), ('a.R2D2', 'x')]:
            self.assertFalse(truth.is_synthetic(cls, name), (cls, name))
        self.assertEqual(self.L('La/c;-><clinit>()V').kind, 'no_truth')
        self.assertEqual(self.L('La/d;->a()V').kind, 'no_truth')  # R8-synthesized

    def test_inlined_frames_not_labelled(self):
        self.assertNotIn('La/a;->a()V', self.labels)  # Util.helper inlined frame shares obf name; not a v1 method


if __name__ == '__main__':
    unittest.main()
