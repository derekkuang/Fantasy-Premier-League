"""The score outlook the precompute stores (boom/bust third rule): range and "high ceiling"."""

import pytest

from fpledge import config
from fpledge import gw as gwmod
from fpledge.models import distribution as d
from fpledge.models.xp_table import compute_xp_records


class _Engine:
    def knows(self, _team):
        return True

    def predict(self, _h, _a):
        return type("P", (), {"lam_home": 1.6, "lam_away": 1.0,
                              "clean_sheet_home": 0.37, "clean_sheet_away": 0.20})()


def _player(code, pos, team=1, minutes=3000, xg=6.0, xa=4.0):
    return {"code": code, "element_id": code, "team_id": team, "position": pos, "web_name": f"{pos}{code}",
            "minutes": minutes, "starts": minutes // 88, "xg": xg, "xa": xa, "dc": 60, "bonus": 15,
            "ownership": 10.0}


PLAYERS = [_player(1, "GK", xg=0.0, xa=0.1), _player(2, "DEF", xg=1.5, xa=2.0),
           _player(3, "MID", xg=9.0, xa=7.0), _player(4, "FWD", xg=14.0, xa=4.0),
           _player(5, "MID", minutes=200, xg=0.3, xa=0.2), _player(6, "DEF", team=2)]
TEAMS = {1: "A", 2: "B"}
TMAP = {"A": "A", "B": "B"}
PRICES = {p["code"]: 5.0 for p in PLAYERS}


def _build(fixtures=((1, 2),)):
    sink: dict = {}
    recs, _, _ = compute_xp_records(PLAYERS, TEAMS, list(fixtures), _Engine(), TMAP, PRICES,
                                    dist_sink=sink)
    return recs, sink


def test_the_sink_carries_what_xp_used():
    recs, sink = _build()
    assert set(sink) == {r["element_id"] for r in recs}
    params = d.load()
    for r in recs:
        (inp,) = sink[r["element_id"]]
        bd = r["breakdown"]
        assert inp.position == r["position"] and inp.p_play == pytest.approx(bd["p_play"])
        assert inp.x_goals == pytest.approx(bd["x_goals"]) and inp.x_assists == pytest.approx(bd["x_assists"])
        assert inp.opp_lambda == pytest.approx(bd["opp_lambda"])
        assert inp.p_clean_sheet == pytest.approx(bd["p_clean_sheet"])
        if r["position"] != "GK":   # keepers differ by the save rounding until E5 merges
            assert d.mean(d.gameweek_pmf([inp], params)) == pytest.approx(r["xp"], abs=0.05)
    # no sink, no change
    plain, _, _ = compute_xp_records(PLAYERS, TEAMS, [(1, 2)], _Engine(), TMAP, PRICES)
    assert [r["xp"] for r in plain] == [r["xp"] for r in recs]


def test_outlook_is_the_quantiles_and_the_label_only_where_it_passed():
    _recs, sink = _build()
    params = d.load()
    for el, inputs in sink.items():
        pmf = d.gameweek_pmf(inputs, params)
        o = d.outlook(inputs, 4.0, params, ("MID", "FWD"))
        assert (o["lo"], o["hi"]) == (d.quantile(pmf, 0.10), d.quantile(pmf, 0.90))
        assert o["lo"] <= o["hi"]
        assert ("high_ceiling" in o) == (inputs[0].position in ("MID", "FWD")), el


def test_attach_stores_starters_only_and_one_outlook_per_double_gameweek():
    recs, sink = _build(fixtures=((1, 2), (2, 1)))     # a double gameweek for everyone
    report = gwmod.attach_outlook(recs, sink)
    assert report["computed"] and report["n_players"] >= 4
    by_el: dict = {}
    for r in recs:
        by_el.setdefault(r["element_id"], []).append(r)
    params = d.load()
    for el, rs in by_el.items():
        starter = max(i.p_play for i in sink[el]) >= config.OUTLOOK_MIN_P_PLAY
        assert all(("score_outlook" in r) == starter for r in rs), el
        if starter:
            assert rs[0]["score_outlook"] == rs[1]["score_outlook"]
            both = d.gameweek_pmf(sink[el], params)
            assert rs[0]["score_outlook"]["hi"] == d.quantile(both, 0.90)
    assert "score_outlook" not in by_el[5][0]         # 200 minutes last season: not a starter
    assert "high_ceiling" not in by_el[1][0]["score_outlook"]   # keepers get no label


def test_attach_never_raises_and_respects_the_switch(monkeypatch):
    recs, sink = _build()

    def boom():
        raise RuntimeError("no params")

    monkeypatch.setattr(d, "load", boom)
    report = gwmod.attach_outlook(recs, sink)
    assert report == {"computed": False, "error": "RuntimeError: no params"}
    assert not any("score_outlook" in r for r in recs)
    monkeypatch.setattr(config, "OUTLOOK_COMPUTE", False)
    assert gwmod.attach_outlook(recs, sink)["computed"] is False


def test_the_api_does_not_serve_it_yet():
    from fpledge.api.main import _project_prediction

    recs, sink = _build()
    gwmod.attach_outlook(recs, sink)
    r = next(r for r in recs if "score_outlook" in r)
    r.setdefault("captain_score", 0.0)
    assert "score_outlook" not in _project_prediction(r)
