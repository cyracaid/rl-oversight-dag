# Candidate next study: confidence reliability, no new training

Status: design for review only; implementation and execution not started.
Separate from stopped low-cost rollout and frozen course presentation.

## Question

Can a single fixed greedy baseline that allows confidence to be unreliable
avoid some loss from confidence-model misspecification, without receiving the
experiment condition name? Existing type-prior controls already establish that
ignoring confidence can help under random scores. This study must add a policy
usable without knowing which condition generated those scores.

## Alternatives

1. Fixed half-weight prior shrinkage (recommended bounded diagnostic). For node
   type prior p and original confidence posterior q, initialize base probability
   as .5*p+.5*q. Use original particle-greedy decisions and observation updates.
   Transparent and cheap, but coefficient .5 is a fixed heuristic, not estimated
   reliability or Bayesian averaging of the two observation models.
2. Episode-level latent reliability model with informative-score and uniform-score
   likelihoods. More principled under those two exact generators, but requires
   explicit joint score likelihoods and uncertainty over reliability. It introduces
   a new inference model and could exploit generator-specific distribution clues.
3. Calibrate reliability from external labeled reviewed nodes. Most relevant to
   real deployment, but no independent calibration dataset is established here.
   Do not use simulator hidden labels as policy-visible calibration data.

Recommend option 1 only as a first fixed diagnostic of the informative/noisy
tradeoff. It cannot prove successful reliability learning or solve unknown drift.
Do not run a coefficient sweep or select a favorable coefficient afterward.

## Proposed scope

One new policy only; alpha=.5 fixed in all conditions, no condition-ID input.
Use the existing graph model, original 80 nodes / 16 reviews and particle count.
Retain original nominal greedy, type-prior belief greedy and frozen learned
policies as references. All policies receive only their stated visible scores,
types, graph and feedback; no true errors, true drift odds or catch outcomes.
Use separate implementation and exclusive outputs; original belief.py unchanged.

First implementation checks should establish alpha=0 reproduces type-prior
initialization, alpha=1 reproduces nominal initialization, and alpha=.5 actually
passes midpoint priors to the same filter. Endpoint checks are software tests,
not extra candidate configurations evaluated for selection. Check fixed initial
seed, truth/catch pairing, masks, trace provenance and no hidden-label access.

For a development diagnostic, reuse graphs 1000..1199 and all six original
confidence/schedule conditions, clearly labeled reused development evidence.
Do not create supposedly independent evidence by duplicating frozen references.
Do not access confirmation graphs 2000..2199 or generate new training data.
Before execution verify saved-reference hashes and exact replay compatibility;
source or reference mismatch must abort rather than silently pool outputs.

Report per-condition terminal errors and graph-paired differences against both
greedy endpoints and frozen learned means/seeds, plus runtime, particle
degeneracies and action-type frequencies. Show deterioration under informative
confidence as prominently as improvement under noise. Do not pool conditions
into a favorable average. No significance, equivalence or causal mechanism claim.
No engineering superiority gate chosen without an objective-specific acceptable
tradeoff. No automatic RL training follows a favorable result.

## Decision needed before implementation

Approve whether to investigate this fixed heuristic tradeoff. If the intended
goal remains long-horizon planning rather than confidence robustness, do not
implement this study: formulate a different, separately justified method instead.
The two questions must not be conflated.
