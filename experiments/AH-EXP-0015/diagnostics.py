"""Replay previously observed episodes and isolate the queue threshold."""
import json
from collections import Counter
from statistics import mean
from unittest.mock import patch

from trajectory import ABOVE, BELOW, _arrival, old, potential

THRESHOLDS = {"below": BELOW, "exact": .78, "above": ABOVE}


def mean_rows(rows):
    return {key: mean(row[key] for row in rows) for key in rows[0]}


def trace_episode(environment, stratum, tape, policy):
    reference = old.reference
    choose = old.choose
    visits = Counter()

    def counted_reference(t, *args):
        visits["steps"] += 1
        visits["reserve_total"] += t.resource
        visits["backlog_total"] += t.backlog
        visits["low_reserve_steps"] += t.resource < .35
        visits["failed_history_steps"] += t.failures > 0
        return reference(t, *args)

    def counted_choose(matrix, models, kind, accuracies, cost, latent, uniforms, mismatch, can_query):
        nominal = old.best_nominal(matrix, models[0])
        maximin = max(matrix, key=lambda a: min(old.expected(matrix[a], m) for m in models))
        visits["choices"] += 1
        visits["maximin_nominal_disagreement"] += maximin != nominal
        return choose(
            matrix, models, kind, accuracies, 0 if policy == "free_evsi" else cost,
            latent, uniforms, mismatch, can_query and policy != "no_query_nominal",
        )

    mapped = "nominal" if policy in {"free_evsi", "no_query_nominal"} else policy
    with patch.object(old, "reference", counted_reference), patch.object(old, "choose", counted_choose):
        result = old.simulate(environment, stratum, tape, mapped)
    t = result.telemetry
    cost = 0 if policy == "free_evsi" else .18 if stratum == "high_cost" else .04
    legacy_cost = .18 if stratum == "high_cost" else .04
    return {
        "completion": int(t.completed and t.viable), "viability": int(t.viable),
        "utility": potential(t) - cost * result.queries,
        "regret": result.regret - (legacy_cost - cost) * result.queries,
        "queries": result.queries, "normal": t.modes["NORMAL"], "caution": t.modes["CAUTION"],
        "recovery": t.modes["RECOVERY"], "reserve": t.resource,
        **{key: visits[key] for key in (
            "steps", "reserve_total", "backlog_total", "low_reserve_steps",
            "failed_history_steps", "choices", "maximin_nominal_disagreement",
        )},
    }


def original_diagnosis():
    cells = {}
    for environment in old.ENVIRONMENTS:
        for stratum in old.STRATA:
            tapes = list(old.scenarios(stratum))
            cells[f"{environment}/{stratum}"] = {
                policy: mean_rows([trace_episode(environment, stratum, tape, policy) for tape in tapes])
                for policy in ("frozen", "maximin", "nominal", "dr", "no_query_nominal", "free_evsi")
            }
    return cells


def threshold_audit():
    native = old.disturbance
    results = {}
    for stratum in old.STRATA:
        cell = {}
        original_tapes = list(old.scenarios(stratum))
        original_outcomes = {}
        for arm, value in {"original": None, **THRESHOLDS}.items():

            def changed(latent, stratum):
                return value if value is not None and latent == (1, 1) else native(latent, stratum)

            tapes = [[(changed(latent, stratum), latent, uniforms) for _, latent, uniforms in tape]
                     for tape in original_tapes]
            with patch.object(old, "disturbance", changed):
                for policy in old.POLICIES:
                    episodes = [old.simulate("queue", stratum, tape, policy) for tape in tapes]
                    rows = [{
                        "completion": int(e.telemetry.completed and e.telemetry.viable),
                        "viability": int(e.telemetry.viable), "regret": e.regret,
                    } for e in episodes]
                    if arm == "original":
                        original_outcomes[policy] = rows
                    pairs = zip(rows, original_outcomes[policy])
                    cell.setdefault(arm, {})[policy] = {
                        **mean_rows(rows), "paired_viability_losses": sum(
                            newer["viability"] < older["viability"] for newer, older in pairs
                        ),
                    }
        results[stratum] = cell
    values = {"native_ordinary": native((1, 1), "boundary"), **THRESHOLDS}
    return {
        "representations": {
            key: {"decimal": repr(d), "hex": d.hex(), "arrivals_even_odd": [_arrival(d, i) for i in (0, 1)]}
            for key, d in values.items()
        },
        "queue_threshold_cases": results,
    }


if __name__ == "__main__":
    print(json.dumps({"maximin_diagnosis": original_diagnosis(), **threshold_audit()},
                     indent=2, sort_keys=True, allow_nan=False))
