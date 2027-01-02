# Router interjection: headroom and re-scoring diagnostic, v1

Protocol frozen before the run: `ROUTER_INTERJECTION_HEADROOM_PROTOCOL.md` (commit b7d5c06).
Code: `router_interjection_headroom.py`, tests `test_router_interjection_headroom.py`.
Output: `runs/router-interjection-headroom-v1/` (`results.json`, `run.log`).
Post-hoc probes: `router_interjection_headroom_probe.py`. Run 2026-12-16.

Synthetic only. Diagnostic: it uses test projects 3000–3499, which the confirmation had already
used, so nothing here is confirmatory and no multiplicity correction is applied. Seeds 4000–4499
remain unused. Budget 8, cost 0, outcome = wrong conclusions per project, lower is better.

## Integrity

- Gate passed: the five confirmed policies reproduce `runs/router-interjection-confirm-v1` in all
  three settings (identical thresholds, means equal to 1e-12).
- Hard checks: 0 violations. Every hindsight schedule replays to its objective, the hindsight
  value is at or below every evaluated policy on every project, and both relaxations are at or
  below it. All 4500 programs were solved to proven optimality.
- Before the freeze only the unit tests (seeds 7000+) and the gate-only mode were run. Two launch
  attempts before the commit were stopped by the freeze guard and computed nothing.

## Part A: how much room is left

| Level | owners differ + drift | owners differ | independent |
|---|---:|---:|---:|
| L0 `gain_now+time` | 2.598 | 1.948 | 1.480 |
| L1 perfect current belief, same rule | 2.012 | 1.356 | 0.962 |
| L2 hindsight optimum | 1.328 | 0.880 | 0.658 |
| L2 without the one-per-step limit | 0.588 | 0.368 | 0.296 |
| L2 without the budget | 1.320 | 0.868 | 0.654 |

| Gap (mean, 95% interval) | owners differ + drift | owners differ | independent |
|---|---|---|---|
| total, L0 − L2 | 1.270 [1.164, 1.380] | 1.068 [0.964, 1.174] | 0.822 [0.730, 0.918] |
| belief, L0 − L1 | 0.586 [0.504, 0.668] | 0.592 [0.504, 0.678] | 0.518 [0.444, 0.594] |
| decision, L1 − L2 | 0.684 [0.594, 0.778] | 0.476 [0.402, 0.556] | 0.304 [0.246, 0.368] |
| slot value, L2 − L2 no slot | 0.740 [0.656, 0.828] | 0.512 [0.440, 0.586] | 0.362 [0.302, 0.424] |
| budget value, L2 − L2 no budget | 0.008 [0.002, 0.016] | 0.012 [0.002, 0.026] | 0.004 [0.000, 0.010] |

L1 thresholds tuned on development projects: 0.45 / 0.40 / 0.35. L1 uses 6.51 / 6.02 / 5.75
interjections with precision 0.90, the catch probability.

Fixed decision rules (upper end of the interval below the threshold in all three settings):

| Rule | Threshold | Upper ends | Fired |
|---|---:|---|---|
| A1 stop all new policies (total gap) | 0.20 | 1.380 / 1.174 / 0.918 | no |
| A2 drop rollout and learned policies (decision gap) | 0.20 | 0.778 / 0.556 / 0.368 | no |
| A3 demote belief completion (belief gap) | 0.10 | 0.668 / 0.678 / 0.594 | no |

Descriptive, for L0:

- Unused budget at the end: 1.54 / 1.89 / 1.65 of 8.
- Idle steps (budget left, a finished and unreviewed item available, no interjection):
  5.29 / 5.67 / 5.36 of 12. The share of steps with an interjection rises from 0.14–0.27 in steps
  0–2 to 0.64–0.84 in steps 7–11.
- The best score available at an idle step averages 0.06–0.25, against tuned thresholds of
  0.30–0.40. Scores are in the time-weighted unit of the policy, not in wrong conclusions.

## Part B: is the owner result a re-scoring artifact?

Wrong conclusions per project. R0 = no re-scoring, R1 = as coded, R2 = corrected.

| Signal, re-scoring | drift, no time | drift, time | owners, no time | owners, time | indep., no time | indep., time |
|---|---:|---:|---:|---:|---:|---:|
| none, R0 | 2.730 | 2.598 | 2.018 | 1.948 | 1.576 | 1.480 |
| none, R1 | 2.728 | 2.594 | 2.018 | 1.948 | 1.576 | 1.480 |
| none, R2 | 2.730 | 2.598 | 2.018 | 1.948 | 1.576 | 1.480 |
| owner, R0 | 2.738 | 2.574 | 2.044 | 1.940 | 1.600 | 1.540 |
| owner, R1 | 2.776 | 2.588 | 2.058 | 1.980 | 1.632 | 1.534 |
| owner, R2 | 2.776 | 2.588 | 2.058 | 1.980 | 1.632 | 1.534 |
| history, R0 | 2.730 | 2.590 | 2.040 | 1.942 | 1.572 | 1.496 |
| history, R1 | 2.728 | 2.586 | 2.040 | 1.942 | 1.572 | 1.496 |
| history, R2 | 2.730 | 2.590 | 2.040 | 1.942 | 1.572 | 1.496 |

Contrasts without time weighting (primary):

| Contrast | owners differ + drift | owners differ | independent |
|---|---|---|---|
| C1 coded re-scoring, no signal | −0.002 [−0.006, +0.000] | 0.000 [0, 0] | 0.000 [0, 0] |
| C2 corrected re-scoring, no signal | 0.000 [0, 0] | 0.000 [0, 0] | 0.000 [0, 0] |
| C3 owner at R0 | +0.008 [−0.044, +0.066] | +0.026 [−0.026, +0.078] | +0.024 [−0.020, +0.066] |
| C3 owner at R1 | +0.048 [−0.010, +0.106] | +0.040 [−0.016, +0.094] | +0.056 [+0.008, +0.102] |
| C3 owner at R2 | +0.046 [−0.012, +0.104] | +0.040 [−0.016, +0.094] | +0.056 [+0.008, +0.102] |
| C4 history at R0, R1, R2 | 0.000 [−0.044, +0.046] | +0.022 [−0.030, +0.074] | −0.004 [−0.048, +0.040] |

With time weighting: C1 is −0.004 [−0.012, +0.000] in the drift setting and exactly zero elsewhere;
C2 is exactly zero everywhere. The owner signal at R0 is −0.024 [−0.082, +0.034], −0.008
[−0.058, +0.042] and +0.060 [+0.020, +0.100]. History stays within ±0.02 with intervals
covering zero. The identities hold: the H5 difference of the confirmation (+0.046, +0.040,
+0.056) equals C3 at R1 plus C1 in each setting.

Fixed reading rules:

| Rule | Outcome |
|---|---|
| Owner harm is a re-scoring artifact (C1 above zero, C3 at R1 covering zero) | no, in all three settings |
| A signal may help once re-scoring is right (C3 or C4 at R2 below zero) | no, in all three settings |
| Side effect negligible (C1 within ±0.02, interval inside ±0.05, all settings) | yes |

By the third rule the earlier conclusions stand as written.

## Expectations written before the run

| Expectation | Result |
|---|---|
| Total gap above 1.0 in every setting | wrong for independent (0.822) |
| Belief gap between 0.4 and 1.2 | held |
| Decision gap above 0.2, A2 does not fire | held |
| C1 between 0 and +0.08 (harm) | no harm: −0.002, 0, 0 |
| C3 at R1 near zero | +0.04 to +0.06; interval excludes zero in independent |
| C2 below zero | wrong: exactly zero |

## Post-hoc probes (not pre-specified)

- Why C2 is exactly zero. Corrected and absent re-scoring can only differ when an item is flagged
  after one of its children has finished. Under `gain_now`, with and without time weighting, that
  happens in 10–19 of 2236–2556 flags per 500 projects (under 1%), leaving 11–22 such children
  unreviewed. Once a child has finished, its parent's preventable harm drops, so the policy nearly
  always reviews a parent first. There is almost nothing for "trace the children of a confirmed
  error" to act on in this simulator.
- Owner signal, coded re-scoring minus no re-scoring: +0.038 [+0.012, +0.066], +0.014
  [−0.016, +0.044], +0.032 [−0.002, +0.068] without time weighting and +0.014 [−0.014, +0.042],
  +0.040 [+0.012, +0.066], −0.006 [−0.040, +0.028] with it. Five of six are positive and two
  intervals exclude zero, uncorrected. This fits the v1 explanation that re-scoring earlier items
  from a noisy owner estimate adds false alarms, but does not establish it.

## What this shows

1. The suspicion that motivated Part B was wrong. Re-scoring children from their parents' current
   posteriors changes nothing measurable, and the harm of the within-project owner signal is not
   produced by it. Finding 3 of v1 and item 3 of "What to tell the Router design" need no change.
2. No form of the owner or history signal helps. Applied only when an item finishes, the owner
   signal is indistinguishable from none without time weighting and harmful in the independent
   setting with it.
3. Room remains on both sides: about 0.5–0.6 wrong conclusions from perfect detection under the
   current rule, and a further 0.3–0.7 between that and hindsight.
4. In hindsight the limit of one interjection per step is the binding constraint (0.36–0.74) and
   the budget of 8 is not (at most 0.012). With full knowledge, 8 well-placed interjections are
   enough.
5. The current policy leaves 1.5–1.9 of its 8 interjections unused and is idle in almost half of
   the steps, because the best available score sits below a threshold tuned for the whole project.

## Limits

- Diagnostic on projects already seen. Intervals are uncorrected. Only two of the six written
  expectations held outright (belief gap, decision gap).
- The rules are one-sided. None fired, which permits further work and predicts nothing. L2 uses
  knowledge of the future; L1 uses perfect detection and is not a strict bound for a policy with a
  better but imperfect belief.
- The decision gap mixes foreknowledge with better scheduling; this run cannot separate them.
- The slot value is a hindsight quantity. The relaxed program still makes at most 8 fixes; whether
  people accept several items in one interjection is a design question this simulator does not
  answer.
- Simulator properties drive the results: a near-forest graph (about 1.1 parents per item), layers
  finishing in bursts of 20 items over 3 steps, catch probability 0.9.
- The visible-failure signal, which only the reactive policy uses, was not examined.

## What follows for the next protocol

- Deadline-aware scheduling of the one-per-step slot and a threshold that depends on step and
  remaining budget are the two decision-side candidates the descriptive numbers support. Both need
  a frozen protocol and seeds 4000–4499.
- Belief completion should be narrowed to the visible-failure signal. Its "trace the children of a
  confirmed error" component is inert here.
- Allowing several items in one interjection is a new candidate suggested by the slot value. It
  changes the environment, so it needs its own setting and its own baseline.
- Rollout planning and learned policies are not ruled out by A2, and nothing here speaks for them.

## After the run: import path on `main`

`main` moved the graph generator from `role3_dag_implementation_v2/` to `role3 improvement/`
(commit 76f9b21). When this branch was merged with `main` on 2026-12-16, one path constant in
`router_interjection_sim.py` was changed to the new folder; nothing else in the simulator changed.

The sha256 values in `results.json` (`router_interjection_sim.py` `b2072494…`,
`dag_role3/graphs.py` `b64fb4e5…`) therefore describe the files at commit 3397591, not the files
on `main`. `git show 3397591:experiments/router_interjection_sim.py` returns the exact bytes that
were run. The protocol's statement that the simulator stays unedited holds for the run itself;
this edit came after it.

Check after the change: `python3 experiments/router_interjection_headroom.py --gate-only`, run on
the merged tree with the new path and `main`'s copy of `graphs.py` (which adds code and does not
touch `gen_spike`), again reproduces the 15 confirmation rows, thresholds identical and means
within 1e-12. The full study was not rerun.
