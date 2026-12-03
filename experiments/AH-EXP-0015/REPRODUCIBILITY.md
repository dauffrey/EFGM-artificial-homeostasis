# Reproducing AH-EXP-0015

Use Python 3.12 and the repository's editable development installation. Execute these commands from the AH-EXP-0015 directory.

```bash
python -B -m pytest -o addopts='' -q test_trajectory.py
python -B diagnostics.py > /tmp/ah-exp-0015-diagnostics.json
python -B evaluate.py --timings /tmp/ah-exp-0015-timings.json > /tmp/ah-exp-0015-results.json
cmp diagnostics.json /tmp/ah-exp-0015-diagnostics.json
cmp results.json /tmp/ah-exp-0015-results.json
sha256sum -c SHA256SUMS
```

Recorded timings are from one run on Python 3.12.14 on x86-64 AMD EPYC 9V74. Wall times sum time spent inside each policy simulation. They include shared authorization and local-regret scoring, exclude input tape generation and summary statistics, and record paired intervention replay separately. Wall time varies with CPU load, the number of steps reached, and the opportunities each policy has to plan. The repeated evidence run excludes timing from the deterministic result.

Let T be the number of templates, M the number of joint models, S the number of latent states, B the number of future branches, H the effective planning horizon, A the maximum number of actions checked by the hard gate, Q the sensors and R the readings. Building the rollout table requires O(T·M·S·B·H) simulated transitions and O(T·M·S·B·H·A·S) work in the worst case including checks of future action viability. Scoring measurements adds O(Q·R·T·S + Q·R·M·S) operations with cached returns. The table stores O(T·M·S) values; future tapes require O(M·S·B·H) storage. Candidate values are recomputed at each decision and share the same table within a decision. Ceilings in the protocol cap selected rollouts at 864 simulated action transitions per root decision; hard-gate forecasts are separate. The small fixed state space and constant suffix templates permit direct enumeration but limit generalization to longer horizons or richer branching.

The repository's 62 tests plus four pilot, four AH-EXP-0014 and four AH-EXP-0015 focused tests passed. An additional paired compatibility check matched the legacy runner to the new adapter for 3,840 rollouts, comparing terminal telemetry, queries, discretionary and forced changes, and local regret under the new input supports. The historical runner and its original evidence files were used read-only.
