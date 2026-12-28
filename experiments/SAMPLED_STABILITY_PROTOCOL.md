# Full-candidate sampling stability diagnostic

Fixed before execution, 2026-11-20. Development only. No RL training or reserved
confirmation. Reuse frozen graphs 32000..32003, both information profiles,
budget three, all six first-action candidates, 256 belief particles.

Four posterior/planning seed pairs (0..3), sample counts 16/64/256/1024.
For each graph/profile/repetition use the same initial posterior across sample
counts; separate deterministic planning streams by sample count. Within a
decision candidates share worlds, catch coins and resampling starts.
128 first-action decisions. This is not a full episode efficacy evaluation.

Record all candidate values and paired candidate-minus-greedy differences with
sample standard errors. Compare differences to exact-belief greedy-completion
first-action values (same reference as previous calibration). This discrepancy
includes posterior approximation and continuation-policy differences; standard
errors quantify sampling conditional on the particle model, not these biases.
No normal confidence interval coverage claims: rare events and zero estimated
variance can make normal approximations unreliable.

Report paired-difference RMSE, exact-reference selected-action excess, selection
frequencies across four seeds, worse-than-exact-greedy first choices and timing.
Posterior-specific particle greedy can differ from exact greedy; compare both
first actions using the same exact continuation values. Exact-reference gains
are diagnostics, not deployed-policy outcomes. Do not infer population efficacy
or select a confirmed configuration. Preserve previous output directories.
