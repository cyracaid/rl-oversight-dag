# Router interjection timing: confirmation and benchmark trials, v1

Protocol frozen before the run: `ROUTER_INTERJECTION_CONFIRM_PROTOCOL.md` (commit 08ffc03).
Synthetic study: `router_interjection_confirm.py`, output `runs/router-interjection-confirm-v1/`.
Benchmark trials: `router_whowhen_trial.py`, `router_when2speak_trial.py`, outputs in `runs/`.
Figure: `figures/router_interjection_confirm_v1.png`.

## 1. Confirmation on 500 fresh synthetic projects per setting

Primary outcome: wrong conclusions per project, cost 0, budget 8. Holm correction over 15 tests.

| Hypothesis | owners differ + drift | owners differ | independent |
|---|---|---|---|
| H1 structure (gain_now − confidence) | **−1.092** [−1.214, −0.968] | **−0.848** [−0.966, −0.732] | **−0.692** [−0.804, −0.584] |
| H2 time weighting (+time − gain_now) | **−0.132** [−0.180, −0.084] | −0.070 [−0.126, −0.016] | **−0.096** [−0.136, −0.056] |
| H3 cross-project history (+history − gain_now) | −0.002 [−0.046, +0.046] | +0.022 [−0.030, +0.074] | −0.004 [−0.048, +0.040] |
| H4 history on top of time | −0.012 [−0.066, +0.042] | −0.006 [−0.070, +0.056] | +0.016 [−0.028, +0.058] |
| H5 within-project owner (+owner − gain_now) | +0.046 [−0.012, +0.104] | +0.040 [−0.016, +0.094] | +0.056 [+0.008, +0.102] |

Bold = significant after Holm. Against the expectations written in the protocol:

- H1 held in all settings, as expected.
- H2 held in drift and, unlike v1, also in the independent setting; in owners-differ it is
  nominally significant (p = 0.014) but not after Holm. Time weighting is the robust part of the
  "anticipatory" signal, not a drift-only effect.
- H3 failed. The prediction that cross-project owner history helps where owners differ was wrong:
  all three differences are within ±0.03 of zero.
- H5: no significant effect after Holm; the direction is harm in every setting, as in v1.

Secondary (cost 0.25 per false alarm, descriptive): the same ordering. History lowers false
alarms a little (drift: 0.68 vs 0.79 per project with time weighting) but the net change stays
within ±0.04.

Why history does not help here: with owner offsets of sd 0.8 and a 15–25% revealed-error rate,
three earlier projects give each owner about 40 items and one or two revealed errors. The estimate
is too noisy to reorder items that the item's own confidence score already separates. This is a
property of the simulator's parameters; a team with larger, stable differences between people
could behave differently.

## 2. Real-data check: triage_bench (sleep review queue, restricted data, aggregates only)

`triage_bench/run_belief_queue.py` reran on the local data and reproduced the committed
`outputs/belief_queue.json` exactly. Within the M4 block (885 candidates, 11 confirmed errors), an
adaptive per-participant belief found 3 errors in 200 reviews, a static prior from other
participants' density found 4, queue order 0. The type rule ("M1 first") reaches 83.8% recall at
200 (committed `CEILING.md`). Same picture as the simulator: the item-type / structure prior
carries the signal; learning a person's reliability from reviews inside the same dataset does not
add to it. With 11 positives this is weak evidence. The queue has no time axis, so time weighting
cannot be tested here.

## 3. Who&When (ICML'25, MIT): online single alert on failed multi-agent logs

181 usable logs (126 algorithm-generated, 55 hand-crafted). The observer reads a log step by step
and may raise one alert; "timely" = at the labelled decisive step or up to 2 steps later.
No model calls: a keyword suspicion score stands in for a step judge. 5-fold cross-validation.

| Policy | timely | early (false alarm) | no alert | preventable share |
|---|---:|---:|---:|---:|
| random step | 0.260 | 0.359 | 0 | 0.193 |
| confidence (suspicion) | 0.254 | 0.602 | 0.099 | 0.235 |
| gain_now (× share of run left) | 0.260 | 0.646 | 0.066 | 0.235 |
| gain_now + speaker history | 0.204 | 0.315 | 0.425 | 0.187 |

- The harness works, but a keyword score is barely better than a random step (exact-step hit 0.17
  vs 0.08). Most alerts come too early. On the hand-crafted logs (median 33 steps) nothing beats
  random. This benchmark needs a real step judge (an LLM call per step) before it can rank policies.
- Speaker history (who tends to be the decisive agent, learned on other folds) halves early false
  alarms (0.65 to 0.32) but stays silent on 43% of logs, so preventable share falls
  (−0.048 [−0.088, −0.009]). With a false-alarm cost of 0.25 (not tuned for) it would come out
  ahead: 0.187 − 0.25 × 0.315 = 0.108 vs 0.235 − 0.25 × 0.646 = 0.074.
- Escalation (suspicion rising over two steps) never changed a decision.

## 4. When2Speak (Duke, CC BY 4.0): speak or stay silent in group chat

Validation 21,788 / test 21,687 examples, SPEAK base rate 12.9%. Logistic regression fit on
validation. Speaking budget = base rate.

| Features | precision = recall at budget |
|---|---:|
| snapshot cues (question, help request, uncertainty, disagreement) | 0.203 |
| snapshot + trend (unanswered questions piling up, rising uncertainty) | 0.192 |
| tf-idf of last two turns | 0.312 |
| tf-idf + trend | 0.311 |

Trend features do not help (−0.012 [−0.022, −0.002] and −0.001 [−0.009, +0.006]). In
conversation, *what is being said now* carries the signal; hand-built escalation features add
nothing. Recall 0.31 at the base-rate budget leaves 69% of needed interventions missed, so a
learned or LLM speak/silent model is needed here too.

## 5. Public Jira Dataset: not run

The best-fitting benchmark (Montgomery et al., MSR'22, Zenodo 10.5281/zenodo.5882881, CC BY 4.0):
real issue dependency links, timestamps, anonymised assignees, later reopen / slip outcomes. Not
run: the 5.8 GB archive plus a restored MongoDB needs tens of GB, and the machine has about 6 GB
free. Planned replay: per project-week budget k; P(problem) from text and history; reach = issues
transitively blocked; outcomes = reopen, priority raised to Blocker, missed due date; metrics =
precision@k, lead time, reach-weighted harm prevented, false alarms per 100 events.

## What to tell the Router design

1. Rank possible problems by "probability × conclusions it can still reach", not by how wrong one
   item looks. Robust in every synthetic setting (−0.7 to −1.1 wrong conclusions per project).
2. Prefer warnings whose consumers are about to build on them (time weighting). Confirmed on fresh
   projects, including with independent errors.
3. Do not count on per-person reliability, from this project or from earlier ones, to decide
   when to speak. It did not help in the simulator, on the real sleep queue, or on Who&When at
   zero false-alarm cost. Its one benefit is fewer false alarms, which matters only if
   interruptions are costly.
4. The conversational half (should I speak at this turn) and the step judge both need a model;
   cheap cues reach only 0.2–0.3 precision. Neither public benchmark can be passed with rules.

## Note on source hashes (added 2026-12-16)

After this run `main` moved the graph generator to `role3 improvement/`, and one path constant in
`router_interjection_sim.py` was changed to match. The sha256 recorded in
`runs/router-interjection-confirm-v1/results.json` is that of the file before the change
(`git show 3397591:experiments/router_interjection_sim.py`). `python3
experiments/router_interjection_headroom.py --gate-only` recomputes the 15 rows of section 1 from
the current files and matches them.
