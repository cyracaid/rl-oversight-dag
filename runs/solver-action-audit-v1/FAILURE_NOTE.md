# Initial replay comparison aborted

72 second-solver cases passed before replay stopped on first rollout detail.
Cause: in-memory candidate_values keys are integers; saved JSON keys are strings.
Printed diagnostic values and action were identical; JSON-roundtrip comparison
matched exactly. New comparator normalizes regenerated details through JSON,
retaining exact value comparison. Regression checks ensure altered values fail.
Original failed manifest, solver values and replay records preserved unchanged.
Retry uses runs/solver-action-audit-v1-retry1. No planner or solver rule changed.
