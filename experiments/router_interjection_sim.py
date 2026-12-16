"""When should a project-coordination agent interject? Synthetic timing study.

Synthetic only: no participant data is read. Reuses the spike DAG generator
(``role3_dag_implementation_v2/dag_role3/graphs.py``) and the confidence model
of ``sample_episode``; adds time, item owners and owner drift.

Model
-----
A project is a DAG of work items. Items finish layer by layer over time. When an
item finishes, the agent sees a noisy confidence score for it (same Gaussian
logit model as the review environment, sigma 1.2). An item that finishes on top
of a wrong parent inherits the error at that moment, and the inherited error is
baked in: fixing the parent later does not repair finished children. So the
time of an interjection matters, not only its target.

Each step the agent may interject on one finished, unreviewed item, at most
``budget`` times per project. An interjection catches a wrong item with
probability 0.9 and fixes it. Outcome: wrong sinks (conclusions) at the end.

Each item has an owner. Owners have a latent reliability offset (sd 0.8 on the
logit scale), and two of six owners drift: their error logit rises by 0.10 per
step. These are experimental assumptions, not estimates from real projects.

Policies
--------
silent       never interjects
reactive     only on an item whose failure became visible to a consumer
confidence   item posterior from its confidence score above a threshold
gain_now     posterior x expected wrong sinks still preventable (pending only)
anticipatory gain_now plus three signals, each switchable for the ablation:
    owner       empirical-Bayes owner offset from this project's reviews
    escalation  +0.7 logit when an owner had >= 2 flags in the last 6 steps
    time        sink terms weighted gamma**(steps until the sink finishes) + 0.3
The threshold of every policy is tuned on development projects and applied
unchanged to held-out test projects.

Run: python3 experiments/router_interjection_sim.py [--out runs/router-interjection-v1]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np

ROLE3 = Path(__file__).resolve().parents[1] / 'role3_dag_implementation_v2'
sys.path.insert(0, str(ROLE3))
from dag_role3.graphs import gen_spike  # noqa: E402

P_CATCH = 0.9
SIGMA = 1.2
MEMBERS = 6
GAMMA = 0.8
ESCALATION = 0.7
TIME_FLOOR = 0.3
BOOTSTRAP_SEED = 20261216


def sigmoid(x):
    return 1 / (1 + math.exp(-x))


def logit(p):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


@dataclass
class Project:
    seed: int
    g: object
    t_done: list
    owner: list
    q: dict
    coin: dict
    base: list
    conf_noise: list
    uniform: list
    horizon: int
    history: tuple = ()   # per owner (items, revealed errors, expected revealed errors)


def make_project(seed, drift_members=2, drift=0.10, offset_sd=0.8, history_projects=0):
    g = gen_spike(seed)
    rng = random.Random(seed * 7919 + 1)
    t_done = [3 * g.layers[i] + rng.randint(0, 2) for i in range(g.n)]
    owner = [rng.randrange(MEMBERS) for _ in range(g.n)]
    offs = [rng.gauss(0, offset_sd) for _ in range(MEMBERS)]
    drifting = set(rng.sample(range(MEMBERS), drift_members))
    base = []
    for i in range(g.n):
        m = owner[i]
        z = logit(g.rates[g.types[i]]) + offs[m] + (drift * t_done[i] if m in drifting else 0.0)
        base.append(rng.random() < sigmoid(z))
    q, coin = {}, {}
    for v, ps in enumerate(g.parents):
        for u in ps:
            q[u, v] = 0.6
            coin[u, v] = rng.random() < 0.6
    conf_noise = [rng.gauss(0, SIGMA) for _ in range(g.n)]
    uniform = [rng.random() for _ in range(g.n)]
    history = owner_history(seed, offs, drifting, drift, history_projects) if history_projects else ()
    return Project(seed, g, t_done, owner, q, coin, base, conf_noise, uniform,
                   max(t_done) + 1, history)


def owner_history(seed, offs, drifting, drift, n_projects, reveal=0.5):
    """What a Personal Router could know from the same team's earlier projects.

    Same owner offsets, earlier projects of the same shape. Each own error of an
    earlier item was revealed later (reopened, corrected) with probability
    ``reveal``. Drift is a within-project trend and does not carry over.
    """
    rng = random.Random(seed * 15485863 + 11)
    items, revealed, expected = [0] * MEMBERS, [0.0] * MEMBERS, [0.0] * MEMBERS
    for k in range(n_projects):
        g = gen_spike(10_000_000 + seed * 16 + k)
        for i in range(g.n):
            m = rng.randrange(MEMBERS)
            p0 = g.rates[g.types[i]]
            wrong = rng.random() < sigmoid(logit(p0) + offs[m])
            items[m] += 1
            revealed[m] += int(wrong and rng.random() < reveal)
            expected[m] += p0 * reveal
    return tuple(zip(items, revealed, expected))


BASE_POLICIES = {
    'silent': dict(),
    'reactive': dict(),
    'confidence': dict(conf=True),
    'gain_now': dict(conf=True, harm=True),
}
SIGNALS = ('owner', 'escalation', 'time')
HISTORY_PROJECTS = 3


def anticipatory(*signals):
    return dict(conf=True, harm=True, **{s: True for s in signals})


class Router:
    def __init__(self, p: Project, name: str, spec: dict, theta: float, budget: int):
        self.p, self.name, self.spec, self.theta, self.budget = p, name, spec, theta, budget
        self.post, self.llr = {}, {}
        self.flags = [0] * MEMBERS
        self.clears = [0] * MEMBERS
        self.recent = [[] for _ in range(MEMBERS)]
        self.reviewed = set()

    def owner_offset(self, m, t):
        off = 0.0
        if self.spec.get('history') and self.p.history:
            _, rev, exp = self.p.history[m]
            off += math.log((rev + 1.0) / (exp + 1.0))
        if self.spec.get('owner'):
            a = 2.0
            rate = (self.flags[m] + 0.15 * a) / (self.flags[m] + self.clears[m] + a)
            off += max(logit(rate) - logit(0.15), -1.0)
        if self.spec.get('escalation'):
            recent = [f for (s, f) in self.recent[m] if t - s <= 6]
            if sum(recent) >= 2:
                off += ESCALATION
        return off

    def prior(self, i, t):
        g = self.p.g
        pb = sigmoid(logit(g.rates[g.types[i]]) + self.owner_offset(self.p.owner[i], t))
        keep = 1.0
        for u in g.parents[i]:
            keep *= 1 - self.post.get(u, g.rates[g.types[u]]) * self.p.q[u, i]
        return 1 - (1 - pb) * keep

    def observe_finish(self, i, wrong, t):
        g = self.p.g
        llr = 0.0
        if self.spec.get('conf'):
            bias = -0.4 * (g.rates[g.types[i]] - 0.15)
            z = (-1.5 if wrong else 1.5) + bias + self.p.conf_noise[i]
            llr = ((z - (1.5 + bias)) ** 2 - (z - (-1.5 + bias)) ** 2) / (2 * SIGMA ** 2)
        self.llr[i] = llr
        self.post[i] = sigmoid(logit(self.prior(i, t)) + llr)

    def preventable(self, i, t, finished):
        """Expected wrong sinks prevented by fixing i now, via unfinished items only."""
        g = self.p.g
        sinks = set(g.sinks)
        c, total = {i: 1.0}, 0.0
        for v in g.topo:
            if v == i or v in finished:
                continue
            ps = [u for u in g.parents[v] if u in c]
            if not ps:
                continue
            keep = 1.0
            for u in ps:
                keep *= 1 - c[u] * self.p.q[u, v]
            c[v] = 1 - keep
            if v in sinks:
                w = GAMMA ** max(0, self.p.t_done[v] - t) + TIME_FLOOR if self.spec.get('time') else 1.0
                total += c[v] * w
        return total + (1.0 if i in sinks else 0.0)

    def score(self, i, t, finished):
        p = self.post[i]
        return p * self.preventable(i, t, finished) if self.spec.get('harm') else p

    def choose(self, t, finished, visible):
        if self.budget <= 0 or self.name == 'silent':
            return None
        cand = [i for i in finished if i not in self.reviewed]
        if self.name == 'reactive':
            cand = sorted(i for i in cand if i in visible)
            return cand[0] if cand else None
        if not cand:
            return None
        if self.spec.get('owner') or self.spec.get('escalation') or self.spec.get('history'):
            for i in cand:   # re-evaluate earlier outputs with current owner beliefs
                self.post[i] = sigmoid(logit(self.prior(i, t)) + self.llr[i])
        scores = {i: self.score(i, t, finished) for i in cand}
        best = max(cand, key=scores.get)
        return best if scores[best] > self.theta else None

    def learn(self, i, flagged, t):
        m = self.p.owner[i]
        self.reviewed.add(i)
        self.budget -= 1
        if flagged:
            self.flags[m] += 1
            self.post[i] = 0.02
            self.llr[i] = logit(0.02) - logit(self.prior(i, t))
        else:
            self.clears[m] += 1
            self.post[i] *= 1 - P_CATCH
            self.llr[i] = logit(max(self.post[i], 1e-6)) - logit(self.prior(i, t))
        self.recent[m].append((t, flagged))


def run(p: Project, name: str, spec: dict, theta: float, budget: int):
    g = p.g
    wrong = [False] * g.n
    finished, visible = set(), set()
    router = Router(p, name, spec, theta, budget)
    vis = random.Random(p.seed * 104729 + 7)   # same consumer draws for every policy
    out = dict(interjections=0, hits=0, false_alarms=0, lead=[])
    for t in range(p.horizon):
        for i in [i for i in g.topo if p.t_done[i] == t]:
            wrong[i] = p.base[i] or any(wrong[u] and p.coin[u, i] for u in g.parents[i])
            finished.add(i)
            router.observe_finish(i, wrong[i], t)
            for u in g.parents[i]:
                if vis.random() < 0.5 and wrong[u]:
                    visible.add(u)
            if i in g.sinks and vis.random() < 0.5 and wrong[i]:
                visible.add(i)
        i = router.choose(t, finished, visible)
        if i is None:
            continue
        was_wrong = wrong[i]
        flagged = was_wrong and p.uniform[i] < P_CATCH
        out['interjections'] += 1
        out['false_alarms'] += int(not was_wrong)
        if flagged:
            wrong[i] = False
            out['hits'] += 1
            pending = [p.t_done[s] for s in g.sinks if p.t_done[s] > t]
            if pending:
                out['lead'].append(min(pending) - t)
        router.learn(i, flagged, t)
    out['sink_errors'] = sum(wrong[s] for s in g.sinks)
    return out


def loss(r, cost):
    return r['sink_errors'] + cost * r['false_alarms']


def evaluate(projects, name, spec, theta, budget):
    return [run(p, name, spec, theta, budget) for p in projects]


def tune(dev, name, spec, budget, cost):
    if name in ('silent', 'reactive'):
        return 0.0
    grid = np.linspace(0.05, 0.95, 19) if not spec.get('harm') else np.linspace(0.0, 1.5, 31)
    return float(min(grid, key=lambda th: np.mean([loss(r, cost) for r in evaluate(dev, name, spec, th, budget)])))


def paired_ci(a, b, n=4000):
    d = np.asarray(a, float) - np.asarray(b, float)
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    m = d[rng.integers(0, len(d), (n, len(d)))].mean(1)
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def policies():
    pol = dict(BASE_POLICIES)
    pol['anticipatory'] = anticipatory(*SIGNALS)
    for k in (1, 2):
        for combo in combinations(SIGNALS, k):
            pol['gain_now+' + '+'.join(combo)] = anticipatory(*combo)
    return pol


SETTINGS = {
    'drift_owner': dict(),
    'owner_only': dict(drift_members=0),
    'independent': dict(drift_members=0, offset_sd=0.0),
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--budget', type=int, default=8)
    ap.add_argument('--costs', type=float, nargs='+', default=[0.0, 0.25])
    ap.add_argument('--dev', type=int, default=100)
    ap.add_argument('--test', type=int, default=300)
    ap.add_argument('--out', default=None)
    a = ap.parse_args(argv)
    dev_seeds = list(range(1000, 1000 + a.dev))
    test_seeds = list(range(2000, 2000 + a.test))
    pol = policies()
    results = {}
    for cost in a.costs:
        for sname, mk in SETTINGS.items():
            dev = [make_project(s, **mk) for s in dev_seeds]
            test = [make_project(s, **mk) for s in test_seeds]
            rows, per = {}, {}
            for name, spec in pol.items():
                th = tune(dev, name, spec, a.budget, cost)
                rs = evaluate(test, name, spec, th, a.budget)
                per[name] = [loss(r, cost) for r in rs]
                n_int = sum(r['interjections'] for r in rs)
                lead = [x for r in rs for x in r['lead']]
                rows[name] = dict(
                    theta=th, loss=float(np.mean(per[name])),
                    sink_errors=float(np.mean([r['sink_errors'] for r in rs])),
                    interjections=n_int / len(rs),
                    precision=sum(r['hits'] for r in rs) / max(n_int, 1),
                    false_alarms=sum(r['false_alarms'] for r in rs) / len(rs),
                    lead_steps=float(np.mean(lead)) if lead else None)
            diffs = {f'{x} - {y}': paired_ci(per[x], per[y]) for x, y in [
                ('anticipatory', 'gain_now'), ('anticipatory', 'confidence'), ('anticipatory', 'reactive'),
                ('gain_now', 'confidence')] + [('gain_now+' + s, 'gain_now') for s in SIGNALS]
                + [('anticipatory', 'gain_now+' + '+'.join(c)) for c in combinations(SIGNALS, 2)]}
            results[f'cost={cost:g}/{sname}'] = dict(rows=rows, diffs=diffs)
            print(f'\n== cost={cost:g} {sname} (budget {a.budget}, dev {a.dev}, test {a.test})')
            for name, r in rows.items():
                print(f"{name:28s} th={r['theta']:.2f} loss={r['loss']:.3f} sink={r['sink_errors']:.3f} "
                      f"used={r['interjections']:.1f} prec={r['precision']:.2f} fa={r['false_alarms']:.2f}")
            for k, (m, lo, hi) in diffs.items():
                print(f'  {k:42s} {m:+.3f} [{lo:+.3f}, {hi:+.3f}]')
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        src = Path(__file__).read_bytes()
        meta = dict(budget=a.budget, costs=a.costs, dev_seeds=[dev_seeds[0], dev_seeds[-1]],
                    test_seeds=[test_seeds[0], test_seeds[-1]], bootstrap_seed=BOOTSTRAP_SEED,
                    source_sha256=hashlib.sha256(src).hexdigest(),
                    graphs_sha256=hashlib.sha256((ROLE3 / 'dag_role3/graphs.py').read_bytes()).hexdigest())
        (out / 'results.json').write_text(json.dumps(dict(meta=meta, results=results), indent=1))
    return results


if __name__ == '__main__':
    main()
