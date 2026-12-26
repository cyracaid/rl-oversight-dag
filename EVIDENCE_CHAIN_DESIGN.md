---
title: "Designing the Review Layer of an Evidence Chain"
layout: default
---

# Designing the Review Layer of an Evidence Chain

<p><b>Language:</b> <b>English</b> · <a href="https://cyracaid.github.io/rl-oversight-dag/EVIDENCE_CHAIN_DESIGN_CN.html">中文</a></p>

> Single synthesized document · STA3145 RL group project · SciForge AI4Science · 2026-11-09
> Repo: https://github.com/cyracaid/rl-oversight-dag
>
> This is the one document. It replaces the scattered proposals as the design view of the evidence chain. Narrative details still live in `PROJECT_EN.md` / `PROJECT_KO.md` / `PROJECT_CN.md`. Build numbers live in `IMPLEMENTATION_SPEC.md`.

---

## 0. What we are designing, in one page

SciForge stores a research evidence chain: claims point to evidence, evidence points to dataset versions and analysis runs, conclusions sit at the top. Humans review some of it. Machines do the rest. Today that review is first-come, first-served, or "whoever shouts loudest." Two facts make that a bad policy:

1. **Errors cluster by type.** In our own sleep-research data (13,990 rows, 237 participants), 76% of human corrections are one type (`order_error`).
2. **Unreviewed errors travel.** A wrong timestamp becomes a wrong SOL, becomes a wrong sleep-efficiency, becomes a wrong conclusion. The harm appears at the top of the chain, not where the mistake was made.

So we design a **review layer** for the evidence chain: an RL suggester that, under a finite human budget, ranks *which node to inspect next* so that fewer errors reach a conclusion. The suggester never stamps anything. Humans do.

This document is the design of that layer — architecture, math, what we have already measured, what is still unverified, and how it lands in SciForge.

---

## 1. Architecture: three layers, one chain

```
┌──────────────────────────────────────────────────────────────┐
│  FRONT END  —  how a review actually happens                 │
│  highlight-and-ask on code / diary row / claim               │
│  produces: review traces, questions, comments (NOT receipts) │
└──────────────────────────┬───────────────────────────────────┘
                           │ traces (who looked at what)
                           ▼
┌──────────────────────────────────────────────────────────────┐
│  REVIEW LAYER  —  this project                               │
│  GNN / greedy / threshold suggester                          │
│  input: evidence DAG + confidence + remaining budget         │
│  output: ranked "review these nodes next" (read-only)        │
│  never stamps, never edits a node, never writes a receipt    │
└──────────────────────────┬───────────────────────────────────┘
                           │ human clicks "verdict"
                           ▼
┌──────────────────────────────────────────────────────────────┐
│  BACK END  —  SciForge evidence chain (already designed)     │
│  Evidence DAG + human-review receipts + audit (append-only)  │
│  machine never stamps; comments ≠ receipts                   │
└──────────────────────────────────────────────────────────────┘
```

**Design rule inherited from SciForge, not invented by this project:** the machine does not stamp. The suggester is a **read-only advisor**. A review becomes a receipt only when a human records a verdict.

---

## 2. The evidence chain, formally

A finite DAG $G = (V, E)$. Each node $v$ has:

| Field | Type | Source |
|---|---|---|
| `type` | one of K error/skill types | SciForge node kind + our type taxonomy |
| `confidence` | [0,1] | node field if SciForge has one (**unconfirmed**); else a pipeline score |
| `downstream influence` | \|sinks reachable from v\| | computed on the DAG |
| `reviewed` | {0,1} | receipt exists or not |
| true state $X_v \in \{0,1\}$ | 1 = correct | environment only; **never a policy feature** |

Sinks = conclusion nodes. A **sink error** is a conclusion node with $X_v = 0$ at the end of an episode.

**Edges that propagate errors:** `derived_from`, `supports`.
**Edges that do not:** `contradicts` (a contradiction is a relation, not an infection).

**Causal propagation** along $(u,v)$, weight $w_{uv} \sim U(0.5, 1.5)$:

$$
P(X_v = 0 \mid X_u = 0) = 1 - \exp(-\lambda\, w_{uv}), \qquad \lambda = 0.8 \text{ (synthetic)} \;\; 0.9 \text{ (real pipeline)}
$$

**A review is not a causal intervention.** It clears $v$'s own (source) error only; an error inherited from a still-wrong parent remains until that parent is fixed. If the reviewer catches it (`P_catch = 0.9`), descendants are recomputed. See `experiments/SEMANTICS_AUDIT.md`.

**Types are heavy-tailed.** Real 75-correction file: 76% `order_error`. Synthetic: Zipf $p_t \propto t^{-1.2}$ mapped into $[0.02, 0.40]$. Real pipeline: `order_error` 0.35/node, then the other correction types.

---

## 3. The review layer as an MDP

Sparse, delayed reward. Not a bandit (v1 was; it lost).

| | Definition |
|---|---|
| State | belief over the hidden error state: per node (type, confidence, downstream influence, reviewed?, flagged?, posterior P(error)) + remaining budget. The posterior is a particle filter (`experiments/belief.py`) updated after every review outcome; the true state is never a feature |
| Action | choose the next node to review, or STOP |
| Transition | review = do$X_v := 1$; recompute downstream |
| Reward | terminal $r_T = -\#\{\text{sink errors}\}$ |
| γ | < 1 (early upstream review is worth more) |

**Budget as a CMDP** (formal; naive implementation failed — see §7):

$$
\max_\pi \min_{\lambda \ge 0} J(\pi) + \lambda\,(B - C(\pi))
$$

**Information-gain alternative** (not yet run): $R = \alpha \Delta H_v - \beta\,\mathrm{Cost}(v)$.

**Two greedies, never to be confused:**

- **Belief greedy (deployable baseline).** Each step pick the node with the largest *expected* drop in sink errors under the current belief; feed the review outcome back into the belief. It reads only structure, edge probabilities, calibrated confidence and its own review outcomes. This is adaptive greedy in the sense of adaptive submodularity (Golovin & Krause 2011) and is **the baseline a learned policy has to beat**.
- **Oracle greedy (ceiling only).** Same step rule, but on the *true* error state. Not a policy. Earlier versions of this document reported it as "greedy"; those N=500 numbers were oracle numbers.

---

## 4. What the layer must not do (boundaries)

1. No auto-verdict. A suggestion is a ranking.
2. Read-only on the DAG. Append-only on the audit log, and only of *that a suggestion was shown*, if the chain owner allows it.
3. No comment bodies in the feature vector. Receipts store references, not prose.
4. Real raw data (13,990-row RDS, 75-row CSV) never enters git and is never handed whole to an agent. Summary numbers only.

---

## 5. Evidence the layer works (already run; AI agent; unreproduced)

All numbers are sink errors, lower is better. Tables from different settings are **not comparable across the table border**.

### 5.1 Motivation: errors cluster (real 75 corrections)

`order_error` = 57/75 = **76%**, entropy 0.612, p < 0.0001. The old 85.1% was 57/67 (8 unlabeled rows) — fixed 2026-11-09.

### 5.2 V1 bandit: a reported negative result

Threshold 2.81 beats tabular Q-learning 3.38. Diagnosis: per-item review flattens the graph; 76% single type collapses the optimum into a static rule. **This is why the layer must be sequential and graph-aware.**

### 5.3 After the reframe: active node selection (N=80)

| Method | sink errors | Status |
|---|---|---|
| No review | 5.90 | floor |
| Confidence threshold | 2.30 | strong static |
| Structural greedy | 1.80 | static heuristic |
| **Belief greedy (adaptive, deployable)** | **0.85** | **strongest deployable policy** |
| REINFORCE (MLP) | 1.60 | preliminary |
| PPO (MLP) | 1.35 | preliminary |
| GNN + REINFORCE (static state) | 1.51 ± 0.41 | does not beat belief greedy |
| GNN + REINFORCE (observed state) | 1.68 ± 0.56 | does not beat belief greedy |
| DQN | 5.05 (degenerate) | control |
| CMDP soft budget (naive) | 2.15 | open problem |
| Oracle | 0.00 | ceiling |

GNN scorer: 1-layer message passing, child→parent aggregation, H=32, following Mattick et al. (arXiv:2310.00112). Rows above come from `spike_active_selection.py` and `rl_gnn_multiseed.py` on seeds 1–20. Those 20 graphs are easier than average; use the held-out table below for comparisons.

**Held-out, paired (200 unseen graphs, same graph and same catch-randomness stream for every policy; `gnn_vs_greedy_table.md`):**

| policy | sink errors (95% CI) |
|---|---|
| conf threshold | 1.41 ± 0.25 |
| structural greedy | 1.45 ± 0.22 |
| **belief greedy** | **1.14 ± 0.20** |
| GNN static state | 1.56 ± 0.29 (over 5 training seeds) |
| GNN observed state | 1.56 ± 0.15 (over 5 training seeds) |

Paired differences: GNN observed − static = −0.00 ± 0.08; GNN observed − belief greedy = **+0.42 ± 0.15**; GNN static − structural greedy = +0.11 ± 0.16.

Reading: (1) the static-state GNN could only learn a fixed ranking; giving it the review outcomes did not help this 1-layer GNN with a terminal-only REINFORCE signal. (2) A deployable model-based adaptive greedy beats every learned policy we have. (3) On unseen graphs the confidence threshold is as good as structural greedy, so the "22% from structure" claim does not hold off the 20 legacy graphs. The RL question is now: can a learned policy beat belief greedy, for example when the belief model is misspecified?

### 5.4 Ablation: the confidence signal is the bottleneck

| Condition | mean | Meaning |
|---|---|---|
| noise | 3.78 | destroy the signal → RL worse than a static threshold |
| normal | 1.38 | matches multi-seed mean |
| oracle (true error revealed) | 0.72 | nearly the ceiling |

**Do not keep tuning the policy. Invest in the confidence signal.** The scheduler is already good enough; the predictor sets the ceiling. This is the X-factor of the talk.

Worst seed of 3 (HealthBench worst-of-n lens; `rl_ablation.py`): normal 1.95 / noise 5.20 / oracle 0.80. A noisy signal hurts the tail more than the mean.

### 5.5 Scale: N = 500, three graph families

Heuristics, not RL (`runs/expert-scaling-v1/results.json`, `part_c`; every policy replays the same catch stream; 200 seeds, 1001–1200; the 5-seed `scale500_table.md` is retired):

| family | no review | threshold | hub | belief greedy (deployable) | oracle greedy (reads truth) |
|---|---|---|---|---|---|
| modular | 35.280 | 10.160 | 27.520 | 12.800 | 4.140 |
| scale-free (BA) | 82.955 | 29.775 | 40.495 | 26.240 | 13.440 |
| sparse (ER) | 44.080 | 21.655 | 38.980 | 23.395 | 10.090 |

Random ≈ no review. Paired difference, threshold minus belief greedy (positive favours belief greedy): scale-free +3.535 [-1.901, 9.560], sparse -1.740 [-2.925, -0.585], modular -2.640 [-3.460, -1.905]. So belief greedy is not shown to beat the threshold on any family: not separated on scale-free, worse on sparse and modular. The 5-seed table that showed a large scale-free win did not survive 200 seeds. In the 5-seed run the threshold ranged 6–76 on scale-free. The old "95% down" was the oracle. Any learned policy must beat **the better of the threshold and belief greedy**, not the oracle.

### 5.6 Real sleep-pipeline DAG (N=21) — the application-value table

Encoded from splsleep SCHEMA: diary leaves → diffs → SOL/WASO/TST/TIB/SE → validity/conclusions.

| policy | sink errors |
|---|---|
| no review | 2.12 |
| **conf threshold** | **0.50** |

On *our actual lab pipeline today*, a calibrated threshold nearly clears conclusion errors. The 500-node result is for when the evidence graph is large. This 21-node result is for our data now.

### 5.7 Controls (advantage is not baked in)

Shuffle errors → advantage gone. Flatten graph → advantage gone. Noise conf → RL worse than a threshold. The advantage comes from clustering + propagation.

---

## 6. Evaluation philosophy (HealthBench + BioBasicsBench, applied to this chain)

Two OpenAI everyday-science benchmarks are the philosophy precedents, not scheduling precedents.

| | HealthBench (2025-05) | BioBasicsBench (2026-11-06) | Ours |
|---|---|---|---|
| Question | Is this health reply good enough by physician rubrics? | Can the agent read raw wet-lab evidence and know when it does not support a conclusion? | Where should finite attention go first on a dependent evidence chain? |
| Human standard | 262 physicians, 48k criteria | Ligo + external PhD, partial-credit rubrics | 75 corrections (27 consensus / 48 agree) |
| Failure mode they showed | — | assumption overrides a control; contradictory observations discounted; miscount | 76% `order_error`: a familiar time-order assumption overrides recorded timestamps |
| What we adopt | meaningful / trustworthy / non-saturated; worst-of-n | partial-credit receipts; error detection as a first-class skill; "evidence cannot support this conclusion" as an action; three-round review | — |
| What we add | — | — | budgeted sequential review over a DAG; delayed conclusion penalty |

**Talk line:** OpenAI's wet-lab agents fail by letting an assumption override a control. Our sleep-pipeline errors fail the same way. The review layer exists because that failure is systematic. Their grading signal is the bottleneck our ablation found — improve the signal, not the policy.

**Do not copy:** 262-physician crowdsourcing; wet-lab images; 18,500 frontier-model evaluations; LLM-as-grader of open-ended text.

---

## 7. Related work, compressed

Each ingredient exists. The combination does not (we did not find it).

| Ingredient | Precedent |
|---|---|
| Learning to defer | Mozannar & Sontag ICML 2020; FALCON arXiv:2604.00904 (closest: fatigue + budget + PPO-Lagrangian, no graph); SLTD arXiv:2109.06312; Reid et al. arXiv:2409.20489; KL-PBD arXiv:2610.15128; Oversight arXiv:2606.08919 (flat actions) |
| Budgeted / delayed bandits | Bandits with Knapsacks FOCS 2013; Delayed Feedback ICML 2013 |
| Error cascades | Data Cascades CHI 2021; Finkel EMNLP 2006; From Spark to Fire arXiv:2603.04474; DN-ILDL arXiv:2405.16474 |
| Budget + node selection | WS-option arXiv:2502.05537 |
| GNN + RL node selection | Mattick arXiv:2310.00112 |
| Everyday-science eval philosophy | HealthBench 2025-05; BioBasicsBench 2026-11-06 |
| Class bias in deferral | Too Much of the Same arXiv:2608.28050 ↔ our 76% single type |

**Closest scheduling precedents we differ from:** Oversight (flat action trajectories) and WS-option (budget + node selection in influence maximization). We differ by **dependency-graph error propagation + sparse delayed reward**.

---

## 8. Verification status (do not present as established)

**Checked:** citations against abstracts; Section 5 percentages against tables; real-data numbers recomputed 2026-11-09 (13,990 / 237 / 75 / 76%).

**Not checked — teammates own these:**

1. Every simulation number, learning curve, shuffle/flatten control.
2. Simulator design (graph build, clustering, greedy, hyperparameters); why no-review differs across tables (5.62 vs 5.90).
3. "No direct precedent" — search again; say "we did not find one."
4. Full texts of cited papers.
5. GNN vs belief greedy: belief greedy wins by 0.42 ± 0.15 on 200 held-out graphs. Belief greedy assumes the confidence model and edge probabilities are known exactly; test it under misspecification before treating it as an upper bound for deployable policies.
6. GNN + PPO not converged (~5.60).
7. Dual-critic CMDP not built (naive 2.15 with a fixed seed; 4.85 unseeded).
8. Belief greedy assumes the confidence model and edge probabilities are known exactly; misspecification was tested on the development set in boundary-full-v1 (see 10b). The independent confirmation set (seeds 2000-2199) has since been run on 2026-11-24: matched marginal 0.885 vs GNN 1.262, GNN − marginal +0.377 [+0.255, +0.510]; signal gate under corruption −1.420 [−1.695, −1.150]. The gate's scope was then measured directly on 200 fresh graphs (seeds 3000-3199, `role2_규리/results/corruption-v1/`): local corruption is only detected near p·|shift| ≈ 0.75-1, a rank-preserving global −1 shift trips the gate on 195/200 graphs and costs +1.82 [+1.63, +2.03] errors versus simply trusting them, and positive shifts that mask real errors are never detected (0/200 at +3, +3.21 [+2.94, +3.48] errors). The obvious repair — replacing the prior fallback with a rank-restored hypothesis and probing before committing — was pre-registered (`role2_규리/PREREGISTER_VERIFY.md`) and failed on 200 further fresh graphs (seeds 3200-3399, `role2_규리/results/verify-v1/`): it removes the false-alarm cost (−0.015 [−0.055, +0.025] versus trusting on the −1 shift) but ends worse than trusting in 5 of the 13 cells it fires on, and its trigger still fires on harmless +3 shifts (195/200). The decision variable was then moved from a global statistic to the node: a pre-registered per-node mixture posterior (`role2_규리/PREREGISTER_SHRINK.md`, one scalar π fitted only on 70000–70029) passes all four frozen predictions on 200 further fresh graphs (seeds 3400–3599, `role2_규리/results/shrink-v1/`) — +0.105 [+0.040, +0.175] versus trusting on the rank-preserving −1 shift, and **−0.370 [−0.520, −0.235]** where real errors are masked at +3, the first repair that beats plain trust there; clean cost +0.005 [−0.025, +0.040]. Its boundary is just as sharp: a harmless *global* upward shift is read as "clean nodes were pushed up", the true errors drop from rank 5.6 to 9.4, and the policy loses +0.72 [+0.57, +0.88]. Node-level posteriors identify *which* node moved, not *whether the whole graph did* — and masking still leaves +2.72 [+2.45, +3.01] errors above oracle. The next repair therefore moved the decision variable up one level: a pre-registered two-level model (`role2_규리/PREREGISTER_SCOPE_V2.md`) competes "nothing moved" (q = 0) against "a fraction q of the 80 nodes moved by one shared δ", one δ per graph as the generator does, with p0 = 0.20 fitted only on 70000–70029. On 200 further fresh graphs (seeds 3600–3799, `role2_규리/results/scope-v1/`) all six frozen predictions hold: harmless global +3 costs +0.005 [+0.000, +0.015] versus trusting (shrink: +0.81), +2 costs +0.010, clean +0.005, and the 112-cell mean falls from trust 1.303 through shrink 1.266 to **1.203**; at a full −4 shift the posterior undoes δ and lands on the clean oracle (0.94 versus trust 3.86, shrink 2.92). The cost was declared in advance: a masked graph is indistinguishable from a clean one by scores alone, so q = 0 wins and shrink's masking gain is given back (+0.325 [+0.195, +0.470] worse than shrink, still no worse than trusting at −0.035). 45 of 112 cells beat trusting and 55 are worse, none by more than +0.06. That model's own boundary was then measured on 100 further fresh graphs (seeds 3800–3899, `role2_규리/results/scope-robust-v1/`, frozen in `role2_규리/PREREGISTER_SCOPE_ROBUST.md`, nothing refitted): with the shift off the grid (±1.6, ±2.37, ±3.6) the MAP cell still picks the neighbouring δ (mean |δ error| 0.174; map_q 0.991 at full coverage), large negative shifts keep their gain (−2.12 versus trusting, and scope beats shrink on all 12 off-grid cells for a mean −0.57), large positive shifts cost nothing (−0.025, where shrink loses +0.45/+0.72), clean cost 0.000. With two deltas at once — source and sink moved by different amounts, 8 cells — the pre-registered prediction failed: scope was predicted to be worse than shrink and is not, scope − shrink = −0.016. The honest reading is that neither single-delta family recovers there: trust 2.15, shrink 1.89, scope 1.87, and the model says so itself (mean map_q 0.169). Frozen verdict: partial success, with the guess "shrink wins on two deltas" withdrawn. Every run in this chain also held the reviewer hit rate at 0.90; a pre-registered sweep (`PREREGISTER_P_CATCH.md`, seeds 4000–4199, `role3 improvement/outputs/p-catch-v1/`) keeps the rule's direction at 0.60/0.75/0.90/1.00 (+0.255 [+0.150, +0.375] … +0.530 [+0.370, +0.705], every interval excluding zero) and inverts the predicted size trend — the lead is largest when reviewers are most reliable.
9. SciForge: confidence field on nodes; real graph size / edge types.
10. Consensus / Hard split (27 / 48) — labels exist, evaluation not run.
11. BestReject (arXiv:2409.20489) = our calibrated threshold — claim dropped as unverified.

---

## 9. Landing in SciForge (phased; no dates yet)

1. **Offline.** Synthetic DAG + exported de-identified evidence DAG. Suggester vs sort-by-confidence. No app integration, no change to stamping.
2. **Read-only suggestion.** Next to the review interface: "inspect these nodes first" + reasons (downstream influence, error likelihood, type cluster). Human may ignore.
3. **Receipt handshake.** To log "was this review suggestion-followed," the evidence-chain owner (郑心) decides the field. This design does not pre-decide.

**Front-end tool (separate workstream, same chain):** highlight-and-ask on code / diary rows / claims, with an inline branch that keeps context and leaves collaborator notes. That tool produces the *traces* this layer consumes. It is not this course's RL deliverable; it is the采集层 of the same chain.

---

## 10. What "done" looks like for this layer

A teammate can, from this repo, without the real RDS/CSV:

1. Reproduce the four figure families (`results_bar`, `ablation_conf`, `scale500`, `real_pipeline`).
2. Reproduce the bandit negative result (threshold beats Q-learning).
3. Reproduce `gnn_vs_greedy_table.md` (static vs observed GNN vs belief greedy on 200 held-out graphs), or update every table if it moves.
4. Point at the three boundaries and say "the machine does not stamp."

A professor can ask "why not just the threshold" and get: the threshold cannot see the graph; deployable belief greedy shows the graph has value at N=80 (held-out graphs, 1.14 vs 1.41). At N=500 that is not shown: on 200 seeds belief greedy does not beat the threshold on any family (§5.5), and the N=500 evidence is `marginal` over `confidence` in `dag_role3` (`experiments/EXPERT_SCALING_V1_FINDINGS.md`). Our GNN does not beat belief greedy yet. The ablation says invest in the signal.

A reviewer can ask "is this just FALCON on a graph" and get: FALCON has no error propagation, no delayed sink penalty, no dependency graph; our naive CMDP on this graph *fails*, which is why we did not claim FALCON's recipe as a win.

---

## 10b. The RL-improvement programme and the boundary results (development set)

The course paper reports the gap between learned policies and belief greedy, and explains it.
**Closing that gap is SciForge-side work**, not the course team's: it needs their data and their
review budget, and it is a research programme rather than a course deliverable.

**Results currently relied on:** `boundary-full-v1` (2026-11-12, run by the user; raw records in
`runs/boundary-full-v1/`, verification in `experiments/BOUNDARY_FULL_V1_INTERPRETATION.md`). Primary
metric: residual sink errors after a 16-review budget, lower is better; N=80, training seeds 1-5, 200
development graphs (graph seeds 1000-1199), common random numbers, 10,000 crossed bootstrap draws.

| policy (matched) | mean sink errors | vs belief greedy | 95% CI |
|---|---:|---:|---|
| confidence threshold | 1.440 | +0.340 | [+0.200, +0.495] |
| belief greedy | 1.100 | 0 | - |
| 2-step greedy | 1.020 | -0.080 | [-0.160, -0.010] |
| REINFORCE / static | 1.517 | +0.417 | [+0.161, +0.766] |
| REINFORCE / observed | 1.709 | +0.609 | [+0.404, +0.829] |
| BC | 1.201 | +0.101 | [+0.007, +0.197] |
| BC + FT (no KL) | 1.525 | +0.425 | [+0.240, +0.650] |

**Reading.**
- No learned policy beats belief greedy; two-step planning gives a small gain (about 7.3%).
- BC did not pass the pre-registered near-parity criterion (upper bound +0.197 exceeds the +0.10 margin), so
  **"imitation alone matches the teacher" cannot be claimed**.
- Unregularised REINFORCE fine-tuning hurts: BC+FT minus BC = +0.324, CI [+0.129, +0.568]; worse than the
  matching BC in all 7 conditions and for every training seed. This contrast **cannot by itself identify** the
  cause (credit assignment, exploration, learning rate, optimisation or distribution drift).
- Under model misspecification (propagation odds x0.5/x2, confidence logit +/-0.5, catch 0.7) belief greedy stays
  best or near-best in all six conditions. Dropping catch to 0.7 roughly doubles errors for every policy
  (greedy 1.10 to 2.35); known vs unknown shift differ little (2.350 vs 2.345), which does not show that
  identifying reviewer ability has no value.

**Superseded earlier table.** The 2026-11-10 preliminary table (BC 1.14, KL 0.5 fine-tuning 1.15, 3 seeds)
conflicts with the saved JSON and was marked inadmissible in the pre-registration; it is **removed from this
section and must not be cited**. The earlier attribution of the gap to credit assignment is withdrawn too. KL
fine-tuning is a separately listed exploratory intervention and is not reported as a conclusion here.

**Limits.** The independent confirmation set (graph seeds 2000-2199) has now been run on 2026-11-24 and the
confidence study replicated (see 10b); a 10× compute control narrows but does not remove the GNN–marginal gap
(+0.262 [+0.165, +0.365]); planner intervals
resample graphs only; five training seeds; the synthetic DAG does not test semantic verification of real
sleep claims, evidence availability, judgement reliability or cost.

**Open items for SciForge.** (1) the one-step value `gain(i)` as a feature; (2) trust-region size and early
stopping; (3) broader misspecification (drifting type rates, etc.); (4) two-step planning is still not
confirmed on an independent set: freeze the candidate and matched condition first, then run on an unused range.

---

## 10c. What these results imply for the evidence and audit chain (hypotheses, unconfirmed)

These are design suggestions drawn from the development-set results, **not established conclusions**.

1. **Make the review recommender a deterministic belief ranking first.** The read-only suggestion phase in
   Section 9 can use belief greedy; there is currently no evidence supporting a learned policy in the product.
2. **The chain must store what the belief needs:** a calibrated confidence per node, a propagation probability per
   edge, and the outcome of each review (flagged or not). This is Section 8 item 9 (does a node have a confidence field).
3. **Reviewer reliability is the first-order parameter.** Catch rate moves outcomes far more than the gaps between
   policies, so measure and record reviewer reliability first (multi-reviewer agreement, e.g. alpha/kappa), then
   worry about which node to review.
4. **Treat "flagged but unexplained by the model" as a first-class event.** The diagnostic `n_degenerate`
   (matched: greedy 0/200, BC 23/1000; confidence offset +0.5: greedy 6/200) hints at a missing edge or node, or
   systematically overstated confidence; it should escalate to a human and trigger recalibration. It is not a
   general particle-degeneracy metric and excludes the planner's hypothetical branches, so it is a lead only.
5. **Two-step planning stays out of the product for now.** The gain is small; the saved whole-condition wall
   time (220 s vs 28 s) covers all models and is not a per-policy speed ratio.
6. **Every suggestion carries provenance:** version, parameters, seed and source hash, so it can be replayed;
   Section 4 already allows recording the fact that a suggestion was shown.

---

## 11. File map (what lives where)

| Path | Role |
|---|---|
| `PROJECT_EN.md` / `PROJECT_KO.md` / `PROJECT_CN.md` | full narrative, three languages |
| `IMPLEMENTATION_SPEC.md` / `IMPLEMENTATION_SPEC_CN.md` | build-level constants, leakage rules, hyperparameters |
| `proposal_sciforge_en.md` | SciForge-shaped proposal |
| `presentation_outline.md` | slide-by-slide |
| `experiments/*.py` | every number's script |
| `experiments/*.png` | figures to embed |
| `延迟惩罚审查调度_文献调研/` (local, not all on repo) | long-form literature notes, HealthBench / BioBasics comparisons |

**Do not commit:** `*.rds`, `*.csv`, the 75-row file, anyone else's proposal.
