#!/usr/bin/env python3
"""Expert-budget scaling on the dependency-graph benchmark.

See EXPERT_SCALING_PROTOCOL.md. ``dag_role3``, ``graph_scale.py`` and ``belief.py`` are imported
unedited. Each policy runs once per graph at the largest budget; its action sequence is replayed
with the environment's own propagation function, which gives the sink errors after every review
and therefore the result for every smaller budget.

The full study refuses to start unless the protocol file is committed and unchanged.
``--gate-only`` only reproduces published numbers and computes nothing new.

Run:
python3 experiments/expert_scaling.py --gate-only --workers 8
python3 experiments/expert_scaling.py --out runs/expert-scaling-v1 --workers 8

The output directory is created at the end and receives results.json (reported numbers and curves at
budget fractions 0, 0.01, ..., 0.40), curves.npz (per-graph sink errors at every budget), run.log
and three figures.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import multiprocessing
import random
import subprocess
import sys
import textwrap
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROLE3 = HERE.parent / 'role3 improvement'
for _p in (str(HERE), str(ROLE3)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import graph_scale as gs                                                    # noqa: E402
from dag_role3 import generate_graph, sample_episode                        # noqa: E402
from dag_role3.environment import OversightEnv, propagate                   # noqa: E402
from dag_role3.graphs import gen_ba, gen_er, gen_modular                    # noqa: E402
from dag_role3.policies import run_public_policy                            # noqa: E402

PROTOCOL = HERE / 'EXPERT_SCALING_PROTOCOL.md'
V3_EPISODES = ROLE3 / 'outputs/v3/benchmark_role3.csv'

FAMILIES = ('ba', 'er', 'modular')
SIZES = (100, 200, 500, 1000, 2000)
GRAPH_SEEDS = tuple(range(95000, 95200))
GATE_SEEDS = tuple(range(90000, 90100))
EPISODE_OFFSET = 20000
P_CATCH = 0.9
RULES = ('none', 'random', 'confidence', 'structural', 'hub', 'marginal')
POLICIES = RULES + ('oracle',)             # oracle reads hidden state: a reference, not a bound
TAUS = (0.5, 0.7, 0.8)
RULE_TAU = 0.5
FRACTIONS = (0.025, 0.05, 0.1, 0.2, 0.4)
GRID = tuple(i / 100 for i in range(41))   # budget fractions at which curves are stored
BOOT_REPS = 2000
BOOT_SEED = 20261224
MAX_CENSORED = 0.05
LINEAR_BAND = (0.9, 1.1)

# Part C: the 5-seed table of graph_scale.py (no review, threshold, belief greedy, oracle greedy).
TABLE_SEEDS = tuple(range(1, 6))
CONFIRM_SEEDS = tuple(range(1001, 1201))
TABLE_KEYS = ('no_review', 'random', 'threshold', 'hub', 'belief_greedy', 'oracle_greedy')
PUBLISHED_TABLE = {'modular': (24.00, 9.20, 8.40, 2.00), 'ba': (80.60, 37.60, 12.80, 3.60),
                   'er': (42.60, 21.40, 19.20, 7.80)}


@dataclass(frozen=True)
class Config:
    """The protocol's design. Tests pass a smaller one; the command line cannot change it."""
    families: tuple = FAMILIES
    sizes: tuple = SIZES
    graph_seeds: tuple = GRAPH_SEEDS
    reps: int = BOOT_REPS
    fixed_budgets: tuple = (20, 50, 100)
    rule_size: int = 500                   # size for the gain-shrinks and replication rules
    rule_budget: int = 50                  # budget for the replication and fixed-budget rules
    fixed_rule_sizes: tuple = (200, 2000)  # small and large size compared at rule_budget
    prefix_graphs: int = 10
    prefix_budgets: tuple = (10, 50)
    confirm_seeds: tuple = CONFIRM_SEEDS


# ---------------------------------------------------------------- graphs and episodes
def make_graph(family, seed, n):
    """Generators with local structure held constant as size changes (the defaults at n = 500)."""
    if family == 'ba':
        return gen_ba(seed, n=n, m=3)
    if family == 'er':
        return gen_er(seed, n=n, p=7.5 / n)
    if family == 'modular':
        return gen_modular(seed, n=n, clusters=n // 50)
    raise ValueError(family)


def budget_cap(n):
    return (2 * n) // 5


def at_fraction(f, n):
    """Budget for a fraction of the graph; halves round up (2.5 -> 3)."""
    return int(f * n + 0.5 + 1e-9)


def replay(graph, snapshot, actions, p_catch=P_CATCH):
    """Sink errors after 0, 1, ..., len(actions) reviews, using the environment's transition."""
    base = list(snapshot.source_errors)
    effective = propagate(graph, base, snapshot.edge_coins)
    curve = [sum(effective[i] for i in graph.sinks)]
    for a in actions:
        if effective[a] and snapshot.review_uniforms[a] < p_catch:
            base[a] = False
            effective = propagate(graph, base, snapshot.edge_coins)
            curve.append(sum(effective[i] for i in graph.sinks))
        else:
            curve.append(curve[-1])
    return curve


def episode(task):
    """All policies on one graph at the largest budget. Returns the curves and the endpoint check."""
    family, n, seed = task
    graph = make_graph(family, seed, n)
    snapshot = sample_episode(graph, seed + EPISODE_OFFSET)
    budget = budget_cap(n)
    curves, mismatches = {}, 0
    for policy in POLICIES:
        errors, actions = run_public_policy(graph, snapshot, policy, budget, p_catch=P_CATCH)
        curve = replay(graph, snapshot, actions)
        if policy == 'none':
            curve = curve * (budget + 1)
        mismatches += curve[-1] != errors or len(curve) != budget + 1
        curves[policy] = curve
    return family, n, seed, len(graph.sinks), curves, mismatches


@dataclass
class Cell:
    family: str
    n: int
    seeds: list
    sinks: np.ndarray        # (graphs,)
    curves: dict             # policy -> (graphs, budget + 1) sink errors after b reviews


def collect(cfg, mapper, log=print):
    tasks = [(f, n, s) for n in sorted(cfg.sizes, reverse=True) for f in cfg.families for s in cfg.graph_seeds]
    rows, mismatches, t0 = {}, 0, time.time()
    for k, (family, n, seed, sinks, curves, bad) in enumerate(mapper(episode, tasks), 1):
        rows.setdefault((family, n), []).append((seed, sinks, curves))
        mismatches += bad
        if k % (len(cfg.families) * len(cfg.graph_seeds)) == 0:
            log(f'  size {n}: done, {time.time() - t0:.0f}s elapsed')
    cells = {}
    for (family, n), items in rows.items():
        items.sort(key=lambda r: r[0])
        cells[family, n] = Cell(family, n, [r[0] for r in items], np.array([r[1] for r in items], float),
                                {p: np.array([r[2][p] for r in items], np.int32) for p in POLICIES})
    return cells, mismatches


# ---------------------------------------------------------------- quantities
def b_star(sums, tau):
    """Smallest budget whose summed errors are at most (1 - tau) of the no-review sum, else None."""
    sums = np.asarray(sums, float)
    if sums[0] <= 0:
        return None
    hit = np.flatnonzero(sums <= (1.0 - tau) * sums[0] + 1e-9)
    return int(hit[0]) if len(hit) else None


def b_star_rows(sums, tau):
    """b_star for every row of a (replicates, budget + 1) matrix; NaN where censored."""
    mask = sums <= (1.0 - tau) * sums[:, :1] + 1e-9
    return np.where(mask.any(axis=1) & (sums[:, 0] > 0), mask.argmax(axis=1), np.nan)


def caught(sums):
    """Share of no-review errors removed at every budget. Ratio of sums over graphs; no graph is dropped."""
    sums = np.asarray(sums, float)
    with np.errstate(divide='ignore', invalid='ignore'):
        return 1.0 - sums / sums[..., :1]


def slope(x, y):
    """Least-squares slope of y on x. y may be (replicates, len(x)); NaN rows stay NaN."""
    x = np.asarray(x, float) - np.mean(x)
    y = np.asarray(y, float)
    return (y - y.mean(axis=-1, keepdims=True)) @ x / (x @ x)


def interval(values):
    """Percentile interval over replicates; censored when too many replicates are undefined."""
    values = np.asarray(values, float)
    missing = float(np.mean(~np.isfinite(values)))
    if missing > MAX_CENSORED:
        return dict(censored=True, censored_share=missing)
    lo, hi = np.percentile(values[np.isfinite(values)], [2.5, 97.5])
    return dict(lo=float(lo), hi=float(hi), censored_share=missing)


def estimate(point, replicates):
    if point is None or not np.isfinite(point):
        return dict(value=None, censored=True)
    return dict(value=float(point), **interval(replicates))


def weights(rng, graphs, reps):
    """Bootstrap counts: row r says how often each graph appears in replicate r."""
    return rng.multinomial(graphs, np.full(graphs, 1.0 / graphs), size=reps).astype(float)


def cell_quantities(cell, W, cfg):
    """Point values and bootstrap replicates of everything that is read off one cell."""
    n, cap, graphs = cell.n, budget_cap(cell.n), len(cell.sinks)
    marks = sorted({at_fraction(f, n) for f in FRACTIONS + GRID} | {b for b in cfg.fixed_budgets if b <= cap})
    out = {}
    for policy in POLICIES:
        C = cell.curves[policy].astype(float)
        sums, boot = C.sum(axis=0), W @ C
        share, share_boot = caught(sums), caught(boot)
        rel = 1.0 - C[:, marks] / cell.sinks[:, None]
        out[policy] = dict(
            sums=sums,
            b_star={t: b_star(sums, t) for t in TAUS},
            b_star_boot={t: b_star_rows(boot, t) for t in TAUS},
            caught={b: float(share[b]) for b in marks},
            caught_boot={b: share_boot[:, b] for b in marks},
            reliability={b: float(rel[:, i].mean()) for i, b in enumerate(marks)},
            reliability_boot={b: (W @ rel[:, i]) / graphs for i, b in enumerate(marks)})
    if cfg.rule_budget <= cap:
        d = (cell.curves['confidence'][:, cfg.rule_budget] - cell.curves['marginal'][:, cfg.rule_budget]).astype(float)
        out['paired_gain'] = dict(point=float(d.mean()), boot=(W @ d) / graphs,
                                  wins=int((d > 0).sum()), ties=int((d == 0).sum()), losses=int((d < 0).sum()))
    return out


def log_or_nan(values):
    return np.log(np.array([np.nan if v is None else v for v in values], float))


def analyse_family(family, q, cfg):
    """q[n] = cell_quantities for this family. Returns the reported numbers and the verdicts."""
    sizes, log_n = list(cfg.sizes), np.log(np.array(cfg.sizes, float))
    out = dict(cells={}, beta={}, amplification={}, delta={}, fixed_budget={}, rules={})
    for n in sizes:
        cap = budget_cap(n)
        out['cells'][str(n)] = dict(budget_cap=cap, policies={
            p: dict(b_star={str(t): dict(value=q[n][p]['b_star'][t], **interval(q[n][p]['b_star_boot'][t]),
                                         fraction=None if q[n][p]['b_star'][t] is None else q[n][p]['b_star'][t] / n)
                            for t in TAUS},
                    caught_grid=[round(q[n][p]['caught'][at_fraction(f, n)], 6) for f in GRID],
                    reliability_grid=[round(q[n][p]['reliability'][at_fraction(f, n)], 6) for f in GRID])
            for p in POLICIES})

    def stars(policy, tau):
        return (log_or_nan([q[n][policy]['b_star'][tau] for n in sizes]),
                np.log(np.stack([q[n][policy]['b_star_boot'][tau] for n in sizes], axis=1)))

    for policy in POLICIES:
        if policy == 'none':
            continue
        out['beta'][policy] = {}
        for tau in TAUS:
            point, boot = stars(policy, tau)
            out['beta'][policy][str(tau)] = estimate(slope(log_n, point), slope(log_n, boot))

    for tau in TAUS:
        conf_p, conf_b = stars('confidence', tau)
        marg_p, marg_b = stars('marginal', tau)
        rand_p, rand_b = stars('random', tau)
        a_point, a_boot = conf_p - marg_p, conf_b - marg_b
        # "x_over_y" is the budget y needs divided by the budget x needs: above 1, x is cheaper.
        out['amplification'][str(tau)] = dict(
            by_size={str(n): dict(
                marginal_over_confidence=estimate(np.exp(a_point[i]), np.exp(a_boot[:, i])),
                confidence_over_random=estimate(np.exp(rand_p[i] - conf_p[i]), np.exp(rand_b[:, i] - conf_b[:, i])),
                marginal_over_random=estimate(np.exp(rand_p[i] - marg_p[i]), np.exp(rand_b[:, i] - marg_b[:, i])))
                for i, n in enumerate(sizes)},
            alpha=estimate(slope(log_n, a_point), slope(log_n, a_boot)))

    def gain(n, f, boot=False):
        key, b = ('caught_boot' if boot else 'caught'), at_fraction(f, n)
        return q[n]['marginal'][key][b] - q[n]['confidence'][key][b]

    for n in sizes:
        out['delta'][str(n)] = {str(f): estimate(gain(n, f), gain(n, f, True)) for f in FRACTIONS}
    for b in cfg.fixed_budgets:
        out['fixed_budget'][str(b)] = {
            str(n): {p: dict(caught=estimate(q[n][p]['caught'][b], q[n][p]['caught_boot'][b]),
                             reliability=estimate(q[n][p]['reliability'][b], q[n][p]['reliability_boot'][b]))
                     for p in POLICIES}
            for n in sizes if b <= budget_cap(n)}

    rules = out['rules']
    rules['scaling_law'] = {p: dict(out['beta'][p][str(RULE_TAU)], verdict=law_verdict(out['beta'][p][str(RULE_TAU)]))
                            for p in ('confidence', 'marginal')}
    amp = out['amplification'][str(RULE_TAU)]
    ratios = [amp['by_size'][str(n)]['marginal_over_confidence'] for n in sizes]
    rules['amplification'] = dict(reduces_budget=every_size_verdict(ratios), alpha=amp['alpha'],
                                  changes_with_size=sign_verdict(amp['alpha'], 'changes with size', 'changes with size',
                                                                 'constant factor within resolution'))
    small, large = cfg.fixed_rule_sizes
    b = cfg.rule_budget
    if small in q and large in q and b <= budget_cap(small):
        est = estimate(q[large]['marginal']['caught'][b] - q[small]['marginal']['caught'][b],
                       q[large]['marginal']['caught_boot'][b] - q[small]['marginal']['caught_boot'][b])
        rules['fixed_budget'] = dict(est, budget=b, sizes=[small, large],
                                     verdict=sign_verdict(est, 'rises with size', 'falls with size', 'not determined'))
    if cfg.rule_size in q:
        n = cfg.rule_size
        est = estimate(gain(n, 0.05) - gain(n, 0.4), gain(n, 0.05, True) - gain(n, 0.4, True))
        rules['gain_shrinks_with_budget'] = dict(est, size=n, verdict=sign_verdict(
            est, 'shrinks with budget', 'grows with budget', 'not determined'))
        if 'paired_gain' in q[n]:
            pg = q[n]['paired_gain']
            est = estimate(pg['point'], pg['boot'])
            rules['replication'] = dict(est, size=n, budget=b, wins=pg['wins'], ties=pg['ties'], losses=pg['losses'],
                                        verdict=sign_verdict(est, 'replicates', 'reversed', 'not replicated'))
    return out


def law_verdict(est):
    if est.get('censored'):
        return 'censored'
    lo, hi = est['lo'], est['hi']
    if LINEAR_BAND[0] <= lo and hi <= LINEAR_BAND[1]:
        return 'proportional'
    if hi < LINEAR_BAND[0]:
        return 'sublinear'
    if lo > LINEAR_BAND[1]:
        return 'superlinear'
    return 'not determined'


def sign_verdict(est, above, below, neither):
    if est.get('censored'):
        return 'censored'
    return above if est['lo'] > 0 else below if est['hi'] < 0 else neither


def every_size_verdict(ratios):
    if any(r.get('censored') for r in ratios):
        return 'censored'
    if all(r['lo'] > 1 for r in ratios):
        return 'reduces the budget'
    if all(r['hi'] < 1 for r in ratios):
        return 'increases the budget'
    return 'not determined'


def rule_verdicts(rules):
    """Flat name -> verdict for one family's rules."""
    flat = {}
    for key, value in rules.items():
        if key == 'scaling_law':
            flat.update({f'scaling law, {policy}': v['verdict'] for policy, v in value.items()})
        elif key == 'amplification':
            flat['amplification'] = value['reduces_budget']
            flat['amplification with size'] = value['changes_with_size']
        else:
            flat[key.replace('_', ' ')] = value['verdict']
    return flat


def overall(families):
    """A statement about the simulator as a whole needs every family to give the same verdict."""
    flat = [rule_verdicts(f['rules']) for f in families.values()]
    return {name: flat[0][name] if len({f.get(name) for f in flat}) == 1 else 'families disagree' for name in flat[0]}


def analyse(cells, cfg):
    rng = np.random.default_rng(BOOT_SEED)
    out = {}
    for family in cfg.families:
        q = {n: cell_quantities(cells[family, n], weights(rng, len(cells[family, n].sinks), cfg.reps), cfg)
             for n in cfg.sizes}
        out[family] = analyse_family(family, q, cfg)
    return out


# ---------------------------------------------------------------- hard checks
def prefix_task(task):
    """Short runs against the long curve, and the replay against the environment's own trace."""
    family, n, seed, budgets = task
    graph = make_graph(family, seed, n)
    snapshot = sample_episode(graph, seed + EPISODE_OFFSET)
    cap, bad, count = budget_cap(n), [], 0
    for policy in POLICIES:
        _, actions = run_public_policy(graph, snapshot, policy, cap, p_catch=P_CATCH)
        curve = replay(graph, snapshot, actions) * (cap + 1 if policy == 'none' else 1)
        for b in budgets:
            short, _ = run_public_policy(graph, snapshot, policy, b, p_catch=P_CATCH)
            count += 1
            if short != curve[b]:
                bad.append(f'prefix {family} n={n} seed={seed} {policy} budget {b}: {short} != {curve[b]}')
        if policy != 'none':
            env = OversightEnv(graph, snapshot, budget=cap, p_catch=P_CATCH)
            for a in actions:
                env.step(a)
            trace = [row['sink_errors_after'] for row in env.final_audit()['trace']]
            count += 1
            if trace != curve[1:]:
                bad.append(f'trace {family} n={n} seed={seed} {policy}: replay differs from the environment')
    return count, bad


def hard_checks(cells, endpoint_mismatches, cfg, mapper):
    bad = [f'{endpoint_mismatches} replayed curves do not end at the value run_public_policy returned'] \
        if endpoint_mismatches else []
    for (family, n), cell in cells.items():
        for policy in POLICIES:
            if (np.diff(cell.curves[policy], axis=1) > 0).any():
                bad.append(f'sink errors increase with budget: {family} n={n} {policy}')
        if (cell.curves['none'] != cell.curves['none'][:, :1]).any():
            bad.append(f'no-review curve is not flat: {family} n={n}')
    n = cfg.rule_size
    tasks = [(f, n, s, cfg.prefix_budgets) for f in cfg.families for s in cfg.graph_seeds[:cfg.prefix_graphs]]
    done = 0
    for count, errors in mapper(prefix_task, tasks):
        done += count
        bad += errors
    if bad:
        raise SystemExit('hard check failed (a bug, not a result):\n' + '\n'.join(bad[:20]))
    return dict(endpoint_mismatches=0, monotone_violations=0, prefix_and_trace_comparisons=done,
                episodes=sum(len(c.seeds) * len(POLICIES) for c in cells.values()))


# ---------------------------------------------------------------- integrity gates
def read_v3(path=V3_EPISODES):
    with open(path, encoding='utf-8-sig') as handle:
        return {(r['family'], int(r['graph_seed']), r['policy']): int(r['sink_errors'])
                for r in csv.DictReader(handle) if r['policy'] in RULES}


def gate_task(task):
    family, seed = task
    graph = make_graph(family, seed, 500)
    same = graph.parents == generate_graph(family, seed).parents
    snapshot = sample_episode(graph, seed + EPISODE_OFFSET)
    return family, seed, same, {p: run_public_policy(graph, snapshot, p, 50, p_catch=P_CATCH)[0] for p in RULES}


def gate_benchmark(reference, mapper, seeds=GATE_SEEDS, families=('modular', 'ba', 'er'), log=print):
    """The current tree must reproduce the frozen v3 per-episode sink errors and its default graphs."""
    bad, compared = [], 0
    for family, seed, same, got in mapper(gate_task, [(f, s) for f in families for s in seeds]):
        if not same:
            bad.append(f'{family} seed {seed}: generator call differs from generate_graph')
        for policy, value in got.items():
            compared += 1
            if reference.get((family, seed, policy)) != value:
                bad.append(f'{family} seed {seed} {policy}: {value} != {reference.get((family, seed, policy))}')
    if bad:
        raise SystemExit('integrity gate failed:\n' + '\n'.join(bad[:20]))
    log(f'gate: {compared} benchmark episodes reproduce the frozen v3 file; generators match')
    return dict(benchmark_episodes=compared)


# ---------------------------------------------------------------- Part C
def distinct_particles(belief):
    packed = np.packbits(np.vstack([belief.B, belief.C]), axis=0)
    return len({packed[:, j].tobytes() for j in range(packed.shape[1])})


def belief_trace(family, seed):
    """The belief-greedy episode of graph_scale.run_family, with the particle set inspected per step.

    The setup repeats run_family line by line up to the belief; every draw it makes after that
    comes from generators this loop does not share with it.
    """
    rng, rng_np = random.Random(seed), np.random.default_rng(seed)
    parents = {'modular': gs.gen_modular, 'ba': gs.gen_ba, 'er': gs.gen_er}[family](seed)
    topo, children = gs.topo_order(parents)
    coins, edge_prob = gs.make_coins(parents, rng)
    types = [rng.randrange(gs.K) for _ in range(gs.N)]
    base = gs.sample_base(rng_np, types)
    conf = gs.make_conf(base, types, rng)
    sinks = set(i for i in range(gs.N) if not children[i]) or set(range(gs.N - 20, gs.N))
    prior = [gs.conf_posterior(conf[i], gs.P_TYPE[types[i]]) for i in range(gs.N)]
    belief = gs.ParticleBelief(parents, topo, sinks, edge_prob, prior, gs.P_CATCH,
                               n_particles=gs.N_PARTICLES, seed=10_000 + seed)
    catch = random.Random(1_000_000 + seed)
    base = list(base)
    err = gs.propagate(base, parents, topo, coins, catch)
    available, distinct, flags = [True] * gs.N, [], []
    for _ in range(gs.BUDGET):
        a = belief.best_action(available)
        available[a] = False
        flagged, err = gs.review_step(a, base, err, parents, topo, coins, catch)
        belief.observe(a, flagged)
        distinct.append(distinct_particles(belief))
        flags.append(bool(flagged))
    return gs.sink_error(err, sinks), distinct, flags, belief.n_degenerate


def table_task(task):
    family, seed = task
    row = gs.run_family(family, seed)
    errors, distinct, flags, unexplained = belief_trace(family, seed)
    return family, seed, {k: row[k] for k in TABLE_KEYS}, errors, distinct, flags, unexplained


def gate_table(mapper, log=print):
    """Seeds 1-5 must reproduce scale500_table.md, and the instrumented loop must agree on them."""
    if (gs.N, gs.BUDGET) != (500, 50):
        raise SystemExit('graph_scale is not at its published setting (N=500, budget 50)')
    rows, bad = {}, []
    for family, seed, row, errors, *_ in mapper(table_task, [(f, s) for f in PUBLISHED_TABLE for s in TABLE_SEEDS]):
        rows.setdefault(family, []).append(row)
        if errors != row['belief_greedy']:
            bad.append(f'{family} seed {seed}: instrumented belief loop {errors} != {row["belief_greedy"]}')
    for family, want in PUBLISHED_TABLE.items():
        got = tuple(np.mean([r[k] for r in rows[family]]) for k in ('no_review', 'threshold', 'belief_greedy', 'oracle_greedy'))
        if any(abs(a - b) > 1e-9 for a, b in zip(got, want)):
            bad.append(f'{family}: {got} != published {want}')
    if bad:
        raise SystemExit('integrity gate failed:\n' + '\n'.join(bad))
    log('gate: graph_scale seeds 1-5 reproduce scale500_table.md; instrumented belief loop agrees')
    return dict(table_seeds=len(TABLE_SEEDS))


def part_c(cfg, mapper, log=print):
    rng = np.random.default_rng(BOOT_SEED)
    rows, bad = {f: [] for f in cfg.families}, []
    for family, seed, row, errors, distinct, flags, unexplained in mapper(
            table_task, [(f, s) for f in cfg.families for s in cfg.confirm_seeds]):
        if errors != row['belief_greedy']:
            bad.append(f'{family} seed {seed}: instrumented belief loop {errors} != {row["belief_greedy"]}')
        rows[family].append(dict(seed=seed, **row, distinct=distinct, flags=flags, unexplained=unexplained))
    if bad:
        raise SystemExit('hard check failed (a bug, not a result):\n' + '\n'.join(bad[:20]))
    out = {}
    for family in cfg.families:
        rs = sorted(rows[family], key=lambda r: r['seed'])
        d = np.array([r['threshold'] - r['belief_greedy'] for r in rs], float)
        est = estimate(d.mean(), (weights(rng, len(d), cfg.reps) @ d) / len(d))
        others = np.array([min(r[k] for k in ('random', 'threshold', 'hub', 'belief_greedy')) for r in rs])
        at_tenth = [r['distinct'][np.flatnonzero(r['flags'])[9]] for r in rs if sum(r['flags']) >= 10]
        out[family] = dict(
            seeds=len(rs), means={k: float(np.mean([r[k] for r in rs])) for k in TABLE_KEYS},
            threshold_minus_belief=dict(est, belief_lower=int((d > 0).sum()), ties=int((d == 0).sum()),
                                        threshold_lower=int((d < 0).sum())),
            verdict='stands' if not est.get('censored') and est['lo'] > 0 else 'not supported',
            oracle_beaten_in=int((others < np.array([r['oracle_greedy'] for r in rs])).sum()),
            distinct_particles=dict(
                median_after_review=[float(np.median([r['distinct'][k] for r in rs])) for k in range(len(rs[0]['distinct']))],
                seeds_with_ten_flags=len(at_tenth),
                after_tenth_flag=dict(zip(('q25', 'median', 'q75'), map(float, np.percentile(at_tenth, [25, 50, 75]))))
                if at_tenth else None),
            unexplained_flags=dict(total=int(sum(r['unexplained'] for r in rs)),
                                   seeds=int(sum(r['unexplained'] > 0 for r in rs))))
        log(f'  part C {family}: threshold - belief = {est["value"]:+.2f}, {out[family]["verdict"]}')
    return out


# ---------------------------------------------------------------- study
def study(cfg=Config(), mapper=map, log=print, run_part_c=True):
    """Parts A to C for a configuration. The gates are run by main(), not here."""
    log(f'collecting {len(cfg.families) * len(cfg.sizes) * len(cfg.graph_seeds)} graphs x {len(POLICIES)} policies')
    cells, mismatches = collect(cfg, mapper, log)
    checks = hard_checks(cells, mismatches, cfg, mapper)
    log(f'hard checks passed: {checks}')
    families = analyse(cells, cfg)
    results = dict(hard_checks=checks, families=families, overall=overall(families))
    for family in cfg.families:
        log(f'  {family}: ' + '; '.join(f'{k} = {v}' for k, v in rule_verdicts(families[family]['rules']).items()))
    log('  all families: ' + '; '.join(f'{k} = {v}' for k, v in results['overall'].items()))
    if run_part_c:
        results['part_c'] = part_c(cfg, mapper, log)
    return results, cells


def save_curves(cells, path):
    np.savez_compressed(path, **{f'{family}/{n}/{policy}': cell.curves[policy].astype(np.int16)
                                 for (family, n), cell in cells.items() for policy in POLICIES},
                        **{f'{family}/{n}/sinks': cell.sinks.astype(np.int16) for (family, n), cell in cells.items()},
                        **{f'{family}/{n}/seeds': np.array(cell.seeds) for (family, n), cell in cells.items()})


# ---------------------------------------------------------------- figures
INK, MUTED, GRIDLINE = '#191919', '#666666', '#e6e6e6'
# key, label, colour, marker: the marker repeats the identity that colour carries.
SERIES = (('marginal', 'graph-aware (marginal)', '#257de0', 'o'), ('confidence', 'least confident first', '#f47230', 's'),
          ('random', 'random order', '#00b894', '^'))
FAMILY_LABEL = {'ba': 'scale-free (BA)', 'er': 'sparse random (ER)', 'modular': 'modular'}
DASH = (0, (4, 3))
DODGE = (0.965, 1.0, 1.035)
MARK = dict(markersize=5.5, markeredgecolor='white', markeredgewidth=1.2)


def _frame(plt, rows, cols, title, note, reference=None):
    """Small multiples with the title, a one-line reading note and the legend stacked above them."""
    from matplotlib.lines import Line2D
    width = 3.1 * cols + 0.7
    note = textwrap.fill(note, int(width * 13.5))
    extra = 0.17 * note.count('\n')              # inches taken by the note's further lines
    height = 2.5 * rows + 1.0 + extra
    fig, axes = plt.subplots(rows, cols, figsize=(width, height), squeeze=False, sharex=True, sharey=True)
    fig.text(0.012, 1 - 0.10 / height, title, ha='left', va='top', fontsize=12, color=INK, fontweight='bold')
    fig.text(0.012, 1 - 0.36 / height, note, ha='left', va='top', fontsize=8.5, color=MUTED, linespacing=1.3)
    handles = [Line2D([], [], color=c, linewidth=2, marker=m, label=label, **MARK) for _, label, c, m in SERIES]
    if reference:
        handles.append(Line2D([], [], color=MUTED, linewidth=1.5, linestyle=DASH, label=reference))
    fig.legend(handles=handles, loc='upper left', ncol=len(handles), frameon=False, fontsize=8.5, labelcolor=INK,
               bbox_to_anchor=(0.004, 1 - (0.52 + extra) / height), handlelength=2.6, columnspacing=1.8)
    for ax in axes.flat:
        ax.grid(True, color=GRIDLINE, linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ('top', 'right'):
            ax.spines[side].set_visible(False)
        for side in ('left', 'bottom'):
            ax.spines[side].set_color(GRIDLINE)
        ax.tick_params(which='both', colors=MUTED, labelsize=8, length=0)
    return fig, axes, 1 - (0.92 + extra) / height


def _points(ax, xs, ests, color, marker, shift=1.0):
    """A line through the defined estimates, each with its interval as a thin whisker.

    `shift` moves a series sideways by a constant factor so that whiskers at one size do not hide
    each other on the logarithmic size axis.
    """
    pts = [(x * shift, e) for x, e in zip(xs, ests) if e.get('value') is not None]
    for x, e in pts:
        if 'lo' in e:
            ax.plot([x, x], [e['lo'], e['hi']], color=color, linewidth=1, alpha=0.6)
    if pts:
        ax.plot([x for x, _ in pts], [e['value'] for _, e in pts], color=color, linewidth=2, marker=marker,
                solid_capstyle='round', **MARK)


def _log_sizes(ax, sizes):
    ax.set_xscale('log')
    ax.set_xticks(sizes)
    ax.set_xticklabels([str(n) for n in sizes])
    ax.minorticks_off()


def _save(fig, plt, top, path):
    fig.tight_layout(rect=(0, 0, 1, top))
    fig.savefig(path, dpi=160, facecolor='white')
    plt.close(fig)
    return path


def figures(results, out, cfg=Config()):
    """Three static figures from the reported numbers. Nothing is computed here."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plain = FuncFormatter(lambda value, _: f'{value:g}')
    fams, sizes, graphs = list(cfg.families), list(cfg.sizes), len(cfg.graph_seeds)
    data, label, small = results['families'], dict(fontsize=8.5, color=INK), dict(fontsize=9, color=INK)
    paths = []

    fig, axes, top = _frame(
        plt, len(fams), len(sizes), 'Errors removed as the review budget grows',
        f'Each panel is one graph family at one size ({graphs} graphs). Higher is better. '
        'The reference reads the hidden errors, so no deployable policy can use it.',
        reference='hidden-state reference')
    grid = [100 * f for f in GRID]
    for i, family in enumerate(fams):
        for j, n in enumerate(sizes):
            ax, cell = axes[i][j], data[family]['cells'][str(n)]['policies']
            ax.plot(grid, cell['oracle']['caught_grid'], color=MUTED, linewidth=1.5, linestyle=DASH)
            for key, _, color, marker in SERIES:
                ax.plot(grid, cell[key]['caught_grid'], color=color, linewidth=2, solid_capstyle='round',
                        marker=marker, markevery=[5, 10, 20, 40], **MARK)
            ax.set_ylim(0, 1)
            ax.set_xlim(0, 41)
            if i == 0:
                ax.set_title(f'{n} nodes', **small)
            if j == 0:
                ax.set_ylabel(f'{FAMILY_LABEL.get(family, family)}\nshare of errors removed', **label)
            if i == len(fams) - 1:
                ax.set_xlabel('reviews, % of nodes', **label)
    paths.append(_save(fig, plt, top, out / 'budget_curves.png'))

    budgets = [b for b in cfg.fixed_budgets if data[fams[0]]['fixed_budget'].get(str(b))]
    fig, axes, top = _frame(
        plt, len(budgets), len(fams), 'Share of conclusions that are right after a fixed number of reviews',
        'Rows: the number of reviews. The size axis is logarithmic. Whiskers: 95% bootstrap intervals over graphs. '
        'The vertical axis does not start at zero.',
        reference='no review')
    lowest = 1.0
    for i, b in enumerate(budgets):
        for j, family in enumerate(fams):
            ax, block = axes[i][j], data[family]['fixed_budget'][str(b)]
            xs = [n for n in sizes if str(n) in block]
            floor = [block[str(n)]['none']['reliability']['value'] for n in xs]
            ax.plot(xs, floor, color=MUTED, linewidth=1.5, linestyle=DASH, zorder=1)
            lowest = min([lowest, *floor])
            for (key, _, color, marker), shift in zip(SERIES, DODGE):
                ests = [block[str(n)][key]['reliability'] for n in xs]
                _points(ax, xs, ests, color, marker, shift)
                lowest = min([lowest, *(e.get('lo', e['value']) for e in ests)])
            _log_sizes(ax, sizes)
            if i == 0:
                ax.set_title(FAMILY_LABEL.get(family, family), **small)
            if j == 0:
                ax.set_ylabel(f'{b} reviews\nconclusions right', **label)
            if i == len(budgets) - 1:
                ax.set_xlabel('nodes', **label)
    axes[0][0].set_ylim(np.floor(lowest * 20) / 20, 1.0)
    paths.append(_save(fig, plt, top, out / 'fixed_budget.png'))

    taus = [t for t in TAUS if t != 0.8]
    fig, axes, top = _frame(
        plt, len(taus), len(fams), 'Reviews needed to remove a fixed share of errors',
        'Both axes are logarithmic. Each panel prints the slope with its 95% interval; a slope of 1 means the '
        'budget grows in proportion to size. Missing points never reached the target.',
        reference='proportional to size (slope 1)')
    for i, tau in enumerate(taus):
        for j, family in enumerate(fams):
            ax, lines = axes[i][j], []
            for (key, name, color, marker), shift in zip(SERIES, DODGE):
                _points(ax, sizes, [data[family]['cells'][str(n)]['policies'][key]['b_star'][str(tau)] for n in sizes],
                        color, marker, shift)
                beta = data[family]['beta'][key][str(tau)]
                lines.append(f'{name}: ' + ('censored' if beta.get('censored') else
                                            f'{beta["value"]:.2f} [{beta["lo"]:.2f}, {beta["hi"]:.2f}]'))
            anchor = [data[family]['cells'][str(n)]['policies']['marginal']['b_star'][str(tau)]['value'] for n in sizes]
            if all(anchor):
                mid = float(np.exp(np.mean(np.log(anchor)) - np.mean(np.log(sizes))))
                ax.plot(sizes, [mid * n for n in sizes], color=MUTED, linewidth=1.5, linestyle=DASH, zorder=1)
            _log_sizes(ax, sizes)
            ax.set_yscale('log')
            ax.yaxis.set_major_formatter(plain)
            ax.text(0.97, 0.04, 'slope\n' + '\n'.join(lines), transform=ax.transAxes, ha='right', va='bottom',
                    fontsize=6.8, color=INK, linespacing=1.35)
            if i == 0:
                ax.set_title(FAMILY_LABEL.get(family, family), **small)
            if j == 0:
                ax.set_ylabel(f'{int(100 * tau)}% of errors removed\nreviews needed', **label)
            if i == len(taus) - 1:
                ax.set_xlabel('nodes', **label)
    paths.append(_save(fig, plt, top, out / 'budget_needed.png'))
    return paths


# ---------------------------------------------------------------- entry point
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


def run_meta(commit, cfg, gates, seconds):
    files = [HERE / 'expert_scaling.py', PROTOCOL, HERE / 'graph_scale.py', HERE / 'belief.py',
             *(ROLE3 / 'dag_role3' / f for f in ('environment.py', 'policies.py', 'graphs.py'))]
    return dict(protocol_commit=commit, families=list(cfg.families), sizes=list(cfg.sizes),
                graph_seeds=[cfg.graph_seeds[0], cfg.graph_seeds[-1]],
                confirm_seeds=[cfg.confirm_seeds[0], cfg.confirm_seeds[-1]], budget_cap='2n/5', p_catch=P_CATCH,
                policies=list(POLICIES), taus=list(TAUS), rule_tau=RULE_TAU, bootstrap_reps=cfg.reps,
                bootstrap_seed=BOOT_SEED, grid_fractions=list(GRID), gates=gates, seconds=round(seconds),
                sha256={f.relative_to(HERE.parent).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                        for f in files})


def save(out, meta, results, cells, cfg, lines):
    """Numbers first, figures last: a plotting failure cannot lose a finished run."""
    out.mkdir(parents=True)
    (out / 'results.json').write_text(json.dumps(dict(meta=meta, **results), indent=1))
    save_curves(cells, out / 'curves.npz')
    (out / 'run.log').write_text('\n'.join(lines) + '\n')
    figures(results, out, cfg)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--gate-only', action='store_true',
                    help='only reproduce published numbers; computes nothing new')
    a = ap.parse_args(argv)
    if not a.gate_only:
        if not a.out:
            ap.error('--out is required for the full study')
        out = Path(a.out)
        if out.exists():
            raise SystemExit(f'{out} exists; the output directory must be new')
        commit = protocol_commit()
    lines = []

    def log(message):
        print(message, flush=True)
        lines.append(message)
    pool = multiprocessing.Pool(a.workers) if a.workers > 1 else None
    mapper = (lambda fn, tasks: pool.imap(fn, tasks)) if pool else map
    try:
        gates = dict(gate_benchmark(read_v3(), mapper, log=log), **gate_table(mapper, log=log))
        if a.gate_only:
            return None
        cfg, t0 = Config(), time.time()
        log(f'protocol commit {commit}; {a.workers} worker(s)')
        results, cells = study(cfg, mapper, log=log)
    finally:
        if pool:
            pool.close()
            pool.join()
    log(f'finished in {time.time() - t0:.0f}s')
    save(out, run_meta(commit, cfg, gates, time.time() - t0), results, cells, cfg, lines)
    return results


if __name__ == '__main__':
    main()
