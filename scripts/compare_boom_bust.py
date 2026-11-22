#!/usr/bin/env python3
"""Boom, bust and score range: the method and the rule are in `fpledge/eval/boom_bust.py`.

Usage: python scripts/compare_boom_bust.py              development (2023-24 to 2025-26)
       python scripts/compare_boom_bust.py --held-out   2022-23 with the saved fit; once only

Offline apart from public data fetches. Changes nothing in production: the site reads none of
this until the distribution is wired in by hand (docs/BOOM_BUST.md, Phase 2).
"""

from __future__ import annotations

import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import compare_player_rates as cpr

from fpledge import config
from fpledge.eval import boom_bust as bb
from fpledge.eval import cards_assists as ca
from fpledge.eval import player_rates as pr
from fpledge.eval.fpl_backtest import validate_xp
from fpledge.models import distribution as dist
from fpledge.models import starts

DEV = cpr.DEV
HELD_OUT = ("2022-23", "2021-22", "2223")
DEV_OUT = config.DATA_DIR / "eval" / "boom_bust_dev.json"
HELD_OUT_OUT = config.DATA_DIR / "eval" / "boom_bust_held_out.json"
RAW_KEYS = ("position", "minutes", "goals_scored", "assists", "clean_sheets", "bonus",
            "penalties_saved")


def _harness(spec: tuple[str, str, str]) -> tuple[str, list, list]:
    """One season under production settings: per player-gameweek, the fixtures' inputs."""
    data = cpr.load_season(*spec)
    inputs: dict = {}

    def sink(gw, el, _row, ctx, extra):
        inputs.setdefault((gw, el), []).append(dist.DistInputs.from_context(ctx, **extra))

    _m, records = validate_xp(
        data["rows"], data["fixtures"], data["teams"], burn_in=pr.BURN_IN,
        minutes_mode="starts", start_model=starts.load(),
        fixture_lambdas=data["lambdas"], prior_rates=data["priors"]["position"], prior_k=3,
        saves_per_goal=config.SAVES_PER_EXPECTED_GOAL, dc_mode="by_case", dc_size=config.DC_NB_SIZE,
        card_k=float("inf"), card_prior=ca.card_prior(data["previous"]),
        assist_scale=config.ASSIST_SCALE, context_sink=sink, return_records=True)
    rows = []
    for gw, el, xp, _fpl, actual, pos, minutes in records:
        inp = inputs.get((gw, el))
        if inp:
            rows.append({"season": data["season"], "gw": gw, "el": el, "pos": pos, "xp": xp,
                         "actual": actual, "minutes": minutes,
                         "p_play": max(i.p_play for i in inp), "inputs": inp})
    raw = [{k: r.get(k, 0) for k in RAW_KEYS} for r in data["rows"]]
    return data["season"], rows, raw


def _pmfs(job: tuple[list, dict]) -> np.ndarray:
    rows, params_json = job
    params = dist.DistParams.from_json(params_json)
    return np.array([dist.gameweek_pmf(r["inputs"], params) for r in rows], dtype=np.float64)


def _arrays(rows: list) -> dict:
    return {k: np.array([r[k] for r in rows]) for k in ("season", "gw", "pos", "xp", "actual",
                                                         "minutes", "p_play")} | {
        "no_play": np.array([dist.no_play_probability(r["inputs"]) for r in rows])}


def _lines(params: dist.DistParams, a: dict) -> np.ndarray:
    return np.array([dist.boom_line(p, x, params) for p, x in zip(a["pos"], a["xp"], strict=True)])


def _plays_cdfs(pmf: np.ndarray, no_play: np.ndarray) -> np.ndarray:
    out = np.zeros_like(pmf)
    for i in range(len(pmf)):
        c = dist.plays_cdf(pmf[i], no_play[i])
        out[i] = c if c is not None else 1.0
    return out


def _apply_maps(pmf: np.ndarray, a: dict, maps: dict) -> np.ndarray:
    out = pmf.copy()
    for i in range(len(pmf)):
        m = maps.get(a["pos"][i])
        if m is not None:
            out[i] = dist.recalibrate(pmf[i], a["no_play"][i], m)
    return out


def _report(r: dict, label: str) -> None:
    print(f"\n{label}: {r['n']} starter-gameweeks")
    for k, v in r["rates"].items():
        f = r["fifths"][k]
        print(f"  {k:<4} predicted {v['predicted']:.3f} actual {v['actual']:.3f}  "
              f"[{'pass' if v['pass'] else 'FAIL'}]   fifths max gap {f['max_gap']:.3f} "
              f"[{'pass' if f['pass'] else 'FAIL'}]  "
              + " ".join(f"{p:.3f}/{e:.3f}" for p, e in f["groups"]))
    s = r["boom_skill"]
    print(f"  boom skill vs flat {s['skill']:+.4f} [{s['ci'][0]:+.4f}, {s['ci'][1]:+.4f}]  "
          f"[{'pass' if s['pass'] else 'FAIL'}]")
    for k, v in r["vs_xp_alone"].items():
        print(f"  {k:<4} vs xP alone {v['diff']:+.5f} [{v['ci'][0]:+.5f}, {v['ci'][1]:+.5f}]  "
              f"[{'pass' if v['pass'] else 'FAIL'}]")
    print("  PIT deciles " + " ".join(f"{d:.3f}" for d in r["pit"]["deciles"])
          + f"  [{'pass' if r['pit']['pass'] else 'FAIL'}]")
    print("  checks: " + ", ".join(f"{k} {'pass' if v else 'FAIL'}" for k, v in r["pass"].items()))


def _diagnostics(pmf: np.ndarray, a: dict) -> dict:
    """Reported, deciding nothing."""
    st = a["p_play"] >= bb.STARTER
    means = pmf @ (np.arange(dist.SIZE) - dist.OFFSET)
    out = {"mean_vs_xp": {}, "plays": {}}
    for p in bb.POSITIONS:
        m = st & (a["pos"] == p)
        if m.any():
            out["mean_vs_xp"][p] = {"dist": float(means[m].mean()), "xp": float(a["xp"][m].mean()),
                                    "actual": float(a["actual"][m].mean())}
            out["plays"][p] = {"predicted": float(1 - a["no_play"][m].mean()),
                               "actual": float((a["minutes"][m] > 0).mean())}
    return out


def development() -> None:
    with ProcessPoolExecutor(max_workers=3) as pool:
        loaded = list(pool.map(_harness, DEV))
    rows = {s: r for s, r, _raw in loaded}
    raw = [x for _s, _r, rr in loaded for x in rr]
    arr = {s: _arrays(r) for s, r in rows.items()}
    seasons = [s for s, *_ in DEV]

    pl = arr[bb.PEER_LINE_SEASON]
    st = pl["p_play"] >= bb.STARTER
    base = dist.DistParams(
        bonus_table=bb.fit_bonus_table(raw), pen_save_per90=bb.pen_save_rate(raw),
        boom_lines=bb.fit_peer_lines(pl["xp"][st].astype(float), pl["pos"][st], pl["actual"][st]),
        trained_on=seasons)
    print(f"penalty saves per 90: {base.pen_save_per90:.4f}")
    print("peer lines (2025-26): " + "; ".join(
        f"{p} " + " ".join(f"<={u:.2f}:{v}+" for u, v in b) for p, b in base.boom_lines.items()))

    # every size for every season (C0 is size None)
    jobs, keys = [], []
    for s in seasons:
        for size in bb.SIZE_GRID:
            p = dist.DistParams(**{**base.to_json(), "rate_size": {q: size for q in bb.POSITIONS}
                                   if size is not None else {}})
            jobs.append((rows[s], p.to_json()))
            keys.append((s, size))
    with ProcessPoolExecutor(max_workers=6) as pool:
        pmfs = dict(zip(keys, pool.map(_pmfs, jobs), strict=True))

    starters = {s: arr[s]["p_play"] >= bb.STARTER for s in seasons}
    rps = {(s, size): bb.rps(np.cumsum(pmfs[(s, size)], axis=1), arr[s]["actual"])
           for s in seasons for size in bb.SIZE_GRID}

    loso: dict = {"C0": {}, "C1": {}, "C2": {}}
    chosen_sizes, chosen_maps = {}, {}
    for s in seasons:
        others = [o for o in seasons if o != s]
        a = arr[s]
        loso["C0"][s] = pmfs[(s, None)]
        # C1: size per position by lowest starter RPS on the other two seasons
        sizes = {}
        for p in bb.POSITIONS:
            def tot(size, p=p, others=others):
                return sum(rps[(o, size)][starters[o] & (arr[o]["pos"] == p)].sum() for o in others)
            sizes[p] = min(bb.SIZE_GRID, key=tot)
        chosen_sizes[s] = sizes
        c1 = np.empty_like(pmfs[(s, None)])
        for p in bb.POSITIONS:
            m = a["pos"] == p
            c1[m] = pmfs[(s, sizes[p])][m]
        loso["C1"][s] = c1
        # C2: map per position on the other two seasons' C0, rows where he played
        maps = {}
        for p in bb.POSITIONS:
            cdfs, acts = [], []
            for o in others:
                m = (arr[o]["pos"] == p) & (arr[o]["minutes"] > 0) & (arr[o]["no_play"] < 1.0)
                cdfs.append(_plays_cdfs(pmfs[(o, None)][m], arr[o]["no_play"][m]))
                acts.append(arr[o]["actual"][m])
            maps[p] = bb.fit_cdf_map(np.concatenate(cdfs), np.concatenate(acts))
        chosen_maps[s] = maps
        loso["C2"][s] = _apply_maps(pmfs[(s, None)], a, maps)

    scores: dict = {}
    for cand, by_s in loso.items():
        per = {s: float(bb.rps(np.cumsum(by_s[s], axis=1), arr[s]["actual"])[starters[s]].mean())
               for s in seasons}
        n = {s: int(starters[s].sum()) for s in seasons}
        scores[cand] = {"per_season": per,
                        "pooled": sum(per[s] * n[s] for s in seasons) / sum(n.values())}
    pooled = {c: v["pooled"] for c, v in scores.items()}
    chosen = bb.choose(pooled, pooled["C0"])
    print("\nrule 2: pooled starter RPS (leave one season out): "
          + ", ".join(f"{c} {v:.5f}" for c, v in pooled.items()) + f"  -> {chosen}")
    for c, v in scores.items():
        print(f"  {c}: " + "  ".join(f"{s} {x:.5f}" for s, x in v["per_season"].items()))
    print("  C1 sizes chosen per held-back season: " + "; ".join(
        f"{s}: {sz}" for s, sz in chosen_sizes.items()))

    # rule 3: the five checks on pooled development predictions of the chosen candidate
    cat = {k: np.concatenate([arr[s][k][starters[s]] for s in seasons])
           for k in ("season", "gw", "pos", "xp", "actual")}
    pmf_st = np.concatenate([loso[chosen][s][starters[s]] for s in seasons])
    lines = np.array([dist.boom_line(p, x, base) for p, x in zip(cat["pos"], cat["xp"], strict=True)])
    res = bb.checks(pmf_st, cat["actual"], cat["xp"].astype(float), cat["pos"], cat["gw"],
                    cat["season"], lines)
    _report(res, f"rule 3: {chosen}, pooled development (leave one season out)")
    proceed = res["all_pass"]
    for s in seasons:
        m = starters[s]
        r_s = bb.checks(loso[chosen][s][m], arr[s]["actual"][m], arr[s]["xp"][m].astype(float),
                        arr[s]["pos"][m], arr[s]["gw"][m], arr[s]["season"][m], _lines(base, arr[s])[m])
        print(f"  {s} alone (reported, deciding nothing): "
              + ", ".join(f"{k} {v['predicted']:.3f}/{v['actual']:.3f}" for k, v in r_s["rates"].items())
              + "  " + ", ".join(f"{k} {'pass' if v else 'FAIL'}" for k, v in r_s["pass"].items()))
    diag = {s: _diagnostics(loso[chosen][s], arr[s]) for s in seasons}
    for s, d in diag.items():
        print(f"  {s} mean dist/xP/actual by position: " + "  ".join(
            f"{p} {v['dist']:.2f}/{v['xp']:.2f}/{v['actual']:.2f}" for p, v in d["mean_vs_xp"].items())
            + "   plays pred/actual: " + " ".join(
            f"{p} {v['predicted']:.2f}/{v['actual']:.2f}" for p, v in d["plays"].items()))
    print(f"\nproceed: {proceed}")

    out = {"chosen": chosen, "scores": scores, "checks": res, "proceed": proceed,
           "loso_sizes": chosen_sizes, "diagnostics": diag,
           "pen_save_per90": base.pen_save_per90, "boom_lines": base.boom_lines}
    if proceed:
        final = dist.DistParams(**{**base.to_json(), "candidate": chosen})
        if chosen == "C1":
            final.rate_size = {p: min(bb.SIZE_GRID, key=lambda size, p=p: sum(
                rps[(s, size)][starters[s] & (arr[s]["pos"] == p)].sum() for s in seasons))
                for p in bb.POSITIONS}
            final.rate_size = {p: v for p, v in final.rate_size.items() if v is not None}
        if chosen == "C2":
            for p in bb.POSITIONS:
                cdfs, acts = [], []
                for s in seasons:
                    m = (arr[s]["pos"] == p) & (arr[s]["minutes"] > 0) & (arr[s]["no_play"] < 1.0)
                    cdfs.append(_plays_cdfs(pmfs[(s, None)][m], arr[s]["no_play"][m]))
                    acts.append(arr[s]["actual"][m])
                final.cdf_map[p] = bb.fit_cdf_map(np.concatenate(cdfs), np.concatenate(acts))
        dist.PARAMS_PATH.write_text(json.dumps(final.to_json(), indent=1) + "\n")
        print(f"rule 4: refit {chosen} on {seasons}, wrote {dist.PARAMS_PATH}")
    DEV_OUT.parent.mkdir(parents=True, exist_ok=True)
    DEV_OUT.write_text(json.dumps(out, indent=2, default=str))
    print(f"wrote {DEV_OUT}")


def held_out() -> None:
    if HELD_OUT_OUT.exists():
        raise SystemExit(f"{HELD_OUT_OUT} exists, so this test has been run. See the rule in "
                         "fpledge/eval/boom_bust.py: a rerun needs a new rule.")
    if not DEV_OUT.exists() or not json.loads(DEV_OUT.read_text())["proceed"]:
        raise SystemExit("development did not pass (or has not run). Nothing displays.")
    params = dist.load()
    season, rows, _raw = _harness(HELD_OUT)
    a = _arrays(rows)
    pmf = _pmfs((rows, params.to_json()))
    st = a["p_play"] >= bb.STARTER
    res = bb.checks(pmf[st], a["actual"][st], a["xp"][st].astype(float), a["pos"][st], a["gw"][st],
                    a["season"][st], _lines(params, a)[st])
    _report(res, f"held out {season}, {params.candidate} fit on {params.trained_on}")
    verdict = "SHIP" if res["all_pass"] else "DO NOT SHIP"
    diag = _diagnostics(pmf, a)
    print("  mean dist/xP/actual by position: " + "  ".join(
        f"{p} {v['dist']:.2f}/{v['xp']:.2f}/{v['actual']:.2f}" for p, v in diag["mean_vs_xp"].items()))
    HELD_OUT_OUT.write_text(json.dumps({"checks": res, "candidate": params.candidate,
                                        "trained_on": params.trained_on, "diagnostics": diag,
                                        "verdict": verdict}, indent=2, default=str))
    print(f"\nVERDICT: {verdict}\nwrote {HELD_OUT_OUT}")


if __name__ == "__main__":
    if "--held-out" in sys.argv[1:]:
        held_out()
    else:
        development()
