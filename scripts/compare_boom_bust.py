#!/usr/bin/env python3
"""Boom, bust and score range: the method and the rule are in `fpledge/eval/boom_bust.py`.

Usage: python scripts/compare_boom_bust.py              first rule: development (spent)
       python scripts/compare_boom_bust.py --held-out   first rule: 2022-23, once (spent)
       python scripts/compare_boom_bust.py --v2         second rule: development, 2023-24 to 2025-26
       python scripts/compare_boom_bust.py --confirm    second rule: 2026-27 with the saved fit; once only
       python scripts/compare_boom_bust.py --v3         third rule: development, 2023-24 to 2025-26
       python scripts/compare_boom_bust.py --confirm3   third rule: 2026-27 GW2-18, once, after GW18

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
from fpledge.models.xpoints import full_game_minutes

DEV = cpr.DEV
HELD_OUT = ("2022-23", "2021-22", "2223")
DEV_OUT = config.DATA_DIR / "eval" / "boom_bust_dev.json"
HELD_OUT_OUT = config.DATA_DIR / "eval" / "boom_bust_held_out.json"
V2_DEV_OUT = config.DATA_DIR / "eval" / "boom_bust_v2_dev.json"
V2_CONFIRM_OUT = config.DATA_DIR / "eval" / "boom_bust_v2_confirm.json"
V3_DEV_OUT = config.DATA_DIR / "eval" / "boom_bust_v3_dev.json"
V3_CONFIRM_OUT = config.DATA_DIR / "eval" / "boom_bust_v3_confirm.json"
RAW_KEYS = ("position", "minutes", "goals_scored", "assists", "clean_sheets", "bonus",
            "penalties_saved", "saves", "dc")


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





# ================================================================================ second rule
def _harness2(spec, save_points_mode: str = "linear") -> tuple[str, list, list, list]:
    """The second rule's harness: the first's, with `inseason_prior` where the prior season
    lacks a stat (2025-26's defensive contribution). `spec` "this" is 2026-27 from our landed
    results. Also returns per-fixture rows for the bonus table and for the goal-assist link."""
    data = cpr.load_this_season() if spec == "this" else cpr.load_season(*spec)
    season = data["season"]
    inputs: dict = {}
    links: list = []

    def sink(gw, el, row, ctx, extra):
        inp = dist.DistInputs.from_context(ctx, **extra)
        inputs.setdefault((gw, el), []).append(inp)
        p_play, p_60 = min(max(inp.p_play, 0.0), 1.0), min(max(inp.p_60, 0.0), inp.p_play)
        m_full = full_game_minutes(p_play, p_60, inp.x_minutes, config.SUB_APPEARANCE_MINUTES)
        denom = p_60 * m_full + (p_play - p_60) * config.SUB_APPEARANCE_MINUTES
        if denom > 0 and row["minutes"] >= 60 and row["position"] != "GK":
            share = m_full / denom
            links.append((inp.x_goals * share, inp.x_assists * share,
                          row.get("goals_scored", 0), row.get("assists", 0)))

    _m, records = validate_xp(
        data["rows"], data["fixtures"], data["teams"], burn_in=pr.BURN_IN,
        minutes_mode="starts", start_model=starts.load(),
        fixture_lambdas=data["lambdas"], prior_rates=data["priors"]["position"], prior_k=3,
        saves_per_goal=config.SAVES_PER_EXPECTED_GOAL, dc_mode="by_case", dc_size=config.DC_NB_SIZE,
        card_k=float("inf"), card_prior=ca.card_prior(data["previous"]),
        assist_scale=config.ASSIST_SCALE, context_sink=sink, return_records=True,
        inseason_prior=bb.INSEASON_PRIOR.get(season, ()), save_points_mode=save_points_mode)
    rows = []
    for gw, el, xp, _fpl, actual, pos, minutes in records:
        inp = inputs.get((gw, el))
        if inp:
            rows.append({"season": season, "gw": gw, "el": el, "pos": pos, "xp": xp,
                         "actual": actual, "minutes": minutes,
                         "p_play": max(i.p_play for i in inp), "inputs": inp})
    raw = [{**{k: r.get(k, 0) for k in RAW_KEYS}, "season": season} for r in data["rows"]]
    return season, rows, raw, links


def _fit(kind: str, raw: list, links: list, lines: dict, trained_on: list) -> dist.DistParams:
    """One candidate's fitted pieces on these rows."""
    p = dist.DistParams(bonus_table=bb.fit_bonus_table(raw, extra=kind != "B0"),
                        pen_save_per90=bb.pen_save_rate(raw), boom_lines=lines,
                        bonus_extra=kind != "B0", candidate=kind, trained_on=trained_on)
    if kind == "B2":
        arr = np.array(links, dtype=float)
        p.ga_link = bb.fit_ga_link(arr[:, 0], arr[:, 1], arr[:, 2], arr[:, 3])
    return p


def _starters(a: dict, pmf: np.ndarray, params: dist.DistParams) -> tuple:
    st = a["p_play"] >= bb.STARTER
    return (pmf[st], a["actual"][st], a["xp"][st].astype(float), a["pos"][st], a["gw"][st],
            a["season"][st], _lines(params, a)[st])


def _say(label: str, r: dict) -> None:
    rr = r["rates"]["all"]
    print(f"  {label}: n={r['n']}  boom gap {rr['boom']['gap'][0]:+.3f} "
          f"[{rr['boom']['gap'][1]:+.3f},{rr['boom']['gap'][2]:+.3f}]  bust gap "
          f"{rr['bust']['gap'][0]:+.3f} [{rr['bust']['gap'][1]:+.3f},{rr['bust']['gap'][2]:+.3f}]  "
          f"ten ratio {rr['ten']['ratio'][0]:.2f} [{rr['ten']['ratio'][1]:.2f},{rr['ten']['ratio'][2]:.2f}]")
    pos_bits = []
    for p in bb.POSITIONS:
        if p in r["rates"]:
            t = r["rates"][p]["ten"]["ratio"]
            pos_bits.append(f"{p} ten {t[0]:.2f} [{t[1]:.2f},{t[2]:.2f}]"
                            + ("" if all(c["pass"] for c in r["rates"][p].values()) else " FAIL"))
    print("     by position: " + "  ".join(pos_bits))
    print("     " + ", ".join(f"{k} {'pass' if v else 'FAIL'}" for k, v in r["pass"].items()))


def development_v2() -> None:
    with ProcessPoolExecutor(max_workers=3) as pool:
        loaded = list(pool.map(_harness2, DEV))
    seasons = [s for s, *_ in loaded]
    rows = {s: r for s, r, _raw, _l in loaded}
    raw = {s: rr for s, _r, rr, _l in loaded}
    links = {s: lk for s, _r, _rr, lk in loaded}
    arr = {s: _arrays(r) for s, r in rows.items()}

    pl = arr[bb.PEER_LINE_SEASON]
    st = pl["p_play"] >= bb.STARTER
    lines = bb.fit_peer_lines(pl["xp"][st].astype(float), pl["pos"][st], pl["actual"][st])
    print("peer lines (2025-26, second-rule harness): " + "; ".join(
        f"{p} " + " ".join(f"<={u:.2f}:{v}+" for u, v in b) for p, b in lines.items()))

    cands = ("B0", "B1", "B2")
    fits, jobs, keys = {}, [], []
    for s in seasons:
        others = [o for o in seasons if o != s]
        r_tr = [x for o in others for x in raw[o]]
        l_tr = [x for o in others for x in links[o]]
        for c in cands:
            fits[(s, c)] = _fit(c, r_tr, l_tr, lines, others)
            jobs.append((rows[s], fits[(s, c)].to_json()))
            keys.append((s, c))
    for s in seasons:
        print(f"  held back {s}: B2 link fitted on the other two = {fits[(s, 'B2')].ga_link}")
    with ProcessPoolExecutor(max_workers=6) as pool:
        pmfs = dict(zip(keys, pool.map(_pmfs, jobs), strict=True))

    report: dict = {}
    passes, rps_pooled = {}, {}
    for c in cands:
        print(f"\n=== {c}")
        per: dict = {}
        ok = True
        tot_rps = n_rps = 0.0
        pooled_parts = []
        for s in seasons:
            pmf_s, act, xp, pos, gw, season, ln = _starters(arr[s], pmfs[(s, c)], fits[(s, c)])
            pooled_parts.append((pmf_s, act, xp, pos, gw, season, ln))
            w = bb.window_rates(pmf_s, act, pos, gw, season, ln)
            f = bb.full_tests(pmf_s, act, xp, pos, gw, season, ln)
            r = bb.rps(np.cumsum(pmf_s, axis=1), act)
            tot_rps += float(r.sum())
            n_rps += len(r)
            per[s] = {"windows": w, "full": f, "rps": float(r.mean())}
            ok &= w["pass"] and f["all_pass"]
            _say(f"{s} full season", f)
            print("     windows: " + "  ".join(
                f"{name} {'pass' if v['pass'] else 'FAIL'}" for name, v in w.items() if name != "pass"))
        cat = [np.concatenate([p[i] for p in pooled_parts]) for i in range(7)]
        v1 = bb.checks(*cat)
        pr_ = bb.rates_test(bb.event_probs(cat[0], cat[6]), bb.events(cat[1], cat[6]), cat[3],
                            np.array([f"{s}:{g}" for s, g in zip(cat[5], cat[4], strict=True)]))
        ok &= v1["all_pass"] and pr_["pass"]
        rps_pooled[c] = tot_rps / n_rps
        passes[c] = bool(ok)
        print("  pooled: first-rule checks " + ", ".join(
            f"{k} {'pass' if v else 'FAIL'}" for k, v in v1["pass"].items())
              + f"; rates by position {'pass' if pr_['pass'] else 'FAIL'}"
              + "  (" + "  ".join(f"{p} ten {pr_[p]['ten']['ratio'][0]:.2f}" for p in bb.POSITIONS) + ")")
        print(f"  pooled starter RPS {rps_pooled[c]:.5f}   BAR: {'PASS' if ok else 'FAIL'}")
        report[c] = {"per_season": per, "pooled_first_rule": v1, "pooled_rates": pr_,
                     "rps": rps_pooled[c], "pass": passes[c]}

    chosen = bb.choose_first_passing(passes, rps_pooled)
    print(f"\nrule 2: chosen {chosen}")
    out = {"chosen": chosen, "passes": passes, "rps": rps_pooled, "report": report,
           "links": {s: fits[(s, "B2")].ga_link for s in seasons}, "boom_lines": lines}
    if chosen:
        final = _fit(chosen, [x for s in seasons for x in raw[s]],
                     [x for s in seasons for x in links[s]], lines, seasons)
        dist.PARAMS_PATH.write_text(json.dumps(final.to_json(), indent=1) + "\n")
        print(f"rule 3: refit {chosen} on {seasons} (link {final.ga_link}), wrote {dist.PARAMS_PATH}")
    V2_DEV_OUT.parent.mkdir(parents=True, exist_ok=True)
    V2_DEV_OUT.write_text(json.dumps(out, indent=2, default=str))
    print(f"wrote {V2_DEV_OUT}")


def confirm_v2() -> None:
    if V2_CONFIRM_OUT.exists():
        raise SystemExit(f"{V2_CONFIRM_OUT} exists, so this test has been run. See the second rule in "
                         "fpledge/eval/boom_bust.py: a rerun needs a new rule.")
    if not V2_DEV_OUT.exists() or not json.loads(V2_DEV_OUT.read_text())["chosen"]:
        raise SystemExit("second-rule development did not pass (or has not run). Nothing displays.")
    params = dist.load()
    season, rows, _raw, _l = _harness2("this")
    if season != bb.CONFIRM_SEASON:
        raise SystemExit(f"expected {bb.CONFIRM_SEASON}, loaded {season}")
    a = _arrays(rows)
    pmf = _pmfs((rows, params.to_json()))
    pmf_s, act, xp, pos, gw, ssn, ln = _starters(a, pmf, params)
    res = bb.full_tests(pmf_s, act, xp, pos, gw, ssn, ln)
    gws = sorted({int(g) for g in gw})
    print(f"confirmation {season} GW{gws[0]}-{gws[-1]}, {params.candidate} fit on {params.trained_on}")
    _say("2026-27", res)
    verdict = "SHIP" if res["all_pass"] else "DO NOT SHIP"
    diag = _diagnostics(pmf, a)
    print("  mean dist/xP/actual by position: " + "  ".join(
        f"{p} {v['dist']:.2f}/{v['xp']:.2f}/{v['actual']:.2f}" for p, v in diag["mean_vs_xp"].items()))
    V2_CONFIRM_OUT.write_text(json.dumps({"tests": res, "candidate": params.candidate,
                                          "trained_on": params.trained_on, "gameweeks": gws,
                                          "diagnostics": diag, "verdict": verdict},
                                         indent=2, default=str))
    print(f"\nVERDICT: {verdict}\nwrote {V2_CONFIRM_OUT}")


def _harness3(spec) -> tuple[str, list, list, list]:
    """The third rule's harness: the second's, with keeper save points rounded per match (E5)."""
    return _harness2(spec, save_points_mode=bb.SAVE_POINTS3)


def _third_rows(a: dict, pmf: np.ndarray, params: dist.DistParams) -> dict:
    """Starters with everything the third rule's tests need."""
    pmf_s, act, xp, pos, gw, season, ln = _starters(a, pmf, params)
    return {"pmf": pmf_s, "actual": act, "xp": xp, "pos": pos, "gw": gw, "season": season,
            "pred": bb.event_probs(pmf_s, ln), "ev": bb.events(act, ln),
            "band": bb.peer_bands(xp, pos, params.boom_lines),
            "blocks": np.array([f"{s}:{g}" for s, g in zip(season, gw, strict=True)])}


def _sub(t: dict, m: np.ndarray) -> dict:
    out = {}
    for k, v in t.items():
        out[k] = {kk: vv[m] for kk, vv in v.items()} if isinstance(v, dict) else v[m]
    return out


def _cat(parts: list[dict]) -> dict:
    out = {}
    for k, v in parts[0].items():
        out[k] = ({kk: np.concatenate([p[k][kk] for p in parts]) for kk in v} if isinstance(v, dict)
                  else np.concatenate([p[k] for p in parts]))
    return out


def _ref(params: dist.DistParams, t: dict) -> dict:
    n_bands = {p: len(b) for p, b in params.boom_lines.items()}
    return bb.fit_label_ref(t["pred"]["boom"], t["pred"]["bust"], t["xp"].astype(float), t["pos"],
                            t["band"], n_bands)


def _range_tests(t: dict) -> dict:
    return bb.range_test(t["pmf"], t["actual"], t["pos"], t["blocks"])


def _labels_tests(t: dict, positions=bb.LABEL_POSITIONS) -> dict:
    return bb.labels_test(t["pred"], t["ev"], {"ceiling": t["ceiling"], "steady": t["steady"]},
                          t["xp"].astype(float), t["pos"], t["band"], t["season"], t["blocks"],
                          positions)


def _say3(label: str, rng: dict, lab: dict) -> None:
    bits = []
    for p in bb.POSITIONS:
        if p in rng:
            k, worst = max(rng[p].items(), key=lambda kv: abs(kv[1]["gap"][0]))
            bits.append(f"{p} {'ok' if rng['pass'][p] else 'FAIL'} (worst {k} {worst['gap'][0]:+.3f} "
                        f"[{worst['gap'][1]:+.3f},{worst['gap'][2]:+.3f}])")
    print(f"  {label}: range " + "  ".join(bits))
    for name, r in lab.items():
        if r["lift"] is None:
            print(f"     {name}: cannot be computed (share {r['share']:.2f})")
            continue
        print(f"     {name}: lift {r['lift'][0]:+.4f} [{r['lift'][1]:+.4f},{r['lift'][2]:+.4f}]  "
              f"model's own {r['predicted'][0]:+.4f}  labelled {r['share']:.2f} of {r['n']}  "
              f"{'pass' if r['pass'] else 'FAIL'}")


def development_v3() -> None:
    with ProcessPoolExecutor(max_workers=3) as pool:
        loaded = list(pool.map(_harness3, DEV))
    seasons = [s for s, *_ in loaded]
    rows = {s: r for s, r, _raw, _l in loaded}
    raw = {s: rr for s, _r, rr, _l in loaded}
    links = {s: lk for s, _r, _rr, lk in loaded}
    arr = {s: _arrays(r) for s, r in rows.items()}

    pl = arr[bb.PEER_LINE_SEASON]
    st = pl["p_play"] >= bb.STARTER
    lines = bb.fit_peer_lines(pl["xp"][st].astype(float), pl["pos"][st], pl["actual"][st])
    print("peer lines (2025-26, third-rule harness): " + "; ".join(
        f"{p} " + " ".join(f"<={u:.2f}:{v}+" for u, v in b) for p, b in lines.items()))

    fits = {s: _fit("B1", [x for o in seasons if o != s for x in raw[o]],
                    [x for o in seasons if o != s for x in links[o]], lines,
                    [o for o in seasons if o != s]) for s in seasons}
    keys = [(f, s) for f in seasons for s in seasons]          # (fold, season scored)
    with ProcessPoolExecutor(max_workers=6) as pool:
        pmfs = dict(zip(keys, pool.map(_pmfs, [(rows[s], fits[f].to_json()) for f, s in keys]),
                        strict=True))

    per_season, parts = {}, []
    for s in seasons:
        ref = _ref(fits[s], _cat([_third_rows(arr[o], pmfs[(s, o)], fits[s])
                                  for o in seasons if o != s]))
        t = _third_rows(arr[s], pmfs[(s, s)], fits[s])
        flags = bb.apply_labels(ref, t["pred"]["boom"], t["pred"]["bust"], t["xp"].astype(float),
                                t["pos"], t["band"])
        t["ceiling"], t["steady"] = flags["ceiling"], flags["steady"]
        parts.append(t)
        per_season[s] = {}
        for name, lo, hi in bb.WINDOWS3:
            tw = _sub(t, (t["gw"] >= lo) & (t["gw"] <= hi))
            per_season[s][name] = {"range": _range_tests(tw), "labels": _labels_tests(tw)}
            _say3(f"{s} {name}", per_season[s][name]["range"], per_season[s][name]["labels"])

    pooled = _cat(parts)
    pooled_range = _range_tests(pooled)
    pooled_labels = {p: _labels_tests(pooled, (p,)) for p in bb.LABEL_POSITIONS}
    _say3("pooled", pooled_range, _labels_tests(pooled))
    for p, r in pooled_labels.items():
        _say3(f"pooled {p}", {"pass": {}}, r)
    decision = bb.third_development(per_season, pooled_range, pooled_labels)
    print(f"\ndevelopment decision: range {decision['range']}  high ceiling {decision['ceiling']}  "
          f"steady {decision['steady']}")

    out = {"decision": decision, "per_season": per_season, "pooled_range": pooled_range,
           "pooled_labels": pooled_labels, "boom_lines": lines}
    if decision["any"]:
        final = _fit("B1", [x for s in seasons for x in raw[s]],
                     [x for s in seasons for x in links[s]], lines, seasons)
        with ProcessPoolExecutor(max_workers=3) as pool:
            fin = list(pool.map(_pmfs, [(rows[s], final.to_json()) for s in seasons]))
        final.label_ref = _ref(final, _cat([_third_rows(arr[s], p, final)
                                             for s, p in zip(seasons, fin, strict=True)]))
        final.candidate = "B1"
        dist.PARAMS_PATH.write_text(json.dumps(final.to_json(), indent=1) + "\n")
        print(f"refit B1 on {seasons} with the label reference, wrote {dist.PARAMS_PATH}")
    else:
        print("nothing passed: nothing displays, boom/bust closes.")
    V3_DEV_OUT.parent.mkdir(parents=True, exist_ok=True)
    V3_DEV_OUT.write_text(json.dumps(out, indent=2, default=str))
    print(f"wrote {V3_DEV_OUT}")


def confirm_v3() -> None:
    if V3_CONFIRM_OUT.exists():
        raise SystemExit(f"{V3_CONFIRM_OUT} exists, so this test has been run. See the third rule in "
                         "fpledge/eval/boom_bust.py: a rerun needs a new rule.")
    if not V3_DEV_OUT.exists():
        raise SystemExit("third-rule development has not run.")
    dev = json.loads(V3_DEV_OUT.read_text())["decision"]
    if not dev["any"]:
        raise SystemExit("nothing passed third-rule development: nothing displays.")
    params = dist.load()
    if (dev["ceiling"] or dev["steady"]) and not params.label_ref:
        raise SystemExit(f"{dist.PARAMS_PATH} has no label reference: rerun --v3's refit step.")
    season, rows, _raw, _l = _harness3("this")
    if season != bb.CONFIRM_SEASON:
        raise SystemExit(f"expected {bb.CONFIRM_SEASON}, loaded {season}")
    lo, hi = bb.CONFIRM3_GWS
    if max(r["gw"] for r in rows) < hi:
        raise SystemExit(f"landed results stop before GW{hi}; the rule waits for it to be final.")
    rows = [r for r in rows if lo <= r["gw"] <= hi]
    a = _arrays(rows)
    t = _third_rows(a, _pmfs((rows, params.to_json())), params)
    flags = bb.apply_labels(params.label_ref, t["pred"]["boom"], t["pred"]["bust"],
                            t["xp"].astype(float), t["pos"], t["band"])
    t["ceiling"], t["steady"] = flags["ceiling"], flags["steady"]
    rng = _range_tests(t)
    labs = {name: _labels_tests(t, dev[name]) for name in ("ceiling", "steady") if dev[name]}
    by_pos = {p: _labels_tests(t, (p,)) for p in bb.LABEL_POSITIONS}
    ship = bb.third_verdict(dev, rng, labs)
    print(f"confirmation {season} GW{lo}-{hi}, B1 fit on {params.trained_on}")
    _say3(season, rng, {n: r[n] for n, r in labs.items()})
    for p, r in by_pos.items():
        _say3(f"{p}, reported", {"pass": {}}, r)
    print(f"\nSHIPS: range {ship['range']}  high ceiling {ship['ceiling']}  steady {ship['steady']}"
          + ("" if ship["any"] else "  -- nothing: boom/bust closes"))
    V3_CONFIRM_OUT.write_text(json.dumps({"range": rng, "labels": labs, "by_position": by_pos,
                                          "development": dev, "ships": ship,
                                          "gameweeks": [lo, hi]}, indent=2, default=str))
    print(f"wrote {V3_CONFIRM_OUT}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--held-out" in args:
        held_out()
    elif "--v2" in args:
        development_v2()
    elif "--v3" in args:
        development_v3()
    elif "--confirm3" in args:
        confirm_v3()
    elif "--confirm" in args:
        confirm_v2()
    else:
        development()
