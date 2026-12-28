# Bounded search with greedy completion: small-graph results

2026-11-20. 216 comparisons on 72 frozen confidence-conditioned development
cases, depths 1/2/3. Three focused tests pass; source, protocol, input outputs,
and completed output hashes verified. No training or confirmation data.

## Budget-three summary

| Information | Greedy | Depth 1 + greedy completion | Depth 2 + greedy completion | Exact optimum |
|---|---:|---:|---:|---:|
| Normal confidence | 0.079100644 | 0.078107845 | 0.078107777 | 0.078107777 |
| Type prior | 0.106208129 | 0.099298590 | 0.098112409 | 0.098112409 |

Depth one evaluates every candidate first review by its expected full greedy
completion, then replans after actual feedback. It is not immediate greedy.
Depth-one improvement divided by available aggregate greedy-optimal improvement
is 99.993% for normal confidence, 85.348% for type prior. These ratios use
aggregate means, not average per-case percentages. At budget three it reaches
optimum within 1e-9 on 11/12 and 8/12 graphs respectively. No tested planner was
worse than greedy by more than 1e-9.

At budgets one and two, depth one with greedy completion reaches exact optimum
on all cases. Depth two reaches exact optimum at every tested budget. Depth
three adds no value in this suite.

## Critical scope limitation

The maximum budget is three. With two searched actions and only one action
remaining, greedy completion is already exact. Hence depth-two equality is an
expected consequence of the short horizon, not evidence that two-step search
solves a long-budget task. Likewise budget-two equality for depth one is expected.
The informative result is the residual depth-one gap at budget three.

The implementation exactly enumerates future feedback even inside greedy leaf
completion. Search calls at budget three average 183/591/1311 for depths 1/2/3,
but leaf completion also performs hidden-state vector operations. It is not a
scalable 80-node/budget-16 algorithm. Timings are recorded but cache warmth differs
across sequential runs; do not interpret measured wall times as a fair speed ranking.

## Decision

Small-graph results justify greedy-rollout planning as a serious non-learning
baseline. They do not justify choosing RL or declaring a deployed planner ready.
Before 80-node evaluation, use sampled greedy rollouts or a clearly bounded leaf
value, enforce equal computation/information budgets, and verify approximate
planner action values against these exact solutions. Longer-budget small-graph
checks can assess whether the depth-one gain persists without the trivial last
step, but would remain development diagnostics. Do not automatically launch RL.

```bash
python3 -m unittest discover -s experiments -p test_bounded_planning.py -v
python3 experiments/compare_bounded_planning.py --out runs/small-graph-bounded-v1
```

Output directory must be new. `cases.json`, `summary.json`, `manifest.json`
remain local under runs/small-graph-bounded-v1. No source or original outputs
from prior full training were modified. Code/reports in this follow-up remain
uncommitted; no push or independent teammate reproduction was performed.
