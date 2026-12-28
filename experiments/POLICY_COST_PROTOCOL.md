# Fixed cheaper rollout diagnostic

Before execution: 12 reused frozen small graphs, two profiles, seeds 0..3,
budget three, 1024 particles, all available candidates. Unguarded rollout samples
64 and 256, compared with saved 1024-sample full-policy expectations and particle
greedy. No new candidate pruning, guard tuning, training or confirmation access.
192 policy trees. Actual particle updates and replanning retained on every
positive-probability true feedback branch through integrate(). Search seed formula
uses sample count in place of 1024, as prior sampling sweeps; therefore trajectory
samples are not nested, and benefits need not be monotonic. Initial posterior
seeds remain identical. No pure causal noise decomposition claimed.

Report mean errors, gain versus particle greedy, paired better/equal/worse counts,
expected simulated reviews and tree time. Saved 1024 run was executed separately:
tree wall times are descriptive, not a controlled performance benchmark. Exact
feedback integration removes true-world sampling variance only. All results are
exploratory reused development evidence. Preserve raw trees and hashes, check
leaf probability conservation and exact-optimum bounds. Do not automatically
select and confirm configuration on same cases or expand to 80-node evaluation.
