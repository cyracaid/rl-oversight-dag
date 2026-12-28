# Actual particle-policy expectations by exact feedback integration

Completed 96 matched triples: twelve frozen six-node development graphs, two
information profiles, four fixed initial-particle/planning seeds, budget three.
Search 1024 particles/1024 rollouts/all available candidates. Actual policies
replan and update their own resampled particle beliefs on every real feedback
branch. True base/edge worlds and .9 review catches integrated analytically.
No substitution of exact greedy at policy leaves. No training or confirmation.

| Information | Actual policy | Expected terminal errors | Reduction vs particle greedy | Better/equal/worse seed-cases |
|---|---|---:|---:|---|
| Normal | Particle greedy | .079947818 | baseline | baseline |
| Normal | Rollout | .078900572 | .001047246 (1.31%) | 11/30/7 |
| Normal | Guarded rollout | .079281566 | .000666252 (0.83%) | 3/45/0 |
| Type | Particle greedy | .106564685 | baseline | baseline |
| Type | Rollout | .100914266 | .005650419 (5.30%) | 27/10/11 |
| Type | Guarded rollout | .104321454 | .002243231 (2.11%) | 5/42/1 |

Each row equally averages 48 graph/seed cases, not 48 independent graphs.
Differences within 1e-9 count as equal. Relative reductions are ratios of means.
Results are exact conditional true-world expectations in floating point, while
the policy itself remains approximate and stochastic across its four fixed seeds.
These are reused development graphs, including tuning and failure-diagnosis data;
no independent confirmation, significance or universal-safety claim.

## Interpretation

Earlier 48-world/profile rollout evaluation was too sparse to resolve these
small mean effects. Exact integration reveals positive average full-policy
benefit for both rollout variants, unlike the inconclusive one-error realized
differences. That earlier result was not an arithmetic failure: realized paired
outcomes can disagree with mean effects.

Original rollout has larger mean benefits but also harmful graph/seed cases.
Guard suppresses many switches and reduces benefits; it is not a dominance or
safety rule. Type profile graph 32004, seed 1 is a guarded expected-value loss of
.002672063 relative to particle greedy. Normal zero guarded losses in this suite
does not establish general safety.

Benefits remain concentrated. Normal rollout mean gain on graph 32003 is
.011687870; removing it makes remaining graph-mean gain negative (post-hoc
sensitivity, not a revised evaluation set). Type gains are largest on graphs
32002 (.033430748) and 32008 (.019569886). Full per-graph and branch records are
retained. Do not pool profiles to hide differing effects.

Exact-belief references: normal optimal .078107777, greedy .079100644; type
optimal .098112409, greedy .106208129. Particle greedy baseline is worse than
exact greedy. Thus rollout gain over particle greedy mixes planning and recovery
of inference/ranking approximation losses. It cannot be called pure planning
gain or directly compared with the original exact greedy-optimal gap as a
recovered percentage. All actual-policy values respect the exact optimum bound.

## Cost and next decision

Expected search reviews per episode are 32768 for rollout. Guard total expected
simulated reviews: 35606.19 normal / 38447.10 type. Mean feedback-tree evaluation
time is 4.19/4.86 seconds (rollout) and 4.46/5.42 seconds (guarded); these are
whole-tree computation times, NOT deployment episode latency. Earlier actual
episode timing remains the relevant latency measurement. Expected actual belief
degeneracies are small but sometimes nonzero on rare feedback branches, unlike
the earlier sparse realized-world evaluation.

This establishes a modest full-policy average benefit under fixed small-graph
development conditions, not a scalable or deployed advantage. Do not launch
additional RL training or broad 80-node evaluation. Next useful work is a fixed
compute-budget reduction study with exact full-policy evaluation, targeting
whether similar benefits survive much cheaper search. Avoid another unbounded
threshold sweep. New independent graphs would be needed for stronger claims,
with reserved confirmation protected until method is fixed.

## Verification

44 tests passed before launch, including independent scalar hidden-world/catch
enumeration, deterministic repair, feedback-specific particle updates and no
mutation of initial belief. Eighteen actions/proposals/guard diagnostics from
both previously differing realized episodes exactly matched original runner.
Postrun: all input/source/output hashes checked; 96 unique triples; every policy
tree's leaf masses sum to one; leaf weighted costs sum to saved expectation;
no repeated reviews; exact-optimum lower bound holds throughout.
Artifacts: runs/exact-particle-policy-v1/{cases.json,summary.json,manifest.json}.
Source: experiments/integrate_particle_policy.py. No commits or pushes.
