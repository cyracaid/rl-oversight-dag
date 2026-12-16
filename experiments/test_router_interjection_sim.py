import unittest

import router_interjection_sim as sim


class RouterInterjectionSimTest(unittest.TestCase):
    def test_projects_are_deterministic(self):
        a, b = sim.make_project(3), sim.make_project(3)
        self.assertEqual(a.base, b.base)
        self.assertEqual(a.t_done, b.t_done)

    def test_silent_never_interjects_and_budget_is_respected(self):
        p = sim.make_project(5)
        pol = sim.policies()
        self.assertEqual(sim.run(p, 'silent', pol['silent'], 0.0, 8)['interjections'], 0)
        for name in ('reactive', 'confidence', 'gain_now', 'anticipatory'):
            r = sim.run(sim.make_project(5), name, pol[name], 0.0, 3)
            self.assertLessEqual(r['interjections'], 3)
            self.assertLessEqual(r['hits'] + r['false_alarms'], r['interjections'])

    def test_runs_are_repeatable(self):
        pol = sim.policies()
        r1 = sim.run(sim.make_project(7), 'anticipatory', pol['anticipatory'], 0.3, 8)
        r2 = sim.run(sim.make_project(7), 'anticipatory', pol['anticipatory'], 0.3, 8)
        self.assertEqual(r1, r2)

    def test_fixing_an_item_never_adds_sink_errors(self):
        pol = sim.policies()
        for seed in range(10):
            silent = sim.run(sim.make_project(seed), 'silent', pol['silent'], 0.0, 8)['sink_errors']
            gain = sim.run(sim.make_project(seed), 'gain_now', pol['gain_now'], 0.0, 8)['sink_errors']
            self.assertLessEqual(gain, silent)

    def test_ablation_covers_every_signal_subset(self):
        names = set(sim.policies())
        self.assertIn('anticipatory', names)
        for s in sim.SIGNALS:
            self.assertIn('gain_now+' + s, names)


if __name__ == '__main__':
    unittest.main()
