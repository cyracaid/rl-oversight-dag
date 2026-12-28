# Exact small-graph planning development comparison

Fixed before execution, 2026-11-20. No training or reserved confirmation graphs.

Question: how much does exact adaptive planning improve over exact-belief greedy
under identical information and the existing simulator's review semantics?

Enumerate independent base-error and fixed edge-coin states. A review flags a
currently erroneous node with probability 0.9. A flag clears only that node's
base error; recompute propagation. No repeat reviews. Observation is the flag,
not the true base error. All policies know the graph and the same prior, not the
sampled hidden state. Flags on inherited errors need not repair anything.

Use full posterior enumeration, not particles, for both policies. Thus the
comparison isolates planning, not particle approximation or confidence-model
misspecification. Independent catch draws are integrated analytically; because
each node is reviewed at most once this matches pre-drawn per-node uniforms.

Compare exact adaptive optimal, exact-belief adaptive greedy, and best fixed
review set. Include a greedy variant that breaks immediate-gain ties using
optimal continuation; its gap isolates losses beyond arbitrary tie-breaking.
Greedy otherwise uses the existing fallback: maximum error probability if all
immediate gains are zero; lowest index for remaining ties. Optimal minimizes
expected terminal sink-error count by exhaustive Bellman recursion over all
available actions and both feedback branches. Best fixed set enumerates all
budget-sized subsets; final repairs commute for a fixed set.

Suite: explicit six-node chain, fork, diamond and disconnected motifs, plus
12 layered six-node graphs generated with local seeds 31000..31011, at most six
edges. Two prior profiles: rotating existing type probabilities
[0.01,0.03,0.08,0.15,0.25], and a diagnostic heterogeneous profile
[0.05,0.15,0.30,0.50,0.70,0.90]. Propagation probability 0.6. Budgets 1,2,3.
All terminal graph sinks count equally. Synthetic priors are explicitly given;
no claim that these are representative 80-node posterior distributions.

Report each graph/profile/budget, expected errors, absolute greedy minus optimal
gap, gap as fraction of initial expected errors, and relative gap when optimal
is nonzero. Summaries are descriptive equally weighted case means/maxima, not
significance tests or confirmation evidence. Fixed-set minus optimal measures
adaptivity advantage; neither a positive planning gap nor adaptivity gap proves
RL can learn it or that deployment needs RL. Small/large gaps here do not bound
80-node performance. Do not use this suite to select and confirm the same method.

Checks: independent exhaustive hidden-world/catch enumeration on tiny graphs,
budget-one equality, all-node terminal expectation, deterministic edges/prior
limits, inherited-error semantics, optimal <= greedy and optimal <= fixed-set,
and tie-aware greedy >= optimal. Save commands/config/source hashes and raw case
results, preserving output-directory exclusivity.
