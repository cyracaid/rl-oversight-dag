"""Headroom and re-scoring diagnostic for the router interjection study.

See ROUTER_INTERJECTION_HEADROOM_PROTOCOL.md. The simulator is not edited; new behaviour lives in a
Router subclass and in a run loop that mirrors ``sim.run`` (tests check the two agree per project).

The full study refuses to start unless the protocol file is committed and unchanged. ``--gate-only``
only reproduces rows of the confirmation run and computes nothing new.

Run:
python3 experiments/router_interjection_headroom.py --gate-only
python3 experiments/router_interjection_headroom.py --out runs/router-interjection-headroom-v1
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

import router_interjection_confirm as confirm
import router_interjection_sim as sim

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / 'ROUTER_INTERJECTION_HEADROOM_PROTOCOL.md'
CONFIRM_RESULTS = HERE.parent / 'runs/router-interjection-confirm-v1/results.json'
BUDGET = 8
DEV_SEEDS, TEST_SEEDS = range(1000, 1100), range(3000, 3500)
GRID = np.linspace(0.0, 1.5, 31)          # the grid of sim.tune for gain policies
SIGNALS = ('none', 'owner', 'history')
RESCORINGS = ('R0', 'R1', 'R2')
STOP_TOTAL, STOP_DECISION, STOP_BELIEF = 0.20, 0.20, 0.10
NEGLIGIBLE_MEAN, NEGLIGIBLE_CI = 0.02, 0.05


@dataclass(frozen=True)
class Cell:
    signal: str = 'none'      # none | owner | history
    rescoring: str = 'R0'     # R0 fixed at finish | R1 as coded | R2 corrected
    time: bool = False
    oracle: bool = False      # score with the true current state instead of the posterior

    @property
    def name(self):
        base = 'oracle_belief' if self.oracle else f'{self.signal}/{self.rescoring}'
        return base + ('/time' if self.time else '/notime')

    @property
    def spec(self):
        spec = dict(conf=True, harm=True)
        if self.signal != 'none':
            spec[self.signal] = True
        if self.time:
            spec['time'] = True
        return spec


CELLS = [Cell(s, r, tm) for tm in (False, True) for s in SIGNALS for r in RESCORINGS]
L0, L1 = Cell(time=True), Cell(time=True, oracle=True)
GATE = {   # policies of the confirmation run and the cell that must reproduce each
    'gain_now': Cell(),
    'gain_now+time': Cell(time=True),
    'gain_now+owner': Cell('owner', 'R1'),
    'gain_now+history': Cell('history', 'R1'),
    'gain_now+history+time': Cell('history', 'R1', True),
}


class DiagRouter(sim.Router):
    def __init__(self, p, cell: Cell, theta: float, budget: int = BUDGET):
        super().__init__(p, cell.name, cell.spec, theta, budget)
        self.cell = cell
        self.flag_step = {}     # item -> step at which a review flagged it
        self.truth = None       # the run loop's list of true current states
        self.last_best = None   # best score seen by the latest choose(), None without candidates

    def bind(self, wrong):
        self.truth = wrong

    def prior(self, i, t):
        if self.cell.rescoring != 'R2':
            return super().prior(i, t)
        g = self.p.g
        pb = sim.sigmoid(sim.logit(g.rates[g.types[i]]) + self.owner_offset(self.p.owner[i], t))
        keep = 1.0
        for u in g.parents[i]:
            s = self.flag_step.get(u)
            # a parent flagged at or after the child's finish step was wrong when the child built on it
            pu = 1.0 if s is not None and s >= self.p.t_done[i] else self.post.get(u, g.rates[g.types[u]])
            keep *= 1 - pu * self.p.q[u, i]
        return 1 - (1 - pb) * keep

    def score(self, i, t, finished):
        if self.cell.oracle:
            return self.preventable(i, t, finished) if self.truth[i] else 0.0
        return super().score(i, t, finished)

    def choose(self, t, finished, visible):
        self.last_best = None
        if self.budget <= 0:
            return None
        cand = [i for i in finished if i not in self.reviewed]
        if not cand:
            return None
        if self.cell.rescoring != 'R0':
            for i in cand:
                self.post[i] = sim.sigmoid(sim.logit(self.prior(i, t)) + self.llr[i])
        scores = {i: self.score(i, t, finished) for i in cand}
        best = max(cand, key=scores.get)
        self.last_best = scores[best]
        return best if scores[best] > self.theta else None

    def learn(self, i, flagged, t):
        if flagged:
            self.flag_step[i] = t
        super().learn(i, flagged, t)


class ScheduleRouter:
    """Replays a fixed schedule (step -> item) through the run loop."""
    budget = 0

    def __init__(self, schedule):
        self.schedule = schedule

    def bind(self, wrong):
        pass

    def observe_finish(self, i, wrong, t):
        pass

    def choose(self, t, finished, visible):
        return self.schedule.get(t)

    def learn(self, i, flagged, t):
        pass


def run(p, router):
    """The loop of sim.run for a given router; also records when the router acted or stayed idle."""
    g = p.g
    wrong = [False] * g.n
    finished, visible = set(), set()
    router.bind(wrong)
    vis = random.Random(p.seed * 104729 + 7)
    out = dict(interjections=0, hits=0, false_alarms=0, steps=[], idle=[])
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
            best = getattr(router, 'last_best', None)
            if best is not None:   # budget remained and a finished, unreviewed item existed
                out['idle'].append((t, best))
            continue
        was_wrong = wrong[i]
        flagged = was_wrong and p.uniform[i] < sim.P_CATCH
        out['interjections'] += 1
        out['false_alarms'] += int(not was_wrong)
        out['steps'].append(t)
        if flagged:
            wrong[i] = False
            out['hits'] += 1
        router.learn(i, flagged, t)
    out['sink_errors'] = sum(wrong[s] for s in g.sinks)
    out['unused'] = router.budget
    return out


def evaluate(projects, cell, theta):
    return [run(p, DiagRouter(p, cell, theta)) for p in projects]


def tune(dev, cell):
    return float(min(GRID, key=lambda th: np.mean([r['sink_errors'] for r in evaluate(dev, cell, th)])))


# ---- hindsight optimum -------------------------------------------------------------------------

def silent_world(p):
    g = p.g
    wrong = [False] * g.n
    for i in g.topo:
        wrong[i] = p.base[i] or any(wrong[u] and p.coin[u, i] for u in g.parents[i])
    return wrong


def evaluate_schedule(p, fixes):
    """Wrong sinks after applying ``fixes`` (step -> items); any number of fixes per step."""
    g = p.g
    wrong = [False] * g.n
    for t in range(p.horizon):
        for i in g.topo:
            if p.t_done[i] == t:
                wrong[i] = p.base[i] or any(wrong[u] and p.coin[u, i] for u in g.parents[i])
        for i in fixes.get(t, ()):
            if p.t_done[i] > t:
                raise ValueError(f'item {i} is not finished at step {t}')
            if wrong[i] and p.uniform[i] < sim.P_CATCH:
                wrong[i] = False
    return sum(wrong[s] for s in g.sinks)


def hindsight(p, budget=BUDGET, slot=True, time_limit=60.0):
    """Fewest wrong sinks reachable on the realized project, knowing every draw.

    Only items wrong in the untouched project can ever be wrong, so only they get variables.
    Returns value, fixes (step -> items) and whether optimality was proven.
    """
    g, T = p.g, p.horizon
    w0 = silent_world(p)
    items = [i for i in range(g.n) if w0[i]]
    sinks = [s for s in g.sinks if w0[s]]
    xs = [(i, t) for i in items if p.uniform[i] < sim.P_CATCH for t in range(p.t_done[i], T)]
    if not sinks or not xs:
        return dict(value=len(sinks), fixes={}, proven=True)
    nx, nw = len(xs), len(items)
    wi = {i: nx + k for k, i in enumerate(items)}
    ei = {s: nx + nw + k for k, s in enumerate(sinks)}
    n = nx + nw + len(sinks)
    rows, lo, hi = [], [], []

    def add(coefs, lower, upper):
        r = np.zeros(n)
        for k, c in coefs:
            r[k] += c
        rows.append(r)
        lo.append(lower)
        hi.append(upper)

    for v in items:   # w_v >= w_u - (fixes of u before v finishes)
        for u in g.parents[v]:
            if w0[u] and p.coin[u, v]:
                add([(wi[v], 1), (wi[u], -1)] + [(k, 1) for k, (i, t) in enumerate(xs)
                                                 if i == u and t < p.t_done[v]], 0, np.inf)
    for s in sinks:   # e_s >= w_s - (fixes of s)
        add([(ei[s], 1), (wi[s], -1)] + [(k, 1) for k, (i, t) in enumerate(xs) if i == s], 0, np.inf)
    for j in {i for i, _ in xs}:   # an item is reviewed at most once
        add([(k, 1) for k, (i, t) in enumerate(xs) if i == j], -np.inf, 1)
    if slot:
        for step in range(T):
            ks = [(k, 1) for k, (i, t) in enumerate(xs) if t == step]
            if ks:
                add(ks, -np.inf, 1)
    if budget is not None:
        add([(k, 1) for k in range(nx)], -np.inf, budget)
    c = np.zeros(n)
    c[list(ei.values())] = 1
    lower = np.zeros(n)
    for i in items:
        lower[wi[i]] = float(p.base[i])
    res = milp(c, constraints=LinearConstraint(np.array(rows), lo, hi),
               integrality=np.r_[np.ones(nx), np.zeros(n - nx)], bounds=Bounds(lower, np.ones(n)),
               options=dict(mip_rel_gap=0.0, time_limit=time_limit))
    if res.x is None:
        raise RuntimeError(f'hindsight program failed on project {p.seed}: {res.message}')
    fixes = {}
    for k, (i, t) in enumerate(xs):
        if res.x[k] > 0.5:
            fixes.setdefault(t, []).append(i)
    value = int(round(res.fun))
    proven = res.status == 0 and math.ceil(res.mip_dual_bound - 1e-6) >= value
    return dict(value=value, fixes=fixes, proven=bool(proven))


# ---- study -------------------------------------------------------------------------------------

def summary(rs):
    n_int = sum(r['interjections'] for r in rs)
    return dict(sink_errors=float(np.mean([r['sink_errors'] for r in rs])),
                interjections=n_int / len(rs),
                precision=sum(r['hits'] for r in rs) / max(n_int, 1),
                false_alarms=sum(r['false_alarms'] for r in rs) / len(rs))


def ci(a, b):
    m, lo, hi = sim.paired_ci(a, b)
    return dict(diff=m, ci=[lo, hi])


def describe_l0(rs, horizon):
    idle_best = [[] for _ in range(horizon)]
    for r in rs:
        for t, best in r['idle']:
            idle_best[t].append(best)
    return dict(
        interjections_by_step=(np.bincount([t for r in rs for t in r['steps']], minlength=horizon)
                               / len(rs)).tolist(),
        unused_budget=float(np.mean([r['unused'] for r in rs])),
        idle_steps=float(np.mean([len(r['idle']) for r in rs])),
        idle_steps_by_step=[len(b) / len(rs) for b in idle_best],
        idle_best_score_by_step=[float(np.mean(b)) if b else None for b in idle_best])


def gate(per_setting, reference):
    """Compare the cells in GATE with the confirmation run. Returns the list of mismatches."""
    bad = []
    for sname, cells in per_setting.items():
        rows = reference['report'][f'cost=0/{sname}']['rows']
        for pol, cell in GATE.items():
            got = cells[cell.name]
            if got['theta'] != rows[pol]['theta'] or abs(got['sink_errors'] - rows[pol]['sink_errors']) > 1e-12:
                bad.append(f"{sname} {pol}: theta {got['theta']} vs {rows[pol]['theta']}, "
                           f"sink {got['sink_errors']!r} vs {rows[pol]['sink_errors']!r}")
    return bad


def study(settings, dev_seeds, test_seeds, reference=None, gate_only=False, log=print):
    """All quantities of the protocol. ``reference`` is the confirmation results.json, if gated."""
    projects = {s: ([sim.make_project(x, **mk) for x in dev_seeds],
                    [sim.make_project(x, **mk) for x in test_seeds]) for s, mk in settings.items()}
    cells = {s: {} for s in settings}       # setting -> cell name -> summary with theta
    per = {s: {} for s in settings}         # setting -> cell name -> per-project wrong conclusions
    raw = {s: {} for s in settings}

    def compute(sname, cell):
        if cell.name in cells[sname]:
            return
        dev, test = projects[sname]
        th = tune(dev, cell)
        rs = evaluate(test, cell, th)
        raw[sname][cell.name] = rs
        per[sname][cell.name] = [r['sink_errors'] for r in rs]
        cells[sname][cell.name] = dict(theta=th, **summary(rs))
        log(f"{sname:12s} {cell.name:22s} th={th:.2f} sink={cells[sname][cell.name]['sink_errors']:.3f} "
            f"used={cells[sname][cell.name]['interjections']:.2f} "
            f"prec={cells[sname][cell.name]['precision']:.2f}")

    if reference is not None:
        log('== integrity gate')
        for sname in settings:
            for cell in GATE.values():
                compute(sname, cell)
        bad = gate(cells, reference)
        if bad:
            raise SystemExit('integrity gate failed:\n' + '\n'.join(bad))
        log('gate passed: 5 policies x %d settings reproduce the confirmation run' % len(settings))
    if gate_only:
        return None

    out = dict(settings={}, hard_checks={})
    violations, unproven = [], 0
    for sname in settings:
        log(f'\n== {sname}')
        for cell in CELLS + [L1]:
            compute(sname, cell)
        test = projects[sname][1]
        # Part A
        levels = dict(L0=per[sname][L0.name], L1=per[sname][L1.name])
        variants = dict(L2=dict(), L2_noslot=dict(slot=False), L2_nobudget=dict(budget=None))
        for key, kw in variants.items():
            levels[key] = []
            for p in test:
                h = hindsight(p, **kw)
                unproven += int(not h['proven'])
                if evaluate_schedule(p, h['fixes']) != h['value']:
                    violations.append(f'{sname} {key} project {p.seed}: schedule does not give the objective')
                if key == 'L2':
                    replay = run(p, ScheduleRouter({t: items[0] for t, items in h['fixes'].items()}))
                    if replay['sink_errors'] != h['value'] or replay['interjections'] > BUDGET:
                        violations.append(f'{sname} L2 project {p.seed}: replay differs from the objective')
                levels[key].append(h['value'])
        for k, p in enumerate(test):
            best_policy = min(per[sname][name][k] for name in per[sname])
            if levels['L2'][k] > best_policy:
                violations.append(f'{sname} project {p.seed}: L2 above an evaluated policy')
            if levels['L2_noslot'][k] > levels['L2'][k] or levels['L2_nobudget'][k] > levels['L2'][k]:
                violations.append(f'{sname} project {p.seed}: a relaxation is above L2')
        ladder = dict(means={k: float(np.mean(v)) for k, v in levels.items()},
                      oracle_theta=cells[sname][L1.name]['theta'],
                      G_total=ci(levels['L0'], levels['L2']),
                      G_belief=ci(levels['L0'], levels['L1']),
                      G_decision=ci(levels['L1'], levels['L2']),
                      slot_value=ci(levels['L2'], levels['L2_noslot']),
                      budget_value=ci(levels['L2'], levels['L2_nobudget']))
        for k in ('L0', 'L1', 'L2', 'L2_noslot', 'L2_nobudget'):
            log(f"  {k:12s} {ladder['means'][k]:.3f}")
        for k in ('G_total', 'G_belief', 'G_decision', 'slot_value', 'budget_value'):
            log(f"  {k:12s} {ladder[k]['diff']:+.3f} [{ladder[k]['ci'][0]:+.3f}, {ladder[k]['ci'][1]:+.3f}]")
        # Part B
        contrasts = {}
        for tm in (False, True):
            def d(a, b):
                return ci(per[sname][Cell(*a, tm).name], per[sname][Cell(*b, tm).name])
            c = dict(C1=d(('none', 'R1'), ('none', 'R0')), C2=d(('none', 'R2'), ('none', 'R0')))
            for label, sig in (('C3', 'owner'), ('C4', 'history')):
                for r in RESCORINGS:
                    c[f'{label}@{r}'] = d((sig, r), ('none', r))
            c['H5_as_run'] = d(('owner', 'R1'), ('none', 'R0'))
            c['H3_as_run'] = d(('history', 'R1'), ('none', 'R0'))
            c['identity_gap'] = max(abs(c['H5_as_run']['diff'] - c['C3@R1']['diff'] - c['C1']['diff']),
                                    abs(c['H3_as_run']['diff'] - c['C4@R1']['diff'] - c['C1']['diff']))
            contrasts['time_on' if tm else 'time_off'] = c
            log(f"  -- contrasts, time {'on' if tm else 'off'}")
            for k, v in c.items():
                if k != 'identity_gap':
                    log(f"  {k:12s} {v['diff']:+.3f} [{v['ci'][0]:+.3f}, {v['ci'][1]:+.3f}]")
        out['settings'][sname] = dict(
            cells=cells[sname], per_project=dict(per[sname], **{k: levels[k] for k in variants}),
            ladder=ladder, contrasts=contrasts,
            l0_descriptive=describe_l0(raw[sname][L0.name], max(p.horizon for p in test)))
    out['hard_checks'] = dict(violations=violations, programs_not_proven_optimal=unproven)
    if violations:
        raise SystemExit('hard check failed (a bug, not a result):\n' + '\n'.join(violations[:20]))

    S = out['settings']

    def upper(key):
        return {s: S[s]['ladder'][key]['ci'][1] for s in S}

    out['decision_rules'] = {
        name: dict(threshold=th, upper_ci=upper(key), fired=all(u < th for u in upper(key).values()))
        for name, key, th in (('A1_stop_all_new_policies', 'G_total', STOP_TOTAL),
                              ('A2_drop_rollout_and_learned', 'G_decision', STOP_DECISION),
                              ('A3_demote_belief_completion', 'G_belief', STOP_BELIEF))}
    off = {s: S[s]['contrasts']['time_off'] for s in S}
    out['reading_rules'] = dict(
        owner_harm_is_rescoring_artifact={
            s: bool(c['C1']['ci'][0] > 0 and c['C3@R1']['ci'][0] <= 0 <= c['C3@R1']['ci'][1])
            for s, c in off.items()},
        signal_may_help_once_rescoring_is_right={
            s: bool(c['C3@R2']['ci'][1] < 0 or c['C4@R2']['ci'][1] < 0) for s, c in off.items()},
        side_effect_negligible=all(
            abs(c['C1']['diff']) <= NEGLIGIBLE_MEAN and -NEGLIGIBLE_CI <= c['C1']['ci'][0]
            and c['C1']['ci'][1] <= NEGLIGIBLE_CI for c in off.values()))
    log('\n== fixed rules')
    for k, v in out['decision_rules'].items():
        log(f"{k}: {'FIRED' if v['fired'] else 'not fired'}")
    for k, v in out['reading_rules'].items():
        log(f'{k}: {v}')
    log(f"programs not proven optimal: {unproven}")
    return out


def protocol_commit():
    """Commit that holds the protocol, or exit if the file is untracked or has uncommitted changes."""
    rel = PROTOCOL.relative_to(HERE.parent).as_posix()

    def git(*args):
        return subprocess.run(['git', *args], cwd=HERE.parent, capture_output=True, text=True, check=True).stdout
    try:
        tracked = git('ls-files', '--', rel).strip()
        dirty = git('status', '--porcelain', '--', rel).strip()
    except (OSError, subprocess.CalledProcessError) as e:
        raise SystemExit(f'cannot check that the protocol is committed: {e}')
    if not tracked or dirty:
        raise SystemExit(f'{rel} must be committed and unchanged before the first run (protocol freeze).')
    return git('log', '-1', '--format=%H', '--', rel).strip()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    ap.add_argument('--gate-only', action='store_true',
                    help='only reproduce rows of the confirmation run; computes nothing new')
    a = ap.parse_args(argv)
    reference = json.loads(CONFIRM_RESULTS.read_text())
    if a.gate_only:
        study(confirm.SETTINGS, DEV_SEEDS, TEST_SEEDS, reference, gate_only=True)
        return None
    if not a.out:
        ap.error('--out is required for the full study')
    out = Path(a.out)
    if out.exists():
        raise SystemExit(f'{out} exists; the output directory must be new')
    commit = protocol_commit()
    results = study(confirm.SETTINGS, DEV_SEEDS, TEST_SEEDS, reference)
    files = ('router_interjection_sim.py', 'router_interjection_confirm.py',
             'router_interjection_headroom.py', 'ROUTER_INTERJECTION_HEADROOM_PROTOCOL.md')
    meta = dict(dev_seeds=[DEV_SEEDS[0], DEV_SEEDS[-1]], test_seeds=[TEST_SEEDS[0], TEST_SEEDS[-1]],
                budget=BUDGET, cost=0, bootstrap_seed=sim.BOOTSTRAP_SEED, protocol_commit=commit,
                sha256=dict({f: hashlib.sha256((HERE / f).read_bytes()).hexdigest() for f in files},
                            **{'dag_role3/graphs.py': hashlib.sha256(
                                (sim.ROLE3 / 'dag_role3/graphs.py').read_bytes()).hexdigest()}))
    out.mkdir(parents=True)
    (out / 'results.json').write_text(json.dumps(dict(meta=meta, **results), indent=1))
    return results


if __name__ == '__main__':
    main()
