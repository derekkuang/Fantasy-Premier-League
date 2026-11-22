# Boom, bust and score range — the plan

Started 2026-11-20, decisions settled 2026-11-21. **Status (2026-11-22): first rule DO NOT SHIP (HANDOFF §47). Second rule, written before it ran: development failed for every candidate, so nothing displays (§48). The bonus fix (B1) worked; what still fails traces to the market's clean-sheet level, which no formula change removes (§49). Third rule, written 2026-11-22 before any run: no percentages anywhere; a score range and two labels ("high ceiling", "steady") against same-position players at a similar xP, each tested as the claim it makes (`fpledge/eval/boom_bust.py`). Development passed in part (§50): the range for every position and "high ceiling" for midfielders and forwards go on; "steady" is dropped. Confirmation: `--confirm3` once 2026-27 GW18 is final, about 2026-12-31. Nothing displays until then.**

xP is the average of what a player might score. Two players on 4.0 xP can get there very
differently: a defender who usually takes 2 and sometimes 6–8, or a forward who usually blanks and
sometimes scores 12. Managers choosing a captain, a differential or a bench order care about that
difference, and xP alone hides it.

## Ground rules

- **xP does not change.** The distribution sits on top of the existing terms. Rankings, the
  optimiser and every published accuracy number stay exactly as they are.
- **No claim that it wins points.** It shows uncertainty the model already holds. Whether it
  improves decisions is not measured, and the season simulation (HANDOFF §23–§24) shows how hard
  that is to measure.
- **Nothing shows until the held-out check passes** (Phase 1). Same discipline as the model fixes.
- Chances are our model's, labelled as such. No betting framing.

## What others do (research, 2026-11-20)

- **ESPN / IBM watsonx** shows "Boom and Bust probabilities", plus labels such as "Predicted Top
  Boom", "Sure Thing" ("a stable floor when contrasted to their projection") and "Game Breaker".
  IBM publishes no thresholds and no method beyond language processing of news and expert opinion
  combined with statistics, and makes no accuracy claims.
- **NFL daily-fantasy sites** define floor and ceiling as percentiles: 4for4 uses "85%
  probability" of scoring at least the floor and "15% probability" for the ceiling.
- **FPL tools** (Fantasy Football Scout, BeatFPL) show one projected number. Statz says it sorts
  by "ceiling, floor" without saying how they are defined. No FPL tool found publishes a defined
  haul or blank chance.

Sources: [IBM newsroom 2025](https://newsroom.ibm.com/2025-09-24-new-ibm-watsonx-ai-powered-insights-help-elevate-espn-fantasy-football-for-2025-fantasy-football-season),
[IBM case study](https://www.ibm.com/case-studies/blog/ibm-watson-and-espn-use-ai-to-transform-fantasy-football-data-into-insight),
[4for4](https://www.4for4.com/nfl-dfs-floor-ceiling-projections),
[Footballguys](https://www.footballguys.com/article/DFS_expectationvariance),
[FFScout](https://www.fantasyfootballscout.co.uk/fpl/projected-points),
[Statz](https://statz.ai/projections/fantasy/fpl).

## Definitions (decided 2026-11-21)

| Number | Definition | Where it shows |
|---|---|---|
| **Score range** | The middle 80% of his outcomes: 10th to 90th percentile of his own distribution. "Usually 1–10." | player sheet |
| **Boom** | Scores at or above his **peer line**: what the top 15% of same-position players at a similar xP score. The line moves with the player. "Boom 7+ · 16%." | player sheet, Players column, Differentials sort |
| **Bust** | 2 points or fewer, the same line for everyone. Includes not playing; the sheet shows that part separately. | player sheet |
| **10+ chance** | 10 points or more, the same for everyone ("20+ with the armband"). | captain comparison only |

**Why the boom line is per-player but uses peers, not his own xP.** Tested on 2025-26 (prototype
below), likely starters:

| Boom rule | Chances (10th / median / 90th pct) | Beats a flat guess by | Tracks xP |
|---|---|---|---|
| Fixed 10+ | 1% / 2% / 8% | +0.035 | strongly (ρ +0.78) |
| Double his own xP | 9% / 14% / 20% | +0.007 | weakly (+0.20) |
| His own xP + 5 | 3% / 6% / 11% | +0.008 | moderately (+0.61) |
| **Peer line** | **10% / 15% / 24%** | **+0.028** | **barely (+0.19)** |

"Beats a flat guess by" is Brier skill against a flat rate. Rules tied to his own xP give almost
everyone the same chance, so they stop telling players apart. Fixed 10+ mostly restates xP and
leaves keepers at about 1%. The peer line is nearly independent of xP, so it adds something xP
does not say. Starters in the top third of peer-line chances boomed 24.8% of the time and the
bottom third 13.0%.

**Why bust is fixed.** Every starter has the same floor of 2 appearance points, so a per-player
bust line adds little. "Half his own xP or worse" separated players weakly. "2 or more below his
xP" gave stars the highest bust chances, which reads backwards. The owner chose 2 or fewer over
3 or fewer.

**Why captaincy uses fixed 10+.** Two captain options have different peer lines, so their boom
chances are not comparable. A fixed line compares like with like.

## The method

The xP equation is already a sum of terms, each with a known distribution. The score distribution
combines those terms exactly, by enumeration, with no new model and no simulation noise.

| Term | Distribution | Source in the code |
|---|---|---|
| Minutes | three cases: doesn't play, comes on (`SUB_APPEARANCE_MINUTES`), plays 60+ | `p_play`, `p_60`, `x_minutes`; full-game minutes as in `dc_point_probability_by_case` |
| Goals, assists | Poisson at the case's minutes, independent of each other (thinning a Poisson team-goal count gives independent counts) | `x_goals`, `x_assists` |
| Goals conceded | Poisson(opponent λ); sets the clean sheet (60+ only) and −1 per 2 for GK/DEF | `opp_lambda` |
| Saves (GK) | Poisson, points = saves ÷ 3 rounded down | `x_saves` |
| Penalty saves (GK) | new term, +5 | E8 in MODEL_FIXES, parked until now |
| Defensive contribution | +2 with the by-case chance | `p_dc_point` |
| Bonus | 0–3 from a table of P(bonus given position, minutes case, goals, assists, clean sheet) fitted on development seasons | new `bonus_table.json` |
| Cards | −1 yellow, −3 red at the position rates | `CARD_RATES_PER90` |

Teammates are treated independently. That's fine for one player and wrong for a team total,
because teammates share clean sheets (see Later).

## Prototype (2026-11-20)

Throwaway scripts, not committed: `validate_xp(breakdown_sink=…)` on 2025-26 with production
settings (start model, market λ, by-case DC, cards). 28,497 player-gameweeks in 15 seconds.
"Starters" means `p_play ≥ 0.5` before the deadline (11,277 rows).

**Caveats.** This is one development season, and the start model was refit on it, so minutes are
in-sample. Peer lines were cross-fitted on odd and even gameweeks of the same season. The bonus
table came from 2024-25. Full-game minutes were approximated as 88. Double gameweeks were
combined as independent fixtures. Penalty saves, own goals and missed penalties were not
modelled. Nothing was set in advance.

| Check | Result |
|---|---|
| Mean of the distribution vs xP | 1.123 vs 1.125, r 0.9975 (keepers 0.751 vs 0.811: save rounding, E5) |
| Where the real score falls in its distribution (PIT, ideal 10% per decile) | 9.6–10.5% per decile, all rows; 9.0–11.2% starters |
| Score above the 90th percentile / below the 10th, starters | 9.2% / 2.5% (lumpy points make the bottom conservative) |
| Boom (peer line), starters | 16.9% predicted, 18.4% actual |
| Bust (2 or fewer), starters | 70.7% predicted, 66.2% actual |
| 10+, starters | 3.7% predicted, 4.4% actual; keepers 1.5% vs 3.6% |
| 10+ vs the best curve on xP alone (Brier, 95% gameweek bootstrap) | −0.00098 [−0.00212, −0.00019], better |
| Bust vs xP alone | −0.00114 [−0.00267, +0.00046], unclear |

The tails are slightly too cautious (too many busts, too few booms), and keepers are the worst
case. Phase 1 fixes that before anything ships.

Peer lines on 2025-26 starters, by xP band (85th percentile of actual points):

| | ~1.5 | ~2.0 | ~2.5 | ~3.0 | ~3.5 | ~4.2+ |
|---|---|---|---|---|---|---|
| DEF | 5+ | 6+ | 6+ | 7+ | 8+ | 8+ |
| MID | 3+ | 4+ | 5+ | 6+ | 7+ | 9+ |
| FWD | 2+ | 4+ | 6+ | 6+ | 8+ | 9+ |

Keeper lines were noisy (3+ to 7+), so the real fit must be smooth and rise with xP. Examples:
a defender at xP 3–4 has a line of 7+ and a 16% chance (actual 18%); a keeper at xP 3–4 has 7+ and
21% (actual 20%); a midfielder at 6+ xP has 9+ and 35% (actual 41%).

## Checklist

### Phase 0 — decisions (owner) ✓ 2026-11-21
- [x] Boom: per-player peer line (top 15% of same position, similar xP).
- [x] Bust: fixed, 2 or fewer, including not playing.
- [x] Captain comparison: fixed 10+.
- [x] Range: 10th–90th percentile.
- [x] Gate: hold until the held-out check passes.
- [x] First version: player sheet, Players column and sort, captain comparison and Differentials.
      The /model honesty chart is left out for now.

### Phase 1 — set the rule, develop, check once
Same path as MODEL_FIXES: rule committed before any run, development seasons choose, one held-out
season confirms once.

- [x] Write `fpledge/models/distribution.py` (`fixture_pmf`, `gameweek_pmf`) and
      `fpledge/eval/boom_bust.py`, and commit the rule below **before any run**.
- [x] **Development: 2023-24, 2024-25, 2025-26.** Ran 2026-11-21: C0 chosen, all five checks
      passed pooled; fit frozen in `models/points_dist.json`. Plan as written: Fit the bonus table (leave one season out when
      scoring). Fit the tail fix from these candidates:
  - **C0:** as built, plus penalty saves.
  - **C1:** C0 with gamma-mixed attacking rates (negative binomial goals and assists), one size
    per position.
  - **C2:** C0 with a per-position isotonic map on the CDF, fitted on development PIT values.
    Fixes every threshold at once and keeps a proper distribution.

  The candidate with the lowest pooled ranked probability score on starters wins. On a tie (within
  0.001), the simpler one wins.
- [ ] **Peer-line curve:** per position, a monotone fit of the 85th percentile of starters'
      actual points against xP. Fit it on DC-era outcomes (2025-26), because points before
      defensive contribution are lower. The held-out check tests calibration at whatever lines
      are given, so the season used to fit the curve does not affect its validity.
- [x] **Held out: 2022-23, run once: DO NOT SHIP** (4 of 5 checks failed). The run kept
      production's k=3 rate blend, but 2022-23's prior season has no xG, so attackers were
      under-projected by about 0.4 a game, worst early in the season. The earlier 2022-23 tests
      ran without priors for this reason; this one should have. HANDOFF §47 has the numbers.
      Plan as written: It is unused for this question; E1 and E3/E4 used it for
      different ones. Caveat: 2022-23 has no defensive contribution, so that part is tested only
      in development.
- [x] **Pass rule**, committed in `fpledge/eval/boom_bust.py` before any run (2026-11-21). On
      held-out starters, all of:
  1. Boom, bust and 10+: predicted within 2.0 percentage points of actual.
  2. Each fifth of predicted chance within 3 points of actual (boom and 10+) and 5 points (bust).
  3. Boom beats a flat rate: Brier skill above zero, gameweek-bootstrap interval above zero.
  4. Against the xP-alone curve, neither 10+ nor bust is worse: upper bounds below +0.0005 and
     +0.001. Changed from the draft, which asked 10+ to beat the curve: the number's job is to
     be honest, and check 3 already asks the per-player number to add something.
  5. Every PIT decile between 8% and 12%.

  **SHIP** if all pass. Otherwise **DO NOT SHIP**: nothing displays, and a rerun needs a new rule.
  Run with `python scripts/compare_boom_bust.py`, then `--held-out` once.

### Phase 1b — retest (owner's call, not started)
- [ ] A new rule, committed before any run: the frozen `points_dist.json` unchanged, held out on
      2026-27 from GW2 to the last final gameweek. It is the first season whose prior has every
      stat. Same five checks, or wider tolerances for a shorter sample, decided before the run.

### Phase 2 — backend (after SHIP)
- [ ] `xp_table.compute_xp_records` adds `dist` to each record: `pmf` (points −3 to 25, 4 dp),
      `p10`, `p50`, `p90`, `boom_line`, `p_boom`, `p_bust`, `p_10plus`, `p_no_play`.
      `bonus_table.json` and `boom_lines.json` live next to `start_model.json`.
- [ ] Double gameweeks: combine the two fixtures. v1 treats them as independent, which overstates
      the spread (a player injured for one misses both). Label the range approximate.
- [ ] Tests:
  - the pmf sums to 1;
  - the mass at 0 points is at least 1 − `p_play`;
  - the mean matches xP within a tolerance set in Phase 1 (keepers differ by the save rounding,
    E5);
  - worked by hand: an appearance-only player, and a keeper with saves;
  - the boom curve is monotone;
  - a double-gameweek combination.
- [ ] API passes `dist` through. Run the precompute after the merge.

### Phase 3 — UI (follow `docs/DESIGN_REFRESH.md`; green only for the projected-points number)
- [ ] **Player sheet:** a points bar chart from 0 to 15+ in neutral bars, the 10th–90th band
      shaded, a marker at the boom line. One line below it:
      "Boom 7+ · 16% · Bust (2 or fewer) · 41% · usually 1–10". The bust part shows "incl. 8%
      doesn't play". Tapping "Boom" explains the line: "7+ is what the top 15% of defenders
      projected around 3.4 score."
- [ ] **Players:** a sortable "Boom" column (chance; the line on hover or tap).
- [ ] **Captain comparison:** a "10+ chance" per option, labelled "20+ with the armband".
- [ ] **Differentials:** sort by "Upside" (boom chance).
- [ ] Copy: whole percentages, "<1%" under 1%, labelled as our model's.
- [ ] Check at 390 and 1440, dark and light.

## Later

- **A team range on My team** ("your XI: 42–71"). Needs one joint simulation per match from the
  scoreline matrix, because teammates share clean sheets and goals.
- **A /model honesty chart:** predicted against actual boom, bust and 10+ rates. ESPN publishes
  nothing like it.
- **Live monitoring:** score the published chances against results each gameweek from the
  snapshots.
- **Decisions:** Triple Captain timing is a 10+ question, and the expected-rank objective (HANDOFF
  §22, Stage 3) needs distributions. This is the groundwork for both.
