# Fixed half-confidence development diagnostic

Before execution: alpha=.5 only. All 200 reused development graphs 1000..1199,
six original conditions, 80 nodes / 16 reviews, original particle count and seed
graph+10000. Drift odds=1+index/199, never passed into prior construction.
Only scores, type priors, graph and actual feedback are policy-visible.
No confidence-condition ID in prior or selector. No coefficient sweep, training,
confirmation 2000..2199, planner changes or course-material changes.

Initialize prior .5*type_rate+.5*original confidence posterior, retaining original
clamping and all downstream particle/greedy semantics. This is a heuristic
tradeoff, not learned reliability or Bayesian episode-level model averaging.
Unit tests alpha=0/1 verify software endpoints; these are not evaluated candidates.

Replay nominal and type-belief baselines on every graph/condition and require
initial/final errors and degeneracies match saved references. Verify original
source, reference output and relevant checkpoint hashes before execution.
Frozen learned references reused from verified saved episode records, not rerun
or duplicated as new observations. Preserve their five seed contrasts separately.

Record new 1200 episodes /19200 steps, runtime excluding initialization,
degeneracies, action types, paired final-error differences and wins/ties/losses.
Report all six conditions, including informative-score deterioration. Descriptive
development evidence only: no significance, equivalence, causal or superiority
claim, no pooled favorable metric and no automatic training. One baseline
trajectory per graph; frozen learned seed means remain distinct.
Exclusive output, source/input/output hashes, failed-status preservation.
