#!/usr/bin/env python3
"""Two supplementary studies on the dependency-graph benchmark. A SKETCH, not a frozen protocol.

Study A, `checklist`. Can a fixed checklist, which never looks at the model's signal, match the
graph-aware rule (`marginal`)? At what signal quality does it catch up?

Study B, `catch`. Do the verdicts of expert-scaling-v1 survive when the chance of catching an error
depends on where the step sits in the graph?

The script only reads the repository: the simulator and the helper functions of
`experiments/expert_scaling.py`. It writes to --out, which must be outside the repository.
Nothing here has been run on the study seeds. `selftest` checks the mechanics on a hand-written
graph and on two small generated graphs from a throwaway seed block, and prints pass or fail only.

    python3 supp_sketch.py --repo ~/Documents/rl-proposal-gaps selftest [--workers 2]
    python3 supp_sketch.py --repo ~/Documents/rl-proposal-gaps checklist --out DIR --workers 8
    python3 supp_sketch.py --repo ~/Documents/rl-proposal-gaps catch     --out DIR --workers 8
    python3 supp_sketch.py --repo ~/Documents/rl-proposal-gaps v1rules   (gate 1 of `catch`, on its own)
    python3 supp_sketch.py --repo ~/Documents/rl-proposal-gaps smoke     (end-to-end on throwaway graphs)

Every constant in the block "design" is a placeholder until the protocol is frozen.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np


def _repo_path():
    argv = sys.argv
    for i, a in enumerate(argv):
        if a == '--repo' and i + 1 < len(argv):
            return Path(argv[i + 1])
        if a.startswith('--repo='):
            return Path(a.split('=', 1)[1])
    return Path(os.environ.get('RL_REPO', '~/Documents/rl-proposal-gaps'))


REPO = _repo_path().expanduser().resolve()
for _p in (REPO / 'experiments', REPO / 'role3 improvement'):
    if not _p.is_dir():
        raise SystemExit(f'repository folder not found: {_p}')
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import expert_scaling as es                                                  # noqa: E402
from dag_role3.environment import (EpisodeSnapshot, OversightEnv, logit,     # noqa: E402
                                   propagate, sample_episode, sigmoid)
from dag_role3.graphs import DAG                                             # noqa: E402
from dag_role3.policies import choose, marginal_scores, run_public_policy    # noqa: E402

# ------------------------------------------------------------------ design (placeholders)
FAMILIES = ('ba', 'er', 'modular')
P_CATCH = 0.9                  # the repository's value, used by expert-scaling-v1
EPISODE_OFFSET = 20000         # episode seed = graph seed + 20000, the benchmark convention
SIGMA = 1.2                    # noise of the confidence signal on the logit scale (repository value)
DEFAULT_SEP = 1.5              # the repository's separation between wrong and right steps
BOOT_REPS = 2000
BOOT_SEED = 20261227

# Study A
A_SIZE, A_BUDGET = 500, 50
A_SEPS = (0.0, 0.375, 0.75, 1.5)                  # signal quality, from none to the repository's
A_SELECT_SEEDS = tuple(range(200000, 200200))     # the checklist is learned here
A_CONFIRM_SEEDS = tuple(range(201000, 201200))    # and judged here
A_REACH_BINS = 3
A_ENOUGH, A_FAR = 0.9, 0.5                        # reading of the recovered share; no basis yet

# Study B
B_SEEDS = tuple(range(202000, 202200))
B_SIZE, B_BUDGET = 500, 50
B_FIXED_SIZES = (200, 2000)
# (catch probability at the most upstream layer, at the most downstream layer)
B_PROFILES = {'down_mild': (0.9, 0.65), 'down_strong': (0.9, 0.30), 'up_strong': (0.30, 0.9)}
B_CONDITIONS = ('flat', 'down_mild', 'down_strong', 'up_strong',
                'matched:down_mild', 'matched:down_strong', 'matched:up_strong')
B_POLICIES = ('none', 'random', 'confidence', 'marginal', 'marginal_aware')
V1_CHECK_SEEDS = tuple(range(95000, 95010))       # first ten graphs of expert-scaling-v1
V1_CURVES = REPO / 'runs' / 'expert-scaling-v1' / 'curves.npz'
V1_RESULTS = REPO / 'runs' / 'expert-scaling-v1' / 'results.json'
V1_RULES = ('replication', 'gain_shrinks_with_budget', 'fixed_budget')

SELFTEST_SEEDS = (999000, 999001)                 # throwaway; in no study


# ------------------------------------------------------------------ shared mechanics
def run(env, chooser):
    """Step an environment to the end of its budget. Returns (final sink errors, actions)."""
    obs, actions = env.observation(), []
    while not env.done:
        a = int(chooser(obs))
        actions.append(a)
        obs = env.step(a)[0]
    return env.final_audit()['final_sink_errors'], actions


def stock(name, seed):
    """A rule from the repository. The random stream follows run_public_policy."""
    rng = random.Random(seed + 981)
    return lambda obs: choose(obs, name, rng)


def replay(graph, snapshot, actions, catch):
    """Sink errors after 0..len(actions) reviews when step v is caught with probability catch[v].

    With catch = 0.9 everywhere this is expert_scaling.replay."""
    base = list(snapshot.source_errors)
    effective = propagate(graph, base, snapshot.edge_coins)
    curve = [sum(effective[i] for i in graph.sinks)]
    for a in actions:
        if effective[a] and snapshot.review_uniforms[a] < catch[a]:
            base[a] = False
            effective = propagate(graph, base, snapshot.edge_coins)
            curve.append(sum(effective[i] for i in graph.sinks))
        else:
            curve.append(curve[-1])
    return curve


def same_snapshot(a, b):
    return (a.source_errors == b.source_errors and dict(a.edge_coins) == dict(b.edge_coins)
            and dict(a.edge_probs) == dict(b.edge_probs) and a.confidence == b.confidence
            and a.review_uniforms == b.review_uniforms and a.seed == b.seed)


def monotone(curve):
    return all(x >= y for x, y in zip(curve, curve[1:]))


def pool(workers):
    """A mapper over tasks. Order of results is not relied on."""
    if workers <= 1:
        return None, map
    p = multiprocessing.Pool(workers)
    return p, lambda fn, tasks: p.imap_unordered(fn, tasks, chunksize=1)


def file_hashes():
    """sha256 of this script and of the protocol files beside it: ties a result to its design."""
    here = Path(__file__).resolve()
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [here] + sorted(here.parent.glob('方案*.md'))}


def repo_head():
    """Commit of the repository the simulator was read from, and whether tracked files differ from it."""
    try:
        head = subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(['git', '-C', str(REPO), 'status', '--porcelain', '--untracked-files=no'],
                               capture_output=True, text=True).stdout.strip()
        return dict(commit=head or None, tracked_files_modified=bool(dirty))
    except OSError:
        return dict(commit=None, tracked_files_modified=None)


# ------------------------------------------------------------------ Study A: signal quality
def sample_graded(graph, seed, sep):
    """The repository's sample_episode with the separation of the confidence signal as a parameter.

    The draws are made in the repository's order. The hidden errors, the edge coins, the review
    draws and the noise of the signal are therefore the same at every `sep`; only the mean of
    the signal moves. sep = 1.5 reproduces sample_episode exactly (hard check on every graph)."""
    rng = random.Random(seed)
    edge_coins, edge_probs = {}, {}
    for v, ps in enumerate(graph.parents):
        for u in ps:
            p = graph.spike_probability
            if p is None:
                w = rng.uniform(0.5, 1.5)
                p = 1.0 - math.exp(-graph.lam * w)
            edge_probs[u, v] = p
            edge_coins[u, v] = rng.random() < p
    base = tuple(rng.random() < graph.rates[graph.types[i]] for i in range(graph.n))
    review_uniforms = tuple(rng.random() for _ in range(graph.n))
    conf = []
    for i in range(graph.n):
        mean = (-sep if base[i] else sep) - 0.4 * (graph.rates[graph.types[i]] - 0.15)
        conf.append(sigmoid(mean + rng.gauss(0, SIGMA)))
    return EpisodeSnapshot(base, edge_coins, edge_probs, tuple(conf), review_uniforms, seed)


def belief(graph, conf, sep):
    """P(own error | confidence, type) when the planner knows the true separation.

    sep = 1.5 equals the environment's own initial_belief; sep = 0 equals the type's base rate
    up to rounding."""
    out = []
    for i, c in enumerate(conf):
        prior = float(graph.rates[graph.types[i]])
        if prior in (0.0, 1.0):
            out.append(prior)
            continue
        z, bias = logit(c), -0.4 * (prior - 0.15)
        mu_err, mu_good = -sep + bias, sep + bias
        llr = ((z - mu_good) ** 2 - (z - mu_err) ** 2) / (2 * SIGMA ** 2)
        out.append(sigmoid(logit(prior) + llr))
    return np.array(out, dtype=np.float64)


class GradedEnv(OversightEnv):
    """The stock environment, except that the starting belief uses the true separation."""

    def __init__(self, graph, snapshot, budget, sep):
        self._sep = float(sep)
        super().__init__(graph, snapshot, budget=budget, p_catch=P_CATCH)

    def reset(self):
        super().reset()
        self._belief_base = belief(self.graph, self.snapshot.confidence, self._sep)
        return self.observation()


def resolution(sep):
    """Chance that a wrong step gets lower confidence than a right step of the same type.

    Formula for two normal signals with the same spread; nothing is simulated."""
    return 0.5 * (1.0 + math.erf(sep / SIGMA))


# ------------------------------------------------------------------ Study A: the checklist
def categories(graph, bins=A_REACH_BINS):
    """Category of every step: its type, and how many final conclusions depend on it (thirds).

    Both are known before any model output exists. The thirds are by rank inside the graph, so
    every graph has thirds of equal size; ties in reach are split by step number."""
    order = np.argsort(np.asarray(graph.sink_reach), kind='stable')
    rank = np.empty(graph.n, dtype=np.int64)
    rank[order] = np.arange(graph.n)
    return np.asarray(graph.types, dtype=np.int64) * bins + (rank * bins) // graph.n


def n_categories(graph, bins=A_REACH_BINS):
    return len(graph.rates) * bins


def solo_savings(graph, snapshot):
    """Wrong final conclusions that disappear when one step's own error alone is removed.

    Reads the hidden truth. Used on the selection graphs only, as a stand-in for what a lab
    learns from past projects whose errors were found afterwards."""
    base = list(snapshot.source_errors)
    before = sum(propagate(graph, base, snapshot.edge_coins)[i] for i in graph.sinks)
    out = np.zeros(graph.n)
    for v in range(graph.n):
        if base[v]:
            base[v] = False
            after = propagate(graph, base, snapshot.edge_coins)
            out[v] = before - sum(after[i] for i in graph.sinks)
            base[v] = True
    return out


def learn_task(task):
    family, n, seed = task
    graph = es.make_graph(family, seed, n)
    snapshot = sample_graded(graph, seed + EPISODE_OFFSET, DEFAULT_SEP)
    cat, k = categories(graph), n_categories(graph)
    saved = np.bincount(cat, weights=solo_savings(graph, snapshot), minlength=k)
    return family, saved, np.bincount(cat, minlength=k).astype(float)


def learn_checklists(n, seeds, mapper, families=FAMILIES):
    """One frozen order of categories per family: most valuable category first."""
    saved, count = {}, {}
    for family, s, c in mapper(learn_task, [(f, n, seed) for f in families for seed in seeds]):
        saved[family] = saved.get(family, 0) + s
        count[family] = count.get(family, 0) + c
    out = {}
    for family in families:
        value = np.divide(saved[family], count[family], out=np.zeros_like(saved[family]),
                          where=count[family] > 0)
        order = sorted(range(len(value)), key=lambda c: (-value[c], c))
        out[family] = dict(order=order, value=[float(value[c]) for c in order],
                           steps=[int(count[family][c]) for c in order])
    return out


def checklist_order(graph, order, seed):
    """Steps in the frozen order of categories; a seeded random order inside a category."""
    place = {c: i for i, c in enumerate(order)}
    cat = categories(graph)
    rng = random.Random(seed + 4242)
    tie = [rng.random() for _ in range(graph.n)]
    return sorted(range(graph.n), key=lambda v: (place[int(cat[v])], tie[v]))


def a_episode(task):
    """Every rule of Study A on one graph. The rules that ignore the signal are run once."""
    family, n, seed, order = task
    graph = es.make_graph(family, seed, n)
    eseed, budget = seed + EPISODE_OFFSET, es.budget_cap(n)
    flat = np.full(graph.n, P_CATCH)
    base = sample_graded(graph, eseed, DEFAULT_SEP)
    reference = sample_episode(graph, eseed)
    curves, bad = {}, int(not same_snapshot(base, reference))

    def add(name, errors, actions, snapshot):
        nonlocal bad
        curve = replay(graph, snapshot, actions, flat)
        bad += len(curve) != budget + 1 or not monotone(curve) or (errors is not None and curve[-1] != errors)
        curves[name] = curve

    curves['none'] = [replay(graph, base, [], flat)[0]] * (budget + 1)
    add('random', *run(OversightEnv(graph, base, budget=budget, p_catch=P_CATCH), stock('random', eseed)), base)
    add('type_prior', *run_public_policy(graph, base, 'type_prior', budget, p_catch=P_CATCH), base)
    add('checklist', None, checklist_order(graph, order, eseed)[:budget], base)
    add('prior_marginal', *run(GradedEnv(graph, base, budget, 0.0), stock('marginal', eseed)), base)
    for sep in A_SEPS:
        snapshot = sample_graded(graph, eseed, sep)
        add(f'confidence@{sep}', *run(OversightEnv(graph, snapshot, budget=budget, p_catch=P_CATCH),
                                      stock('confidence', eseed)), snapshot)
        add(f'marginal@{sep}', *run(GradedEnv(graph, snapshot, budget, sep), stock('marginal', eseed)), snapshot)
    # Hard checks. At the repository's separation the two rules must equal the repository's own run;
    # with no signal the graph-aware rule must equal the rule that ignores the signal.
    for name in ('confidence', 'marginal'):
        errors, actions = run_public_policy(graph, reference, name, budget, p_catch=P_CATCH)
        bad += curves[f'{name}@{DEFAULT_SEP}'] != es.replay(graph, reference, actions)
    if 0.0 in A_SEPS:
        bad += curves['marginal@0.0'] != curves['prior_marginal']
    return family, seed, len(graph.sinks), curves, bad


def a_collect(n, seeds, checklists, mapper, families=FAMILIES, log=print):
    rows, bad, t0 = {f: [] for f in families}, 0, time.time()
    tasks = [(f, n, seed, checklists[f]['order']) for f in families for seed in seeds]
    for k, (family, seed, sinks, curves, b) in enumerate(mapper(a_episode, tasks), 1):
        rows[family].append((seed, sinks, curves))
        bad += b
        if k % len(seeds) == 0:
            log(f'  {k} of {len(tasks)} graphs, {time.time() - t0:.0f}s')
    for f in families:
        rows[f].sort(key=lambda r: r[0])
    return rows, bad


def stack(rows):
    return {name: np.array([r[2][name] for r in rows], dtype=float) for name in rows[0][2]}


def paired(C, W, x, y, b):
    """Sink errors under x minus under y after b reviews, paired by graph. Above 0: y is better."""
    d = C[x][:, b] - C[y][:, b]
    return dict(es.estimate(float(d.mean()), (W @ d) / len(d)),
                wins=int((d > 0).sum()), ties=int((d == 0).sum()), losses=int((d < 0).sum()))


def recovered(C, W, sep, b, rule='checklist'):
    """Share of marginal's advantage over random that `rule` recovers. Ratio of sums over graphs."""
    num = C['random'][:, b] - C[rule][:, b]
    den = C['random'][:, b] - C[f'marginal@{sep}'][:, b]
    with np.errstate(divide='ignore', invalid='ignore'):
        point, boot = num.sum() / den.sum(), (W @ num) / (W @ den)
    return es.estimate(float(point), boot)


def recovered_reading(est):
    if est.get('censored'):
        return 'censored'
    return ('checklist is enough' if est['lo'] >= A_ENOUGH else
            'checklist is far from enough' if est['hi'] < A_FAR else 'in between')


def a_analyse(rows, reps=BOOT_REPS, budget=A_BUDGET, seps=A_SEPS, families=FAMILIES):
    """STATISTICS. To be run by the study owner on the confirmation graphs, after the hard checks."""
    rng, out = np.random.default_rng(BOOT_SEED), {}
    for family in families:
        C = stack(rows[family])
        W = es.weights(rng, len(rows[family]), reps)
        by_sep = {}
        for sep in seps:
            primary = paired(C, W, 'checklist', f'marginal@{sep}', budget)
            by_sep[str(sep)] = dict(
                resolution=resolution(sep),
                checklist_minus_marginal=dict(primary, verdict=es.sign_verdict(
                    primary, 'marginal better', 'checklist better', 'cannot separate')),
                prior_marginal_minus_marginal=paired(C, W, 'prior_marginal', f'marginal@{sep}', budget),
                type_prior_minus_marginal=paired(C, W, 'type_prior', f'marginal@{sep}', budget),
                checklist_minus_confidence=paired(C, W, 'checklist', f'confidence@{sep}', budget),
                confidence_minus_marginal=paired(C, W, f'confidence@{sep}', f'marginal@{sep}', budget))
            share = recovered(C, W, sep, budget)
            by_sep[str(sep)]['recovered_share'] = dict(share, reading=recovered_reading(share))
        not_beaten = [s for s in seps if by_sep[str(s)]['checklist_minus_marginal']['verdict'] != 'marginal better']
        out[family] = dict(
            by_separation=by_sep,
            checklist_minus_prior_marginal=paired(C, W, 'checklist', 'prior_marginal', budget),
            # Highest tested signal quality at which marginal is NOT shown to beat the checklist.
            catch_up_separation=max(not_beaten) if not_beaten else None,
            mean_sink_errors={name: float(C[name][:, budget].mean()) for name in C})
    return out


def a_overall(analysis):
    """A statement about the simulator needs the three families to agree."""
    points = {f: a['catch_up_separation'] for f, a in analysis.items()}
    same = len(set(points.values())) == 1
    return dict(catch_up_separation=next(iter(points.values())) if same else 'families disagree', by_family=points)


def study_checklist(out, workers, log):
    if set(A_SELECT_SEEDS) & set(A_CONFIRM_SEEDS):
        raise SystemExit('selection and confirmation seeds overlap')
    p, mapper = pool(workers)
    try:
        log(f'learning the checklist on {len(A_SELECT_SEEDS)} graphs per family')
        checklists = learn_checklists(A_SIZE, A_SELECT_SEEDS, mapper)
        text = json.dumps(checklists, indent=1, sort_keys=True)
        (out / 'checklist.json').write_text(text)
        digest = hashlib.sha256(text.encode()).hexdigest()
        log(f'checklist frozen, sha256 {digest}')
        log(f'confirmation: {len(A_CONFIRM_SEEDS)} graphs per family')
        rows, bad = a_collect(A_SIZE, A_CONFIRM_SEEDS, checklists, mapper, log=log)
    finally:
        if p:
            p.close()
            p.join()
    log(f'hard checks: {bad} failure(s)')
    np.savez_compressed(out / 'curves.npz', **{f'{f}/{name}': np.array([r[2][name] for r in rows[f]], np.int16)
                                               for f in rows for name in rows[f][0][2]},
                        **{f'{f}/seeds': np.array([r[0] for r in rows[f]]) for f in rows})
    if bad:
        raise SystemExit('a hard check failed: this is a bug, not a result. No analysis was written.')
    analysis = a_analyse(rows)
    meta = dict(study='checklist', size=A_SIZE, budget=A_BUDGET, separations=A_SEPS,
                resolution={str(s): resolution(s) for s in A_SEPS},
                selection_seeds=[A_SELECT_SEEDS[0], A_SELECT_SEEDS[-1]],
                confirmation_seeds=[A_CONFIRM_SEEDS[0], A_CONFIRM_SEEDS[-1]],
                checklist_sha256=digest, bootstrap_reps=BOOT_REPS, bootstrap_seed=BOOT_SEED,
                hard_check_failures=bad, repository=repo_head(), files=file_hashes())
    (out / 'results.json').write_text(json.dumps(dict(meta=meta, families=analysis, overall=a_overall(analysis)),
                                                 indent=1, default=float))


# ------------------------------------------------------------------ Study B: catch by position
def catch_profile(graph, kind):
    """Catch probability of every step under one condition.

    Position is the layer of the step: 0 for a step with nothing upstream, growing downstream;
    divided by the deepest layer of the graph. `matched:X` is flat at the graph's own average of
    profile X, so it has the same average catch probability but no dependence on position."""
    if kind == 'flat':
        return np.full(graph.n, P_CATCH)
    if kind.startswith('matched:'):
        return np.full(graph.n, float(catch_profile(graph, kind.split(':', 1)[1]).mean()))
    upstream, downstream = B_PROFILES[kind]
    layers = np.asarray(graph.layers, dtype=float)
    x = layers / layers.max() if layers.max() > 0 else np.zeros(graph.n)
    return upstream + (downstream - upstream) * x


def fix_outcomes(snapshot, catch):
    """A snapshot on which the stock environment, which believes in a flat 0.9, catches step v
    exactly when the original draw is below catch[v]. Used for the planner that does not know."""
    never = math.nextafter(1.0, 0.0)
    draws = tuple(0.0 if u < c else never for u, c in zip(snapshot.review_uniforms, catch))
    return EpisodeSnapshot(snapshot.source_errors, dict(snapshot.edge_coins), dict(snapshot.edge_probs),
                           snapshot.confidence, draws, snapshot.seed)


class AwareEnv(OversightEnv):
    """The planner knows each step's own catch probability: the transition and the belief update
    after a miss both use it."""

    def __init__(self, graph, snapshot, budget, catch):
        self._catch = np.asarray(catch, dtype=float)
        super().__init__(graph, snapshot, budget=budget, p_catch=P_CATCH)

    def step(self, action):
        if isinstance(action, (int, np.integer)) and not isinstance(action, (bool, np.bool_)) \
                and 0 <= action < self.graph.n:
            self.p_catch = float(self._catch[int(action)])
        return super().step(action)


def aware_chooser(catch):
    """marginal's score times the chance that the review catches anything."""
    def chooser(obs):
        available = np.flatnonzero(obs['mask'])
        score = marginal_scores(obs) * catch
        return int(available[np.argmax(score[available])])
    return chooser


def b_condition(graph, snapshot, eseed, budget, kind):
    catch = catch_profile(graph, kind)
    naive = fix_outcomes(snapshot, catch)
    curves, bad = {}, 0
    curves['none'] = [replay(graph, snapshot, [], catch)[0]] * (budget + 1)
    for name in ('random', 'confidence', 'marginal'):
        errors, actions = run(OversightEnv(graph, naive, budget=budget, p_catch=P_CATCH), stock(name, eseed))
        curves[name] = replay(graph, snapshot, actions, catch)
        bad += curves[name][-1] != errors
    if kind == 'flat':
        # Scaling every score by the same 0.9 cannot change the choice; rounding could. Copy.
        curves['marginal_aware'] = list(curves['marginal'])
    else:
        errors, actions = run(AwareEnv(graph, snapshot, budget, catch), aware_chooser(catch))
        curves['marginal_aware'] = replay(graph, snapshot, actions, catch)
        bad += curves['marginal_aware'][-1] != errors
    bad += sum(len(c) != budget + 1 or not monotone(c) for c in curves.values())
    return curves, bad


def b_episode(task):
    family, n, seed, budget, conditions = task
    graph = es.make_graph(family, seed, n)
    eseed = seed + EPISODE_OFFSET
    snapshot = sample_episode(graph, eseed)
    out, bad = {}, 0
    for kind in conditions:
        out[kind], b = b_condition(graph, snapshot, eseed, budget, kind)
        bad += b
    # Hard check: the flat condition is the repository's own procedure.
    if 'flat' in out:
        for name in ('random', 'confidence', 'marginal'):
            errors, actions = run_public_policy(graph, snapshot, name, budget, p_catch=P_CATCH)
            bad += out['flat'][name] != es.replay(graph, snapshot, actions)[:budget + 1]
    return family, n, seed, len(graph.sinks), out, bad


def b_collect(cells, seeds, mapper, conditions=B_CONDITIONS, families=FAMILIES, log=print):
    """cells: {size: budget}. Returns rows[family, size] = [(seed, sinks, {condition: curves})]."""
    tasks = [(f, n, seed, b, conditions) for n, b in sorted(cells.items(), reverse=True)
             for f in families for seed in seeds]
    rows, bad, t0 = {}, 0, time.time()
    for k, (family, n, seed, sinks, out, b) in enumerate(mapper(b_episode, tasks), 1):
        rows.setdefault((family, n), []).append((seed, sinks, out))
        bad += b
        if k % (len(families) * len(seeds)) == 0:
            log(f'  {k} of {len(tasks)} graphs, {time.time() - t0:.0f}s')
    for key in rows:
        rows[key].sort(key=lambda r: r[0])
    return rows, bad


def v1_reproduction(mapper, log=print):
    """The flat condition, run by this script on the first ten graphs of expert-scaling-v1, must
    equal the curves that run saved. Returns the number of curves that differ."""
    if not V1_CURVES.exists():
        raise SystemExit(f'not found: {V1_CURVES}')
    saved = np.load(V1_CURVES)
    cap, bad = es.budget_cap(B_SIZE), 0
    tasks = [(f, B_SIZE, seed, cap, ('flat',)) for f in FAMILIES for seed in V1_CHECK_SEEDS]
    for family, n, seed, sinks, out, b in mapper(b_episode, tasks):
        row = list(saved[f'{family}/{n}/seeds']).index(seed)
        bad += b
        for name in ('none', 'random', 'confidence', 'marginal'):
            bad += list(saved[f'{family}/{n}/{name}'][row]) != out['flat'][name]
    log(f'reproduction of expert-scaling-v1 on {len(tasks)} graphs: {bad} difference(s)')
    return bad


def b_rules(rows, family, kind, W500, Wsmall, Wlarge, marginal='marginal'):
    """The three v1 rules that do not need every size, with v1's thresholds. STATISTICS."""
    def curves(n, name):
        return np.array([r[2][kind][name] for r in rows[family, n]], dtype=float)

    def gain(f, boot):
        b = es.at_fraction(f, B_SIZE)
        m, c = curves(B_SIZE, marginal), curves(B_SIZE, 'confidence')
        if boot:
            return es.caught(W500 @ m)[:, b] - es.caught(W500 @ c)[:, b]
        return es.caught(m.sum(axis=0))[b] - es.caught(c.sum(axis=0))[b]

    out = {}
    d = curves(B_SIZE, 'confidence')[:, B_BUDGET] - curves(B_SIZE, marginal)[:, B_BUDGET]
    est = es.estimate(float(d.mean()), (W500 @ d) / len(d))
    out['replication'] = dict(est, wins=int((d > 0).sum()), ties=int((d == 0).sum()), losses=int((d < 0).sum()),
                              verdict=es.sign_verdict(est, 'replicates', 'reversed', 'not replicated'))
    est = es.estimate(gain(0.05, False) - gain(0.4, False), gain(0.05, True) - gain(0.4, True))
    out['gain_shrinks_with_budget'] = dict(est, verdict=es.sign_verdict(
        est, 'shrinks with budget', 'grows with budget', 'not determined'))
    small, large = B_FIXED_SIZES
    if (family, small) in rows and (family, large) in rows:
        s, l = curves(small, marginal), curves(large, marginal)
        est = es.estimate(es.caught(l.sum(axis=0))[B_BUDGET] - es.caught(s.sum(axis=0))[B_BUDGET],
                          es.caught(Wlarge @ l)[:, B_BUDGET] - es.caught(Wsmall @ s)[:, B_BUDGET])
        out['fixed_budget'] = dict(est, verdict=es.sign_verdict(est, 'rises with size', 'falls with size',
                                                                'not determined'))
    d = curves(B_SIZE, 'marginal')[:, B_BUDGET] - curves(B_SIZE, 'marginal_aware')[:, B_BUDGET]
    out['knowing_helps'] = dict(es.estimate(float(d.mean()), (W500 @ d) / len(d)))
    return out


def b_analyse(rows, reps=BOOT_REPS, conditions=B_CONDITIONS, families=FAMILIES):
    """STATISTICS. To be run by the study owner, after the hard checks."""
    rng, out = np.random.default_rng(BOOT_SEED), {}
    for family in families:
        W500 = es.weights(rng, len(rows[family, B_SIZE]), reps)
        Ws = {n: es.weights(rng, len(rows[family, n]), reps) for n in B_FIXED_SIZES if (family, n) in rows}
        Wsmall, Wlarge = (Ws.get(n) for n in B_FIXED_SIZES)
        by = {kind: b_rules(rows, family, kind, W500, Wsmall, Wlarge) for kind in conditions}
        flat = {name: rule['verdict'] for name, rule in by['flat'].items() if 'verdict' in rule}
        for kind in conditions:
            by[kind]['same_as_flat'] = {name: by[kind][name]['verdict'] == v for name, v in flat.items()}
        out[family] = by
    return out


def b_overall(analysis, conditions=B_CONDITIONS):
    """A verdict survives a condition only if it is unchanged in all three families."""
    rules = [name for name in next(iter(analysis.values()))['flat'] if name != 'knowing_helps' and name != 'same_as_flat']
    return {kind: {name: all(a[kind]['same_as_flat'].get(name, False) for a in analysis.values()) for name in rules}
            for kind in conditions if kind != 'flat'}


def rows_from_v1(curves_path):
    """The saved curves of expert-scaling-v1 in the layout b_rules reads, as the one condition 'flat'."""
    saved = np.load(curves_path)
    rows = {}
    for f in FAMILIES:
        for n in (B_SIZE,) + B_FIXED_SIZES:
            curves = {name: saved[f'{f}/{n}/{name}'].tolist() for name in ('none', 'random', 'confidence', 'marginal')}
            rows[f, n] = [(int(seed), 0, {'flat': dict({name: c[i] for name, c in curves.items()},
                                                         marginal_aware=curves['marginal'][i])})
                          for i, seed in enumerate(saved[f'{f}/{n}/seeds'].tolist())]
    return rows


def v1_rules_check(curves_path=V1_CURVES, results_path=V1_RESULTS, log=print):
    """Does b_rules compute the three rules the way expert-scaling-v1 did?

    The point values are recomputed from v1's saved curves and compared with v1's results.json.
    Nothing is resampled: the one 'replicate' is the full sample. Intervals are not compared,
    because v1's resampling stream is not reproduced here. Returns the number of differences."""
    rows = rows_from_v1(curves_path)
    v1 = json.loads(Path(results_path).read_text())['families']
    bad = 0
    for f in FAMILIES:
        whole = {n: np.ones((1, len(rows[f, n]))) for n in (B_SIZE,) + B_FIXED_SIZES}
        mine = b_rules(rows, f, 'flat', whole[B_SIZE], whole[B_FIXED_SIZES[0]], whole[B_FIXED_SIZES[1]])
        for rule in V1_RULES:
            here, there = mine[rule]['value'], v1[f]['rules'][rule]['value']
            same = math.isclose(here, there, rel_tol=0, abs_tol=1e-9)
            bad += not same
            log(f'  {f}, {rule}: ' + ('same point value as v1' if same else f'DIFFERENT, {here} here and {there} in v1'))
    return bad


def study_catch(out, workers, log, gates=True):
    if gates:
        log('gate 1: the analysis code against the point values of expert-scaling-v1')
        if v1_rules_check(log=log):
            raise SystemExit('b_rules does not reproduce the point values of expert-scaling-v1: a bug, not a result.')
    p, mapper = pool(workers)
    try:
        if gates:
            log('gate 2: the simulation code against the saved curves of expert-scaling-v1')
            if v1_reproduction(mapper, log):
                raise SystemExit('the flat condition does not reproduce expert-scaling-v1: a bug, not a result.')
        cells = {B_SIZE: es.budget_cap(B_SIZE), **{n: B_BUDGET for n in B_FIXED_SIZES}}
        log(f'{len(B_SEEDS)} graphs per family, sizes and budgets {cells}, {len(B_CONDITIONS)} conditions')
        rows, bad = b_collect(cells, B_SEEDS, mapper, log=log)
    finally:
        if p:
            p.close()
            p.join()
    log(f'hard checks: {bad} failure(s)')
    np.savez_compressed(out / 'curves.npz', **{
        f'{f}/{n}/{kind}/{name}': np.array([r[2][kind][name] for r in rows[f, n]], np.int16)
        for (f, n) in rows for kind in B_CONDITIONS for name in B_POLICIES},
        **{f'{f}/{n}/seeds': np.array([r[0] for r in rows[f, n]]) for (f, n) in rows})
    if bad:
        raise SystemExit('a hard check failed: this is a bug, not a result. No analysis was written.')
    analysis = b_analyse(rows)
    meta = dict(study='catch', seeds=[B_SEEDS[0], B_SEEDS[-1]], cells={str(k): v for k, v in cells.items()},
                profiles=B_PROFILES, conditions=B_CONDITIONS, policies=B_POLICIES, p_catch_flat=P_CATCH,
                bootstrap_reps=BOOT_REPS, bootstrap_seed=BOOT_SEED, hard_check_failures=bad, repository=repo_head(),
                files=file_hashes())
    (out / 'results.json').write_text(json.dumps(dict(meta=meta, families=analysis, overall=b_overall(analysis)),
                                                 indent=1, default=float))


# ------------------------------------------------------------------ self-test (mechanics only)
def toy_graph():
    """Hand-written: two roots feed a hub, the hub feeds two branches, the branches feed two conclusions."""
    parents = ((), (), (0, 1), (2,), (2,), (3,), (3, 4))
    return DAG(parents, types=(0, 1, 0, 2, 1, 2, 0), rates=(0.3, 0.1, 0.05), family='custom', lam=0.8)


def selftest(workers=1):
    ok = []

    def check(name, condition):
        ok.append(bool(condition))
        print(('pass  ' if condition else 'FAIL  ') + name)

    g = toy_graph()
    snap = sample_episode(g, 7)
    flat = np.full(g.n, P_CATCH)

    check('sample_graded at 1.5 equals the repository sampler (toy graph)',
          same_snapshot(sample_graded(g, 7, DEFAULT_SEP), snap))
    low = sample_graded(g, 7, 0.0)
    check('hidden errors, edge coins and review draws do not depend on the separation',
          low.source_errors == snap.source_errors and dict(low.edge_coins) == dict(snap.edge_coins)
          and low.review_uniforms == snap.review_uniforms)
    env = OversightEnv(g, snap, budget=3, p_catch=P_CATCH)
    check('belief at 1.5 equals the environment\'s own starting belief',
          np.array_equal(belief(g, snap.confidence, DEFAULT_SEP), env._belief_base))
    check('belief with no signal equals the base rate of the step type (to rounding)',
          np.allclose(belief(g, low.confidence, 0.0), np.array([g.rates[t] for t in g.types]), rtol=0, atol=1e-12))
    check('resolution: 0.5 with no signal, rising with separation, below 1',
          resolution(0.0) == 0.5 and all(resolution(a) < resolution(b) < 1 for a, b in zip(A_SEPS, A_SEPS[1:])))
    check('replay with a flat 0.9 equals expert_scaling.replay',
          replay(g, snap, [2, 0, 1, 3], flat) == es.replay(g, snap, [2, 0, 1, 3]))
    forced = EpisodeSnapshot((True, False, False, False, False, False, False),
                             {e: True for e in snap.edge_coins}, dict(snap.edge_probs),
                             snap.confidence, (0.5,) * g.n, 7)
    check('replay: an error at a root reaches both conclusions, and a catch there clears both',
          replay(g, forced, [0], flat) == [2, 0])
    check('replay: reviewing downstream of the error repairs nothing',
          replay(g, forced, [2, 5, 6], flat) == [2, 2, 2, 2])
    check('replay: a step whose catch probability is below the draw is missed',
          replay(g, forced, [0], np.full(g.n, 0.4)) == [2, 2])
    check('solo_savings: only the step with its own error saves anything',
          list(solo_savings(g, forced)) == [2, 0, 0, 0, 0, 0, 0])

    cat = categories(g)
    check('categories: one per step, inside the range',
          len(cat) == g.n and cat.min() >= 0 and cat.max() < n_categories(g))
    order = list(range(n_categories(g)))
    a, b = checklist_order(g, order, 1), checklist_order(g, order, 1)
    check('checklist order: a permutation, repeatable, and sorted by the frozen category order',
          sorted(a) == list(range(g.n)) and a == b and [int(cat[v]) for v in a] == sorted(int(c) for c in cat))

    for kind in B_PROFILES:
        c = catch_profile(g, kind)
        up, down = B_PROFILES[kind]
        check(f'catch profile {kind}: ends at the stated values, flat twin has the same average',
              math.isclose(c[0], up) and math.isclose(c[np.argmax(g.layers)], down)
              and math.isclose(catch_profile(g, 'matched:' + kind).mean(), c.mean()))
    check('catch profile flat is 0.9 everywhere', np.array_equal(catch_profile(g, 'flat'), flat))
    c = catch_profile(g, 'down_strong')
    fixed = fix_outcomes(snap, c)
    check('fixed outcomes: the stock environment catches exactly the steps whose draw is below their own probability',
          all((d < P_CATCH) == (u < p) for d, u, p in zip(fixed.review_uniforms, snap.review_uniforms, c)))
    e1, a1 = run(OversightEnv(g, fix_outcomes(snap, flat), budget=4, p_catch=P_CATCH), stock('marginal', 7))
    e2, a2 = run_public_policy(g, snap, 'marginal', 4, p_catch=P_CATCH)
    check('run() with a stock rule equals run_public_policy (toy graph)', (e1, a1) == (e2, a2))
    env = AwareEnv(g, snap, 2, c)
    env.step(6)
    check('AwareEnv uses the reviewed step\'s own catch probability', math.isclose(env.p_catch, c[6]))

    # Two small generated graphs from a throwaway block. Only equalities are checked; no outcome is printed.
    bad_a = bad_b = 0
    lists = {f: dict(order=list(range(30))) for f in FAMILIES}
    for f in FAMILIES:
        for seed in SELFTEST_SEEDS:
            bad_a += a_episode((f, 100, seed, lists[f]['order']))[-1]
            bad_b += b_episode((f, 100, seed, 10, B_CONDITIONS))[-1]
    check('Study A hard checks hold on small generated graphs', bad_a == 0)
    check('Study B hard checks hold on small generated graphs', bad_b == 0)
    if workers > 1:
        # The same small graphs through worker processes, as a real run with --workers would do it.
        p, mapper = pool(workers)
        try:
            again_a = sum(r[-1] for r in mapper(a_episode, [(f, 100, s, lists[f]['order']) for f in FAMILIES for s in SELFTEST_SEEDS]))
            again_b = sum(r[-1] for r in mapper(b_episode, [(f, 100, s, 10, B_CONDITIONS) for f in FAMILIES for s in SELFTEST_SEEDS]))
        finally:
            p.close()
            p.join()
        check(f'the same hard checks hold through {workers} worker processes', again_a == 0 and again_b == 0)
    learned = learn_checklists(100, SELFTEST_SEEDS, map)
    check('learn_checklists returns every category once per family',
          all(sorted(learned[f]['order']) == list(range(30)) for f in FAMILIES))
    # The saved curves of expert-scaling-v1 are only opened, to see that the comparison can find its rows.
    if V1_CURVES.exists():
        saved = np.load(V1_CURVES)
        check('saved v1 curves hold the ten comparison graphs at 500 steps, with one value per budget',
              all(set(V1_CHECK_SEEDS) <= set(saved[f'{f}/{B_SIZE}/seeds'].tolist())
                  and saved[f'{f}/{B_SIZE}/marginal'].shape[1] == es.budget_cap(B_SIZE) + 1 for f in FAMILIES))
    else:
        check(f'saved v1 curves exist at {V1_CURVES}', False)

    # The analysis functions, on made-up arrays with a known answer.
    made = {'random': np.full((8, 3), 10.0), 'checklist': np.full((8, 3), 6.0), 'type_prior': np.full((8, 3), 9.0),
            'prior_marginal': np.full((8, 3), 5.0), 'none': np.full((8, 3), 12.0)}
    for s in A_SEPS:
        made[f'marginal@{s}'] = np.full((8, 3), 6.0 if s == 0.0 else 2.0)
        made[f'confidence@{s}'] = np.full((8, 3), 7.0)
    made['checklist'] = made['checklist'] + np.tile([0.0, 1.0], 4)[:, None]
    for s in A_SEPS:
        made[f'marginal@{s}'] = made[f'marginal@{s}'] + np.tile([1.0, 0.0], 4)[:, None]
    rows = {f: [(i, 2, {k: list(v[i]) for k, v in made.items()}) for i in range(8)] for f in FAMILIES}
    res = a_analyse(rows, reps=200, budget=2)
    one = res['ba']['by_separation']
    check('a_analyse on made-up arrays: marginal better where it is 4 lower, not shown better where the gap is zero on average',
          one['1.5']['checklist_minus_marginal']['verdict'] == 'marginal better'
          and one['0.0']['checklist_minus_marginal']['verdict'] == 'cannot separate'
          and res['ba']['catch_up_separation'] == 0.0 and a_overall(res)['catch_up_separation'] == 0.0)
    # Study B's analysis, on made-up curves with a known answer. Straight lines; every graph the same.
    def line(start, rate, length):
        return [start - rate * b for b in range(length)]

    cap = es.budget_cap(B_SIZE)
    small, large = B_FIXED_SIZES
    shapes = {B_SIZE: (20.0, 0.05, 0.08, cap + 1), small: (10.0, 0.05, 0.1, B_BUDGET + 1), large: (40.0, 0.02, 0.04, B_BUDGET + 1)}
    rows_b = {}
    for f in FAMILIES:
        for n, (start, rate_c, rate_m, length) in shapes.items():
            by_kind = {}
            for kind in B_CONDITIONS:
                conf, marg = line(start, rate_c, length), line(start, rate_m, length)
                if kind == 'up_strong' and n == B_SIZE:
                    marg = [x + 1 for x in conf]                 # marginal made worse than confidence
                by_kind[kind] = dict(none=[start] * length, random=line(start, 0.01, length), confidence=conf,
                                     marginal=marg, marginal_aware=list(marg))
            rows_b[f, n] = [(i, 2, by_kind) for i in range(8)]
    res_b = b_analyse(rows_b, reps=50)
    flat_b, over_b = res_b['er']['flat'], b_overall(res_b)
    check('b_analyse on made-up curves: the three rules give the values and verdicts worked out by hand',
          math.isclose(flat_b['replication']['value'], 1.5) and flat_b['replication']['verdict'] == 'replicates'
          and math.isclose(flat_b['gain_shrinks_with_budget']['value'], 0.0375 - 0.3)
          and flat_b['gain_shrinks_with_budget']['verdict'] == 'grows with budget'
          and math.isclose(flat_b['fixed_budget']['value'], 0.05 - 0.5)
          and flat_b['fixed_budget']['verdict'] == 'falls with size')
    check('b_overall: an unchanged condition survives, and the condition made worse does not',
          all(over_b['down_mild'].values()) and over_b['up_strong']['replication'] is False
          and over_b['up_strong']['fixed_budget'] is True)
    with tempfile.TemporaryDirectory() as tmp:
        arrays = {f'{f}/{n}/{name}': np.array([r[2]['flat'][name] for r in rows_b[f, n]])
                  for (f, n) in rows_b for name in ('none', 'random', 'confidence', 'marginal')}
        arrays.update({f'{f}/{n}/seeds': np.arange(8) for (f, n) in rows_b})
        np.savez(Path(tmp) / 'curves.npz', **arrays)
        known = {f: dict(rules={rule: dict(value=res_b[f]['flat'][rule]['value']) for rule in V1_RULES}) for f in FAMILIES}
        (Path(tmp) / 'right.json').write_text(json.dumps(dict(families=known)))
        known['ba']['rules']['replication']['value'] += 0.5
        (Path(tmp) / 'wrong.json').write_text(json.dumps(dict(families=known)))
        quiet = lambda message: None
        check('v1_rules_check on made-up files: no difference against the right values, one against a changed value',
              v1_rules_check(Path(tmp) / 'curves.npz', Path(tmp) / 'right.json', quiet) == 0
              and v1_rules_check(Path(tmp) / 'curves.npz', Path(tmp) / 'wrong.json', quiet) == 1)
    check('v1 results file exists and names the three rules for every family',
          V1_RESULTS.exists() and all(rule in json.loads(V1_RESULTS.read_text())['families'][f]['rules']
                                      for f in FAMILIES for rule in V1_RULES))
    print('\nall checks passed' if all(ok) else f'\n{ok.count(False)} check(s) FAILED')
    return 0 if all(ok) else 1


def smoke():
    """Both studies from start to finish on two throwaway graphs per family; everything is discarded.

    It exists to find a crash in saving or analysis before a long run does. It skips the two
    gates of Study B, which need the real sizes. It prints no result."""
    global A_SELECT_SEEDS, A_CONFIRM_SEEDS, B_SEEDS, B_FIXED_SIZES
    keep = (A_SELECT_SEEDS, A_CONFIRM_SEEDS, B_SEEDS, B_FIXED_SIZES)
    A_SELECT_SEEDS, A_CONFIRM_SEEDS, B_SEEDS, B_FIXED_SIZES = (999010, 999011), (999020, 999021), (999030, 999031), (100, 200)

    def quiet(message):
        pass

    try:
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / 'a', Path(tmp) / 'b'
            a.mkdir()
            b.mkdir()
            study_checklist(a, 1, quiet)
            study_catch(b, 1, quiet, gates=False)
            ok = (a / 'checklist.json').exists() and all((d / name).exists() for d in (a, b)
                                                         for name in ('results.json', 'curves.npz'))
            for d in (a, b):
                json.loads((d / 'results.json').read_text())
    finally:
        A_SELECT_SEEDS, A_CONFIRM_SEEDS, B_SEEDS, B_FIXED_SIZES = keep
    print('smoke ok' if ok else 'smoke FAILED')
    return 0 if ok else 1


# ------------------------------------------------------------------ command line
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--repo', default=str(REPO))
    ap.add_argument('study', choices=('selftest', 'smoke', 'checklist', 'catch', 'v1rules'))
    ap.add_argument('--out', default=None)
    ap.add_argument('--workers', type=int, default=1)
    args = ap.parse_args(argv)
    if args.study == 'selftest':
        return selftest(args.workers)
    if args.study == 'smoke':
        return smoke()
    if args.study == 'v1rules':
        return 1 if v1_rules_check() else 0
    if not args.out:
        ap.error('--out is required')
    out = Path(args.out).expanduser().resolve()
    if out == REPO or REPO in out.parents:
        ap.error('--out must be outside the repository')
    if (out / 'results.json').exists():
        ap.error(f'{out} already holds a result; use a new folder')
    out.mkdir(parents=True, exist_ok=True)
    lines = []

    def log(message):
        print(message, flush=True)
        lines.append(message)

    t0 = time.time()
    for name, digest in file_hashes().items():
        log(f'{name} sha256 {digest}')
    try:
        (study_checklist if args.study == 'checklist' else study_catch)(out, args.workers, log)
    finally:
        log(f'{time.time() - t0:.0f}s')
        (out / 'run.log').write_text('\n'.join(lines) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
