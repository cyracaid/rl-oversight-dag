"""Tests for expert_scaling.py.

Hand-made curves and graphs, and seeds 7000-7099 only. Those are not benchmark test graphs
(90000-99999), not the protocol's graphs (95000-95199) and not the graph_scale seeds the protocol
uses (1-5, 1001-1200), so running the tests reveals no protocol quantity.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import expert_scaling as es
from dag_role3 import DAG, generate_graph, sample_episode
from dag_role3.environment import EpisodeSnapshot


def quiet(*_):
    pass


def step_cell(family, n, graphs, drop_at, start=10):
    """Every graph and policy: `start` sink errors until `drop_at` reviews, none afterwards."""
    cap = es.budget_cap(n)
    curve = np.where(np.arange(cap + 1) < drop_at, start, 0).astype(np.int32)
    curves = {p: np.tile(curve, (graphs, 1)) for p in es.POLICIES}
    curves['none'] = np.full((graphs, cap + 1), start, np.int32)
    return es.Cell(family, n, list(range(7000, 7000 + graphs)), np.full(graphs, 20.0), curves)


def random_cell(family, n, graphs, rng, tie=()):
    """Random non-increasing curves; policies named in `tie` share one set of curves."""
    cap = es.budget_cap(n)
    start = rng.integers(5, 30, size=(graphs, 1))

    def draw():
        drops = rng.random((graphs, cap)) < 0.6
        return np.maximum(start - np.cumsum(np.c_[np.zeros((graphs, 1)), drops], axis=1), 0).astype(np.int32)
    shared = draw()
    curves = {p: (shared if p in tie else draw()) for p in es.POLICIES}
    curves['none'] = np.repeat(start, cap + 1, axis=1).astype(np.int32)
    return es.Cell(family, n, list(range(7000, 7000 + graphs)), np.full(graphs, 40.0), curves)


class QuantityTest(unittest.TestCase):
    def test_b_star_on_a_hand_written_curve(self):
        sums = [10, 8, 5, 5, 1]
        self.assertEqual(es.b_star(sums, 0.5), 2)        # reaches the target exactly
        self.assertEqual(es.b_star(sums, 0.7), 4)
        self.assertIsNone(es.b_star(sums, 0.95))         # censored
        self.assertIsNone(es.b_star([0, 0, 0], 0.5))     # nothing to remove
        rows = es.b_star_rows(np.array([sums, [10, 10, 10, 10, 10]], float), 0.5)
        self.assertEqual(rows[0], 2)
        self.assertTrue(np.isnan(rows[1]))

    def test_caught_is_a_ratio_of_sums_and_keeps_error_free_graphs(self):
        curves = np.array([[4, 2, 1], [0, 0, 0]], float)      # the second graph has no errors at all
        np.testing.assert_allclose(es.caught(curves.sum(axis=0)), [0.0, 0.5, 0.75])

    def test_slope_recovers_proportional_and_square_root_budgets(self):
        log_n = np.log(np.array(es.SIZES, float))
        self.assertAlmostEqual(float(es.slope(log_n, np.log(0.05 * np.array(es.SIZES)))), 1.0)
        self.assertAlmostEqual(float(es.slope(log_n, 0.5 * log_n + 1.0)), 0.5)
        rows = es.slope(log_n, np.stack([log_n, np.r_[log_n[:-1], np.nan]]))
        self.assertAlmostEqual(float(rows[0]), 1.0)
        self.assertTrue(np.isnan(rows[1]))

    def test_interval_is_censored_when_too_many_replicates_are_undefined(self):
        values = np.arange(100, dtype=float)
        ok, bad = values.copy(), values.copy()
        ok[:5], bad[:6] = np.nan, np.nan
        self.assertIn('lo', es.interval(ok))
        self.assertEqual(es.interval(bad), dict(censored=True, censored_share=0.06))
        self.assertTrue(es.estimate(None, values)['censored'])

    def test_budget_for_a_fraction_rounds_halves_up(self):
        self.assertEqual([es.at_fraction(f, 100) for f in es.FRACTIONS], [3, 5, 10, 20, 40])
        self.assertEqual(es.at_fraction(0.025, 500), 13)
        self.assertEqual([es.budget_cap(n) for n in es.SIZES], [40, 80, 200, 400, 800])

    def test_verdicts_follow_the_protocol_rules(self):
        self.assertEqual(es.law_verdict(dict(lo=0.95, hi=1.05)), 'proportional')
        self.assertEqual(es.law_verdict(dict(lo=0.60, hi=0.85)), 'sublinear')
        self.assertEqual(es.law_verdict(dict(lo=1.15, hi=1.40)), 'superlinear')
        self.assertEqual(es.law_verdict(dict(lo=0.85, hi=1.05)), 'not determined')
        self.assertEqual(es.law_verdict(dict(censored=True)), 'censored')
        self.assertEqual(es.sign_verdict(dict(lo=0.1, hi=0.3), 'up', 'down', 'flat'), 'up')
        self.assertEqual(es.sign_verdict(dict(lo=-0.3, hi=-0.1), 'up', 'down', 'flat'), 'down')
        self.assertEqual(es.sign_verdict(dict(lo=-0.1, hi=0.1), 'up', 'down', 'flat'), 'flat')
        self.assertEqual(es.every_size_verdict([dict(lo=1.1, hi=2.0), dict(lo=1.3, hi=1.9)]), 'reduces the budget')
        self.assertEqual(es.every_size_verdict([dict(lo=1.1, hi=2.0), dict(lo=0.9, hi=1.9)]), 'not determined')
        self.assertEqual(es.every_size_verdict([dict(lo=1.1, hi=2.0), dict(censored=True)]), 'censored')


class AnalysisTest(unittest.TestCase):
    CFG = es.Config(families=('ba',), sizes=(100, 400), graph_seeds=tuple(range(7000, 7012)), reps=200,
                    fixed_budgets=(20,), rule_size=400, rule_budget=20, fixed_rule_sizes=(100, 400))

    def analyse(self, cells):
        return es.analyse(cells, self.CFG)['ba']

    def test_budget_proportional_to_size_is_called_proportional(self):
        out = self.analyse({('ba', n): step_cell('ba', n, 12, drop_at=n // 10) for n in (100, 400)})
        for policy in ('confidence', 'marginal'):
            law = out['rules']['scaling_law'][policy]
            self.assertAlmostEqual(law['value'], 1.0)
            self.assertEqual(law['verdict'], 'proportional')
        star = out['cells']['400']['policies']['marginal']['b_star']['0.5']
        self.assertEqual((star['value'], star['fraction']), (40, 0.1))

    def test_square_root_budget_is_called_sublinear(self):
        out = self.analyse({('ba', 100): step_cell('ba', 100, 12, 10), ('ba', 400): step_cell('ba', 400, 12, 20)})
        law = out['rules']['scaling_law']['marginal']
        self.assertAlmostEqual(law['value'], 0.5)
        self.assertEqual(law['verdict'], 'sublinear')

    def test_a_target_that_is_never_reached_is_censored(self):
        cells = {('ba', n): step_cell('ba', n, 12, drop_at=es.budget_cap(n) + 1) for n in (100, 400)}
        out = self.analyse(cells)
        self.assertEqual(out['rules']['scaling_law']['marginal']['verdict'], 'censored')
        self.assertEqual(out['rules']['amplification']['reduces_budget'], 'censored')
        self.assertIsNone(out['cells']['100']['policies']['marginal']['b_star']['0.5']['fraction'])

    def test_a_statement_about_the_simulator_needs_every_family_to_agree(self):
        def family(law, gain):
            return dict(rules=dict(scaling_law=dict(marginal=dict(verdict=law)),
                                   amplification=dict(reduces_budget='not determined', changes_with_size='censored'),
                                   replication=dict(verdict=gain)))
        got = es.overall(dict(ba=family('sublinear', 'replicates'), er=family('proportional', 'replicates')))
        self.assertEqual(got, {'scaling law, marginal': 'families disagree', 'amplification': 'not determined',
                               'amplification with size': 'censored', 'replication': 'replicates'})

    def test_bootstrap_is_deterministic_and_keeps_policies_paired(self):
        def cells():
            rng = np.random.default_rng(7)
            return {('ba', n): random_cell('ba', n, 12, rng, tie=('confidence', 'marginal')) for n in (100, 400)}
        first, second = self.analyse(cells()), self.analyse(cells())
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))
        # identical curves for the two policies: resampling graphs can never separate them
        for n in ('100', '400'):
            for est in first['delta'][n].values():
                self.assertEqual((est['value'], est['lo'], est['hi']), (0.0, 0.0, 0.0))
            ratio = first['amplification']['0.5']['by_size'][n]['marginal_over_confidence']
            self.assertEqual((ratio['value'], ratio['lo'], ratio['hi']), (1.0, 1.0, 1.0))
        self.assertEqual(first['rules']['amplification']['reduces_budget'], 'not determined')
        self.assertEqual(first['rules']['replication']['verdict'], 'not replicated')
        self.assertEqual(first['rules']['replication']['ties'], 12)


class ReplayTest(unittest.TestCase):
    def chain(self, uniforms):
        graph = DAG(((), (0,), (1,)), (0, 0, 0), (0.2,))
        edges = {(0, 1): True, (1, 2): True}
        snapshot = EpisodeSnapshot((True, False, False), edges, {e: 0.6 for e in edges}, (0.5, 0.5, 0.5), uniforms, 1)
        return graph, snapshot

    def test_reviewing_an_inherited_error_does_not_repair_it(self):
        graph, snapshot = self.chain((0.5, 0.5, 0.5))
        self.assertEqual(es.replay(graph, snapshot, [2, 0]), [1, 1, 0])

    def test_a_missed_review_changes_nothing(self):
        graph, snapshot = self.chain((0.95, 0.5, 0.5))
        self.assertEqual(es.replay(graph, snapshot, [0, 1]), [1, 1, 1])

    def test_replay_matches_the_policy_result_short_runs_and_the_environment_trace(self):
        for family in es.FAMILIES:
            _, n, _, sinks, curves, mismatches = es.episode((family, 100, 7000))
            self.assertEqual(mismatches, 0)
            self.assertEqual({len(c) for c in curves.values()}, {41})
            self.assertGreater(sinks, 0)
            count, bad = es.prefix_task((family, 100, 7000, (5, 20)))
            self.assertEqual(bad, [])
            self.assertEqual(count, len(es.POLICIES) * 2 + len(es.POLICIES) - 1)

    def test_generators_at_500_are_the_published_defaults(self):
        for family in es.FAMILIES:
            self.assertEqual(es.make_graph(family, 7001, 500).parents, generate_graph(family, 7001).parents)

    def test_local_structure_does_not_depend_on_size(self):
        for n in (200, 1000):
            self.assertAlmostEqual(es.make_graph('ba', 7002, n).edge_count / n, 3, delta=0.1)
            self.assertAlmostEqual(es.make_graph('er', 7002, n).edge_count / n, 3.75, delta=0.6)
        sample_episode(es.make_graph('modular', 7002, 200), 27002)     # 4 clusters of 50 builds and samples


class GateTest(unittest.TestCase):
    def test_gate_passes_on_a_matching_reference_and_fails_on_one_changed_value(self):
        seeds = (7003, 7004)
        reference = {('ba', seed, policy): value for _, seed, _, got in map(es.gate_task, [('ba', s) for s in seeds])
                     for policy, value in got.items()}
        done = es.gate_benchmark(reference, map, seeds=seeds, families=('ba',), log=quiet)
        self.assertEqual(done, dict(benchmark_episodes=len(seeds) * len(es.RULES)))
        reference['ba', 7004, 'marginal'] += 1
        with self.assertRaises(SystemExit):
            es.gate_benchmark(reference, map, seeds=seeds, families=('ba',), log=quiet)

    def test_frozen_reference_covers_the_gate(self):
        reference = es.read_v3()
        self.assertEqual(sum(1 for f, s, p in reference if f in es.PUBLISHED_TABLE and s in es.GATE_SEEDS), 1800)


class PartCTest(unittest.TestCase):
    def setUp(self):
        saved = (es.gs.N, es.gs.BUDGET)
        es.gs.N, es.gs.BUDGET = 60, 6          # a small graph; restored after each test
        self.addCleanup(lambda: setattr(es.gs, 'N', saved[0]) or setattr(es.gs, 'BUDGET', saved[1]))

    def test_instrumented_belief_loop_equals_run_family_on_a_small_graph(self):
        for family in es.FAMILIES:
            for seed in (7005, 7006):
                errors, distinct, flags, unexplained = es.belief_trace(family, seed)
                self.assertEqual(errors, es.gs.run_family(family, seed)['belief_greedy'], (family, seed))
                self.assertEqual((len(distinct), len(flags)), (6, 6))
                self.assertTrue(all(1 <= d <= es.gs.N_PARTICLES for d in distinct))
                self.assertEqual(distinct, sorted(distinct, reverse=True))   # resampling never adds a particle
                self.assertGreaterEqual(unexplained, 0)

    def test_distinct_particles_counts_columns(self):
        belief = SimpleNamespace(B=np.array([[1, 1, 0, 0], [0, 0, 0, 1]], bool), C=np.array([[1, 1, 1, 1]], bool))
        self.assertEqual(es.distinct_particles(belief), 3)
        self.assertEqual(es.distinct_particles(SimpleNamespace(B=belief.B, C=np.zeros((0, 4), bool))), 3)

    def test_part_c_summary_accounts_for_every_seed(self):
        cfg = es.Config(families=('ba',), confirm_seeds=tuple(range(7010, 7016)), reps=100)
        out = es.part_c(cfg, map, log=quiet)['ba']
        diff = out['threshold_minus_belief']
        self.assertEqual(diff['belief_lower'] + diff['ties'] + diff['threshold_lower'], 6)
        self.assertIn(out['verdict'], ('stands', 'not supported'))
        self.assertEqual(len(out['distinct_particles']['median_after_review']), 6)
        self.assertIsNone(out['distinct_particles']['after_tenth_flag'])     # six reviews cannot give ten flags
        json.dumps(out)

    def test_table_gate_refuses_a_changed_setting(self):
        with self.assertRaises(SystemExit):
            es.gate_table(map, log=quiet)


class FreezeGuardTest(unittest.TestCase):
    def test_protocol_must_be_committed_and_unchanged(self):
        saved = (es.HERE, es.PROTOCOL)
        self.addCleanup(lambda: setattr(es, 'HERE', saved[0]) or setattr(es, 'PROTOCOL', saved[1]))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()

            def git(*args):
                subprocess.run(['git', '-c', 'user.name=test', '-c', 'user.email=test@example.invalid', *args],
                               cwd=root, check=True, capture_output=True)
            es.HERE = root / 'experiments'
            es.PROTOCOL = es.HERE / 'EXPERT_SCALING_PROTOCOL.md'
            es.HERE.mkdir()
            es.PROTOCOL.write_text('draft\n')
            git('init', '-q')
            with self.assertRaises(SystemExit):          # untracked
                es.protocol_commit()
            git('add', '.')
            git('commit', '-q', '-m', 'freeze')
            self.assertRegex(es.protocol_commit(), r'^[0-9a-f]{40}$')
            es.PROTOCOL.write_text('edited after the freeze\n')
            with self.assertRaises(SystemExit):          # modified
                es.protocol_commit()

    def test_existing_output_directory_is_refused_before_anything_runs(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(SystemExit) as raised:
            es.main(['--out', tmp])
        self.assertIn('must be new', str(raised.exception))


class StudyTest(unittest.TestCase):
    def test_study_runs_end_to_end_on_unrelated_seeds(self):
        cfg = es.Config(sizes=(100, 200), graph_seeds=tuple(range(7020, 7026)), reps=100, fixed_budgets=(20, 50),
                        rule_size=200, rule_budget=20, fixed_rule_sizes=(100, 200), prefix_graphs=2,
                        prefix_budgets=(5, 20))
        results, cells = es.study(cfg, map, log=quiet, run_part_c=False)
        self.assertEqual(results['hard_checks']['episodes'], 3 * 2 * 6 * len(es.POLICIES))
        self.assertGreater(results['hard_checks']['prefix_and_trace_comparisons'], 0)
        for family in es.FAMILIES:
            out = results['families'][family]
            self.assertEqual(set(out['rules']), {'scaling_law', 'amplification', 'fixed_budget',
                                                 'gain_shrinks_with_budget', 'replication'})
            self.assertEqual(set(out['fixed_budget']['50']), {'200'})      # 50 reviews exceed the cap at 100 nodes
            for n in ('100', '200'):
                for policy in es.POLICIES:
                    grid = out['cells'][n]['policies'][policy]['caught_grid']
                    self.assertEqual(grid[0], 0.0)
                    self.assertEqual(grid, sorted(grid))
                self.assertEqual(set(out['cells'][n]['policies']['none']['caught_grid']), {0.0})
        self.assertEqual(set(results['overall']), set(es.rule_verdicts(results['families']['ba']['rules'])))
        self.assertEqual(len(results['overall']), 7)
        json.loads(json.dumps(results))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'run'                     # save() creates it, as the full run does
            meta = es.run_meta('0' * 40, cfg, dict(benchmark_episodes=0), 1.4)
            es.save(out, meta, results, cells, cfg, ['first line', 'second line'])
            self.assertEqual(sorted(p.name for p in out.iterdir()),
                             ['budget_curves.png', 'budget_needed.png', 'curves.npz', 'fixed_budget.png',
                              'results.json', 'run.log'])
            self.assertTrue(all(p.stat().st_size > 10_000 for p in out.glob('*.png')))
            written = json.loads((out / 'results.json').read_text())
            self.assertEqual(written['meta']['protocol_commit'], '0' * 40)
            self.assertEqual(len(written['meta']['sha256']), 7)
            self.assertEqual(written['families'], json.loads(json.dumps(results['families'])))
            self.assertEqual((out / 'run.log').read_text(), 'first line\nsecond line\n')
            saved = np.load(out / 'curves.npz')
            self.assertEqual(saved['ba/100/marginal'].shape, (6, 41))
            np.testing.assert_array_equal(saved['ba/200/seeds'], np.arange(7020, 7026))


if __name__ == '__main__':
    unittest.main()
