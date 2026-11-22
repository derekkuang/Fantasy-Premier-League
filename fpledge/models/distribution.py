"""A player's gameweek points as a whole distribution, not only its average (docs/BOOM_BUST.md).

xP (`xpoints.expected_points_breakdown`) is a sum of terms, and every term already has a
distribution behind it. This module combines them exactly, by enumeration, into the probability
of each points total. No new model and no simulation noise: it is the same inputs as xP. What the
site may show from it is decided by `eval.boom_bust`'s third rule: a likely range and a "high
ceiling" label, never a percentage (`outlook`).

Per fixture, the minutes prediction splits into three cases, as `dc_point_probability_by_case`
does: he does not play (0 points), he comes on (`SUB_APPEARANCE_MINUTES`), or he plays 60+ (the
minutes that expected minutes leave). In each case:

  goals, assists     Poisson at the case's minutes, independent of each other: thinning a
                     Poisson count of team goals gives independent counts. Optionally negative
                     binomial (`rate_size`, candidate C1 in `eval.boom_bust`).
  goals conceded     Poisson(opponent lambda) over the match when he plays 60+, with P(none)
                     pinned to xP's clean-sheet chance; over his minutes when he comes on. It
                     sets the clean sheet (60+ only) and -1 per 2 conceded (GK/DEF).
  saves (GK)         Poisson; points are saves / 3 rounded down, as FPL pays. xP does the same
                     once E5 (PR #17) merges; until then a keeper's mean here sits 0.3 below xP.
  penalty saves (GK) +5 at a fitted rate per 90 (MODEL_FIXES E8). Not in xP.
  defensive contrib. +2 at the chance for that case (`dc_case_probabilities`).
  bonus              0-3 from a fitted table of P(bonus | position, case, goals, assists, clean
                     sheet), then scaled so its mean is xP's bonus for this player.
  cards              -1 yellow, -3 red, at the player's rates per 90.

Terms are independent given the case, apart from bonus, which follows the returns. Teammates are
independent of each other, which is right for one player and wrong for a team total.

The second rule's options (`eval.boom_bust`, HANDOFF §48), both off by default:
  bonus_extra        the bonus table is split again by a keeper's save points (0/1/2/3+) or an
                     outfielder's defensive contribution (missed/hit), and saves and DC are
                     enumerated with bonus instead of added independently. A keeper's bonus after
                     a clean sheet is 0.04-0.39 with 0-2 saves and 2.3-2.6 with 6+.
  ga_link            goals and assists share a Poisson part of ga_link * x_goals * x_assists:
                     each keeps its own distribution, and a goal and an assist come together more
                     often, as they do (21-25% more than independence).

A double gameweek convolves its fixtures as if independent, which overstates the spread (a
player injured for one misses both). Candidate C2 (`cdf_map`) recalibrates the distribution
GIVEN HE PLAYS with a per-position monotone map; the chance he does not play is left to the
minutes model, which is tested on its own (MODEL_FIXES E6).
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from .. import config
from .xpoints import PlayerContext, dc_case_probabilities, full_game_minutes

OFFSET = 10            # pmf[i] is the probability of (i - OFFSET) points
SIZE = 61              # -10 .. 50 points
MAX_GOALS = 8          # per player per match, for goals and for assists
MAX_CONCEDED = 11
MAX_SAVES = 30
PARAMS_PATH = Path(__file__).with_name("points_dist.json")

# Bonus table cells: goals 0 / 1 / 2+, assists 0 / 1+, clean sheet 0 / 1, case sub / 60+.
GOAL_BUCKETS, ASSIST_BUCKETS = 3, 2
# Second rule (`DistParams.bonus_extra`): one more split. A keeper's save points 0 / 1 / 2 / 3+
# (saves 0-2, 3-5, 6-8, 9+); an outfielder's defensive contribution missed / hit.
SAVE_BUCKETS, DC_BUCKETS = 4, 2


def bonus_key(position: str, full: int, goals: int, assists: int, clean_sheet: int,
              extra: int | None = None) -> str:
    key = f"{position}|{full}|{min(goals, GOAL_BUCKETS - 1)}|{min(assists, ASSIST_BUCKETS - 1)}|{clean_sheet}"
    return key if extra is None else f"{key}|{extra}"


def extra_buckets(position: str) -> int:
    return SAVE_BUCKETS if position == "GK" else DC_BUCKETS


@dataclass(frozen=True)
class DistInputs:
    """One fixture's inputs: everything xP used, plus what `PlayerContext` does not carry."""

    position: str
    p_play: float
    p_60: float
    x_minutes: float
    x_goals: float
    x_assists: float
    opp_lambda: float
    p_clean_sheet: float
    x_saves: float = 0.0
    dc_per90: float = 0.0
    dc_size: float | None = None
    x_bonus: float = 0.0
    yellow_per90: float = 0.0
    red_per90: float = 0.0

    @classmethod
    def from_context(cls, ctx: PlayerContext, x_minutes: float, dc_per90: float = 0.0,
                     dc_size: float | None = None, yellow_per90: float = 0.0,
                     red_per90: float = 0.0) -> DistInputs:
        return cls(
            position=ctx.position, p_play=ctx.p_play, p_60=ctx.p_60, x_minutes=x_minutes,
            x_goals=ctx.goal_share * ctx.team_lambda, x_assists=ctx.assist_share * ctx.team_lambda,
            opp_lambda=ctx.opp_lambda, p_clean_sheet=ctx.p_clean_sheet, x_saves=ctx.x_saves,
            dc_per90=dc_per90, dc_size=dc_size, x_bonus=ctx.x_bonus,
            yellow_per90=yellow_per90, red_per90=red_per90,
        )


@dataclass
class DistParams:
    """Fitted pieces, frozen in `points_dist.json` (written by `scripts/compare_boom_bust.py`)."""

    bonus_table: dict                                   # bonus_key -> [P(0), P(1), P(2), P(3)]
    pen_save_per90: float = 0.0
    rate_size: dict = field(default_factory=dict)       # C1: {position: NB size}; absent = Poisson
    cdf_map: dict = field(default_factory=dict)         # C2: {position: map values on MAP_GRID}
    boom_lines: dict = field(default_factory=dict)      # {position: [[xp upper edge, line], ...]}
    # Second rule (eval.boom_bust): bonus also follows a keeper's saves and an outfielder's
    # defensive contribution; goals and assists share a common Poisson part of
    # ga_link * x_goals * x_assists, which leaves each one's own distribution unchanged.
    bonus_extra: bool = False
    ga_link: float = 0.0
    # Third rule: per position, the line of the model's own boom and bust chances on xP within
    # each peer band, and the cuts for "high ceiling" and "steady" (`labels`).
    label_ref: dict = field(default_factory=dict)
    candidate: str = "C0"
    trained_on: list = field(default_factory=list)

    def to_json(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls, d: dict) -> DistParams:
        return cls(**d)


def load(path: Path = PARAMS_PATH) -> DistParams:
    return DistParams.from_json(json.loads(path.read_text()))


MAP_GRID = np.linspace(0.0, 1.0, 201)


# ------------------------------------------------------------------------------------------ pmfs
_LOG_FACT = np.array([math.lgamma(i + 1) for i in range(64)])


def _poisson(mean: float, n: int) -> np.ndarray:
    k = np.arange(n)
    if mean <= 0:
        out = np.zeros(n)
        out[0] = 1.0
        return out
    logs = -mean + k * math.log(mean) - _LOG_FACT[:n]
    out = np.exp(logs)
    out[-1] += max(0.0, 1.0 - out.sum())          # the tail beyond n-1 goes in the last cell
    return out


def _nbinom(mean: float, size: float, n: int) -> np.ndarray:
    """Negative binomial with this mean and size (variance = mean + mean^2 / size)."""
    if mean <= 0:
        return _poisson(0.0, n)
    p = size / (size + mean)
    out = np.empty(n)
    out[0] = p ** size
    for i in range(1, n):
        out[i] = out[i - 1] * (i - 1 + size) / i * (1.0 - p)
    out[-1] += max(0.0, 1.0 - out.sum())
    return out


def _count(mean: float, size: float | None, n: int) -> np.ndarray:
    return _poisson(mean, n) if size is None else _nbinom(mean, size, n)


_G_ONEHOT = np.eye(GOAL_BUCKETS)[np.minimum(np.arange(MAX_GOALS), GOAL_BUCKETS - 1)]
_A_ONEHOT = np.eye(ASSIST_BUCKETS)[np.minimum(np.arange(MAX_GOALS), ASSIST_BUCKETS - 1)]


def _joint_returns(x_goals: float, x_assists: float, size: float | None, link: float) -> np.ndarray:
    """P(goals = g, assists = a) for one case, [MAX_GOALS, MAX_GOALS].

    Independent, unless `link` > 0 (and Poisson): then goals = Y1 + Y3 and assists = Y2 + Y3 with
    Y3 ~ Poisson(link * x_goals * x_assists) the part they share, so each is still Poisson at its
    own mean and only how often they come together changes.
    """
    if link <= 0 or size is not None or x_goals <= 0 or x_assists <= 0:
        return np.outer(_count(x_goals, size, MAX_GOALS), _count(x_assists, size, MAX_GOALS))
    mu3 = min(link * x_goals * x_assists, 0.999 * min(x_goals, x_assists))
    p1, p2 = _poisson(x_goals - mu3, MAX_GOALS), _poisson(x_assists - mu3, MAX_GOALS)
    p3 = _poisson(mu3, MAX_GOALS)
    joint = np.zeros((MAX_GOALS, MAX_GOALS))
    for k in range(MAX_GOALS):
        n = MAX_GOALS - k
        joint[k:, k:] += p3[k] * np.outer(p1[:n], p2[:n])
    return joint / joint.sum()


def _extra_states(inp: DistInputs, share: float, q_dc: float) -> tuple:
    """Second rule: (probabilities, points, bonus bucket) of the term bonus also follows.

    A keeper's save points, floor(saves / 3) for saves ~ Poisson; an outfielder's defensive
    contribution, missed or hit (+DC_POINTS).
    """
    if inp.position == "GK":
        if inp.x_saves <= 0:
            return np.array([1.0]), np.array([0]), np.array([0])
        s = _poisson(inp.x_saves * share, MAX_SAVES)
        p = np.bincount(np.arange(MAX_SAVES) // config.SAVES_PER_POINT, weights=s)
        pts = np.arange(len(p))
        return p, pts, np.minimum(pts, SAVE_BUCKETS - 1)
    return np.array([1.0 - q_dc, q_dc]), np.array([0, config.DC_POINTS]), np.array([0, 1])


def _bonus_cells(inp: DistInputs, params: DistParams, cases, joints, conceded_pmfs,
                 extras) -> dict:
    """{full: array[goal bucket, assist bucket, clean sheet, extra bucket, bonus]} for this
    player, scaled so expected bonus equals xP's `x_bonus`. The extra bucket has one value unless
    `params.bonus_extra` (then `extras` holds each case's `_extra_states`).

    The table says who gets bonus given the returns; the player's own rate says how much he
    collects. Below the table's mean, P(any bonus) in every cell is scaled down by the same
    factor. Above it, every cell is mixed with "3 bonus" by the same weight, which cannot run
    past certainty. Either way the mean is exactly `x_bonus` (up to 3 a game played).
    """
    pos = inp.position
    nb = extra_buckets(pos) if extras is not None else 1
    raw = {}
    table_mean = 0.0
    p_plays = sum(p for _full, p in cases)
    for i, ((full, p_case), joint, pc) in enumerate(zip(cases, joints, conceded_pmfs, strict=True)):
        cells = np.empty((GOAL_BUCKETS, ASSIST_BUCKETS, 2, nb, 4))
        for g in range(GOAL_BUCKETS):
            for a in range(ASSIST_BUCKETS):
                for cs in (0, 1):
                    for e in range(nb):
                        cells[g, a, cs, e] = params.bonus_table.get(
                            bonus_key(pos, full, g, a, cs, e if extras is not None else None),
                            (1.0, 0.0, 0.0, 0.0))
        raw[full] = cells
        if p_case <= 0:
            continue
        jb = _G_ONEHOT.T @ joint @ _A_ONEHOT
        p_cs = pc[0] if full else 0.0
        if extras is None:
            pe = np.array([1.0])
        else:
            pe = np.bincount(extras[i][2], weights=extras[i][0], minlength=nb)
        w = (jb[:, :, None, None] * np.array([1.0 - p_cs, p_cs])[None, None, :, None]
             * pe[None, None, None, :])
        table_mean += p_case * float((w * (cells @ np.arange(4))).sum())
    if table_mean <= 0 or inp.x_bonus <= 0:
        none = np.zeros((GOAL_BUCKETS, ASSIST_BUCKETS, 2, nb, 4))
        none[..., 0] = 1.0
        return {full: none for full in raw}
    out = {}
    if inp.x_bonus <= table_mean:
        s = inp.x_bonus / table_mean
        for full, cells in raw.items():
            new = cells * s
            new[..., 0] = 1.0 - s * (1.0 - cells[..., 0])
            out[full] = new
        return out
    top = 3.0 * p_plays
    w = 1.0 if top <= table_mean else min((inp.x_bonus - table_mean) / (top - table_mean), 1.0)
    three = np.array([0.0, 0.0, 0.0, 1.0])
    return {full: (1.0 - w) * cells + w * three for full, cells in raw.items()}


_G_BUCKET = np.minimum(np.arange(MAX_GOALS), GOAL_BUCKETS - 1)
_A_BUCKET = np.minimum(np.arange(MAX_GOALS), ASSIST_BUCKETS - 1)


def fixture_pmf(inp: DistInputs, params: DistParams,
                sub_minutes: float = config.SUB_APPEARANCE_MINUTES) -> np.ndarray:
    """P(points) for one fixture, as an array indexed by points + OFFSET."""
    pos = inp.position
    out = np.zeros(SIZE)
    p_play = min(max(inp.p_play, 0.0), 1.0)
    p_60 = min(max(inp.p_60, 0.0), p_play)
    p_sub = p_play - p_60
    out[OFFSET] += 1.0 - p_play
    if p_play <= 0 or inp.x_minutes <= 0:
        out[OFFSET] = 1.0
        return out

    m_full = full_game_minutes(p_play, p_60, inp.x_minutes, sub_minutes)
    denom = p_60 * m_full + p_sub * sub_minutes          # the cases' minutes, averaged
    q_dc_sub, q_dc_full = dc_case_probabilities(
        inp.dc_per90, p_play, p_60, inp.x_minutes, pos, sub_minutes, inp.dc_size)
    size = params.rate_size.get(pos)

    cases, joints, conceded_pmfs, extras = [], [], [], []
    for full, p_case, minutes in ((1, p_60, m_full), (0, p_sub, sub_minutes)):
        share = minutes / denom                            # this case's share of the per-90 rates
        cases.append((full, p_case))
        joints.append(_joint_returns(inp.x_goals * share, inp.x_assists * share, size,
                                     params.ga_link))
        extras.append(_extra_states(inp, share, q_dc_full if full else q_dc_sub))
        if full:
            pc = _poisson(inp.opp_lambda, MAX_CONCEDED)
            p0 = min(max(inp.p_clean_sheet, 0.0), 1.0)
            rest = pc[1:].sum()
            pc = np.concatenate([[p0], pc[1:] * ((1.0 - p0) / rest if rest > 0 else 0.0)])
        else:
            pc = _poisson(inp.opp_lambda * minutes / 90.0, MAX_CONCEDED)
        conceded_pmfs.append(pc)

    in_core = params.bonus_extra                           # saves / DC enumerated with bonus
    bonus = _bonus_cells(inp, params, cases, joints, conceded_pmfs, extras if in_core else None)
    goal_pts, assist_pts = config.GOAL_POINTS[pos], config.ASSIST_POINTS
    cs_pts = config.CLEAN_SHEET_POINTS[pos]
    g = np.arange(MAX_GOALS)[:, None, None, None, None]
    a = np.arange(MAX_GOALS)[None, :, None, None, None]
    c = np.arange(MAX_CONCEDED)[None, None, :, None, None]
    b = np.arange(4)[None, None, None, None, :]
    conceded_pen = -(c // config.GOALS_CONCEDED_PER_PENALTY) if pos in ("GK", "DEF") else 0 * c

    for (full, p_case), joint, pc, ex, minutes in zip(
            cases, joints, conceded_pmfs, extras, (m_full, sub_minutes), strict=True):
        if p_case <= 0:
            continue
        p_e, pts_e, bucket_e = ex if in_core else (np.array([1.0]), np.array([0]), np.array([0]))
        cs = ((c == 0) & bool(full)).astype(int)
        appearance = config.APPEARANCE_60_POINTS if full else config.APPEARANCE_SUB_POINTS
        cells = bonus[full][_G_BUCKET][:, _A_BUCKET][:, :, :, bucket_e]  # [g, a, cs, e, bonus]
        bon = np.empty((MAX_GOALS, MAX_GOALS, MAX_CONCEDED, len(p_e), 4))
        bon[:, :, 0] = cells[:, :, 1 if full else 0]       # nothing conceded: a clean sheet if 60+
        bon[:, :, 1:] = cells[:, :, 0][:, :, None]
        prob = (joint[:, :, None, None, None] * pc[None, None, :, None, None]
                * p_e[None, None, None, :, None] * bon)
        pts = (appearance + goal_pts * g + assist_pts * a + cs_pts * cs + conceded_pen
               + pts_e[None, None, None, :, None] + b)
        idx = np.clip(np.broadcast_to(pts, prob.shape) + OFFSET, 0, SIZE - 1)
        core = np.bincount(idx.ravel(), weights=prob.ravel(), minlength=SIZE)

        share = minutes / denom
        eff_minutes = share * inp.x_minutes                # per-90 rates at this case's minutes
        extra = np.array([1.0])                            # independent add-ons, from 0 points
        q_dc = q_dc_full if full else q_dc_sub
        if q_dc > 0 and not in_core:
            extra = np.convolve(extra, [1.0 - q_dc, 0.0, q_dc])
        if pos == "GK":
            if inp.x_saves > 0 and not in_core:
                s = _poisson(inp.x_saves * share, MAX_SAVES)
                extra = np.convolve(extra, np.bincount(
                    np.arange(MAX_SAVES) // config.SAVES_PER_POINT, weights=s))
            q_pen = min(params.pen_save_per90 * eff_minutes / 90.0, 0.5)
            if q_pen > 0:
                step = np.zeros(6)
                step[0], step[5] = 1.0 - q_pen, q_pen
                extra = np.convolve(extra, step)
        core = np.convolve(core, extra)[:SIZE]
        q_y = min(max(inp.yellow_per90, 0.0) * eff_minutes / 90.0, 0.9)
        q_r = min(max(inp.red_per90, 0.0) * eff_minutes / 90.0, 0.5)
        if q_y > 0 or q_r > 0:                             # cards move points down
            p_y, p_r = q_y * (1.0 - q_r), q_r
            core = ((1.0 - p_y - p_r) * core
                    + p_y * np.concatenate([core[1:], [0.0]])
                    + p_r * np.concatenate([core[3:], [0.0, 0.0, 0.0]]))
        out += p_case * core
    return out / out.sum()


# -------------------------------------------------------------------------------- the gameweek
def no_play_probability(inputs: list[DistInputs]) -> float:
    """P(no minutes in the gameweek), fixtures taken as independent."""
    return float(np.prod([1.0 - min(max(i.p_play, 0.0), 1.0) for i in inputs])) if inputs else 1.0


def gameweek_pmf(inputs: list[DistInputs], params: DistParams) -> np.ndarray:
    """P(points) for the gameweek: the fixtures convolved, then candidate C2's map if fitted."""
    pmf = np.zeros(SIZE)
    pmf[OFFSET] = 1.0
    for inp in inputs:
        pmf = np.convolve(pmf, fixture_pmf(inp, params))[OFFSET:OFFSET + SIZE]
    pmf = pmf / pmf.sum()
    if inputs and params.cdf_map.get(inputs[0].position) is not None:
        pmf = recalibrate(pmf, no_play_probability(inputs), params.cdf_map[inputs[0].position])
    return pmf


def plays_cdf(pmf: np.ndarray, p_no_play: float) -> np.ndarray | None:
    """The CDF given he plays: the no-minutes mass taken out of 0 points. None if he cannot play."""
    if p_no_play >= 1.0 - 1e-9:
        return None
    cond = pmf.copy()
    cond[OFFSET] = max(cond[OFFSET] - p_no_play, 0.0)
    return np.cumsum(cond / cond.sum())


def recalibrate(pmf: np.ndarray, p_no_play: float, cdf_map) -> np.ndarray:
    """Apply a monotone map (values on MAP_GRID) to the CDF given he plays; keep P(no minutes)."""
    cdf = plays_cdf(pmf, p_no_play)
    if cdf is None:
        return pmf
    new = np.interp(cdf, MAP_GRID, np.asarray(cdf_map, float))
    new = np.maximum.accumulate(np.clip(new, 0.0, 1.0))
    new[-1] = 1.0
    cond = np.diff(np.concatenate([[0.0], new]))
    out = (1.0 - p_no_play) * cond
    out[OFFSET] += p_no_play
    return out / out.sum()


# --------------------------------------------------------------------------------- read-outs
def mean(pmf: np.ndarray) -> float:
    return float(pmf @ (np.arange(SIZE) - OFFSET))


def at_least(pmf: np.ndarray, points: int) -> float:
    i = min(max(points + OFFSET, 0), SIZE)
    return float(pmf[i:].sum())


def at_most(pmf: np.ndarray, points: int) -> float:
    i = min(max(points + OFFSET + 1, 0), SIZE)
    return float(pmf[:i].sum())


def quantile(pmf: np.ndarray, q: float) -> int:
    """The smallest points total with P(points <= it) >= q."""
    return int(np.searchsorted(np.cumsum(pmf), q - 1e-12)) - OFFSET


def boom_line(position: str, xp: float, params: DistParams) -> int | None:
    """The peer line: what the top 15% of same-position starters at a similar xP score."""
    bands = params.boom_lines.get(position)
    if not bands:
        return None
    for upper, line in bands:
        if xp <= upper:
            return int(line)
    return int(bands[-1][1])


def peer_band(position: str, xp: float, params: DistParams) -> int | None:
    """Index of the peer band his xP falls in (the bands of `boom_line`)."""
    bands = params.boom_lines.get(position)
    if not bands:
        return None
    for i, (upper, _line) in enumerate(bands):
        if xp <= upper:
            return i
    return len(bands) - 1


def labels(position: str, xp: float, p_boom: float | None, p_bust: float,
           params: DistParams) -> dict:
    """Third rule: "high ceiling" and "steady", against same-position players at a similar xP.

    His chance minus what the model gives a player of his position at his xP (a line on xP within
    his peer band, `label_ref`), against the frozen cuts. No label without a reference."""
    ref = params.label_ref.get(position)
    band = peer_band(position, xp, params)
    if ref is None or band is None or p_boom is None:
        return {"high_ceiling": False, "steady": False}
    a, b = ref["boom"][band]
    c, d = ref["bust"][band]
    return {"high_ceiling": bool(p_boom - (a + b * xp) >= ref["cut_ceiling"]),
            "steady": bool(p_bust - (c + d * xp) <= ref["cut_steady"])}


def outlook(inputs: list[DistInputs], xp: float, params: DistParams,
            ceiling_positions: tuple = ()) -> dict:
    """What the site may show for a player's gameweek (third rule): his likely range, the 10th
    to 90th percentile of his points, and "high ceiling" where that label passed for his position.
    `xp` is his gameweek xP (summed over a double gameweek's fixtures)."""
    pmf = gameweek_pmf(inputs, params)
    position = inputs[0].position
    out: dict = {"lo": quantile(pmf, 0.10), "hi": quantile(pmf, 0.90)}
    if position in ceiling_positions:
        line = boom_line(position, xp, params)
        p_boom = at_least(pmf, line) if line is not None else None
        out["high_ceiling"] = labels(position, xp, p_boom, at_most(pmf, BUST_LINE),
                                     params)["high_ceiling"]
    return out


def summarise(pmf: np.ndarray, position: str, xp: float, p_no_play: float,
              params: DistParams) -> dict:
    """The numbers the site shows (docs/BOOM_BUST.md, Definitions)."""
    line = boom_line(position, xp, params)
    return {
        "p10": quantile(pmf, 0.10), "p50": quantile(pmf, 0.50), "p90": quantile(pmf, 0.90),
        "boom_line": line, "p_boom": at_least(pmf, line) if line is not None else None,
        "p_bust": at_most(pmf, BUST_LINE), "p_10plus": at_least(pmf, HAUL_LINE),
        "p_no_play": p_no_play,
    }


BUST_LINE = 2      # bust: 2 points or fewer, everyone (decided 2026-11-21)
HAUL_LINE = 10     # 10+: the captain comparison's like-for-like line
