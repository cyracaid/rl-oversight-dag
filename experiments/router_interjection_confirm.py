"""Frozen confirmation run for the router interjection study.

See ROUTER_INTERJECTION_CONFIRM_PROTOCOL.md. Run:
python3 experiments/router_interjection_confirm.py --out runs/router-interjection-confirm-v1
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

import router_interjection_sim as sim

POLICIES = {
    'silent': {}, 'reactive': {},
    'confidence': dict(conf=True),
    'gain_now': dict(conf=True, harm=True),
    'gain_now+owner': sim.anticipatory('owner'),
    'gain_now+time': sim.anticipatory('time'),
    'gain_now+escalation+time': sim.anticipatory('escalation', 'time'),
    'gain_now+history': sim.anticipatory('history'),
    'gain_now+history+time': sim.anticipatory('history', 'time'),
    'anticipatory': sim.anticipatory('owner', 'escalation', 'time'),
}
HYPOTHESES = [
    ('H1', 'gain_now', 'confidence'),
    ('H2', 'gain_now+time', 'gain_now'),
    ('H3', 'gain_now+history', 'gain_now'),
    ('H4', 'gain_now+history+time', 'gain_now+time'),
    ('H5', 'gain_now+owner', 'gain_now'),
]
SETTINGS = {k: dict(v, history_projects=sim.HISTORY_PROJECTS) for k, v in sim.SETTINGS.items()}


def boot_p(a, b, n=4000):
    d = np.asarray(a, float) - np.asarray(b, float)
    rng = np.random.default_rng(sim.BOOTSTRAP_SEED)
    m = d[rng.integers(0, len(d), (n, len(d)))].mean(1)
    p = 2 * min((m >= 0).mean(), (m <= 0).mean())
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)), float(max(p, 1 / n))


def holm(pvals, alpha=0.05):
    order = sorted(range(len(pvals)), key=pvals.__getitem__)
    reject, m = [False] * len(pvals), len(pvals)
    for rank, i in enumerate(order):
        if pvals[i] > alpha / (m - rank):
            break
        reject[i] = True
    return reject


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    ap.add_argument('--test', type=int, default=500)
    a = ap.parse_args(argv)
    dev_seeds, test_seeds = range(1000, 1100), range(3000, 3000 + a.test)
    report = {}
    for cost in (0.0, 0.25):
        for sname, mk in SETTINGS.items():
            dev = [sim.make_project(s, **mk) for s in dev_seeds]
            test = [sim.make_project(s, **mk) for s in test_seeds]
            rows, per = {}, {}
            for name, spec in POLICIES.items():
                th = sim.tune(dev, name, spec, 8, cost)
                rs = sim.evaluate(test, name, spec, th, 8)
                per[name] = [sim.loss(r, cost) for r in rs]
                n_int = sum(r['interjections'] for r in rs)
                rows[name] = dict(theta=th, loss=float(np.mean(per[name])),
                                  sink_errors=float(np.mean([r['sink_errors'] for r in rs])),
                                  interjections=n_int / len(rs),
                                  precision=sum(r['hits'] for r in rs) / max(n_int, 1),
                                  false_alarms=sum(r['false_alarms'] for r in rs) / len(rs))
            tests = {h: boot_p(per[x], per[y]) for h, x, y in HYPOTHESES}
            report[f'cost={cost:g}/{sname}'] = dict(rows=rows, tests=tests)
            print(f'\n== cost={cost:g} {sname}')
            for name, r in rows.items():
                print(f"{name:26s} th={r['theta']:.2f} loss={r['loss']:.3f} sink={r['sink_errors']:.3f} "
                      f"prec={r['precision']:.2f} fa={r['false_alarms']:.2f}")
    keys = [(k, h) for k in report if k.startswith('cost=0/') for h, _, _ in HYPOTHESES]
    rej = holm([report[k]['tests'][h][3] for k, h in keys])
    print('\n== primary tests, Holm over 15')
    holm_table = []
    for (k, h), r in zip(keys, rej):
        m, lo, hi, p = report[k]['tests'][h]
        holm_table.append(dict(setting=k, hypothesis=h, diff=m, ci=[lo, hi], p=p, holm_reject=r))
        print(f'{k:22s} {h} {m:+.3f} [{lo:+.3f}, {hi:+.3f}] p={p:.4f} {"REJECT" if r else ""}')
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        here = Path(__file__).parent
        meta = dict(dev_seeds=[1000, 1099], test_seeds=[3000, 3000 + a.test - 1], budget=8,
                    history_projects=sim.HISTORY_PROJECTS,
                    sha256={f: hashlib.sha256((here / f).read_bytes()).hexdigest() for f in
                            ('router_interjection_sim.py', 'router_interjection_confirm.py',
                             'ROUTER_INTERJECTION_CONFIRM_PROTOCOL.md')})
        (out / 'results.json').write_text(json.dumps(dict(meta=meta, report=report, holm=holm_table), indent=1))


if __name__ == '__main__':
    main()
