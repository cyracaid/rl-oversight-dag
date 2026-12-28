# Frozen configuration on remaining development small graphs

Fixed before execution, 2026-11-20. Freeze 1024 particles, 1024 rollouts, all
six first-action candidates, budget three, seeds 0..3. Evaluate existing frozen
graphs 32004..32011, normal-confidence and type-prior profiles: 64 decisions.
Use unchanged planner and exact first-action plus greedy-completion reference.
No tuning during this check. These graphs were already used in exact development
studies: not an independent confirmation set or full-episode policy evaluation.

Record candidate estimates, paired standard errors, exact-reference selected
loss, gain over exact and particle greedy, worse-than-greedy counts and time.
Report aggregate and per-graph results, including negative gains. Repeated seed
decisions are not independent graph replications. No statistical superiority or
safety claims. Freeze configuration means preserve method, not guarantee success.

Descriptive progression rule: if mean exact-reference gain is positive in BOTH
profiles, consider full-episode small-graph evaluation with the same settings;
otherwise inspect failures before further expansion. Positive means alone do not
establish generalization or authorize a broad 80-node study. No training or
reserved confirmation access. Output exclusive, input/source/output hashes saved.
