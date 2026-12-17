import tempfile, textwrap, unittest
from collections import Counter
from pathlib import Path

from dexora import index, migrate
from dexora.bench import baseline
from tests.test_migrate import SPECS, TRUTH, V1, V2


def method(cls, sig, body, access='public'):
    return f'.method {access} {sig}\n    .registers 4\n{textwrap.indent(body.strip(), "    ")}\n.end method\n'


def tree(root, classes):
    for desc, methods in classes.items():
        p = root / 'classes' / (desc[1:-1] + '.smali')
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f'.class public {desc}\n.super Ljava/lang/Object;\n\n' + '\n'.join(methods), encoding='utf-8')


LOAD = '''const-string v0, "cache-key"
invoke-static {v0}, Landroid/util/Log;->d(Ljava/lang/String;)I
const/4 v1, 0x1
return v1'''
OTHER = '''const-string v0, "unrelated"
invoke-virtual {v0}, Ljava/lang/String;->length()I
move-result v1
return v1'''


class MatcherTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.tmp = Path(t.name)

    def feats(self, name, classes):
        root = self.tmp / name; tree(root, classes)
        db = self.tmp / f'{name}.db'; index.build_dex(root, db)
        con = index.connect(db); self.addCleanup(con.close)
        ms, by = migrate.features(con)
        return ms, by

    def test_normalize_obfuscated_types(self):
        n = migrate.normalize_type
        self.assertEqual(n('La/b;', frozenset()), 'L')
        self.assertEqual(n('Lx/y/c0;', frozenset()), 'L')
        self.assertEqual(n('Lab;', frozenset()), 'L')
        self.assertEqual(n('Ljava/lang/String;', frozenset()), 'Ljava/lang/String;')
        self.assertEqual(n('[La/b;', frozenset()), '[L')
        self.assertEqual(n('I', frozenset()), 'I')
        self.assertEqual(n('La/b;', frozenset({'La/b;'})), 'La/b;')
        self.assertEqual(migrate.normalize_descriptor('(La/b;ILjava/lang/String;)[Lc/d;', frozenset()), '(LILjava/lang/String;)[L')

    def test_match_method_survives_param_type_rename(self):
        v1, _ = self.feats('v1', {'La/a;': [method('La/a;', 'b(La/c;)Z', LOAD), method('La/a;', 'c(La/c;)Z', OTHER)]})
        v2, _ = self.feats('v2', {'Lq/r;': [method('Lq/r;', 'x(Lq/s;)Z', LOAD), method('Lq/r;', 'y(Lq/s;)Z', OTHER)]})
        old = next(m for m in v1 if m['name'] == 'b')
        got, ev = migrate.match_method(old, v2)
        self.assertIsNotNone(got, ev)
        self.assertEqual((got['class'], got['name']), ('Lq/r;', 'x'))

    def test_match_method_rejects_decoy_tie(self):
        v1, _ = self.feats('v1', {'La/a;': [method('La/a;', 'b()Z', LOAD)]})
        v2, _ = self.feats('v2', {'Lq/r;': [method('Lq/r;', 'x()Z', LOAD), method('Lq/r;', 'y()Z', LOAD)]})
        got, ev = migrate.match_method(v1[0], v2)
        self.assertIsNone(got)
        self.assertEqual(len(ev['candidates']), 2)

    def test_match_method_rejects_below_min_score(self):
        v1, _ = self.feats('v1', {'La/a;': [method('La/a;', 'b()Z', LOAD)]})
        v2, _ = self.feats('v2', {'Lq/r;': [method('Lq/r;', 'x()Z', OTHER)]})
        got, ev = migrate.match_method(v1[0], v2)
        self.assertIsNone(got)
        self.assertLess(ev['candidates'][0]['score'], migrate.MIN_SCORE)

    def test_match_method_requires_same_normalized_signature(self):
        v1, _ = self.feats('v1', {'La/a;': [method('La/a;', 'b(I)Z', LOAD)]})
        v2, _ = self.feats('v2', {'Lq/r;': [method('Lq/r;', 'x(J)Z', LOAD)]})
        self.assertIsNone(migrate.match_method(v1[0], v2)[0])

    def test_literals_feature_skips_resource_ids(self):
        body = 'const/4 v0, 0x7\nconst v1, 0x7f0a0012\nmul-int/lit8 v0, v0, 0x3b\nconst-wide v2, -0x5L\nreturn v0'
        ms, _ = self.feats('lit', {'La/a;': [method('La/a;', 'b()I', body)]})
        self.assertEqual(ms[0]['literals'], Counter({'0x7': 1, '0x3b': 1, '-0x5L': 1}))

    def test_generic_score_ignores_absent_evidence(self):
        # Neither side has strings, call context, API callees or literals: that is no evidence of sameness.
        a = 'add-int/2addr v0, v1\nmul-int/2addr v0, v1\nreturn v0'
        b = 'sub-int/2addr v0, v1\nmul-int/2addr v0, v1\nreturn v0'
        ms, _ = self.feats('ev', {'La/a;': [method('La/a;', 'b(II)I', a), method('La/a;', 'c(II)I', b)]})
        x, y = ms
        shape = 0.5 * migrate._cosine(x['opcodes'], y['opcodes']) + 0.5 * migrate._multiset_jaccard(x['ngrams'], y['ngrams'])
        self.assertAlmostEqual(migrate.generic_score(x, y), round(shape, 4))

    def test_match_method_rejects_lookalike_with_other_constants(self):
        # A signature change removed the real method; a template look-alike with other constants must not win.
        def body(p, mask, cnt):
            return '\n'.join(['const/4 v0, 0x0', ':loop', f'const/16 v1, {cnt}', 'if-ge v0, v1, :end',
                              f'mul-int/lit8 v2, v2, {p}', f'and-int/lit8 v3, v2, {mask}', 'add-int/lit8 v0, v0, 0x1',
                              'goto :loop', ':end',
                              'invoke-static {v2}, Ljava/lang/Integer;->toHexString(I)Ljava/lang/String;',
                              'move-result-object v0', 'return-object v0'])
        v1, _ = self.feats('l1', {'La/a;': [method('La/a;', 'b(La/c;I)Ljava/lang/String;', body('0x1f', '0x3f', '0xc'))]})
        v2, _ = self.feats('l2', {'La/a;': [method('La/a;', 'b(La/c;II)Ljava/lang/String;', body('0x1f', '0x3f', '0xc')),
                                            method('La/a;', 'z(La/c;I)Ljava/lang/String;', body('0x35', '0xf', '0x9'))]})
        got, ev = migrate.match_method(v1[0], v2)
        self.assertIsNone(got, ev)

    def test_baseline_subset_strings_unique(self):
        v1, _ = self.feats('v1', {'La/a;': [method('La/a;', 'b(La/c;)Z', LOAD)]})
        v2, _ = self.feats('v2', {'Lq/r;': [method('Lq/r;', 'x(Lq/s;)Z', LOAD + '\n'.replace('', '')),
                                            method('Lq/r;', 'y(Lq/s;)Z', OTHER)]})
        got = baseline.match(v1[0], v2)
        self.assertEqual(got['name'], 'x')

    def test_baseline_ambiguous_rejected(self):
        v1, _ = self.feats('v1', {'La/a;': [method('La/a;', 'b()Z', 'const/4 v0, 0x1\nreturn v0')]})
        v2, _ = self.feats('v2', {'Lq/r;': [method('Lq/r;', 'x()Z', 'const/4 v0, 0x1\nreturn v0'),
                                            method('Lq/r;', 'y()Z', 'const/4 v0, 0x0\nreturn v0')]})
        self.assertIsNone(baseline.match(v1[0], v2))

    def test_baseline_access_must_match(self):
        v1, _ = self.feats('v1', {'La/a;': [method('La/a;', 'b()Z', LOAD)]})
        v2, _ = self.feats('v2', {'Lq/r;': [method('Lq/r;', 'x()Z', LOAD, access='public static')]})
        self.assertIsNone(baseline.match(v1[0], v2))

    def test_features_shape_and_api_callees(self):
        v1, by = self.feats('v1', {'La/a;': [method('La/a;', 'b()Z', LOAD)]})
        m = v1[0]
        self.assertEqual(m['api_callees'], frozenset({'Landroid/util/Log;->d(Ljava/lang/String;)I'}))
        self.assertEqual(m['opcodes']['const-string'], 1)
        self.assertEqual(sum(m['ngrams'].values()), 2)  # 4 instructions -> 2 trigrams
        self.assertEqual(m['norm_desc'], '()Z')

    def test_p5_benchmark_unchanged(self):
        s = migrate.benchmark(migrate.load_specs(SPECS), V1, V2, TRUTH)['summary']
        self.assertEqual({k: (v['correct'], v['wrong'], v['rejected']) for k, v in s.items()},
                         {'pinned': (2, 0, 5), 'selector': (5, 0, 2), 'fingerprint': (7, 0, 0)})


if __name__ == '__main__':
    unittest.main()


class FeatureSimsTests(unittest.TestCase):
    def test_generic_score_is_the_weighted_mean_of_present_sims(self):
        from dexora import migrate
        f = lambda strings: {'opcodes': Counter(['const', 'return']), 'ngrams': Counter(), 'strings': set(strings),
                             'call_context': set(), 'api_callees': frozenset(), 'literals': Counter()}
        a, b = f(['x']), f(['y'])
        sims = migrate.feature_sims(a, b)
        self.assertEqual((sims['strings'], sims['call_context'], sims['api'], sims['literals']), (0.0, None, None, None))
        self.assertEqual(migrate.generic_score(a, b), migrate.weighted(sims))
        self.assertEqual(migrate.weighted(sims, {**migrate.GENERIC_WEIGHTS, 'strings': 0}), round(sims['shape'], 4))


class ContextMatchTests(unittest.TestCase):
    """Anchor propagation: a method tied between look-alikes in different v2 classes is decided by where its
    sibling methods (same v1 class) confidently went. Same score, margin and identity rules inside that class."""

    @staticmethod
    def f(cls, name, strings=(), ops=('iget', 'return')):
        return {'class': cls, 'name': name, 'descriptor': f'{name}()I', 'access': 'public',
                'strings': set(strings), 'call_context': set(), 'api_callees': frozenset(),
                'opcodes': Counter(ops), 'ngrams': Counter(zip(ops, ops[1:], ops[2:])), 'instruction_count': len(ops),
                'literals': Counter()}

    def setUp(self):
        f = self.f
        self.v1 = [f('La/a;', 'x'), f('La/a;', 'y', ['alpha'], ('const-string', 'return')),
                   f('La/a;', 'z', ['beta'], ('const-string', 'return'))]
        self.v2 = [f('Lp/p;', 'q'), f('Lr/r;', 'q'),  # x's body twice: a tie on its own features
                   f('Lp/p;', 'm', ['alpha'], ('const-string', 'return')),
                   f('Lp/p;', 'n', ['beta'], ('const-string', 'return'))]

    def match(self, v1=None, v2=None):
        v1, v2 = v1 or self.v1, v2 or self.v2
        return migrate.match_with_context(v1[0], v2, siblings=v1[1:])

    def test_tie_alone_is_rejected(self):
        self.assertIsNone(migrate.match_method(self.v1[0], self.v2)[0])

    def test_siblings_decide_the_class(self):
        got, ev = self.match()
        self.assertEqual((got['class'], got['name']), ('Lp/p;', 'q'))
        self.assertEqual(ev['context'], {'class': 'Lp/p;', 'votes': 2, 'anchors': 2})

    def test_split_votes_reject(self):
        f = self.f
        v2 = self.v2[:3] + [f('Lr/r;', 'n', ['beta'], ('const-string', 'return'))]
        self.assertIsNone(self.match(v2=v2)[0])

    def test_one_anchor_is_not_enough(self):
        self.assertIsNone(self.match(v1=self.v1[:2])[0])

    def test_tie_inside_the_voted_class_still_rejects(self):
        f = self.f
        v2 = self.v2 + [f('Lp/p;', 'q2')]
        self.assertIsNone(self.match(v2=v2)[0])

    def test_kept_name_breaks_a_tie_inside_the_voted_class(self):
        f = self.f
        v1 = [f('La/a;', 'getAlpha')] + self.v1[1:]
        v2 = self.v2 + [f('Lp/p;', 'getAlpha')]
        got, ev = self.match(v1=v1, v2=v2)
        self.assertEqual((got['class'], got['name']), ('Lp/p;', 'getAlpha'))
        self.assertEqual(ev['kept_name'], 'Lp/p;->getAlpha()I')

    def test_obfuscator_short_name_is_not_evidence(self):
        f = self.f
        v1 = [f('La/a;', 'ab')] + self.v1[1:]
        v2 = self.v2 + [f('Lp/p;', 'ab')]
        self.assertIsNone(self.match(v1=v1, v2=v2)[0])

    def test_kept_name_outside_the_voted_class_is_not_used(self):
        f = self.f
        v1 = [f('La/a;', 'getAlpha')] + self.v1[1:]
        v2 = self.v2 + [f('Lp/p;', 'q2'), f('Lr/r;', 'getAlpha')]
        self.assertIsNone(self.match(v1=v1, v2=v2)[0])


class MutualBestTests(unittest.TestCase):
    """An answer is withdrawn when the chosen v2 method confidently matches back to a different v1 method."""
    f = staticmethod(ContextMatchTests.f)

    def test_answer_owned_by_another_v1_method_is_rejected(self):
        f = self.f
        gone = f('La/a;', 'thousand', ['size'], ('const-string', 'invoke', 'return'))
        kept = f('Lc/c;', 'format', ['size', 'unit'], ('const-string', 'const-string', 'invoke', 'return'))
        new = [f('Lc/c;', 'format', ['size', 'unit'], ('const-string', 'const-string', 'invoke', 'return'))]
        self.assertIsNotNone(migrate.match_method(gone, new)[0])  # alone, it is a confident look-alike
        got, ev = migrate.match_with_context(gone, new, old_methods=[gone, kept])
        self.assertIsNone(got)
        self.assertEqual(ev['reverse'], 'Lc/c;->format()I')
        self.assertIsNotNone(migrate.match_with_context(kept, new, old_methods=[gone, kept])[0])
