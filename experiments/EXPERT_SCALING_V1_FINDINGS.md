# Expert-budget scaling on the dependency-graph benchmark: findings (v1)

Written 2026-12-27 from `runs/expert-scaling-v1/` (run of 2026-12-24). Protocol:
`experiments/EXPERT_SCALING_PROTOCOL.md`, frozen in `56fce10` before the run.
Synthetic only; no restricted data was read. Nothing here is evidence about human experts.

Every number below is read from `runs/expert-scaling-v1/results.json`. Square brackets are 95%
percentile bootstrap intervals (2000 replicates, seed 20261224, policies paired on graphs).
Family names: `ba` scale-free, `er` sparse random, `modular` clustered.

## Run

- `results.json` records protocol commit `56fce10` and the sha256 of the protocol, the script
  and the five imported modules. The protocol and the script on disk hash to the recorded values
  (checked 2026-12-26).
- Both gates passed: the 1800 benchmark episodes reproduce the frozen v3 file and the generators
  match; `graph_scale.py` on seeds 1-5 reproduces `scale500_table.md` and the instrumented
  belief loop agrees with it.
- 3000 graphs x 7 policies = 21000 episodes, graph seeds 95000-95199, 8 workers, 15630 s.
- Hard checks: 0 replayed curves end at a different value, 0 curves increase with budget, the
  no-review curve is flat in every cell, 600 prefix and trace comparisons all equal.
- The protocol guessed under an hour with eight workers. The run took 4 h 20 min. That guess
  was wrong; nothing else differs from the protocol as far as this note could find.

## Verdicts under the rules fixed before the run

A statement about the simulator as a whole needs all three families to agree.

| rule | ba | er | modular | all families |
|---|---|---|---|---|
| scaling law, `confidence` | proportional | not determined | not determined | families disagree |
| scaling law, `marginal` | sublinear | proportional | not determined | families disagree |
| amplification | reduces the budget | reduces the budget | not determined | families disagree |
| amplification with size | changes with size | changes with size | constant factor within resolution | families disagree |
| fixed budget | falls with size | falls with size | falls with size | falls with size |
| gain shrinks with budget | shrinks | shrinks | shrinks | shrinks with budget |
| replication at N = 500 | replicates | replicates | replicates | replicates |
| Part C, the 5-seed table | not supported | not supported | not supported | (read per family) |

### Scaling law (tau = 0.5)

beta is the slope of log B* on log N; B* is the smallest budget that removes half of the
no-review sink errors.

| family | beta, `confidence` | beta, `marginal` |
|---|---|---|
| ba | 1.034 [0.953, 1.087] | 0.393 [0.293, 0.545] |
| er | 1.076 [1.034, 1.145] | 0.995 [0.953, 1.062] |
| modular | 0.924 [0.846, 0.952] | 0.900 [0.824, 0.917] |

B*(0.5) at N = 100, 200, 500, 1000, 2000:

| family | `confidence` | `marginal` |
|---|---|---|
| ba | 6, 11, 28, 70, 121 | 4, 5, 7, 11, 12 |
| er | 9, 17, 48, 105, 216 | 7, 13, 31, 67, 136 |
| modular | 6, 12, 25, 50, 99 | 5, 8, 19, 36, 72 |

The budget grows more slowly than the graph in one place only: `marginal` on `ba`. The two
`modular` slopes and the `er` slope for `confidence` have intervals that cross 0.9 or 1.1, so
the rule returns no verdict there. "Not determined" is not "no effect".

### Amplification (tau = 0.5)

A = B* of `confidence` divided by B* of `marginal`.

| N | ba | er | modular |
|---|---|---|---|
| 100 | 1.500 [1.200, 2.333] | 1.286 [1.125, 1.500] | 1.200 [1.000, 1.400] |
| 200 | 2.200 [2.000, 3.333] | 1.308 [1.187, 1.500] | 1.500 [1.222, 1.500] |
| 500 | 4.000 [3.100, 5.667] | 1.548 [1.424, 1.655] | 1.316 [1.238, 1.421] |
| 1000 | 6.364 [4.800, 8.500] | 1.567 [1.477, 1.639] | 1.389 [1.297, 1.457] |
| 2000 | 10.083 [7.933, 13.800] | 1.588 [1.527, 1.667] | 1.375 [1.312, 1.423] |
| alpha | 0.641 [0.481, 0.716] | 0.081 [0.025, 0.122] | 0.024 [-0.017, 0.091] |

`modular` is "not determined" for one reason: at N = 100 the lower end of the interval equals
1. At the other four sizes its interval excludes 1.

### Fixed budget (budget 50, `marginal`)

| family | caught at N = 200 | caught at N = 2000 | difference |
|---|---|---|---|
| ba | 0.876 | 0.651 | -0.225 [-0.269, -0.178] |
| er | 0.741 | 0.293 | -0.448 [-0.486, -0.410] |
| modular | 0.848 | 0.408 | -0.440 [-0.467, -0.410] |

### Gain shrinks with budget (N = 500)

Delta is caught by `marginal` minus caught by `confidence` at the same budget fraction.

| family | Delta at 5% | Delta at 40% | difference |
|---|---|---|---|
| ba | 0.216 [0.162, 0.270] | 0.033 [0.009, 0.064] | 0.183 [0.134, 0.234] |
| er | 0.133 [0.114, 0.155] | 0.023 [0.010, 0.038] | 0.110 [0.084, 0.136] |
| modular | 0.068 [0.051, 0.086] | 0.005 [0.000, 0.010] | 0.064 [0.046, 0.081] |

### Replication at N = 500, budget 50

Paired difference `confidence` minus `marginal` in sink errors on the 200 new graphs, with the
frozen v3 value on its 100 graphs for comparison.

| family | new graphs | graphs where `marginal` leaves fewer / equal / more | frozen v3 |
|---|---|---|---|
| ba | 13.270 [8.954, 18.180] | 84 / 44 / 72 | 9.52 [4.25, 15.99] |
| er | 4.480 [3.505, 5.485] | 107 / 38 / 55 | 4.99 [3.52, 6.61] |
| modular | 1.335 [0.825, 1.865] | 80 / 60 / 60 | 1.81 [1.10, 2.56] |

### Part C: the 5-seed table of `graph_scale.py`

`graph_scale.run_family` unchanged, size 500, budget 50, seeds 1001-1200. The claim under test:
particle belief greedy leaves fewer sink errors than the confidence threshold. It stands in a
family only if the interval of threshold minus belief greedy is above 0.

| family | threshold minus belief greedy | seeds where belief greedy / tie / threshold is lower | verdict |
|---|---|---|---|
| ba | +3.535 [-1.901, 9.560] | 75 / 13 / 112 | not supported |
| er | -1.740 [-2.925, -0.585] | 73 / 13 / 114 | not supported |
| modular | -2.640 [-3.460, -1.905] | 44 / 15 / 141 | not supported |

Mean sink errors over the 200 seeds:

| family | no review | random | threshold | hub | belief greedy | oracle greedy |
|---|---|---|---|---|---|---|
| ba | 82.955 | 77.685 | 29.775 | 40.495 | 26.240 | 13.440 |
| er | 44.080 | 42.685 | 21.655 | 38.980 | 23.395 | 10.090 |
| modular | 35.280 | 32.755 | 10.160 | 27.520 | 12.800 | 4.140 |

In `er` and `modular` the interval lies below 0: the threshold leaves fewer errors. In `ba` the
mean favours belief greedy, the interval includes 0, and the threshold is the lower of the two
in 112 of 200 seeds.

By the reading rule, the claim that particle belief greedy beats the threshold at size 500 is
not supported in any family. Documents that quote `scale500_table.md` as such a win are to be
amended through `RETIRED_NUMBERS.md` in a separate commit. The `dag_role3` result above is the
only size-500 evidence for graph-aware review.

Descriptive, no rule:

- Oracle greedy is not a ceiling. Another policy leaves fewer errors than it in 37 (`ba`),
  29 (`er`) and 19 (`modular`) of 200 seeds.
- Distinct particles out of 1024 after the tenth flag, median and quartiles: `ba` 19 (6 to
  44.25), `er` 12 (4 to 31), `modular` 43 (15 to 91). Ten flags occurred in 200, 200 and 199
  seeds.
- Flags that no particle explains: 3, 1 and 7 in total, each in a different seed.

## Expectations against results

| guess written before the run | result | held? |
|---|---|---|
| beta inside [0.9, 1.1] for both policies in `er` and `modular` | Point estimates: 1.076, 0.995, 0.924, 0.900 (the last is 0.8996). By the rule, only `marginal` on `er` has its interval inside | partly |
| In `ba`, beta for `marginal` between 0.8 and 1.0 | 0.393 [0.293, 0.545] | no |
| A between 1.2 and 2.5 in `ba` and `er` | `er` 1.286 to 1.588, inside. `ba` 1.5 to 10.083, inside only at N = 100 and 200 | `er` yes, `ba` no |
| A between 1.0 and 1.3 in `modular` | 1.2 to 1.5; inside only at N = 100 | no |
| alpha not distinguishable from 0 | `ba` 0.641 and `er` 0.081, both intervals exclude 0; `modular` includes 0 | `modular` only |
| caught at budget 50 falls by more than 0.2 from N = 200 to N = 2000 in every family | -0.225, -0.448, -0.440 for `marginal`. In `ba` the interval [-0.269, -0.178] crosses -0.2 | yes, `ba` narrowly |
| The gain shrinks with budget in every family | all three intervals above 0 | yes |
| The N = 500 result replicates in `ba` and `er`; `modular` uncertain | replicates in all three | yes; `modular` replicates |
| tau = 0.7 is censored for `confidence` in `er` at some sizes | B* is reached at every size (19, 46, 122, 294, 644). It is censored in 0.25%, 1.45% and 0.45% of bootstrap replicates at N = 200, 1000 and 2000 | no |
| Part C: not supported in `modular` and `er`; `ba` uncertain | not supported in all three | yes; `ba` not supported |
| Part C: few distinct particles survive the first ten flags | medians 19, 12 and 43 of 1024 | yes |

## Reported quantities that carry no rule

These were named in the protocol and are in `results.json`. No decision rule was fixed for them.

- **tau = 0.7.** beta for `confidence` / `marginal`: `ba` 1.039 [0.873, 1.150] / 0.749 [0.592,
  0.846]; `er` 1.170 [1.065, 1.258] / 1.166 [1.058, 1.236]; `modular` 0.875 [0.807, 0.962] /
  0.906 [0.815, 0.950]. A at N = 100 to 2000: `ba` 1.400, 2.364, 2.714, 3.320, 3.563; `er`
  1.357, 1.438, 1.452, 1.400, 1.397; `modular` 1.364, 1.333, 1.200, 1.232, 1.267. alpha: `ba`
  0.290 [0.197, 0.401]; `er` 0.004 [-0.045, 0.063]; `modular` -0.031 [-0.065, 0.042].
- **tau = 0.8.** In `er`, B* is censored for `confidence` and `marginal` at every size from 200
  up. In `ba`, beta and alpha are censored (more than 5% of replicates). In `modular` beta is
  0.932 [0.837, 0.997] for `confidence` and 0.887 [0.786, 0.969] for `marginal`.
- **`random`.** B* is censored in every cell at every tau, so the amplification against
  `random` has no value. Reviewing 40% of the nodes at random never removes half of the errors.
- **`oracle`** (reads hidden state; a reference, not a bound). B*(0.5): `ba` 2, 2, 3, 4, 5;
  `er` 3, 5, 12, 24, 48; `modular` 3, 5, 11, 21, 40.
- **Budgets 20 and 100, reliability R, and Delta at every size and fraction** are in
  `results.json` under `fixed_budget` and `delta`. At budget 50, R for `confidence` /
  `marginal` falls from N = 200 to N = 2000: `ba` 0.935 / 0.953 to 0.584 / 0.813; `er` 0.810 /
  0.834 to 0.438 / 0.531; `modular` 0.968 / 0.972 to 0.868 / 0.888.

## Post hoc

Looked at after the run, while preparing notes on 2026-12-26 and while writing this file. No
rule was fixed for any of these; they are observations, not results.

1. **The gain at a 40% budget is small but mostly not zero.** Delta at 40%, N = 100 to 2000:
   `ba` 0.004 [-0.004, 0.015], 0.012 [0.002, 0.027], 0.033 [0.009, 0.064], 0.021 [0.006,
   0.043], 0.007 [0.003, 0.011]; `er` 0.012 [-0.001, 0.028], 0.016 [0.004, 0.030], 0.023
   [0.010, 0.038], 0.021 [0.013, 0.029], 0.014 [0.009, 0.019]; `modular` -0.005 [-0.009,
   -0.002], 0.005 [-0.002, 0.014], 0.005 [0.000, 0.010], 0.009 [0.005, 0.014], 0.004 [0.002,
   0.007]. One cell is below 0: `modular` at N = 100.
2. **The ten-fold amplification is one cell.** It is `ba`, N = 2000, tau = 0.5. At tau = 0.7
   the same cell gives 3.563 [2.777, 4.500].
3. **The budget fraction f* = B*/N at tau = 0.5.** For `marginal` on `ba` it falls from 0.040
   to 0.006 across the five sizes. On `er` it stays between 0.062 and 0.070, on `modular`
   between 0.036 and 0.050. For `confidence` it stays between 0.050 and 0.108 in every family.
4. **`structural` is not a substitute for `marginal`.** B*(0.5) at N = 2000 for `structural` /
   `confidence` / `marginal`: `ba` 19 / 121 / 12; `er` 430 / 216 / 136; `modular` 507 / 99 /
   72. At tau = 0.7 on `ba` it is 243 / 285 / 80. `structural` needs more budget than
   `confidence` on `er` and `modular`.
5. **Better on average is not better on every graph.** In the replication on `ba`, `marginal`
   leaves more sink errors than `confidence` on 72 of 200 graphs.
6. **Five seeds were far from the 200-seed means in Part C.** The 5-seed table and the 200-seed
   means differ by more than 10 sink errors in several cells, for example no review on
   `modular`.

## What this does not show

- Anything about human experts, or about real projects. The protocol puts both out of scope.
- That real projects have or lack a scale effect. An interval inside [0.9, 1.1] says this
  simulator shows none in that family.
- How `marginal` behaves when its inputs are estimated. Here the policies are given the true
  type priors and edge model, and `marginal` ignores correlation along shared paths
  (`role3 improvement/outputs/v3/FROZEN.md`, Boundaries).
- Which family real dependency graphs resemble. The verdicts differ by family, so no single
  number stands for "the" amplification.

## What may be said

- At a fixed budget, the caught fraction falls as the graph grows, in all three families.
- The advantage of `marginal` over `confidence` is largest when the budget is small and
  shrinks as the budget grows, in all three families.
- The frozen size-500 result replicates on new graphs in all three families.
- "Oversight budget grows sublinearly with size" holds for `marginal` on `ba` only. It is not a
  general result of this simulator.
- The 5-seed table does not support "belief greedy beats the threshold at size 500".

## Files

`runs/expert-scaling-v1/`: `results.json`, `curves.npz`, `run.log`, `budget_curves.png`,
`fixed_budget.png`, `budget_needed.png`.
