# Particle count by rollout count development diagnostic

Fixed before execution, 2026-11-20. Reuse graphs 32000..32003, both information
profiles, budget three, all six candidates. Particles 256/1024/4096 crossed with
rollouts 64/256/1024, four seed pairs 0..3: 288 first-action decisions.
No training, confirmation access, full-episode efficacy claim or 80-node run.

Same posterior seed across sample counts, same planning seed across particle
counts; changing particle count does not produce nested particle populations.
Each candidate shares worlds/catches/resampling starts within a decision.
Keep both particle count and rollout count fixed within each comparison cell.
Report paired-difference RMSE against exact-belief greedy-completion first-action
values, selected-action excess, gain over exact and particle greedy, worse first
choices, and decision time. These are exact-reference action diagnostics, not
actual full-policy gains. Only four graphs and four seed pairs; descriptive only.

This factorial sweep measures sensitivity to both approximations but cannot
strictly decompose error: particle count changes posterior, continuation policy
and sampling distribution together. No inference of a bias floor. Preserve prior
results; output directory exclusive; hash sources, input and outputs.
