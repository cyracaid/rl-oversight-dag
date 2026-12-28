# Independent validation guard diagnostic

Fixed before execution. Reuse 96 saved first-action decisions: graphs 32000..32003
from particle-rollout-grid-v1 (1024 particles/1024 rollouts only) and graphs
32004..32011 from sampled-frozen-check-v1. Both profiles, four seeds. These are
reused development data, including cases motivating this guard; no confirmation.

If saved selected action differs from particle greedy, simulate only those two
actions on 1024 fresh common worlds/catches, using the original initial posterior
seed and validation seed 7000000+repetition*100000. Reuse the audited replay
semantics, budget three, adaptive particle-greedy completion. Keep selected action
only if at least 32 paired trajectories have different outcomes AND paired mean
selected-minus-greedy plus two sample standard errors is strictly negative.
Otherwise retain particle greedy. Do not select another candidate on validation.

This is a fixed exploratory heuristic, NOT a valid confidence bound or safety
guarantee. Rare events, selection and particle bias remain. Thresholds chosen
after earlier failures; no threshold sweep this run. Report exact-reference gain,
harmful choices prevented/retained, beneficial choices lost/retained, equal-value
switches, guard pass counts and extra time. Exact reference is first action plus
exact-belief greedy completion, not actual whole-policy value. No RL training,
80-node expansion, reserved confirmation or policy replacement.
