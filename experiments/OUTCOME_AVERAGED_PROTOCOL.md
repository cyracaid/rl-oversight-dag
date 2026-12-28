# Frozen outcome-averaged v1 protocol

Approved design: OUTCOME_AVERAGED_ROLLOUT_DESIGN.md. One configuration: 128
sampled worlds, 1024 particles, all candidates, three actual reviews, existing
graphs 32000..32011, both profiles and seeds 0..3. Methods averaged and
sampled-control: 96 trees each. Same initial posterior seed+50000. Decision
seed=9100000+seed*100000+step*1000000. World RNG uses decision seed, control
catch RNG decision seed+20000000, posterior RNG decision seed+trial+100000.
Shared streams do not imply old sampled_planning seed equivalence.

Each rollout branch copies posterior/RNG, updates feedback, clears only own base
error on flag and follows adaptive particle greedy. Actual feedback branches
replan using selector through existing integrate(). Evaluator truth never enters
selector. Count visited simulated review nodes, posterior updates and copies.
Per-episode averaged review bound 7808; control count 4096. Whole-tree wall time
is not actual episode latency or a controlled speed benchmark.

Before full execution 49 tests passed, including actual-policy selector integration and independent per-node catch
enumeration for both methods, adaptive posterior continuations, deterministic
catches, inherited errors, mask, nonmutation and shared-world hashes.

Engineering gate applies to averaged method only: both profile gains versus
saved greedy >=50% of saved 1024 gain (normal .0005236232107914616;
type .0028252096471721255), and every case expected simulated reviews <=8192.
Report matched control, per-graph gains, harmful cases and timing regardless.
No inferential significance claim. Fail gate: stop low-cost rollout branch with
no tuning. Pass: consider separate latency and independent-development protocol.
No automatic follow-up, training, 80-node run, confirmation 2000..2199, commits,
pushes or frozen-course edits. Exclusive outputs and hash receipts required.

1800-second runner wall limit checked between trees. Save partial cases after
every tree. On limit status incomplete_timeout, no efficacy gate conclusion.
On exception preserve partial rows, record failed status and re-raise. Validate
mass/cost sums, bound, unique cases and optimum lower bounds before completion.

Execution repair: initial output outcome-averaged-v1 aborted during first-case
summary (zero partial reference gain). Preserve it with FAILURE_NOTE.md. Retry
in outcome-averaged-v1-retry1; undefined ratios are null, failure receipts bypass
summary generation. No algorithm, samples, seeds or gate changes. Before retry,
52 tests passed, including zero-reference partial-summary regression tests.
