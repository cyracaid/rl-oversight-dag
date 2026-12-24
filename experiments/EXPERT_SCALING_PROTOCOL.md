# Expert-budget scaling on the dependency-graph benchmark: protocol

Draft 2026-12-24, written before any quantity in Parts A to C was computed on the graphs named
below. It becomes frozen when this file is committed, which must happen before the first run.
Synthetic only; no restricted data is read.

Code: `experiments/expert_scaling.py`, written after the first draft of this file and committed
with it. It imports, unedited:

- `role3 improvement/dag_role3` at the current tree (sha256 prefixes: `environment.py` `c9844ed5b4cf`,
  `policies.py` `aa870b9a2152`, `graphs.py` `5ef7d2a30e6c`; these three files last changed in
  `e0c80f1`, the package directory in `0bf9b41`).
  The package has changed since the tag `role3-env-v3` (`7eb0a3e`), so the integrity gate below
  decides whether it still reproduces the frozen v3 numbers.
- For Part C only, `experiments/graph_scale.py` (`94adc260aad6`) and `experiments/belief.py`
  (`4b5e6bac5175`).

Tests: `experiments/test_expert_scaling.py`. Output: `runs/expert-scaling-v1/` (must not exist yet).

## Purpose

How does the review budget an expert needs change with the size of the project? Three relations,
each measured for the same deployable policies on the same graphs:

1. Fixed size, growing budget: how much reliability does each extra review buy?
2. Fixed budget, growing size: how fast does reliability fall when the project grows and the
   expert does not?
3. Fixed reliability, growing size: how does the budget needed for a given reliability grow with
   size, and by what factor does a graph-aware policy reduce it compared with reviewing the least
   confident items first?

Relation 3 is the scaling law. In this simulator the base error rate per node does not depend on
size, so the number of errors grows in proportion to size. A budget that grows more slowly than
size is only possible if risk concentrates on a set of nodes that grows more slowly than the
graph, for example on hubs. That is reasoning, not a result; the scale-free family is where it
could show.

Motivating use: a planned study with human experts compares oversight strategies under a fixed
expert time budget and under a fixed task volume. This run gives the simulator's prediction for
the shape of those curves. It is not evidence about human experts.

Status: Parts A and B are a first measurement on graphs no run has used, with the decision rules
fixed here. Part C is a confirmation of one earlier table.

## What has already been seen

- Frozen v3 benchmark, size 500, budget 50, 100 graphs (seeds 90000–90099),
  `role3 improvement/outputs/v3/benchmark_summary.csv`. Sink errors, `confidence` / `marginal`,
  and the paired gain with its 95% interval: modular 10.59 / 8.78, +1.81 [1.10, 2.56];
  ba 29.65 / 20.13, +9.52 [4.25, 15.99]; er 21.75 / 16.76, +4.99 [3.52, 6.61].
- `experiments/BOUNDARY_REPORT.md`: on the 21-node topology the gain of `marginal` over
  `confidence` in caught fraction falls from +0.168 at a 10% budget to +0.013 at 38%; on a layered
  generator at a 10% budget the median gain is +0.092 at 80 nodes and +0.098 at 200.
- An ad hoc sweep on 2026-12-24 with `graph_scale.py` (not `dag_role3`), sizes 125 to 1000,
  budgets 2.5% to 20%, seeds 201–210, and a re-run of its published setting (size 500, budget 50)
  on seeds 301–340. In the re-run, sink errors for threshold / particle belief greedy were
  ba 21.4 / 18.4, modular 11.2 / 13.4, er 17.6 / 21.6, and threshold was the lower of the two on
  25, 26 and 29 of 40 seeds. In the sweep threshold was lower than belief greedy in 21 of 48
  cells. The scripts were not kept in the repository. Seeds 201–210 and 301–340 are spent.
- One timing episode per family at sizes 500 and 2000 on development seed 1. Only wall time was
  printed.
- A feasibility check of the integrity gate on the published seeds 90000–90099: all 1800
  episodes equal the frozen file and the generator calls match. On seeds 90000–90009 a budget-10
  run was compared with step 10 of the budget-50 trace for every policy (150 comparisons, all
  equal); only the equality was printed.

- While the script was written: its unit tests (hand-made curves and graphs, seeds 7000–7099),
  the gate, and a layout check of the three figures on seeds 7030–7041 (12 graphs per family at
  sizes 100, 200 and 500). The curves and slopes in that check were looked at. One episode per
  family at size 2000 on seeds 7050 and 7070 was timed. No decision rule, threshold, size, seed
  or policy in this file was changed afterwards; the changes were the replay wording, the
  rounding rule, the replay hard check and the list of output files.

Nothing has been run with `dag_role3` on the graphs below. At sizes other than its defaults, only
the timing episodes and the layout check above have been run.

## Graphs and episodes

Families: `ba`, `er`, `modular`, built with the generators in `dag_role3.graphs` and parameters
that keep local structure constant as size changes:

| family | call | held constant |
|---|---|---|
| ba | `gen_ba(seed, n=N, m=3)` | 3 edges per new node |
| er | `gen_er(seed, n=N, p=7.5/N)` | mean degree 7.5 |
| modular | `gen_modular(seed, n=N, clusters=N//50)` | cluster size 50 |

At N = 500 these are the published defaults.

Sizes N: 100, 200, 500, 1000, 2000. Graph seeds 95000–95199 in every cell (200 graphs per family
and size); no file in the repository mentions a seed between 92000 and 98999. Episode seed =
graph seed + 20000, the benchmark convention. `p_catch` 0.9, normal confidence mode, local belief
update (the environment default).

Each policy runs once per graph with budget B_max = 0.4 N. `run_public_policy` returns the final
sink errors and the sequence of reviewed nodes. The script replays that sequence with the
environment's own `propagate` and the episode's review draws, which gives the sink errors after
every review, so one run yields the whole curve for budgets 0 to B_max. Replaying through
`OversightEnv` itself gives the same curve but costs 2–3 s per policy at N = 2000 (timed on a
unit-test seed), so it is used as a check, not for every episode.

The 21-node `real` and `ticket` families and the 80-node `spike` family have a fixed size and
are not used.

## Policies

`none`, `random`, `confidence`, `structural`, `hub`, `marginal`, exactly as
`dag_role3.policies.run_public_policy` runs them. `oracle` (the `marginal` score evaluated on the
hidden source errors) is reported as a reference that reads hidden state; it is not a bound.

Primary comparison: `marginal` against `confidence`. `random` is the reference for "no
prioritisation".

## Integrity gate

Before anything new, the script must reproduce the per-episode sink errors in
`role3 improvement/outputs/v3/benchmark_role3.csv` for `modular`, `ba` and `er`, seeds
90000–90099, budget 50, policies `none`, `random`, `confidence`, `structural`, `hub`, `marginal`:
1800 integers, all equal. It must also show that the three generator calls above return the same
parents as `generate_graph(family, seed)` for those seeds. If either fails, stop. `--gate-only`
runs this step alone. The full study refuses to start while this file is untracked or has
uncommitted changes, and records the commit that holds it.

## Quantities

For a cell (family, N), graph g and policy π, let E_g(π, b) be the sink errors after b reviews,
E_g(0) the sink errors with no review, and S_g the number of sinks.

- caught_π(b) = 1 − Σ_g E_g(π, b) / Σ_g E_g(0). Ratio of sums over the 200 graphs; no graph is
  dropped.
- R_π(b) = mean over g of 1 − E_g(π, b) / S_g, the fraction of conclusions that are right.
- B*_π(τ) = the smallest b with caught_π(b) ≥ τ, for τ = 0.5 and 0.7 (τ = 0.8 is reported but
  carries no rule). If no b ≤ B_max reaches τ, B* is censored. f*_π(τ) = B*_π(τ) / N.
- β_π(τ) = least-squares slope of log B*_π(τ) on log N over the five sizes, per family.
- A(τ, N) = B*_confidence(τ) / B*_marginal(τ), the amplification of `marginal` over
  `confidence`. The same ratio against `random` is reported. α(τ) = slope of log A on log N.
- Δ_f(N) = caught_marginal − caught_confidence at budget fraction f ∈ {0.025, 0.05, 0.1, 0.2,
  0.4}, with b = f N rounded to the nearest integer, halves up (3 at N = 100 and 13 at N = 500
  for f = 0.025).

Intervals: percentile bootstrap, 2000 replicates, resampling graphs within each cell and keeping
policies paired on the same graphs; cells are resampled independently. Fixed generator seed
20261224. A replicate in which a needed B* is censored counts as censored; if more than 5% of
replicates are censored for some (family, policy, τ), that β, A or α is reported as censored and
gets no interval and no verdict.

## Part A: budget curves at each size (relation 1)

Report caught_π(b) and R_π(b) against b / N for every family, size and policy, and Δ_f(N) with
intervals.

## Part B: scaling with size (relations 2 and 3)

Relation 2: caught_π and R_π at fixed budgets B = 20 (all sizes), 50 (N ≥ 200) and 100
(N ≥ 500). Relation 3: B*, f*, β, A and α as defined above.

### Hard checks (a failure is a bug, not a result)

- Prefix: for the first 10 graphs of each family at N = 500 and every policy, a separate run with
  budget 10 and one with budget 50 give the same sink errors as steps 10 and 50 of the B_max run.
- Replay: in every episode the replayed curve ends at the value `run_public_policy` returned;
  on the prefix graphs the replayed curve equals the trace of an `OversightEnv` stepped through
  the same sequence.
- E_g(π, b) never increases with b.
- caught_none(b) = 0 for every b.

### Decision rules, fixed now

Each rule is read per family. A statement about the simulator as a whole needs all three
families to agree.

- Scaling law (τ = 0.5, policies `confidence` and `marginal`). If the 95% interval of β lies
  inside [0.9, 1.1]: the budget grows in proportion to size. If its upper end is below 0.9:
  sublinear. If its lower end is above 1.1: superlinear. Otherwise: not determined.
- Amplification (τ = 0.5). `marginal` reduces the budget if the interval of A excludes 1 at
  every size. The reduction changes with size if the interval of α excludes 0; otherwise it is a
  constant factor within what this run can resolve.
- Fixed budget. Reliability falls with size at budget 50 if caught_marginal(50) at N = 2000 minus
  caught_marginal(50) at N = 200 has an interval below 0.
- Where graph awareness pays. The gain shrinks with budget if, at N = 500, Δ_0.05 − Δ_0.4 has an
  interval above 0.
- Replication at N = 500. The frozen result replicates in a family if the paired difference
  `confidence` − `marginal` in sink errors at b = 50 has an interval above 0 on the new graphs.

The rules are one-way in the same sense as before: an interval inside [0.9, 1.1] says the
simulator shows no scale effect; it does not say real projects have none.

### Expectations written before the run (guesses)

- β inside [0.9, 1.1] for both policies in `er` and `modular`. In `ba`, β for `marginal` between
  0.8 and 1.0.
- A at τ = 0.5 between 1.2 and 2.5 in `ba` and `er`, between 1.0 and 1.3 in `modular`. α not
  distinguishable from 0.
- caught at a fixed budget of 50 falls by more than 0.2 from N = 200 to N = 2000 in every
  family.
- The gain shrinks with budget in every family.
- The N = 500 result replicates in `ba` and `er`; `modular` is uncertain.
- τ = 0.7 is censored for `confidence` in `er` at some sizes.

## Part C: the 5-seed table of `graph_scale.py`

`experiments/scale500_table.md` (size 500, budget 50, seeds 1–5, one error draw per seed) reports
particle belief greedy far below the confidence threshold, for example 12.80 against 37.60 on
`ba`. The ad hoc re-run above did not show that on other seeds. This part settles it.

Run `graph_scale.run_family` unchanged at size 500, budget 50, on seeds 1001–1200 for the three
families. Gate: seeds 1–5 must first reproduce the published table exactly
(modular 24.00 / 9.20 / 8.40 / 2.00, ba 80.60 / 37.60 / 12.80 / 3.60, er 42.60 / 21.40 / 19.20 /
7.80 for no review / threshold / belief greedy / oracle greedy).

Quantity: the paired difference threshold − belief greedy in sink errors, with a bootstrap
interval over the 200 seeds, and wins / ties / losses.

Descriptive, no rule: an instrumented copy of the belief-greedy loop records the number of
distinct particles after each review and the number of flags no particle explains. It must
return the same sink errors as `run_family` on seeds 1–5. The belief resamples on every
observation and never rejuvenates, so the expectation is that few distinct particles survive the
first ten flags.

Reading rule, fixed now. Per family: if the interval is above 0, the table's claim stands. If it
includes 0 or lies below 0, the claim that particle belief greedy beats the threshold at size 500
is not supported there; documents that quote the table as such a win are then amended through
`RETIRED_NUMBERS.md` in a separate commit, and the `dag_role3` result becomes the only size-500
evidence for graph-aware review. The oracle-greedy row is called a ceiling in the script; the
run reports in how many seeds another policy leaves fewer errors.

Expectation (guess): the claim is not supported in `modular` and `er`; `ba` is uncertain.

## Tests written with the code

Hand-made graphs and seeds 7000–7099 only.

- B* on a hand-written curve, including the censored case and a curve that reaches τ exactly.
- Ratio-of-sums caught with a graph that has no errors.
- The bootstrap is deterministic for a fixed generator seed and keeps policies paired.
- The slope fit returns 1 for a budget proportional to size and 0.5 for a square-root budget.
- The freeze guard refuses to start while the protocol is untracked or modified.
- The instrumented belief loop equals `run_family` on a small graph.

## Runtime

Estimate from one timed episode per family at budget 0.4 N: `marginal` takes 0.3–0.5 s at
N = 500 and 4–8 s at N = 2000. All seven policies on the 200 graphs of the five sizes come to
roughly five hours in one process, most of it at N = 2000. The script takes `--workers`; graphs
are independent, so eight workers should finish in under an hour. Part C adds a few minutes.
None of this was measured end to end.

## Reporting

`results.json` with B*, f*, β, A, α, Δ and their intervals, every verdict per family and across
families, caught and R at budget fractions 0, 0.01, …, 0.40, the gate results, the hard-check
counts and the protocol commit; `curves.npz` with the per-graph sink errors at every budget;
`run.log`, written by the script; three figures (budget curves, fixed-budget reliability R
against size, B* against size on log axes). Then
`experiments/EXPERT_SCALING_V1_FINDINGS.md`, which states each verdict, compares it with the
expectations above and lists anything looked at after the run as post hoc.

## Out of scope

- Human experts, and any claim that these curves describe them.
- The time-evolving router simulator and its interjection policies.
- Learned policies.
- Repairing the particle filter. Part C only measures it.
- Sizes above 2000 and families other than the three above.
