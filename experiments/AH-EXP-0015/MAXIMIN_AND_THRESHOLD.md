# Maximin reproduction and threshold audit

AH-EXP-0014 reran byte for byte under Python 3.12.14. Its SHA-256 remains `dd2bbaba37d8999e8162d8f9319f3a32095dc8fa1fcd5f3d9b6b329b8b9094ae`. The following probes use its original paired tapes and are development diagnostics. The frozen result and FALSIFIED verdict remain preserved. [Original report](../AH-EXP-0014/REPORT.md)

## Why no-query maximin performed well

| Original study or diagnostic policy | Completion | Viability | Local regret | Terminal utility | Queries per episode |
|---|---:|---:|---:|---:|---:|
| No-query maximin | 79.04% | 94.99% | 1.390 | 8.107 | 0 |
| No-query nominal action | 55.01% | 94.99% | 0.969 | 7.006 | 0 |
| Classical EVSI | 67.64% | 94.99% | 0.891 | 7.529 | 1.206 |
| Classical EVSI at zero price | 72.40% | 94.99% | 0.807 | 7.823 | 2.154 |
| Distributionally robust EVSI | 66.47% | 94.99% | 0.896 | 7.492 | 1.042 |

**Action selection explains the strongest observed difference.** Both no-query policies saw the same information, yet maximin prioritized caution and gained 24.02 points in completion. In the initial boundary queue state, nominal expected local reward was 1.139 for normal and 0.923 for caution. Worst-model values reversed the order (0.507 and 0.919). Caution reliably clears one unit for the original ordinary load support; normal can clear two at low load but fails above 0.58. Maximin averaged **7.49 caution, 0.27 normal and 1.04 recovery** steps per episode. Classical EVSI averaged **5.65, 1.29 and 1.92**, respectively. At visited decision states, maximin and the nominal local optimizer disagreed on 1.81 choices per maximin episode.

**State visits and objective matter.** Maximin visited states with prior failures on 1.96 decisions per episode versus 4.27 for classical EVSI, and finished with lower mean reserve (0.421 versus 0.484). The local oracle penalizes choosing caution when normal would have cleared more work at that exact step. It compares actions at the policy's own visited states and omits value or damage downstream. The terminal score rewards finishing. That mismatch explains why the policy with higher local regret can perform better on the task. The replay does not decompose the effect of action choice from its downstream effect on state occupancy.

**Acquisition price explains some of the gap.** Free classical EVSI improved completion by 4.75 points versus the charged rule, with unchanged modeled reserve dynamics. It remained 6.64 points below maximin overall. These probes change the query price both at selection and scoring. The data support neither a universal benefit nor a universal penalty for information: in the original thermal environment, free EVSI reached 76.37% completion and maximin reached 72.40%.

**Model mismatch can reverse the advantage.** In the original thermal mismatch stratum, maximin completed 12.11% versus 28.13% for the no-query nominal policy and 22.27% for classical EVSI. The historical thermal mismatch changes actual service thresholds and heating, while the original maximin probability rules share one transition model. A cautious service can consequently consume time and reserve without completing work. A two-environment result with this simulator and prior family does not isolate mismatch from altered action visitation. The queue completion advantage dominated the aggregate, and all policies struggled with the nonlinear queue's absolute viability.

## Exact arrival stress

| High-high disturbance | IEEE binary64 hexadecimal | Even/odd arrivals |
|---|---|---:|
| Original ordinary sum / immediate predecessor | `0x1.8f5c28f5c28f5p-1` | 1 / 0 |
| Float literal used by the frozen threshold | `0x1.8f5c28f5c28f6p-1` | 2 / 2 |
| Immediate successor | `0x1.8f5c28f5c28f7p-1` | 2 / 2 |

The lower case recreated the old ordinary outputs. Exact and above had identical completion and viability rankings and rates in these tapes. The new input changes the threshold crossing without editing the frozen arrival function, while the caution service test still succeeds on all three values. The original nonlinear stratum's higher value is a different perturbation and is excluded from these pooled rounding comparisons.

| Policy | Completion below → exact | Viability below → exact |
|---|---:|---:|
| No-query maximin | 100.00% → 97.89% | 100.00% → 97.89% |
| Classical EVSI | 70.78% → 70.00% | 100.00% → 87.66% |
| Distributionally robust EVSI | 68.05% → 67.27% | 100.00% → 87.58% |
| Random acquisition | 63.83% → 63.20% | 100.00% → 84.06% |
| Entropy | 54.61% → 54.06% | 100.00% → 82.66% |
| Variance | 52.42% → 52.11% | 100.00% → 81.17% |
| Worst-case EVSI | 47.42% → 47.11% | 100.00% → 77.97% |
| Frozen homeostasis | 39.37% → 39.37% | 100.00% → 74.77% |

The **completion ranking persisted** across all five ordinary strata pooled. The viability tie broke sharply. There were 27 paired viability losses for maximin and 159 for historical DR-EVSI across 1,280 ordinary queue tapes. This rules out the threshold bug as the sole explanation for maximin's relative completion advantage on these tapes. It also shows why the original perfect ordinary-queue viability was misleading. [Diagnostic data](diagnostics.json)
