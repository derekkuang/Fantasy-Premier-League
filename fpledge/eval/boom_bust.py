"""Boom, bust and score range: is the points distribution honest? (docs/BOOM_BUST.md)

WHAT IS TESTED. `models.distribution` turns a player's xP terms into the probability of every
points total. The site would show, per player: the range from the 10th to the 90th percentile,
a boom chance (P(points >= his peer line)), a bust chance (P(points <= 2)), and in the captain
comparison P(10+). xP itself does not change. Nothing displays unless this test says SHIP.

WHAT WAS LOOKED AT BEFORE THIS WAS WRITTEN (2026-11-20 and 21). A throwaway prototype of the same
construction (no penalty saves, no bonus scaling, full-game minutes fixed at 88, bonus table from
2024-25), on 2025-26 only, under production settings with the start model, which was refit on
2025-26. On starters it found: boom (a cross-fitted peer line) 16.9% predicted against 18.4%,
bust 70.7% against 66.2%, 10+ 3.7% against 4.4%, keepers' 10+ 1.5% against 3.6%; PIT deciles
9.0-11.2%; 10+ Brier beat an xP-only curve by -0.00098 [-0.00212, -0.00019]. Peer lines by xP band
were printed for 2025-26. Nothing was computed on 2023-24 or 2024-25 distributions, and nothing at
all on 2022-23.

THE CANDIDATES. All share one base: the harness under production settings (start model,
closing-odds lambdas, k=3 rate blend, saves 2.02, defensive contribution by case, cards and assist
factors), and a bonus table and penalty-save rate fitted on the three development seasons'
per-fixture rows (`fit_bonus_table`, `pen_save_rate`).

  C0   as built.
  C1   C0 with goals and assists negative binomial; a size per position from SIZE_GRID (None is
       Poisson), chosen by lowest RPS on starters.
  C2   C0 with a per-position monotone map on the CDF given he plays: isotonic regression of
       1[points <= t] on the predicted CDF at t, for t in THRESHOLDS, over rows where he played.

THE LINES. Boom: points >= the peer line, the 85th percentile (smallest points total with at
least 85% of outcomes at or below it) of actual points among starters of the same position in
the same xP band, PEER_BANDS equal-count bands, made monotone in xP; fitted once on 2025-26,
the only full season with defensive contribution, and frozen. Bust: points <= 2. Ten: points >= 10.

THE POPULATION. Starters: p_play >= 0.5 before the deadline (the largest over a double
gameweek's fixtures), every scored gameweek, whether or not they played.

THE DECISION, WRITTEN BEFORE ANY RUN OF THIS TEST.

  Development, 2023-24, 2024-25 and 2025-26.
    1. Leave one season out: C1's sizes and C2's map are fitted on two seasons and scored on the
       third. The bonus table, penalty-save rate and peer lines are fitted once on all three
       (they are the same in every candidate).
    2. Score each candidate by its ranked probability score (`rps`) over starters, pooled. The
       lowest wins, but a simpler candidate (C0, then C1, then C2) is kept unless the more
       complex one is lower by more than TIE x C0's pooled score.
    3. Go on only if the chosen candidate passes all five checks below on the pooled
       development predictions (bootstrap blocks: season-gameweek). Otherwise stop: nothing
       displays.
    4. Refit the chosen candidate on all three seasons and save it, with the bonus table,
       penalty-save rate and peer lines, to `models/points_dist.json`. That file is the one held
       out and the one that would ship.

  Held out, 2022-23, run once (`scripts/compare_boom_bust.py --held-out`). 2022-23 has no
  defensive contribution, so that term is tested only in development.
    SHIP           all five checks pass.
    DO NOT SHIP    any check fails. Nothing displays; a rerun needs a new rule.

  The checks, on starters:
    1. Boom, bust and ten: mean predicted within TOL_RATE of the actual rate.
    2. Predictions split by rank into five equal groups: in every group, mean predicted within
       TOL_FIFTHS of the actual rate.
    3. Boom tells players apart: Brier skill against the flat actual rate, 95% lower bound > 0.
    4. Against the best curve on xP alone (per position, isotonic, fitted on odd gameweeks and
       applied to even and the reverse, within each season): Brier difference 95% upper bound
       below MAX_WORSE (ten +0.0005, bust +0.001). The draft in docs/BOOM_BUST.md asked ten to
       BEAT the curve; this asks it not to lose, because the number's job is to be honest and
       check 3 already asks the per-player number to inform.
    5. Randomised PIT deciles (seed SEED) each between 8% and 12%.

  Intervals are a bootstrap over whole gameweeks, N_BOOT resamples, seed SEED.

Reported, deciding nothing: each candidate's score per season, the distribution's mean against
xP by position, P(plays) against appearing, the rates by position, the sizes and maps chosen.

RESULT OF THE FIRST RULE: development passed, held out 2022-23 DO NOT SHIP (HANDOFF §47).

-----------------------------------------------------------------------------------------------
THE SECOND RULE, WRITTEN 2026-11-22, AFTER THE FIRST FAILED AND BEFORE ANY RUN OF IT.

WHY. The 2022-23 run was misconfigured (its prior season has no xG). Afterwards, on the
development seasons only, the frozen fit failed the first rule's checks in two of three full
seasons and in every season's GW2-12: pooling three seasons had hidden it. Taken apart
(HANDOFF §48):
  (a) Noise. A team's clean sheet and goals are shared by its players, so a short window is far
      noisier than independent rows suggest. Intervals over whole gameweeks keep that in.
  (b) The haul tail is thin. 10+ predicted 3.4% against 4.2%; keepers 2.0% against 3.8%,
      midfielders and defenders about a fifth short, forwards right. A keeper's bonus after a
      clean sheet averages 0.04-0.39 with 0-2 saves and 2.3-2.6 with 6+, and the table ignored
      saves. A defender's after a clean sheet is 0.34 without defensive contribution and 0.94
      with it. A goal and an assist in one match come 21-25% more often than independence
      gives, while each alone, and two goals, are right.
  (c) 2025-26's prior season has no defensive contribution, so the harness held every rate near
      zero all season (defenders' DC points 0.08 a fixture predicted, 0.39 actual, GW2-12).
      Production's prior season, 2025-26, has it.
  (d) An in-season level correction, per position and term, was tried and dropped: it barely
      moved GW2-12, where there is least to correct from, and made 2024-25 worse.
WHAT WAS LOOKED AT: all of that, on 2023-24, 2024-25 and 2025-26, and team goals and clean
sheets on 2022-23. Nothing on 2026-27.

THE HARNESS. The first rule's, with `inseason_prior=("dc",)` for 2025-26 (c).

THE CANDIDATES. Bonus table, penalty-save rate and link are fitted leave one season out. Peer
lines are refit once on 2025-26 under this harness and frozen, the same in all three.
  B0  the first rule's C0.
  B1  B0 with bonus split also by a keeper's save points (0/1/2/3+) and an outfielder's
      defensive contribution (missed/hit), both enumerated with bonus (`bonus_extra`).
  B2  B1 with goals and assists sharing a Poisson part of ga_link * x_goals * x_assists;
      ga_link fitted on outfield fixtures he played 60+ so that the expected number of
      "a goal and an assist" equals the actual (`fit_ga_link`).

THE DECISION.
  Development, 2023-24 to 2025-26.
    1. The bar, on leave-one-season-out predictions. All of:
       a. every season, in each of WINDOWS and over the full season: RATES, overall and by
          position;
       b. every full season: FIFTHS, SKILL, NOT WORSE THAN XP, PIT;
       c. pooled: the first rule's five checks, as before, and RATES by position.
    2. B0, B1, B2 in that order: the first that passes the bar, and whose pooled starter RPS is
       no worse than B0's by more than TIE x B0's, is chosen. None: stop, nothing displays.
    3. Refit the chosen one on all three seasons and save it to `models/points_dist.json`.

  Confirmation, CONFIRM_SEASON, GW2 to the last final gameweek landed when it runs, run once
  (`scripts/compare_boom_bust.py --confirm`), from our own landed results
  (`compare_player_rates.load_this_season`); the prior is 2025-26, which has every stat.
    SHIP           RATES overall and by position, FIFTHS, SKILL, NOT WORSE THAN XP and PIT all
                   pass.
    DO NOT SHIP    anything fails. Nothing displays; a rerun needs a new rule.

  The tests, on starters. Intervals: 95%, bootstrap over whole gameweeks, N_BOOT, seed SEED.
  A miss fails only when the interval is clear of the tolerance, which is the point of (a).
    RATES        boom and bust: the interval of (actual - predicted) reaches inside
                 +-TOL_RATE. Ten: the interval of actual / predicted reaches inside TEN_RATIO
                 (a rare event is judged by ratio: 2% against 4% is a big miss).
    FIFTHS       five equal groups by predicted rank, per event: each group's interval of
                 (actual - predicted) reaches inside +-TOL_FIFTHS.
    SKILL        boom Brier skill against the flat rate: lower bound > 0.
    NOT WORSE THAN XP   ten and bust Brier difference against the xP-alone curve (as check 4):
                 lower bound below MAX_WORSE, so not clearly worse.
    PIT          each randomised PIT decile's interval reaches inside PIT_RANGE.

RESULT OF THE SECOND RULE: development failed for every candidate; nothing displays (HANDOFF §48).

-----------------------------------------------------------------------------------------------
THE THIRD RULE, WRITTEN 2026-11-22, AFTER THE SECOND FAILED AND BEFORE ANY RUN OF IT.

WHY. The second rule's B1 failed only RATES: defenders' bust in 2023-24 (full season and GW2-12)
and in 2024-25 GW2-12, and keepers' 10+ in 2025-26 GW13-25. It passed FIFTHS, SKILL, NOT WORSE
THAN XP and PIT in every development season. The defender misses follow the market's clean-sheet
level (HANDOFF §49): in 2023-24 goals ran above the closing line until about GW26, an error every
model fed by closing odds carries and no change to the formula removes. A displayed percentage
carries it. A range is less exposed (a clean sheet that does not come moves a defender from 6
points to 2, usually both inside his range), and a comparison between players of one position at
a similar xP hardly at all, since they share the level. So this rule changes what would display,
not the bar for the same claim: no percentage is shown anywhere, and each thing that is shown is
tested as the claim it makes.

WHAT WAS LOOKED AT: everything in the second rule and its results, including B1's PIT deciles per
season (first decile 0.118, 0.100, 0.099; last 0.099, 0.107, 0.106), and §49's clean-sheet and
keeper-save analysis. Never computed on any season: the range's coverage, any label, any lift.
Nothing of the distribution on 2026-27.

WHAT WOULD DISPLAY, per player and gameweek.
  RANGE    "likely lo to hi": lo and hi his RANGE_Q quantiles (`dist.quantile`).
  LABELS   defenders, midfielders and forwards. "High ceiling": his boom chance (points at or
           above the peer line, as before) well above that of same-position players at a similar
           xP. "Steady": his bust chance (2 points or fewer) well below theirs. A player may carry
           both or neither. Keepers get none: their haul tail is still short (pooled 10+ ratio
           1.40 in the second rule).
  No boom, bust or 10+ percentage: not on the player sheet, the Players table or the captain view.

THE DISTRIBUTION. B1, fitted as in the second rule: bonus table (with saves and defensive
contribution) and penalty-save rate leave one season out; peer lines refit once on 2025-26 under
this harness and frozen. The harness is the second rule's with keeper save points rounded per
match (`save_points_mode="floor"`, E5, PR #17), so that xP is production's once E5 merges. That
moves keepers' xP only, hence only keepers' peer lines, and keepers get no labels.

THE LABELS, EXACTLY. Within each position and peer band (the PEER_BANDS bands of the peer lines),
a least-squares line of the model's own chance on xP over the reference rows gives the chance for
a player at that xP; a player's relative chance is his chance minus it. "High ceiling": relative
boom chance at or above the (1 - LABEL_SHARE) quantile over the position's reference rows.
"Steady": relative bust chance at or below their LABEL_SHARE quantile. Reference rows: in
development, starters of the other two seasons under the same fold's fit; for the confirmation and
the site, the three development seasons under the final fit, frozen in `points_dist.json`
(`label_ref`). No outcome enters a label.

THE TESTS, on starters. Intervals 95%, a bootstrap over whole gameweeks, N_BOOT, seed SEED.
  RANGE   below (points < lo), inside, above (points > hi): the interval of (actual - predicted)
          reaches inside +-TOL_RANGE, for all three, per position.
  LIFT    each row's event (boom for "high ceiling", bust for "steady") minus a least-squares line
          of that event on xP within its season, position and peer band, over the rows tested.
          The lift is that residual's mean over the labelled rows minus its mean over the rest. It
          passes when its interval is on the label's side of zero: above for "high ceiling", below
          for "steady". The model's own lift (its chances in place of the events) is reported.

THE DECISION. Each position's range and each label is decided on its own; what fails does not
display.
  Development, 2023-24 to 2025-26 (`scripts/compare_boom_bust.py --v3`).
    RANGE, per position: passes in every season, over the full season and over GW2-18 (the
      stretch the confirmation covers), and pooled over the three seasons.
    LABELS, per label: the lift over defenders, midfielders and forwards together passes in every
      season, full and GW2-18; and then, pooled over the seasons, per position. Positions that
      pass both go on.
    Nothing passes: stop. Nothing displays and boom/bust closes.
    Anything passes: refit B1 on all three seasons, fit the label reference, save both.
  Confirmation, CONFIRM_SEASON CONFIRM3_GWS, run once after GW18 is final, from our own landed
  results (`--confirm3`), with the saved fit.
    RANGE     a position that went on SHIPS if its RANGE passes.
    LABELS    a label that went on SHIPS, for its positions, if its lift over those positions
              together passes. Per position: reported, deciding nothing.
    What does not ship does not display, and a rerun needs a new rule. Nothing ships: boom/bust
    closes.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence

import numpy as np

from .. import config
from ..models import distribution as dist

DEV_SEASONS = ("2023-24", "2024-25", "2025-26")
# Second rule
CONFIRM_SEASON = "2026-27"
WINDOWS = (("GW2-12", 2, 12), ("GW13-25", 13, 25), ("GW26-38", 26, 38))
TEN_RATIO = (0.8, 1.25)
LINK_MAX = 5.0
DC_FIRST_SEASON = "2025-26"
INSEASON_PRIOR = {"2025-26": ("dc",)}
HELD_OUT_SEASON = "2022-23"
PEER_LINE_SEASON = "2025-26"
STARTER = 0.5
SIZE_GRID = (None, 16.0, 8.0, 4.0, 2.0, 1.0)
THRESHOLDS = tuple(range(-3, 26))
PEER_Q = 0.85
PEER_BANDS = 10
TIE = 0.001
TOL_RATE = 0.020
TOL_FIFTHS = {"boom": 0.03, "bust": 0.05, "ten": 0.03}
MAX_WORSE = {"ten": 0.0005, "bust": 0.001}
PIT_RANGE = (0.08, 0.12)
N_BOOT = 2000
SEED = 20261121
POSITIONS = ("GK", "DEF", "MID", "FWD")
# Third rule
RANGE_Q = (0.10, 0.90)
TOL_RANGE = 0.03
LABEL_POSITIONS = ("DEF", "MID", "FWD")
LABEL_SHARE = 1.0 / 3.0
WINDOWS3 = (("full", 2, 38), ("GW2-18", 2, 18))
CONFIRM3_GWS = (2, 18)
SAVE_POINTS3 = "floor"
MIN_CELL = 30


# ------------------------------------------------------------------------------- fitted pieces
def row_extra(r: dict) -> int:
    """The second rule's extra bonus split for one fixture row: a keeper's save points (capped
    at 3+), an outfielder's defensive contribution hit (only in seasons that score it)."""
    if r["position"] == "GK":
        return min(int(r.get("saves", 0)) // config.SAVES_PER_POINT, dist.SAVE_BUCKETS - 1)
    thr = config.DC_THRESHOLD_DEF if r["position"] == "DEF" else config.DC_THRESHOLD_MID_FWD
    return int(str(r.get("season", "")) >= DC_FIRST_SEASON and int(r.get("dc", 0)) >= thr)


def fit_bonus_table(rows: Iterable[dict], prior_weight: float = 5.0, extra: bool = False) -> dict:
    """{bonus_key: [P(0), P(1), P(2), P(3)]} from per-fixture rows with minutes > 0.

    A cell is shrunk towards its position-and-case cell with the same returns but no clean
    sheet split by `prior_weight` pseudo-rows, so a thin cell (a keeper's two goals) borrows
    from a fatter one rather than reading noise. With `extra` (the second rule's B1, B2), each
    of those cells is split again by `row_extra` and shrunk towards it the same way; rows then
    need `saves`, `dc` and `season`.
    """
    rows = list(rows)
    counts: dict = defaultdict(lambda: np.zeros(4))
    counts_x: dict = defaultdict(lambda: np.zeros(4))
    for r in rows:
        pos, mins = r["position"], r["minutes"]
        if pos not in POSITIONS or mins <= 0:
            continue
        full = int(mins >= 60)
        cs = int(r.get("clean_sheets", 0) > 0) if full else 0
        b = min(max(int(r["bonus"]), 0), 3)
        counts[dist.bonus_key(pos, full, r["goals_scored"], r["assists"], cs)][b] += 1
        if extra:
            counts_x[dist.bonus_key(pos, full, r["goals_scored"], r["assists"], cs, row_extra(r))][b] += 1
    table = {}
    for pos in POSITIONS:
        for full in (0, 1):
            for g in range(dist.GOAL_BUCKETS):
                for a in range(dist.ASSIST_BUCKETS):
                    parent = (counts[dist.bonus_key(pos, full, g, a, 0)]
                              + counts[dist.bonus_key(pos, full, g, a, 1)])
                    parent = parent / parent.sum() if parent.sum() > 0 else np.array([1.0, 0, 0, 0])
                    for cs in (0, 1):
                        c = counts[dist.bonus_key(pos, full, g, a, cs)] + prior_weight * parent
                        cell = c / c.sum()
                        if not extra:
                            table[dist.bonus_key(pos, full, g, a, cs)] = [round(float(v), 6) for v in cell]
                            continue
                        for e in range(dist.extra_buckets(pos)):
                            key = dist.bonus_key(pos, full, g, a, cs, e)
                            cx = counts_x[key] + prior_weight * cell
                            table[key] = [round(float(v), 6) for v in cx / cx.sum()]
    return table


def fit_ga_link(x_goals: np.ndarray, x_assists: np.ndarray, goals: np.ndarray,
                assists: np.ndarray) -> float:
    """The second rule's B2 link: the value whose expected count of fixtures with a goal AND an
    assist equals the actual count. Means are for the fixture he played (rows where he did)."""
    target = float(((goals >= 1) & (assists >= 1)).sum())
    xg, xa = np.maximum(x_goals, 0.0), np.maximum(x_assists, 0.0)

    def expected(c: float) -> float:
        mu3 = np.minimum(c * xg * xa, 0.999 * np.minimum(xg, xa))
        return float((1.0 - np.exp(-xg) - np.exp(-xa) + np.exp(-(xg + xa - mu3))).sum())

    if expected(0.0) >= target:
        return 0.0
    if expected(LINK_MAX) <= target:
        return LINK_MAX
    lo, hi = 0.0, LINK_MAX
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if expected(mid) < target else (lo, mid)
    return round((lo + hi) / 2, 4)


def pen_save_rate(rows: Iterable[dict]) -> float:
    """Penalties saved per 90 keeper minutes."""
    saved = minutes = 0.0
    for r in rows:
        if r["position"] == "GK" and r["minutes"] > 0:
            saved += r.get("penalties_saved", 0)
            minutes += r["minutes"]
    return saved / (minutes / 90.0) if minutes > 0 else 0.0


def fit_peer_lines(xp: np.ndarray, pos: np.ndarray, actual: np.ndarray,
                   bands: int = PEER_BANDS, q: float = PEER_Q) -> dict:
    """{position: [[xp upper edge, line], ...]}: the q-quantile of actual points in equal-count
    xP bands, made non-decreasing in xP (pool-adjacent-violators, weighted by band size)."""
    from sklearn.isotonic import IsotonicRegression

    out = {}
    for p in POSITIONS:
        m = pos == p
        if m.sum() < bands * 20:
            continue
        order = np.argsort(xp[m], kind="stable")
        xs, ys = xp[m][order], actual[m][order]
        groups = np.array_split(np.arange(len(xs)), bands)
        uppers = [float(xs[g[-1]]) for g in groups]
        lines = [float(np.quantile(ys[g], q, method="inverted_cdf")) for g in groups]
        sizes = [len(g) for g in groups]
        mono = IsotonicRegression().fit(range(bands), lines, sample_weight=sizes).predict(range(bands))
        steps = np.maximum.accumulate(np.round(mono)).astype(int)
        out[p] = [[round(u, 4), int(v)] for u, v in zip(uppers, steps, strict=True)]
    return out


def fit_cdf_map(cdfs: np.ndarray, actual: np.ndarray) -> list:
    """C2: isotonic map from predicted to actual P(points <= t), given he plays, on MAP_GRID.

    `cdfs` are CDFs given he plays (rows: player-gameweeks where he played; columns: points
    index), `actual` the points. Pinned to 0 at 0 and 1 at 1, so the support cannot move.
    """
    from sklearn.isotonic import IsotonicRegression

    cols = [t + dist.OFFSET for t in THRESHOLDS]
    x = cdfs[:, cols].ravel()
    z = (actual[:, None] <= np.array(THRESHOLDS)[None, :]).ravel().astype(float)
    iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(x, z)
    vals = np.maximum.accumulate(iso.predict(dist.MAP_GRID))
    vals[0], vals[-1] = 0.0, 1.0
    return [round(float(v), 6) for v in vals]


# ------------------------------------------------------------------------------------- scores
def rps(cdf: np.ndarray, actual: np.ndarray) -> np.ndarray:
    """Ranked probability score per row over THRESHOLDS: sum of (F(t) - 1[y <= t])^2."""
    cols = [t + dist.OFFSET for t in THRESHOLDS]
    ind = actual[:, None] <= np.array(THRESHOLDS)[None, :]
    return ((cdf[:, cols] - ind) ** 2).sum(axis=1)


def pit_deciles(cdf: np.ndarray, actual: np.ndarray, seed: int = SEED) -> list:
    """Share of randomised PIT values in each tenth: F(y-1) + U x P(y)."""
    i = np.clip(actual + dist.OFFSET, 0, cdf.shape[1] - 1)
    rows = np.arange(len(actual))
    hi = cdf[rows, i]
    lo = np.where(i > 0, cdf[rows, np.maximum(i - 1, 0)], 0.0)
    u = lo + np.random.default_rng(seed).random(len(actual)) * (hi - lo)
    return (np.histogram(u, bins=10, range=(0.0, 1.0))[0] / len(u)).tolist()


def event_probs(pmf: np.ndarray, lines: np.ndarray) -> dict:
    """{boom, bust, ten}: predicted chances per row (`lines` are the boom lines)."""
    cdf = np.cumsum(pmf, axis=1)
    rows = np.arange(len(pmf))
    boom_i = np.clip(lines - 1 + dist.OFFSET, -1, pmf.shape[1] - 1)
    p_below = np.where(boom_i >= 0, cdf[rows, np.maximum(boom_i, 0)], 0.0)
    return {"boom": 1.0 - p_below,
            "bust": cdf[:, dist.BUST_LINE + dist.OFFSET],
            "ten": 1.0 - cdf[:, dist.HAUL_LINE - 1 + dist.OFFSET]}


def events(actual: np.ndarray, lines: np.ndarray) -> dict:
    return {"boom": (actual >= lines).astype(float),
            "bust": (actual <= dist.BUST_LINE).astype(float),
            "ten": (actual >= dist.HAUL_LINE).astype(float)}


def fifths_gap(pred: np.ndarray, event: np.ndarray) -> tuple[float, list]:
    """Largest |mean predicted - actual rate| over five equal groups by predicted rank."""
    groups = np.array_split(np.argsort(pred, kind="stable"), 5)
    rows = [(float(pred[g].mean()), float(event[g].mean())) for g in groups]
    return max(abs(a - b) for a, b in rows), rows


def xp_alone(xp: np.ndarray, pos: np.ndarray, gw: np.ndarray, season: np.ndarray,
             event: np.ndarray, increasing: bool) -> np.ndarray:
    """The best curve on xP alone: per season and position, isotonic in xP, cross-fitted on odd
    and even gameweeks."""
    from sklearn.isotonic import IsotonicRegression

    out = np.zeros(len(xp))
    for s in np.unique(season):
        for p in POSITIONS:
            for par in (0, 1):
                tr = (season == s) & (pos == p) & (gw % 2 != par)
                te = (season == s) & (pos == p) & (gw % 2 == par)
                if te.sum() == 0:
                    continue
                if tr.sum() < 10:
                    out[te] = event[(season == s) & (pos == p)].mean()
                    continue
                iso = IsotonicRegression(increasing=increasing, y_min=0.0, y_max=1.0,
                                         out_of_bounds="clip").fit(xp[tr], event[tr])
                out[te] = iso.predict(xp[te])
    return out


def _block_sums(blocks: np.ndarray, *cols: np.ndarray) -> tuple[np.ndarray, list]:
    keys, inv = np.unique(blocks, return_inverse=True)
    sums = [np.bincount(inv, weights=c, minlength=len(keys)) for c in cols]
    return np.bincount(inv, minlength=len(keys)).astype(float), sums


def _resample_counts(n_blocks: int, n_boot: int = N_BOOT, seed: int = SEED) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.multinomial(n_blocks, np.full(n_blocks, 1.0 / n_blocks), size=n_boot).astype(float)


def brier_skill_ci(pred: np.ndarray, event: np.ndarray, blocks: np.ndarray) -> dict:
    """Brier skill against the flat actual rate, with a block-bootstrap 95% interval."""
    n, (se, sq) = _block_sums(blocks, event, (pred - event) ** 2)
    def skill(n_, se_, sq_):
        flat = se_ - se_ ** 2 / n_          # sum of (e - mean e)^2 for 0/1 events
        return 1.0 - sq_ / flat
    point = float(skill(n.sum(), se.sum(), sq.sum()))
    w = _resample_counts(len(n))
    boots = skill(w @ n, w @ se, w @ sq)
    return {"skill": point, "ci": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]}


def brier_diff_ci(pred: np.ndarray, base: np.ndarray, event: np.ndarray, blocks: np.ndarray) -> dict:
    """Brier(pred) - Brier(base), with a block-bootstrap 95% interval."""
    n, (d,) = _block_sums(blocks, (pred - event) ** 2 - (base - event) ** 2)
    point = float(d.sum() / n.sum())
    w = _resample_counts(len(n))
    boots = (w @ d) / (w @ n)
    return {"diff": point, "ci": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]}


def checks(pmf: np.ndarray, actual: np.ndarray, xp: np.ndarray, pos: np.ndarray, gw: np.ndarray,
           season: np.ndarray, lines: np.ndarray) -> dict:
    """The five checks, on rows that are already starters only."""
    pred = event_probs(pmf, lines)
    ev = events(actual, lines)
    blocks = np.array([f"{s}:{g}" for s, g in zip(season, gw, strict=True)])
    out: dict = {"n": len(actual), "rates": {}, "fifths": {}}
    ok1 = ok2 = True
    for k in ("boom", "bust", "ten"):
        p, e = float(pred[k].mean()), float(ev[k].mean())
        out["rates"][k] = {"predicted": p, "actual": e, "pass": abs(p - e) <= TOL_RATE}
        ok1 &= out["rates"][k]["pass"]
        gap, rows = fifths_gap(pred[k], ev[k])
        out["fifths"][k] = {"max_gap": gap, "groups": rows, "pass": gap <= TOL_FIFTHS[k]}
        ok2 &= out["fifths"][k]["pass"]
    sk = brier_skill_ci(pred["boom"], ev["boom"], blocks)
    out["boom_skill"] = {**sk, "pass": sk["ci"][0] > 0}
    out["vs_xp_alone"] = {}
    ok4 = True
    for k, inc in (("ten", True), ("bust", False)):
        base = xp_alone(xp, pos, gw, season, ev[k], increasing=inc)
        d = brier_diff_ci(pred[k], base, ev[k], blocks)
        out["vs_xp_alone"][k] = {**d, "pass": d["ci"][1] < MAX_WORSE[k]}
        ok4 &= out["vs_xp_alone"][k]["pass"]
    dec = pit_deciles(np.cumsum(pmf, axis=1), actual)
    out["pit"] = {"deciles": dec, "pass": all(PIT_RANGE[0] <= v <= PIT_RANGE[1] for v in dec)}
    out["pass"] = {"1 rates": bool(ok1), "2 fifths": bool(ok2), "3 boom skill": out["boom_skill"]["pass"],
                   "4 vs xP alone": bool(ok4), "5 PIT": out["pit"]["pass"]}
    out["all_pass"] = all(out["pass"].values())
    return out


def choose(scores: dict, c0: float, order: Sequence[str] = ("C0", "C1", "C2"), tie: float = TIE) -> str:
    """Rule 2: the lowest pooled score, unless a simpler candidate is within tie x C0's."""
    chosen = order[0]
    for cand in order[1:]:
        if scores[cand] < scores[chosen] - tie * c0:
            chosen = cand
    return chosen


# --------------------------------------------------------------------------- the second rule
def ratio_of_sums_ci(blocks: np.ndarray, num: np.ndarray, den: np.ndarray) -> list:
    """[point, low, high]: sum(num) / sum(den), with a 95% bootstrap over whole blocks."""
    _n, (sn, sd) = _block_sums(blocks, num, den)
    w = _resample_counts(len(sn))
    boots = (w @ sn) / np.maximum(w @ sd, 1e-12)
    return [float(sn.sum() / sd.sum()), float(np.percentile(boots, 2.5)),
            float(np.percentile(boots, 97.5))]


def _reaches(ci: list, lo: float, hi: float) -> bool:
    """The interval [ci[1], ci[2]] reaches inside [lo, hi]."""
    return ci[2] >= lo and ci[1] <= hi


def _rate_cells(pred: dict, ev: dict, blocks: np.ndarray) -> dict:
    ones = np.ones(len(blocks))
    out = {}
    for k in ("boom", "bust"):
        ci = ratio_of_sums_ci(blocks, ev[k] - pred[k], ones)
        out[k] = {"gap": ci, "pass": _reaches(ci, -TOL_RATE, TOL_RATE)}
    ci = ratio_of_sums_ci(blocks, ev["ten"], pred["ten"])
    out["ten"] = {"ratio": ci, "pass": _reaches(ci, *TEN_RATIO)}
    return out


def rates_test(pred: dict, ev: dict, pos: np.ndarray, blocks: np.ndarray) -> dict:
    """RATES, overall and by position."""
    out = {"all": _rate_cells(pred, ev, blocks)}
    for p in POSITIONS:
        m = pos == p
        if m.any():
            out[p] = _rate_cells({k: v[m] for k, v in pred.items()},
                                 {k: v[m] for k, v in ev.items()}, blocks[m])
    out["pass"] = all(c["pass"] for cells in out.values() for c in cells.values())
    return out


def fifths_test(pred: dict, ev: dict, blocks: np.ndarray) -> dict:
    out = {}
    for k in ("boom", "bust", "ten"):
        groups = np.array_split(np.argsort(pred[k], kind="stable"), 5)
        cells = []
        for g in groups:
            ci = ratio_of_sums_ci(blocks[g], ev[k][g] - pred[k][g], np.ones(len(g)))
            cells.append({"gap": ci, "pass": _reaches(ci, -TOL_FIFTHS[k], TOL_FIFTHS[k])})
        out[k] = cells
    out["pass"] = all(c["pass"] for k in ("boom", "bust", "ten") for c in out[k])
    return out


def pit_test(cdf: np.ndarray, actual: np.ndarray, blocks: np.ndarray, seed: int = SEED) -> dict:
    i = np.clip(actual + dist.OFFSET, 0, cdf.shape[1] - 1)
    rows = np.arange(len(actual))
    hi = cdf[rows, i]
    lo = np.where(i > 0, cdf[rows, np.maximum(i - 1, 0)], 0.0)
    u = lo + np.random.default_rng(seed).random(len(actual)) * (hi - lo)
    d = np.minimum((u * 10).astype(int), 9)
    ones = np.ones(len(u))
    cells = [ratio_of_sums_ci(blocks, (d == j).astype(float), ones) for j in range(10)]
    return {"deciles": cells, "pass": all(_reaches(c, *PIT_RANGE) for c in cells)}


def full_tests(pmf: np.ndarray, actual: np.ndarray, xp: np.ndarray, pos: np.ndarray,
               gw: np.ndarray, season: np.ndarray, lines: np.ndarray) -> dict:
    """RATES, FIFTHS, SKILL, NOT WORSE THAN XP and PIT: a full season in development, and the
    confirmation."""
    pred, ev = event_probs(pmf, lines), events(actual, lines)
    blocks = np.array([f"{s}:{g}" for s, g in zip(season, gw, strict=True)])
    out = {"n": len(actual), "rates": rates_test(pred, ev, pos, blocks),
           "fifths": fifths_test(pred, ev, blocks)}
    sk = brier_skill_ci(pred["boom"], ev["boom"], blocks)
    out["skill"] = {**sk, "pass": sk["ci"][0] > 0}
    out["vs_xp"] = {}
    for k, inc in (("ten", True), ("bust", False)):
        d = brier_diff_ci(pred[k], xp_alone(xp, pos, gw, season, ev[k], increasing=inc), ev[k], blocks)
        out["vs_xp"][k] = {**d, "pass": d["ci"][0] < MAX_WORSE[k]}
    out["vs_xp"]["pass"] = all(v["pass"] for v in out["vs_xp"].values())
    out["pit"] = pit_test(np.cumsum(pmf, axis=1), actual, blocks)
    out["pass"] = {"rates": out["rates"]["pass"], "fifths": out["fifths"]["pass"],
                   "skill": out["skill"]["pass"], "not worse than xp": out["vs_xp"]["pass"],
                   "pit": out["pit"]["pass"]}
    out["all_pass"] = all(out["pass"].values())
    return out


def window_rates(pmf: np.ndarray, actual: np.ndarray, pos: np.ndarray, gw: np.ndarray,
                 season: np.ndarray, lines: np.ndarray) -> dict:
    """RATES, overall and by position, in each of WINDOWS (development bar 1a)."""
    pred, ev = event_probs(pmf, lines), events(actual, lines)
    blocks = np.array([f"{s}:{g}" for s, g in zip(season, gw, strict=True)])
    out = {}
    for name, lo, hi in WINDOWS:
        m = (gw >= lo) & (gw <= hi)
        if m.any():
            out[name] = rates_test({k: v[m] for k, v in pred.items()},
                                   {k: v[m] for k, v in ev.items()}, pos[m], blocks[m])
    out["pass"] = all(v["pass"] for v in out.values())
    return out


def choose_first_passing(passes: dict, rps_pooled: dict, order: Sequence[str] = ("B0", "B1", "B2"),
                         tie: float = TIE) -> str | None:
    """Second rule 2: the first in `order` that passes the bar and is not worse than the first
    candidate's pooled RPS by more than tie x it. None if there is none."""
    base = rps_pooled[order[0]]
    for cand in order:
        if passes[cand] and rps_pooled[cand] <= base * (1.0 + tie):
            return cand
    return None


# ---------------------------------------------------------------------------- the third rule
def score_range(pmf: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(lo, hi) per row: the RANGE_Q quantiles in points, as `dist.quantile` takes them."""
    cdf = np.cumsum(pmf, axis=1)
    lo = (cdf < RANGE_Q[0] - 1e-12).sum(axis=1) - dist.OFFSET
    hi = (cdf < RANGE_Q[1] - 1e-12).sum(axis=1) - dist.OFFSET
    return lo, hi


def range_probs(pmf: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> dict:
    """Predicted chances of finishing below, inside and above the range."""
    cdf = np.cumsum(pmf, axis=1)
    rows = np.arange(len(pmf))
    li = lo + dist.OFFSET
    below = np.where(li > 0, cdf[rows, np.maximum(li - 1, 0)], 0.0)
    above = 1.0 - cdf[rows, np.minimum(hi + dist.OFFSET, pmf.shape[1] - 1)]
    return {"below": below, "inside": 1.0 - below - above, "above": above}


def range_events(actual: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> dict:
    below, above = (actual < lo).astype(float), (actual > hi).astype(float)
    return {"below": below, "inside": 1.0 - below - above, "above": above}


def _range_cells(pred: dict, ev: dict, blocks: np.ndarray) -> dict:
    ones = np.ones(len(blocks))
    out = {}
    for k in ("below", "inside", "above"):
        ci = ratio_of_sums_ci(blocks, ev[k] - pred[k], ones)
        out[k] = {"predicted": float(pred[k].mean()), "actual": float(ev[k].mean()), "gap": ci,
                  "pass": _reaches(ci, -TOL_RANGE, TOL_RANGE)}
    return out


def range_test(pmf: np.ndarray, actual: np.ndarray, pos: np.ndarray, blocks: np.ndarray) -> dict:
    """RANGE: below, inside and above, overall (reported) and per position (decisive)."""
    lo, hi = score_range(pmf)
    pred, ev = range_probs(pmf, lo, hi), range_events(actual, lo, hi)
    out: dict = {"all": _range_cells(pred, ev, blocks), "pass": {}}
    for p in POSITIONS:
        m = pos == p
        if m.any():
            out[p] = _range_cells({k: v[m] for k, v in pred.items()},
                                  {k: v[m] for k, v in ev.items()}, blocks[m])
            out["pass"][p] = all(c["pass"] for c in out[p].values())
    return out


def peer_bands(xp: np.ndarray, pos: np.ndarray, boom_lines: dict) -> np.ndarray:
    """Per row, the index of the peer band his xP falls in (`dist.peer_band`); -1 if none."""
    out = np.full(len(xp), -1, dtype=int)
    for p, bands in boom_lines.items():
        m = pos == p
        if m.any() and bands:
            uppers = np.array([u for u, _line in bands], dtype=float)
            out[m] = np.minimum(np.searchsorted(uppers, xp[m], side="left"), len(bands) - 1)
    return out


def _ls(x: np.ndarray, y: np.ndarray, fallback: float) -> list:
    """[a, b] of y ~ a + b x; the fallback mean, flat, when there is too little to fit."""
    if len(y) < MIN_CELL or np.ptp(x) <= 0:
        return [float(y.mean()) if len(y) else fallback, 0.0]
    b, a = np.polyfit(x, y, 1)
    return [float(a), float(b)]


def _fitted(lines: list, x: np.ndarray, band: np.ndarray) -> np.ndarray:
    ab = np.array(lines, dtype=float)[band]
    return ab[:, 0] + ab[:, 1] * x


def fit_label_ref(p_boom: np.ndarray, p_bust: np.ndarray, xp: np.ndarray, pos: np.ndarray,
                  band: np.ndarray, n_bands: dict, positions: Sequence[str] = LABEL_POSITIONS,
                  share: float = LABEL_SHARE) -> dict:
    """The label reference from reference rows' own predicted chances (no outcomes)."""
    ref = {}
    for p in positions:
        m = (pos == p) & (band >= 0)
        if not m.any():
            continue
        x, b = xp[m], band[m]
        entry: dict = {}
        rel = {}
        for k, v in (("boom", p_boom[m]), ("bust", p_bust[m])):
            entry[k] = [_ls(x[b == j], v[b == j], float(v.mean())) for j in range(n_bands[p])]
            rel[k] = v - _fitted(entry[k], x, b)
        entry["cut_ceiling"] = float(np.quantile(rel["boom"], 1.0 - share))
        entry["cut_steady"] = float(np.quantile(rel["bust"], share))
        ref[p] = entry
    return ref


def apply_labels(ref: dict, p_boom: np.ndarray, p_bust: np.ndarray, xp: np.ndarray,
                 pos: np.ndarray, band: np.ndarray) -> dict:
    """{"ceiling", "steady"}: boolean per row, as `dist.labels` gives them one at a time."""
    out = {"ceiling": np.zeros(len(xp), bool), "steady": np.zeros(len(xp), bool)}
    for p, entry in ref.items():
        m = (pos == p) & (band >= 0)
        if not m.any():
            continue
        x, b = xp[m], band[m]
        out["ceiling"][m] = p_boom[m] - _fitted(entry["boom"], x, b) >= entry["cut_ceiling"]
        out["steady"][m] = p_bust[m] - _fitted(entry["bust"], x, b) <= entry["cut_steady"]
    return out


def cell_residuals(y: np.ndarray, xp: np.ndarray, pos: np.ndarray, band: np.ndarray,
                   season: np.ndarray) -> np.ndarray:
    """y minus its least-squares line on xP within each season, position and peer band."""
    out = np.zeros(len(y))
    for key in {(s, p, b) for s, p, b in zip(season, pos, band, strict=True)}:
        m = (season == key[0]) & (pos == key[1]) & (band == key[2])
        a, b = _ls(xp[m], y[m], float(y[m].mean()))
        out[m] = y[m] - (a + b * xp[m])
    return out


def lift_ci(resid: np.ndarray, flag: np.ndarray, blocks: np.ndarray) -> list:
    """[point, low, high]: mean residual over flagged rows minus over the rest, whole-block bootstrap."""
    f = flag.astype(float)
    _n, (s1, s2, s3, s4) = _block_sums(blocks, resid * f, f, resid * (1 - f), 1 - f)
    point = s1.sum() / s2.sum() - s3.sum() / s4.sum()
    w = _resample_counts(len(s1))
    boots = (w @ s1) / np.maximum(w @ s2, 1e-12) - (w @ s3) / np.maximum(w @ s4, 1e-12)
    return [float(point), float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]


LABEL_EVENT = {"ceiling": ("boom", +1), "steady": ("bust", -1)}


def labels_test(pred: dict, ev: dict, flags: dict, xp: np.ndarray, pos: np.ndarray,
                band: np.ndarray, season: np.ndarray, blocks: np.ndarray,
                positions: Sequence[str] = LABEL_POSITIONS) -> dict:
    """LIFT for each label in `flags`, over rows of `positions` (with a peer band)."""
    m = np.isin(pos, list(positions)) & (band >= 0)
    out = {}
    for name, flag in flags.items():
        k, side = LABEL_EVENT[name]
        if not m.any() or flag[m].all() or not flag[m].any():
            out[name] = {"n": int(m.sum()), "share": float(flag[m].mean()) if m.any() else 0.0,
                         "lift": None, "predicted": None, "pass": False}
            continue
        args = (xp[m], pos[m], band[m], season[m])
        lift = lift_ci(cell_residuals(ev[k][m], *args), flag[m], blocks[m])
        own = lift_ci(cell_residuals(pred[k][m], *args), flag[m], blocks[m])
        ok = lift[1] > 0 if side > 0 else lift[2] < 0
        out[name] = {"n": int(m.sum()), "share": float(flag[m].mean()), "lift": lift,
                     "predicted": own, "pass": bool(ok)}
    return out


def third_development(per_season: dict, pooled_range: dict, pooled_labels: dict) -> dict:
    """The development decision. `per_season` {season: {window: {"range", "labels"}}};
    `pooled_range` a `range_test`; `pooled_labels` {position: `labels_test` on that position}."""
    cells = [w for s in per_season.values() for w in s.values()]
    rng = [p for p in POSITIONS
           if pooled_range["pass"].get(p) and all(w["range"]["pass"].get(p) for w in cells)]
    out = {"range": rng}
    for name in LABEL_EVENT:
        every = bool(cells) and all(w["labels"][name]["pass"] for w in cells)
        out[name] = [p for p in LABEL_POSITIONS if every and pooled_labels[p][name]["pass"]]
    out["any"] = bool(out["range"] or out["ceiling"] or out["steady"])
    return out


def third_verdict(dev: dict, range_res: dict, label_res: dict) -> dict:
    """The confirmation. `label_res` {label: `labels_test` over that label's positions}."""
    ship = {"range": [p for p in dev["range"] if range_res["pass"].get(p)]}
    for name in LABEL_EVENT:
        ok = bool(dev[name]) and label_res.get(name, {}).get(name, {}).get("pass", False)
        ship[name] = list(dev[name]) if ok else []
    ship["any"] = bool(ship["range"] or ship["ceiling"] or ship["steady"])
    return ship
