"""Assemble xP records for a gameweek end-to-end: load -> fit engine -> compute records.

The single convenience entry point shared by the xP table and the squad optimiser, so both
scripts stay thin and can't drift apart.
"""

from __future__ import annotations

import time
from collections import defaultdict

from . import config, playermeta
from .betting.market_lambda import market_lambdas as _market_lambdas
from .fdr import fixture_ticker
from .ingest import footballdata, oddsapi
from .lineup import projected_xi, recent_starts
from .matches import club_form, match_previews
from .models import distribution
from .models.dixon_coles import DixonColesModel
from .models.rates import PRIOR_K, blended_rates, season_totals
from .models.teammap import build_odds_team_map, build_team_map
from .models.xp_table import compute_multi_gw_xp, compute_xp_records
from .storage import duck
from .storage import load as storeload


def _upcoming_odds() -> tuple[list[dict], str, dict]:
    """Upcoming fixtures with 1X2 + O/U 2.5, from the first source that has them.

    Returns (rows, source_name, {source: error}). Both sources emit the same row shape, so
    everything downstream is source-agnostic.

    ORDER, AND WHY. football-data leads because it is free, needs no key and costs nothing to
    ask. It is also a single unauthenticated host: it returned 503 for three days across
    2026-09-06..09, and a validated input (+0.0085 Spearman) with one point of failure spends
    those days silently degraded. The Odds API is the standby — an existing client, an existing
    key, and 2 credits for the whole slate on the bulk endpoint against a 500/month free tier.

    A football-data file with no Premier League rows falls through to the standby. That is not
    a rare case: it was 32 of 70 in-season refits, including the last one before four of the five
    Friday deadlines so far (HANDOFF §34). At ~2 credits a call that is roughly 30 a month, the
    cheap side of the trade: the expensive side was four months of the engine standing in for a
    market nobody knew was missing. The standby only exists where ODDS_API_KEY is set, which is
    why precompute.yml passes it.

    These error strings reach the public artifact through `meta.market`, so a client must never
    put the request URL in one: the Odds API key travels in its query string.
    """
    errors: dict = {}
    try:
        rows = footballdata.fetch_upcoming()
        if rows:
            return rows, "football_data", errors
    except Exception as e:  # noqa: BLE001 — odds are strictly optional
        errors["football_data"] = str(e)

    try:
        rows = oddsapi.upcoming_1x2_ou()
        if rows:
            return rows, "the_odds_api", errors
    except oddsapi.NoApiKey:
        # Not an error worth shouting about: no key configured is a deployment choice, and the
        # standby simply is not available. Recorded so the artifact still says why.
        errors["the_odds_api"] = "no ODDS_API_KEY configured"
    except Exception as e:  # noqa: BLE001
        errors["the_odds_api"] = str(e)

    return [], "none", errors


def _market_lambda_map(fpl_teams: dict) -> tuple[dict, dict]:
    """{(home_id, away_id): (lam_home, lam_away)} from upcoming betting odds, or {} if none
    are available (preseason / before books post lines / fetch failure), plus a REPORT.

    Our validation showed the market out-predicts the engine on outcomes, so where a fixture
    has a de-vigged line we use market-implied lambdas for its FDR + xP; the engine is the
    fallback for every fixture not in this map. Never fails the precompute over odds.

    The report is the point. An empty map is a legitimate state AND the exact shape a silent
    failure takes, and for four months nothing could tell them apart: a byte-order mark
    renamed football-data's first CSV column, `fetch_upcoming` matched zero rows, and every
    published gameweek used the engine while betting lines sat unread in the landed file. The
    posture stays "odds are optional" — but a run that got none now says so, and says why.
    """
    report: dict = {"source": None, "fixtures_with_odds": 0, "mapped": 0, "unmapped": [],
                    "malformed": 0, "errors": {}}
    upcoming, source, errors = _upcoming_odds()
    report["source"], report["errors"] = source, errors
    if not upcoming:
        print(f"  warn: no market odds this run ({errors or 'nothing upcoming'}) — "
              "every fixture uses the engine")
        return {}, report
    report["fixtures_with_odds"] = len(upcoming)
    # Resolved against the FEED's own names, not the engine's team map. The engine's map only
    # knows clubs with history in the fitted seasons, so promoted sides could never be priced
    # from the market even when the bookmaker had priced them — see `build_odds_team_map`.
    odds_names = sorted({m["home"] for m in upcoming} | {m["away"] for m in upcoming})
    omap = build_odds_team_map(list(fpl_teams.values()), odds_names)
    name_to_id = {name: tid for tid, name in fpl_teams.items()}
    odds_to_id = {o: name_to_id[f] for o, f in omap.items() if f in name_to_id}
    out: dict = {}
    for m in upcoming:
        hid, aid = odds_to_id.get(m["home"]), odds_to_id.get(m["away"])
        if hid is None or aid is None:
            report["unmapped"].append(f'{m["home"]} v {m["away"]}')
            continue
        try:
            out[(hid, aid)] = _market_lambdas(m["o_h"], m["o_d"], m["o_a"], m["o_over"], m["o_under"])
        except Exception:  # noqa: BLE001 — skip a malformed odds row
            report["malformed"] += 1
            continue
    report["mapped"] = len(out)
    print(f"  market odds [{source}]: {report['mapped']}/{report['fixtures_with_odds']} "
          f"upcoming fixtures priced from the market ({len(report['unmapped'])} unmapped, "
          f"{report['malformed']} malformed)")
    return out, report

# The engine's fit: three completed seasons plus the current one, so each daily refit learns from
# this season's results (HANDOFF §35). At rollover, add the new season's code once football-data
# publishes its file (a missing season blocks the publish) and drop the oldest. `config.SEASON`
# names the same season, and a test holds the two together.
SEASONS = ["2324", "2425", "2526", "2627"]
# Measured, not chosen: a 270-day half-life with a 10-game guard passed the pre-registered replay
# on five held-out seasons (HANDOFF §35). The previous 180 days had never been tested.
ENGINE_HALF_LIFE_DAYS = 270.0
ENGINE_MIN_GAMES = 10


def fit_engine(matches: list[dict]) -> DixonColesModel:
    return DixonColesModel(half_life_days=ENGINE_HALF_LIFE_DAYS,
                           min_games=ENGINE_MIN_GAMES).fit(matches)

PLAYER_COLS = [
    "code", "element_id", "team_id", "position", "web_name", "minutes", "starts",
    "xg", "xa", "dc", "bonus", "ownership",
]


def recent_minutes_by_code(elements: list[dict], live_by_gw: dict,
                           past_fixtures: list[tuple]) -> dict:
    """{code: [minutes per GW, oldest -> newest]}: `recent_history_by_code`'s minutes."""
    return {code: [m for m, _s in h]
            for code, h in recent_history_by_code(elements, live_by_gw, past_fixtures).items()}


def recent_history_by_code(elements: list[dict], live_by_gw: dict,
                           past_fixtures: list[tuple]) -> dict:
    """{code: [(minutes, starts) per GW, oldest -> newest]} from landed event-live payloads.

    The start model (`models.starts`) reads the pairs; the minutes alone feed everything else.

    A gameweek contributes to a player's list only when his team had a fixture that week:
    event-live reports 0 minutes both for "benched" and for "his club had a blank", and folding
    blanks in would depress every affected player's recency minutes for no footballing reason.
    The team is the CURRENT one from the bootstrap — for a mid-season signing from another PL
    club this can mis-filter the gameweeks played at the old club, which under-counts evidence
    and delays his switch to the recency model rather than corrupting it.

    Pure and separately testable; `_load_inputs` feeds it and `compute_xp_records` consumes it.
    """
    played: dict = defaultdict(set)
    for g, h, a in past_fixtures:
        played[g].update((h, a))
    ident = {e["id"]: (e["code"], e.get("team")) for e in elements}
    out: dict = defaultdict(list)
    for g in sorted(live_by_gw):
        teams = played.get(g)
        if not teams:
            continue
        for el in live_by_gw[g].get("elements", []):
            code, team = ident.get(el.get("id"), (None, None))
            if code is None or team not in teams:
                continue
            stats = el.get("stats") or {}
            out[code].append((int(stats.get("minutes") or 0), int(stats.get("starts") or 0)))
    return dict(out)


def current_players(elements: list[dict], history: dict) -> list[dict]:
    """One row per player FPL lists today, with last season's totals joined by `code`.

    Identity, club, position and ownership come from today's bootstrap. They used to come from
    `player_season`, which is the July history pull: on 2026-11-13 that left 117 current players
    unprojected (23 regular starters, Declan Rice among them), 30 at their July club, and every
    ownership as it stood in July (Gross 1.9% against 48.0%). A player with no history row gets
    zeros for last season, which the rate blend fills with his position's average.
    """
    rows = []
    for e in elements:
        last = history.get(e["code"], {})
        rows.append({
            "code": e["code"], "element_id": e["id"], "team_id": e["team"],
            "position": config.ELEMENT_TYPE_TO_POS[e["element_type"]], "web_name": e["web_name"],
            "minutes": last.get("minutes") or 0, "starts": last.get("starts") or 0,
            "xg": last.get("xg") or 0.0, "xa": last.get("xa") or 0.0,
            "dc": last.get("dc") or 0, "bonus": last.get("bonus") or 0,
            "ownership": float(e.get("selected_by_percent") or 0.0),
        })
    return rows


def missing_gameweeks(events: list[dict], landed: set, before_gw: int) -> list[int]:
    """Gameweeks FPL has finalised (`data_checked`) before `before_gw` that are not landed.

    `pull_data.py` lands each finalised gameweek, and a failed fetch only warns. Without this the
    projection would quietly run on rates and minutes a week or more behind.
    """
    checked = {e["id"] for e in events if e.get("data_checked") and e["id"] < before_gw}
    return sorted(checked - landed)


def _load_inputs(gw: int, horizon: int, seasons: list[str] | None) -> dict | None:
    """Shared load + engine fit for a gameweek window [gw, gw+horizon).

    Returns everything the xP records and the fixture ticker both need (players, teams,
    fixtures, prices, availability, fitted engine, team map), or None if there is no
    player data for the season. Single expensive step (the Dixon-Coles fit) done once.
    """
    con = duck.connect()
    duck.init_schema(con)
    history = [
        dict(zip(PLAYER_COLS, r, strict=True))
        for r in con.execute(
            f"SELECT {', '.join(PLAYER_COLS)} FROM player_season WHERE season = ?",
            [config.SEASON],
        ).fetchall()
    ]
    fpl_teams = {
        tid: name
        for tid, name in con.execute(
            "SELECT team_id, name FROM teams WHERE season = ?", [config.SEASON]
        ).fetchall()
    }
    fixtures = con.execute(
        "SELECT gw, home_id, away_id FROM fixtures WHERE season = ? AND gw >= ? AND gw < ?",
        [config.SEASON, gw, gw + horizon],
    ).fetchall()
    # Completed-gameweek fixtures, for the recency-minutes blank filter — separate from the
    # prediction window above, which deliberately starts at `gw`. `finished` is load-bearing:
    # a postponed match keeps its original gw label until rescheduled, and without the flag a
    # called-off fixture makes both clubs count as "played" — appending a phantom 0-minute
    # gameweek to every one of their players, the exact fabrication the blank filter exists
    # to prevent.
    past_fixtures = con.execute(
        "SELECT gw, home_id, away_id FROM fixtures WHERE season = ? AND gw < ? AND finished",
        [config.SEASON, gw],
    ).fetchall()
    # For the Match Lab: each upcoming fixture's kickoff, and every finished result for the
    # clubs' recent form (docs/MATCH_LAB.md).
    kickoffs = {
        (g, h, a): (k.isoformat() + "Z") if k is not None else None
        for g, h, a, k in con.execute(
            "SELECT gw, home_id, away_id, kickoff_utc FROM fixtures "
            "WHERE season = ? AND gw >= ? AND gw < ?",
            [config.SEASON, gw, gw + horizon],
        ).fetchall()
    }
    results = con.execute(
        "SELECT gw, home_id, away_id, home_goals, away_goals, CAST(kickoff_utc AS VARCHAR) "
        "FROM fixtures WHERE season = ? AND finished",
        [config.SEASON],
    ).fetchall()
    # Every finished fixture by FPL id, for the player sheet's history: which match each
    # player's points came from (fpledge/history.py).
    fixture_teams = {
        fid: (h, a)
        for fid, h, a in con.execute(
            "SELECT fixture_id, home_id, away_id FROM fixtures WHERE season = ? AND finished",
            [config.SEASON],
        ).fetchall()
    }
    con.close()
    if not history:
        return None

    boot = storeload.latest_raw("fpl_api", "bootstrap")
    players = current_players(boot["elements"], {h["code"]: h for h in history})
    prices = {e["code"]: e["now_cost"] / 10.0 for e in boot["elements"]}
    # live availability: (chance_of_playing_next_round, status) per player, to discount
    # injured/doubtful players in the current-GW prediction (the production half of fix #2).
    availability = {
        e["code"]: (e.get("chance_of_playing_next_round"), e.get("status"))
        for e in boot["elements"]
    }
    # Descriptive per-player context (availability reason, form, price momentum, set-piece
    # duties) attached to each record. Changes no projection — it explains them.
    meta = playermeta.player_meta(boot)

    # Current-season per-GW minutes from the landed event-live objects, so mid-season minutes
    # come from the validated recency model rather than last season's aggregates. The
    # `max_gw=gw - 1` bound is the point-in-time rule: predicting gameweek N may read only
    # gameweeks < N, so re-precomputing a past week never sees (or pays to fetch) data that
    # postdates its own deadline. Preseason this is {} and every projection is unchanged.
    live = storeload.landed_event_live(max_gw=gw - 1)
    history = recent_history_by_code(boot["elements"], live, past_fixtures)
    recent_minutes = {code: [m for m, _s in h] for code, h in history.items()}
    # Starts per GW, aligned with the minutes, for the start model (HANDOFF §44).
    starts_by_gw = {code: [st for _m, st in h] for code, h in history.items()}
    # Each club's usual shape and each player's recent starts, for the projected XIs.
    usual_shapes, starts_recent = recent_starts(boot["elements"], live, past_fixtures)
    rates = blended_rates(players, season_totals(boot["elements"], live))
    player_data = {
        "rates": f"last season blended with this season, k={PRIOR_K:g}",
        "through_gw": max(live) if live else None,
        "missing_gameweeks": missing_gameweeks(boot.get("events", []), set(live), gw),
    }

    matches, source_report = footballdata.load_seasons_report(seasons or SEASONS)
    if not matches:
        # Every season failed live AND has nothing landed to fall back on. Name the actual
        # problem at the actual layer — the 2026-09-06 outage surfaced as a bare ValueError
        # from deep inside the engine fit, which reads as a modelling bug, not a source outage.
        raise RuntimeError(
            "no training matches from any source — football-data.co.uk is unreachable and "
            f"no landed copy exists to fall back on (failed: {source_report['failed']})"
        )
    engine = fit_engine(matches)
    fd_names = sorted({m["home"] for m in matches} | {m["away"] for m in matches})
    tmap = build_team_map(list(fpl_teams.values()), fd_names)
    # Carried so the precompute can refuse to publish a degraded fit. A dropped season used to
    # be invisible past this point.
    source_report["unmapped_teams"] = sorted(n for n, v in tmap.items() if not v)
    source_report["player_data"] = player_data

    return {
        "players": players, "fpl_teams": fpl_teams, "fixtures": fixtures,
        "prices": prices, "availability": availability, "meta": meta,
        "recent_minutes": recent_minutes, "starts_by_gw": starts_by_gw,
        "kickoffs": kickoffs, "results": results,
        "usual_shapes": usual_shapes, "recent_starts": starts_recent,
        "engine": engine, "tmap": tmap, "source_report": source_report, "rates": rates,
        # carried through for the player sheet's predicted-vs-actual history (fpledge/history.py)
        "live": live,
        "deadlines": {e["id"]: e.get("deadline_time") for e in boot.get("events", [])},
        "fixture_teams": fixture_teams,
        "club_of": {e["id"]: e["team"] for e in boot["elements"]},
    }


def records_for_gw(gw: int, seasons: list[str] | None = None) -> dict | None:
    """Return {records, fallback, coverage, fpl_teams} for a gameweek, or None if no player data."""
    inp = _load_inputs(gw, horizon=1, seasons=seasons)
    if inp is None:
        return None
    gw_fixtures = [(h, a) for (g, h, a) in inp["fixtures"] if g == gw]
    records, fallback, coverage = compute_xp_records(
        inp["players"], inp["fpl_teams"], gw_fixtures, inp["engine"], inp["tmap"],
        inp["prices"], availability=inp["availability"], meta=inp["meta"],
        recent_minutes=inp["recent_minutes"], rates=inp["rates"],
        starts_by_gw=inp.get("starts_by_gw"),
    )
    return {
        "records": records, "fallback": fallback, "coverage": coverage,
        "fpl_teams": inp["fpl_teams"], "source_report": inp["source_report"],
    }


def attach_outlook(records: list[dict], dist_inputs: dict, params=None) -> dict:
    """Store each expected starter's score outlook on his records (docs/BOOM_BUST.md, third rule).

    `score_outlook` = {"lo", "hi"} (10th-90th percentile of his gameweek points) and, for positions in
    `OUTLOOK_CEILING_POSITIONS`, "high_ceiling". Only for `OUTLOOK_RANGE_POSITIONS` and players
    whose chance of playing reaches `OUTLOOK_MIN_P_PLAY`, the population the rule tested. A double
    gameweek gets one outlook over both fixtures, on both records. Stored, not served: the API
    projection leaves it out until the confirmation ships it. Never raises: a failure is
    reported in the returned summary and the records are left without it.
    """
    if not config.OUTLOOK_COMPUTE:
        return {"computed": False, "reason": "OUTLOOK_COMPUTE is off"}
    t0 = time.perf_counter()
    try:
        params = params or distribution.load()
        xp_gw: dict = defaultdict(float)
        for r in records:
            xp_gw[r["element_id"]] += r["xp"]
        out = {}
        for el, inputs in dist_inputs.items():
            if (inputs[0].position not in config.OUTLOOK_RANGE_POSITIONS
                    or max(i.p_play for i in inputs) < config.OUTLOOK_MIN_P_PLAY):
                continue
            out[el] = distribution.outlook(inputs, xp_gw[el], params,
                                           config.OUTLOOK_CEILING_POSITIONS)
        for r in records:
            if r["element_id"] in out:
                r["score_outlook"] = out[r["element_id"]]
    except Exception as e:  # noqa: BLE001 -- an optional field must never block a precompute
        return {"computed": False, "error": f"{type(e).__name__}: {e}"}
    return {"computed": True, "n_players": len(out),
            "n_high_ceiling": sum(1 for o in out.values() if o.get("high_ceiling")),
            "seconds": round(time.perf_counter() - t0, 2)}


def assemble_for_serving(
    gw: int, horizon: int = 8, seasons: list[str] | None = None
) -> dict | None:
    """Everything the API precompute needs from one engine fit: the GW xP records AND the
    true-FDR fixture ticker for [gw, gw+horizon). Returns None if there is no player data.

    The fixture ticker cannot be derived from records alone (it needs the fitted engine +
    team map + multi-GW fixtures), so it is produced here where those live, then serialised.
    """
    inp = _load_inputs(gw, horizon=horizon, seasons=seasons)
    if inp is None:
        return None
    # Market-implied lambdas for fixtures with a betting line (near GWs); engine is fallback.
    market, market_report = _market_lambda_map(inp["fpl_teams"])
    gw_fixtures = [(h, a) for (g, h, a) in inp["fixtures"] if g == gw]
    dist_inputs: dict = {}
    records, fallback, coverage = compute_xp_records(
        inp["players"], inp["fpl_teams"], gw_fixtures, inp["engine"], inp["tmap"],
        inp["prices"], availability=inp["availability"], market_lambdas=market,
        meta=inp["meta"], recent_minutes=inp["recent_minutes"], rates=inp["rates"],
        starts_by_gw=inp.get("starts_by_gw"), dist_sink=dist_inputs,
    )
    outlook_report = attach_outlook(records, dist_inputs)
    ticker_fixtures = [{"gw": g, "home_id": h, "away_id": a} for (g, h, a) in inp["fixtures"]]
    ticker = fixture_ticker(
        inp["engine"], ticker_fixtures, inp["fpl_teams"], inp["tmap"],
        start_gw=gw, horizon=horizon, market_lambdas=market,
    )
    # Per-match scoreline distributions — the engine already builds these for the xP path and
    # throws them away; this keeps them.
    previews = match_previews(
        inp["engine"], ticker_fixtures, inp["fpl_teams"], inp["tmap"],
        start_gw=gw, horizon=horizon, market_lambdas=market,
        kickoffs=inp.get("kickoffs"), form=club_form(inp.get("results") or [], inp["fpl_teams"]),
    )

    # Per-player xP for each upcoming GW (same engine/shares, different opponent), so the
    # predictions can rank on a multi-week outlook, not just the current gameweek.
    fixtures_by_gw: dict = defaultdict(list)
    for g, h, a in inp["fixtures"]:
        fixtures_by_gw[g].append((h, a))
    multi = compute_multi_gw_xp(
        inp["players"], inp["fpl_teams"], fixtures_by_gw, inp["engine"], inp["tmap"],
        inp["prices"], ticker, sorted(fixtures_by_gw), availability=inp["availability"],
        market_lambdas=market, recent_minutes=inp["recent_minutes"], rates=inp["rates"],
        starts_by_gw=inp.get("starts_by_gw"),
    )
    for r in records:
        fx = multi.get(r["element_id"], [])
        r["fixtures"] = fx                                     # next GWs: {gw, opp, home, xp, fdr}
        r["xp_next3"] = round(sum(c["xp"] for c in fx[:3]), 2)  # 3-week outlook (incl. this GW)

    # Projected XIs only for the CURRENT gameweek: a minutes-model lineup eight weeks out is
    # noise, and attaching 22 players to every future fixture would bloat the payload.
    for m in previews:
        if m["gw"] != gw:
            continue
        home_xi = projected_xi(records, m["home_id"], inp.get("usual_shapes", {}).get(m["home_id"]), inp.get("recent_starts"))
        away_xi = projected_xi(records, m["away_id"], inp.get("usual_shapes", {}).get(m["away_id"]), inp.get("recent_starts"))
        if home_xi or away_xi:
            m["lineups"] = {"home": home_xi, "away": away_xi}

    return {
        "records": records, "fallback": fallback, "coverage": coverage,
        "fpl_teams": inp["fpl_teams"], "fixture_ticker": ticker, "horizon": horizon,
        "matches": previews, "source_report": inp["source_report"],
        "market_report": market_report, "outlook_report": outlook_report,
        **{k: inp[k] for k in ("live", "deadlines", "fixture_teams", "club_of")},
    }
