# Decision-relevant uncertainty research report

**Full mission verdict: INCONCLUSIVE.** The preregistered single-decision pilot passed its pooled criteria. This supports testing classical value of sample information in sequential artificial homeostasis. A paper-derived mechanism, a matched sequential comparison and independent validation remain open.

## Source audit and lineage

The research brief cites DOI 10.1038/s42256-026-01340-7. The cloud proxy denied HTTPS CONNECT to the Nature article and the Crossref DOI metadata endpoint with 403 responses. The DOI identity, paper, supplementary mathematics and public implementation remain unverified. The finite-state formulation in the protocol is an exploratory application of classical Bayesian decision theory. It makes no attribution to the cited paper. Obtain the article and supplement and identify the implementation and revision before specifying any paper-derived comparator. [Publisher](https://www.nature.com/articles/s42256-026-01340-7) · [Crossref](https://api.crossref.org/works/10.1038/s42256-026-01340-7)

The existing regulator couples disturbance pressure to remaining reserve. The literature connection supported by the local evidence is the dependence of useful action on state and consequences: the historical regulator considers the trajectory and worst disturbance view before relaxing, while this pilot computes the expected change in the best feasible action value under a probabilistic signal. These are different operators and require different assumptions.

| Historical study | Role in designing a follow-up |
|---|---|
| 0001 | Deterministic disturbance establishes the basic regulated-versus-unregulated comparison. |
| 0002 | Retry limits, circuit breaking and throttling motivate independent simple controls. |
| 0003 | Removing failure history improved the comparative score, motivating component ablations. |
| 0004 | Changed disturbance geometries motivate sensitivity to environment family and scoring. |
| 0005 | Bounded queue replication provides a sequential testbed distinct from the initial toy agent. |
| 0006 | Paired stochastic schedules motivate paired seeds and independent strata. |
| 0007 | Bounded stress search motivates deliberately targeting excessive protection. |
| 0008 | A persistence-based detector reduced completion and utility, motivating decisions evaluated by their consequences. |
| 0009 | Aggregate gains coexisted with more harmful than beneficial intervention schedules. Measure intervention effects separately. |
| 0010 | Robust abstention screens relaxation with the minimum counterfactual score across three bounded disturbance views. Its evidence is the historical reference, with run-specific provenance in the evidence record. |

## Baseline reproduction

Fetched the preserved commit `10b8072a856856c73f497f64efb88e226dac7e96`, extracted it to a temporary directory and ran it under Python 3.12.14 with its own source path. Its 50 tests passed. The structural run generated 256 cases and 58 interventions, matching current main's structural JSON byte for byte. SHA-256: `c4caaf25e1e7b0a6092b12927f2c01ae7eda560b5b7859eb7c90005b0d3251cf`. The original 512-case run was authorized as a one-shot, commit-bound workflow. The published JSON hash is recorded in the repository evidence record. Structural reproduction neither executes the one-shot workflow nor independently verifies the original evidence bytes. [Evidence record](../AH-EXP-0010/FINAL_EVIDENCE_RECORD.json)

## Pilot results

Protocol committed as `1c0b00d` before the first run. All strata use matched latent draws and a common one-query cap. Equal-stratum means follow. Regret is in utility units per decision.

| Policy | Completion | Viability | Queries per decision | Regret |
|---|---:|---:|---:|---:|
| Unregulated | 65.32% | 65.32% | 0 | 1.387 |
| Zero query | 40.98% | 90.98% | 0 | 0.604 |
| Max marginal signal variance | 50.23% | 90.09% | 1 | 0.587 |
| Random query | 52.88% | 93.21% | 1 | 0.436 |
| Net EVSI | 56.16% | 96.33% | 0.667 | 0.265 |
| EVSI, cost 0 | 56.16% | 96.33% | 0.667 | 0.239 |
| EVSI, cost 0.20 | 59.30% | 95.28% | 0.500 | 0.349 |

Versus the zero-query ablation, completion rose 15.19 percentage points (paired 95% interval 14.75 to 15.63), unnecessary protection fell by precisely the same amount by construction, and viability rose 5.35 points (5.04 to 5.66). No gate violations were counted in EVSI. The gate is hard coded into the protected policies, so that count verifies a model constraint and cannot establish physical safety. These intervals describe Monte Carlo uncertainty within the selected generators. They do not estimate variation across genuinely different environments. The JSON includes stratum metrics, acquisition cost and Brier scores. [Results](results.json)

## Counterexamples and sensitivity

- In the boundary stratum, completion rose from zero to 59.96% and viability fell from 100% to 94.80%. The pooled result conceals that local cost.
- In the correlated stratum, EVSI selected the nuisance measurement because it informed the hazard posterior. Viability still fell from 100% to 96.26% as some post-query operating decisions failed.
- Under prior shift from 0.12 to a true rate of 0.45, EVSI cut failures relative to zero-query, yet 9.20% of decisions still lost viability despite model-based authorization. Completion fell from 56.01% to 44.34%.
- In the independent-nuisance stratum, EVSI skipped measurements. High signal variance alone provides little guidance on whether measuring changes the action.
- Raising cost to 0.20 suppressed the query in the rare-hazard stratum. That increased aggregate completion and reduced viability, and aggregate net regret worsened. Free measurements preserved action choices in this specific design.

## Complexity, reproducibility and remaining research

For S latent states, Q signals, R possible readings per signal and A actions, direct enumeration of joint posteriors and action values costs O(QRSA) time and O(QR + S) extra space when streaming through actions and caching one posterior score per reading. The binary pilot precomputes policy query choices per stratum. The simulation loop is O(NP) time and O(NP) retained observations per stratum for N cases and P policies. The output omits wall-clock timing, so no empirical overhead claim follows.

From this directory, with the repository development environment activated:

```bash
python -B -m pytest -o addopts='' -q test_pilot.py
python -B pilot.py > /tmp/efgm-pilot-results.json
cmp results.json /tmp/efgm-pilot-results.json
sha256sum results.json
```

Two runs matched byte for byte. Results SHA-256: `b5c3b2f3b6570bf5d061b707b07163d90e88c923a7b48f036a42f138dd144a88`.

The pilot is a single environment family with six input regimes. Its EVSI mechanism is classical. It does not test a separate aggregate-uncertainty policy, the frozen sequential regulator as a comparator, a verified paper implementation, or a combined controller. It also leaves nonlinear interaction, multi-step costs, action-dependent observations, timing overhead and calibration reliability curves untested. The next protocol should use the frozen queue dynamics and at least one independent sequential environment, align budgets for all eight comparators, test miscalibration and viability by stratum, and retain paired baseline counterfactuals for harmful intervention labels. Freeze the implementation and protocol before evaluation. Seek an independent custodian for cases and labels. No such holdout was available for this pilot.
