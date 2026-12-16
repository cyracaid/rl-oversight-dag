"""Tests for router_interjection_headroom.py.

Seeds 7000+ are used on purpose: they are neither development (1000-1099), nor test (2000-2299,
3000-3499), nor reserved (4000-4499) projects, so running the tests reveals no protocol quantity.
"""
import json
import unittest
from types import SimpleNamespace

import router_interjection_confirm as confirm
import router_interjection_headroom as hr
import router_interjection_sim as sim

SEEDS = range(7000, 7008)
KEYS = ('sink_errors', 'interjections', 'hits', 'false_alarms')


def tiny(parents, t_done, base, uniform, sinks):
    """A hand-built project: every edge propagates, one owner, one item type."""
    n = len(parents)
    g = SimpleNamespace(n=n, parents=parents, topo=list(range(n)), sinks=sinks,
                        rates=(0.15,), types=[0] * n)
    edges = [(u, v) for v, ps in enumerate(parents) for u in ps]
    return sim.Project(seed=1, g=g, t_done=t_done, owner=[0] * n, q={e: 0.6 for e in edges},
                       coin={e: True for e in edges}, base=base, conf_noise=[0.0] * n,
                       uniform=uniform, horizon=max(t_done) + 1)


class ReproductionTest(unittest.TestCase):
    """The subclass and the copied run loop must agree with the simulator, project by project."""

    def check(self, cell, policy, spec):
        for sname, mk in confirm.SETTINGS.items():
            for seed in SEEDS:
                for theta in (0.0, 0.4):
                    p = sim.make_project(seed, **mk)
                    want = sim.run(p, policy, spec, theta, hr.BUDGET)
                    got = hr.run(p, hr.DiagRouter(p, cell, theta))
                    self.assertEqual([got[k] for k in KEYS], [want[k] for k in KEYS], (sname, seed, theta))

    def test_no_signal_without_rescoring_is_gain_now(self):
        self.check(hr.Cell(), 'gain_now', dict(conf=True, harm=True))
        self.check(hr.Cell(time=True), 'gain_now+time', sim.anticipatory('time'))

    def test_signals_with_coded_rescoring_are_the_confirmed_policies(self):
        self.check(hr.Cell('owner', 'R1'), 'gain_now+owner', sim.anticipatory('owner'))
        self.check(hr.Cell('history', 'R1'), 'gain_now+history', sim.anticipatory('history'))
        self.check(hr.Cell('history', 'R1', True), 'gain_now+history+time', sim.anticipatory('history', 'time'))

    def test_gate_cells_cover_the_protocol_list(self):
        self.assertEqual(set(hr.GATE), {'gain_now', 'gain_now+time', 'gain_now+owner', 'gain_now+history',
                                        'gain_now+history+time'})
        self.assertEqual(len({c.name for c in hr.CELLS}), 18)


class RescoringTest(unittest.TestCase):
    def chain(self):
        return tiny(parents=[[], [0], [1]], t_done=[0, 1, 2], base=[True, False, False],
                    uniform=[0.0, 0.0, 0.0], sinks=[2])

    def parent_flagged(self, rescoring, flag_step):
        p = self.chain()
        r = hr.DiagRouter(p, hr.Cell(rescoring=rescoring), 0.0)
        r.observe_finish(0, True, 0)
        if flag_step == 0:          # reviewed before the child finishes at step 1
            r.learn(0, True, 0)
        r.observe_finish(1, flag_step != 0, 1)
        if flag_step == 1:          # reviewed after the child finished on the wrong parent
            r.learn(0, True, 1)
        return r.prior(1, 1)

    def test_parent_flagged_after_child_finished(self):
        self.assertAlmostEqual(self.parent_flagged('R2', 1), 1 - 0.85 * (1 - 1.0 * 0.6))
        self.assertAlmostEqual(self.parent_flagged('R1', 1), 1 - 0.85 * (1 - 0.02 * 0.6))

    def test_parent_flagged_before_child_finished(self):
        for rescoring in ('R1', 'R2'):
            self.assertAlmostEqual(self.parent_flagged(rescoring, 0), 1 - 0.85 * (1 - 0.02 * 0.6))

    def test_corrected_rescoring_only_differs_after_a_flag(self):
        p = self.chain()
        a, b = hr.DiagRouter(p, hr.Cell(rescoring='R1'), 0.0), hr.DiagRouter(p, hr.Cell(rescoring='R2'), 0.0)
        for r in (a, b):
            r.observe_finish(0, True, 0)
            r.observe_finish(1, True, 1)
            r.learn(0, False, 1)   # reviewed, nothing flagged
        self.assertEqual(a.prior(1, 1), b.prior(1, 1))


class OracleTest(unittest.TestCase):
    def test_oracle_never_raises_a_false_alarm(self):
        for seed in SEEDS:
            p = sim.make_project(seed, **confirm.SETTINGS['drift_owner'])
            r = hr.run(p, hr.DiagRouter(p, hr.L1, 0.0))
            self.assertEqual(r['false_alarms'], 0)
            self.assertLessEqual(r['interjections'], hr.BUDGET)


class HindsightTest(unittest.TestCase):
    def four(self, uniform):
        # roots 0 and 1 are wrong at step 0; sink 2 builds on 0 and sink 3 on 1 at step 1
        return tiny(parents=[[], [], [0], [1]], t_done=[0, 0, 1, 1], base=[True, True, False, False],
                    uniform=uniform, sinks=[2, 3])

    def test_known_optimum_needs_the_right_order(self):
        # sink 3 cannot be caught, so root 1 must go first and sink 2 is repaired afterwards
        p = self.four([0.0, 0.0, 0.0, 0.95])
        h = hr.hindsight(p)
        self.assertEqual((h['value'], h['fixes'], h['proven']), (0, {0: [1], 1: [2]}, True))
        self.assertEqual(hr.hindsight(p, budget=1)['value'], 1)
        self.assertEqual(hr.hindsight(p, slot=False)['value'], 0)

    def test_uncatchable_root_and_sink_leave_one_error(self):
        p = self.four([0.0, 0.95, 0.0, 0.95])
        self.assertEqual(hr.hindsight(p)['value'], 1)
        self.assertEqual(hr.hindsight(p, slot=False, budget=None)['value'], 1)

    def test_nothing_catchable(self):
        p = self.four([0.95] * 4)
        self.assertEqual(hr.hindsight(p), dict(value=2, fixes={}, proven=True))

    def test_replay_bound_and_relaxations(self):
        mk = confirm.SETTINGS['drift_owner']
        for seed in range(7000, 7020):
            p = sim.make_project(seed, **mk)
            h = hr.hindsight(p)
            self.assertTrue(h['proven'])
            replay = hr.run(p, hr.ScheduleRouter({t: items[0] for t, items in h['fixes'].items()}))
            self.assertEqual(replay['sink_errors'], h['value'])
            self.assertLessEqual(replay['interjections'], hr.BUDGET)
            self.assertEqual(hr.evaluate_schedule(p, h['fixes']), h['value'])
            for cell in (hr.L0, hr.L1):
                self.assertLessEqual(h['value'], hr.run(p, hr.DiagRouter(p, cell, 0.4))['sink_errors'])
            for kw in (dict(slot=False), dict(budget=None)):
                relaxed = hr.hindsight(p, **kw)
                self.assertLessEqual(relaxed['value'], h['value'])
                self.assertEqual(hr.evaluate_schedule(p, relaxed['fixes']), relaxed['value'])


class StudyTest(unittest.TestCase):
    def test_study_runs_end_to_end_on_unrelated_seeds(self):
        settings = {'drift_owner': confirm.SETTINGS['drift_owner']}
        out = hr.study(settings, range(7100, 7103), range(7000, 7006), log=lambda *a: None)
        s = out['settings']['drift_owner']
        self.assertEqual(len(s['cells']), 19)
        self.assertEqual(out['hard_checks']['violations'], [])
        self.assertLess(s['contrasts']['time_off']['identity_gap'], 1e-12)
        self.assertEqual(set(out['decision_rules']), {'A1_stop_all_new_policies', 'A2_drop_rollout_and_learned',
                                                      'A3_demote_belief_completion'})
        self.assertGreaterEqual(s['ladder']['G_total']['diff'], 0)
        json.dumps(out)


if __name__ == '__main__':
    unittest.main()
