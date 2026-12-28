# Cheaper rollout: exact actual-policy development results

Completed 192 policy trees on the same twelve six-node development graphs,
two profiles and four fixed initial-particle seeds. Budget three, 1024 particles,
all available candidates, unguarded rollout with 64 or 256 samples. Compared with
saved particle-greedy and 1024-sample actual-policy expectations. Every positive
probability feedback branch retains particle updates and actual replanning.
No training, guard retuning, new graphs or reserved confirmation access.

| Profile | Samples | Mean terminal errors | Gain vs particle greedy | 1024-sample gain retained | Better/equal/worse |
|---|---:|---:|---:|---:|---|
| Normal | Greedy | .079947818 | baseline | — | — |
| Normal | 64 | .081590721 | -.001642903 | negative gain | 7/34/7 |
| Normal | 256 | .079916341 | .000031478 | 3.01% | 9/29/10 |
| Normal | 1024 reference | .078900572 | .001047246 | 100% | 11/30/7 |
| Type | Greedy | .106564685 | baseline | — | — |
| Type | 64 | .112868072 | -.006303387 | negative gain | 9/11/28 |
| Type | 256 | .104941864 | .001622821 | 28.72% | 25/5/18 |
| Type | 1024 reference | .100914266 | .005650419 | 100% | 27/10/11 |

Gain is greedy minus rollout expected terminal errors; positive is better.
Counts use 1e-9 tolerance and matched graph/seed expectations. Each cell averages
48 cases from twelve graphs, not 48 independent graphs. Retained gain is ratio
of aggregate gains, not average case-wise retention. Normal 256 has a tiny positive
mean; neither equivalence nor reliable improvement follows from that value.

## Compute

64 samples require 2048 expected simulated reviews per episode, versus 8192 at
256 and 32768 at 1024: reductions of 93.75% and 75%, respectively. Mean whole-tree
evaluation times are .263/.299 seconds (normal/type) at 64 and 1.031/1.195 seconds
at 256. These integrate every possible feedback path and are NOT actual episode
latency. The separately executed 1024 run is not a controlled timing benchmark.

## Interpretation and next decision

Straight sample-count reduction does not preserve most of the observed benefit.
64 samples worsen the aggregate expectation in both profiles. At 256, normal
retains about 3% of the original gain and type about 29%. The tested cheap
settings therefore do not establish an attractive general cost-benefit tradeoff.
The expensive reference's modest development benefit remains real conditional
on these fixed cases and seeds; this study does not invalidate that calculation.

The search seed formula changes with sample count; trajectory sets are not
nested. Differences cannot isolate pure Monte Carlo error, establish monotonic
sample-efficiency curves or justify selecting an untested intermediate budget.
Exact integration removes true-world sampling noise, not planner/particle seed
variability. Reused graphs and earlier diagnostics make all results exploratory.

Do not automatically expand to 80 nodes, longer budgets or RL training. Keep
particle greedy as the current inexpensive baseline. If continuing method work,
first freeze one bounded variance-reduction design and its compute/benefit
acceptance criteria, then evaluate its actual full policy. An analytically
averaged outcome estimator is a possible direction, not an implemented or proven
solution; it must preserve adaptive continuation and exclude evaluator truth.
Avoid another arbitrary sample-count or guard-threshold sweep. If no affordable
method meets the fixed criteria, stop this planning branch. New independent
development graphs should follow a fixed method; reserved graphs 2000–2199
remain untouched until a separate confirmation protocol is ready.

## Verification and artifacts

Before execution, all 44 existing tests passed. Postrun verification checked
all input/source/output hashes, 192 unique graph/profile/seed/sample cases,
leaf probability mass one, leaf costs equal saved expectations, exact-optimum
lower bounds, simulated-review counts and recomputed aggregate mean gains.
Raw trees and receipts: runs/policy-cost-v1/{cases.json,summary.json,manifest.json}.
Protocol: experiments/POLICY_COST_PROTOCOL.md. Runner: experiments/run_policy_cost.py.
Earlier outputs and frozen course materials remain unchanged.
