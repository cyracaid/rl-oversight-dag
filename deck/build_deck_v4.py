"""Build `6team_final_deck_v5.pptx` from the teammate's base `6조_최종발표_최종_6.pptx`.

Every edit below is one of:
  - a text fix from DECK_FIXES_KO.md §2 (the audit column wins over the older
    `최종_v2` wording, which carries two wrong CIs: A3 and the A2 footnote),
  - the new role-4 page inserted after the structural-controls page,
  - a page-number bump for every page after the insertion.

Run:  python3 deck/build_deck_v4.py
Out:  deck/6team_final_deck_v5.pptx   (deterministic: zip entries get a fixed timestamp)

Numbers used, and where they come from
--------------------------------------
role4_controls/results/v2/controls_v2.md          intact / flatten / rewire_index / rewire_order
role4_controls/results/v2_confirm/confirm.md      11/11 primary labels replicated, block 7100-7199
role4_controls/results/degree_baseline/degree_baseline.md
                                                  deg1 vs confidence: BA -21.21, ER -17.80
role2_규리/results/partial-v1/partial.md          93.7 %, +0.175 [+0.070, +0.290]
role2_규리/results/sleep-v1/sleep.md              -0.000469 [-0.001173, 0.000000]
role3 improvement/outputs/dp-ceiling-fresh/report.md
                                                  0.030 (4.2 % of 0.705), ticket -0.002
"""
from __future__ import annotations

import copy
from io import BytesIO
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.text.text import _Paragraph as Paragraph
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
SRC = HERE / "6조_최종발표_최종_6.pptx"
OUT = HERE / "6team_final_deck_v5.pptx"

INK = RGBColor(0x26, 0x26, 0x26)
MUTED = RGBColor(0x74, 0x74, 0x74)
PILL_OK = RGBColor(0x52, 0x65, 0x80)
PILL_BAD = RGBColor(0xC0, 0x00, 0x00)
CARD_FILL = RGBColor(0xFA, 0xFA, 0xFA)
CARD_LINE = RGBColor(0xDE, 0xE3, 0xEA)


# --------------------------------------------------------------------------- text
def fill_paragraph(para, segments):
    """Replace all runs of `para` with (text, bold) segments, keeping run formatting."""
    template = copy.deepcopy(para.runs[0]._r)
    for run in list(para.runs):
        para._p.remove(run._r)
    for text, bold in segments:
        r = copy.deepcopy(template)
        r.find(qn("a:rPr")).set("b", "1" if bold else "0")
        r.find(qn("a:t")).text = text
        para._p.append(r)
    # a:endParaRPr must be the last child; a cloned placeholder can leave it first
    for end in para._p.findall(qn("a:endParaRPr")):
        para._p.remove(end)
        para._p.append(end)


def rewrite(shape, index: int, segments):
    """Replace paragraph `index` of `shape` with (text, bold) segments."""
    fill_paragraph(shape.text_frame.paragraphs[index], segments)


def set_text(shape, text: str):
    rewrite(shape, 0, [(text, False)])


def add_paragraph(shape, after_index: int, segments, size=None, color=None):
    """Clone paragraph `after_index` as a new paragraph, then fill it."""
    para = shape.text_frame.paragraphs[after_index]
    element = copy.deepcopy(para._p)
    para._p.getparent().append(element)
    new = Paragraph(element, para._parent)
    fill_paragraph(new, segments)
    if size is not None:
        for run in new.runs:
            run.font.size = Pt(size)
    if color is not None:
        for run in new.runs:
            run.font.color.rgb = color
    return new


def set_note(slide, body: str):
    """Replace the speaker note, but keep any appended [메모]/[예상 질문] Q&A block."""
    old = slide.notes_slide.notes_text_frame.text
    cut = [i for i in (old.find("[메모]"), old.find("[예상 질문")) if i >= 0]
    tail = old[min(cut):] if cut else ""
    slide.notes_slide.notes_text_frame.text = body + ("\n" + tail if tail else "")


def find(slide, name: str, nth: int = 0):
    hits = [s for s in slide.shapes if s.name == name]
    return hits[nth]


# ---------------------------------------------------------------------- new slide
def clone_shape(src_slide, dst_slide, name: str, nth: int = 0):
    src = find(src_slide, name, nth)
    dst_slide.shapes._spTree.append(copy.deepcopy(src._element))
    return find(dst_slide, name, len([s for s in dst_slide.shapes if s.name == name]) - 1)


def clone_picture(src_slide, dst_slide, name: str):
    """Copy an embedded picture by bytes — a raw element copy loses its rId."""
    src = find(src_slide, name)
    pic = dst_slide.shapes.add_picture(BytesIO(src.image.blob), src.left, src.top,
                                       src.width, src.height)
    pic.name = name
    return pic


def move_slide(prs, old_index: int, new_index: int):
    ids = prs.slides._sldIdLst
    element = list(ids)[old_index]
    ids.remove(element)
    ids.insert(new_index, element)


def renumber_shape_ids(slide, start: int = 900):
    for offset, cNvPr in enumerate(slide._element.iter(qn("p:cNvPr"))):
        cNvPr.set("id", str(start + offset))


def build_role4_slide(prs, src_slide):
    new = prs.slides.add_slide(src_slide.slide_layout)
    for shape in list(new.shapes):
        shape._element.getparent().remove(shape._element)

    clone_picture(src_slide, new, "Picture 2")
    for name in ("그룹 1", "제목 구분선", "그룹 28", "슬라이드 번호 개체 틀 26",
                 "하단 바", "하단 포인트", "회색 핵심박스", "회색박스 글자", "각주"):
        clone_shape(src_slide, new, name)

    # subtitle: state the mechanism this page establishes
    for shape in new.shapes:
        for element in shape._element.iter(qn("a:t")):
            if element.text and "구조 대조 실험" in element.text:
                element.text = "구조 대조 실험 (2) : 이득은 차수가 아니라 전파 경로가 나른다"

    # card backgrounds, inserted before the text so they sit behind it
    cards = [0.66, 4.71, 8.77]
    anchor = find(new, "하단 포인트")._element
    for x in cards:
        rect = new.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.95),
                                    Inches(3.90), Inches(2.05))
        rect.name = "카드 배경"
        rect.fill.solid()
        rect.fill.fore_color.rgb = CARD_FILL
        rect.line.color.rgb = CARD_LINE
        rect.line.width = Pt(1)
        rect.shadow.inherit = False
        anchor.addprevious(rect._element)

    rows = [
        dict(x_text=0.88, x_pill=1.00,
             condition="허브 순위 유지 · 지도만 섞음",
             verdict="우위 유지", pill=PILL_OK,
             numbers="BA +6.99   ·   ER +1.54",
             qualifier="허브 순위 상관 0.63 / 0.62 유지"),
        dict(x_text=4.93, x_pill=5.05,
             condition="허브까지 파괴 · 순위 상관 0.01",
             verdict="점수 순 정렬보다 나쁨", pill=PILL_BAD,
             numbers="BA −19.41   ·   ER −11.63",
             qualifier="확인 블록 7100–7199 : BA −16.08 · ER −11.94"),
        dict(x_text=8.99, x_pill=9.11,
             condition="전파 없이 연결 개수만 사용",
             verdict="이득 사라짐", pill=PILL_BAD,
             numbers="BA −21.21   ·   ER −17.80",
             qualifier="차수 규칙도 점수 순 정렬보다 나쁨"),
    ]

    for row in rows:
        condition = clone_shape(src_slide, new, "조건 설명")
        condition.left, condition.top = Inches(row["x_text"]), Inches(3.12)
        condition.width, condition.height = Inches(3.46), Inches(0.31)
        set_text(condition, row["condition"])

        pill = clone_shape(src_slide, new, "결과")
        pill.left, pill.top = Inches(row["x_pill"]), Inches(3.58)
        pill.width, pill.height = Inches(3.23), Inches(0.36)
        pill.fill.solid()
        pill.fill.fore_color.rgb = row["pill"]
        set_text(pill, row["verdict"])

        numbers = clone_shape(src_slide, new, "수치")
        numbers.left, numbers.top = Inches(row["x_text"]), Inches(4.12)
        numbers.width, numbers.height = Inches(3.46), Inches(0.66)
        rewrite(numbers, 0, [(row["numbers"], True)])
        for run in numbers.text_frame.paragraphs[0].runs:
            run.font.size = Pt(13)
            run.font.color.rgb = INK
        add_paragraph(numbers, 0, [(row["qualifier"], False)], size=10.5, color=MUTED)

    band = new.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.66), Inches(5.16),
                                Inches(11.99), Inches(0.62))
    band.name = "결론 띠"
    band.fill.solid()
    band.fill.fore_color.rgb = RGBColor(0x09, 0x30, 0x7D)
    band.line.fill.background()
    band.shadow.inherit = False
    band.text_frame.text = "이득은 '연결이 몇 개인가'가 아니라 '오류가 어디로 흐르는가'에서 나온다"
    for run in band.text_frame.paragraphs[0].runs:
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    band.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    band.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    anchor.addprevious(band._element)

    box = find(new, "회색박스 글자")
    rewrite(box, 0, [("허브 순위를 유지하면 BA·ER 우위가 남지만, ", False),
                     ("허브까지 파괴하면 역전", True), ("됨", False)])
    rewrite(box, 1, [("전파 없이 연결 개수만 쓰는 규칙은 점수 순 정렬보다 나쁨", True),
                     (" — 차수 규칙도 이득을 만들지 못함", False)])
    # the source page now carries a third line for its own footer; this page needs two
    for extra in list(box.text_frame.paragraphs)[2:]:
        extra._p.getparent().remove(extra._p)
    find(new, "회색 핵심박스").height = Inches(0.87)
    box.height = Inches(0.72)

    note = find(new, "각주")
    note.top, note.height = Inches(6.42), Inches(0.62)
    rewrite(note, 0, [("결론 잔여 오류 차이 (점수 순 정렬 − belief greedy, 양수 = 규칙 우위) · block 90000–90099, "
                       "rewire 10회 평균 · 판정 11/11 동일 (7100–7199, 사전 등록 후 1회)", False)])
    add_paragraph(note, 0, [("차수 대조 block 13000–13099 · ER은 세 번째 블록에서 유지율 1% — 패밀리 속성으로 인용하지 않음",
                             False)], size=10.5, color=MUTED)

    set_text(find(new, "슬라이드 번호 개체 틀 26"), "14")

    new.notes_slide.notes_text_frame.text = (
        "구조가 진짜 원인인지 네 조건으로 쪼갰습니다. 전파를 끄면 이득이 사라집니다. "
        "지도만 섞으면 spike와 modular는 역전되지만 BA와 ER은 남습니다 — 허브 정보가 남아 있기 때문입니다. "
        "허브까지 파괴하면 BA −19.41, ER −11.63으로 전부 점수 순 정렬보다 나빠집니다. "
        "전파 없이 연결 개수만 쓰는 규칙은 BA에서 21.2개, ER에서 17.8개 더 나쁩니다. "
        "즉 이득은 '연결이 몇 개인가'가 아니라 '오류가 어디로 흐르는가'에서 나옵니다. "
        "같은 판정이 새 블록 7100–7199에서 11개 세포 전부 반복됐습니다. "
        "ER은 세 번째 블록에서 유지율이 1%였으므로 패밀리 속성으로 말하지 않습니다."
    )

    renumber_shape_ids(new)
    return new


# --------------------------------------------------------------------------- fixes
def fix_results(slide):
    """§2-1 — 45.6 vs 45.5 is a tie; say so with the gap and the paired interval."""
    box = find(slide, "회색박스 글자")
    rewrite(box, 0, [("강화학습 ", False), ("45.6%", True), (" vs 점수 순 정렬 ", False),
                     ("45.5%", True), (" (", False), ("0.06%p 차", True),
                     (") — 둘 다 belief greedy(38.6%)보다 높음", False)])
    rewrite(box, 1, [("➜ ", False),
                     ("결론 노드 잔여 오류는 belief greedy가 더 적음 (0.885 vs 1.262)", True),
                     (" — 10배 학습해도 1.147로 열세", False)])
    rewrite(find(slide, "보조 문장"), 0,
            [("오류 1개 정정당 복구한 결론 : 강화학습 정책 ", False), ("0.66개", True),
             ("  ·  belief greedy ", False), ("0.84개", True),
             ("  — 차이 +0.377 [+0.255, +0.510]", False)])
    set_text(find(slide, "각주"),
             "Spike 그래프(노드 80개) · 평가 그래프 2000–2199 (200개, 학습 · 검증과 분리) · "
             "초기 결론 오류 6.06 · 학습 시드 3개 평균 · 10배 학습 1.147 (role2 confirm-v1, confirm-10x)")
    set_note(slide,
             "결과입니다. 왼쪽 오류 적중률은 강화학습이 45.6%로, 점수 순 정렬 45.5%와 사실상 같습니다. "
             "둘 다 belief greedy의 38.6%보다 높습니다. 그런데 오른쪽 결론 잔여 오류는 belief greedy가 0.885로 "
             "강화학습의 1.262보다 적었습니다. 앞의 A와 B 상황이 그대로 재현된 겁니다. "
             "강화학습은 B처럼 수상한 노드를, 규칙은 A처럼 결론을 많이 살리는 노드를 골랐습니다. "
             "학습량을 10배로 늘려도 1.147로, 여전히 규칙에 못 미쳤습니다.")


def fix_controls(slide):
    """§2-2 — only Spike·Modular reverse under index rewire; BA·ER keep the advantage."""
    box = find(slide, "회색박스 글자")
    rewrite(box, 0, [("전파를 끄면 우위가 ", False), ("+0.37 → +0.09", True), ("로 줄고, ", False),
                     ("index를 왜곡하면", True), (" Spike·Modular에서만 역전됨", False)])
    rewrite(box, 1, [("index 왜곡 시 열세 : Spike ", False), ("−0.97 [−1.18, −0.76]", True),
                     (" · Modular ", False), ("−7.19", True), (" — 우위가 뒤집힘", False)])
    for run in box.text_frame.paragraphs[1].runs:
        run.font.size = Pt(12)
    add_paragraph(box, 1, [("허브 정보가 남는 BA ", False), ("+6.99 [+1.74, +13.42]", True),
                           (" · ER ", False), ("+1.54 [+0.40, +2.86]", True),
                           (" 는 우위 유지 — 허브까지 파괴한 결과는 다음 쪽", False)],
                  size=12, color=INK)
    find(slide, "회색 핵심박스").height = Inches(1.14)
    box.height = Inches(1.02)

    # the subtitle must not promise a reversal that only two families show
    for element in slide.shapes[3]._element.iter(qn("a:t")):
        if element.text and "구조 대조 실험" in element.text:
            element.text = "구조 대조 실험 : 이득은 전파 경로에 의존함"

    set_text(find(slide, "각주"),
             "결론 잔여 오류 (낮을수록 좋음) · Spike 80노드 · 평가 그래프 90000–90099 (100개, 왜곡 카드만 10회 평균) · "
             "앞 쪽과 다른 묶음 · 판정은 7100–7199에서 11/11 재현")
    set_note(slide,
             "규칙의 우위가 정말 구조 때문인지 다른 그래프 100개로 확인했습니다. "
             "원래 구조에선 0.66 대 1.03으로 규칙이 앞서지만, 전파를 끄면 0.21 대 0.30으로 차이가 크게 줄고, "
             "지도에서 연결 위치를 섞으면 2.00 대 1.03으로 역전됩니다. "
             "다만 이 역전은 index를 섞었을 때 Spike와 Modular에서만 나왔고, BA와 ER은 허브 정보가 남아 우위가 유지됩니다. "
             "허브까지 파괴하면 다음 쪽처럼 BA −19.41, ER −11.63으로 뒤집힙니다.")


def fix_contamination_footnote(slide):
    """§2-3 — the family behind the 95000 block numbers."""
    set_text(find(slide, "각주"),
             "평가 그래프 95000–95199 (200개) · Spike 80노드 · 검토 16회 (role2 partial-v1)")


def fix_signal(slide):
    """§2-4 — 93.7 %, and the counter-example at the same point."""
    box = find(slide, "회색박스 글자")
    rewrite(box, 1, [("➜ ", False),
                     ("신호 오염이 클 때 결론 오류가 감소함 (93.7% : 3.760 → 2.995)", True),
                     (" — 단, 그 지점에서는 점수 미사용이 더 좋음 "
                      "(2.820, 차이 +0.175 [+0.070, +0.290])", False)])
    for run in box.text_frame.paragraphs[1].runs:
        run.font.size = Pt(13.5)

    card = find(slide, "효과", 1)
    rewrite(card, 0, [("오염 93.7%   ", False), ("−0.765", True), ("  손실 감소", False)])
    add_paragraph(card, 0, [("단, 점수 미사용이 +0.175 더 좋음", False)], size=10.5, color=MUTED)

    set_text(find(slide, "각주"),
             "평가 그래프 95000–95199 (200개) · Spike 80노드 · 검토 16회 (role2 partial-v1) · "
             "세 방식 모두 규칙 기반, 강화학습 정책은 포함되지 않음")
    set_note(slide,
             "결과입니다. 세 선 모두 규칙 기반이고 강화학습은 빠져 있습니다. "
             "점수가 정상일 땐 검증 비용으로 1.065에서 1.140, 0.075만큼 손해를 보지만, "
             "오염 93.7%에서는 3.760에서 2.995로 오류를 0.765 줄였습니다. "
             "다만 그 지점에서는 점수를 아예 쓰지 않는 쪽이 2.820으로 더 좋습니다. "
             "검증 갱신은 큰 손실을 줄이는 보험이지만, 오염이 극단이면 버리는 편이 낫습니다.")


def fix_a1(slide):
    """§2-5 — _6 already carries the interval; only the ticket family is missing."""
    set_text(find(slide, "각주"),
             "그래프 12개 (노드 21개) · 11/25 재실행 (dp-ceiling-fresh) · "
             "ticket(별도 family) 동일 계산 −0.002 [−0.003, −0.000]")


def fix_a2(slide):
    """§2-6 — the interval, the block id, and what is actually missing."""
    rewrite(find(slide, "회색박스 글자"), 1,
            [("신호가 오염된 조건에서도 강화학습 정책의 결론 오류가 belief greedy보다 많음 ", False),
             ("(+0.442 [+0.265, +0.622])", True)])
    set_text(find(slide, "각주"),
             "무작위 그래프 200개 (role2 confidence-v1, block 91000–91199) · "
             "재배치 열은 재배정 후 평균 구간만 보고, 정책 간 차이 구간은 미계산")


def fix_a3(slide):
    """§2-7 — count, not ratio; and the paired interval of the two rows shown."""
    rewrite(find(slide, "회색박스 글자"), 1,
            [("검토 전 0.101 → 기존 규칙 0.024, 첫날 피드백 0.023 (3개 판단 중 달라진 개수) · 두 방식 차이 ", False),
             ("−0.000469 [−0.001173, 0.000000]", True)])
    for shape in slide.shapes:
        if shape.has_table:
            shape.table.cell(0, 1).text = "판정이 달라진 개수"


# ---------------------------------------------------------------------------- main
def build_repro_slide(prs, src_slide):
    """The page that answers the grading criterion: every number is recomputable."""
    new = prs.slides.add_slide(src_slide.slide_layout)
    for shape in list(new.shapes):
        shape._element.getparent().remove(shape._element)

    clone_picture(src_slide, new, "Picture 2")
    for name in ("그룹 1", "제목 구분선", "그룹 28", "슬라이드 번호 개체 틀 26",
                 "하단 바", "하단 포인트", "회색 핵심박스", "회색박스 글자", "각주"):
        clone_shape(src_slide, new, name)

    group = find(new, "그룹 28")
    for element in group._element.iter(qn("a:t")):
        if element.text and len(element.text.strip()) > 4:
            element.text = "재현 : 본문의 모든 수치는 한 커밋에서 다시 계산된다"
            break

    box = find(new, "회색박스 글자")
    rewrite(box, 0, [("모든 수치는 저장소 한 커밋에서 다시 계산됨", True),
                     (" — 세 단계로 나눠 누구나 확인할 수 있게 했음", False)])
    rewrite(box, 1, [("결과 파일은 ", False), ("바이트 단위로 비교", True),
                     ("하고, 판정 라벨은 ", False), ("사전 등록 후 한 번만", True), (" 실행", False)])
    for run in box.text_frame.paragraphs[1].runs:
        run.font.size = Pt(13.5)

    rows = [
        dict(badge="L0", time="6초", need="torch 불필요",
             command="python3 run_controls.py --selftest",
             claim="재배선 불변식 · 5 families × 5 graphs × 3 policies 동일"),
        dict(badge="L1", time="6분", need="numpy",
             command="python3 reproduce.py   ·   python -X utf8 reviews/role2_repro_check.py",
             claim="v1 결과 바이트 단위 일치 · role2 4개 실험 100% 행 일치 (3600/4200/4200/4800행)"),
        dict(badge="L2", time="15분", need="torch",
             command="python3 -m pytest        (실행 위치 : role3 improvement/)",
             claim="160 tests · gate.json sha256 5822ee7b… · gate.md 188d23f1…"),
    ]

    for i, row in enumerate(rows):
        y = 2.95 + i * 0.93
        card = new.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.66), Inches(y),
                                    Inches(11.99), Inches(0.84))
        card.name = "단계 카드"
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_FILL
        card.line.color.rgb = CARD_LINE
        card.line.width = Pt(1)
        card.shadow.inherit = False
        card.text_frame.text = ""

        badge = new.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.86), Inches(y + 0.22),
                                     Inches(0.82), Inches(0.40))
        badge.name = "단계 배지"
        badge.fill.solid()
        badge.fill.fore_color.rgb = RGBColor(0x09, 0x30, 0x7D)
        badge.line.fill.background()
        badge.shadow.inherit = False
        badge.text_frame.text = row["badge"]
        for run in badge.text_frame.paragraphs[0].runs:
            run.font.size = Pt(13)
            run.font.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        badge.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        badge.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE

        clock = new.shapes.add_textbox(Inches(1.86), Inches(y + 0.13), Inches(2.05), Inches(0.62))
        clock.name = "소요 시간"
        tf = clock.text_frame
        tf.word_wrap = True
        tf.text = row["time"]
        tf.paragraphs[0].runs[0].font.size = Pt(15)
        tf.paragraphs[0].runs[0].font.bold = True
        tf.paragraphs[0].runs[0].font.color.rgb = INK
        add_paragraph(clock, 0, [(row["need"], False)], size=10.5, color=MUTED)

        body = new.shapes.add_textbox(Inches(4.10), Inches(y + 0.13), Inches(8.30), Inches(0.62))
        body.name = "명령과 근거"
        tf = body.text_frame
        tf.word_wrap = True
        tf.text = row["command"]
        for run in tf.paragraphs[0].runs:
            run.font.size = Pt(11.5)
            run.font.bold = True
            run.font.name = "Consolas"
            run.font.color.rgb = RGBColor(0x00, 0x33, 0x77)
        add_paragraph(body, 0, [(row["claim"], False)], size=10.5, color=MUTED)

    note = find(new, "각주")
    note.top, note.height = Inches(5.95), Inches(1.05)
    rewrite(note, 0, [("14쪽 수치는 ", False), ("reproduce.py --full --confirm", True),
                      (" (2코어 40분)로 v2 · 7100 블록 11/11 판정까지 재현 · 시드 원장 동결 "
                       "(BENCHMARK_SPEC.md) · 사전 등록 18건(결과 확인 전 커밋)", False)])
    add_paragraph(note, 0, [("재현 불가 경계 : 수면 원자료 비공개 → 집계값만 (참가자 41명) · "
                             "triage_bench 비공개 → 합성 환경에서만 재현", True)], size=10.5, color=MUTED)

    set_text(find(new, "슬라이드 번호 개체 틀 26"), "18")

    set_note(new,
             "교수님이 확인하실 재현성입니다. 세 단계로 나눴습니다. "
             "L0는 6초, torch 없이 재배선 불변식만 확인합니다. "
             "L1은 6분, role4 v1 결과와 role2 네 실험을 커밋된 결과와 바이트·행 단위로 비교합니다. "
             "L2는 15분, role3 테스트 160개와 gate 산출물 해시를 확인합니다. "
             "14쪽 구조 대조 수치는 40분짜리 전체 재실행으로 7100 블록 판정까지 다시 나옵니다. "
             "재현할 수 없는 것은 두 가지로 미리 밝혀 둡니다 — 수면 원자료는 비공개라 집계값만 싣고, "
             "triage_bench도 비공개라 합성 환경에서만 재현됩니다.")

    renumber_shape_ids(new, start=1200)
    return new


def fix_page_refs(prs):
    """The two inserted pages shift every later printed page number by two."""
    pairs = [
        ("(부록 A1 · 18쪽)", "(부록 A1 · 20쪽)"),
        ("(부록 A2 · 19쪽)", "(부록 A2 · 21쪽)"),
        ("(부록 A3 · 20쪽)", "(부록 A3 · 22쪽)"),
        ("(부록 A4 · 21쪽)", "(부록 A4 · 23쪽)"),
        ("15쪽의 신호 검증", "16쪽의 신호 검증"),
        ("11쪽 검증 곡선", "11쪽 검증 곡선"),
    ]
    for slide in prs.slides:
        if not slide.has_notes_slide:
            continue
        frame = slide.notes_slide.notes_text_frame
        text = frame.text
        new = text
        for old, sub in pairs:
            new = new.replace(old, sub)
        if new != text:
            frame.text = new


def normalise_zip(path: Path) -> None:
    """Give every zip entry a fixed timestamp so two builds are byte-identical.

    python-pptx stamps each entry with the current clock, which makes the same
    deck hash differently on every run. The parts are already deterministic;
    only the archive metadata is not.
    """
    with zipfile.ZipFile(path) as source:
        entries = [(info.filename, source.read(info.filename)) for info in source.infolist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as target:
        for name, payload in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            target.writestr(info, payload)


def main():
    prs = Presentation(str(SRC))
    slides = prs.slides

    fix_results(slides[21])   # printed 12 — tie must be stated as a tie
    fix_controls(slides[22])  # printed 13 — only two families reverse
    fix_a1(slides[28])        # printed 18 — appendix A1

    build_role4_slide(prs, slides[22])
    move_slide(prs, len(prs.slides) - 1, 23)   # printed 14, after the structural-controls page

    for slide in list(prs.slides)[24:]:
        for shape in slide.shapes:
            if shape.name == "슬라이드 번호 개체 틀 26" and shape.has_text_frame:
                current = shape.text_frame.text.strip()
                if current.isdigit():
                    set_text(shape, str(int(current) + 1))

    # reproduction page, right after the conclusion page
    build_repro_slide(prs, slides[26])
    move_slide(prs, len(prs.slides) - 1, 28)   # printed 18
    for slide in list(prs.slides)[29:]:
        for shape in slide.shapes:
            if shape.name == "슬라이드 번호 개체 틀 26" and shape.has_text_frame:
                current = shape.text_frame.text.strip()
                if current.isdigit():
                    set_text(shape, str(int(current) + 1))

    fix_page_refs(prs)

    prs.save(str(OUT))
    normalise_zip(OUT)
    print(f"wrote {OUT.relative_to(HERE.parent)}  slides={len(prs.slides)}")


if __name__ == "__main__":
    main()
