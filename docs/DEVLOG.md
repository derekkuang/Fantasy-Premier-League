# Dev log

Newest first. One entry per working session, or per event that changed something: what changed,
what was decided and by whom, and what comes next. The detail lives in [`HANDOFF.md`](HANDOFF.md)
sections and in the PRs; entries link to them rather than repeat them.

"Owner's decision" marks a call the owner made against or ahead of a test: shipping before a
confirmation, choosing a definition, changing a standard. Those are recorded here, in HANDOFF and
in [`MODEL_FIXES.md`](MODEL_FIXES.md), and each one keeps its confirmation.

## Next up

Kept current: edit this table as things happen.

| when | what | how |
|---|---|---|
| a few hours before every deadline, until E7 is fixed | refresh by hand | `gh workflow run precompute.yml`. Next deadlines (UTC): GW18 29 Dec 18:00, GW19 1 Jan 18:30, GW20 5 Jan 18:00, GW21 16 Jan 11:00. GW18's is scheduled for 29 Dec 14:43 from a Claude session, which fires only if that session is still open: check `gh run list -w precompute.yml -L 2` after 15:00 |
| once GW18 is final (about 2 Jan) | cards and assists confirmation, once | `make pull`, then `python scripts/compare_cards_assists.py --confirm`. SHIP keeps; DO NOT SHIP reverts the card term and assist scale in `xp_table`; INCONCLUSIVE closes E3/E4 and the owner decides whether they stay live |
| same time | boom/bust confirmation, once | on `feat/boom-bust` (draft PR #18): `make pull`, then `python scripts/compare_boom_bust.py --confirm3`. What passes gets a display; what fails is dropped. If #20 has merged by then, merge `main` into the branch first (not a rebase): HANDOFF's section map and §49 conflict |
| owner | open decisions | merge #18 before or after `--confirm3` (either is safe; nothing is served); which design-refresh follow-ups to take (#19); Match Lab key matchups; an `ANTHROPIC_API_KEY` secret for the written read; the legal placeholders |
| owner | retire the laptop's launchd agents | blocked: the runbook (`OPERATIONS.md`) syncs local captures to S3 first, and this Mac's AWS user cannot list or write the `fpledge` bucket. Run the sync with credentials that can, then `launchctl bootout`. Until then they are harmless and back up the cloud snapshot if FPL 403s the Lambda |
| owner | the VS Code extension "Migrate Java to Azure" (now named "GitHub Copilot modernization") | disable it for this workspace (Extensions view, Disable (Workspace)), then delete `.github/modernize/`. It has no setting that turns it off, and it starts on any workspace with a `.py` file |
| any time | E7 properly | the snapshot Lambda dispatches the precompute 2–4 hours before a deadline; needs a fine-grained GitHub token stored in AWS |

## 2026-12-28

- **GW18 is live** from the scheduled run at 13:34 UTC (player data through GW17, The Odds API).
  That would be 28 hours old at the deadline, so a dispatch is set for 29 Dec 14:43 UTC (Next up).
- **`.github/modernize/` came back** at 08:46 UTC on 26 Dec, the morning it was cleared: the
  extension recreates it whenever it starts. It holds the extension's agent hooks and telemetry scripts and
  a `.gitignore` of `*`, so git never sees it. The fix is the owner's: disable the extension for
  this workspace, which VS Code keeps in its own state, not in a settings file.
- **PR #19 merged** (design refresh, 21:20 UTC) on the owner's go-ahead. #20 follows; once it is
  in, `main` goes into #18 (a merge, not a rebase), because HANDOFF's section map conflicts.

## 2026-12-26

- **GW17 refreshed by hand.** Dispatched the precompute at 08:32 UTC; GW17 was published at 08:33,
  2.5 hours before the 11:00 deadline. The last scheduled run had been at 11:42 the day before.
  Measured the schedule's lag since November: 6 to 24 hours, median about 9 (MODEL_FIXES E7).
- **E5 confirmation: SHIP** (HANDOFF §49). Run once on 2026-27 GW12–15 after `make pull` landed
  GW11–16 on this Mac. Production's save term −0.262 a fixture, clear of the ±0.05 tolerance;
  rounded +0.046, inside it. The rounding stays: the owner's 30 Nov decision is now also a passed
  test.
- **Docs caught up** (PR #20): this log; the README's Status section; MODEL_FIXES E5 and E7;
  HANDOFF's header, section map and §49. `/model` gains the E5 entry.
- **Branches pushed.** `feat/boom-bust` as draft PR #18, with `main` merged in rather than rebased,
  so the rule commits cited in §47–§50 keep their hashes; 754 tests pass. `design/refresh` as
  PR #19 with its spec committed and the light-theme tile hover fixed (`#eceef0` → `#dbdddf`,
  measured); 28 page/width/theme combinations checked for overflow, none.
- **Housekeeping.** Local `main` fast-forwarded; 19 merged local branches deleted (GitHub's copies
  untouched); `.github/modernize/` moved to the Trash. The launchd agents were left loaded: the
  runbook's first step, syncing local captures to S3, cannot run with this Mac's AWS user.

## 2026-12-24 — catch-up after a month away

- Production healthy: the precompute green every day, GW17 published. The live record over 16
  gameweeks: our ranking 0.304 against FPL's 0.278, ahead in 11. GW12–16, after the fix round:
  0.334 against 0.280, ahead in 4 of 5. Five weeks is suggestive, not proof.
- All 17 PRs merged. Found: E5 merged on 30 Nov but documented as unmerged, and missing from
  `/model`; the README's Status dated 4 Nov; `.github/modernize/` written into the repo by a VS
  Code extension ("Migrate Java to Azure"), ignored by git; the laptop-era launchd agents still
  loaded; 18 merged local branches.
- Agreed: this log, and the catch-up steps done on 26 Dec.

## 2026-11-30 — PR #17 merged (owner's decision)

- E5, keeper save points rounded per match, went live before its confirmation. The first
  precompute after the merge ran after GW13's deadline, so the rounding was live from GW14.

## 2026-11-22 — boom/bust rules 2 and 3; E5 development; clean sheets

- Boom/bust second rule (committed before any run, `138ba96`): development fails for every
  candidate; nothing displays (§48).
- Clean sheets: no formula change. The 2023-24 miss is the market misjudging that season, not
  exp(−λ) (§49). E10 (midfielders' clean sheets over minutes on the pitch) found and parked.
- E5: rule `64875fe`; development passes all three rules; PR #17 opened to ship on the owner's
  decision or after the confirmation (§49).
- Boom/bust third rule, on the owner's direction (no percentages anywhere; a range and labels):
  rule `1511f1a`; development passes the range for every position and "high ceiling" for
  midfielders and forwards; "steady" dropped (§50). The precompute stores `score_outlook` and
  nothing serves it (`fde56eb`). Branch `feat/boom-bust`, not pushed.

## 2026-11-21 — boom/bust rule 1: DO NOT SHIP

- Owner's decisions on the definitions: boom is a per-player peer line (85th percentile of
  same-position starters at a similar xP), bust is 2 points or fewer including not playing, the
  range is the 10th to 90th percentile.
- Development passed pooled; the held-out 2022-23 run failed 4 of 5 checks (§47). Part of it was a
  configuration error in the run, but the frozen fit also failed its own development seasons when
  split by season and by part of season.

## 2026-11-20 — boom/bust research

- The owner asked for ESPN-style boom/bust chances and score ranges. Research and plan in
  `docs/BOOM_BUST.md` (on the branch).

## 2026-11-16 and 17 — the fix round merged; Match Lab

- Merged #11 (keeper saves, 2.02 per expected goal, E1), #12 (defensive contribution case by
  case, E2), #13 (cards and forwards' assists, E3/E4) and #14 (start-probability model, E6), then
  dispatched the precompute (§41–§44).
- #13 is **live on the owner's decision.** Its held-out test was inconclusive (−0.047
  [−0.103, +0.009]). The reasons given: the model over-projects players expected to play, and
  cards are a real deduction it ignored. Confirmed or reverted on GW11–18.
- Merged #15 (our model's view beside the bookmakers', set-piece takers, §45) and #16 (Match Lab
  as its own page, §46). Owner's decisions: "Match Lab" at `/match-lab`, a fifth nav tab, the
  written read built but off until a key is added. Key matchups undecided.
- Design refresh: the owner asked for a design review and a spec (`docs/DESIGN_REFRESH.md`), then
  had Part 2 built directly on `design/refresh` (not pushed). Report:
  `docs/DESIGN_REFRESH_REPORT.md`.

## 2026-11-14 — player data, UI, news and the match page

- #4 merged: player rates blend in this season (held out +0.022) and the player list is rebuilt
  from today's FPL data (§36).
- Merged #5 (predicted against scored on the player sheet, §37), #6 (the simplified UI, §38), #7
  (desktop polish), #8 and #9 (team news by allowlist, then four leaks closed, §39) and #10 (the
  match page: predicted XIs, chances on the Fixtures grid, §40).
- Measured: a player's past misses are noise, finishing is not a within-season trait, and the
  headroom is in predicting who starts (§41). Keeper saves found over-projected.

## 2026-11-13

- #3 merged: a fixtures file left over from a played gameweek no longer counts as market odds.
- First live scorecard of the published GW1–10 projections against actual points.

## 2026-11-11 — the engine learns this season (owner's decision)

- #2 merged: 2026-27 results in the fit, a 270-day half-life and a 10-game guard. Held out on
  2018-19 to 2022-23: SHIP (§35). The owner chose to go live without the planned side-by-side
  live comparison. Watch Hull: rated on 10 games, and the market rates them weaker.

## 2026-11-04 — production fixed

- #1 merged: the news Lambda (timing out since 26 Sep), `/model` (404 since launch) and the
  market-λ path (it had never run) (§32–§34). The merge had been blocked for five weeks by PuLP 4,
  now capped below 4.

## 2026-09-28 — audit on return

- The README rewritten as an onboarding doc with a dated Status section. Five live issues ranked;
  the first three fixed on 4 Nov.

## 2026-09-06 — the forward plan

- Agreed: (1) Match Lab, (2) measure what the snapshots unlocked, (3) the decisions layer,
  (4) background infrastructure.

## Before September, in brief

- 2026-07-24 to 31: the package from scratch: data plumbing, the Dixon-Coles engine, xP, the
  optimiser, the validation harness, the FastAPI layer and the Next.js app.
- 2026-08-05: the benchmark was contaminated. FPL's "xP" column in the community dataset is
  scraped after the gameweek; against a clean pre-deadline baseline the model ranks better than
  FPL (§16). The same week: the edge does not replicate on points (§23–§24), and proving a points
  edge would take about 30 seasons (§26).
- 2026-08-19 to 22: CI, the deploy to AWS and Vercel, the first live gameweek. The publish gate
  turned out to be a no-op and was fixed.
- From 2026-08-21: pre-deadline snapshots, which cannot be reconstructed later (§17).
