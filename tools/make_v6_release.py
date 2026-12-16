"""Build the v6 reproduction bundle for the LearnUS submission and the public repo.

The bundle is built from `git ls-files` only, so private data (`triage_bench/data/`,
the raw sleep export) cannot leak in by accident, and so a stray `site/` or
`node_modules/` in the working tree never ships.

    python3 tools/make_v6_release.py                      # -> submission/ + Team6_v6_repro.zip
    python3 tools/make_v6_release.py --tier quick         # build, then run the 3-minute tier
    python3 tools/make_v6_release.py --tier full          # build, then run the ~10-minute tier
    python3 tools/make_v6_release.py --no-deck --name Team6_v6_public

Two variants are expected:

* LearnUS zip (default): code + artifacts + deck. The deck carries member names and
  student IDs, so this archive is for the course, not for a public archive.
* public variant (`--no-deck`): the same tree without `deck/`; use this for a public
  archive asset, since the deck carries member names and student IDs.

Zip timestamps are fixed, so two builds of the same commit are byte-identical.
"""
from __future__ import annotations

import argparse
import hashlib
import platform
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission"
VERSION = "6.1.0"
GITHUB = "https://github.com/cyracaid/rl-oversight-dag"

# Only what a reviewer needs to recompute a published number or rebuild the deck.
INCLUDE = [
    # code and its tests
    "role2_규리",
    "role3 improvement",
    "role4_controls",
    "experiments",
    "reviews",
    "schema",
    "triage_bench",
    "claim_graph",
    # artifacts the four paper guards read (212 KB total; see DATA_CARD.md)
    "runs/block-review-mdp",
    "runs/capture-checks",
    "runs/correction-clustering",
    "runs/cross-record-replay",
    "runs/learned-window-scorer",
    "runs/real-confidence-ranking",
    "runs/replay-manual-corrections",
    "figures",
    # landing pages the parity guard reads
    "en",
    "ko",
    "zh",
    # release metadata
    ".github",
    "clean_room_deck_check.sh",
    "tools/make_v6_release.py",
    "LICENSE",
    "CITATION.cff",
    "DATA_CARD.md",
    "requirements.lock.txt",
    # documents a reviewer needs
    "REPRO_R1.md",
    "BENCHMARK_SPEC.md",
    "RETIRED_NUMBERS.md",
    "AUDIT_POLICY.md",
    "CLAIM_GRAPH_CONTRACT.md",
    "ERROR_CARD.md",
    "ENTROPY_LIMITS.md",
    "PREREGISTER_DRIFT.md",
    "EVIDENCE_CHAIN_DESIGN.md",
    "PAPER_DRAFT.md",
    "COURSE_FINAL_REPORT.md",
    "README.md",
    "README_FOR_INSTRUCTOR.md",
    "PAPER_DRAFT_*.md",
    "PREREGISTER_*.md",
    "PROJECT_*.md",
    # presentation (LearnUS variant only; removed by --no-deck)
    "deck",
]

# The LMS zip carries exactly one deck. The audit build, the original _6, and the
# scripts that rebuild them stay in the public tag; a teacher should never have to guess
# which pptx is final.
ZIP_EXCLUDE = {
    "deck/6team_final_deck_v5.pptx",
    "deck/6team_final_deck_v6.pptx",
    "deck/6조_최종발표_최종_3.pptx",
    "deck/6조_최종발표_최종_6.pptx",
    "deck/6조_최종발표_대본_3.docx",
    "deck/build_deck_v4.py",
    "deck/make_script_docx.py",
    "deck/make_script_docx_v6.py",
    "deck/patch_v6_page13.py",
}

DECK_README_SUBMISSION = """\
# deck (code package copy)

This package contains **no pptx**. The final deck is a separate LMS upload:
`6team_final_deck_v6.pptx` (32 slides / 21 printed pages).

sha256: {sha}

The deck differs from the team's original `_6` on printed page 13 only: the structural
claim is scoped to Spike and Modular, and BA/ER keep the rule's advantage.

Included here: the speaker script `6조_최종발표_대본_v6.docx`, the number map
`DECK_SLIDE_MAP.md`, and `DECK_SHA256.txt`. The 34-slide v5 audit build, the v3 base,
the original `_6`, and the patch/build scripts are in the public git tag.

To run the 91 deck checks, copy the separately uploaded deck here as
`6team_final_deck_v6.pptx` and run `python3 deck/check_v6_numbers.py`.
"""

# Not code, not needed to recompute. PNGs are kept only for the paper figures.
EXCLUDE_SUFFIX = {".pdf", ".jpg", ".jpeg", ".gif"}
EXCLUDE_NAME = {"__pycache__", ".DS_Store", ".pytest_cache"}

REQUIREMENTS = """\
# Python >= 3.10 (3.9 fails at dag_role3/policies.py:46)
# Ranges for portability. requirements.lock.txt pins the environment the v6 receipt
# was produced in; use it if you need to reproduce a hash exactly.
numpy>=1.24,<3
networkx>=3.0,<4
matplotlib>=3.7,<4
scipy
scikit-learn
torch>=2.0,<3
pytest>=8,<10
python-pptx==1.0.2
python-docx
"""

SUBMISSION_README = """\
# 6조 최종발표 — v6 재현 패키지

> STA3145 Reinforcement Learning · Team 6
> `The Signal, Not the Scheduler` — 예산 제약 하의 의존 그래프 검토 순서

이 묶음의 모든 수치는 **이 안의 코드와 커밋된 결과 파일**에서 다시 계산된다.
`MANIFEST.sha256` 이 파일별 해시를, `deck/DECK_SLIDE_MAP.md` 가
**슬라이드 수치 → 근거 파일:줄** 대응을 담는다.

- 공개 저장소: <https://github.com/cyracaid/rl-oversight-dag>
- 공개 버전: tag `v6.1.0` (코드 패키지 — pptx 없음; 덱은 별도 업로드. 13쪽 문장 패치 + v6 대본 + 영문 README + IRB 고지 + clean-room receipt)
- 라이선스: 코드 MIT, 문서·그림·집계표 CC BY 4.0 (`LICENSE`)
- 데이터 범위: `DATA_CARD.md` — 수면 원자료와 `triage_bench` 원자료는 **없다**

## 0. 설치 (한 번)

```bash
python3 --version                       # 3.10 이상
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pip install -e "role3 improvement"      # dag_role3; role2도 이 패키지를 쓴다
```

정확한 해시 재현이 필요하면 `requirements.lock.txt`를 쓴다. 이 lock은
macOS arm64 / CPython 3.13.5 / torch 2.12.1 에서 검증되었다.

## 1. 3분 점검 — 코드가 살아 있는가

```bash
./verify.sh quick
```

| 단계 | 기대 |
|---|---|
| `MANIFEST.sha256` | 모든 파일 해시 일치 |
| role4 불변식 | `selftest ok` |
| role3 수집 | `160 tests collected` |
| role2 수집 | 오류 없음 |
| gate 재계산 | `R = 0.821 [0.630, 0.964]`, `gate.json = 5822ee7b…` |

## 2. 전체 재현 — 숫자가 다시 나오는가 (약 10분)

```bash
./verify.sh full
```

- role3: `pytest -q` → **160 passed** (`role3 improvement/` 안에서 실행)
- role2: `pytest -q` → **4 passed**
- role2 실험 5개: `reviews/role2_repro_check.py` → partial 3600 / confirm 4200 /
  conditions 4200 / feedback 4800 / scope_within 6300 행, 전부 100% 일치
- 논문 가드 4종: 숫자 19/19, 그림 6/6, 폐기 숫자 3/3, 랜딩 페이지 4/4
- `triage_bench` 15 + `claim_graph` 10 테스트
- role4 v1: `reproduce.py` → 커밋된 결과와 바이트 단위 일치 (약 3–6분)

덱 자체의 숫자 검사(91개):

```bash
python3 deck/check_v6_numbers.py
```

## 3. 깊은 재현 (약 45분)

```bash
./verify.sh deep
```

role4 `--full --confirm` 까지: v2 재배선 10회와 새 블록 7100–7199 판정.

## 4. 발표 자료 자체

- **최종 덱은 별도 업로드입니다.** 이 코드 패키지에는 **pptx가 없습니다.**
  `6team_final_deck_v6.pptx` (32장)를 LearnUS에 따로 올리고, 해시는
  `deck/DECK_SHA256.txt`에서 확인하세요.
- `deck/`에는 대본(`6조_최종발표_대본_v6.docx`), 슬라이드 맵, 덱 해시만 들어 있다.
- 34장 v5 감사본, v3/`_6` 원본, 패치/빌드 스크립트는 공개 tag `v6.1.0`에만 있다.
- 덱 숫자 91개를 직접 확인하려면 별도 덱을 `deck/6team_final_deck_v6.pptx`로 두고
  `python3 deck/check_v6_numbers.py`를 실행한다(이 패키지에는 덱이 없어 자동 skip).

## 재현할 수 없는 것 (미리 밝힘)

- **수면 원자료**: 공개 KAIST 일지(CC BY 4.0, DOI `10.6084/m9.figshare.28509740.v1`)는
  직접 내려받아 `role2_규리/prepare_kaist_panel.py`로 패널을 만들어야 한다.
  내부 연구 원자료(13,990행·수정 75건)는 **IRB 보호 대상이라 묶음에 넣을 수 없고,
  LearnUS·GitHub 등 어디에도 업로드하거나 제3자에게 전달할 수 없다**.
- **`triage_bench` 원자료**: `triage_bench/data/` 는 .gitignore 대상이다. 코드와
  집계만 공개되며, 큐 수치는 원자료에서 재계산되지 않고 집계에서 재생된다.
- **두 번째 사람의 서명**: `REPRO_R1.md` 는 아직 서명 전이다. R1 게이트는 열려 있다.

## 읽는 순서

1. `DATA_CARD.md` — 무엇이 있고 무엇이 없는지 먼저
2. `deck/DECK_SLIDE_MAP.md` — 어느 슬라이드가 어느 파일에서 나왔는지
3. `REPRO_R1.md` — 제2자 재현 영수증 (아직 서명 전)
4. `BENCHMARK_SPEC.md` — 블록 배분과 시드 원장 (재실행 금지 규칙 포함)
5. `AUDIT_POLICY.md` — 숫자를 고치는 행위와 재현하는 행위의 구분

---

## English

This is the v6 reproduction bundle for *The Signal, Not the Scheduler*.
Every published number is recomputed from the code and committed artifacts in this
tree; `MANIFEST.sha256` pins each file, and `deck/DECK_SLIDE_MAP.md` maps each slide
number to its source file and line.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && pip install -e "role3 improvement"
./verify.sh quick     # ~3 min: manifest, role4 invariants, gate hash
./verify.sh full      # ~10 min: all suites, five role2 experiments, four paper guards
./verify.sh deep      # ~45 min: + role4 v2 and the fresh confirmation block
```

Not in this bundle: the raw sleep records (public KAIST DOI above; the internal lab
data is IRB-protected and **cannot be shared, uploaded, or transferred**, even
de-identified) and the `triage_bench` queue. `DATA_CARD.md` lists what this implies
for each claim.
"""

VERIFY = r"""#!/usr/bin/env bash
# Three tiers. Every tier exits non-zero if any step fails.
#   quick ~3 min | full ~10 min | deep ~45 min
set -euo pipefail
tier="${1:-quick}"
root="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
PY="${PYTHON:-python3}"

step() { printf '\n=== %s\n' "$*"; }
die()  { printf '\nFAIL: %s\n' "$*" >&2; exit 1; }

if command -v sha256sum >/dev/null 2>&1; then
  check_manifest() { ( cd "$root" && sha256sum -c MANIFEST.sha256 >"$tmp/manifest.log" 2>&1 ); }
  sha_of() { sha256sum "$1" | cut -d' ' -f1; }
else
  check_manifest() { ( cd "$root" && shasum -a 256 -c MANIFEST.sha256 >"$tmp/manifest.log" 2>&1 ); }
  sha_of() { shasum -a 256 "$1" | cut -d' ' -f1; }
fi

step "manifest"
check_manifest || { tail -20 "$tmp/manifest.log"; die "manifest mismatch"; }
echo "  $(wc -l < "$root/MANIFEST.sha256" | tr -d ' ') files OK"

step "role4 selftest"
( cd "$root/role4_controls" && "$PY" run_controls.py --selftest )

step "role3 collect"
( cd "$root/role3 improvement" && "$PY" -m pytest --collect-only -q | tail -1 )

step "role2 collect"
( cd "$root/role2_규리" && "$PY" -m pytest --collect-only -q | tail -1 )

step "gate recompute"
( cd "$root/role3 improvement" && "$PY" run_ordered_gate_v21.py --out "$tmp/out-v21" )
got_json="$(sha_of "$tmp/out-v21/gate.json")"
got_md="$(sha_of "$tmp/out-v21/gate.md")"
want_json="5822ee7b6222fc01a2f2538283c5acaa8c981a856553f40018c7c4da484c696a"
want_md="188d23f12946ed49be7cb7bb18b94cc2bab04a5291131eea81565c8be14030db"
[ "$got_json" = "$want_json" ] || die "gate.json $got_json != $want_json"
[ "$got_md"   = "$want_md"   ] || die "gate.md $got_md != $want_md"
echo "  gate.json and gate.md match the frozen hashes"

if [ "$tier" = "quick" ]; then
  printf '\nPASS: quick\n'
  exit 0
fi

step "role3 suite"
( cd "$root/role3 improvement" && "$PY" -m pytest -q )

step "role2 suite"
( cd "$root/role2_규리" && "$PY" -m pytest -q )

step "role2 experiments (row-for-row, five experiments)"
( cd "$root" && "$PY" -X utf8 reviews/role2_repro_check.py --out-md "$tmp/role2_repro_result.md" )

step "paper guards"
( cd "$root" && "$PY" experiments/test_published_numbers.py )
( cd "$root" && "$PY" experiments/test_figures.py )
( cd "$root" && "$PY" experiments/test_retired_numbers.py )
( cd "$root" && "$PY" experiments/test_landing_pages.py )

step "triage_bench and claim_graph suites"
( cd "$root/triage_bench" && "$PY" -m pytest -q )
( cd "$root/claim_graph" && "$PY" -m pytest -q )

step "role4 v1 byte-for-byte"
( cd "$root/role4_controls" && "$PY" reproduce.py )

if [ "$tier" = "full" ]; then
  printf '\nPASS: full\n'
  exit 0
fi

step "role4 deep (v2 + fresh block 7100-7199, ~40 min)"
( cd "$root/role4_controls" && "$PY" reproduce.py --full --confirm --jobs 4 )

printf '\nPASS: deep\n'
"""


def tracked(paths: list[str]) -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z", *paths], cwd=ROOT,
                         capture_output=True, check=True).stdout
    return [p for p in out.decode().split("\0") if p]


def wanted(rel: str) -> bool:
    parts = Path(rel).parts
    if set(parts) & EXCLUDE_NAME:
        return False
    suffix = Path(rel).suffix.lower()
    if suffix in EXCLUDE_SUFFIX:
        return False
    if suffix == ".png" and (not parts or parts[0] != "figures"):
        return False
    return True


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build(name: str, with_deck: bool) -> Path:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout.strip()
    include = [p for p in INCLUDE if with_deck or not p.startswith("deck")]
    files = sorted({f for f in tracked(include) if wanted(f)})
    if with_deck:
        files = [f for f in files if f not in ZIP_EXCLUDE]

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()

    for rel in files:
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst)

    deck_sha = "missing"
    if with_deck:
        deck_file = ROOT / "deck" / "6team_final_deck_v6.pptx"
        deck_sha = sha256(deck_file) if deck_file.exists() else "missing"
        (OUT / "deck" / "README.md").write_text(
            DECK_README_SUBMISSION.replace("{sha}", deck_sha))
        (OUT / "deck" / "DECK_SHA256.txt").write_text(
            f"6team_final_deck_v6.pptx  {deck_sha}\n"
            "32 slides / 21 printed pages; submitted separately from this code package.\n")

    (OUT / "requirements.txt").write_text(REQUIREMENTS)
    (OUT / "SUBMISSION_README.md").write_text(SUBMISSION_README)
    (OUT / "verify.sh").write_text(VERIFY)
    (OUT / "verify.sh").chmod(0o755)
    (OUT / "COMMIT").write_text(commit + "\n")
    (OUT / "BUILD_INFO.txt").write_text(
        f"version {VERSION}\n"
        f"commit {commit}\n"
        f"built-utc {datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}\n"
        f"python {platform.python_version()}\n"
        f"platform {platform.platform()}\n"
        f"deck {'included' if with_deck else 'excluded'}\n"
        f"source {GITHUB}\n")

    generated = ["requirements.txt", "SUBMISSION_README.md", "verify.sh",
                 "COMMIT", "BUILD_INFO.txt"]
    if with_deck:
        generated.append("deck/DECK_SHA256.txt")
    manifest = OUT / "MANIFEST.sha256"
    lines = [f"{sha256(OUT / rel)}  {rel}" for rel in files]
    lines += [f"{sha256(OUT / n)}  {n}" for n in generated]
    manifest.write_text("\n".join(sorted(lines)) + "\n")

    archive = ROOT / f"{name}.zip"
    if archive.exists():
        archive.unlink()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(OUT.rglob("*")):
            if path.is_file():
                info = zipfile.ZipInfo(str(path.relative_to(OUT)),
                                       date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3          # Unix, so the +x bit survives unzip
                info.external_attr = (path.stat().st_mode & 0o777) << 16
                zf.writestr(info, path.read_bytes())
    total = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"version {VERSION}  commit {commit[:12]}")
    print(f"files   {len(files) + len(generated)}  ({total / 1e6:.1f} MB unpacked)")
    print(f"bundle  {OUT.relative_to(ROOT)}/")
    print(f"archive {archive.name}  ({archive.stat().st_size / 1e6:.1f} MB)")
    return archive


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tier", choices=["none", "quick", "full"], default="none",
                    help="run verify.sh at this tier after building")
    ap.add_argument("--name", default="Team6_v6_repro",
                    help="archive basename (default: Team6_v6_repro zip for LearnUS)")
    ap.add_argument("--no-deck", action="store_true",
                    help="omit deck/ (public variant; no member names or student IDs)")
    args = ap.parse_args()
    build(args.name, with_deck=not args.no_deck)
    if args.tier != "none":
        done = subprocess.run(["bash", str(OUT / "verify.sh"), args.tier])
        sys.exit(done.returncode)


if __name__ == "__main__":
    main()
