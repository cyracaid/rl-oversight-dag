# Second evaluator cross-check of saved policy expectations

Completed 672 saved policy trees / 5376 leaves from exact-particle-policy-v1
(288 trees), policy-cost-v1 (192) and outcome-averaged-v1-retry1 (192).

policy_leaf_audit.py imports none of ExactReview, ParticleBelief, planners or
integrate(). It constructs hidden worlds by scalar Cartesian enumeration,
propagates errors separately with own-base-only repair, and computes each saved
leaf's likelihood directly from its feedback history. It then sums leaf masses
and terminal sink costs. Catch probability .9, propagation .6 and conditioned
priors match the recorded study models. Positive feedback may leave inherited
error at a reviewed node, as required by simulator semantics.

| Check | Maximum absolute difference |
|---|---:|
| Leaf probability mass | 5.551115123125783e-16 |
| Leaf probability-weighted terminal error | 5.551115123125783e-17 |
| Whole-policy expected error | 1.3877787807814457e-16 |

All differences are below the prespecified code tolerance 1e-10. Every tree's
recomputed leaf mass sums to one, and saved actions agree with history prefixes
without repeated reviews. This corroborates earlier expected-error values under
the stated simulator model. It does not change the failed cost/benefit gate or
justify new training.

Scope: independent evaluator implementation within the same agent/session,
using existing saved policy trees. Not teammate reproduction. Does not regenerate
planner actions or resampling RNG states, verify exact-optimal solver outputs,
validate real-world assumptions, or establish generalization. Shared model
assumptions and saved inputs remain possible common error sources.

Before execution 54 tests passed. New tests check inherited-error survival,
probabilistic one-node repair and rejection of corrupted saved leaf mass. A
deterministic test initially omitted catch=1 at its evaluation call; corrected
the fixture explicitly before the passing run. No study parameters changed.
Postrun all input/source/output hashes, 672 unique identities, 5376 leaf counts
and maximum discrepancies were freshly verified.

Artifacts: runs/policy-leaf-audit-v1/{cases.json,summary.json,manifest.json}.
No training, policy tuning, confirmation access or new simulated policy search.
No commits or pushes. This audit is complete; no background task remains.
