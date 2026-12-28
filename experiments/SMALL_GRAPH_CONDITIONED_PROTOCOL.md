# Confidence-conditioned small graphs: development protocol

2026-11-20, fixed before run. Follow-up to small-graph-planning-v1.

Reuse spike_active_selection.build_graph with N=6, L=3, K=5 in a restoring
configuration context. This retains its random types, previous-layer 1/2-parent
rule, pre-drawn edge coins and designated final-layer output convention. Size
and layer count differ from the original N=80/L=4; do not claim identical task
distribution. Count only final-layer nodes, even if earlier nodes lack children.

Twelve graph seeds 32000..32011, disjoint local development IDs, no reserved
confirmation data. For each, generate base errors and normal confidence with
the existing sample_conf/make_conf model, then compute exact confidence posterior
using conf_posterior. Sampled base errors/edge coins are used only to generate
signals as the original model specifies; policies and the exact solver must not
condition on the sampled truth or realized coins.

Compare two known information models: normal calibrated confidence-conditioned
prior, and type prior alone. The latter also represents the correct posterior
when supplied confidence is independent noise. Do not mix these with evaluation
of a wrong posterior: model-mismatched planning requires a separate true-model
evaluation, not its own internally optimistic value function.

Budgets 1/2/3; exact optimal, exact-belief greedy, tie-aware greedy and best fixed
set under p_prop=.6/p_catch=.9 and original base-only repair semantics. 72 cases.
Record priors, confidences, types, parents, designated outputs, source hashes,
runtime and protocol. Raw generation truth need not be shared. Means are equal
weight development summaries, not inference or confirmation; conditional exact
expectations are not sampled rollout performance. No RL training. No 80-node
claim. Preserve prior result files and exclusive output directory creation.
