# Second-solver check and complete deterministic action replay

Completed runs/solver-action-audit-v1-retry1 in 1237.24 seconds. All checks
passed: 72 exact-solver cases, 672 saved policy trees and all 4704 decision nodes.

## Second solver

WorldTable constructs hidden worlds separately from ExactReview. The new solver
rebuilds normalized posterior weights from each complete feedback history, then
performs Bellman recursion over all available actions. It does not call original
ExactReview.solve(), branches(), state() or integrate(). All twelve graphs, two
profiles and budgets 1/2/3 were checked, including exact greedy continuation.
Maximum absolute discrepancy for both optimal and greedy values: 6.10623e-16,
below 1e-10 audit tolerance. This checks values; it does not claim every tied
optimal first-action identifier matches or a proof independent of model assumptions.

## Action regeneration

For each saved policy, reconstruct initial 1024-particle belief from original
prior and seed+50000. Re-execute each actual feedback branch with copied posterior
and RNG state, call original method with recorded seed convention, and compare
action and complete decision diagnostic. Covered all 288 original policy trees,
192 cheaper-policy trees and 192 catch-averaging/control trees. Every saved
decision action and diagnostic matches exactly after JSON key normalization.
This includes candidate values, guard outcomes and available search counters.

Uses production choosers and ParticleBelief deliberately: establishes deterministic
reproducibility of saved actions and branch state evolution, not independent
correctness of chooser/filter implementation. Final RNG states are not separately
logged or compared; matching later outputs provides an observable replay check.

## Initial audit failure

Initial solver-action-audit-v1 passed all 72 solver cases, then aborted because
in-memory candidate_values had integer node keys while JSON saved string keys.
Action and numerical diagnostic matched after JSON roundtrip. Comparator now
normalizes regenerated detail to JSON and still compares values exactly. A
regression test verifies changed candidate values fail. Original failed outputs
remain unchanged with FAILURE_NOTE.md; no failed-run replay rows pooled into
completed retry. No production planner, solver rule or study threshold changed.

## Verification and decision

57 tests passed before retry. Postrun all input/source/output hashes, unique
72 solver identities, unique 672 tree identities, total 4704 decisions and
per-source coverage against original saved trees were freshly verified.
Artifacts: runs/solver-action-audit-v1-retry1/{solver.json,replay.json,manifest.json}.

Combined with POLICY_LEAF_AUDIT_V1_FINDINGS.md, checks now cover second-implementation
saved-policy valuation, second-implementation optimum/greedy values and full
production action regeneration. No discrepancies requiring study-result revision
were found. Low-cost rollout still fails its original benefit gate. No new
training or expansion follows. Same-agent checks do not constitute teammate
replication, independent generalization or real-system validation.
No confirmation access, commits or pushes. Background audit has completed.
