# Aborted initial execution

Process exited with ZeroDivisionError while summarizing its first saved case:
graph 32000, normal-confidence, averaged, seed 0. Reference 1024-versus-greedy
gain for this partial cell is zero, so retained-gain ratio is undefined.
The exception handler called the same summary again and also failed; original
manifest therefore remains in_progress despite the terminated process.

Original cases and manifest are preserved unchanged. This directory is an
aborted diagnostic, not a completed efficacy result. Follow-up uses exclusive
runs/outcome-averaged-v1-retry1 with zero-reference ratios stored as null and
failure receipts independent of summary generation. Planner and gate unchanged.
