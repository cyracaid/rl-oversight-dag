# Reproduction Package — Team 6, STA3145 (Fall 2026)

**Project.** *The Signal, Not the Scheduler* — budgeted review of dependent AI outputs.
A benchmark for review scheduling on dependency graphs, a negative structural result
with a mechanism, and a measured boundary on real sleep data.

**Version.** v6.1.0
**Public repository.** <https://github.com/cyracaid/rl-oversight-dag/tree/v6.1.0>
**Scope.** The code, frozen artifacts, and guards needed to recompute every number in
the final 32-slide deck and in the paper draft. The zip is a code snapshot; the final
deck is a **separate LMS upload** and is not inside the zip. The git tag is the
canonical copy and carries the full history.

**Data note (please read).** The raw sleep records are **IRB-protected and cannot be
shared, uploaded, or transferred**, even de-identified. This package contains only
aggregates and fitted JSON. Section 5 states the boundary and explains why the public
KAIST diary is a separate, openly licensed dataset.

---

## 1. Start here

| If you want to… | Open |
|---|---|
| read the package in Korean or English | `SUBMISSION_README.md` |
| know which data is and is not included | `DATA_CARD.md` |
| map a slide number to its source file:line | `deck/DECK_SLIDE_MAP.md` |
| read the paper | `PAPER_DRAFT.md` (also `_KO`, `_CN`) |
| open the final deck | separately uploaded `6team_final_deck_v6.pptx` (32 slides); hash in `deck/DECK_SHA256.txt` |
| see the benchmark protocol and seed ledger | `BENCHMARK_SPEC.md` |
| see what a second person must do to sign off | `REPRO_R1.md` |
| see which numbers may no longer be quoted | `RETIRED_NUMBERS.md` |

## 2. Five-minute check

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pip install -e "role3 improvement"     # dag_role3; role2 imports it too
./verify.sh quick
```

Expected: the manifest verifies, role4's invariants hold, role3 collects 160 tests,
and the frozen gate recomputes to
`gate.json = 5822ee7b…` and `gate.md = 188d23f1…`.

## 3. Full reproduction (about ten minutes)

```bash
./verify.sh full
```

Expected, on a clean checkout:

| suite | expected |
|---|---|
| `role3 improvement` | **160 passed** |
| `role2_규리` | **4 passed** |
| role2 five experiments, row for row | partial 3600 / confirm 4200 / conditions 4200 / feedback 4800 / scope_within 6300, all 100 % |
| paper guards | numbers 19/19, figures 6/6, retired 3/3, landing pages 4/4 |
| `triage_bench` / `claim_graph` | 15 / 10 passed |
| `role4_controls` v1 | four committed result files byte-identical |

`./verify.sh deep` adds role4's v2 rewire draws and the fresh confirmation block
7100–7199; it takes about 45 minutes.

## 3b. The deck is a separate upload

This code package contains **no pptx**. The final deck `6team_final_deck_v6.pptx`
(32 slides / 21 printed pages) is uploaded separately; its sha256 is in
`deck/DECK_SHA256.txt`. The deck differs from the team's `_6` on page 13 only.

The 91-check deck guard is still shipped. To run it, copy the separately uploaded
deck into `deck/` and run:

```bash
python3 deck/check_v6_numbers.py     # 91 checks; exit 0 = PASS
```

Without the deck it prints SKIP; that is expected for this code-only zip.

To run the whole code suite — unpack, fresh venv, full tier — in one command:

```bash
./clean_room_deck_check.sh --zip Team6_v6_repro.zip
# or, without the zip: ./clean_room_deck_check.sh --tag v6.1.0
```

The clean room is kept after the run and its path is printed, so the output can be
inspected rather than trusted.

## 4. What is inside

```
role3 improvement/   environment, training, benchmark, 160 tests, frozen checkpoints
role2_규리/           confidence / planning / contamination measurements, 4 tests
role4_controls/       structural controls (flatten, rewire, degree baseline), byte-for-byte reproduction
experiments/          paper-number guards, figure guards, retired-number guard, figure generator
triage_bench/         real review-queue code and ceiling analysis (data not included)
claim_graph/          coverage-receipt layer for an external case repository
figures/              the four paper figures and figure_data.json (every plotted value)
runs/                 the seven run artifacts the paper guards read
deck/                 speaker script, slide map, deck hash (no pptx; v3/v5/original in the git tag)
PAPER_DRAFT*.md       the paper in English, Korean, and Chinese
BENCHMARK_SPEC.md     frozen suite, split allocation, and seed ledger
REPRO_R1.md           exact commands and expected sha256 for a second-person receipt
DATA_CARD.md          data provenance and the boundary of what can be checked
```

## 5. What is deliberately absent

- **Raw sleep records (IRB-protected; cannot be shared).** The internal sleep data —
  one year of EMA collaboration with a university sleep-research lab, 13,990 daily
  rows and 75 manual corrections — is covered by an **IRB-approved protocol and a
  data-use agreement**. It **cannot be included in this package, uploaded to the LMS,
  pushed to GitHub, or transferred to any third party, even in de-identified form.**
  Only aggregates and fitted JSON are released (for example
  `role2_규리/results/sleep-v1/sleep.md`). Any request for the raw records has to go
  through the lab's IRB process, not through this submission.
- **The public KAIST diary is a different dataset.** It is openly licensed
  (CC BY 4.0, DOI `10.6084/m9.figshare.28509740.v1`), anyone may download it, and
  `role2_규리/prepare_kaist_panel.py` rebuilds the evaluation panel from it. It is not
  the internal lab data and carries no IRB restriction.
- **The `triage_bench` source queue.** `triage_bench/data/` is git-ignored. Code and
  aggregates are included; the queue numbers are replayed from aggregates, not
  recomputed from raw rows. `triage_bench/CEILING.md` says which claim this affects.

`DATA_CARD.md` lists, claim by claim, what a reader can and cannot check here.

## 6. How the numbers are protected

- **19 paper-number guards** fail if a published number disagrees with the JSON/CSV it
  came from; **6 figure guards** re-derive every plotted value; **3 retired-number
  guards** fail if a superseded value returns; **4 landing-page guards** hold the three
  language pages to the same numbers.
- Every experiment has a pre-registration file named before its first seed, and
  `BENCHMARK_SPEC.md` §3 records which block each experiment spent.
- The artifact pipeline is deterministic: the role4 controls reproduce byte-for-byte,
  and `runs/` are committed so a table can be re-rendered without retraining.

## 7. Honest caveats

- The numbers were produced by an AI agent from committed scripts. One claim,
  "RL reduces human review by X %", is **retired** and appears nowhere; the rest are
  tied to committed artifacts.
- **No second person has signed off yet.** `REPRO_R1.md` is the slot for that receipt;
  until it is signed, the first publication gate remains open.
- The final deck is the team's 32-slide version. Printed page 13 scopes its structural
  claim to Spike and Modular under index rewire; BA and ER keep belief greedy's
  advantage while hub ranks survive (`role4_controls/results/v2/controls_v2.md`).

## 8. Reproduction receipt

- Full tier run on 2026-11-30, macOS arm64, CPython 3.13.5, numpy 2.5.5, torch 2.12.1.
- `gate.json` sha256 `5822ee7b6222fc01a2f2538283c5acaa8c981a856553f40018c7c4da484c696a`.
- `gate.md` sha256 `188d23f12946ed49be7cb7bb18b94cc2bab04a5291131eea81565c8be14030db`.
- Exact dependency versions: `requirements.lock.txt`.

## 9. Licence

Code: MIT (`LICENSE`). Documents, figures, and aggregated tables: CC BY 4.0.
Raw sleep records and the `triage_bench` queue are not part of this package and are
not licensed here.
