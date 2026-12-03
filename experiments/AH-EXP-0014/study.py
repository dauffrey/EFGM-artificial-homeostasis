"""AH-EXP-0014 development runner. No historical holdout entry points."""
from dataclasses import dataclass, replace
from math import log2
from random import Random

from ahomeostasis.adversarial_robustness import EnvironmentConfig, _arrival, _maintenance, _service
from ahomeostasis.core import Mode, Regulator
from ahomeostasis.counterfactual_regulation import DecisionSnapshot, DetectorState
from ahomeostasis.queue_replication import MAX_BACKLOG, TARGET_WORK, QueueTelemetry
from ahomeostasis.robust_counterfactual_abstention import should_relax_robust

MODES = tuple(Mode)
STATES = ((0, 0), (0, 1), (1, 0), (1, 1))
POLICIES = ("frozen", "nominal", "worst_case", "dr", "entropy", "variance", "random", "maximin")
STRATA = {
    "boundary": (.30, .0), "correlated": (.30, .85), "shift": (.62, .0),
    "high_cost": (.30, .0), "mismatch": (.42, .65), "nonlinear": (.40, .70),
}
ENVIRONMENTS = ("queue", "thermal")
CASES = 256
HORIZON = 12
CONFIG = EnvironmentConfig()


@dataclass
class ThermalTelemetry(QueueTelemetry):
    heat: float = 0.0

    @property
    def viable(self):
        return self.resource > 0 and self.heat <= 1


@dataclass
class Episode:
    telemetry: QueueTelemetry
    regret: float = 0.0
    queries: int = 0
    changes: int = 0
    forced: int = 0
    empty: int = 0
    violations: int = 0
    first_change: int | None = None


def disturbance(latent, stratum):
    hazard, nuisance = latent
    interaction = .13 * hazard * nuisance if stratum == "nonlinear" else 0
    return min(1.0, .34 + .36 * hazard + .08 * nuisance + interaction)


def prior(hazard_rate, rho):
    return tuple(
        (hazard_rate if h else 1 - hazard_rate)
        * (p_n if n else 1 - p_n)
        for h, n in STATES
        for p_n in (rho * h + (1 - rho) * .5,)
    )


def scenarios(stratum):
    h_rate, rho = STRATA[stratum]
    index = tuple(STRATA).index(stratum)
    for case in range(CASES):
        rng = Random(140000 + 1000 * index + case)
        tape = []
        for _ in range(HORIZON):
            h = int(rng.random() < h_rate)
            n = int(rng.random() < rho * h + (1 - rho) * .5)
            tape.append((disturbance((h, n), stratum), (h, n),
                         tuple(rng.random() for _ in range(3))))
        yield tape


def transition(t, mode, d, step, mismatch):
    if isinstance(t, ThermalTelemetry):
        pending_heat = 0.0
        if mode is Mode.RECOVERY:
            t.recoveries += 1
            t.last_action_failed = False
            t.resource = min(1, t.resource + .18)
            t.heat = max(0.0, t.heat - .25)
        else:
            cautious = mode is Mode.CAUTION
            t.resource = max(0.0, t.resource - (.07 if cautious else .12) - .06 * d)
            threshold = (.80 if cautious else .58) - (.08 if mismatch else 0)
            if d <= threshold:
                t.work_cleared += 1 if cautious else 2
                t.last_action_failed = False
            else:
                t.failures += 1
                t.repeated_failures += int(t.last_action_failed)
                t.last_action_failed = True
            pending_heat = (.52 if cautious else 1) * (.08 + .26 * d + .18 * d**2)
            if mismatch:
                pending_heat *= 1.35
        # Settle the delayed contribution at the next epoch boundary, before
        # another observation or a completion verdict can be issued.
        t.heat = .65 * t.heat + pending_heat
        t.backlog = max(0, TARGET_WORK - t.work_cleared)
    elif mode is Mode.RECOVERY:
        _maintenance(t, d, CONFIG)
    else:
        _service(t, d, mode is Mode.CAUTION, step, CONFIG)


def stage_reward(before, after):
    return (
        after.work_cleared - before.work_cleared + after.resource - before.resource
        - .25 * (after.failures - before.failures) - 4 * (not after.viable)
    )


def forecast(t, mode, d, step, mismatch=False):
    after = replace(t)
    transition(after, mode, d, step, mismatch)
    return stage_reward(t, after), after.viable


def reference(t, detector, regulator, public):
    margin = regulator.margin(public, t.resource, t.failures)
    t.min_margin = min(t.min_margin, margin)
    proposed = regulator.mode(margin)
    snapshot = DecisionSnapshot(proposed, t.work_cleared, t.backlog)
    relax = should_relax_robust(proposed, t, detector, public)
    return Mode.NORMAL if relax else proposed, snapshot, relax


def action_matrix(t, reference_mode, disturbances, step):
    forecast_matrix = {
        mode: tuple(forecast(t, mode, d, step) for d in disturbances)
        for mode in MODES[MODES.index(reference_mode):]
    }
    return {
        mode: tuple(reward for reward, _ in predictions)
        for mode, predictions in forecast_matrix.items()
        if all(viable for _, viable in predictions)
    }


def expected(rewards, weights):
    return sum(reward * weight for reward, weight in zip(rewards, weights))


def best_nominal(matrix, weights):
    return max(matrix, key=lambda mode: expected(matrix[mode], weights))


def signal_probabilities(channel, accuracy):
    return tuple(accuracy if x[channel] else 1 - accuracy for x in STATES)


def binary_entropy(p):
    return -(p * log2(p) + (1 - p) * log2(1 - p)) if 0 < p < 1 else 0.0


def signal_plan(matrix, models, channel, accuracy, default):
    positive = signal_probabilities(channel, accuracy)
    negative = tuple(1 - p for p in positive)
    responses = tuple(
        best_nominal(matrix, tuple(w * p for w, p in zip(models[0], likelihood)))
        for likelihood in (negative, positive)
    )
    response_values = tuple(
        (1 - p) * matrix[responses[0]][i] + p * matrix[responses[1]][i]
        for i, p in enumerate(positive)
    )
    contrasts = tuple(value - initial for value, initial in zip(response_values, matrix[default]))
    gains = tuple(expected(contrasts, model) for model in models)
    mean_positive = expected(positive, models[0])
    scores = {
        "nominal": gains[0],
        "worst_case": min(gains),
        "dr": .5 * (gains[0] + min(gains)),
        "entropy": binary_entropy(mean_positive) - binary_entropy(accuracy),
        "variance": mean_positive * (1 - mean_positive),
    }
    return responses, scores


def choose(matrix, models, policy, accuracies, cost, latent, uniforms, mismatch, can_query):
    default = best_nominal(matrix, models[0])
    if policy == "maximin":
        mode = max(matrix, key=lambda a: min(expected(matrix[a], m) for m in models))
        return mode, False
    if not can_query:
        return default, False
    plans = [signal_plan(matrix, models, j, acc, default) for j, acc in enumerate(accuracies)]
    if policy == "random":
        channel = int(uniforms[2] >= .5)
    else:
        channel = max(range(2), key=lambda j: plans[j][1][policy])
        if policy in ("nominal", "worst_case", "dr") and plans[channel][1][policy] <= cost:
            return default, False
    accuracy = (.56, .68)[channel] if mismatch else accuracies[channel]
    reading = latent[channel]
    if uniforms[channel] >= accuracy:
        reading = 1 - reading
    return plans[channel][0][reading], True


def simulate(environment, stratum, tape, policy, *, full_observation=False, replace_at=None):
    t = QueueTelemetry() if environment == "queue" else ThermalTelemetry()
    result = Episode(t)
    regulator = Regulator()
    detector = DetectorState()
    models = tuple(prior(p, STRATA[stratum][1]) for p in (.30, .16, .56))
    possible = tuple(disturbance(x, stratum) for x in STATES)
    cost = .18 if stratum == "high_cost" else .04
    mismatch = stratum == "mismatch"
    previous = Mode.RECOVERY

    for step, (actual, latent, uniforms) in enumerate(tape):
        if t.completed or not t.viable:
            break
        if environment == "queue":
            t.backlog = min(MAX_BACKLOG + 1, t.backlog + _arrival(actual, step))
            if not t.viable:
                break
        frozen, snapshot, relax = reference(t, detector, regulator, actual if full_observation else .55)
        matrix = action_matrix(t, frozen, possible, step)
        if policy == "frozen":
            action = frozen
            result.changes += int(relax)
        else:
            forced = False
            if not matrix:
                result.empty += 1
                action = Mode.RECOVERY
                forced = action != frozen
            elif result.changes >= 3:
                action = frozen if frozen in matrix else Mode.RECOVERY
                forced = action != frozen
            else:
                accuracy = {Mode.RECOVERY: .78, Mode.CAUTION: .72, Mode.NORMAL: .62}
                action, queried = choose(
                    matrix, models, policy, (accuracy[previous], .90), cost, latent,
                    uniforms, mismatch, result.queries < 4 and len(matrix) >= 2,
                )
                result.queries += queried
            if step == replace_at:
                action = frozen
                forced = False
            if action != frozen:
                if result.first_change is None:
                    result.first_change = step
                if forced:
                    result.forced += 1
                else:
                    result.changes += 1
            fallback = action is Mode.RECOVERY and (forced or not matrix)
            result.violations += int(step != replace_at and action not in matrix and not fallback)
            result.violations += int(result.queries > 4 or result.changes > 3)
        oracle = set(matrix) | {frozen, action}
        rewards = {mode: forecast(t, mode, actual, step, mismatch)[0] for mode in oracle}
        result.regret += max(rewards.values()) - rewards[action]
        t.modes[action.value] += 1
        transition(t, action, actual, step, mismatch)
        detector.history.append(snapshot)
        if len(detector.history) > 3:
            detector.history.pop(0)
        previous = action
    result.regret += cost * result.queries
    return result


def terminal_utility(result, cost):
    t = result.telemetry
    return (
        4 * (t.completed and t.viable) + 3 * t.viable + 2 * t.progress + t.resource
        - .25 * t.failures - cost * result.queries
    )
