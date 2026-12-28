# Expert-scaling supplementary studies A and B

Two follow-up studies to `experiments/EXPERT_SCALING_V1_FINDINGS.md`, run on 2026-12-27 against
commit `2ca9539` with no tracked file modified. Synthetic graphs only. Nothing here is evidence
about human experts or real projects.

## What is in this folder

| Path | What it is |
|---|---|
| `supp_sketch.py` | The one script that runs both studies and their self-test |
| `run_A/` | Study A outputs: `results.json`, `curves.npz`, `run.log`, and the learned `checklist.json` |
| `run_B/` | Study B outputs: `results.json`, `curves.npz`, `run.log` |

The script and every file under `run_A/` and `run_B/` are byte-identical to what was run.

## Design fixed before the runs

Family names: `ba` scale-free, `er` sparse random, `modular` clustered. Intervals are the middle
95% of 2000 paired bootstrap replicates.

**Study A: does a fixed checklist catch up with `marginal` as the signal gets worse?**

- 500 steps, budget 50. Selection graphs 200000 to 200199, confirmation graphs 201000 to 201199.
- Four signal levels, separation 1.5, 0.75, 0.375 and 0.
- The checklist has 30 classes (step type by three levels of reach), is learned on the selection
  graphs, and orders steps inside a class at random with a fixed seed.
- Main comparison: the learned checklist against `marginal`, in residual wrong conclusions after
  50 reviews, paired on graphs.
- Verdict per cell: interval above 0, below 0, or across 0. The catch-up point is the signal
  level at which the checklist is no longer behind.

**Study B: do the v1 verdicts survive when the chance of catching an error depends on position?**

- Graphs 202000 to 202199. Size 500 is run to 200 reviews; sizes 200 and 2000 to 50 reviews.
- Seven conditions: flat 0.9; catch probability falling downstream from 0.9 to 0.65 and from
  0.9 to 0.30; rising downstream from 0.30 to 0.9; and three flat conditions matched to those
  means.
- The main verdict uses `marginal` without knowledge of the true catch probabilities.
- The three rules and thresholds are the v1 ones: `replication`, `gain_shrinks_with_budget`,
  `fixed_budget`.
- The scaling-law slope and the savings factor are not retested.

Several constants, including the signal levels and the catch-probability profiles, had no
external basis. They were chosen while drafting and fixed as drafted. The script's docstring
still calls them placeholders; the values that ran are the ones in the file.

## Verdicts

Both runs report 0 hard-check failures. Numbers are in each `results.json`.

- **A.** `overall.catch_up_separation` is null in every family: the learned checklist does not
  catch up with `marginal` at any of the four signal levels. With no signal the gap is small in
  `er` and `modular`. The reading "the advantage comes mainly from graph structure" therefore
  fits `ba` only.
- **B.** `overall` is true for all three rules under all six non-flat conditions: every verdict
  equals the one under the flat condition. The direction held and the size did not. The
  advantage of `marginal` over `confidence` shrinks most when upstream steps are the hard ones
  to catch, and telling the policy the true catch probabilities changes little.

## Provenance, and what is not published

The script and two written plans were fixed on 2026-12-27 at 12:29 KST, before either study ran
on its study seeds. They were outside version control at the time, so the record of "design
before result" is a set of sha256 values that the script writes into each `run.log` and into
`meta.files` of each `results.json`:

| File | sha256 recorded in the runs | Published here |
|---|---|---|
| `supp_sketch.py` | `5289976a8b5e392750e236971c442683203564dd3d0b62d3970ed7b17d719127` | yes, hashes to this value |
| plan for study A | `e3c6d73caf4d17495bc3a0b12c3818976698f1450ef2d00cebd0c3575aee951e` | no |
| plan for study B | `a53b5103ffce7b9e6d9167756b71a99295f9050aefc287560ac2d924b08c34d3` | no |

The two plans and the result notes are working documents in Chinese that name individuals. They
are kept by the repository owner and are not published. The section above restates what the
plans fixed. A reader can check that the script and the outputs are the ones that ran, and
cannot check the plans' text against their recorded hashes from this repository.

## Running the self-test

```sh
python3 experiments/expert_scaling_supplementary/supp_sketch.py --repo . selftest
```

The script hashes any plan files it finds beside itself. A run from this folder finds none and
records the script's hash only.
