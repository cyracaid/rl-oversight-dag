# Full-candidate sampling stability findings

128 first-action decisions completed on four frozen development graphs, two
information profiles, four posterior/planning seed pairs, samples 16/64/256/1024.
All six candidates considered. Budget three, 256 particles. No training,
confirmation access, or 80-node expansion.

| Information | Samples | Paired-difference RMSE | Exact-reference gain over greedy | Worse choices /16 | Seconds/decision |
|---|---:|---:|---:|---:|---:|
| Normal | 16 | .038819 | 0 | 0 | .0171 |
| Normal | 64 | .034678 | .000790 | 1 | .0531 |
| Normal | 256 | .014112 | -.000027 | 2 | .1967 |
| Normal | 1024 | .011815 | .001320 | 1 | .8015 |
| Type | 16 | .044590 | -.012733 | 6 | .0132 |
| Type | 64 | .041962 | .004404 | 2 | .0509 |
| Type | 256 | .021438 | .000956 | 4 | .2072 |
| Type | 1024 | .014201 | .006727 | 3 | .8473 |

Values compare selected first actions under exact-belief greedy continuation;
they are not measured whole-episode policy gains. The reference itself is
one-action search plus greedy completion, not arbitrary optimal continuation.
At 1024 samples, selection captures about 61.4% (normal) / 80.1% (type) of this
reference's available mean improvement over greedy on these four graphs. Both
profiles select an optimal reference first action in 11/16 decisions. Selection
is still seed-sensitive on multiple graphs. Gains need not improve monotonically
with samples: sample streams differ by count, posterior seeds vary, and only four
repetitions are present.

Increasing samples improves paired RMSE overall, but does not isolate remaining
particle-posterior and continuation-policy bias. Do not infer a bias floor from
this sweep. Four graphs and exploratory reused cases cannot confirm efficacy.
Paired standard errors condition on particle model; no confidence-interval
coverage or safety guarantee follows, especially for rare/zero-variance events.

Next useful diagnostic: cross particle count and rollout count on the same
small cases to separate posterior approximation from rollout sampling; measure
paired action differences against exact reference and decision cost. A comparison
against exact evaluation of the empirical particle prior would further isolate
Monte Carlo error, provided continuation policies match. Avoid broad 80-node
evaluation or further RL training until the compute/accuracy tradeoff is clear.

All input, source and output hashes verified; 128 decisions and full-candidate
coverage checked. Test suite passed 35 tests before execution. Existing v1
manifests bind older sampled_planning.py: the new optional diagnostic argument
changes source hash, while earlier outputs remain preserved.

Artifacts: runs/sampled-stability-v1/{cases.json,summary.json,manifest.json}.
Protocol: experiments/SAMPLED_STABILITY_PROTOCOL.md. No commits or pushes.
