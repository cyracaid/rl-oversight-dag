# 최종발표 덱 숫자 대조 기록 (role 1)

- 작성 : 한광희
- 대상 : `6조_최종발표_최종.pptx` (32장) · 발표 대본
- 기준 커밋 : `origin/main` 7d3722c (2026-11-30)
- 방법 : 덱과 대본의 숫자를 저장소의 결과 파일 · 코드와 대조했다(Claude 활용). role2 결과 파일은 11/24 · 11/25에 로컬에서 직접 재실행해 재현을 확인했고(아래 이전 기록), 그 밖의 결과 파일은 이번에 다시 돌리지 않았다.

이전 기록 : `reviews/role2_code_review_KO.md`, `reviews/role2_repro_result.md` (11/24), `reviews/role2_repro_result_scope_within.md` (11/25)

---

## 1. 직접 대조한 숫자

| 쪽 | 덱 숫자 | 대조한 파일 | 결과 |
|---|---|---|---|
| 11 | 학습 곡선 3시드 × 11점 | `role3 improvement/outputs/v3/train_{1,2,3}/gnn_observed_validation.csv` | 일치 |
| 11 | 학습 규칙 (Adam 0.003, 클리핑 5.0, self-critical 손실, 검증 60000–60029 30개, 최저 시점 저장) | `role3 improvement/train_gnn.py`, `dag_role3/training.py` | 일치 |
| 11 | 탐색 온도 | `train_gnn.py` : `max(0.3, 2.0·0.9993^e)` | 예시안의 "2.0 → 0.3"이 틀려서 "1,000회 시 약 1.0"으로 정정 |
| 11 | 예시안의 기준선 점선 (0.90, 1.17) | 해당 값이 저장된 결과 파일을 찾지 못함 | 덱에 넣지 않음 |
| 12 | 10배 학습 1.147, belief greedy 대비 +0.262 [+0.165, +0.365] | `role2_규리/results/confirm-10x/comparison.md` | 일치 |
| 13 | 0.66 / 1.03, 0.21 / 0.30, 2.00 / 1.03, +0.37 → +0.09 | `role4_controls/results/v2/controls_v2_summary.csv` | 일치 |
| 15 | 94%에서 점수 미사용 2.820 < 갱신 2.995 (+0.175 [+0.070, +0.290]) | `role2_규리/results/partial-v1/partial.md` | 일치 (아래 2절에서 문구 정정) |
| A3 | 0.02388 / 0.02341, 41명 중 2명 개선 · 39명 동일 | `role2_규리/results/sleep-v1/sleep.md` | 일치 |
| 예상 질문 Q1 | PPO, DQN, 2단계 계획, 잔차 GNN 모두 belief greedy를 넘지 못함 | `ppo-v1/ppo_vs_marginal.md`, `v3/benchmark_summary.csv`, `planning-v1/planning.md`, `residual-v1/residual.md` | 일치 |

12쪽 적중률 · 잔여 오류(confirm-v1), 부록 A1(dp-ceiling-fresh), A2(confidence-v1)는 채하님 `DECK_FIXES_KO.md`의 재검증 결과와 덱 값이 같은 것을 확인했다.

## 2. 대조 후 고친 문구

| 쪽 | 이전 | 정정 | 이유 |
|---|---|---|---|
| 12 | 강화학습의 오류 적중률이 더 높음 (45.6% vs belief greedy 38.6%) | 점수 순 정렬과 동등한 수준(45.6% · 45.5%)으로 belief greedy보다 높음 | 적중률은 점수 순 정렬과 거의 같음 (채하님 지적) |
| 12 | 학습량을 10배로 늘려도 동일 | 10배 학습 시 1.147로 개선됐으나 여전히 열세 | 실제 수치에 맞춤 (지호님 지적) |
| 15 | 오염이 클 때 결론 오류 감소 — 보험 구조 | 오염 수준과 무관하게 큰 손실을 회피 — 단, 94%에서는 점수 미사용이 우수 | 94%에서 점수 미사용이 더 낮음 (채하님 지적) |
| A3 | 판정이 달라진 비율 | 판정이 달라진 개수 | 단위 오기 (채하님 지적) |
| 11–15, A1–A3 | 그래프 묶음 표기 없음 | 각주에 그래프 종류와 묶음 범위 표기 | 쪽마다 수치가 다른 이유를 밝힘 (지호님 지적) |
