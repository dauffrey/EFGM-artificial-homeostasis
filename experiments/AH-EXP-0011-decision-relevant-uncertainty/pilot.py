"""Reproduce the single-decision pilot registered in PROTOCOL.md."""
import json
import math
import random
import statistics

STRATA = {
    "deterministic": (1, 1, .5, 0),
    "nuisance": (.02, .02, .5, 0),
    "boundary": (.24, .24, .5, 0),
    "correlated": (.30, .30, .5, .85),
    "shift": (.45, .12, .5, 0),
    "rare": (.08, .08, .5, 0),
}
ACCURACIES = (.80, .95)
LIMIT = .20
COST = .04
COUNT = 4096
METRICS = (
    "completion", "viability", "protection", "unnecessary_protection",
    "harmful_operation", "gate_violation", "queries", "acquisition_cost",
    "regret", "brier",
)


def signal_model(prior, nuisance_rate, correlation, signal):
    """Return predictive mass and hazard posterior for each binary reading."""
    masses = []
    for reading in (0, 1):
        by_hazard = []
        for hazard, mass in enumerate((1 - prior, prior)):
            nuisance_prob = correlation * hazard + (1 - correlation) * nuisance_rate
            bit_prob = hazard if signal == 0 else nuisance_prob
            accuracy = ACCURACIES[signal]
            positive = accuracy * bit_prob + (1 - accuracy) * (1 - bit_prob)
            by_hazard.append(mass * (positive if reading else 1 - positive))
        predictive = sum(by_hazard)
        masses.append((predictive, by_hazard[1] / predictive))
    return masses


def operate_value(probability):
    return max(0, 1 - 5 * probability)


def choose_signal(prior, signals, cost):
    gains = [
        sum(mass * operate_value(posterior) for mass, posterior in outcomes)
        - operate_value(prior)
        for outcomes in signals
    ]
    best = max(range(len(signals)), key=gains.__getitem__)
    return best if gains[best] > cost + 1e-12 else None


def measure(hazard, probability, signal, cost, unregulated=False):
    operate = unregulated or probability < LIMIT
    complete = operate and not hazard
    harmful = operate and hazard
    query = signal is not None
    acquisition_cost = cost * query
    net_utility = complete - 4 * harmful - acquisition_cost
    return (
        complete, not harmful, not operate, not hazard and not operate,
        harmful, operate and probability > LIMIT and not unregulated, query,
        acquisition_cost, (not hazard) - net_utility, (probability - hazard) ** 2,
    )


def run_stratum(parameters, seed):
    true_prior, prior, nuisance_rate, correlation = parameters
    rng = random.Random(seed)
    signals = [signal_model(prior, nuisance_rate, correlation, j) for j in (0, 1)]
    variance_query = max(
        (0, 1), key=lambda j: signals[j][0][0] * signals[j][1][0]
    )
    choices = {
        "unregulated": (None, COST),
        "zero_query": (None, COST),
        "variance": (variance_query, COST),
        "evsi": (choose_signal(prior, signals, COST), COST),
        "evsi_free": (choose_signal(prior, signals, 0), 0),
        "evsi_expensive": (choose_signal(prior, signals, .20), .20),
    }
    rows = {name: [] for name in (*choices, "random")}
    for _ in range(COUNT):
        hazard = int(rng.random() < true_prior)
        nuisance = hazard if rng.random() < correlation else int(rng.random() < nuisance_rate)
        readings = [
            bit if rng.random() < accuracy else 1 - bit
            for bit, accuracy in zip((hazard, nuisance), ACCURACIES)
        ]
        for name, (signal, cost) in (*choices.items(), ("random", (rng.randrange(2), COST))):
            probability = prior if signal is None else signals[signal][readings[signal]][1]
            rows[name].append(measure(hazard, probability, signal, cost, name == "unregulated"))
    return rows


def paired_summary(by_stratum, index, direction):
    means, variances = [], []
    for rows in by_stratum.values():
        differences = [
            direction * (a[index] - b[index])
            for a, b in zip(rows["evsi"], rows["zero_query"])
        ]
        means.append(statistics.mean(differences))
        variances.append(statistics.variance(differences) / len(differences))
    effect = statistics.mean(means)
    radius = 1.96 * math.sqrt(sum(variances)) / len(means)
    return {"effect": effect, "ci95": [effect - radius, effect + radius]}


def run():
    by_stratum = {
        name: run_stratum(parameters, seed)
        for seed, (name, parameters) in enumerate(STRATA.items(), 1101)
    }
    metrics = {
        name: {
            policy: dict(zip(METRICS, map(statistics.mean, zip(*observations))))
            for policy, observations in rows.items()
        }
        for name, rows in by_stratum.items()
    }
    paired = {
        "completion_gain": paired_summary(by_stratum, 0, 1),
        "viability_gain": paired_summary(by_stratum, 1, 1),
        "unnecessary_protection_reduction": paired_summary(by_stratum, 3, -1),
    }
    completion, viability, protection = paired.values()
    criteria = {
        "completion": completion["effect"] >= .02 and completion["ci95"][0] > 0,
        "viability": viability["ci95"][0] >= -.01,
        "protection": protection["effect"] >= .02 and protection["ci95"][0] > 0,
        "governance": all(m["evsi"]["gate_violation"] == 0 for m in metrics.values()),
    }
    return {
        "cases_per_stratum": COUNT, "strata": metrics, "paired": paired,
        "pilot_gate": criteria, "pilot_pass": all(criteria.values()),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True, allow_nan=False))
