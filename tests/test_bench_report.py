import copy, json, unittest
from collections import Counter

from dexora.bench import report, sample
from dexora.bench.truth import Label


def counts(**kw):
    c = dict.fromkeys(report.COUNT_KEYS, 0)
    c.update(kw)
    return c


def pair(split, **strategies):
    c = {s: counts() for s in report.STRATEGIES}
    c.update(strategies)
    return {'app': 'a', 'v1': '1', 'v2': '2', 'split': split, 'seed': 1, 'cases': [], 'counts': c,
            'metrics': {s: report.metrics(c[s]) for s in report.STRATEGIES}, 'timing': {}}


CORPUS = {'apps': [{'id': f'app{i}', 'tags': [{'tag': f't{j}'} for j in range(3)]} for i in range(5)]}


def agg_with(dx, bl):
    return {'strategies': {'dexora': {'counts': dx, 'metrics': report.metrics(dx)},
                           'baseline': {'counts': bl, 'metrics': report.metrics(bl)},
                           'pinned': {'counts': counts(), 'metrics': report.metrics(counts())}},
            'pairs': 1}


class MetricsTests(unittest.TestCase):
    def test_metrics_formulas(self):
        c = counts(correct=90, wrong=2, wrong_deleted=1, rejected=8, deleted_rejected=9, matchable=99, deleted=10,
                   changed=4, no_truth=7)
        m = report.metrics(c)
        self.assertEqual(m['precision'], 90 / 92)
        self.assertEqual(m['coverage'], 90 / 99)
        self.assertEqual(m['wrong_rate'], 2 / 109)
        self.assertEqual(m['deleted_rejected_rate'], 9 / 10)

    def test_metrics_empty_strata_are_null(self):
        m = report.metrics(counts(correct=5, matchable=5))
        self.assertIsNone(m['deleted_rejected_rate'])
        self.assertEqual(m['coverage'], 1.0)
        self.assertEqual(report.metrics(counts()), dict.fromkeys(report.METRIC_KEYS))
        agg = report.aggregate([pair('evaluation')])
        self.assertIsNone(agg['strategies']['dexora']['metrics']['coverage'])

    def test_case_outcomes(self):
        o = report.outcome
        self.assertEqual(o(Label('matchable', 'X'), 'X'), 'correct')
        self.assertEqual(o(Label('matchable', 'X'), 'Y'), 'wrong')
        self.assertEqual(o(Label('matchable', 'X'), None), 'rejected')
        self.assertEqual(o(Label('deleted'), None), 'deleted_rejected')
        self.assertEqual(o(Label('deleted'), 'Y'), 'wrong_deleted')
        self.assertEqual(o(Label('changed'), 'Y'), 'changed')
        self.assertEqual(o(Label('no_truth'), None), 'no_truth')

    def test_aggregate_ignores_calibration(self):
        good = counts(correct=10, matchable=10)
        bad = counts(wrong=10, matchable=10)
        agg = report.aggregate([pair('evaluation', dexora=good), pair('calibration', dexora=bad),
                                pair('evaluation', dexora=good)])
        self.assertEqual(agg['pairs'], 2)
        self.assertEqual(agg['strategies']['dexora']['counts']['correct'], 20)
        self.assertEqual(agg['strategies']['dexora']['counts']['wrong'], 0)


class EvaluatePairTests(unittest.TestCase):
    @staticmethod
    def feat(cls, name, ops, strings=(), desc='(La/b;I)I'):
        from collections import Counter as C
        return {'class': cls, 'name': name, 'descriptor': f'{name}{desc}', 'access': 'static',
                'strings': set(strings), 'call_context': set(), 'api_callees': frozenset(),
                'opcodes': C(ops), 'ngrams': C(zip(ops, ops[1:], ops[2:])), 'instruction_count': len(ops),
                'literals': C()}

    def test_evaluate_pair_counts_all_strategies(self):
        ops = ['const', 'add-int', 'mul-int', 'if-eqz', 'return']
        v1 = {'La/a;->a(La/b;I)I': self.feat('La/a;', 'a', ops, ['x']),
              'La/a;->b(J)V': self.feat('La/a;', 'b', ['const', 'return'], ['gone'], '(J)V')}
        v2 = {'Lc/d;->q(Lc/e;I)I': self.feat('Lc/d;', 'q', ops, ['x'], '(Lc/e;I)I')}
        labels = {'La/a;->a(La/b;I)I': Label('matchable', 'Lc/d;->q(Lc/e;I)I'), 'La/a;->b(J)V': Label('deleted')}
        p = report.evaluate_pair('app', '1', '2', 'evaluation', sorted(labels), labels, v1, v2, seed=3)
        report.validate({'schema': 1, 'kind': 'corpus', 'pairs': [p], 'aggregate': report.aggregate([p]),
                         'gates': [], 'verdict': 'GO', 'timing': {}})
        self.assertEqual(p['counts']['dexora'], counts(correct=1, matchable=1, deleted=1, deleted_rejected=1))
        self.assertEqual(p['counts']['pinned'], counts(rejected=1, matchable=1, deleted=1, deleted_rejected=1))
        self.assertEqual(p['cases'][0]['dexora'], {'answer': 'Lc/d;->q(Lc/e;I)I', 'outcome': 'correct'})
        self.assertEqual(p['seed'], 3)
        self.assertIsNone(p['cases'][0]['original'])
        q = report.evaluate_pair('app', '1', '2', 'evaluation', sorted(labels), labels, v1, v2,
                                 originals={'La/a;->a(La/b;I)I': 'com.ex.Svc.load(com.ex.Req,int)int'})
        self.assertEqual(q['cases'][0]['original'], 'com.ex.Svc.load(com.ex.Req,int)int')
        self.assertEqual(report.SCHEMA_VERSION, 2)
        ev = q['cases'][0]['evidence']
        self.assertEqual(ev['candidates'], 1)
        self.assertEqual(ev['best']['member'], 'Lc/d;->q(Lc/e;I)I')
        self.assertEqual(ev['truth']['sims'], ev['best']['sims'])
        self.assertEqual(set(ev['truth']['sims']), {'shape', 'strings', 'call_context', 'api', 'literals'})
        self.assertIsNone(ev['second'])
        self.assertIsNone(ev['context'])  # answered without propagation
        self.assertIsNone(q['cases'][1]['evidence']['truth'])  # deleted: no truth candidate


class GateTests(unittest.TestCase):
    PASS_DX = counts(correct=900, wrong=2, rejected=98, matchable=1000, deleted=50, deleted_rejected=50)
    PASS_BL = counts(correct=600, wrong=3, rejected=397, matchable=1000, deleted=50, deleted_rejected=50)

    def test_gates_all_pass(self):
        self.assertEqual(report.gates(agg_with(self.PASS_DX, self.PASS_BL), CORPUS), [])

    def test_gates_each_threshold(self):
        small = {'apps': CORPUS['apps'][:4]}
        self.assertEqual(report.gates(agg_with(self.PASS_DX, self.PASS_BL), small), ['corpus_size'])
        short = copy.deepcopy(CORPUS); short['apps'][0]['tags'] = short['apps'][0]['tags'][:2]
        self.assertEqual(report.gates(agg_with(self.PASS_DX, self.PASS_BL), short), ['corpus_size'])
        wr = dict(self.PASS_DX, wrong=6, rejected=94)  # 6 / 1050 > 0.005
        self.assertEqual(report.gates(agg_with(wr, dict(self.PASS_BL, wrong=9)), CORPUS), ['dexora_wrong_rate'])
        wd = dict(self.PASS_DX, wrong=3, wrong_deleted=1, deleted_rejected=49)
        self.assertEqual(report.gates(agg_with(wd, self.PASS_BL), CORPUS), ['dexora_deleted_wrong'])
        cov = dict(self.PASS_DX, correct=799, rejected=199)
        self.assertEqual(report.gates(agg_with(cov, self.PASS_BL), CORPUS), ['dexora_coverage'])
        hi_bl = dict(self.PASS_BL, correct=950, rejected=47)
        self.assertEqual(report.gates(agg_with(self.PASS_DX, hi_bl), CORPUS), ['versus_baseline'])
        lo_wrong_bl = dict(self.PASS_BL, wrong=1, rejected=399)
        self.assertEqual(report.gates(agg_with(self.PASS_DX, lo_wrong_bl), CORPUS), ['versus_baseline'])

    def test_gates_fail_closed_without_evidence(self):
        self.assertIn('dexora_coverage', report.gates(agg_with(counts(), counts()), CORPUS))

    def test_repeat_gate(self):
        a = {'k': 1, 'timing': {'s': 1.0}, 'pairs': [{'x': 1, 'timing': {'s': 2}}]}
        b = {'k': 1, 'timing': {'s': 9.0}, 'pairs': [{'x': 1, 'timing': {'s': 3}}]}
        self.assertEqual(report.repeat_gate(a, b), [])
        self.assertEqual(report.repeat_gate(a, dict(b, k=2)), ['repeat'])


class SampleTests(unittest.TestCase):
    def setUp(self):
        self.labels, self.feats = {}, {}
        for i in range(1200):
            mem = f'La/a;->{"ab"[i % 2]}{i}(I)V' if i % 3 else f'La/a;->m{i}(La/b;)V'
            kind = 'deleted' if i % 7 == 0 else ('no_truth' if i % 11 == 0 else 'matchable')
            self.labels[mem] = Label(kind, 'X' if kind == 'matchable' else None)
            self.feats[mem] = {'name': mem.split('->')[1].split('(')[0], 'descriptor': mem.split('->')[1],
                               'strings': {'s'} if i % 2 else set(), 'instruction_count': i % 20}

    def test_sample_deterministic_and_capped(self):
        a = sample.stratified(self.labels, self.feats, seed=5)
        self.assertEqual(a, sample.stratified(self.labels, self.feats, seed=5))
        self.assertNotEqual(a, sample.stratified(self.labels, self.feats, seed=6))
        kinds = Counter(self.labels[m].kind for m in a)
        self.assertEqual(kinds['deleted'], 100)
        self.assertEqual(kinds['matchable'], 500)
        self.assertEqual(kinds['no_truth'], 0)
        self.assertEqual(len(set(a)), len(a))
        strata = Counter(sample.stratum(self.feats[m]) for m in a if self.labels[m].kind != 'deleted')
        self.assertGreater(len(strata), 4)

    def test_sample_small_takes_all(self):
        lab = {k: v for k, v in list(self.labels.items())[:30]}
        got = sample.stratified(lab, self.feats, seed=1)
        self.assertEqual(sorted(got), sorted(k for k, v in lab.items() if v.kind in ('matchable', 'changed',
                                                                                         'deleted')))


class SchemaTests(unittest.TestCase):
    def rep(self):
        p = pair('evaluation', dexora=counts(correct=1, matchable=1))
        agg = report.aggregate([p])
        return {'schema': report.SCHEMA_VERSION, 'kind': 'corpus', 'pairs': [p], 'aggregate': agg,
                'gates': report.gates(agg, CORPUS), 'verdict': 'NO-GO', 'timing': {}}

    def test_report_validate_accepts_and_rejects_extra_key(self):
        rep = self.rep()
        report.validate(rep)
        with self.assertRaises(ValueError):
            report.validate(dict(rep, extra=1))
        bad = copy.deepcopy(rep); del bad['pairs'][0]['seed']
        with self.assertRaises(ValueError):
            report.validate(bad)
        bad = copy.deepcopy(rep); bad['pairs'][0]['counts']['dexora']['bonus'] = 1
        with self.assertRaises(ValueError):
            report.validate(bad)

    def test_render_markdown(self):
        md = report.render_markdown(self.rep())
        self.assertIn('| dexora |', md)
        self.assertIn('NO-GO', md)
        json.dumps(self.rep())


if __name__ == '__main__':
    unittest.main()
