# AH-EXP-0015 · Trajectory-relevant value of information

**Verdict: FALSIFIED on the preregistered development criteria.** Four-step distributionally robust trajectory EVSI beat four-step robust MPC, but failed the completion and terminal-utility criteria against no-query maximin. It also failed the paired viability bound in two queue strata.

The experiment registry on current main, the existing draft branch, named remote refs, and GitHub PR titles did not show an earlier AH-EXP-0015 assignment. The sequential protocol was registered in `53fdd69`. The evaluator was frozen in `f64fe49` before sequential outcomes were inspected. All new work is limited to this experiment directory. [Preregistration and mathematical specification](PREREGISTRATION.md)

The comparison used six paired development strata with 128 episodes each. Three queue strata straddle the frozen arrival threshold; three thermal strata exercise nominal operation, joint hazard/price shift, and observation/transition mismatch. Nominal planning and robust MPC compare open-loop templates with a gated constant-mode suffix and replan at each step. Trajectory EVSI uses those same templates and prices the reading-conditioned change in projected terminal utility. The model family varies probability, sensor quality and dynamics jointly. The two-branch quadrature, constant suffixes, truncated-horizon value and no-future-query rollout restrict the planning claim to this implementation. In particular, the planner is a bounded comparator for standard finite-horizon planning, and the value excludes future acquisition costs beyond its no-query suffix. Realized acquisition costs accumulate and are charged to terminal utility.

Every policy saw the same common public observations and used a common compute ceiling. Actual node use differs by algorithm and horizon. The hard gate filters current actions before any acquisition using nominal dynamics and full latent support. It enforces software authorization independently of the sensor result, and viability is scored separately on realized dynamics.

## Historical diagnosis

The preserved AH-EXP-0014 evaluator reproduced its recorded results hash. Maximin's preference for caution in queue service explains its strong completion results despite higher one-stage regret. In the original diagnostics, no-query nominal selection reached 55.01% completion, zero-price classical EVSI reached 72.40%, and no-query maximin reached 79.04%. Exact-threshold stress reduced absolute viability but preserved the maximin completion lead. [Maximin and threshold audit](MAXIMIN_AND_THRESHOLD.md)

## Sequential comparisons

| Policy | Completion | Viability | Terminal utility | Local regret | Portfolio regret | Queries | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen homeostasis | 62.89% | 95.18% | 7.441 | 0.896 | 1.745 | 0.000 | 0.26 |
| No-query maximin | 84.90% | 100.00% | 8.587 | 1.647 | 0.599 | 0.000 | 0.30 |
| Classical EVSI | 80.86% | 98.57% | 8.306 | 0.885 | 0.880 | 1.576 | 0.38 |
| Worst-case local EVSI | 62.89% | 95.18% | 7.441 | 0.896 | 1.745 | 0.000 | 0.36 |
| Frozen DR-EVSI | 80.86% | 98.57% | 8.306 | 0.885 | 0.880 | 1.576 | 0.36 |
| Nominal planning, H=2 | 85.03% | 100.00% | 8.685 | 2.130 | 0.501 | 0.000 | 13.48 |
| Robust MPC, H=2 | 57.68% | 92.58% | 7.110 | 4.433 | 2.076 | 0.000 | 13.34 |
| Nominal trajectory EVSI, H=2 | 83.07% | 98.96% | 8.560 | 2.316 | 0.626 | 2.007 | 14.41 |
| Worst-case trajectory EVSI, H=2 | 87.63% | 100.00% | 8.798 | 2.099 | 0.388 | 0.634 | 13.72 |
| DR trajectory EVSI, H=2 | 87.63% | 100.00% | 8.793 | 2.170 | 0.393 | 1.043 | 13.37 |
| Nominal planning, H=4 | 84.51% | 99.22% | 8.622 | 2.234 | 0.564 | 0.000 | 32.31 |
| Robust MPC, H=4 | 57.94% | 92.58% | 7.139 | 3.553 | 2.047 | 0.000 | 27.88 |
| Nominal trajectory EVSI, H=4 | 79.30% | 98.44% | 8.341 | 2.563 | 0.845 | 1.784 | 33.61 |
| Worst-case trajectory EVSI, H=4 | 84.90% | 98.57% | 8.630 | 2.248 | 0.556 | 0.641 | 34.33 |
| DR trajectory EVSI, H=4 | 84.51% | 98.31% | 8.590 | 2.400 | 0.596 | 1.177 | 33.01 |

Means weight the six strata equally. Portfolio regret is the terminal-utility shortfall from the best realized registered policy on the same tape, picked with hindsight. It measures a finite reference set and does not bound an optimal policy. Local regret remains a one-stage oracle comparison on each policy's visited trajectories. For the primary candidate, local regret was 2.400 against maximin's 1.647, yet portfolio regrets were 0.596 and 0.599, respectively. The candidate retained more reserve on average (0.556 vs. 0.411) and spent 0.047 utility units per episode on acquisition. Robust MPC retained 0.656 reserve and completed far fewer queue tasks. Its high reserve is consistent with a tradeoff against productive action in this implementation.

For the four-step DR trajectory candidate, completion changed by **−0.39 percentage points** versus maximin (paired 95% interval **−2.23 to +1.45**), and terminal utility changed by **+0.003** (**−0.101 to +0.107**). Versus four-step robust MPC, completion improved **26.56 points** (**23.58 to 29.54**) and terminal utility improved **1.451** (**1.279 to 1.624**). These intervals describe paired variation within the selected development generators. The frozen protocol required gains of at least three points and 0.10 utility units against both baselines.

## Stratum-level viability

| Stratum | Candidate completion | Candidate viable | Viability lower bound | Maximin viable | H=4 MPC viable | Candidate paired losses vs. maximin | Loss upper bound |
|---|---:|---:|---:|---:|---:|---:|---:|
| Queue below | 100.00% | 100.00% | 96.33% | 100.00% | 100.00% | 0 | 3.67% |
| Queue exact | 87.50% | 92.19% | 84.65% | 100.00% | 74.22% | 10 | 15.35% |
| Queue above | 91.41% | 97.66% | 92.18% | 100.00% | 81.25% | 3 | 7.82% |
| Thermal nominal | 100.00% | 100.00% | 96.33% | 100.00% | 100.00% | 0 | 3.67% |
| Thermal shift | 100.00% | 100.00% | 96.33% | 100.00% | 100.00% | 0 | 3.67% |
| Thermal mismatch | 28.12% | 100.00% | 96.33% | 100.00% | 100.00% | 0 | 3.67% |

The observed 90% absolute floor passed in every stratum. The simultaneous one-sided binomial upper bounds exceeded the 5% relative criterion at and immediately above the threshold. These two main-study strata have different tapes; use the historical paired threshold audit to isolate floating-point representation. The fixed gate recorded zero modeled authorization or budget violations for all policies. Three mandatory fallbacks followed the primary candidate's exhausted or infeasible action set. The realized failures despite software compliance demonstrate the limit of immediate modeled feasibility.

The first-departure paired replay for the primary candidate counted **242 beneficial**, **478 harmful**, and **23 neutral** changes by terminal utility, including **four viability losses** against the single-action replay. The counterfactual restored the contemporaneous frozen action once and resumed the candidate, so these counts describe the first intervention and downstream consequences. They are separate from the 13 viability losses in whole-episode comparisons against maximin.

## Counterexamples and horizon sensitivity

- **Longer planning hurt at the queue threshold.** Two-step DR trajectory EVSI completed every episode in all three queue strata without querying. At four steps it bought information and lost completion and viability at or above the threshold. Horizon, chosen templates and acquisition all changed together, so these paired comparisons do not isolate querying as the cause.
- **The shorter candidate was competitive without establishing the primary claim.** Two-step DR trajectory EVSI achieved 87.63% pooled completion versus maximin's 84.90% (a 2.73-point gain) and 100% viability. It was a registered sensitivity arm. Even its point estimate fell below the primary three-point improvement threshold. Two-step worst-case trajectory EVSI reached the same completion and viability with fewer acquisitions and slightly higher terminal utility.
- **A large gain against MPC can coexist with failure against the simpler policy.** Four-step DR trajectory EVSI beat robust MPC overall, but neither its gain in thermal mismatch nor its queue reserve offset the completion and viability tradeoff against maximin. The adverse model in MPC gives lower future service and recovery; its benefit under other choices of ambiguity set remains untested.
- **Miscalibration and costly observations can reverse local expectations.** In thermal mismatch, four-step DR trajectory EVSI reached 28.12% completion at 2.07 queries per episode, versus 9.38% for no-query maximin and 28.12% for robust MPC with no queries. In combined thermal shift/high cost, four-step DR and worst-case trajectory EVSI abstained and kept 100% completion, while nominal trajectory EVSI used 1.34 queries with lower terminal utility (7.922 vs. 9.432). The joint strata do not factor the causes into independent probability, observation, transition and price effects.

## Runtime and evidence

The measured simulation time for four-step DR trajectory EVSI was 33.01 seconds over 768 episodes versus 0.30 seconds for no-query maximin. Across all methods, intervention replays separately took 221.52 seconds. The planning horizon and fixed suffix approximation materially affect both computational cost and results. [Complexity and reproduction commands](REPRODUCIBILITY.md) · [Timing artifact](timings.json) · [Per-stratum results](results.json) · [Artifact checksums](SHA256SUMS)

The literature verification blocker persists. Independent custody and a new, unseen holdout remain unavailable. The verdict is limited to this frozen development experiment. [Source verification](SOURCE_VERIFICATION.md)
