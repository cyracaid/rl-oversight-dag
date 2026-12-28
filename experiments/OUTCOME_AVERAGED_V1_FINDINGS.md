# Outcome-averaged rollout v1: fixed engineering gate failed

Completed and verified 192 actual-policy trees in outcome-averaged-v1-retry1:
12 reused six-node development graphs, two profiles, four seeds, budget three,
1024 particles, 128 sampled worlds and all candidates. Averaged method integrates
catch feedback conditional on each sampled world; sampled control shares world
indices and rollout posterior seed streams. Every actual feedback branch retains
particle updates and replans. No evaluator truth enters either chooser.

| Profile | Method | Expected errors | Gain vs particle greedy | 1024 gain retained | Better/equal/worse |
|---|---|---:|---:|---:|---|
| Normal | Particle greedy reference | .079947818 | baseline | — | — |
| Normal | Catch averaged | .080544883 | -.000597065 | negative gain | 8/26/14 |
| Normal | Matched sampled | .080581982 | -.000634164 | negative gain | 8/33/7 |
| Type | Particle greedy reference | .106564685 | baseline | — | — |
| Type | Catch averaged | .105939130 | .000625556 | 11.07% | 24/4/20 |
| Type | Matched sampled | .107442445 | -.000877759 | negative gain | 19/7/22 |

Gain = greedy minus policy terminal expectation; positive is better. Each row
averages 48 graph/seed cases from twelve graphs, not 48 independent graphs.
Differences within 1e-9 count as equal. Saved 1024 gains: normal .001047246422,
type .005650419294. Retention is ratio of aggregate means.

## Predeclared decision

FAIL. Both profiles had to retain >=50% of saved 1024 gain with <=8192 expected
simulated reviews in every case. Normal gain is negative; type retains 11.07%.
Compute bound passes (maximum averaged case 6080.253 reviews), but cannot offset
the failed benefit requirement. End this low-cost rollout branch. No sample,
threshold or guard retuning, additional RL training, longer-budget run, new
graph sweep or 80-node expansion follows automatically.

## What the comparison establishes

Averaging improves mean expectation relative to its matched sampled control by
.000037098 normal / .001503315 type. This improvement does not establish an
adequate practical advantage over particle greedy. It also does not demonstrate
estimator variance reduction empirically: a repeated independent search-stream
study at a fixed belief would be needed for that claim. Conditional averaging
does not remove particle-world sampling, posterior approximation or resampling
effects, and nonlinear action selection can still produce harmful switches.

Results are concentrated. Averaged normal graph-mean gain is +.009554987 on
32003, but -.010989857 on 32010. Type gains +.025520168 on 32002 and +.011917400
on 32008 are offset by losses -.014925485 on 32009 and -.014377672 on 32010.
These are descriptive observations, not cases to exclude or new tuning targets.

The expensive 1024 policy's earlier positive development means remain valid;
this study tests one cheaper design and fails its frozen gate. It does not prove
planning or RL can never help. Particle greedy remains the inexpensive baseline;
any renewed research needs a separately justified method and fixed protocol.
Reserved confirmation graphs 2000..2199 remain unused.

## Compute and timing

Mean expected simulated reviews: averaged normal 4874.277 / type 4642.990;
matched sampled control 4096 in both profiles. Mean posterior updates:
6055.759 / 5554.668 averaged, 4096 control. Mean posterior copies:
7975.759 / 7474.668 averaged, 6016 control. Integration costs extra branch
updates and copies, even though sampled-world count is unchanged.

Mean whole-feedback-tree seconds: averaged 1.042 / 1.091, control .784 / .860.
These are descriptive sequential tree-evaluation times, NOT deployment episode
latency or a controlled performance benchmark. Full runner time 182.36 seconds,
below its 1800-second limit. Do not compare these times directly with prior
separately executed policy timing as a speed claim.

## Failure provenance and verification

Initial outcome-averaged-v1 stopped while saving first case because partial-cell
1024 reference gain was zero. Failure handler also called summary and failed.
Original artifacts remain unchanged with FAILURE_NOTE.md. Retry stores undefined
ratios as null and writes failure receipt without summary. Algorithm, sample
counts, seed formulas and gate stayed fixed. No incomplete initial result is
pooled into this run.

52 tests passed before retry, including independent catch enumeration, adaptive
posterior continuations, deterministic catches, inherited-error repair, masks,
nonmutation, shared-world streams, selector integration and zero-reference
summary regression. Postrun verification passed all input/source/output hashes,
192 unique complete cases, leaf probability/cost conservation, exact-optimum
bounds, review/update/copy accounting, no repeated reviews, rollout mass checks,
cell/per-graph means, paired differences and the failed gate.

Artifacts: runs/outcome-averaged-v1-retry1/{cases.json,summary.json,manifest.json}.
Protocol: experiments/OUTCOME_AVERAGED_PROTOCOL.md. No commits/pushes or frozen
course-material changes. No experiment remains running from this study.
