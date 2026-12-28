# Particle count by rollout count: development findings

288 first-action decisions completed. Four reused six-node graphs, both
information profiles, four seed pairs, all six candidates, budget three.
Particles 256/1024/4096 crossed with rollouts 64/256/1024. No RL training,
reserved confirmation, full-episode efficacy evaluation or 80-node expansion.

## Selected comparisons

| Information | Particles | Rollouts | Exact-reference selected excess | Worse than exact greedy /16 | Seconds/decision |
|---|---:|---:|---:|---:|---:|
| Normal | 256 | 1024 | .00083079 | 1 | .893 |
| Normal | 1024 | 256 | .00001742 | 0 | .399 |
| Normal | 1024 | 1024 | .00001307 | 0 | 1.528 |
| Normal | 4096 | 1024 | .00029321 | 1 | 4.562 |
| Type | 256 | 1024 | .00166838 | 3 | .979 |
| Type | 1024 | 256 | .00206390 | 4 | .401 |
| Type | 1024 | 1024 | .00041834 | 0 | 1.561 |
| Type | 4096 | 1024 | .00248435 | 3 | 4.252 |

Selected excess is first-action loss against the best first action followed by
exact-belief greedy continuation, not the globally optimal adaptive policy.
Timing excludes posterior initialization and exact reference construction.

On these cases 1024 particles/1024 rollouts recovers 99.39% (normal) / 95.02%
(type) of available mean exact-reference first-action improvement over exact
greedy. Reference-optimal first choices occur in 13/16 and 14/16 decisions.
Zero worse choices observed in those cells is not a guarantee of safe selection.
The configuration is selected after examining these development results.

Paired-difference RMSE at 1024 particles/1024 rollouts is .007863 (normal) /
.008823 (type). At 4096 particles it is .005979 / .010429: lower value RMSE does
not necessarily mean lower selected-action loss. Important errors can be near
small action-value gaps. Increasing particles changes particle populations and
continuation policies; populations are not nested. Four repetitions and reused
graphs cannot establish a reliable monotonic relationship or error decomposition.

## Decision

Increasing rollout count at 1024 particles helped selection in this sweep,
especially for type-only information. Increasing particles to 4096 had no stable
selection benefit and cost roughly three times more per decision at 1024
rollouts. Do not call 1024/1024 universally optimal or validated on new graphs.

Next bounded development check: freeze 1024 particles/1024 rollouts and all six
candidates, then evaluate first-action diagnostics on the eight remaining frozen
small graphs 32004..32011 without tuning on their results. These are previously
used small-graph development inputs, not an independent confirmation set. A
failure there should trigger analysis rather than another immediate parameter
sweep. If selection holds, proceed to full-episode small-graph policy evaluation
and an explicit cost budget before broader 80-node evaluation. Current six-node
decision time around 1.5 seconds does not justify a large graph study directly.

## Verification

All source/input/output hashes checked. 288 unique grid decisions verified,
full six-candidate coverage and exact-reference action-value identities checked.
Raw rows and all 18 summary cells retained in runs/particle-rollout-grid-v1.
Source: experiments/run_particle_rollout_grid.py. Prerun protocol:
experiments/PARTICLE_ROLLOUT_GRID_PROTOCOL.md. Test suite previously passed 35
tests; this run adds a standalone orchestration script, syntax checked before
execution. Earlier outputs preserved; no commits or pushes.
