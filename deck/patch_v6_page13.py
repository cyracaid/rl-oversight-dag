"""Patch exactly one sentence pair on print page 13 of the teammate's final deck.

Source: `6조_최종발표_최종_6.pptx` (32 slides, the file the team calls v6).
Output: `6team_final_deck_v6.pptx`.

Why this one edit: the audit in `DECK_FIXES_KO.md` §2-2 found that
"구조를 왜곡하면 역전됨" is true only for Spike and Modular under index rewire.
BA (+6.99) and ER (+1.54) keep belief greedy's advantage while hub ranks survive
(`role4_controls/results/v2/controls_v2.md`). The slide therefore understated the
condition, and a reviewer would ask about it.

Everything else — layout, animations, charts, every other slide — is copied
byte-for-byte from the source. The replacement strings are wrapped in `<a:t>` tags
so only the intended runs can match, and the script refuses to run if any string
does not appear exactly once.

    python3 deck/patch_v6_page13.py          # writes 6team_final_deck_v6.pptx
    python3 deck/patch_v6_page13.py --check  # print the two patched paragraphs
"""
from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "6조_최종발표_최종_6.pptx"
OUT = HERE / "6team_final_deck_v6.pptx"
PART = "ppt/slides/slide33.xml"   # presentation position 23 = printed page 13
NOTES = "ppt/notesSlides/notesSlide32.xml"   # the speaker notes attached to that slide

REPLACEMENTS = [
    ("<a:t>오류 전파를 제거하면 belief greedy의 우위가 </a:t>",
     "<a:t>전파를 끄면 우위가 </a:t>"),
    ("<a:t>크게 줄고</a:t>",
     "<a:t>+0.37 → +0.09로 줄고</a:t>"),
    ("<a:t> (+0.37 → +0.09), 구조를 왜곡하면 </a:t>",
     "<a:t>, index 왜곡 시에는 </a:t>"),
    ("<a:t>역전</a:t>",
     "<a:t>Spike·Modular에서만 역전</a:t>"),
    ("<a:t>에 의존함 — 구조가 틀리면 점수 순 정렬보다 오류가 많음</a:t>",
     "<a:t>에 의존함 — 허브 정보가 남는 BA·ER은 우위 유지</a:t>"),
]

# The notes repeated the same unconditional claim; fix the sentence in place.
NOTE_REPLACEMENTS = [
    ("틀린 연결 정보를 주면 2.00 대 1.03으로 역전됩니다.",
     "틀린 연결 정보를 주면 Spike에서는 2.00 대 1.03으로 역전되지만, "
     "허브 정보가 남는 BA·ER에서는 규칙의 우위가 유지됩니다."),
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="print the patched paragraphs")
    args = ap.parse_args()

    if args.check:
        with zipfile.ZipFile(OUT) as z:
            xml = z.read(PART).decode("utf-8")
            notes = z.read(NOTES).decode("utf-8")
        start = xml.index("회색박스 글자")
        body = xml[start:start + 2500]
        for chunk in body.split("<a:p>")[1:3]:
            print(" | ".join(part.split("<")[0] for part in chunk.split("<a:t>")[1:]))
        print()
        print("notes:", notes.split("<a:t>")[1].split("</a:t>")[0])
        return

    with zipfile.ZipFile(SRC) as zin:
        patched = {PART: zin.read(PART).decode("utf-8"),
                   NOTES: zin.read(NOTES).decode("utf-8")}
        for part, replacements in ((PART, REPLACEMENTS), (NOTES, NOTE_REPLACEMENTS)):
            for old, new in replacements:
                count = patched[part].count(old)
                if count != 1:
                    raise SystemExit(f"{part}: expected exactly one {old!r}, found {count}")
                patched[part] = patched[part].replace(old, new)

        OUT.unlink(missing_ok=True)
        with zipfile.ZipFile(OUT, "w") as zout:
            for item in zin.infolist():
                data = (patched[item.filename].encode("utf-8")
                        if item.filename in patched else zin.read(item.filename))
                zout.writestr(item, data)

    print(f"wrote {OUT.relative_to(HERE.parent)}  ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
