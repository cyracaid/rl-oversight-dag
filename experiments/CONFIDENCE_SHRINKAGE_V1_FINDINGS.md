# Fixed half-confidence prior: descriptive development tradeoff

Completed 1200 new episodes /19200 reviews on reused development graphs
1000..1199, six original conditions, 80 nodes and budget 16. Prior is fixed
.5*type prior+.5*nominal confidence posterior. No coefficient selection,
condition ID input, training or reserved confirmation access. Original particle
filter and adaptive greedy retained. This is heuristic prior shrinkage, not
estimated reliability or a Bayesian latent-reliability model.

| Condition | Nominal greedy | Type-belief greedy | Half-confidence | Frozen observed RL mean | Frozen gain RL mean |
|---|---:|---:|---:|---:|---:|
| Normal/matched | 1.020 | 2.895 | 1.400 | 1.256 | 1.255 |
| Normal/drift | 1.555 | 4.155 | 2.220 | 1.999 | 2.024 |
| Noise/matched | 3.965 | 2.895 | 3.505 | 3.477 | 3.485 |
| Noise/drift | 5.320 | 4.155 | 4.840 | 4.727 | 4.746 |
| Oracle/matched | .705 | 2.895 | .780 | .721 | .710 |
| Oracle/drift | .965 | 4.155 | 1.220 | 1.097 | 1.046 |

Lower is better: mean terminal output errors after 16 reviews. Each baseline
has one trajectory per graph; learned references average five frozen training
seeds equally. All individual-seed paired differences remain in summary.json.
These are reused development outcomes, not significance or equivalence claims.
Drift is the original linear odds schedule, not online adaptation.

## Fixed-policy tradeoff

Versus nominal greedy, half-confidence improves noisy-score means by .460
(11.60%) matched and .480 (9.02%) drift. But it worsens normal means by .380
(37.25%) matched and .665 (42.77%) drift. Oracle conditions worsen by .075 and
.255. No condition pool is used to offset reliable-score losses with noise gains.

Under noise, type-belief greedy remains better than half-confidence by .610
matched and .685 drift. Half-confidence also has more errors than both frozen
learned five-seed means in every condition. That descriptive ranking does not
establish statistical superiority or explain RL's mechanism. It does not undo
the earlier observation that type-belief greedy beats those learned means under
noise. Fixed shrinkage therefore does not supply a uniformly better baseline.

Versus nominal greedy, better/equal/worse graph counts are normal matched
10/130/60, normal drift 9/100/91, noise matched 72/87/41, noise drift 77/85/38,
oracle matched 0/188/12 and oracle drift 0/164/36. All conditions retained.

## Cost and scope

Mean policy-loop time, excluding initialization, is about .0043–.0058 seconds
per episode in this sequential run. Not a controlled speed comparison against
RL or older experiments. No counted posterior degeneracies in new episodes.
Action-type fractions and full review traces are preserved. Policy uses only
graph, scores, nominal type rates and observed feedback; actual errors and
true drift odds are not used to initialize or select actions. Oracle scores
are explicitly a simulator diagnostic condition, not deployable information.

## Decision

Do not sweep alpha or present .5 as calibrated reliability. A single fixed
compromise trades off the two score regimes and did not dominate existing
baselines. No new RL training follows. If confidence robustness remains the
objective, the unresolved question is how to identify reliability using allowed
evidence, rather than choosing another constant after seeing results.

Two distinct future designs could address that: a fully specified generative
reliability model, or calibration from a genuinely separate labeled dataset.
Neither is implemented, validated or authorized automatically by this result.
Do not claim score-distribution recognition proves review-feedback adaptation.
Independent development data and objective-specific acceptance criteria must
be specified before a new method study. Confirmation 2000..2199 stays sealed.

## Verification and artifacts

58 tests passed before execution, including exact alpha=0/1 initial-particle
agreement with original type and nominal beliefs, midpoint prior sampling and
construction using only visible inputs. All nominal/type baseline initial and
terminal errors and degeneracies were replayed and matched for every graph and
condition (2400 reference episodes). Frozen learned episode references were
reused, not rerun; source/reference/checkpoint hashes verified before execution.

Postrun all recorded input/source/output hashes, 1200 unique graph/condition
episodes, 19200 sequential review records, unique reviewed actions, error-state
links, type/flag/degeneracy counts, all per-seed paired differences and count
summaries were freshly checked. Frozen learned means in this report were
recomputed directly from saved episode records. No new independent-world trials
or independent reproduction claimed.

Artifacts: runs/confidence-shrinkage-v1/{episodes.json,steps.jsonl.gz,summary.json,
manifest.json}. Protocol: CONFIDENCE_SHRINKAGE_PROTOCOL.md. No original source,
frozen course output or earlier experiment modified; no commits or pushes.
Study completed. No background experiment remains.
