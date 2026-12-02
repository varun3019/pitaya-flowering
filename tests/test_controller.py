import numpy as np

from pitaya import controller as C
from pitaya import simulator as S
from pitaya.config import LightingParams

P = LightingParams(n_plots=50, n_nights=300)


def _ps(state, e=-1, a=20.0):
    n = np.size(state)
    return C.PlotState(np.asarray(state), np.full(n, e), np.full(n, a))


def test_oracle_never_lights_below_gate():
    ps = _ps([C.READY, C.READY, C.BUD, C.REST])
    for t in (10.0, 17.99):
        assert not C.oracle(0, ps, t, t, P).any()
    on = C.oracle(0, ps, 25.0, 25.0, P)
    assert on.tolist() == [True, True, False, False]


def test_oracle_in_simulation_below_gate():
    cold = np.r_[np.full(50, 15.0), np.full(671, 22.0)]
    res = S.simulate("oracle", P, seed=0, t_record=cold, return_trace=True)
    true_t, _ = S.draw_weather(P, 0, cold)
    for night in res["trace"]:
        if true_t[night["night"]] < P.gate_c:
            assert not night["on"].any()


def test_fixed_continuous_lights_every_night():
    res = S.simulate("fixed_continuous", P, seed=1, return_trace=True)
    assert all(n["on"].all() for n in res["trace"])
    assert res["lamp_nights_total"] == P.n_plots * P.n_nights


def test_rule_based_stops_within_two_nights_of_emergence():
    res = S.simulate("rule_based", P, seed=2, return_trace=True)
    trace = res["trace"]
    checked = 0
    # trace[n] holds the state *before* night n's update, so a bud that emerged on
    # night e first shows up as emergence == e in trace[e + 1]
    for e in range(len(trace) - 2):
        newly = trace[e + 1]["emergence"] == e
        for plot in np.flatnonzero(newly):
            assert not trace[e + 2]["on"][plot], "still lighting two nights after emergence"
            checked += 1
    assert checked > 0


def test_fixed_40_20():
    ps = _ps([C.READY])
    assert C.fixed_40_20(39, ps, 25, 25, P).all()
    assert not C.fixed_40_20(40, ps, 25, 25, P).any()
    assert C.fixed_40_20(60, ps, 25, 25, P).all()
