"""The points distribution (models/distribution.py): a proper pmf whose mean is xP's."""

import numpy as np
import pytest

from fpledge import config
from fpledge.models import distribution as d
from fpledge.models.xpoints import (
    PlayerContext,
    dc_point_probability_by_case,
    expected_card_points,
    expected_conceded_penalty,
    expected_points_breakdown,
    expected_save_points,
)


def _table(p_any_base=0.05):
    tab = {}
    for pos in ("GK", "DEF", "MID", "FWD"):
        for full in (0, 1):
            for g in range(3):
                for a in range(2):
                    for cs in range(2):
                        p = min(p_any_base + 0.35 * g + 0.2 * a + 0.1 * cs, 0.95)
                        tab[d.bonus_key(pos, full, g, a, cs)] = [1 - p, 0.3 * p, 0.3 * p, 0.4 * p]
    return tab


PARAMS = d.DistParams(bonus_table=_table())


def _ctx(pos, p_play, p_60, xmin, xg=0.0, xa=0.0, opp=1.3, pcs=0.27, dc90=0.0, size=None,
         xb=0.0, y=0.0, r=0.0, xs=0.0):
    ctx = PlayerContext(
        position=pos, p_play=p_play, p_60=p_60, team_lambda=1.5, goal_share=xg / 1.5,
        assist_share=xa / 1.5, p_clean_sheet=pcs, x_saves=xs,
        p_dc_point=dc_point_probability_by_case(dc90, p_play, p_60, xmin, pos, size=size),
        x_bonus=xb, opp_lambda=opp,
        x_conceded_penalty=expected_conceded_penalty(opp, xmin) if pos in ("GK", "DEF") else 0.0,
        x_card_points=expected_card_points(y, r, xmin))
    return ctx, d.DistInputs.from_context(ctx, xmin, dc90, size, y, r)


def test_pmf_is_a_distribution():
    _c, inp = _ctx("MID", 0.9, 0.8, 72, xg=0.35, xa=0.2, dc90=8, size=39, xb=0.5, y=0.18, r=0.005)
    pmf = d.fixture_pmf(inp, PARAMS)
    assert pmf.shape == (d.SIZE,)
    assert pmf.min() >= 0
    assert pmf.sum() == pytest.approx(1.0)
    assert pmf[d.OFFSET] >= 0.1 - 1e-12          # at least the chance he does not play


def test_appearance_only_forward_is_exact():
    _c, inp = _ctx("FWD", 0.9, 0.6, 0.6 * 85 + 0.3 * config.SUB_APPEARANCE_MINUTES, pcs=0.0)
    pmf = d.fixture_pmf(inp, PARAMS)
    assert pmf[d.OFFSET] == pytest.approx(0.1)
    assert pmf[d.OFFSET + 1] == pytest.approx(0.3)
    assert pmf[d.OFFSET + 2] == pytest.approx(0.6)


@pytest.mark.parametrize("kw", [
    {"xg": 0.35, "xa": 0.2},                  # goals, assists, clean sheet, appearance
    {"xb": 0.5},                              # bonus is scaled to x_bonus
    {"xg": 0.6, "xa": 0.3, "xb": 1.1},        # bonus scaling with big returns
    {"dc90": 8, "size": 39},                  # defensive contribution by case
])
def test_mean_is_xp_for_the_exact_terms(kw):
    ctx, inp = _ctx("MID", 0.9, 0.8, 72, **kw)
    assert d.mean(d.fixture_pmf(inp, PARAMS)) == pytest.approx(
        expected_points_breakdown(ctx)["total"], abs=1e-4)   # counts are cut at 8 goals


def test_mean_close_to_xp_for_cards_and_conceded():
    ctx, inp = _ctx("MID", 0.9, 0.8, 72, y=0.18, r=0.005)
    assert d.mean(d.fixture_pmf(inp, PARAMS)) == pytest.approx(expected_points_breakdown(ctx)["total"], abs=0.002)
    ctx, inp = _ctx("DEF", 0.9, 0.8, 72)
    assert d.mean(d.fixture_pmf(inp, PARAMS)) == pytest.approx(expected_points_breakdown(ctx)["total"], abs=0.01)
    ctx, inp = _ctx("DEF", 1.0, 1.0, 90, pcs=float(np.exp(-1.3)))
    assert d.mean(d.fixture_pmf(inp, PARAMS)) == pytest.approx(expected_points_breakdown(ctx)["total"], abs=1e-6)


def test_keeper_saves_are_rounded_down_and_penalty_saves_add_five():
    _c, inp = _ctx("GK", 1.0, 1.0, 90, opp=0.0, pcs=1.0, xs=3.0)
    no_pen = d.DistParams(bonus_table={})
    m = d.mean(d.fixture_pmf(inp, no_pen))
    # 2 appearance + 4 clean sheet + saves with FPL's rounding
    assert m == pytest.approx(6.0 + expected_save_points(3.0, 90.0), abs=1e-6)
    with_pen = d.DistParams(bonus_table={}, pen_save_per90=0.02)
    assert d.mean(d.fixture_pmf(inp, with_pen)) == pytest.approx(m + 5 * 0.02, abs=1e-6)


def test_cannot_play_is_all_zero():
    inp = d.DistInputs("MID", 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.3)
    pmf = d.fixture_pmf(inp, PARAMS)
    assert pmf[d.OFFSET] == 1.0


def test_double_gameweek_convolves():
    _c, inp = _ctx("FWD", 0.9, 0.8, 75, xg=0.5, xa=0.2, xb=0.4)
    one = d.gameweek_pmf([inp], PARAMS)
    two = d.gameweek_pmf([inp, inp], PARAMS)
    assert d.mean(two) == pytest.approx(2 * d.mean(one), abs=1e-4)   # tail past 50 points cut
    assert d.no_play_probability([inp, inp]) == pytest.approx(0.01)


def test_identity_map_changes_nothing_and_keeps_no_play():
    _c, inp = _ctx("MID", 0.7, 0.5, 55, xg=0.3, xa=0.2, xb=0.3)
    pmf = d.gameweek_pmf([inp], PARAMS)
    same = d.recalibrate(pmf, 0.3, list(d.MAP_GRID))
    assert np.allclose(same, pmf, atol=1e-9)
    lower = d.recalibrate(pmf, 0.3, list(np.sqrt(d.MAP_GRID)))   # pushes mass to low scores
    assert lower[d.OFFSET] >= 0.3
    assert d.mean(lower) < d.mean(pmf)
    assert lower.sum() == pytest.approx(1.0)


def test_read_outs():
    pmf = np.zeros(d.SIZE)
    pmf[d.OFFSET + 1], pmf[d.OFFSET + 2], pmf[d.OFFSET + 10] = 0.2, 0.6, 0.2
    assert d.quantile(pmf, 0.1) == 1
    assert d.quantile(pmf, 0.5) == 2
    assert d.quantile(pmf, 0.9) == 10
    assert d.at_least(pmf, 10) == pytest.approx(0.2)
    assert d.at_most(pmf, 2) == pytest.approx(0.8)
    params = d.DistParams(bonus_table={}, boom_lines={"DEF": [[2.0, 5], [3.5, 7], [9.0, 9]]})
    assert d.boom_line("DEF", 1.0, params) == 5
    assert d.boom_line("DEF", 3.0, params) == 7
    assert d.boom_line("DEF", 12.0, params) == 9
    assert d.boom_line("GK", 3.0, params) is None
    s = d.summarise(pmf, "DEF", 3.0, 0.0, params)
    assert (s["p10"], s["p50"], s["p90"], s["boom_line"]) == (1, 2, 10, 7)
    assert s["p_boom"] == pytest.approx(0.2) and s["p_bust"] == pytest.approx(0.8)


def test_params_round_trip(tmp_path):
    p = d.DistParams(bonus_table=_table(), pen_save_per90=0.01, rate_size={"FWD": 4.0},
                     boom_lines={"MID": [[3.0, 6]]}, candidate="C1", trained_on=["2025-26"])
    path = tmp_path / "points_dist.json"
    import json
    path.write_text(json.dumps(p.to_json()))
    assert d.load(path) == p
