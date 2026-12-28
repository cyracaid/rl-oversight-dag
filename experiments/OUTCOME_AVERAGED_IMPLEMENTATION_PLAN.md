# Outcome-averaged rollout implementation plan

Goal: implement the approved one-configuration development study in
OUTCOME_AVERAGED_ROLLOUT_DESIGN.md. Execute inline; no commits or pushes.

- [x] Add test_outcome_averaged_rollout.py: independently enumerate fixed-world
  catches with adaptive particle updates; test deterministic catches, inherited
  error, masks, reproducibility, shared worlds and unchanged initial RNG.
- [x] Run new unittest module and confirm missing implementation fails.
- [x] Add outcome_averaged_rollout.py: shared input streams, recursive conditional
  catch integration, matched sampled control, counters and selector adapter.
- [x] Run unittest discovery; fix correctness failures before experiments.
- [x] Add frozen OUTCOME_AVERAGED_PROTOCOL.md and run_outcome_averaged.py with
  exclusive outputs, hashes, 1800-second inter-tree limit, complete branch trees,
  per-graph summaries and predeclared two-profile gate.
- [x] Run 192 actual-policy trees with existing integrate(); verify receipts,
  probability/cost sums, optimum bounds, counters, summaries and completion.
- [x] Write findings; apply fixed gate without tuning or automatic expansion.

Implementation API: choose(belief, available, remaining, samples=128, seed=0,
averaged=True) returns action and detail. selector adapter uses samples=128 and
decision seed 9100000+seed*100000+step*1000000 for both methods. World-index RNG
uses decision seed; independent control catch RNG uses decision seed+20000000;
rollout posterior RNG uses decision seed+trial+100000, shared across candidates.

Run tests: python3 -m unittest discover -s experiments -p 'test_*.py' -q.
Run experiment: python3 -u experiments/run_outcome_averaged.py --out
runs/outcome-averaged-v1. Expected 192 unique rows and completed manifest, or
explicit incomplete_timeout with preserved rows. Engineering pass only when
normal gain >=.0005236232107914616, type gain >=.0028252096471721255 and every
averaged case has expected simulated reviews <=8192.
