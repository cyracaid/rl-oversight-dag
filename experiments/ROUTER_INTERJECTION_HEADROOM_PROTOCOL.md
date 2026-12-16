# Router interjection: headroom and re-scoring diagnostic, protocol

Draft 2026-12-16, written before any quantity below was computed. It becomes frozen when this
file is committed, which must happen before the first run. Synthetic only.

Code to be written: `router_interjection_headroom.py`, on top of `router_interjection_sim.py`
(sha256 `b2072494…d34c0c`, commit 08ffc03), which stays unedited. New behaviour goes into a
`Router` subclass in the new script. Tests: `test_router_interjection_headroom.py`.
Output: `runs/router-interjection-headroom-v1/` (must not exist yet).

## Purpose

Two questions to settle before any new policy is built.

- A. How far is `gain_now+time` from what any policy could reach on this simulator, and how much of
  that distance comes from belief and how much from the decision rule?
- B. Are the harm reported for the within-project owner signal (H5) and the null result for
  cross-project history (H3, H4) partly produced by the way those variants re-score earlier items,
  and not by the signals themselves?

Status: diagnostic. It runs on the projects the confirmation already used, so nothing here is
confirmatory. Seeds 4000–4499 stay unused and are reserved for the next confirmation.

## Projects

Development 1000–1099 for threshold tuning, with the grid of `sim.tune`. Test 3000–3499. The three
settings with 3 history projects, exactly `router_interjection_confirm.SETTINGS`. Budget 8.
Cost 0 only (outcome = wrong conclusions per project).

## Integrity gate

Before computing anything new, the script must reproduce the cost-0 rows of
`runs/router-interjection-confirm-v1/results.json` for `gain_now`, `gain_now+time`,
`gain_now+owner`, `gain_now+history` and `gain_now+history+time`: tuned threshold identical, mean
wrong conclusions equal to 1e-12. Rounded reference (drift_owner / owner_only / independent):
gain_now 2.730 / 2.018 / 1.576; gain_now+time 2.598 / 1.948 / 1.480; gain_now+owner
2.776 / 2.058 / 1.632; gain_now+history 2.728 / 2.040 / 1.572; gain_now+history+time
2.586 / 1.942 / 1.496. If any row differs, stop. `--gate-only` runs this step alone and computes
nothing new. The full study refuses to start while this file is untracked or has uncommitted
changes, and records the commit that holds it.

## Part A: headroom ladder

- L0, `gain_now+time`: as confirmed.
- L1, `oracle_belief`: the scoring rule of `gain_now+time`, with the probability that a finished,
  unreviewed item is wrong replaced by its true current state (1 or 0). It does not know which
  reviews will fail to catch, the future own errors, or the propagation draws. Threshold re-tuned
  on development projects.
- L2, `hindsight`: the best interjection schedule for the realized project, knowing everything.
  Solved exactly as a mixed-integer program (below).

L2 is a lower bound on the wrong conclusions of every policy on every project, including policies
not yet designed. It is loose, because it uses knowledge of the future (an information relaxation;
Brown, Smith and Sun, Operations Research 2010, cited from memory).

Two relaxations of L2, descriptive:

- L2-noslot: no limit of one interjection per step; budget 8 kept.
- L2-nobudget: no budget; one per step kept.

### Hindsight program

For one realized project: `b_i` own error, `k_uv` propagation draw on edge (u, v), `c_i` = review
of i would catch (`uniform_i < 0.9`), `d_i` finish step, `T` horizon.

Variables: `x_it` in {0, 1} for items with `c_i = 1` and `d_i <= t < T`; `w_i` in [0, 1];
`e_s` in [0, 1] for sinks.

Minimize `sum_s e_s` subject to

- `w_i >= b_i`
- `w_v >= w_u - sum_{t < d_v} x_ut` for every edge with `k_uv = 1`
- `e_s >= w_s - sum_t x_st` for every sink
- `sum_i x_it <= 1` for every step; `sum_t x_it <= 1` for every item; `sum x <= 8`

Items with `c_i = 0` get no `x`: an interjection there changes nothing. The timing matches
`sim.run`: items finishing at step t are settled before the interjection of step t, so a fix at
step t protects children that finish at t + 1 or later. Solver: `scipy.optimize.milp` (HiGHS;
SciPy 1.18.0 is installed on this machine).

### Quantities

Per setting, paired mean over test projects with 95% bootstrap interval (4000 resamples, seed
20261216, as `sim.paired_ci`):

- `G_total = L0 - L2`
- `G_belief = L0 - L1`
- `G_decision = L1 - L2`
- slot value `= L2 - L2-noslot`; budget value `= L2 - L2-nobudget`

Descriptive, for L0: interjections by step; unused budget at the end; idle steps (no interjection
although budget remained and a finished, unreviewed item existed), with the best score available
at each idle step.

### Hard checks (a failure is a bug, not a result)

- Replaying each hindsight schedule through the simulator loop gives exactly the program's
  objective, for every project.
- L2 is at most the wrong conclusions of every evaluated policy, on every project separately.
- L2-noslot and L2-nobudget are at most L2, on every project.
- Every program is solved to proven optimality. Report the count that is not; never drop one
  silently.

### Decision rules, fixed now

Each rule uses the upper end of the 95% interval and must hold in all three settings.

- A1. `G_total` below 0.20: no policy can gain 0.2 on this simulator. Stop belief completion,
  dynamic threshold, deadline-aware scheduling, rollout planning and learned policies. Move to
  the environment changes (trust decay, ask versus warn).
- A2. `G_decision` below 0.20: drop rollout planning and learned policies.
- A3. `G_belief` below 0.10: belief completion is unlikely to reach its predicted 0.15 under the
  current rule. Rank it below dynamic threshold and deadline-aware scheduling.

The rules are one-sided. A small gap is decisive. A large gap only permits trying: L2 uses
foreknowledge and L1 uses perfect detection, so neither shows that a real policy will close it.

### Expectations written before the run (guesses)

`G_total` above 1.0 in every setting. `G_belief` between 0.4 and 1.2. `G_decision` above 0.2, so
A2 is not expected to fire. No expectation for slot value or budget value.

## Part B: re-scoring decomposition

Observation from reading the code, not from a run. In `Router.choose`, variants with `owner`,
`escalation` or `history` recompute the posterior of every finished, unreviewed item at each step
from `prior(i, t)`, which reads the parents' current posteriors. After a parent is flagged and
fixed its posterior is 0.02. A child that finished before that review built on a parent that was
wrong at the time, and inherited the error with probability 0.6. The recomputation lowers that
child's probability instead. Variants without those signals (`gain_now`, `gain_now+time`) never
recompute. H3, H4 and H5 therefore changed two things at once: the signal and the re-scoring.

Factors:

- Signal: none, owner, history.
- Re-scoring:
  - R0, none: the posterior is fixed when the item finishes; a signal offset enters only then.
  - R1, as coded: recompute every step from the parents' current posteriors.
  - R2, corrected: as R1, except that for a child i and a parent u flagged at a step
    `s >= d_i`, the parent term uses probability 1.0. Nothing else changes. In particular the
    update after a review that flags nothing (`post *= 1 - P_CATCH`) is kept as coded.
- Time weighting: off (matches H3 and H5) and on (matches H4 and the current best policy).

That is 18 policies per setting, each with its own threshold tuned on development projects.
Three cells already exist: (none, R0) = `gain_now`, (owner, R1) = `gain_now+owner`,
(history, R1) = `gain_now+history`, and their `+time` versions.

Contrasts, paired, per setting. Time off is primary; time on is reported next to it.

- C1, side effect of the coded re-scoring: (none, R1) − (none, R0).
- C2, corrected re-scoring: (none, R2) − (none, R0).
- C3, owner signal at fixed re-scoring: (owner, R) − (none, R) for R0, R1, R2.
- C4, history signal at fixed re-scoring: (history, R) − (none, R) for R0, R1, R2.

Identity to print: the H5 difference equals C3 at R1 plus C1; the H3 difference equals C4 at R1
plus C1.

### Reading rules, fixed now

- If C1 is above zero with an interval excluding zero and C3 at R1 has an interval including
  zero in a setting, the harm attributed to the owner signal there is a re-scoring artifact.
  Finding 3 of the v1 findings and item 3 of "What to tell the Router design" then need
  rewording: owner reliability not shown harmful, benefit still not shown.
- If C3 or C4 at R2 is below zero with an interval excluding zero in any setting, the signal may
  help once re-scoring is right. That reopens the question and must be confirmed on seeds
  4000–4499 before any claim.
- If C1 is within ±0.02 and its interval lies inside ±0.05 in all three settings, the side effect
  is negligible and the earlier conclusions stand as written.
- C2 previews the idea of tracing the consequences of a confirmed error. Report it, do not claim
  it. A C2 at or above zero counts against that idea and is reported the same way.

### Expectations written before the run (guesses)

C1 between 0 and +0.08 in every setting. C3 at R1 near zero. C2 below zero. No expectation for C3
or C4 at R2.

No multiplicity correction is applied, because nothing here is a test. An interval that touches
zero is inconclusive.

## Tests to write with the code

- Subclass with signal none and R0 reproduces `gain_now` and `gain_now+time` of the simulator
  exactly, per project.
- Subclass with (owner, R1) and (history, R1) reproduces `gain_now+owner` and `gain_now+history`
  exactly, per project.
- R2 on a hand-built chain: parent flagged after the child finished gives the child a parent term
  of 1.0; parent flagged before the child finished gives 0.02.
- Hindsight program on a hand-built four-item project with a known optimum.
- Replay equality (first hard check) on 20 projects.

## Reporting

All 18 policies, all ladder levels and all contrasts are reported, whatever the outcome.
`results.json` holds per-project arrays and the sha256 of the simulator, the confirmation script,
the new script, this protocol and `dag_role3/graphs.py`. The findings file states for each fixed
rule whether it fired.

## Out of scope

No policy beyond the cells above is proposed or tuned. No fresh seeds. No participant data and
none of the restricted sleep data.
