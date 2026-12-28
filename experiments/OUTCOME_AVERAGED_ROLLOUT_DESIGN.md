# One bounded outcome-averaged rollout study

Status: concrete design for review; no implementation or experiment started.

## Question and alternatives

Can averaging reviewer catch outcomes preserve at least half the saved
1024-rollout mean gain in both profiles with at most 8192 simulated reviews?
This is an exploratory engineering gate on reused development graphs, not a
statistical guarantee or independent confirmation.

Three options considered:

1. Enumerate all catch-feedback branches within each sampled particle world
   (recommended). Removes catch sampling noise conditional on those worlds and
   fixed posterior-update random streams. Feasible here because remaining budget
   is at most three. Does not remove world sampling or particle approximation.
2. Average only the final catch. Smaller change and branching cost, but leaves
   early rare catches and their adaptive consequences sampled.
3. Allocate samples adaptively between candidates. May save work, but introduces
   stopping/selection rules and another tuning dimension. Defer.

## Fixed algorithm

At each real decision sample 128 particle indices with replacement from the
current 1024-particle belief. Share indices across all available candidates.
For each candidate and sampled world, start with copied current base/edge state
and copied particle posterior. Reset rollout posterior RNG to a fixed stream
derived from decision seed and trial index, shared across candidates.

At each simulated review, compute error in that sampled world. When correct,
only no-flag is possible. When wrong, branch into flag with probability p_catch
and no-flag with probability 1-p_catch. Skip zero-probability branches. A flag
clears only the reviewed node's own base error. Each branch copies posterior
including RNG state, calls observe for its own feedback and removes the action
from availability. For subsequent simulated reviews, choose that branch's
particle-greedy action. At budget exhaustion, probability-weight terminal sink
errors and average across the 128 worlds. Retain current greedy on exact ties.

This integrates catch outcomes for the sampled-world rollout model, not all
uncertainty. It is not claimed to be the conditional expectation of every
randomness convention used by the old chooser. Posterior resampling randomness
remains fixed per trajectory and copied independently across feedback branches.

The deployed policy replans using this chooser after every actual feedback.
Outer evaluation uses integrate(), preserving each real branch's own particle
and RNG state. Evaluator world weights, true hidden states and future catches
never enter chooser API. No exact-belief continuation replaces particle greedy.

## Cost accounting and scope

Count one simulated review for every visited rollout decision node per sampled
world/candidate, before its feedback split, including final review. With r
reviews remaining, count is at most 2**r-1. On six nodes and budget three,
per-episode maximum is 128*(6*7 + 5*3 + 4*1) = 7808, below the fixed 8192 gate.
Also record feedback child updates, posterior copies and wall time: equal review
counts do not imply equal runtime. Branching could be slower despite this bound.

Use only existing graphs 32000..32011, both existing profiles, seeds 0..3,
budget three, all candidates, 1024 particles. One method configuration only.
Compare with a new matched ordinary 128-world rollout control sharing world
indices and starting posterior RNG streams; its catches use a separate RNG.
Do not describe this control as reproducing old seed conventions. Evaluate 96
actual-policy trees per method, 192 total, in an exclusive new output directory.
Saved greedy and 1024 results remain references; do not overwrite earlier runs.

Use a fixed decision-seed formula, independent of method, recorded before run.
Initial particles remain seeded by seed+50000. Record formulas and all input,
source and output hashes in protocol/manifest before full execution.

## Verification and failure handling

Before full execution verify deterministic catch=0/1 cases; independent scalar
catch enumeration for a fixed tiny world and adaptive posterior; probability
mass conservation; inherited-error repair semantics; available-action masks;
initial-belief/RNG nonmutation; reproducibility; review-count bound; and shared
world/control inputs. Check action choices and candidate values independently
on a tiny fixture, rather than only comparing the new function with itself.

After execution verify unique cases, output receipts, real-feedback leaf masses
and costs, exact-optimum lower bounds and recomputed summaries. Report numerical
failures explicitly. Stop on correctness failure; do not replace bad cases or
silently discard them. Limit full evaluation to 30 minutes of runner wall time,
checked between trees; retain partial outputs if limit reached and mark study
incomplete. No pass/fail efficacy conclusion from an incomplete study.

## Predeclared decision

Advance only if both profiles have positive mean gain versus saved particle
greedy and retain at least 50% of their saved 1024 gains, with expected simulated
reviews <=8192 in every case. Thresholds: normal gain >=.0005236232107914616;
type gain >=.0028252096471721255. These are engineering targets, not significance
thresholds. Report better/equal/worse counts, per-graph concentration and matched
control differences regardless of pass/fail. Profile gains cannot offset one
another. Passing this gate permits consideration of a separate latency benchmark
and independent-development protocol, not an automatic scalability claim.

If the gate fails, stop this low-cost rollout branch without sample-count or
guard retuning. No new RL training, 80-node expansion, reserved graphs 2000..2199,
course presentation changes, commits or pushes are part of this study.
