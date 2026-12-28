# Sampled greedy rollout: development pilot

2026-11-20. Implemented belief-only Monte Carlo first-action search with adaptive
particle-greedy completion. No training or reserved confirmation graphs used.

## Paired small-graph outcomes

Four frozen six-node graphs, two information profiles, budget three, 256
particles, eight evaluation draws each; 128 planner comparisons in total.
Samples 4/16, shortlist three (greedy plus immediate-gain candidates).
Each comparison shares truth, catch draws and initial belief with particle greedy.

| Information | Samples | Planner errors | Paired greedy errors | Planner minus greedy |
|---|---:|---:|---:|---:|
| Normal confidence | 4 | 0.06250 | 0.06250 | 0 |
| Normal confidence | 16 | 0.06250 | 0.06250 | 0 |
| Type prior | 4 | 0 | 0 | 0 |
| Type prior | 16 | 0.03125 | 0 | +0.03125 |

Each row has 32 episodes. The last difference is one extra terminal error.
No superiority evidence. Few errors and only four graphs make efficacy estimates
too coarse for the small expected gains. Evaluation seeds recur across graphs;
repeated episodes/configurations are not independent graph replications.
No actual posterior degeneracies occurred.

## First-action value diagnostics

Independent 64-draw re-estimation was performed before the first real review,
without changing the selected action. Compare candidate estimates with exact
first-action values followed by exact-belief adaptive greedy completion:

| Information | Search samples | Candidate RMSE | Independent 64-draw RMSE |
|---|---:|---:|---:|
| Normal confidence | 4 | 0.14489 | 0.04809 |
| Normal confidence | 16 | 0.09602 | 0.04809 |
| Type prior | 4 | 0.11334 | 0.04591 |
| Type prior | 16 | 0.06867 | 0.04591 |

This is total discrepancy against the exact-belief reference, not pure Monte
Carlo error: simulated continuation uses a finite particle posterior and particle
greedy. More samples reduce one source of error, not all approximation bias.
Independent values are identical across search configurations because the
diagnostic seed/posterior/shortlist are shared; do not count them twice.

Using the same exact continuation reference, selected first-action excess above
the best first action averages 0.002150/0.001884 (normal, samples 4/16), and
0.008410/0.006338 (type). Best shortlisted action itself loses 0.00000871
(normal) or 0.003779 (type), averaged over graphs/draws. Thus candidate pruning
can exclude useful actions even if estimation were perfect. These are diagnostic
first-action losses under exact continuation, not actual full-policy regret.

The observed estimation errors are larger than the previous small-graph mean
greedy-optimal gaps (roughly 0.001..0.008). This pilot does not establish that
the sampled planner reliably recovers the exact planner's benefits.

## One 80-node execution-cost smoke

Original environment and review_step, normal confidence, matched odds, development
graph 1000, budget 16, 1024 particles, samples two/candidates two. Paired policies
use the same original environment and posterior. Greedy 0.004781 seconds,
sampled planner 0.138665 seconds (about 29 times), 544 simulated reviews.
Actions were identical; both ended with zero output errors and no degeneracies.
One graph and the minimal search budget establish execution feasibility only.
They do not demonstrate efficacy, stable speed, or feasibility at higher budgets.
Small-graph episode times include independent first-step diagnostic overhead;
do not compare those times directly to this decision-only smoke.

## Decision

Do not launch more RL training or a broad 80-node study from these results.
Next development step: increase first-action diagnostic samples on the same
small graphs, include all six candidates, and measure whether paired action
differences stabilize. Consider uncertainty-aware selection against greedy and
sequential sampling; validate any new selection rule before efficacy claims.
Only after resolving estimation noise and candidate exclusion should a fixed
configuration enter a broader development comparison. Confirmation and teammate
reproduction remain pending.

## Artifacts and verification

- runs/small-graph-sampled-v1: paired episodes and independent re-estimates.
- runs/sampled-calibration-v1: exact first-action reference and discrepancies.
- runs/sampled-cost-smoke-v1: original 80-node execution-cost comparison.

Four sampled-planner tests cover mutation isolation/reproducibility, budget
validation, deterministic inherited-error semantics and one-review particle
expectation calibration. Additional exact and bounded planning tests are run
together. Hash manifests preserve source and outputs. Follow-up code/reports
remain uncommitted and unpushed. Frozen course presentation unchanged.

```bash
python3 -m unittest discover -s experiments -p 'test_*planning.py' -v
python3 -m unittest discover -s experiments -p test_exact_small_graph.py -v
python3 -u experiments/run_sampled_planning.py --out runs/small-graph-sampled-v1
python3 experiments/calibrate_sampled_planning.py --out runs/sampled-calibration-v1
python3 -u experiments/run_sampled_cost_smoke.py --out runs/sampled-cost-smoke-v1
```

All output directories must be new. Calibration was added after viewing pilot
outcomes; its results are exploratory, not preregistered confirmation.
