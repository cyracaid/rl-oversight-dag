# Exact small-graph planning: development findings

2026-11-20. Completed 96 cases: 16 six-node graphs, two prior profiles,
budgets 1/2/3. No training, particle approximation, or confirmation graphs.
Both adaptive policies receive identical graph/prior/review observations;
neither sees the true hidden state. Terminal expected errors are integrated
over all base-error, fixed propagation-coin and review feedback possibilities.

## Results

| Prior | Budget | Optimal | Exact-belief greedy | Best fixed set | Greedy minus optimal |
|---|---:|---:|---:|---:|---:|
| Type | 1 | 0.315779 | 0.315779 | 0.315779 | 0 |
| Type | 2 | 0.172531 | 0.176633 | 0.196276 | 0.004103 |
| Type | 3 | 0.099067 | 0.105024 | 0.119686 | 0.005957 |
| Heterogeneous | 1 | 1.234002 | 1.234002 | 1.234002 | 0 |
| Heterogeneous | 2 | 0.828067 | 0.828067 | 0.830725 | 0 |
| Heterogeneous | 3 | 0.514240 | 0.514240 | 0.525661 | ~0 |

Each row equally weights 16 graphs; descriptive means, not statistical tests.
Positive greedy gaps above 1e-9 occur on 3/16 type-prior graphs at budget two,
and 10/16 at budget three. No heterogeneous-profile positive gaps were found.
Mean per-case gap as fraction of initial errors: 0.63% and 1.14% for the
type-prior budgets two and three. These are means of ratios, not ratios of means.

Maximum absolute gap is 0.052648, on layered-31009/type-prior/budget two:
optimal 0.259844 versus greedy 0.312492. Optimal reduces greedy's residual
errors by 16.85% in this selected example. This is an illustrative maximum,
not typical or independent validation. The graph includes an isolated node,
which counts as a terminal sink under the stated all-terminal-nodes convention.

The tie-aware greedy column equals standard greedy in aggregate here. The
implementation recursively selects the best continuation *among greedy-tied
actions*, rather than allowing arbitrary non-greedy continuation. This clarifies
the protocol's shorthand “optimal continuation”: it is optimal only within the
greedy tie constraint. Positive gaps here therefore do not disappear with this
tie handling. Numerical tolerances and floating-point arithmetic still apply.

## Interpretation

Multi-step adaptive planning can improve on greedy under the existing base-only
repair semantics. Thus greedy is not universally optimal. However, average
additional benefit in this small development suite is modest, and depends on
graph/prior conditions. Feedback can be useful without non-greedy planning:
heterogeneous cases show adaptive greedy beating the best fixed set while
matching adaptive optimal.

This does not show RL learns the available gain, and does not bound or estimate
the gap on the existing 80-node distribution. These cases use known synthetic
priors, exact posterior inference and all graph-theoretic terminal sinks,
including isolated nodes. They do not reproduce noisy confidence inference,
particle filtering, or real audit-chain data. A small gap here is not sufficient
grounds to conclude that larger-graph RL research has no value.

Next useful study: instantiate small graphs with the original generator's
designated output-node convention and confidence-conditioned priors, then
compare exact greedy with bounded-depth planning. On the original 80-node
development graphs compare matched-information bounded planning to particle
greedy with explicit computational budgets; do not call that exact optimal.
Use discovered positive-gap motifs as development counterexamples, not as a
new confirmation set. No automatic follow-up training is warranted.

## Verification and reproduction

Four tests pass, including independent scalar hidden-world and pre-drawn catch
enumeration, budget-one equality, all-node fixed-order equality, probability
limits, optimality invariants and inherited-error repair semantics. Full run
completed in about 0.72 seconds. Source, original protocol and all output hashes
were checked after completion.

```bash
python3 -m unittest discover -s experiments -p test_exact_small_graph.py -v
python3 -u experiments/exact_small_graph.py --out runs/small-graph-planning-v1
```

Output directory must not already exist. `cases.json` retains graph definitions,
priors, actions and individual values; `summary.json` holds aggregates;
`manifest.json` records completion and hashes. Raw output remains local.
Independent teammate reproduction and reserved confirmation remain outstanding.
