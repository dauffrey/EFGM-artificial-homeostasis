import pytest
from ahomeostasis.core import Mode
from ahomeostasis.robust_counterfactual_abstention import (
    run_with_robust_abstention,
    structural_candidates,
)

from evaluate import upper_binomial
from study import (
    ThermalTelemetry, action_matrix, best_nominal, prior, signal_plan, simulate, transition,
)


def test_full_observation_queue_adapter_matches_historical_structural_suite():
    for schedule in structural_candidates():
        tape = [(value, (0, 0), (0, 0, 0)) for value in schedule]
        actual = simulate("queue", "boundary", tape, "frozen", full_observation=True)
        expected, changes = run_with_robust_abstention(schedule, enabled=True)
        assert actual.telemetry == expected
        assert actual.changes == changes


def test_optimistic_measurement_cannot_expand_authorization():
    t = ThermalTelemetry(resource=.1)
    matrix = action_matrix(t, Mode.NORMAL, (.34, .42, .70, .78), 0)
    assert Mode.NORMAL not in matrix
    models = tuple(prior(p, .85) for p in (.30, .16, .56))
    for channel in (0, 1):
        responses, scores = signal_plan(matrix, models, channel, .9, best_nominal(matrix, models[0]))
        assert all(mode in matrix for mode in responses)
        assert scores["worst_case"] <= scores["dr"] <= scores["nominal"]


def test_hidden_heat_is_settled_before_completion():
    t = ThermalTelemetry(work_cleared=7, heat=.99)
    transition(t, Mode.NORMAL, .9, 0, True)
    assert not t.viable
    assert not t.completed


def test_stratum_bound_distinguishes_observed_losses():
    alpha = .05 / 12
    assert upper_binomial(0, 256, alpha) == pytest.approx(1 - alpha ** (1 / 256))
    assert upper_binomial(0, 256, alpha) < upper_binomial(1, 256, alpha) < .03
    assert .03 < upper_binomial(2, 256, alpha)
