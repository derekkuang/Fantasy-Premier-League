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
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence

import numpy as np

from ..models import distribution as dist

DEV_SEASONS = ("2023-24", "2024-25", "2025-26")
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


# ------------------------------------------------------------------------------- fitted pieces
def fit_bonus_table(rows: Iterable[dict], prior_weight: float = 5.0) -> dict:
    """{bonus_key: [P(0), P(1), P(2), P(3)]} from per-fixture rows with minutes > 0.

    A cell is shrunk towards its position-and-case cell with the same returns but no clean
    sheet split by `prior_weight` pseudo-rows, so a thin cell (a keeper's two goals) borrows
    from a fatter one rather than reading noise.
    """
    counts: dict = defaultdict(lambda: np.zeros(4))
    for r in rows:
        pos, mins = r["position"], r["minutes"]
        if pos not in POSITIONS or mins <= 0:
            continue
        full = int(mins >= 60)
        cs = int(r.get("clean_sheets", 0) > 0) if full else 0
        key = dist.bonus_key(pos, full, r["goals_scored"], r["assists"], cs)
        counts[key][min(max(int(r["bonus"]), 0), 3)] += 1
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
                        table[dist.bonus_key(pos, full, g, a, cs)] = [round(float(v), 6) for v in c / c.sum()]
    return table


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
