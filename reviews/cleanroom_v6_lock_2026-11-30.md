# Clean-room receipt — v6.0.7 LMS zip, locked environment

- **Date:** 2026-11-30, 19:06 KST
- **Operator:** repository owner (Team 6). This is **not** the independent second person
  that R1 asks for; see the note at the bottom.
- **Artifact:** `Team6_v6_repro.zip` (the LearnUS upload)
- **zip sha256:** `4a9abda5d34fee48b7ed2bfb7d2248f2083f48499fd70dfe5571da1e4961bb7b`
- **Bundle:** 843 files in `MANIFEST.sha256`; `COMMIT` = `cb003ea53ce1`; tag `v6.0.7`
- **Deck in the bundle:** `deck/6team_final_deck_v6.pptx` (32 slides / 21 printed pages),
  the only pptx in the LMS copy.

## Environment

Installed from `requirements.lock.txt` in a fresh venv, with `--no-cache-dir`:

| package | version |
|---|---|
| Python | 3.13.5 |
| numpy | 2.5.5 |
| networkx | 3.4.2 |
| matplotlib | 3.10.0 |
| scipy | 1.18.0 |
| scikit-learn | 1.6.1 |
| torch | 2.12.1 |
| pytest | 8.3.4 |
| python-pptx | 1.0.2 |
| python-docx | 1.2.0 |

Platform: macOS arm64 (Darwin 24.x), `pip` 26.3 after the upgrade.

## Commands

```bash
cd ~/Downloads/6조_v6_최종제출
rm -rf lockcheck
mkdir lockcheck && unzip -q Team6_v6_repro.zip -d lockcheck
cd lockcheck

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install --no-cache-dir -r requirements.lock.txt
pip install -e "role3 improvement"

./verify.sh full
python3 deck/check_v6_numbers.py
```

## Results

| step | expected | observed | verdict |
|---|---|---|---|
| `MANIFEST.sha256` | 843 files | `843 files OK` | pass |
| role4 selftest | `selftest ok` | `selftest ok` | pass |
| gate recompute | `R=0.821 [0.630, 0.964]`, kept 15/60 | same | pass |
| `gate.json` / `gate.md` | `5822ee7b…` / `188d23f1…` | both match | pass |
| role3 suite | 160 passed | `160 passed` | pass |
| role2 suite | 4 passed | `4 passed` | pass |
| role2 experiments | five exit 0, rows 100 % | partial 8 s, confirm 11 s, conditions 11 s, feedback 17 s, scope 10 s; all exit 0 | pass |
| paper guards | 19 / 6 / 3 / 4 | `19/19`, `6/6`, `3/3`, `4/4` | pass |
| triage / claim | 15 / 10 | `15 passed`, `10 passed` | pass |
| role4 v1 | four files byte-identical | all four `yes`, 158 s | pass |
| deck check | 91 | `PASS: 91 checks` | pass |
| final | `PASS: full` | `PASS: full` | pass |

`pytest 8.3.4 -q` does not print the subtest count; the same suite reports
`160 passed, 27 subtests` under pytest 9.2.0 (`requirements.txt`), which is the
companion run recorded earlier.

## What this run proves

1. The **exact LMS zip** — not a git clone — reproduces every committed artifact from
   the locked environment.
2. The deck's printed numbers on pages 11/12/13/14/15/18/19/20 are present and are
   re-derived from the per-episode CSVs, including the corrected page-13 claim
   (Spike and Modular reverse under index rewire; BA and ER keep the rule's advantage).
3. The 4 role4 result files reproduce byte-for-byte, so the structural-control
   comparison is deterministic on this platform.

## What this run does not prove

- **Bootstrap intervals** are checked as committed tokens (`partial.md`,
  `confidence-v1/comparison.md`, `dp-ceiling-fresh/report.md`), not re-bootstrapped.
- The **raw sleep records** and the **`triage_bench` source queue** are not in the
  bundle (IRB-protected and git-ignored respectively); only aggregates are checked.
- The page-3 illustrative search-space count is outside the 91 checks, and the
  "45.6 vs 45.5 are equivalent" reading is an interpretation, not an equivalence test.

## R1 status

This run was executed by a repository owner. R1 still requires a person who did not
write the code to run `REPRO_R1.md` and sign its receipt table. This file is evidence
that the instructions work; it is not the signature.
