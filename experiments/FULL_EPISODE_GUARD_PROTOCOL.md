# Fixed full-episode development comparison

Before execution: all 12 frozen graphs 32000..32011, two profiles, four evaluation
seeds 0..3, budget three, 1024 particles, 1024 search samples, all available
candidates. 96 paired triples: greedy, rollout, guarded rollout. Same initial
posterior and latent truth/catch draws per triple. Truth is drawn independently
of initial posterior using the case's known prior, not original generator truth.
Replan after every actual feedback. No training or reserved confirmation.

Guard: if search-selected action differs from current particle greedy, validate
only those two actions with 1024 fresh shared worlds/catches and copied adaptive
particle-greedy continuations. Accept with >=32 discordant pairs and mean
selected-minus-greedy plus two sample SE <0. No validation reselection. Same
rule as previous first-action guard, applied at every review. No threshold tuning.

Record complete actual feedback paths, terminal errors, per-decision search and
validation counts, time and actual posterior degeneracies. Real truth/catches
never passed to planner. Compare paired terminal differences, wins/ties/losses,
per-graph means and compute. Four worlds per graph/profile is a sparse execution
and efficacy diagnostic; failure to see differences cannot establish equivalence.
Earlier first-action diagnostics motivated methods: all data remain exploratory
development. No significance or superiority claims, automatic parameter sweep,
or broad 80-node follow-up. Exclusive outputs; hash inputs/source/outputs.
