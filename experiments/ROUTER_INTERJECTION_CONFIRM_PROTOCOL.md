# Router interjection timing: confirmation protocol (frozen before the run)

Frozen 2026-12-16, before any result on these seeds was seen. Code: `router_interjection_confirm.py`
on top of `router_interjection_sim.py`. Synthetic only.

## What is new relative to v1

- Fresh test projects 3000–3499 (500 per setting). v1 used 2000–2299. Development projects for
  threshold tuning stay 1000–1099; nothing else is tuned.
- A cross-project owner history signal (`history`): what a Personal Router could know from the same
  team's 3 earlier projects. Owners keep their latent offsets across projects; each own error in an
  earlier project was revealed later with probability 0.5. The signal is
  log((revealed + 1) / (expected revealed under type rates + 1)) on the logit scale.
  Within-project drift does not carry over.

## Settings

drift_owner, owner_only, independent, as in v1, each with 3 history projects. Budget 8 interjections.
Primary cost 0 (outcome = wrong sinks). Secondary cost 0.25 per false alarm.

## Pre-specified hypotheses (primary, cost 0)

Paired mean difference over test projects, two-sided bootstrap p-value (4000 resamples, seed
20261216), Holm correction over the 15 tests (5 hypotheses x 3 settings) at alpha 0.05.

- H1 gain_now - confidence < 0 (structure helps)
- H2 gain_now+time - gain_now < 0 (time weighting helps)
- H3 gain_now+history - gain_now < 0 (cross-project history helps)
- H4 gain_now+history+time - gain_now+time < 0 (history adds to time)
- H5 gain_now+owner - gain_now != 0 (within-project owner signal; v1 saw harm)

Expectations written down before the run: H1 and H2 hold in drift_owner; H3 holds where owner
effects exist and is null in independent; H5 null or harmful.

## Reporting

All policies and both costs are reported, whatever the outcome. Secondary analyses are labelled
descriptive.
