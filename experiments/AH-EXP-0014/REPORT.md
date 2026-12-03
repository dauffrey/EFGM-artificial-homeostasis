# AH-EXP-0014 development results

**Verdict: FALSIFIED for the preregistered development acceptance claim.** The distributionally robust EVSI policy improved completion and local regret against frozen homeostasis and satisfied the viability criterion in all 12 development strata. It fell short against classical EVSI, which was also a required comparator. Independent holdout validation remains pending and introduces no evidence into this verdict.

The protocol was committed at `4c4d3c6`; evaluator freeze `8f1e9b7` clarified that the mandatory recovery fallback is in the regret oracle's action set before inspecting outcomes. Both evaluation runs produced byte-identical results. Existing pilot and historical materials remain byte-for-byte as at the draft PR's original head `ebfda01`. The next identifier was selected by checking the registry on current main and experiment-bearing remote refs through AH-EXP-0013. [Protocol and mathematical specification](PREREGISTRATION.md) · [Results](results.json) · [Checksums](SHA256SUMS)

## Pilot reproduction and diagnosis

A new Python 3.12.14 process executed the preserved pilot. Its output matched the committed JSON and the recorded SHA-256 `b5c3b2f3b6570bf5d061b707b07163d90e88c923a7b48f036a42f138dd144a88`. Four pilot tests passed. Reproducing the run from the same generator confirms artifact reproducibility and leaves the pilot's INCONCLUSIVE verdict in place.

- **Boundary.** A negative direct reading moved the modeled hazard probability from 24% to 7.32%, making operation authorized. The posterior risk remained real. The pilot gained 59.96 points in completion and lost 5.20 points in viability.
- **Correlated.** The preferred nuisance reading was informative because nuisance and hazard were correlated. Given a negative reading, hazard probability was 5.40%. Viability fell 3.74 points when some newly authorized attempts failed.
- **Shift.** A negative reading implied modeled hazard probability 3.30% at the 12% prior; the corresponding probability under the 45% true rate was 16.98%. The query improved viability versus the no-query action, while 9.20% of pilot decisions still failed physically.

The new study keeps the action set fixed across query outcomes. It compares the net value of a common downstream nominal response under three probability models. Worst-case EVSI protects against the least favorable model gain. DR-EVSI gives the nominal model at least half the mixture weight and evaluates the least favorable admissible mixture. Each method can decline information based on expected action consequences. Full-observation queue adapter checks matched the existing frozen runner, telemetry and intervention counts on all 256 historical structural schedules. The comparative frozen policy sees the same public disturbance as the experimental policies. It uses the unchanged frozen rule; the thermal environment uses that rule with a work-derived pressure proxy.

## Comparisons and uncertainty

Equal-weight means over 12 strata, 256 paired episodes per stratum. Regret is summed local oracle regret plus acquisition cost per episode. It compares actions at the states each policy actually visits. A policy can improve terminal completion while incurring more local regret.

| Policy | Completion | Viability | Local regret | Queries per episode |
|---|---:|---:|---:|---:|
| Frozen homeostasis | 55.01% | 94.89% | 1.004 | 0.000 |
| Classical EVSI | 67.64% | 94.99% | 0.891 | 1.206 |
| Worst-case EVSI | 58.37% | 94.99% | 0.923 | 0.325 |
| DR-EVSI | 66.47% | 94.99% | 0.896 | 1.042 |
| Aggregate entropy reduction | 61.59% | 94.99% | 1.190 | 3.958 |
| Maximum reading variance | 59.93% | 94.99% | 1.233 | 3.959 |
| Random acquisition | 65.17% | 94.99% | 1.153 | 3.959 |
| No-query maximin | 79.04% | 94.99% | 1.390 | 0.000 |

Against frozen regulation, DR-EVSI gained **11.46 percentage points** in completion (paired 95% interval **10.41 to 12.51**) and reduced regret by **0.108** (interval **0.081 to 0.136**). Against classical EVSI, completion changed by **−1.17 points** (interval **−1.53 to −0.81**) and regret reduction was **−0.005** (interval **−0.016 to +0.005**). The protocol required at least +3 points and +0.10 regret reduction against both. The intervals quantify Monte Carlo uncertainty conditional on these generators. The method comparisons share episode tapes and differ in visited states and observation histories.

| Queue stratum | Frozen viable | DR viable | Paired losses | Paired gains |
|---|---:|---:|---:|---:|
| Boundary | 256/256 | 256/256 | 0 | 0 |
| Correlated | 256/256 | 256/256 | 0 | 0 |
| Shift | 256/256 | 256/256 | 0 | 0 |
| High cost | 256/256 | 256/256 | 0 | 0 |
| Mismatch | 256/256 | 256/256 | 0 | 0 |
| Nonlinear | 99/256 | 102/256 | 0 | 3 |
| All six thermal strata, each | 256/256 | 256/256 | 0 | 0 |

In every stratum the simultaneous 95% upper bound on paired loss probability was **2.12%**, below the preregistered 3% margin. Every experimental policy had zero observed modeled authorization violations, budget violations and forced changes. Authorization compliance follows directly from checking a fixed modeled action set. Empirical viability counts use realized transitions and remain conditional on these development environments. Queue viability under nonlinear pressure was only **39.84%** with DR-EVSI.

## Counterexample register

- **Query cost.** In the high-cost queue stratum, DR-EVSI always abstained. Completion was 53.13% versus classical EVSI's 66.80%, with equal observed viability. The ambiguity penalty can suppress consequential information.
- **Correlated sensors.** In the correlated thermal stratum, DR-EVSI completed every task, but 121 first departures were harmful on paired terminal utility and only 22 were beneficial. Completion alone missed resource and cost effects.
- **Shift and mismatch.** Queue shift completion rose from 13.67% to 57.81% against frozen. Under thermal mismatch, completion fell from 28.13% to 22.27%. Probability robustness shares the nominal transition and observation models, so it cannot represent the true threshold and heat changes in this stratum.
- **Nonlinear arrivals.** The stronger joint hazard in the nonlinear queue stratum led to substantial absolute viability loss in both policies. Immediate action authorization does not rule out future backlog overflow.
- **Threshold representation.** The ordinary joint disturbance computed as `0.34 + 0.36 + 0.08` is `0.7799999999999999` in the frozen evaluator. The queue receives one or zero arrivals (even or odd step), whereas exact float literal `0.78` yields two at either parity. This weakens the ordinary queue stress test. Preserve these results as run and preregister exact-threshold and both-sided threshold cases for a new evaluation.

Paired replay changed only the first departure back to the frozen proposal and then resumed the same policy on the same random tape. Among audited DR-EVSI departures, **494 were beneficial, 576 harmful and 94 neutral** by terminal utility; zero caused paired viability loss relative to that replay. These labels concern the first departure only. The diagnostic replay may select a frozen action outside the experimental gate; its outcomes are excluded from execution-compliance counts.

## Complexity and runtime

For A actions, S latent states, M candidate probability models, Q channels and R readings, the forecast costs O(AS) transitions. Ranking all channels costs O(QRS(A + M)) time with common per-reading action selection and model aggregation. Working memory is O(AS + MS + QR) when processing one channel at a time. The experiment allocates a shared cap of 12 modeled action-state transitions and four candidate readings per decision, a maximum of four acquired readings and three discretionary action changes per episode. Scoring and counterfactual replay are additional analysis work outside policy decisions.

Two single-process runs used Python 3.12.14 on x86-64 AMD EPYC 9V74. Each policy ran 3,072 episodes. Times are the range across the two runs and include model forecasting and scoring in the simulator, even for frozen. Policies can terminate at different steps. Counterfactual replay time is measured separately.

| Policy | Simulation seconds |
|---|---:|
| Frozen | 0.93–0.96 |
| Classical EVSI | 1.41–1.43 |
| Worst-case EVSI | 1.42–1.42 |
| DR-EVSI | 1.40–1.42 |
| Entropy | 1.24–1.26 |
| Variance | 1.26–1.28 |
| Random | 1.23–1.23 |
| Maximin | 1.11–1.12 |
| Counterfactual replays, all policies | 3.34–3.40 |

From this directory with the development environment active:

```bash
python -B -m pytest -o addopts='' -q test_study.py
python -B evaluate.py --timings /tmp/ah-exp-0014-timings.json > /tmp/ah-exp-0014-results.json
cmp results.json /tmp/ah-exp-0014-results.json
sha256sum -c SHA256SUMS
```

## Outstanding evidence

The paper, supplement and potential associated implementation remain unverified due to cloud proxy denials. The frozen evaluator has no independent holdout cases or labels. An independent custodian would need to provide and control a new holdout evaluation of a frozen protocol and candidate. The current development evidence does not support a confirmatory claim. A subsequent protocol should predefine exact queue threshold cases, include ambiguity in observation and transition models, and compare against the strong no-query maximin baseline while tracking both long-horizon regret and absolute viability. [Source verification](SOURCE_VERIFICATION.md)
