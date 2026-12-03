"""Evaluate the frozen AH-EXP-0015 development protocol."""
import argparse
import json
from math import comb, sqrt
from pathlib import Path
from statistics import mean, variance
from time import perf_counter

from trajectory import CASES, POLICIES, STRATA, cases, named, potential, simulate

PRIMARY = "trajectory_dr_h4"
BASELINES = ("maximin_h1", "mpc_h4")
ALPHA = .05 / len(STRATA)


def binomial_upper(count, n, alpha=ALPHA):
    if count == n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(55):
        p = (lo + hi) / 2
        cdf = sum(comb(n, k) * p**k * (1 - p)**(n - k) for k in range(count + 1))
        if cdf > alpha:
            lo = p
        else:
            hi = p
    return hi


def paired_interval(groups):
    estimate = mean(map(mean, groups))
    radius = 1.96 * sqrt(sum(variance(g) / len(g) for g in groups)) / len(groups)
    return {"estimate": estimate, "ci95": [estimate - radius, estimate + radius]}


def metrics(result, cost):
    t = result.telemetry
    return {
        "completion": int(t.completed and t.viable), "viability": int(t.viable),
        "reserve": t.resource, "utility": potential(t) - result.queries * cost,
        "local_regret": result.regret, "queries": result.queries, "query_cost": result.queries * cost,
        "violations": result.violations, "forced_changes": result.forced, "changes": result.changes,
    }


def evaluate():
    cells = {}
    durations = {named(p): 0.0 for p in POLICIES}
    audit_seconds = 0.0
    comparisons = {base: {"completion": [], "utility": []} for base in BASELINES}
    for stratum in STRATA:
        rows = {name: [] for name in durations}
        audits = {name: dict(beneficial=0, harmful=0, neutral=0, viability_loss=0) for name in rows}
        cost = .18 if stratum == "thermal_shift" else .04
        for tape in cases(stratum):
            episode = {}
            for policy in POLICIES:
                name = named(policy)
                start = perf_counter()
                result = simulate(stratum, tape, policy)
                durations[name] += perf_counter() - start
                row = metrics(result, cost)
                episode[name] = row
                if result.first_change is not None:
                    start = perf_counter()
                    replaced = simulate(stratum, tape, policy, replace_at=result.first_change)
                    audit_seconds += perf_counter() - start
                    counterfactual = metrics(replaced, cost)
                    diff = row["utility"] - counterfactual["utility"]
                    label = "beneficial" if diff > 1e-12 else "harmful" if diff < -1e-12 else "neutral"
                    audits[name][label] += 1
                    audits[name]["viability_loss"] += counterfactual["viability"] > row["viability"]
            best = max(row["utility"] for row in episode.values())
            for name, row in episode.items():
                rows[name].append({**row, "hindsight_portfolio_regret": best - row["utility"]})
        cell = {}
        for name, records in rows.items():
            losses = sum(a["viability"] < b["viability"] for a, b in zip(records, rows["maximin_h1"]))
            gains = sum(a["viability"] > b["viability"] for a, b in zip(records, rows["maximin_h1"]))
            failures = sum(not a["viability"] for a in records)
            cell[name] = {
                "means": {key: mean(row[key] for row in records) for key in records[0]},
                "viability": {"count": CASES - failures, "lower_bound": 1 - binomial_upper(failures, CASES),
                              "losses_vs_maximin": losses, "gains_vs_maximin": gains,
                              "loss_upper_bound": binomial_upper(losses, CASES)},
                "first_departure_counterfactual": audits[name],
            }
        for base, grouped in comparisons.items():
            for metric, groups in grouped.items():
                groups.append([a[metric] - b[metric] for a, b in zip(rows[PRIMARY], rows[base])])
        cells[stratum] = cell
    intervals = {base: {metric: paired_interval(groups) for metric, groups in grouped.items()}
                 for base, grouped in comparisons.items()}
    criteria = {
        f"{metric}_vs_{base}": value["estimate"] >= (.03 if metric == "completion" else .10)
        and value["ci95"][0] > 0
        for base, groups in intervals.items() for metric, value in groups.items()
    }
    criteria.update({
        "absolute_viability_every_stratum": all(c[PRIMARY]["means"]["viability"] >= .90 for c in cells.values()),
        "paired_viability_every_stratum": all(c[PRIMARY]["viability"]["loss_upper_bound"] <= .05
                                             for c in cells.values()),
        "zero_violations": all(c[PRIMARY]["means"]["violations"] == 0 for c in cells.values()),
    })
    return ({
        "experiment": "AH-EXP-0015", "cases_per_stratum": CASES, "strata": cells, "criteria": criteria,
        "paired_intervals": intervals, "development_pass": all(criteria.values()),
    }, {"simulation_seconds": durations, "first_departure_replay_seconds": audit_seconds})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--timings", type=Path)
    args = parser.parse_args()
    evidence, timings = evaluate()
    if args.timings:
        args.timings.write_text(json.dumps(timings, indent=2, sort_keys=True) + "\n")
    print(json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False))
