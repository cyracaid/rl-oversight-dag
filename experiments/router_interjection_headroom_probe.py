"""Post-hoc probes for the headroom diagnostic. Not part of the frozen protocol.

1. How often is an item flagged after one of its children has already finished? That is the only
   case in which the corrected re-scoring (R2) can differ from no re-scoring (R0).
2. Owner signal with the coded re-scoring minus owner signal without re-scoring, from the saved
   per-project arrays (not a pre-specified contrast).

Run after the main study:
python3 experiments/router_interjection_headroom_probe.py
"""
from __future__ import annotations

import json
from pathlib import Path

import router_interjection_confirm as confirm
import router_interjection_headroom as hr
import router_interjection_sim as sim

RESULTS = Path(__file__).resolve().parents[1] / 'runs/router-interjection-headroom-v1/results.json'


class Probe(hr.DiagRouter):
    def __init__(self, p, cell, theta, stats):
        super().__init__(p, cell, theta)
        self.stats = stats

    def learn(self, i, flagged, t):
        st = self.stats
        st['reviews'] += 1
        if flagged:
            st['flags'] += 1
            kids = [v for v in self.p.g.children[i] if self.p.t_done[v] <= t]
            st['flags_after_a_child_finished'] += bool(kids)
            st['such_children_unreviewed'] += sum(v not in self.reviewed for v in kids)
        super().learn(i, flagged, t)


def main():
    res = json.loads(RESULTS.read_text())['settings']
    print('== flags after a child finished (test projects, tuned thresholds)')
    for sname, mk in confirm.SETTINGS.items():
        for cell in (hr.Cell(), hr.Cell(time=True)):
            stats = dict(reviews=0, flags=0, flags_after_a_child_finished=0, such_children_unreviewed=0)
            for seed in hr.TEST_SEEDS:
                p = sim.make_project(seed, **mk)
                hr.run(p, Probe(p, cell, res[sname]['cells'][cell.name]['theta'], stats))
            print(f'{sname:12s} {cell.name:16s} {stats}')
    print('\n== owner signal: coded re-scoring minus no re-scoring (post hoc)')
    for sname in confirm.SETTINGS:
        for tm in ('notime', 'time'):
            per = res[sname]['per_project']
            m, lo, hi = sim.paired_ci(per[f'owner/R1/{tm}'], per[f'owner/R0/{tm}'])
            print(f'{sname:12s} {tm:7s} {m:+.3f} [{lo:+.3f}, {hi:+.3f}]')


if __name__ == '__main__':
    main()
