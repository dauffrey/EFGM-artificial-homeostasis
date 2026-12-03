# Decision-relevant uncertainty pilot

The requested branch retains the AH-EXP-0011 label. This pilot has a separate directory because main already assigns that identifier to trajectory boundary and escape-time mapping. This protocol concerns an original finite-state model. Attribution to the cited Nature Machine Intelligence paper requires verification of the source.

## Model and hypothesis

At a decision epoch a binary hazard H determines whether operating is viable. A binary nuisance N has no direct utility impact and can be informative about H. Operating when safe completes one task for utility +1. Operating in a hazard incurs utility −4 and violates viability. Protecting gives utility 0 and gives up that opportunity to complete the task. Protection is always authorized. Operating is authorized only if modeled conditional hazard probability is at most 0.20. Queries cannot change this gate. Misspecification can still cause physical failure under authorized operating.

For joint prior p(H,N), total uncertainty is Shannon entropy of the joint law. Expected value of sample information (EVSI) for signal Z is the expectation over Z of the best authorized posterior expected utility, minus the best authorized prior expected utility. The net value subtracts signal cost. The 0.20 gate and utility break-even point coincide, so the prior optimum is feasible under this formulation and EVSI is nonnegative. Protect on ties. A signal is decision-invariant if the same optimal action applies on its whole predictive support. This differs from N being absent from the utility function since correlated N can shift the hazard posterior. Viability-critical uncertainty concerns the posterior mass on hazard conditional on operating. Reducible uncertainty is I(H;Z) for a specified measurement, while residual H(H|Z) remains after that measurement. Uncertainty requires evidence under this model when the best net EVSI is positive. A signal with zero net benefit can be passed over under the stated utility model and available actions.

The pilot hypothesis is that net EVSI increases completion by at least 2 percentage points and lowers unnecessary protection by at least 2 points against zero-query protection under the same prior, with viability no more than 1 point worse and zero gate violations. Positive differences must also have paired 95% intervals excluding zero for completion and unnecessary protection, and the viability lower endpoint must be at least −1 point. Failure of any criterion fails the pilot gate. Compare net EVSI with random acquisition and maximum marginal signal variance as secondary descriptive comparators. An always-operate policy measures the unregulated tradeoff and is exempt from the gate by definition.

## Frozen design

Use 4,096 independent draws in each of six strata with Python Random seeds 1101 through 1106. Use common latent and signal draws for all policies. Each policy has one decision and at most one query, with cost 0.04 and both signals available. Hazard signal accuracy is 0.80, nuisance signal accuracy is 0.95, conditional on their respective latent bits. With probability rho copy the hazard into N; otherwise draw N from Bernoulli(q). The tuples below specify true hazard rate, modeled hazard rate, q, rho.

| Stratum | True p | Model p | q | rho |
|---|---:|---:|---:|---:|
| Deterministic hazard | 1.00 | 1.00 | 0.50 | 0.00 |
| Low hazard, high nuisance | 0.02 | 0.02 | 0.50 | 0.00 |
| Boundary | 0.24 | 0.24 | 0.50 | 0.00 |
| Correlated evidence | 0.30 | 0.30 | 0.50 | 0.85 |
| Shift | 0.45 | 0.12 | 0.50 | 0.00 |
| Rare hazard near threshold after evidence | 0.08 | 0.08 | 0.50 | 0.00 |

EVSI queries the positive net-value maximizer, with ties going to the hazard signal. Variance always queries the signal with maximal Bernoulli variance, with the same tie rule. Random always samples either signal uniformly with a shared independent draw. Zero-query is the evidence-acquisition ablation. Cost sensitivity repeats EVSI at costs 0 and 0.20 using identical draws and the alternate cost for its own net utility. The hazard threshold stays fixed. Mean regret compares realized net utility with a cost-free feasible truth-aware action (operate if safe, protect otherwise).

Report completion, viability, protection, unnecessary protection (safe and protected), harmful operation, gate violations, queries, acquisition cost, regret and hazard Brier score. The intervention is protection in this single-epoch model. Harmful protection equals missed safe completion under this utility. Record paired normal 95% intervals using the variance of within-case differences within each stratum and equal weights across strata. Use n−1 denominators. Report stratum effects and costs to make counterexamples visible. No confirmatory claim follows from these known synthetic generators. The computational budget is six strata × 4,096 cases × seven policies. Record model complexity analytically and omit timing from deterministic artifacts.

The full research mission additionally requires a verified paper-derived mechanism, exact historical regulator comparison in a sequential simulator, additional environment families and nonlinear interaction tests, and independent holdout custody. This pilot isolates one decision so none of those prerequisites can be satisfied by its outcome.
