# Confidence-conditioned exact small-graph planning

2026-11-20. Completed 72 development cases; six-node/three-layer graphs generated
by the existing spike generator, final-layer outputs only, original confidence
sampling/posterior functions. Twelve graph seeds 32000..32011, two information
models, budgets 1/2/3. No training or reserved confirmation access.

| Information | Budget | Optimal | Exact greedy | Best fixed set | Greedy minus optimal |
|---|---:|---:|---:|---:|---:|
| Normal confidence | 1 | 0.212720 | 0.212720 | 0.212720 | 0 |
| Normal confidence | 2 | 0.111822 | 0.117764 | 0.118412 | 0.005942 |
| Normal confidence | 3 | 0.078108 | 0.079101 | 0.079820 | 0.000993 |
| Type prior | 1 | 0.293462 | 0.293462 | 0.293462 | 0 |
| Type prior | 2 | 0.166107 | 0.168694 | 0.181933 | 0.002587 |
| Type prior | 3 | 0.098112 | 0.106208 | 0.116236 | 0.008096 |

Values are conditional exact expectations, equally averaged over twelve
development graphs; not sampled evaluation performance or statistical inference.
Information profiles have different conditional distributions, so table rows do
not establish an empirical confidence-benefit treatment effect. Both policies
within each row use the same exact posterior and feedback.

Normal-confidence positive gaps above 1e-9: 3/12 graphs at budget two, 8/12 at
budget three. Type-prior counts: 4/12 and 10/12. Tie-aware greedy has the same
aggregate gaps. Its recursive continuation optimizes only among tied greedy
actions, not arbitrary non-greedy actions.

Selected maximum normal-confidence gap: seed 32003, budget two. Optimal first
reviews node 5, greedy node 0. Residual errors: 0.264546 versus 0.331180, an
absolute gap of 0.066634 (about 20.1% of greedy residual errors). Type-prior
maximum: seed 32008, budget three, 0.118681 versus 0.152278. These maxima are
development examples selected after observing results, not representative or
confirmation findings.

## Interpretation and limits

Positive planning gaps remain after replacing graph-theoretic sinks with the
original designated output convention and using the original confidence model.
The phenomenon therefore does not depend solely on the earlier isolated-sink
convention. Average gaps remain modest and depend on budget and information.
More review budget does not require the greedy-optimal gap to grow monotonically.

This establishes available non-greedy planning benefit on some small cases,
not that RL can learn it. The next useful development comparison is bounded-depth
planning under explicit compute limits, first checked against these exact
solutions, before applying to 80-node development graphs. No large training
launch is justified from these selected examples alone.

N=6/L=3 differs from original N=80/L=4. Only one confidence realization per graph
was generated. Both policies assume correct models and exact posteriors;
particle approximation and wrong-confidence posteriors are not evaluated here.
The type-only profile represents type information alone (also appropriate when
confidence is independent noise); it is not a rollout evaluation of a wrong
normal-confidence model. Do not extrapolate a performance bound to 80 nodes.

## Verification and provenance

Six focused tests passed, including independent hidden-world/catch enumeration,
designated-output exclusion of isolated nodes, original generator configuration
restoration and confidence-posterior consistency. All 72 output cases and all
manifest source/output hashes were checked. Original experiment source modules
were imported without edits. Runtime parameter overrides restore configuration.

```bash
python3 -m unittest discover -s experiments -p test_exact_small_graph.py -v
python3 -u experiments/exact_conditioned_graph.py --out runs/small-graph-conditioned-v1
```

Output directory must be new. Raw cases and manifests remain under runs/ locally.
The earlier small-graph-planning-v1 manifest binds its original solver hash; the
solver now has an optional explicit-output argument, so current source hash
differs. Old raw outputs were not overwritten. Independent teammate reproduction
and reserved confirmation are still pending.
