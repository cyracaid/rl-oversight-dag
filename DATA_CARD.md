# Data card — what is in this bundle, and what is not

This card is part of the v6 reproduction package. It exists because the paper
reports results on three different kinds of data, and only one of them is small
enough to ship.

## 1. Shipped: synthetic dependency graphs

| item | value |
|---|---|
| What | node-level errors on a fixed DAG, propagated along edges, repaired by budgeted review |
| Families | `spike` (N=80), `modular` / `ba` / `er` (N=500), `real` (N=21, fixed topology), `ticket` (N=21, synthetic priors) |
| How generated | in code (`role3 improvement/dag_role3/`, `experiments/`); no download, no licence restriction |
| Seeds | every block is named in `BENCHMARK_SPEC.md` §3 and the course report §9 |
| Personal data | none — node ids and values are synthetic |

The committed CSVs under `role2_규리/results/`, `role3 improvement/outputs/`, and
`role4_controls/results/` are per-episode or per-graph aggregates produced by those
scripts. They are included so a reviewer can re-render a table without retraining.

## 2. Not shipped: the public sleep diary (KAIST v1)

- Source: Baigutanova et al., KAIST sleep diary v1, **CC BY 4.0**
  (DOI `10.6084/m9.figshare.28509740.v1`).
- 49 participants, 1,372 nights; 1,366 nights used after dropping 6 with missing WASO.
- 8 participants development, 41 evaluation.
- The raw file is **not** in this bundle. Download it from the DOI and run
  `role2_규리/prepare_kaist_panel.py` to rebuild the panel.
- Only aggregates are committed: `role2_규리/results/sleep-v1/sleep.md` and its JSON.

## 3. Not shipped: the lab collaboration data

- One year of EMA collaboration with a university sleep-research lab:
  13,990 daily rows and 75 manual corrections.
- **IRB-protected.** Covered by an IRB-approved protocol and a data-use agreement.
  The raw records **cannot be included in this bundle, uploaded to the LMS, pushed to
  GitHub, or transferred to any third party, even in de-identified form.**
- Never committed, never redistributed. Only fitted JSON and aggregated tables are
  committed, and only where the paper quotes them.

## 4. Not shipped: `triage_bench` source queue

- 1,048 flags, 68 human-confirmed errors, 203 participants; 6.5 % precision.
- `triage_bench/data/` is git-ignored. The code and its tests ship; the queue does not.
- The paper's queue numbers are therefore **replayable from aggregates, not
  recomputable from raw rows** in this bundle. `triage_bench/CEILING.md` says which.

## 5. What a reviewer can and cannot check

| claim | checkable here? | how |
|---|---|---|
| structural result (36 cells, gap grows with N) | yes | `role3 improvement/` suite + committed benchmark CSVs |
| ten-times-compute result | yes | `experiments/` guard against `runs/learned-window-scorer/results.json` |
| structural controls (hub breaking, degree rule) | yes | `role4_controls/reproduce.py` byte-for-byte |
| queue ceiling (83.8 % at k=140) | aggregates only | `triage_bench/CEILING.md` + committed JSON |
| sleep boundary (41 participants) | aggregates only | `role2_규리/results/sleep-v1/sleep.md` |
| "RL reduces human review by X %" | **no — retired** | see `RETIRED_NUMBERS.md` |

## 6. Licence

Code: MIT (`LICENSE`). Documents, figures, and aggregated tables: CC BY 4.0.
Raw sleep records and the `triage_bench` queue are not licensed here because they
are not part of this bundle.
