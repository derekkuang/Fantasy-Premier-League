"""The boom/bust test's machinery (eval/boom_bust.py), on synthetic data with a known answer."""

import numpy as np
import pytest

from fpledge.eval import boom_bust as bb
from fpledge.models import distribution as d


def _synthetic(n=24000, seed=1, shift=0):
    """Rows whose outcomes are drawn from their own pmfs: calibrated by construction."""
    rng = np.random.default_rng(seed)
    pts = np.arange(d.SIZE) - d.OFFSET
    lam = rng.uniform(0.3, 2.5, n)
    p0 = rng.uniform(0.0, 0.3, n)
    pmf = np.zeros((n, d.SIZE))
    for i in range(n):
        w = np.where(pts >= 1, np.exp(-pts / (1.0 + lam[i])), 0.0)
        pmf[i] = (1 - p0[i]) * w / w.sum()
        pmf[i, d.OFFSET] += p0[i]
    cdf = np.cumsum(pmf, axis=1)
    actual = np.array([np.searchsorted(cdf[i], rng.random()) for i in range(n)]) - d.OFFSET + shift
    xp = pmf @ pts
    pos = rng.choice(np.array(bb.POSITIONS), n)
    gw = rng.integers(2, 39, n)
    season = np.array(["2023-24"] * n)
    return pmf, actual, xp, pos, gw, season


def test_bonus_table_rows_sum_to_one_and_follow_returns():
    rows = ([{"position": "FWD", "minutes": 90, "goals_scored": 2, "assists": 0, "clean_sheets": 0,
              "bonus": 3}] * 50
            + [{"position": "FWD", "minutes": 90, "goals_scored": 0, "assists": 0, "clean_sheets": 0,
                "bonus": 0}] * 50)
    t = bb.fit_bonus_table(rows)
    for v in t.values():
        assert sum(v) == pytest.approx(1.0)
    assert t[d.bonus_key("FWD", 1, 2, 0, 0)][3] > 0.8
    assert t[d.bonus_key("FWD", 1, 0, 0, 0)][0] > 0.8


def test_pen_save_rate():
    rows = [{"position": "GK", "minutes": 90, "penalties_saved": 1}] + \
           [{"position": "GK", "minutes": 90, "penalties_saved": 0}] * 49 + \
           [{"position": "DEF", "minutes": 90, "penalties_saved": 0}] * 10
    assert bb.pen_save_rate(rows) == pytest.approx(1 / 50)


def test_peer_lines_are_monotone_integers():
    rng = np.random.default_rng(0)
    xp = rng.uniform(1, 6, 4000)
    actual = rng.poisson(xp * 1.2)
    pos = np.array(["MID"] * 4000)
    lines = bb.fit_peer_lines(xp, pos, actual)["MID"]
    vals = [v for _u, v in lines]
    assert vals == sorted(vals)
    assert all(isinstance(v, int) for v in vals)
    assert [u for u, _v in lines] == sorted(u for u, _v in lines)


def test_rps_is_zero_for_a_certain_right_answer():
    pmf = np.zeros((1, d.SIZE))
    pmf[0, d.OFFSET + 6] = 1.0
    assert bb.rps(np.cumsum(pmf, axis=1), np.array([6]))[0] == 0.0
    assert bb.rps(np.cumsum(pmf, axis=1), np.array([4]))[0] == 2.0


def test_calibrated_synthetic_passes_every_check():
    pmf, actual, xp, pos, gw, season = _synthetic()
    lines = np.full(len(actual), 5)
    res = bb.checks(pmf, actual, xp, pos, gw, season, lines)
    assert res["all_pass"], res["pass"]


def test_shifted_outcomes_fail_the_rate_check():
    pmf, actual, xp, pos, gw, season = _synthetic(shift=2)
    res = bb.checks(pmf, actual, xp, pos, gw, season, np.full(len(actual), 5))
    assert not res["pass"]["1 rates"]
    assert not res["all_pass"]


def test_calibrated_map_is_near_identity():
    pmf, actual, *_ = _synthetic(n=8000, seed=3)
    m = np.array(bb.fit_cdf_map(np.cumsum(pmf, axis=1), actual))
    assert np.max(np.abs(m - d.MAP_GRID)) < 0.06
    assert m[0] == 0.0 and m[-1] == 1.0
    assert np.all(np.diff(m) >= 0)


def test_pit_of_calibrated_is_flat():
    pmf, actual, *_ = _synthetic(n=20000, seed=4)
    dec = bb.pit_deciles(np.cumsum(pmf, axis=1), actual)
    assert all(0.09 <= v <= 0.11 for v in dec)


def test_choose_prefers_simpler_within_the_tie():
    assert bb.choose({"C0": 1.000, "C1": 0.9995, "C2": 0.990}, 1.0) == "C2"
    assert bb.choose({"C0": 1.000, "C1": 0.9995, "C2": 0.9992}, 1.0) == "C0"
    assert bb.choose({"C0": 1.000, "C1": 0.990, "C2": 0.9895}, 1.0) == "C1"


def test_brier_skill_of_the_truth_beats_flat():
    rng = np.random.default_rng(5)
    p = rng.uniform(0, 0.5, 20000)
    e = (rng.random(20000) < p).astype(float)
    blocks = rng.integers(0, 37, 20000)
    s = bb.brier_skill_ci(p, e, blocks)
    assert s["ci"][0] > 0


# ------------------------------------------------------------------ second rule
def test_fit_ga_link_recovers_a_known_link():
    rng = np.random.default_rng(11)
    n = 60000
    xg, xa, c = rng.uniform(0.05, 0.6, n), rng.uniform(0.05, 0.5, n), 0.8
    mu3 = c * xg * xa
    y3 = rng.poisson(mu3)
    goals, assists = rng.poisson(xg - mu3) + y3, rng.poisson(xa - mu3) + y3
    assert bb.fit_ga_link(xg, xa, goals, assists) == pytest.approx(c, abs=0.25)
    indep = bb.fit_ga_link(xg, xa, rng.poisson(xg), rng.poisson(xa))
    assert indep < 0.3


def test_bonus_table_with_extra_follows_saves():
    rows = ([{"position": "GK", "minutes": 90, "goals_scored": 0, "assists": 0, "clean_sheets": 1,
              "bonus": 3, "saves": 7, "dc": 0, "season": "2024-25"}] * 40
            + [{"position": "GK", "minutes": 90, "goals_scored": 0, "assists": 0, "clean_sheets": 1,
                "bonus": 0, "saves": 1, "dc": 0, "season": "2024-25"}] * 40)
    t = bb.fit_bonus_table(rows, extra=True)
    assert t[d.bonus_key("GK", 1, 0, 0, 1, 2)][3] > 0.8
    assert t[d.bonus_key("GK", 1, 0, 0, 1, 0)][0] > 0.8
    assert t[d.bonus_key("GK", 1, 0, 0, 1, 3)][3] == pytest.approx(0.5, abs=0.01)  # unseen: parent
    for v in t.values():
        assert sum(v) == pytest.approx(1.0)


def test_row_extra_scores_dc_only_from_its_first_season():
    r = {"position": "DEF", "dc": 12, "season": "2024-25"}
    assert bb.row_extra(r) == 0
    assert bb.row_extra({**r, "season": "2025-26"}) == 1
    assert bb.row_extra({"position": "GK", "saves": 11}) == 3


def test_full_tests_pass_calibrated_and_fail_shifted():
    pmf, actual, xp, pos, gw, season = _synthetic()
    lines = np.full(len(actual), 5)
    assert bb.full_tests(pmf, actual, xp, pos, gw, season, lines)["all_pass"]
    bad = bb.full_tests(pmf, actual + 2, xp, pos, gw, season, lines)
    assert not bad["pass"]["rates"] and not bad["all_pass"]
    w = bb.window_rates(pmf, actual, pos, gw, season, lines)
    assert w["pass"]


def test_choose_first_passing():
    rps = {"B0": 1.0, "B1": 1.0005, "B2": 0.99}
    assert bb.choose_first_passing({"B0": True, "B1": True, "B2": True}, rps) == "B0"
    assert bb.choose_first_passing({"B0": False, "B1": True, "B2": True}, rps) == "B1"
    assert bb.choose_first_passing({"B0": False, "B1": False, "B2": False}, rps) is None
    worse = {"B0": 1.0, "B1": 1.01, "B2": 0.99}
    assert bb.choose_first_passing({"B0": False, "B1": True, "B2": True}, worse) == "B2"


# ---------------------------------------------------------------------------- the third rule
def test_score_range_matches_the_per_player_quantile():
    pmf, *_ = _synthetic(n=300)
    lo, hi = bb.score_range(pmf)
    for i in range(0, 300, 37):
        assert lo[i] == d.quantile(pmf[i], 0.10) and hi[i] == d.quantile(pmf[i], 0.90)
    pred = bb.range_probs(pmf, lo, hi)
    assert np.all(pred["below"] <= 0.10 + 1e-9) and np.all(pred["above"] <= 0.10 + 1e-9)
    assert np.allclose(pred["below"] + pred["inside"] + pred["above"], 1.0)


def test_range_test_passes_calibrated_and_fails_shifted():
    pmf, actual, _xp, pos, gw, season = _synthetic(n=12000)
    blocks = np.array([f"{s}:{g}" for s, g in zip(season, gw, strict=True)])
    ok = bb.range_test(pmf, actual, pos, blocks)
    assert all(ok["pass"].values())
    bad = bb.range_test(pmf, actual + 3, pos, blocks)
    assert not any(bad["pass"].values())
    assert bad["all"]["above"]["gap"][0] > bb.TOL_RANGE


def test_peer_bands_agree_with_the_per_player_band():
    lines = {"MID": [[2.0, 5], [4.0, 7], [6.0, 9]]}
    params = d.DistParams(bonus_table={}, boom_lines=lines)
    xp = np.array([1.0, 2.0, 2.01, 5.0, 8.0, 1.0])
    pos = np.array(["MID"] * 5 + ["DEF"])
    got = bb.peer_bands(xp, pos, lines)
    assert got.tolist() == [0, 0, 1, 2, 2, -1]
    assert [d.peer_band("MID", x, params) for x in xp[:5]] == got[:5].tolist()


def _label_rows(n=9000, seed=3):
    """Defenders in one band; half have a fatter top (a 'shape' term) at the same xP."""
    rng = np.random.default_rng(seed)
    xp = rng.uniform(2.0, 6.0, n)
    shape = rng.random(n) < 0.5
    p_boom = 0.05 + 0.03 * xp + np.where(shape, 0.06, 0.0) + rng.normal(0, 0.008, n)
    p_bust = 0.80 - 0.06 * xp + np.where(shape, 0.03, -0.03) + rng.normal(0, 0.008, n)
    pos = np.array(["DEF"] * n)
    band = np.zeros(n, dtype=int)
    return xp, pos, band, p_boom, p_bust, shape, rng


def test_labels_are_relative_to_xp_and_take_a_third():
    xp, pos, band, p_boom, p_bust, shape, _rng = _label_rows()
    ref = bb.fit_label_ref(p_boom, p_bust, xp, pos, band, {"DEF": 1})
    flags = bb.apply_labels(ref, p_boom, p_bust, xp, pos, band)
    assert flags["ceiling"].mean() == pytest.approx(1 / 3, abs=0.03)
    assert flags["steady"].mean() == pytest.approx(1 / 3, abs=0.03)
    # the label follows shape, not xP: high ceiling only among the fat-topped half
    assert flags["ceiling"][~shape].mean() < 0.05 and flags["steady"][shape].mean() < 0.05
    assert abs(np.corrcoef(xp, flags["ceiling"])[0, 1]) < 0.05
    params = d.DistParams(bonus_table={}, boom_lines={"DEF": [[99.0, 6]]}, label_ref=ref)
    for i in range(0, 9000, 997):
        one = d.labels("DEF", xp[i], p_boom[i], p_bust[i], params)
        assert one == {"high_ceiling": bool(flags["ceiling"][i]), "steady": bool(flags["steady"][i])}
    assert d.labels("GK", 3.0, 0.2, 0.5, params) == {"high_ceiling": False, "steady": False}


def test_lift_finds_a_real_label_and_not_a_random_one():
    xp, pos, band, p_boom, p_bust, _shape, rng = _label_rows()
    n = len(xp)
    boom = (rng.random(n) < p_boom).astype(float)
    bust = (rng.random(n) < p_bust).astype(float)
    ref = bb.fit_label_ref(p_boom, p_bust, xp, pos, band, {"DEF": 1})
    flags = bb.apply_labels(ref, p_boom, p_bust, xp, pos, band)
    gw = rng.integers(2, 39, n)
    season = np.array(["s"] * n)
    blocks = np.array([f"s:{g}" for g in gw])
    pred, ev = {"boom": p_boom, "bust": p_bust}, {"boom": boom, "bust": bust}
    real = bb.labels_test(pred, ev, flags, xp, pos, band, season, blocks)
    assert real["ceiling"]["pass"] and real["ceiling"]["lift"][1] > 0
    assert real["steady"]["pass"] and real["steady"]["lift"][2] < 0
    # labelled sit +0.03 above their band's line, the rest about -0.015: a lift near 0.045
    assert real["ceiling"]["predicted"][0] == pytest.approx(0.045, abs=0.01)
    noise = {"ceiling": rng.random(n) < 1 / 3, "steady": rng.random(n) < 1 / 3}
    null = bb.labels_test(pred, ev, noise, xp, pos, band, season, blocks)
    assert null["ceiling"]["lift"][1] < 0 < null["ceiling"]["lift"][2]
    assert null["steady"]["lift"][1] < 0 < null["steady"]["lift"][2]
    assert not null["ceiling"]["pass"] and not null["steady"]["pass"]
    assert not bb.labels_test(pred, ev, flags, xp, pos, band, season, blocks, ("MID",))["ceiling"]["pass"]


def _cells(range_pass, ceiling=True, steady=True):
    lab = {"ceiling": {"pass": ceiling}, "steady": {"pass": steady}}
    return {"range": {"pass": range_pass}, "labels": lab}


def test_third_development_decides_each_claim_on_its_own():
    good = {p: True for p in bb.POSITIONS}
    no_gk = {**good, "GK": False}
    per = {"a": {"full": _cells(good), "GW2-18": _cells(no_gk)},
           "b": {"full": _cells(good), "GW2-18": _cells(good, steady=False)}}
    pooled_labels = {p: {"ceiling": {"pass": p != "FWD"}, "steady": {"pass": True}}
                     for p in bb.LABEL_POSITIONS}
    dec = bb.third_development(per, {"pass": good}, pooled_labels)
    assert dec["range"] == ["DEF", "MID", "FWD"]
    assert dec["ceiling"] == ["DEF", "MID"]
    assert dec["steady"] == [] and dec["any"]
    nothing = bb.third_development({"a": {"full": _cells({p: False for p in bb.POSITIONS},
                                                        False, False)}},
                                   {"pass": good}, pooled_labels)
    assert not nothing["any"]


def test_third_verdict_ships_only_what_passed_both():
    dev = {"range": ["DEF", "MID"], "ceiling": ["MID"], "steady": []}
    rng = {"pass": {"GK": True, "DEF": False, "MID": True, "FWD": True}}
    labs = {"ceiling": {"ceiling": {"pass": True}, "steady": {"pass": False}}}
    ship = bb.third_verdict(dev, rng, labs)
    assert ship == {"range": ["MID"], "ceiling": ["MID"], "steady": [], "any": True}
    none = bb.third_verdict(dev, {"pass": {}}, {"ceiling": {"ceiling": {"pass": False}}})
    assert not none["any"]
