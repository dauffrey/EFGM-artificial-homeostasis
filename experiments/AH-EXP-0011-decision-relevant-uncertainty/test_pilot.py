from math import isclose

from pilot import choose_signal, measure, signal_model


def test_posterior_preserves_prior_mass():
    for signal in (0, 1):
        outcomes = signal_model(.30, .50, .85, signal)
        assert isclose(sum(mass for mass, _ in outcomes), 1)
        assert isclose(sum(mass * posterior for mass, posterior in outcomes), .30)


def test_independent_nuisance_has_no_decision_value():
    prior = .24
    nuisance = signal_model(prior, .50, 0, 1)
    assert all(isclose(posterior, prior) for _, posterior in nuisance)
    assert choose_signal(prior, [nuisance], 0) is None


def test_dependence_can_make_nuisance_the_best_query():
    prior = .30
    signals = [signal_model(prior, .50, .85, signal) for signal in (0, 1)]
    assert choose_signal(prior, signals, .04) == 1


def test_gate_and_physical_viability_are_distinct():
    assert measure(0, .20, None, .04)[2]  # Protect on the tie.
    metrics = measure(1, .19, None, .04)
    assert not metrics[1]  # This authorized operation still failed physically.
    assert not metrics[5]
