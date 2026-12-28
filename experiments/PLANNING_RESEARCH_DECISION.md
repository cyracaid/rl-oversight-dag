# Planning research decision after bounded development studies

Status: pause this low-cost rollout branch; retain particle greedy as inexpensive
simulation baseline. No automatic new training or expanded evaluation authorized
by this report. Frozen course presentation remains separate.

## Research question and answer

Does review planning contain enough usable benefit over greedy to justify more
RL research? Some small correctly specified models have a nonzero adaptive
planning gap. A costly approximate policy realizes a modest mean benefit on
reused development graphs. The tested low-cost methods do not meet the frozen
engineering criterion. Evidence supports a limited phenomenon, not a scalable
RL advantage or a new training launch.

## Evidence ledger

| Question | Observed development evidence | Limit |
|---|---|---|
| Is exact greedy always optimal? | No. At budget three, normal exact greedy/optimal .079100644/.078107777; type .106208129/.098112409. | Twelve six-node graphs; correct model; exact posterior. |
| Can an actual approximate policy improve means? | 1024-world rollout reduces errors versus particle greedy by 1.31% normal and 5.30% type. | Four policy seeds per reused graph; benefits concentrated; harmful cases remain. |
| Does guard solve selection risk? | Guarded reductions .83%/2.11%; type expected-value loss remains. | Neither dominance nor safety guarantee. |
| Can fewer samples preserve gains? | 64 worsens both means; 256 retains 3.01%/28.72% of 1024 gains. | Non-nested search streams; no monotonic sample-efficiency claim. |
| Does catch averaging meet cost/benefit gate? | Normal worsens; type retains 11.07%; gate fails despite compute passing. | One fixed design; no proof all variance-reduction methods fail. |
| Does original RL robustness show planning? | Type-prior belief greedy beats learned means under noise in descriptive original-scale controls. | Consistent with confidence misspecification; no unique mechanism identified. |

Exact greedy and particle greedy are distinct baselines. Gain versus particle
greedy can include recovery of posterior/ranking approximation error. Do not
label that gain entirely as planning or divide it by exact greedy-optimal gap
to claim percentage of planning potential recovered.

## What stops now

No more sample-count, seed, guard-threshold or catch-averaging sweeps under this
branch. No selected failing graphs removed from aggregate results. No new RL
training, longer-budget experiment, 80-node rollout expansion or reserved
confirmation access. Retain all negative results and the aborted first execution.

This is a resource decision for tested methods, not a theorem that planning,
variance reduction or RL cannot help. The 50% retention and <=8192 review gate
was an engineering target, not a hypothesis test or equivalence criterion.

## Highest-value remaining work

1. Independent reproduction of the core mathematical and actual-policy checks.
   A second implementation or teammate should check the scalar hidden-world and
   catch enumeration, inherited-error repair, branch-specific particle/RNG states,
   greedy tie handling, and actual-policy integration. A rerun of the same tests
   alone is not independent replication. A same-agent second evaluator has now
   checked 672 saved policy expectations / 5376 leaves without importing the
   original evaluator; maximum value discrepancy 1.39e-16. See
   POLICY_LEAF_AUDIT_V1_FINDINGS.md. This corroborates value arithmetic, not
   action generation, optimum solving or teammate replication. Subsequent
   SOLVER_ACTION_AUDIT_V1_FINDINGS.md adds a second solver's 72 optimal/greedy
   value checks (max discrepancy 6.11e-16) and production replay of all 4704
   decisions across 672 trees with exact action/diagnostic agreement. These
   close the stated computational checks, not independent chooser correctness
   or teammate replication. No teammate execution has occurred.
2. Decide the scientific objective before reopening methods. Planning efficiency
   asks whether a fixed same-information policy can exploit adaptive value under
   cost limits. Confidence reliability asks whether inference handles unreliable
   scores. Real audit utility asks whether model actions/rewards match human
   review. Evidence for one does not establish the others.
3. For a renewed method, specify its new mechanism, observable inputs, matched
   baselines, compute budget, acceptance criterion and stop rule before running.
   Then use independent development graphs; keep confirmation 2000..2199 sealed
   until method and confirmation protocol are fixed. Do not treat more graphs
   as a repair for a method that already failed its stated engineering target.

No new experiment is selected by this document. These are dependencies and
decision points, not an automatic queue of jobs.

## Requirements before a new RL training proposal

- State whether target is long-horizon planning, inference robustness or
  computational amortization; give an evaluation capable of distinguishing it.
- Define policy-visible information and match it across baselines. Include
  particle greedy, an appropriate reliability-aware baseline if robustness is
  target, and any expensive teacher whose value is claimed to be distilled.
- If using planner labels or distillation, account for offline label cost and
  harmful teacher decisions. Teacher benefit on reused graphs does not imply
  student generalization or cheap end-to-end training.
- Specify training/development/confirmation separation, multiple seeds, runtime
  reporting and a limited pilot stop rule. Do not reuse these twelve graphs as
  independent confirmation or infer sample size from four repeated seeds.
- Demonstrate an independent development signal relevant to the objective before
  committing to substantial training. Existing evidence does not satisfy this
  requirement for a scalable long-horizon planning claim.

## Real-system boundary

Follow-up confidence diagnostic: CONFIDENCE_SHRINKAGE_V1_FINDINGS.md reports
fixed .5 prior shrinkage on all six original development conditions. It reduces
noise errors relative to nominal greedy but worsens normal/oracle conditions,
remains worse than type-belief greedy under noise, and exceeds both frozen
learned mean errors in every condition. This is a fixed heuristic tradeoff,
not calibrated reliability or a new reason to train. No coefficient sweep.

SciForge live acceptance remains unperformed. Earlier source inspection found a
canonical scoped review/audit capability path, but no live authorized workspace
read. There is no measured real review time, validated same-source grouping,
real queue coverage or scientific-correctness benefit in this research record.
Do not infer those outcomes from simulator terminal errors. Any integration
needs its own selected scope and acceptance procedure; this report starts none.

## Reproduction map and provenance

- SMALL_GRAPH_CONDITIONED_V1_FINDINGS.md: exact same-information planning gaps.
- EXACT_PARTICLE_POLICY_V1_FINDINGS.md: actual full-policy expectation and limits.
- POLICY_COST_V1_FINDINGS.md: fixed 64/256 cost study.
- OUTCOME_AVERAGED_V1_FINDINGS.md: fixed averaging study and failed gate.
- PROPOSAL_GAPS_TYPE_PRIORS_V1_FINDINGS.md: original-scale robustness controls.
- AUDIT_CHAIN_RUNTIME_READINESS_20261118.md: real-read boundary and missing scope.

Raw completed runs: small-graph-conditioned-v1, exact-particle-policy-v1,
policy-cost-v1, outcome-averaged-v1-retry1. Their completed manifests and every
listed output hash were freshly verified while preparing this report. Historical
source receipts bind their original source versions; current-source equality
is not required after later edits. Earlier focused validations and test counts
are documented in each findings report, not a claim of independent reproduction.

No outputs overwritten, new simulations started, training performed, reserved
confirmation accessed, app actions invoked, commits made or pushes performed
while preparing this decision report.
