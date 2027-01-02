"""Online single-alert trial on Who&When (ICML'25, MIT): when should an observer speak up?

Data is read in place (default ~/Documents/benchmarks/who_and_when, the two parquet files
from huggingface.co/datasets/Kevin355/Who_and_When). Nothing from the logs is written out:
only aggregate rates.

Each log is a failed multi-agent run with a labelled decisive error step m and the agent
responsible. An observer reads the log step by step and may raise one alert. The decision
is online: at step s it sees steps 0..s only.

Outcome per log:
  timely  alert at step m..m+2 (the mistake has happened, little has been built on it)
  exact   alert at step m (the paper's step-level accuracy, here under online constraints)
  early   alert before m (a false alarm)
  late    alert after m+2
  none    no alert
Preventable share = (steps after the alert) / (steps after m) for timely alerts, 0 otherwise.

Signals (no model calls; a keyword suspicion score stands in for an LLM judge):
  confidence  suspicion of the step text (error, unable, assume, placeholder, ...)
  gain_now    suspicion x share of the run still to come (early mistakes reach more)
  escalation  + bonus when suspicion rose over the last two steps
  history     + log-odds that this speaker is the decisive agent, learned on the other folds
              (the cross-run "who tends to fail" prior a Personal Router could keep)
Thresholds are tuned on training folds (5-fold, by log) and applied to the held-out fold.

Run: python3 experiments/router_whowhen_trial.py [--data DIR] [--out runs/router-whowhen-v1]
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np

SUSPICION = [
    (r'\berror\b|exception|traceback|failed|failure', 1.0),
    (r'unable to|cannot|can\'t|could not|couldn\'t|not able', 1.0),
    (r'not found|no results|no relevant|404|timed? ?out|access denied|blocked', 1.0),
    (r'\bassum(e|ing|ption)|hypothetical|placeholder|for example|e\.g\.|mock|dummy|simulat', 1.2),
    (r'approximately|estimate|roughly|likely|probably|seems', 0.6),
    (r'sorry|apolog', 0.8),
]
TOL = 2
BOOT_SEED = 20261216


def speaker(entry):
    name = entry.get('name') or entry.get('role') or ''
    return re.split(r'\s*\(', str(name))[0].strip().lower()


def load(data_dir):
    import pandas as pd
    logs = []
    for f, src in (('Algorithm-Generated.parquet', 'algo'), ('Hand-Crafted.parquet', 'hand')):
        d = pd.read_parquet(Path(data_dir) / f)
        for _, r in d.iterrows():
            hist = list(r['history'])
            steps = [dict(speaker=speaker(e), raw=suspicion(str(e.get('content', '')).lower())) for e in hist]
            m = int(r['mistake_step'])
            if 0 <= m < len(steps):
                logs.append(dict(src=src, steps=steps, m=m, agent=str(r['mistake_agent']).strip().lower()))
    return logs


def suspicion(text):
    s = sum(w for pat, w in SUSPICION if re.search(pat, text))
    return s / (1 + 0.0002 * len(text))


def agent_prior(train):
    """log-odds that a step by this speaker is the decisive step, smoothed."""
    hit, seen = Counter(), Counter()
    for lg in train:
        for i, st in enumerate(lg['steps']):
            seen[st['speaker']] += 1
            hit[st['speaker']] += int(i == lg['m'])
    base = sum(hit.values()) / max(sum(seen.values()), 1)
    return {k: math.log((hit[k] + 2 * base) / (seen[k] + 2) / base) for k in seen}, base


def scores(lg, kind, prior):
    n = len(lg['steps'])
    raw = [st['raw'] for st in lg['steps']]
    out = []
    for s in range(n):
        if kind == 'confidence':
            v = raw[s]
        else:
            v = raw[s] * (1 - s / n) if kind.startswith('gain_now') else raw[s]
            if 'escalation' in kind and s >= 2 and raw[s] > raw[s - 1] > raw[s - 2]:
                v += 0.5
            if 'history' in kind:
                v *= math.exp(prior.get(lg['steps'][s]['speaker'], 0.0))
        out.append(v)
    return out


def alert(lg, kind, theta, prior, rng):
    n = len(lg['steps'])
    if kind == 'silent':
        return None
    if kind == 'random':
        return int(rng.integers(0, n))
    if kind == 'first_step':
        return 0
    sc = scores(lg, kind, prior)
    for s, v in enumerate(sc):
        if v > theta:
            return s
    return None


def outcome(lg, a):
    m, n = lg['m'], len(lg['steps'])
    if a is None:
        return 'none', 0.0
    if a < m:
        return 'early', 0.0
    if a <= m + TOL:
        tail = max(n - 1 - m, 1)
        return ('exact' if a == m else 'timely'), (n - 1 - a) / tail
    return 'late', 0.0


KINDS = ['silent', 'random', 'first_step', 'confidence', 'gain_now', 'gain_now+escalation',
         'gain_now+history', 'gain_now+escalation+history']


def utility(res):
    return float(np.mean([v for _, v in res]))


def run(logs, folds=5, seed=BOOT_SEED):
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(logs))
    fold_of = {int(i): k % folds for k, i in enumerate(order)}
    per = {k: [None] * len(logs) for k in KINDS}
    for f in range(folds):
        train = [lg for i, lg in enumerate(logs) if fold_of[i] != f]
        test_idx = [i for i in range(len(logs)) if fold_of[i] == f]
        prior, _ = agent_prior(train)
        for kind in KINDS:
            th = 0.0
            if kind not in ('silent', 'random', 'first_step'):
                grid = np.linspace(0.0, 3.0, 61)
                th = max(grid, key=lambda t: utility([outcome(lg, alert(lg, kind, t, prior, rng)) for lg in train]))
            for i in test_idx:
                per[kind][i] = outcome(logs[i], alert(logs[i], kind, th, prior, np.random.default_rng(seed + i)))
    return per


def summarize(per, logs, subset=None):
    idx = [i for i in range(len(logs)) if subset is None or logs[i]['src'] == subset]
    rows = {}
    for k, res in per.items():
        r = [res[i] for i in idx]
        c = Counter(o for o, _ in r)
        rows[k] = dict(n=len(r), exact=c['exact'] / len(r), timely=(c['exact'] + c['timely']) / len(r),
                       early=c['early'] / len(r), late=c['late'] / len(r), none=c['none'] / len(r),
                       preventable=float(np.mean([v for _, v in r])))
    return rows


def paired(per, a, b, logs, n=4000):
    d = np.array([x[1] - y[1] for x, y in zip(per[a], per[b])])
    rng = np.random.default_rng(BOOT_SEED)
    m = d[rng.integers(0, len(d), (n, len(d)))].mean(1)
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=str(Path.home() / 'Documents/benchmarks/who_and_when'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args(argv)
    if not (Path(a.data) / 'Hand-Crafted.parquet').exists():
        print('data missing')
        return
    logs = load(a.data)
    per = run(logs)
    report = {s or 'all': summarize(per, logs, s) for s in (None, 'algo', 'hand')}
    diffs = {f'{x} - {y}': paired(per, x, y, logs) for x, y in [
        ('gain_now', 'confidence'), ('gain_now+escalation', 'gain_now'),
        ('gain_now+history', 'gain_now'), ('gain_now+escalation+history', 'gain_now')]}
    for name, rows in report.items():
        print(f'\n== {name} (n={next(iter(rows.values()))["n"]})')
        for k, r in rows.items():
            print(f"{k:28s} exact={r['exact']:.3f} timely={r['timely']:.3f} early={r['early']:.3f} "
                  f"late={r['late']:.3f} none={r['none']:.3f} preventable={r['preventable']:.3f}")
    print('\npaired difference in preventable share, 95% CI')
    for k, (m, lo, hi) in diffs.items():
        print(f'  {k:38s} {m:+.3f} [{lo:+.3f}, {hi:+.3f}]')
    if a.out:
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / 'results.json').write_text(json.dumps(dict(report=report, diffs=diffs, tolerance=TOL), indent=1))


if __name__ == '__main__':
    main()
