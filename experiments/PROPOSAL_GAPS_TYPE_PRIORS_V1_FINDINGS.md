# Type-prior controls: descriptive development findings

Completed user run: `runs/proposal-gaps-type-priors-v1`. Manifest status completed;
15,600 episodes, 249,600 steps, original reference replay verified. All listed
output SHA256 digests checked after completion. No training or confirmation graphs.
Analysis follows the descriptive rules fixed in `PROPOSAL_GAPS_NEXT_EXPERIMENT.md`:
no significance, equivalence, or causal claims.

| Condition | Nominal greedy | Type-prior belief greedy | Type ranking | Observed/nstep3 | Gain/nstep3 |
|---|---:|---:|---:|---:|---:|
| normal/matched | 1.020 | 2.895 | 3.775 | 1.256 | 1.255 |
| normal/drift | 1.555 | 4.155 | 5.060 | 1.999 | 2.024 |
| noise/matched | 3.965 | 2.895 | 3.775 | 3.477 | 3.485 |
| noise/drift | 5.320 | 4.155 | 5.060 | 4.727 | 4.746 |
| oracle/matched | 0.705 | 2.895 | 3.775 | 0.721 | 0.710 |
| oracle/drift | 0.965 | 4.155 | 5.060 | 1.097 | 1.046 |

Lower residual sink errors after 16 reviews are better. Learned values average
all five seeds equally; each baseline has one trajectory per development graph.
All individual seed means and paired contrasts are retained in `summary.csv`.
Drift is the original linear odds schedule, not adaptation.

The signal-ignoring controls are identical across confidence conditions at a
fixed schedule, as expected from shared graph/truth/catch streams and their
information access. This is not evidence that confidence has no value: nominal
greedy is much better when confidence is informative.

Under noise/matched, type-prior belief greedy improves on nominal greedy by
1.070 errors (27.0%), and has 0.582/0.590 fewer errors than the two learned means.
Under noise/drift, it has 0.572/0.591 fewer errors than the learned means. These
are descriptive comparisons; no confidence interval or superiority test was run.
Simple type ranking alone is worse than RL under noise, so the results do not
reduce to a claim that static type sorting fully explains learned behavior.

The apparent RL advantage over nominal greedy does not survive comparison with
a confidence-ignoring, type-prior belief-greedy control at the mean level. Results
are consistent with confidence-model misspecification contributing to nominal
greedy failure; they do not identify a unique causal mechanism or demonstrate
long-horizon planning benefit. Do not claim RL wins all robustness comparisons.

Type-prior belief greedy has zero counted unsupported-positive events in matched
conditions and two events across 200 episodes in each drift condition. Static
ranking has no posterior; degeneracy is not applicable (null), not zero.

Next: no automatic full training. Small-graph planning comparisons can quantify
available long-horizon benefit under matched information. An explicit signal
reliability or robust-prior model could be a separately specified follow-up.
Independent confirmation, clean-clone reproduction and real-system acceptance
remain outstanding. Do not pool boundary-full-v1 and proposal-gaps-full-v1 means;
their generators/protocols differ despite overlapping development graph IDs.
