# Sampled greedy rollout pilot, 2026-11-20

No training or reserved confirmation. Planner samples hidden worlds ONLY from
current ParticleBelief and pre-draws per-node catch coins. It simulates first
candidate followed by adaptive particle greedy for the remaining real budget.
Copy posterior per trajectory; simulated observations update that copy. Candidate
comparisons share sampled worlds/catch uniforms/resampling seeds. No simulator
truth or future real catch uniforms are accepted by the planner API.

Shortlist includes greedy plus highest immediate-gain nodes, explicitly limiting
candidate coverage. This may exclude information-seeking optimal actions.
Finite Monte Carlo can select a worse action. Separate real outcomes, not the
selected candidate's optimistic search estimate, determine performance.

Pilot: frozen conditioned graph seeds 32000..32003, both information profiles,
budget 3, 256 particles; independent latent worlds/catches drawn from each case's
known prior. Planning samples 4/16, three candidates, eight evaluation seeds
0..7. Paired particle greedy uses the same latent truth, catches and initial
posterior seed. Record initial/final errors, choices, time, search counts and
posterior degeneracy. This 128-case pilot is noisy development evidence, not
an exact-policy-value calibration or evidence of superiority. Compare cell means
to existing exact values only with that sampling caveat. Repeated simulations
are not independent graph replications.

Before execution addendum: first-step candidate values are independently
re-estimated with 64 fresh draws (seed offset 2000000), without reselecting the
executed action. Save both estimates. Episode time includes this diagnostic
overhead; simulated_reviews counts decision search only. Independent estimates
still use the same particle posterior, so do not resolve posterior bias.

After this pilot, one 80-node normal/matched development graph (1000), budget
16, samples 2/candidates 2 is an execution-cost smoke only, if feasible. No
full 200-graph study is authorized by a successful smoke alone. No parameters
are selected as confirmed based on this pilot. Save exclusive output directory,
source/input hashes, environment versions, all rows and summary.
