# Frozen sampled planner: remaining small development graphs

Completed 64 first-action decisions on graphs 32004..32011: two information
profiles, four seeds each. Fixed 1024 particles, 1024 rollouts, six candidates,
budget three. No tuning, training, confirmation access or full-episode evaluation.

| Information | Mean gain over exact greedy | Selected-action excess | Worse /32 | Reference-optimal /32 | Seconds/decision |
|---|---:|---:|---:|---:|---:|
| Normal confidence | .00005036 | .00035703 | 4 | 15 | 1.360 |
| Type prior | .00336500 | .00202448 | 1 | 24 | 1.503 |

All gains compare first actions followed by exact-belief greedy continuation,
not the sampled policy's full rollout performance or arbitrary optimal planning.
Gain over particle-greedy first action is .00005584 for normal and .00336500
for type. Paired-difference RMSE is .004797 and .011948 respectively.

## Per-graph mean gain over exact greedy

| Graph | Normal confidence | Type prior |
|---|---:|---:|
| 32004 | -.00004383 | .00245033 |
| 32005 | -.00076308 | -.00490370 |
| 32006 | 0 | .00124985 |
| 32007 | 0 | .00078497 |
| 32008 | -.00037926 | .02519786 |
| 32009 | .00146932 | ~0 |
| 32010 | ~0 | .00048171 |
| 32011 | .00011970 | .00165895 |

Normal mean gain is small and depends on positive graph 32009: removing that
graph makes the remaining mean negative. Type gain is also concentrated, with
graph 32008 contributing most aggregate improvement. These exclusions are
post-hoc sensitivity diagnostics, not an alternative selected evaluation set.

The configuration captures 12.36% (normal) / 62.44% (type) of available aggregate
exact-reference first-action improvement. Earlier four-graph tuning results were
99.39% / 95.02%; do not pool them or interpret this descriptive contrast as a
formal generalization test. These eight graphs were already used for exact
development studies. Four stochastic repeats do not create independent graphs.

## Decision

The prespecified descriptive criterion (positive mean in both profiles) is met,
so a fixed-configuration full-episode small-graph check is permissible. However,
the near-zero normal gain, negative cases and graph concentration do not support
claiming stable benefit or expanding directly to 80 nodes. Prioritize inspecting
graph 32005 and rare-event action differences. If proceeding to full episodes,
preserve settings and measure paired actual outcomes without another tuning sweep.
Do not launch additional RL training from these results.

All input/source/output hashes verified; 64 unique decisions, exact graph range,
fixed configuration and full candidate coverage checked. Results preserved in
runs/sampled-frozen-check-v1. Earlier grid manifest binds its earlier runner
version; adding frozen-check mode changed source hash without modifying outputs.
No commits or pushes.
