# Exact feedback integration of actual particle policies

Fixed before execution. All frozen graphs 32000..32011, both profiles, seeds
0..3, budget three, 1024 particles/1024 rollouts/all available candidates.
Three unchanged methods: particle greedy, rollout, guarded rollout. 96 triples.
Same initial posterior and per-step search/validation seed formulas as
run_full_episode_guard.py. Each real feedback branch copies the current posterior
including its RNG state, observes its own flag and replans. Search only receives
particle belief and available mask, never exact world weights or future feedback.

Enumerate true-model base/edge worlds via ExactReview. Recursively split their
unnormalized probability weights by actual review error and .9 catch probability;
clear only reviewed node's own base error upon flag. No repeat reviews, so
analytically integrating catch outcomes matches fixed per-node independent coins.
Sum leaf weighted terminal errors; preserve all positive-probability branches.
This removes real-world sampling noise, not particle/planner seed variability.
Exact expectation is floating-point enumeration, not exact arithmetic.

Record tree actions/probabilities, leaf masses/costs, expected degeneracies,
expected simulated review counts, tree evaluation wall time. Tree wall time is
NOT deployment episode latency. Compare all-policy expectations with matched
particle seeds and exact-belief optimal/greedy references. Reused development
graphs and methods remain exploratory; no training or reserved confirmation.
No policy tuning or new 80-node experiments. Check mass conservation, lower bound
by exact optimum, deterministic tests, independent scalar world/catch enumeration,
and replay agreement with saved full-episode realized paths before launch.
