# Graph 32005 failure replay

Post-hoc diagnosis of both negative frozen-check decisions, both repetition seed
1. All six candidate means were replayed exactly, including the original common
world/catch draws and posterior resampling starts. Planner unchanged. No training,
tuning, confirmation access or expanded efficacy evaluation.

Lower terminal error is better. Differences below are selected minus greedy.

| Information | Selected / greedy node | Full-model exact difference | Empirical-world exact-greedy difference | Sampled difference | Paired SE |
|---|---|---:|---:|---:|---:|
| Normal | 0 / 2 | +.00305230 | +.00166992 | -.00195313 | .00195313 |
| Type | 2 / 4 | +.01961478 | +.00566016 | -.00390625 | .01212413 |

Exact reference means first action plus exact-belief greedy completion, not the
sampled policy's full value. The empirical-world reference enumerates the initial
1024 particle worlds with their empirical probabilities and updates that belief
exactly; its continuation differs from resampled particle greedy. Therefore the
remaining reference-to-sampled discrepancy mixes rollout noise and continuation
approximation. This is not a pure causal decomposition of Monte Carlo error.

## Normal-confidence failure: one decisive paired trajectory

1023/1024 paired trajectories have equal errors; one has selected-minus-greedy
errors -2. That single event creates the entire estimated improvement of 2/1024.
The sampled latent base errors on that trajectory occur only at node 0.

- Selected path: review 0 flagged, review 2 not flagged, review 5 not flagged.
- Greedy path: review 2 not flagged, review 1 not flagged, review 4 flagged.

Reviewing 0 successfully removes the actual source. Greedy's missed detection at
2 sends its subsequent reviews elsewhere; flagging inherited error at 4 does not
repair source 0. This single trajectory favors node 0, despite node 2 being the
better first choice on average under both exact reference distributions.

Estimated advantage equals only one paired SE. This ratio is descriptive, not a
normal-distribution significance claim. Node 3 base-error probability is about
.000316: expected .324 such particles, observed zero. Other initial base counts
are [16,6,22,0,3,2], versus expected approximately [11.09,2.89,23.71,.32,4.33,3.61].
This shows finite representation of rare errors; absence of node-3 error particles
alone is not established as the cause of the wrong first action.

## Type-prior failure: sparse paired differences cancel

963/1024 paired trajectories have equal errors. Remaining differences:
+2 on 15, -2 on 16, +1 on 14, -1 on 16. Positive contribution 44 errors,
negative contribution -48; net -4 yields the apparent improvement of 4/1024.
Estimated advantage is only .322 paired SE.

Common opposing feedback patterns:

- 13 trajectories: selected [(2,flag),(1,no flag),(0,flag)] versus greedy
  [(4,flag),(1,no flag),(3,no flag)], net -17 errors. Initial base patterns are
  node 0 alone (11) or nodes 0 and 4 (2). Following inherited flags upstream
  and repairing node 0 favors the selected path.
- 12 trajectories: selected [(2,no flag),(4,flag),(3,flag)] versus greedy
  [(4,flag),(1,flag),(3,no flag)], net +19 errors. Initial source is node 1
  alone (10) or nodes 1 and 4 (2). Greedy repairs node 1; selected leaves that
  upstream source and spends reviews downstream.
- 12 trajectories: selected [(2,flag),(1,no flag),(0,no flag)] versus greedy
  [(4,flag),(1,no flag),(3,no flag)], net -21 errors. Most contain own base
  error at node 2 (10), with two additional mixed-base cases.

Particle base counts [38,154,28,64,225,6], versus expected
[30.72,153.60,30.72,81.92,256,10.24]. The empirical exact reference already
compresses the true unfavorable difference from .019615 to .005660, but does
not reverse its sign. The sampled/resampled rollout comparison reverses it.
Rare *paired difference* events are relevant here even though overall terminal
errors are more frequent than in normal confidence.

## Interpretation and next decision

The immediate observed selection mechanism is weak negative sampled differences
being treated as sufficient reason to leave greedy, while evaluating six noisy
candidates. Normal failure rests entirely on one trajectory; type failure rests
on near cancellation of a small fraction of paired trajectories. Both initial
particle representation and rollout/continuation approximation matter in the
reference comparisons. Do not claim a simulator bug or isolate one approximation
as the sole cause.

Next candidate method is uncertainty-aware retention of greedy with independent
paired validation and a minimum event-information requirement. A rule inferred
from these two failures must be evaluated on all existing development cases,
including lost true improvements, rather than claimed fixed by rejecting these
two decisions. Normal SE thresholds alone are inadequate for zero observed
differences or rare-event uncertainty. No selection-rule changes made here.

Artifacts: runs/graph-32005-diagnosis-v1/cases.json contains all 6x1024 trajectories
per profile and grouped discrepant feedback paths; manifest.json binds inputs,
source and outputs. All hashes verified. Empirical-world bit ordering and cleared
state expectations independently checked against direct particle simulation on
a three-node graph. All 12 replayed candidate means match saved frozen results.
No commits or pushes.
