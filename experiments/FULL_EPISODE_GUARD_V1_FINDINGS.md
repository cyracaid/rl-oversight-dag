# Fixed full-episode three-policy development comparison

96 paired triples / 288 episodes completed on 12 frozen development graphs,
two profiles, four independent evaluation worlds per graph/profile, budget three.
Search uses 1024 particles/1024 rollouts/all available candidates. Guard unchanged:
1024 independent paired validation trajectories, >=32 discordant outcomes and
mean selected-minus-greedy plus two sample SE <0. Replan after each actual review.
No tuning, training, reserved confirmation or 80-node evaluation.

| Information | Policy | Total errors /48 | Mean errors | Wins/ties/losses vs greedy | Seconds/episode |
|---|---|---:|---:|---|---:|
| Normal | Greedy | 5 | .104167 | baseline | .000194 |
| Normal | Rollout | 6 | .125000 | 0/47/1 | 2.505 |
| Normal | Guarded | 6 | .125000 | 0/47/1 | 2.672 |
| Type | Greedy | 10 | .208333 | baseline | .000227 |
| Type | Rollout | 9 | .187500 | 1/47/0 | 2.690 |
| Type | Guarded | 10 | .208333 | 0/48/0 | 3.175 |

These are paired realized terminal errors, not first-action exact-reference
values. Sparse outcomes cannot establish superiority or equivalence. Opposing
one-error differences across profiles should not be pooled as evidence of
equivalence. Four worlds per graph remain a small development diagnostic.

## Two differing paired episodes

Normal graph 32003, seed 1: greedy actual reviews [(0,flag),(5,flag),(2,flag)]
and ends with one error. Rollout and guarded reviews [(5,flag),(0,flag),(4,no flag)]
and end with two. Guard accepted the first switch: validation difference
-.029297, SE .009327, 92 discordant pairs. Passing an expected-value sampling
heuristic cannot guarantee improvement on each actual world. This realized loss
alone does not prove first-action expected value was negative or guard miscalibrated.

Type graph 32009, seed 3: all first review node 5 and flag. Rollout then switches
from greedy node 0 to node 3, flags it, and finally reviews node 0 without a flag;
one final error. Greedy and guarded review node 0 without a flag, then node 4
with a flag; two final errors. Validation rejects the second-step switch:
difference +.003906, SE .015693, 132 discordant pairs. This missed realized win
alone does not prove the switch had positive expected value.

## Compute and decision

Each planning episode uses 32768 simulated search reviews. Guard adds an average
2688 validation reviews (normal) / 5845.33 (type). No actual posterior degeneracies.
Time excludes initial belief construction; sequential timings are descriptive.
Small-graph search takes thousands of times longer than greedy here, without
demonstrated stable terminal-error benefit. Independent validation adds cost and
does not show a net improvement in this sample.

Do not launch broader 80-node evaluation or new RL training on these outcomes.
The next useful diagnostic, if continuing, is to evaluate frozen full-policy
values on small graphs by integrating true feedback branches for each fixed
planner random seed, or use a substantially larger prespecified paired-world
evaluation with explicit cost limits. Exact branch integration can avoid spending
many Monte Carlo real-world trials to detect tiny differences, but must evaluate
the actual resampled/replanning policy, not substitute exact greedy continuation.
Any implementation should first pass equivalence checks on deterministic cases.
Do not retune guard thresholds on the two differing episodes.

## Verification

All input/source/output hashes verified. 96 unique paired triples, matching
initial errors, distinct three-action budgets and search counts checked. Sharing
truth/catches follows deterministic identical seed construction within each
triple; planner API receives belief only. All 41 tests passed before execution,
including continuation-mask and audited-replay equivalence tests.
Artifacts: runs/full-episode-guard-v1/{cases.json,summary.json,manifest.json}.
No commits or pushes; original course artifacts unchanged.
