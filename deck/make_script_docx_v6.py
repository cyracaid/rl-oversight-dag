"""Regenerate the speaker script for the v6 deck (32 slides) from its own notes.

This is the v6 twin of `make_script_docx.py`; the v5 script (`6조_최종발표_대본_3.docx`)
is left untouched. The deck is the source of truth: the .docx is derived, so the two
cannot drift.

    python3 deck/make_script_docx_v6.py
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt
from pptx import Presentation

HERE = Path(__file__).resolve().parent
DECK = HERE / "6team_final_deck_v6.pptx"
OUT = HERE / "6조_최종발표_대본_v6.docx"

# printed page -> (heading, pptx slide number(s))
SECTIONS = {
    1: ("표지", "1"),
    2: ("목차", "2"),
    3: ("오류의 정의와 평가 지표", "3"),
    4: ("오류 전파와 예산 제약 (빌드 10장)", "4–13"),
    5: ("기준 정책 belief greedy (빌드 2장)", "14–15"),
    6: ("강화학습 도입 근거", "16"),
    7: ("사람 검토 · 예산 제약 · 오류 전파의 실험 구현", "17"),
    8: ("MDP 상태와 행동", "18"),
    9: ("MDP 전이와 보상", "19"),
    10: ("실험 설계", "20"),
    11: ("강화학습 정책의 학습", "21"),
    12: ("결과 ① 탐지율과 결론 오류의 불일치", "22"),
    13: ("결과 ② 구조 대조", "23"),
    14: ("결과 ③ 신호 오염", "24"),
    15: ("신호 검증 (2장)", "25–26"),
    16: ("결론", "27"),
    17: ("감사합니다", "28"),
    18: ("부록 A1", "29"),
    19: ("부록 A2", "30"),
    20: ("부록 A3", "31"),
    21: ("부록 A4", "32"),
}

QREF = {"Q1": "(부록 A1 · 18쪽)", "Q2": "(부록 A2 · 19쪽)", "Q3": "(3쪽)",
        "Q4": "(11~12쪽)", "Q5": "(13쪽)", "Q6": "(부록 A3 · 20쪽)", "Q7": "(부록 A4 · 21쪽)"}


def main() -> None:
    prs = Presentation(str(DECK))
    pages: dict[int, list[str]] = {}
    questions: list[tuple[str, str]] = []

    for slide in prs.slides:
        number = None
        for shape in slide.shapes:
            if shape.name == "슬라이드 번호 개체 틀 26" and shape.has_text_frame:
                text = shape.text_frame.text.strip()
                if text.isdigit():
                    number = int(text)
        if number is None or not slide.has_notes_slide:
            continue
        note = slide.notes_slide.notes_text_frame.text.strip()
        lines = [line.strip() for line in note.split("\n") if line.strip()]
        body_lines = []
        for line in lines:
            if line.startswith("[예상 질문"):
                questions.append([line, []])
                continue
            if line.startswith("[메모]"):
                continue
            if questions and questions[-1][0].startswith("[예상 질문") and line.startswith("→"):
                questions[-1][1].append(line)
                continue
            body_lines.append(line)
        body = " ".join(body_lines)
        if body:
            pages.setdefault(number, []).append(body)

    doc = Document()
    doc.styles["Normal"].font.name = "맑은 고딕"
    doc.styles["Normal"].font.size = Pt(11)

    doc.add_heading("6조 최종발표 대본 (v6)", level=0)
    total = sum(len(text) for texts in pages.values() for text in texts)
    doc.add_paragraph(
        "쪽 = 슬라이드 하단 쪽번호 · (클릭) = 같은 쪽 안에서 다음 빌드로 넘김 · "
        f"발표 8분 고정 · 대본 전문 약 {total:,}자 · "
        f"이 문서는 v6 발표 자료의 발표자 노트에서 자동 생성됨 ({DECK.name})"
    )

    for page in sorted(pages):
        heading, pdf = SECTIONS[page]
        doc.add_heading(f"{page}쪽 · {heading}   PDF {pdf}장", level=2)
        for paragraph in pages[page]:
            doc.add_paragraph(paragraph)

    doc.add_heading("예상 질문 및 답변", level=1)
    doc.add_paragraph("질의응답은 전원이 함께 답변 · 괄호 = 근거 슬라이드")
    questions.sort(key=lambda item: item[0])
    for head, body_parts in questions:
        body = " ".join(body_parts)
        for key, ref in QREF.items():
            if head.startswith(f"[예상 질문 {key}]"):
                head = f"{head}  {ref}"
                break
        doc.add_paragraph(head)
        if body:
            doc.add_paragraph(body)

    doc.save(str(OUT))
    print(f"wrote {OUT.relative_to(HERE.parent)}  pages={len(pages)}  q={len(questions)}")


if __name__ == "__main__":
    main()
