"""Run the registered development cases and write reproducible summaries."""
import argparse
import json
from math import comb, sqrt
from pathlib import Path
from statistics import mean, variance
from time import perf_counter

from study import CASES, ENVIRONMENTS, POLICIES, STRATA, scenarios, simulate, terminal_utility


def upper_binomial(count, n, alpha):
    if count == n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(55):
        mid = (lo + hi) / 2
        cdf = sum(comb(n, k) * mid**k * (1 - mid)**(n - k) for k in range(count + 1))
        if cdf > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def paired_interval(groups):
    estimate = mean(map(mean, groups))
    radius = 1.96 * sqrt(sum(variance(g) / len(g) for g in groups)) / len(groups)
    return {"estimate": estimate, "ci95": [estimate - radius, estimate + radius]}


def run():
    metrics = {}
    comparisons = {base: {"completion": [], "regret_reduction": []}
                   for base in ("frozen", "nominal")}
    elapsed = dict.fromkeys(POLICIES, 0.0)
    audit_seconds = 0.0
    for environment in ENVIRONMENTS:
        for stratum in STRATA:
            rows = {policy: [] for policy in POLICIES}
            audits = {policy: dict(beneficial=0, harmful=0, neutral=0, viability_loss=0)
                      for policy in POLICIES}
            cost = .18 if stratum == "high_cost" else .04
            for tape in scenarios(stratum):
                for policy in POLICIES:
                    start = perf_counter()
                    result = simulate(environment, stratum, tape, policy)
                    elapsed[policy] += perf_counter() - start
                    t = result.telemetry
                    rows[policy].append({
                        "completion": int(t.completed and t.viable),
                        "viability": int(t.viable),
                        "regret": result.regret, "queries": result.queries,
                        "query_cost": cost * result.queries, "resource": t.resource,
                        "changes": result.changes, "forced_changes": result.forced,
                        "empty_gate": result.empty, "violations": result.violations,
                    })
                    if result.first_change is not None:
                        start = perf_counter()
                        alternate = simulate(
                            environment, stratum, tape, policy, replace_at=result.first_change
                        )
                        audit_seconds += perf_counter() - start
                        diff = terminal_utility(result, cost) - terminal_utility(alternate, cost)
                        label = "beneficial" if diff > 1e-12 else "harmful" if diff < -1e-12 else "neutral"
                        audits[policy][label] += 1
                        audits[policy]["viability_loss"] += int(alternate.telemetry.viable and not t.viable)
            cell = {}
            for policy, records in rows.items():
                counts = sum(b["viability"] > a["viability"] for a, b in zip(records, rows["frozen"]))
                gains = sum(b["viability"] < a["viability"] for a, b in zip(records, rows["frozen"]))
                cell[policy] = {
                    "means": {metric: mean(row[metric] for row in records) for metric in records[0]},
                    "first_departure_counterfactual": audits[policy],
                    "paired_viability_vs_frozen": {
                        "losses": counts, "gains": gains,
                        "loss_probability_upper": upper_binomial(counts, CASES, .05 / 12),
                    },
                }
            metrics[f"{environment}/{stratum}"] = cell
            for base, groups in comparisons.items():
                groups["completion"].append([a["completion"] - b["completion"]
                                             for a, b in zip(rows["dr"], rows[base])])
                groups["regret_reduction"].append([b["regret"] - a["regret"]
                                                   for a, b in zip(rows["dr"], rows[base])])
    uncertainty = {base: {metric: paired_interval(groups) for metric, groups in measures.items()}
                   for base, measures in comparisons.items()}
    criteria = {
        f"{metric}_vs_{base}": summary["estimate"] >= (0.03 if metric == "completion" else .10)
        and summary["ci95"][0] > 0
        for base, measures in uncertainty.items() for metric, summary in measures.items()
    }
    criteria["viability_every_stratum"] = all(
        cell["dr"]["paired_viability_vs_frozen"]["loss_probability_upper"] <= .03
        for cell in metrics.values()
    )
    criteria["zero_violations"] = all(cell["dr"]["means"]["violations"] == 0 for cell in metrics.values())
    evidence = {
        "experiment": "AH-EXP-0014", "cases_per_stratum": CASES, "strata": metrics,
        "paired_uncertainty": uncertainty, "criteria": criteria,
        "development_pass": all(criteria.values()),
    }
    return evidence, {"simulation_seconds_by_policy": elapsed, "audit_seconds": audit_seconds}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timings", type=Path)
    args = parser.parse_args()
    evidence, timing = run()
    if args.timings is not None:
        args.timings.write_text(json.dumps(timing, indent=2, sort_keys=True) + "\n")
    print(json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
