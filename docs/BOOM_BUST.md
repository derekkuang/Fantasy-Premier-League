# Boom, bust and score range — the plan

Started 2026-11-20, decisions settled 2026-11-21, reshaped 2026-11-22.

**Status (2026-11-22).** Two rules failed; the third passed development in part. What would
show, with **no percentages anywhere**: each expected starter's likely score range (all
positions) and a "high ceiling" label (midfielders and forwards). The precompute already computes
and stores both, and nothing serves or shows them. The confirmation runs once, after 2026-27 GW18
is final (about 2026-12-31): `python scripts/compare_boom_bust.py --confirm3`. What it passes gets
a display; what it fails is dropped. Records: HANDOFF §47 to §50 (§49 is E5, merged in PR #17).

xP is the average of what a player might score. Two players on 4.0 xP can get there very
differently: a defender who usually takes 2 and sometimes 6–8, or a forward who usually blanks and
sometimes scores 12. Managers choosing a captain, a differential or a bench order care about that
difference, and xP alone hides it.

## Ground rules

- **xP does not change.** The distribution sits on top of the existing terms. Rankings, the
  optimiser and every published accuracy number stay exactly as they are.
- **No percentages (since 2026-11-22).** A boom or bust chance carries the betting market's own
  clean-sheet misses, which no formula change removes (see What we found). The site shows only
  claims that survive them: a range, and a comparison between players at a similar xP.
- **No claim that it wins points.** It shows uncertainty the model already holds. Whether it
  improves decisions is not measured, and the season simulation (HANDOFF §23–§24) shows how hard
  that is to measure.
- **Nothing shows until the confirmation passes.** Same discipline as the model fixes: the rule is
  committed before any run, development seasons choose, one unseen stretch confirms once.
- Our model's view, labelled as such. No betting framing.

## What would show (third rule, 2026-11-22)

| Item | Definition | Who | Where |
|---|---|---|---|
| **Likely range** | 10th to 90th percentile of his gameweek points: "likely 1–11". | expected starters, every position | player sheet; beside xP in lists |
| **High ceiling** | His chance of reaching his peer line is in the top third among same-position players at a similar xP. | midfielders and forwards | player sheet, Players filter, captain view, Differentials |

"Expected starters" means the model gives at least a 50% chance of playing, the population every
test used. Players below that get nothing.

**The peer line** is what the top 15% of same-position starters at a similar xP score (85th
percentile, ten xP bands, fitted on 2025-26). It moves with the player, so "high ceiling" means
more upside than his xP alone suggests, not more xP.

**Computed, not shown:** boom, bust (2 or fewer) and 10+ chances, and "steady" (low bust chance
for his xP). Boom feeds the high-ceiling label.

**Why the boom line uses peers, not his own xP.** Tested on 2025-26 (prototype below), likely
starters:

| Boom rule | Chances (10th / median / 90th pct) | Beats a flat guess by | Tracks xP |
|---|---|---|---|
| Fixed 10+ | 1% / 2% / 8% | +0.035 | strongly (ρ +0.78) |
| Double his own xP | 9% / 14% / 20% | +0.007 | weakly (+0.20) |
| His own xP + 5 | 3% / 6% / 11% | +0.008 | moderately (+0.61) |
| **Peer line** | **10% / 15% / 24%** | **+0.028** | **barely (+0.19)** |

Rules tied to his own xP give almost everyone the same chance. Fixed 10+ mostly restates xP. The
peer line is nearly independent of xP, so it says something xP does not.

## What we found

**First rule (2026-11-21): DO NOT SHIP.** Development passed pooled; the held-out 2022-23 run
failed 4 of 5 checks. Part was my configuration error (2022-23's prior season has no xG, so
attackers were under-projected). But the frozen fit also failed its own development seasons in
two of three full seasons and in every GW2-12: pooling three seasons had hidden it. (§47, §48)

**Second rule (2026-11-22): development failed for every candidate.** Separate checks per season
and per part of season, with intervals over whole gameweeks (teammates share clean sheets, so
short stretches are noisier than they look). What worked and what did not:

- **Bonus after a clean sheet follows saves and defensive contribution** (B1). A keeper's bonus
  after a clean sheet is 0.04–0.39 with 0–2 saves and 2.3–2.6 with 6+. Splitting the bonus table
  this way moved keepers' 10+ from half the real rate to about 70% of it.
- **The 2025-26 test season was broken, not production.** Its prior season had no defensive
  contribution, so the harness assumed almost none all season. Fixed with an in-season prior.
- **A goal and an assist in one match are not linked beyond independence.** My diagnosis said
  21–25% more often; it ignored the chance of not playing. The fitted link came out at zero.
- **What still failed: defenders' bust** in 2023-24 and in GW2-12 of 2023-24 and 2024-25, and
  keepers' 10+ in 2025-26 GW13-25. Rates only: fifths, skill, not-worse-than-xP and PIT passed in
  every season.

**The defender misses are the betting market's, not ours (§49).** The clean-sheet chance comes
from closing odds. It is off by 4.3 points in 2023-24, when goals ran above the market's line
until about GW26, and within 1.2 points in every other season since 2022-23. Any model fed by
closing odds carries that, so a displayed bust percentage would too. Two xP findings came out of
the check:

- **Keeper save points were overpaid** (E5): FPL rounds saves down per match. Fixed in xP, PR #17.
- **Midfielders' clean sheets count only over their minutes on the pitch** (E10, parked: +0.016 a
  fixture). Defenders' don't, because they come off when their side is behind.

**Third rule (2026-11-22): development passed in part (§50).** Same distribution (B1), harness
with E5, leave one season out.

- **Range: passes for every position.** Below, inside and above the range each stayed within
  ±0.03 of what the model said, in every season and every GW2-18 (worst: midfielders 2025-26
  GW2-18, inside −0.027).
- **High ceiling: real for midfielders and forwards.** Labelled players reach their peer line
  4.9 points (midfielders) and 3.5 points (forwards) more often than others at a similar xP. The
  model claimed +3.7 overall and +3.5 happened. Defenders: +1.5, not clear of zero, so no label.
- **Steady: dropped.** It missed 2024-25 GW2-18 and was not clear for defenders or forwards. Its
  share also swung from 15% to 68% across seasons, because defensive contribution (2025-26) moved
  bust chances against a reference built on earlier seasons.
- **Keepers get no label.** Their haul tail is still short: 10+ comes 1.4 times as often as
  predicted.

**On live data (GW12, built locally, 2026-11-22).** 313 expected starters; the outlook takes
0.08 seconds. Typical ranges run 1–8 for keepers and 1–9 to 1–13 for the best outfielders.
Midfielders are labelled high ceiling 37% of the time and forwards 43%: McGinn, Rice, Estêvão;
Delap, Havertz, Wissa. **The bottom of the range is nearly always 1**: one appearance point
covers most of a starter's worst outcomes. So the information is in the top end, and the display
should lead with it ("likely up to 11"). GW12 is unplayed; nothing here was scored against
results, and nothing on 2026-27 will be before the confirmation.

## The method

The xP equation is already a sum of terms, each with a known distribution. The score distribution
combines those terms exactly, by enumeration, with no new model and no simulation noise
(`fpledge/models/distribution.py`).

| Term | Distribution | Source in the code |
|---|---|---|
| Minutes | three cases: doesn't play, comes on (`SUB_APPEARANCE_MINUTES`), plays 60+ | `p_play`, `p_60`, `x_minutes`; full-game minutes as in `dc_point_probability_by_case` |
| Goals, assists | Poisson at the case's minutes, independent of each other | `x_goals`, `x_assists` |
| Goals conceded | Poisson(opponent λ); sets the clean sheet (60+ only) and −1 per 2 for GK/DEF | `opp_lambda` |
| Saves (GK) | Poisson, points = saves ÷ 3 rounded down | `x_saves` |
| Penalty saves (GK) | +5 at a fitted rate per 90 | `pen_save_per90` |
| Defensive contribution | +2 with the by-case chance | `dc_per90`, `DC_NB_SIZE` |
| Bonus | 0–3 from a table by position, minutes case, goals, assists, clean sheet, and saves (GK) or defensive contribution (outfield), scaled to xP's bonus | `bonus_table` in `points_dist.json` |
| Cards | −1 yellow, −3 red at the position rates | `CARD_RATES_PER90` |

Teammates are treated independently. That's fine for one player and wrong for a team total.
A double gameweek convolves its two fixtures as if independent, which slightly overstates the
spread.

## Checklist

### Phase 0 — decisions (owner) ✓ 2026-11-21, changed 2026-11-22

- [x] Boom: per-player peer line. Bust: 2 or fewer. Range: 10th–90th percentile.
- [x] Gate: nothing shows until a held-out check passes.
- [x] **2026-11-22: no percentages.** Show the range and labels against similar-xP peers; each
      tested as the claim it makes. Replaces boom %, bust % and the captain view's 10+ chance.

### Phase 1 — rules and tests

- [x] First rule: development passed; held out 2022-23, **DO NOT SHIP** (§47).
- [x] Second rule: development **failed** for every candidate (§48).
- [x] Third rule, committed before any run (`1511f1a`, `fpledge/eval/boom_bust.py`):
      development passed the range (all positions) and high ceiling (midfielders, forwards);
      steady dropped (`fde48cf`, §50). B1 refit on 2023-26 with the label reference is
      `models/points_dist.json`.
- [ ] **Confirmation, once, after 2026-27 GW18 is final (about 2026-12-31):**
      `python scripts/compare_boom_bust.py --confirm3`. Each position's range ships if below,
      inside and above stay within ±0.03; high ceiling ships for midfielders and forwards if its
      lift over xP peers is above zero. What fails does not display, and a rerun needs a new rule.

### Phase 2 — backend

- [x] **Data side, built 2026-11-22 (`fde56eb`).** `compute_xp_records(dist_sink=…)` collects
      each fixture's inputs; `gw.attach_outlook` stores `score_outlook` = `{lo, hi,
      high_ceiling}` on each expected starter's records (one over a double gameweek), and a
      summary in the artifact's `meta.score_outlook` (players, labelled, seconds, or the error).
      It never blocks a precompute. `config.OUTLOOK_COMPUTE` turns it off;
      `OUTLOOK_RANGE_POSITIONS` and `OUTLOOK_CEILING_POSITIONS` say who gets what.
- [ ] Merge `feat/boom-bust` and run the precompute, so `meta.score_outlook` can be watched on
      live gameweeks before the confirmation (runtime, errors, labelled share). Not scored
      against results.
- [ ] After the confirmation: trim the two position settings to what shipped, and pass
      `score_outlook` through `api/main.py _project_prediction` and `web/src/lib/api.ts`.

### Phase 3 — UI, after the confirmation, only for what ships (follow `docs/DESIGN_REFRESH.md`)

- [ ] **Player sheet:** under xP, "Likely 1–11", leading with the top end; a thin bar from 0 to
      15 with the range shaded and xP marked. A "High ceiling" chip for midfielders and forwards;
      tapping it explains: "More upside than most midfielders projected around 4.3."
- [ ] **Players:** the range beside xP; a "High ceiling" filter.
- [ ] **Captain view:** each option's range and chip in place of the planned 10+ chance.
- [ ] **Differentials:** a "High ceiling" filter in place of the planned upside sort.
- [ ] Copy: never a percentage; "our model" where it needs saying.
- [ ] Check at 390 and 1440, dark and light.

## Prototype (2026-11-20)

Throwaway scripts, not committed: `validate_xp(breakdown_sink=…)` on 2025-26 with production
settings. 28,497 player-gameweeks in 15 seconds; starters (`p_play ≥ 0.5`) 11,277.

| Check | Result |
|---|---|
| Mean of the distribution vs xP | 1.123 vs 1.125, r 0.9975 (keepers 0.751 vs 0.811: save rounding, E5) |
| PIT, ideal 10% per decile | 9.6–10.5% per decile, all rows; 9.0–11.2% starters |
| Boom (peer line), starters | 16.9% predicted, 18.4% actual |
| Bust (2 or fewer), starters | 70.7% predicted, 66.2% actual |
| 10+, starters | 3.7% predicted, 4.4% actual; keepers 1.5% vs 3.6% |

## What others do (research, 2026-11-20)

- **ESPN / IBM watsonx** shows "Boom and Bust probabilities", plus labels such as "Predicted Top
  Boom", "Sure Thing" and "Game Breaker". IBM publishes no thresholds, no method beyond language
  processing of news combined with statistics, and no accuracy claims.
- **NFL daily-fantasy sites** define floor and ceiling as percentiles: 4for4 uses the 15th and
  85th.
- **FPL tools** (Fantasy Football Scout, BeatFPL) show one projected number. Statz sorts by
  "ceiling, floor" without defining them. No FPL tool found publishes a tested range or label.

Sources: [IBM newsroom 2025](https://newsroom.ibm.com/2025-09-24-new-ibm-watsonx-ai-powered-insights-help-elevate-espn-fantasy-football-for-2025-fantasy-football-season),
[IBM case study](https://www.ibm.com/case-studies/blog/ibm-watson-and-espn-use-ai-to-transform-fantasy-football-data-into-insight),
[4for4](https://www.4for4.com/nfl-dfs-floor-ceiling-projections),
[Footballguys](https://www.footballguys.com/article/DFS_expectationvariance),
[FFScout](https://www.fantasyfootballscout.co.uk/fpl/projected-points),
[Statz](https://statz.ai/projections/fantasy/fpl).

## Later

- **"High ceiling" for defenders** and **"steady"**: retest once 2026-27 gives a second season
  with defensive contribution in the reference. A new rule each.
- **Keepers' haul tail:** penalty saves and bonus are the suspects; until fixed, no keeper label.
- **A team range on My team** ("your XI: 42–71"). Needs one joint simulation per match, because
  teammates share clean sheets and goals.
- **Live monitoring after it ships:** each gameweek, how often scores land inside the range and
  how often labelled players reach their peer line, from the stored artifacts.
- **Decisions:** Triple Captain timing and the expected-rank objective (HANDOFF §22, Stage 3)
  need the whole distribution. This is the groundwork.
