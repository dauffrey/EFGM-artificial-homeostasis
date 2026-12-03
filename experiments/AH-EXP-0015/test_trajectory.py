from math import isclose

from ahomeostasis.core import Mode
from ahomeostasis.queue_replication import QueueTelemetry

from evaluate import binomial_upper
from trajectory import (
    ABOVE, BELOW, PRIORS, _arrival, advance, bounded_modes, choose_trajectory,
    future_paths, old, suffix_action, trajectory_plan,
)


def test_adjacent_threshold_changes_only_arrival_classifier():
    assert [_arrival(d, 0) for d in (BELOW, .78, ABOVE)] == [1, 2, 2]
    assert [_arrival(d, 1) for d in (BELOW, .78, ABOVE)] == [0, 2, 2]
    assert old.disturbance((1, 1), "boundary") == BELOW
    states = [QueueTelemetry() for _ in range(3)]
    for state, d in zip(states, (BELOW, .78, ABOVE)):
        advance(state, Mode.CAUTION, d, 0, False)
    assert all(t.work_cleared == 1 for t in states)


def test_query_ranking_uses_fixed_authorized_templates():
    normal = (Mode.NORMAL, Mode.RECOVERY)
    caution = (Mode.CAUTION, Mode.CAUTION)
    returns = {
        normal: ((2, 2, -5, -5),) * 3,
        caution: ((0, 0, 0, 0),) * 3,
    }
    responses, gains = trajectory_plan(returns, 0, (.78, .90), caution)
    assert all(response in returns for response in responses)
    assert gains[1] <= gains[2] <= gains[0]
    assert choose_trajectory(returns, "trajectory_dr", (.78, .90), 10, (0, 0), (0, 0, 0),
                             False, True) == (Mode.CAUTION, False)


def test_root_and_suffix_respect_exhausted_change_budget():
    t = QueueTelemetry(resource=.06)
    values = (.34, .42, .70, .78)
    matrix, modes = bounded_modes(t, Mode.NORMAL, values, 0, 3)
    assert Mode.NORMAL not in matrix
    assert not modes
    assert suffix_action(t, Mode.NORMAL, Mode.CAUTION, values, 0, 3) == (Mode.RECOVERY, False)


def test_projection_shape_and_exact_binomial_bound():
    assert all(isclose(sum(prior), 1) for prior in PRIORS)
    paths = future_paths((.34, .42, .70, .78), 4)
    assert len(paths) == 3
    assert all(len(model) == 4 and all(len(branches) == 2 and len(branches[0]) == 3
                                      for branches in model) for model in paths)
    assert isclose(binomial_upper(0, 128), 1 - (.05 / 6) ** (1 / 128))
