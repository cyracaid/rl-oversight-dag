# Independent selection guard: development findings

96 reused first-action decisions, 12 development graphs, both profiles, four
seeds; initial planning fixed at 1024 particles/1024 rollouts/all six candidates.
Selected non-greedy action is checked against particle greedy on 1024 fresh
paired trajectories. Keep it only with >=32 discordant trajectories and paired
mean difference plus two sample SE strictly negative. Threshold fixed before
this run, motivated by earlier failures; exploratory, not confirmation.

| Information | Harmful switches blocked | Harmful switches retained | Beneficial switches retained / lost | Raw mean gain | Guarded mean gain |
|---|---:|---:|---|---:|---:|
| Normal | 2 | 0 | 2 / 8 | .00074964 | .00035548 |
| Type | 1 | 0 | 5 / 20 | .00490226 | .00216754 |

Harm and benefit use first-action values followed by exact-belief greedy
continuation, relative to particle-greedy first action. Mean gains average all
48 decisions/profile, including unchanged actions. Both harmful and beneficial
counts use tolerance 1e-9. Not full-episode sampled-policy outcomes.

Only 2/48 normal and 5/48 type decisions pass. Retained aggregate gain relative
to unguarded mean gain: 47.42% / 44.22%. Guard blocks all three observed harmful
switches but also 28/35 beneficial switches. It is conservative and costly,
not a demonstrated superior policy. Additional validation time averages .149
seconds (normal) / .293 seconds (type) across all decisions, on top of original
search; validation is skipped when selected action already equals particle greedy.

## Graph 32005

Both seed-1 failures are rejected. Normal independent difference becomes
+.00097656, with one discordant pair. Type independent difference becomes
+.01367188, with 61 discordant pairs and SE .01187851. Both fresh comparisons
favor retaining greedy on their sample means. This is a useful replay check,
not independent confirmation: these failures motivated the guard.

## Remaining limitation

No retained switch is harmful relative to particle greedy in this sample.
However, two guarded normal decisions remain worse than exact greedy because
particle greedy itself can choose a worse first action. Relative to exact
greedy, mean gains are .00035183 (normal) and .00216754 (type). Thus the guard
cannot remove baseline posterior-approximation error. No statistical safety or
normal confidence-bound coverage guarantee follows from a two-SE heuristic.
Zero observed discordance cannot establish equal value.

## Decision

Independent validation can filter noisy switches, at substantial loss of real
benefits. Do not tune thresholds repeatedly on these same graphs or advance a
large 80-node study on this evidence. Next defensible comparison is a fixed
small-graph full-episode evaluation of greedy, unguarded rollout and this guard,
with paired truth/catches, explicit compute accounting and no further threshold
selection. Exact-reference first-action gains alone do not establish deployment
benefit. No further RL training is justified yet.

Verification: all input/source/output hashes checked; 96 unique decisions and
guard acceptance invariants checked. All 39 tests passed before execution.
Artifacts: runs/selection-guard-v1/{cases.json,summary.json,manifest.json}.
No training, reserved confirmation, commits or pushes.
