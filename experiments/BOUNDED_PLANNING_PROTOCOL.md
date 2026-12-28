# Bounded planning diagnostic, 2026-11-20

Frozen input: 72 completed small-graph-conditioned-v1 cases. Verify input hashes.
Compare depths 1/2/3, with exhaustive exact-belief search for the first depth
actions, adaptive greedy continuation at leaves, then replan after each feedback.
Depth one is NOT ordinary greedy: it scores each first action by its full
greedy-completion value. Label it one-step search with greedy rollout.
All planners use the same exact posterior and base-only repair model.

Record residual error, gap to exact optimal, improvement over exact greedy,
recursive search calls and measured wall time. Timing includes different cache
warmth across depth runs; is descriptive only, not a controlled benchmark.
Leaf greedy completion is exact feedback enumeration, hence still exponential
in remaining budget. This is a small-graph diagnostic, NOT an implementation
ready to scale to 80 nodes/budget 16. A scalable planner would require sampled
rollouts or another explicit leaf estimator, with its own validation.

Assertions: no result below exact optimum; depth >= budget equals exact optimum.
Independent focused tests also check evaluation on deterministic and hidden
two/three-node worlds. No learning, new samples, or confirmation-set access.
Outputs exclusive. Selected cases remain development evidence.
