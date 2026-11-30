# 덱 슬라이드 맵 (v5 감사본)

> **v6 최종본(32장)과의 관계:** 1–13쪽은 이 표와 같다. v6 14–17쪽은 이 표의
> 15–17·19쪽(신호 오염 → 신호 검증 2장 → 결론 → 감사합니다)에 대응하고,
> v6 부록 18–21쪽은 이 표의 20–23쪽에 대응한다. v5에만 있는 14쪽(구조 대조 2)과
> 18쪽(재현 절차)은 v6에 없다.

`인쇄 쪽` = 슬라이드 하단 번호. `#` = pptx 안 순서(1부터). 두 값이 다른 이유는 4·5·16쪽이 빌드용으로 여러 장이기 때문이다.

| 인쇄 쪽 | # | 내용 | 감사 항목 | 근거 파일 |
|---|---|---|---|---|
| 1 | 1 | 표지 | — | — |
| 2 | 2 | 목차 | — | — |
| 3 | 3 | 오류 정의 · 평가 지표 | — | — |
| 4 | 4–13 | 오류 전파 · 예산 제약 (빌드 10장, 클릭 9회) | — | — |
| 5 | 14–15 | 기준 정책 belief greedy (빌드 2장) | — | — |
| 6 | 16 | 강화학습 도입 근거 | — | — |
| 7 | 17 | 실험 구현 (80노드 · 16회 · 탐지 0.9) | — | — |
| 8 | 18 | MDP 상태 · 행동 | — | — |
| 9 | 19 | MDP 전이 · 보상 | — | — |
| 10 | 20 | 실험 설계 (합성 환경) | — | — |
| 11 | 21 | 학습 곡선 (정체 1.1~1.2) | Q4 메모 | `role2_규리/results/` |
| 12 | 22 | 결과 ① 적중률 45.6 vs 45.5 (0.06%p), 0.885 vs 1.262 | §2-1 | `role2_규리/results/partial-v1/partial.md`, `confirm.md` |
| 13 | 23 | 결과 ② 구조 대조 — index 왜곡은 Spike·Modular만 역전 | §2-2 | `role4_controls/results/v2/controls_v2.md` |
| **14** | **24** | **결과 ③ 구조 대조 (2) — 허브 파괴 · 차수 규칙** | **신규 (role4)** | `role4_controls/results/v2_confirm/confirm.md:18,21,24`, `results/degree_baseline/degree_baseline.md` |
| 15 | 25 | 결과 ④ 신호 오염 (0 → 94%) | §2-3 | `role2_규리/results/partial-v1/partial.md` |
| 16 | 26–27 | 신호 검증 (2장) — 56% 최저 2.500, 94%에서 +0.175 열세 | §2-4 | `role2_규리/results/partial-v1/partial.md:14,16,29` |
| 17 | 28 | 결론 | — | — |
| **18** | **29** | **재현 절차 L0/L1/L2 + 재현 불가 경계** | **신규 (교수 요구)** | `role4_controls/reproduce.py`, `reviews/role2_repro_check.py`, `role3 improvement/tests/` |
| 19 | 30 | 감사합니다 | — | — |
| 20 | 31 | 부록 A1 최적 순서 0.030 [−0.065, −0.008] | §2-5 | `role3 improvement/outputs/dp-ceiling-fresh/report.md` |
| 21 | 32 | 부록 A2 무작위 점수 +0.442 [+0.265, +0.622] | §2-6 | `role2_규리/results/confidence-v1/` (block 91000–91199) |
| 22 | 33 | 부록 A3 수면 −0.0005 [−0.0012, 0.0000] | §2-7 | `role2_규리/results/sleep-v1/sleep.md` |
| 23 | 34 | 부록 A4 적용 조건 | — | — |

## 숫자 → 파일 대조

| 수치 | 파일:줄 |
|---|---|
| 45.6 / 45.5 / 0.06%p / +0.377 [+0.255, +0.510] | `role2_규리/results/partial-v1/partial.md` |
| 0.885 / 1.262 / 1.147 | `role2_규리/results/partial-v1/partial.md`, `results/confirm-10x/` |
| +0.37 → +0.09 (0.66/1.03 → 0.21/0.30) | `role4_controls/results/v2/controls_v2.md` |
| −0.97 / −7.19 / +6.99 / +1.54, 상관 0.63·0.62 | `controls_v2.md:41`, `role4_controls/README.md:123,133` |
| −19.41 / −11.63, 확인 블록 −16.08 / −11.94 | `role4_controls/results/v2_confirm/confirm.md:18,21,24` |
| −21.21 / −17.80 (deg-1) | `role4_controls/results/degree_baseline/degree_baseline.md` |
| 2.500 (55.5%) / 2.820 / 2.995 / +0.175 [+0.070, +0.290] | `role2_규리/results/partial-v1/partial.md:14,16,29` |
| 0.030 [−0.065, −0.008] / ticket −0.002 | `role3 improvement/outputs/dp-ceiling-fresh/report.md` |
| +0.442 [+0.265, +0.622] | `role2_규리/results/confidence-v1/` |
| −0.000469 [−0.001173, 0.000000] | `role2_규리/results/sleep-v1/sleep.md` |
| 160 tests / `5822ee7b…` / `188d23f1…` | `role3 improvement/tests/`, `outputs/ordered-gate-v21/gate.json` |
