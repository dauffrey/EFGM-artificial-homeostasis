"""Versioned AH-EXP-0015 development simulator and scenario planner."""
from dataclasses import replace
from importlib.util import module_from_spec, spec_from_file_location
from math import inf, nextafter
from pathlib import Path
from random import Random

from ahomeostasis.adversarial_robustness import EnvironmentConfig, _arrival, _maintenance, _service
from ahomeostasis.core import Mode, Regulator
from ahomeostasis.counterfactual_regulation import DetectorState
from ahomeostasis.queue_replication import MAX_BACKLOG, QueueTelemetry

SPEC = spec_from_file_location("frozen_0014", Path(__file__).resolve().parents[1] / "AH-EXP-0014/study.py")
old = module_from_spec(SPEC)
SPEC.loader.exec_module(old)

BELOW = nextafter(.78, -inf)
ABOVE = nextafter(.78, inf)
HORIZON = 12
CASES = 128
STRATA = {
    "queue_below": (.30, BELOW), "queue_exact": (.30, .78), "queue_above": (.30, ABOVE),
    "thermal_nominal": (.30, .78), "thermal_shift": (.62, .78), "thermal_mismatch": (.42, .78),
}
LEGACY = ("frozen", "maximin", "nominal", "worst_case", "dr")
PLANNERS = ("planning", "mpc", "trajectory_nominal", "trajectory_worst", "trajectory_dr")
POLICIES = tuple((name, 1) for name in LEGACY) + tuple(
    (name, depth) for depth in (2, 4) for name in PLANNERS
)
PRIORS = tuple(old.prior(rate, .65) for rate in (.30, .16, .56))
ADVERSE = EnvironmentConfig(1.25, .80, -.08)


def named(policy):
    return f"{policy[0]}_h{policy[1]}"


def cases(stratum):
    rate, top = STRATA[stratum]
    values = (.34, .42, .70, top)
    index = tuple(STRATA).index(stratum)
    for case in range(CASES):
        rng = Random(151000 + 1000 * index + case)
        tape = []
        for _ in range(HORIZON):
            h = int(rng.random() < rate)
            n = int(rng.random() < (.65 * h + .175))
            uniforms = tuple(rng.random() for _ in range(3))
            tape.append((values[2 * h + n], (h, n), uniforms))
        yield tape


def preferred(t, detector):
    return old.reference(t, detector, Regulator(), .55)


def add_arrivals(t, disturbance, step):
    if not isinstance(t, old.ThermalTelemetry):
        t.backlog = min(MAX_BACKLOG + 1, t.backlog + _arrival(disturbance, step))


def advance(t, action, disturbance, step, adverse):
    if adverse and not isinstance(t, old.ThermalTelemetry):
        if action is Mode.RECOVERY:
            _maintenance(t, disturbance, ADVERSE)
        else:
            _service(t, disturbance, action is Mode.CAUTION, step, ADVERSE)
    else:
        old.transition(t, action, disturbance, step, adverse)


def potential(t):
    return (4 * (t.completed and t.viable) + 3 * t.viable + 2 * t.progress + t.resource
            - .25 * t.failures)


def update_history(detector, snapshot):
    detector.history.append(snapshot)
    if len(detector.history) > 3:
        detector.history.pop(0)


def bounded_modes(t, frozen, values, step, changes):
    matrix = old.action_matrix(t, frozen, values, step)
    if changes >= 3:
        modes = (frozen,) if frozen in matrix else ()
    else:
        modes = tuple(matrix)
    return matrix, modes


def suffix_action(t, frozen, requested, values, step, changes):
    if changes >= 3:
        allowed = all(old.forecast(t, frozen, d, step)[1] for d in values)
        return (frozen if allowed else Mode.RECOVERY), False
    options = old.MODES[old.MODES.index(frozen):]
    # Recovery is always viable for a state that has survived arrivals, in
    # either nominal simulator. Test only modes needed to find the first fit.
    requested_index = old.MODES.index(requested)
    priorities = tuple(mode for mode in options if old.MODES.index(mode) >= requested_index)
    lower = tuple(mode for mode in options if old.MODES.index(mode) < requested_index)
    for mode in priorities + lower:
        if mode is Mode.RECOVERY or all(old.forecast(t, mode, d, step)[1] for d in values):
            return mode, mode != frozen
    raise AssertionError("Recovery must be an available suffix action")


def inverse_cdf(weights, q):
    cumulative = 0.0
    for index, weight in enumerate(weights):
        cumulative += weight
        if q < cumulative:
            return index
    return len(weights) - 1


def future_paths(values, depth):
    return tuple(
        tuple(
            tuple(
                tuple(values[inverse_cdf(prior, (branch / 2 + state / 4 + tick * .38196601125) % 1)]
                      for tick in range(1, depth))
                for branch in (0, 1)
            )
            for state in range(4)
        )
        for prior in PRIORS
    )


def rollout(t, history, first, suffix, future, root, values, step, adverse, changes):
    state = replace(t)
    advance(state, first, root, step, adverse)
    detector = DetectorState(history=list(history))
    for tick, disturbance in enumerate(future, step + 1):
        if state.completed or not state.viable:
            break
        add_arrivals(state, disturbance, tick)
        if not state.viable:
            break
        frozen, snapshot, _ = preferred(state, detector)
        action, discretionary_change = suffix_action(state, frozen, suffix, values, tick, changes)
        changes += discretionary_change
        advance(state, action, disturbance, tick, adverse)
        update_history(detector, snapshot)
    return potential(state)


def template_values(t, history, frozen, modes, values, paths, step, changes):
    templates = [(action, suffix) for action in modes for suffix in old.MODES]
    return {
        (first, suffix): tuple(
            tuple(
                sum(rollout(t, history, first, suffix, future, root, values, step,
                            model_index == 2, changes + (first != frozen))
                    for future in model_paths[state_index]) / 2
                for state_index, root in enumerate(values)
            )
            for model_index, model_paths in enumerate(paths)
        )
        for first, suffix in templates
    }


def action_accuracy(previous):
    return {Mode.RECOVERY: .78, Mode.CAUTION: .72, Mode.NORMAL: .62}[previous], .90


def model_likelihoods(channel, accuracy):
    decrements = (0, .06, (.16, .22)[channel])
    return tuple(old.signal_probabilities(channel, max(.50, accuracy - delta)) for delta in decrements)


def nominal_template(returns, weights):
    return max(returns, key=lambda template: old.expected(returns[template][0], weights))


def trajectory_plan(returns, channel, accuracies, base):
    likelihoods = model_likelihoods(channel, accuracies[channel])
    nominal = likelihoods[0]
    outcomes = (
        nominal_template(returns, tuple(p * (1 - y) for p, y in zip(PRIORS[0], nominal))),
        nominal_template(returns, tuple(p * y for p, y in zip(PRIORS[0], nominal))),
    )
    gains = []
    for index, (prior, likelihood) in enumerate(zip(PRIORS, likelihoods)):
        contrasts = tuple(
            (1 - p) * returns[outcomes[0]][index][x] + p * returns[outcomes[1]][index][x]
            - returns[base][index][x]
            for x, p in enumerate(likelihood)
        )
        gains.append(old.expected(contrasts, prior))
    return outcomes, (gains[0], min(gains), .5 * (gains[0] + min(gains)))


def choose_trajectory(returns, method, accuracies, cost, latent, uniforms, mismatch, can_query):
    if method == "mpc":
        best = max(returns, key=lambda plan: min(old.expected(v, p) for v, p in zip(returns[plan], PRIORS)))
        return best[0], False
    base = nominal_template(returns, PRIORS[0])
    if method == "planning" or not can_query:
        return base[0], False
    plans = tuple(trajectory_plan(returns, channel, accuracies, base) for channel in (0, 1))
    score = ("trajectory_nominal", "trajectory_worst", "trajectory_dr").index(method)
    channel = max((0, 1), key=lambda j: plans[j][1][score])
    if plans[channel][1][score] <= cost:
        return base[0], False
    accuracy = (.56, .68)[channel] if mismatch else accuracies[channel]
    reading = latent[channel] if uniforms[channel] < accuracy else 1 - latent[channel]
    return plans[channel][0][reading][0], True


def simulate(stratum, tape, policy, replace_at=None):
    method, horizon = policy
    _, top = STRATA[stratum]
    values = (.34, .42, .70, top)
    paths = {depth: future_paths(values, depth) for depth in range(2, horizon + 1)}
    t = QueueTelemetry() if stratum.startswith("queue") else old.ThermalTelemetry()
    result = old.Episode(t)
    cost = .18 if stratum == "thermal_shift" else .04
    mismatch = stratum == "thermal_mismatch"
    previous = Mode.RECOVERY
    detector = DetectorState()

    for step, (disturbance, latent, uniforms) in enumerate(tape):
        if t.completed or not t.viable:
            break
        add_arrivals(t, disturbance, step)
        if not t.viable:
            break
        frozen, snapshot, relax = preferred(t, detector)
        matrix, modes = bounded_modes(t, frozen, values, step, result.changes)
        forced = False
        if method == "frozen":
            action = frozen
            result.changes += relax
        elif not modes:
            action = Mode.RECOVERY
            forced = action != frozen
            result.empty += not matrix
        elif len(modes) == 1:
            action = modes[0]
        else:
            accuracies = action_accuracy(previous)
            can_query = result.queries < 4
            if method in LEGACY:
                action, queried = old.choose(matrix, PRIORS, method, accuracies, cost, latent,
                                             uniforms, mismatch, can_query)
            else:
                depth = min(horizon, len(tape) - step)
                planning_paths = paths.get(depth)
                if planning_paths is None:
                    planning_paths = future_paths(values, 1)
                returns = template_values(t, [*detector.history[-2:], snapshot], frozen, modes,
                                          values, planning_paths, step, result.changes)
                action, queried = choose_trajectory(
                    returns, method, accuracies, cost, latent, uniforms, mismatch, can_query
                )
            result.queries += queried
        if method != "frozen":
            if step == replace_at:
                action = frozen
                forced = False
            if action != frozen:
                if result.first_change is None:
                    result.first_change = step
                result.changes += not forced
                result.forced += forced
            fallback = action is Mode.RECOVERY and not modes
            result.violations += int(step != replace_at and action not in modes and not fallback)
            result.violations += int(result.queries > 4 or result.changes > 3)

        oracle = set(matrix) | {frozen, action}
        rewards = {mode: old.forecast(t, mode, disturbance, step, mismatch)[0] for mode in oracle}
        result.regret += max(rewards.values()) - rewards[action]
        t.modes[action.value] += 1
        advance(t, action, disturbance, step, mismatch)
        update_history(detector, snapshot)
        previous = action
    result.regret += cost * result.queries
    return result
