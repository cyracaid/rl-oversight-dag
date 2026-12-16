# When should a project agent interject? Synthetic timing study, v1

Code: `experiments/router_interjection_sim.py`. Tests: `experiments/test_router_interjection_sim.py`.
Saved output: `runs/router-interjection-v1/` (`results.json` with source hashes, `run.log`).
Run: `python3 experiments/router_interjection_sim.py --out runs/router-interjection-v1` (about 5 minutes).

Synthetic only. No participant data. Motivation: a SciForge Project Router that speaks up in a group
chat under a limited interruption budget, including anticipatory "gut feeling" warnings
(arXiv:2604.24527 frames intuition as a discounted, anticipatory risk signal that regulates
behaviour rather than being optimised).

## Setup

- Graph: the 80-node spike DAG from `role3 improvement` (named `role3_dag_implementation_v2` when this
  was run; type error rates, 0.6 edge
  propagation, sinks = last layer). Items finish layer by layer over about 12 steps.
- New relative to the review environment: time. An item that finishes on a wrong parent inherits
  the error and keeps it, even if the parent is fixed later. Waiting therefore costs.
- Owners: 6 members, latent logit offset with sd 0.8. Two members drift (+0.10 logit per step).
  These are assumptions, not estimates.
- Agent: at most one interjection per step and 8 per project. Catch probability 0.9.
- Outcome: wrong sinks at the end. With `cost=0.25`, each false alarm adds 0.25.
- Thresholds tuned per policy on development projects 1000–1099, applied unchanged to test
  projects 2000–2299. Paired bootstrap over test projects, seed 20261216, 4000 resamples.
- The constants of the anticipatory signals (escalation +0.7, gamma 0.8, floor 0.3) were fixed before
  this run and not tuned.

## Results (test projects, lower is better, cost = 0)

| Policy | drift + owner | owner only | independent |
|---|---:|---:|---:|
| silent | 7.403 | 6.803 | 6.217 |
| reactive (visible failures only) | 6.260 | 5.587 | 4.867 |
| confidence | 3.847 | 3.137 | 2.360 |
| gain_now | 2.643 | 2.010 | 1.543 |
| gain_now + owner | 2.680 | 2.087 | 1.617 |
| gain_now + escalation | 2.633 | 2.017 | 1.587 |
| gain_now + time | 2.423 | 1.917 | 1.493 |
| gain_now + escalation + time | **2.417** | 1.913 | 1.487 |
| gain_now + owner + time | 2.463 | **1.883** | **1.480** |
| anticipatory (all three) | 2.497 | 1.920 | 1.497 |

Single-signal effects versus gain_now (mean difference, 95% CI):

| Signal | drift + owner | owner only | independent |
|---|---|---|---|
| time | −0.220 [−0.293, −0.150] | −0.093 [−0.167, −0.017] | −0.050 [−0.107, +0.010] |
| escalation | −0.010 [−0.033, +0.013] | +0.007 [−0.010, +0.023] | +0.043 [−0.017, +0.103] |
| owner | +0.037 [−0.030, +0.103] | +0.077 [+0.000, +0.153] | +0.073 [+0.007, +0.140] |

With a false-alarm cost of 0.25 the ordering is the same. In the independent setting, anticipatory
is no better than gain_now (+0.037 [−0.058, +0.133]) and gain_now + owner is worse (+0.115).

## What this shows

1. Structure matters most. Weighting an item's error probability by the conclusions it can still
   reach (gain_now) beats a confidence threshold by 0.82–1.20 sink errors in every setting.
   Waiting for visible failures recovers only 1.1–1.4 of the 6–7 errors a silent agent leaves.
2. Of the anticipatory signals, only the time weighting helps: favouring items whose consumers
   finish soon. Its effect grows with drift (−0.22) and is not significant without owner effects.
3. The owner signal (empirical-Bayes owner offset from this project's own reviews) does not help
   and is mildly harmful, even when owners really differ and drift. With at most 8 reviews per project,
   the owner estimate is too noisy, and re-scoring earlier items from it adds false alarms.
4. Escalation (two recent flags for the same owner) has no measurable effect at this budget: two
   flags for one owner within 6 steps rarely happen.
5. The full anticipatory policy is beaten by gain_now + escalation + time in the drift setting
   (+0.080 [+0.013, +0.147]). Adding all signals is not better than choosing the useful one.

## Limits

- Synthetic simulator written for this question; drift and owner effects are put in by design.
  The result says what can help *if* real projects behave like this, not that they do.
- Ten policies are compared per setting without multiplicity correction; treat CIs near zero
  as inconclusive.
- Owner learning uses only within-project reviews. A cross-project owner history (as a Personal
  Router would have) might change result 3; not tested.
- No sealed confirmation set yet. Next: freeze this protocol, run fresh seeds, and replay real
  SciForge project task logs.
