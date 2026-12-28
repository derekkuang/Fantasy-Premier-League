# fpledge — Handoff

> **For the current state, read [`DEVLOG.md`](DEVLOG.md) first** (newest first: what changed,
> what was decided and by whom, what is next), then the README's Status section. This document is
> the deep record: every finding, retraction and decision, in numbered sections (map below). The
> header from here down to §4 describes early August 2026 and is kept as history.

> **Read this first (2026-08-06).** State as of **2026-08-06**. 41 commits on
> `feat/match-lab-and-advisor`, working tree clean, **352 tests passing**, nothing pushed to a
> remote. `PROJECT.md` is historical design rationale; its accuracy figures were corrected in
> place on 2026-08-05, the rest is stale.

## START HERE — the three things that matter

**1. The model beats FPL's own projection.** This reverses the positioning the project carried
for four months. The old claim came from benchmarking against a dataset column that is scraped
*after* each gameweek and contains the result. Corrected, on 2024-25 (30 gameweeks, 21,886
player-gameweeks, played-only per-GW Spearman):

| | ours | FPL (clean) | FPL (as-scraped, contaminated) |
|---|---|---|---|
| ranking | **0.374** | 0.299 | 0.568 |
| error (MAE) | **2.013** | 2.244 | — |

Replicated on 2023-24: ours **0.371** against FPL's **0.293**. Full story and the decisive test
in **§16**; `PROJECT.md` was corrected in place on 2026-08-05, and `README.md` never carried this
claim (its "beat" references are about the betting market, a separate and still-valid null).

**2. Run `make snapshot` weekly from 2026-08-21.** The first deadline of the new season. This
captures FPL's pre-deadline state — a genuinely uncontaminated `ep_next`, plus the availability
fields (`chance_of_playing_next_round`, `status`, `news`) that exist in no historical dataset.
**Neither can be reconstructed later; the FPL API serves only the present.** Every week missed
is gone. See **§17**.

**3. Deploy.** Four config values and a Dockerfile (**§4**). It has been item one since
2026-08-03 and the list of things built since is longer than the list of things blocking it.
Ship with the advisor switched off — that is a supported, tested state.

**And the one claim to be careful about.** We rank players better than FPL, in both seasons
measured. We do **not** have evidence that this wins points over a season: the same simulator
says +2.08/gw in 2024-25 and −1.47/gw in 2023-24 (**§24**). Say "ranks better", never "scores
more". **§25** has the reason, measured: having *a* model is worth +40 pts/gw over guessing,
while the gap between good models is 2.14 against 3.31 of pure luck. That is what `/model`
should lead with.

**Also running weekly from 2026-08-21:** `make capture-props` (**§22**), free-tier goalscorer
odds. Same logic as the snapshot — cannot be back-filled without paying for it. Run
`make capture-props ARGS=--list-markets` ONCE first to confirm the market key.

## Where things are

**Scheduling anything? `docs/OPERATIONS.md` is the runbook** — cron lines, what each capture
needs before its first run, and what failure looks like for each. This document explains *why*
they exist; that one says what to run.

```bash
make precompute     # data/serving/gw1.json (engine fit, ~2 min)
make serve          # FastAPI :8000
cd web && npm run dev
make snapshot       # weekly, from 2026-08-21
make capture-props  # weekly, from 2026-08-21 (needs a free ODDS_API_KEY)
make model-card     # regenerate /model's numbers (slow)
make eval-brief     # briefing-guard recall (no API key needed)
make simulate-season  # decisions, not ranking — two seasons, 18 starts each (slow)
.venv/bin/python -m pytest -q
```

Branch `feat/match-lab-and-advisor`, 41 ahead of `main`, never pushed, no remote.

## Section map

| § | |
|---|---|
| 1–9 | architecture, API, frontend, deploy blockers, known-broken, advisor design, LLM work, positioning, conventions |
| 10–11 | motion; the Apple-design interface pass |
| 12 | holistic review + prioritised next steps |
| 13 | a validation coverage bug (real, fixed) |
| 14–15 | the search for edge — **partly invalidated by §16 and §18, read those first** |
| **16** | **the contaminated benchmark. The most important section.** |
| **17** | **data collection for the new season** |
| 18 | Understat unblocked; the mirrored-pitch bug; the saves experiment |
| **19** | **where the model can still improve — and why it is team news, not modelling** |
| **20** | **working that list: what each grade of team news costs, and why props are back on** |
| 21 | free routes to market data; why prediction markets do not fit |
| **22** | **props capture live; §14's blend inverted; what is actually left to explore** |
| 23 | the season simulation rig — *headline corrected by §24* |
| **24** | **it does not replicate: we rank better, we do not decide better** |
| **25** | **how much of an FPL season is skill — and what `/model` should say** |
| **26** | **"luck" corrected: three seasons, independent windows, and the ~30-season answer** |
| **27** | **the edge sits among the most-owned players; four-season stability; the four claims** |
| **28** | **real managers: FPL is 56% skill, and ~30 seasons confirmed without a simulator** |
| **29** | **the team-news feed: what exists, what is built, and the extraction design** |
| 30-31 | three feeds per club; the PL content API — best single source, all 20 clubs |
| **32** | **the market-lambda path had never run: a BOM, and the two guards that hid it** |
| 33 | two production-only failures: the news digest's memory, and `/model` reading local disk |
| **34** | **§32's guard was wrong: how often the odds file really has Premier League rows, and the standby** |
| **35** | **the daily refit learns nothing, and why adding the current season as-is fails** |
| **36** | **player rates should update in-season; recent form adds nothing** |
| **37** | **predicted vs scored on the player sheet, as published** |
| **38** | **the UI, simplified: answers first, the working one tap away** |
| **39** | **team news only: an allowlist, not a blocklist, and FPL's flags first** |
| **40** | **the match page: odds in plain numbers, predicted XIs in each club's own shape** |
| **41** | **chasing a player's misses fails; keeper saves were wrong; defensive contribution is under-projected** |
| **42** | **defensive contribution: the threshold chance taken case by case, not at expected minutes** |
| **43** | **cards and forwards' assists: played-only scoring is biased; retest inconclusive; live on the owner's decision, confirmation on GW11-18** |
| **44** | **minutes from a start-probability model: ranking +0.007 held out, the expected-starter bias gone** |
| **45** | **the match page: our model's second opinion beside the bookmakers', and the set-piece takers** |
| **46** | **Match Lab, its own page: the hub, the match page's five sections, and a nav that had stopped sticking** |
| **47** | **boom, bust and score range: development passed, the held-out run failed, and the run was set up wrong** |
| **48** | **boom/bust, second rule: what really failed, the fixes, and a new test** |
| **49** | **keeper save rounding (E5): development passed, live on the owner's decision 2026-11-30, confirmed 2026-12-26; clean sheets are the market's 2023-24, not the formula** |
| **50** | **boom/bust, third rule: a range and labels, no percentages; development passes in part** |

---

---

## 1. Where the code is right now

**Branch `feat/match-lab-and-advisor`, 10 commits ahead of `main`.** `main` sits at `06533de`.
The project's whole history is otherwise on `main`; to keep that pattern:

```bash
git checkout main && git merge --ff-only feat/match-lab-and-advisor
```

Nothing has ever been pushed. There is no remote.

### Run it

```bash
make precompute          # writes data/serving/gw1.json (engine fit, ~2 min)
make serve               # FastAPI on :8000
cd web && npm run dev    # Next.js on :3000
.venv/bin/python -m pytest -q
```

---

## 2. What exists

### Backend (`fpledge/`)

The engine is unchanged and documented in `PROJECT.md` §2. New since that document:

| Module | What it does |
|---|---|
| `playermeta.py` | Availability (status/news/**factor**), form, price momentum, set-piece order — parsed from the bootstrap blob already being landed. Explanatory only; changes no projection. |
| `matches.py` | Per-fixture scoreline distributions. The engine was already building `MatchProbabilities` for every fixture and discarding all but one field; this serialises it. |
| `lineup.py` | Projected XI derived from the minutes model — 11 highest expected minutes in a legal shape, best of 8 real formations. |
| `brief.py` | Grounded match briefings: fact pack → LLM → **numeric guard** → deterministic template fallback. |
| `advisor/tools.py` | 5 tools over existing engine code for the squad advisor. |
| `advisor/agent.py` | The tool-use loop. Sonnet 5, effort `medium`, hard iteration cap, usage accounting. |
| `ingest/understat.py` | Tier-2 identity join + shot zones. **Fetch adapters do not currently work — see §5.** |

`models/rank.py` gained `risk_tier` / `risk_label` (ownership banded 1–5).
`models/minutes.py` gained `availability_factor`, so the serving layer can report the exact
multiplier applied rather than re-deriving it.

### API (`fpledge/api/main.py`)

```
GET /health
GET /predictions/{gw}
GET /fixtures/{gw}?horizon=
GET /matches/{gw}
GET /matches/{gw}/{match_id}     ← + both clubs' players ranked by xP
GET /differentials/{gw}?...
GET /team/{entry_id}?gw=         ← /team/0 is the sample squad
GET /model                       ← measured accuracy; 404s until build_model_card.py runs
GET /advise                      ← is the advisor configured, and why not
POST /advise                     ← one conversational turn (the only route that costs money)
```

All read from `data/serving/gw{N}.json` except `/model` (its own artifact) and `/advise`.
The engine is never fitted here.

### Frontend (`web/`)

Next.js 16 + React 19 + Tailwind v4. Routes: `/`, `/squad`, `/predictions`, `/fixtures`,
`/differentials`, `/model`, `/team/[id]`, `/privacy`, `/terms`, plus `robots.ts` and `sitemap.ts`.

- **`/squad` — build a team by hand.** Pick 15 under the real rules, or Auto-pick a legal one,
  then get the full dashboard. Needs no team id and works in preseason, which is why it is the
  landing page's primary call to action. Squads encode to a 45-char `?s=` code, so they share.
  No backend involvement: a `Prediction` is a squad row plus two booleans, and the dashboard
  already computed everything client-side.
- **`/model` — the honesty page.** Renders `GET /model`; every figure comes from the artifact,
  nothing is typed into the template, and the generation date is printed so a stale claim
  announces itself.
- **Advisor chat** sits on the team dashboard below the free precomputed transfer answer.

Pagination (25/50/100, default 50) on Predictions and Differentials. Global footer carries the
legal notices.

---

## 3. Do this next

**In order. The first item is the only one that matters until it's done.**

**See §12 for the reasoned version of this list.** The short form:

1. **DEPLOY, with the advisor switched off.** See §4 — four config values and a Dockerfile.
   No key means `/advise` reports unavailable and the UI says so; that is a supported state.
2. **Make the weekly precompute exit non-zero on a dropped fetch** (§4) before scheduling it.
3. **Get five people to build a squad at `/squad`.** Works today, preseason, no team id —
   user feedback is available now and has never been collected.
4. **Match page UI.** Backend complete since 2026-08-02, still no UI.
5. **Supabase + real quota + a live advisor key.** Auth, quota, payments are one project (§6).
4. Optional/parked: Tier-2 shot zones (§5), the one deferred animation (§10). The briefing
   eval harness (§7) is built; its live half runs the first time there's an API key —
   `make eval-brief LIVE=1`, which is also the first real exercise of the LLM path (§5).

---

## 4. Before deploy — the blocking list

| Item | Where |
|---|---|
| `NEXT_PUBLIC_SITE_URL` | everything currently emits `http://localhost:3000` into canonical URLs, OG tags, robots, sitemap |
| Contact email | `web/src/app/privacy/page.tsx` and `terms/page.tsx`, marked `[ADD CONTACT EMAIL BEFORE DEPLOY]` |
| Governing jurisdiction | `web/src/app/terms/page.tsx` |
| `FPLEDGE_CORS_ORIGINS` | defaults to `*` |

**Preseason reality:** the GW1 deadline is **2026-08-21**. Until then the FPL API exposes no
manager squads, so every real `/team/{id}` 404s and `/team/0` is the only working demo. The
market-λ path is also dormant until books post lines (~2 weeks pre-GW1).

**Known operational trap:** the weekly precompute can silently degrade. A dropped Football-Data
season fetch prints only `warn:` and still exits 0 — `fallback_fixtures` jumps 2→4 and the fit
quietly gets worse. **Give it a non-zero exit before scheduling it.**

**Brand risk, undecided:** "FPL Edge" uses FPL's own abbreviation and the Premier League word
mark. Common among third-party tools and mitigated by the disclaimers now in the footer,
metadata and terms — but not zero-risk. A distinct name is the only way to remove it entirely.

---

## 5. Things that don't work, and why

**No real model call has ever been made by anything in this project.** No `ANTHROPIC_API_KEY`,
no `anthropic` package, no `ant` CLI. `brief.py` and `advisor/agent.py` are both exercised only
against scripted clients. **The first real run may need a fix to the request shape** — though
the shapes were checked against current API docs on 2026-08-03 and were correct as written.
Install with `pip install -e ".[llm]"`.

`FPLEDGE_ADVISOR_STUB=1` runs the advisor against `advisor/stub.py`: the real loop and the real
tools, with scripted prose. Every number it reports is genuine; only the sentences are canned,
and the `stub` flag is carried through to the browser and shown as a banner. It proves the loop,
the tool layer and the UI — it proves nothing about whether a model reasons well. **Never set it
in production.**

**Understat fetch adapters fail, for two separate reasons** (both documented at the call site
in `ingest/understat.py`):

1. `soccerdata` reaches Understat through `tls_requests`, which downloads a 10.3 MB native
   library from GitHub with `urllib.urlopen(..., timeout=15)`. On a slow link it lands
   **truncated**, and reports `OSError: Failed to download the required TLS library`. Fix:
   fetch it with curl, verify the byte count against the GitHub API's `size`, drop it in
   `tls_requests/bin/`. Already done in this venv. In a container, bake it into the image.
2. With that fixed it still fails: Understat restructured. `getMatchData/{id}` now 404s and
   match pages no longer embed `shotsData`. Needs a newer soccerdata or a hand-written scraper.

Everything pure in that module (the identity join, shot zones) is tested and depends on neither.

---

## 6. The advisor — design decisions already made

**What it is.** `suggest_transfers` computes the best single move deterministically. It cannot
express a *constraint* — "keep Haaland", "no hits", "saving for a wildcard", "not a third
Arsenal player". Supporting those in the optimiser means a new parameter per constraint,
forever; the space of things a manager says is open-ended while the space of operations is
small and fixed. That asymmetry is the whole justification.

**The model plans, the tools compute.** Every number it can report comes from `AdvisorTools`,
the same engine behind the rest of the site. Structural, not checked — it has no way to produce
an xP itself. The tools also *enforce the rules* (budget, 2/5/5/3, max 3 per club, the −4 hit)
and return refusals with reasons rather than numbers, so the model self-corrects instead of
recommending something the game rejects.

**UX split — decided.** Auto-suggestion must **not** use the agent. "What's my best transfer?"
is already answered deterministically at precompute, free and cached; running an agent to
recompute it would cost ~9¢ for something you have. So:

- **Free / precomputed, shown to everyone:** *"Best transfer: X → Y, +1.4 xP net of hit."*
- **Paid / conversational:** the follow-ups, opened by starter chips beneath it —
  `But I want to keep X` · `What if I take a hit?` · `I'm saving for a wildcard` · `Review my squad`

The chips solve the blank-page problem *and* teach what the agent is uniquely good at. A user
typing "who's good this week" into an empty box gets an expensive answer they could read free on
Predictions.

**Cost — Sonnet 5, effort `medium`, estimated not measured:** ~$0.09 per 5-turn conversation
(~$0.06 at intro pricing through 31 Aug). Levers in order: prompt caching (prefix is identical
every turn, already wired), effort, model tier. `advise()` returns `usage` and `cost_usd` per
conversation — **replace these estimates with measurements as soon as anything real runs.**

**Quota — agreed:** free **2 / gameweek**, paid **10 / gameweek**, hard iteration cap **8**
rounds (already in code). Per-gameweek not per-month, because FPL is gameweek-shaped and a
monthly quota gets burned in week one. Check quota at conversation *start*, never mid-way. The
quota is a **fuse, not a usage target** — set where one user stops being profitable, not where
usage feels "reasonable", because a quota people actually hit generates churn from your best
users.

**Auth — decided: don't build it yet, and don't build it alone.** Quota needs persistent
per-user state and the app currently has no database at all. Auth and payments are the same
project (you need real accounts to attach a subscription to), so doing auth now and payments
later means building the identity model twice. When you do it: Supabase anonymous auth → a row
for quota → upgrade to a real account at checkout. For testing with a handful of people, a
shared password or an allowlist of entry ids needs no database.

**Not wired to an endpoint.** `advise()` raises without a client rather than degrading quietly —
an endpoint that costs money per call must never look like a working feature when it isn't.

---

## 7. The LLM work, and how to talk about it

Two features, one discipline: **the model never produces a number.**

- **Briefings** achieve it by *verification* — generate, then mechanically check every number
  against the fact pack it was given, at the precision written, scoped to the facts each
  sentence cites. Fails → retry with the reason → fall back to a deterministic template.
- **The advisor** achieves it *structurally* — the model can only obtain numbers by calling a
  tool, so there is nothing to verify.

**Techniques genuinely used** (and safe to claim): schema-constrained/structured output,
grounded generation with a programmatic verification gate, evidence-attributed claims,
deterministic fallback, bounded retry with error feedback, offline batch inference, tool use /
agentic loop with an iteration ceiling and per-conversation cost accounting.

**Do not claim:** RAG (there is no retrieval — the fact pack is *context injection*: small,
structured, fully known, nothing to select), fine-tuning, or production deployment.

**The best story here** is the bug found in the guard while testing it: checking numbers against
the *whole* fact pack let "41% down the left" through, because 41 happened to be that fixture's
clean-sheet probability. A value-based check cannot separate an *invented* number from a
*misattributed* one. Fix: scope each sentence to only the facts it cites.

**The eval harness is built** — `fpledge/eval/brief_eval.py` + `scripts/eval_brief.py`
(`make eval-brief`, add `LIVE=1` to generate for real). It has two halves, because the guard
has two failure directions and only one of them is obvious:

- **Injection (offline, no API key, in CI).** Corrupts briefings the guard already passed —
  digit drift, misattribution, arithmetic on two cited values, invented precision, phantom
  evidence keys — and counts what it catches. Known-bad *by construction from the fact pack*,
  never by asking `verify`, so it's a true recall number rather than the guard grading itself.
  **Measured 2026-08-03: 400/400 = 100% recall over 80 fixtures** (template-seeded, so the
  prose is formulaic — model prose is the harder corpus and needs the live half).
- **Live generation.** First-attempt pass rate, guard rejection rate, **retry-success rate**
  (the only test of whether feeding the rejection reason back actually works), fallback rate,
  a taxonomy of *why* the guard fired, and cost per gameweek. Never run — needs a key.

**The harness is discriminating, and here is the proof.** Swap `verify` for the pack-wide check
that predated the evidence-scoping fix and recall drops **100% → 60%**: misattribution goes
80/80 → **0/80**. That is the §7 story with a number attached — "a value-based check cannot
separate an invented number from a misattributed one" is now measured, not asserted.

Three things changed in `brief.py` to make this possible, all of which matter on their own:
`narrate()` takes an optional `trace` (production passes none); the failure modes are now
distinguishable (`api_error` / `parse_error` / `refusal` / `guard_rejected` — they were one
bare `except` that made a dead API key look like a 100% hallucination rate); and a
`stop_reason == "refusal"` check runs **before** reading content, since a declined request is a
successful response with an empty `content` array that would otherwise raise and be filed as
malformed output. `model`/`effort` are now arguments, which makes the harness an A/B rig —
`--model claude-haiku-4-5` answers the 5×-cost question with data.

---

## 8. Where the honesty positioning lives

This matters more than any feature; it's the product's only real differentiator.

- The model does **not** beat FPL's own xP (played-only per-GW Spearman ~0.33 vs 0.59). Say so.
- `recent.ep_next` (FPL's own projection) ships in the payload and is **deliberately never
  displayed** — one xP number on the site, ours.
- Ownership is `selected_by_percent`, a *proxy* for effective ownership. The risk band inherits
  that caveat and the UI states it.
- `low_coverage` (promoted/low-data clubs) are excluded from rankings, and the exclusion is
  labelled where it bites.
- Preseason zeros (`form`, `price_moves`) must read as **"not yet"**, never as "no form".
- The briefing ships its `fact_pack` alongside the prose so a reader can check every number.

---

## 9. Conventions worth knowing

- **Design handoffs** arrive in `design_handoff_*/` (gitignored) with a README of exact
  Tailwind. Implement with utilities and `lg:` breakpoints — never the prototype's inline
  styles or `ResizeObserver`.
- **`ruff check fpledge tests scripts` is red at ~138 errors on HEAD** and always has been. All
  new files pass clean; check per-file, not repo-wide, and don't treat the baseline as a
  regression.
- **ESLint** reports 8 pre-existing problems in `captain-compare`, `predictions-table`,
  `team-dashboard`, `theme-toggle`. Not from recent work.
- **Next dev-server gotcha:** after a response-shape change the fetch cache serves stale data.
  `rm -rf` the **absolute** `web/.next` path (shell cwd drifts into `web/`), then restart.
- **Cross-language coupling:** `rank.RISK_TIERS` cut points are printed as copy by
  `web/src/lib/risk.ts` `BAND_RANGE`. A test guards the pair. Change both or neither.

---

## 10. Motion

An audit (`find-animation-opportunities`) found the app had essentially **zero** motion — one
`transition`, one skeleton pulse, no easing tokens, no `prefers-reduced-motion` handling, and
no `:active` state anywhere. Four things survived the gate; three are implemented, in
`globals.css` under the MOTION banner:

1. **Sheet enter/exit** — mobile slides from the bottom edge and returns the same way, desktop
   scales from 0.96 in place. Entry is `@starting-style` (no JS); the exit needs deferred
   unmount, which is what `lib/use-dismissable.ts` is for.
2. **Press feedback** — `.press` on rows, pills, preset cards and pager buttons. Deliberately
   near-imperceptible (0.98 / 140ms) because these are pressed constantly.
3. **Skeleton → content** — `.enter` on the team dashboard bridges the one-frame snap.

**Deliberately NOT animated**, and it should stay that way: pagination page changes, the
fixture ticker's lens switch, and filter-driven list re-renders. All three move content the
user is in the middle of reading, which hinders rather than helps. This is a dense analytics
app; the failure mode here is motion, not the lack of it.

**Deferred — the formation swap** (`team-dashboard.tsx:44 applySwap`). Swapped players teleport
between pitch and bench, and a FLIP/layout transition would show the exchange. It is the only
item needing either a motion library or a careful manual FLIP / View Transitions implementation,
so it was left for a session where the dependency decision can be made deliberately rather than
unattended. Everything else in the audit is done.

---

## 11. Interface pass (2026-08-03)

A second review, against Apple's fluid-interface and design principles rather than the motion
audit in §10. The conclusion there still holds — this app earns very little *decorative* motion
— so nothing was added for its own sake. What was missing was **response**, not animation.

**Foundation, in `globals.css`:**

| Addition | Why |
|---|---|
| `.tap` | Grows the hit area ±8px with no layout change. A 28px close button stays 28px however much padding surrounds it. |
| `:where(…):focus-visible` ring | Zero-specificity default. The search input had `outline-none` and *nothing* replacing it; rows had a background tint too faint to locate. |
| `.chrome` / `.chrome-edge` | Translucent floating chrome with a soft scroll edge instead of a 1px rule. |
| `--nav-h: 48px` | Replaces `sticky top-[43px]`, which was a measurement of whatever the nav happened to be. |
| `t-display` / `t-title` / `t-label` | **Eleven** ad-hoc tracking values became three size-specific roles across 33 sites. `.07em` and `0.07em` both appeared — the tell that they were picked per-site, not from a scale. |
| `prefers-reduced-transparency`, `prefers-contrast` | Neither was handled; the app is built on `backdrop-filter`. |

**`components/sheet.tsx` (new)** — both sheets were near-identical copies, which is how they came
to agree on what didn't matter and differ on what did. The shell now owns focus-into/restore-on-
close, a Tab trap, body scroll lock, and `role="dialog"` + `aria-modal` — none of which either
copy had.

**`lib/use-sheet-drag.ts` (new)** — drag-to-dismiss on the mobile sheet. 1:1 tracking under
pointer capture, rubber-banding upward against the sheet's own top edge, momentum projection on
release (`(v/1000)·d/(1−d)`, `d = 0.998` — the exponential-decay form, not `v²/2a`), and a live
`DOMMatrix` read on grab so a sheet caught mid-spring-back is picked up where it visually *is*.
Touch only. **The grip's `touch-action: none` is load-bearing, not cosmetic:** the panel scrolls,
so the browser may claim a vertical drag before one `pointermove` arrives, and a claimed gesture
can't be taken back.

**Press feedback** reached the pitch tokens, bench tokens, sheet swap buttons, nav links, theme
toggle and the submit button — all of which previously had `hover:` only, i.e. **nothing at all
on the touch device the view is designed for**.

**Verified:** `tsc` clean, production build clean, all five routes render, every new class and
all three `prefers-*` branches present in the compiled CSS, ESLint unchanged at the same 8
pre-existing problems (§9).

**NOT verified — no browser driver in this session:** the drag gesture itself. The physics are
right on paper and the code paths typecheck, but nobody has pulled the sheet down. Do that first.

**Knowingly left alone:**

- **`text-[8px]` in `next3-strip`, `split-cell`, `fixture-ticker`** (and a `text-[7px]` FDR digit
  in `next3-strip`). Everything else at 8–9px went to 10px; these sit in 34px grid cells that
  were tuned around them, and both carry comments showing the size was already reasoned about.
  Raising them needs a visual check, not a find-and-replace. **It is still too small.**
- **Full `rem`/Dynamic Type conversion.** Every size is px, so browser text-size settings do
  nothing. This is the largest remaining typography gap and a genuinely big refactor.
- **Desktop sheets don't anchor to their trigger** — they scale from centre with no spatial
  relationship to the row that opened them.
- **No route to the team dashboard from the nav.** Once you leave `/team/{id}` there is no way
  back to it except the home page. That's a product call, not a design one.

---

## 12. Holistic review — 2026-08-04

Written at the end of a long working session, for whoever picks this up next. It is a review of
the whole project, not of the session.

### Where this actually is

Roughly **7,400 lines of Python** and **5,700 of TypeScript**, 258 tests, eight web routes, and
one thing it has never had: **a URL**. That imbalance is the single most important fact about
the project, and it has been true for three sessions running. The handoff has said "DEPLOY" as
item 1 since 2026-08-03 and the list of things built since then is longer than the list of things
blocking deploy.

**What is genuinely good, and rarer than it looks:**

- **A real from-scratch model.** Dixon-Coles by MLE, not a library call. A full scoreline matrix
  per fixture with everything downstream derived from it. That is the substance most portfolio
  projects of this shape don't have.
- **Validated, and validated honestly.** Walk-forward, leakage-guarded, scored against FPL's own
  projection, with the losses recorded. `/model` now publishes it.
- **A discipline that shows up in the code.** The numeric guard on briefings, tools-compute-not-
  the-model in the advisor, `low_coverage` exclusions, "not yet" instead of "no form" in
  preseason. These are the same instinct applied at six different layers.
- **Review-driven history.** Multiple real bugs caught by adversarial passes and written down.

**What is weak:**

- **No users, no deploy, no feedback.** Every design decision so far is a guess validated only
  by taste. That is fine for six weeks and dangerous at three months.
- **Preseason has hidden the hardest problems.** Nothing has been tested against live team news,
  price changes, a real deadline, or a weekly precompute that must not fail. The known silent-
  degradation trap (§4) is exactly the class of bug that only appears in production.
- **One person's taste, uncorrected.** Including mine, in the last two sessions.

### The three risks that actually matter

1. **Scope growth is outrunning shipping.** This session alone added a squad builder, a model
   page, a chat feature, an eval harness and a landing-page rewrite. Every one is defensible.
   Collectively they are three more sessions of not deploying. **The next session should add no
   features.**
2. **The name.** "FPL Edge" uses FPL's abbreviation and the Premier League word mark, and it is
   now the first thing on a page explicitly designed to be shared. Free to change today.
   Expensive once a link is in circulation. Decide before deploying, not after.
3. **The advisor is a cost surface with no durable quota.** The in-process limiter (§6) dies
   with the process and a second worker doubles the ceiling. It is a fuse, not a quota. Do not
   deploy the advisor with a real key until the Supabase work lands — or ship it with the key
   absent, which is a supported state and degrades honestly.

### What I'd do next, in order

1. **Deploy, with the advisor switched off.** Four config values and a Dockerfile (§4). The
   advisor is designed to be absent — no key means `/advise` reports unavailable and the UI says
   so. Everything else is a read from a JSON file. There is no reason this isn't live.
2. **Make the weekly precompute fail loudly** before anything schedules it. A dropped
   Football-Data fetch currently prints `warn:` and exits 0 while the fit quietly degrades.
   This is the one thing that will silently rot a deployed site.
3. **Name decision.** Ten minutes, and it stops being reversible the moment someone shares a link.
4. **Get five real people to build a squad.** The builder works today, preseason, with no team
   id — which means user feedback is available *now* and doesn't need the 21 August deadline.
   This is the highest-information, lowest-cost action available and it has never been taken.
5. **Then, and only then:** the Match Lab UI (backend complete since 2026-08-02, still no UI),
   Supabase + real quota + the advisor with a key, and the eval harness's live half.

### Things that are done but unproven

Listed together because they share a failure mode — they typecheck, they render, nobody has
used them:

| Thing | Unproven part |
|---|---|
| Sheet drag-to-dismiss | The gesture itself. No browser driver in any session so far. |
| Squad builder | Verified against the real 555-player pool in Node; never driven by a human. |
| Briefing guard | 100% injection recall — but on template-seeded prose, not model prose. |
| Advisor | Loop, tools and UI proven end-to-end via the scripted stub. **No real model call has ever been made, by anything, in this project.** |
| Model card | Numbers are real and freshly measured. The page has never been read by anyone but me. |


---

## 13. A validation bug, and what it changes (2026-08-04)

**The headline claim this project has made since 2026-07-26 was measured wrong.** Found while
searching for model improvements; the search is §14, this is the correction.

### The bug

`eval/fpl_backtest._subset_metrics` compared our projection against FPL's own. It did this:

```python
if sm == sm: sp_m.append(sm)     # ours: appended whenever ours was defined
if sf == sf: sp_f.append(sf)     # FPL's: appended whenever THEIRS was defined
```

Two averages over **different sets of gameweeks**, printed side by side as a comparison. The
community dataset does not carry FPL's `xP` for every gameweek — in 2025-26 it is populated for
**4 of 30**, an empty column for the rest. So our score averaged 30 gameweeks and FPL's averaged
4, and nothing in the output said so.

The MAE comparison was worse. FPL's error was taken across *every* record, 86% of which had
`xP = 0`, so most of that average was the distance from an empty column to reality. Our model
duly "beat" it.

### What the numbers actually are

Fixed: a gameweek counts only when both predictors are defined on it, MAE is computed on exactly
those records, and the card now reports `baseline_gws` so a thin comparison declares itself.
Primary season moved to **2024-25**, which carries the baseline for 27 usable gameweeks against
2025-26's 4.

| Played-only | Was reported | Corrected (2024-25, 27 GWs, 8,113 player-GWs) |
|---|---|---|
| per-GW Spearman | 0.338 vs 0.587 | **0.373 vs 0.581** |
| MAE | 2.148 vs 2.896 — *we win* | **1.995 vs 1.733 — we lose** |
| gameweeks we're closer in | 26/30 | **2/27** |

**The ranking gap was roughly right. The error claim was inverted.** "Lower MAE but worse
ranking", and the under-dispersion story built on it, was an artifact of comparing against
zeros. FPL's projection is better than ours on *both* measures.

### What had to change because of it

- `/model` no longer says we miss by less — it says FPL wins on both, and carries a section
  explaining that an earlier version got this wrong in our own favour. An honesty page that
  quietly restates a number is worth nothing.
- `scripts/build_model_card.py` defaults to a season with a real baseline and records how wide
  the comparison is.
- `ingest/vaastav.py` normalises an `AM` position code present on ~1.2% of 2024-25 rows, which
  is not an FPL position and raised `KeyError` mid-walk-forward.

### The lesson worth keeping

The bug survived four months and multiple review passes because **both branches looked
individually reasonable** — each guards a NaN, which is correct in isolation. What was missing
was the invariant that binds them: *these two numbers must describe the same gameweeks.*
Nothing asserted it, so nothing caught it. Any future baseline comparison should carry an
explicit coverage count next to it.

---

## 14. The search for edge (2026-08-04) — what was tried, what was found

`scripts/model_search.py`. The six earlier A/Bs each changed the model and re-ran the whole
walk-forward, which is why so few of them ran. This takes a cheaper axis: cache one walk-forward's
`(gw, element, my_xp, fpl_xp, actual, pos, minutes)` records, then score any number of
transformations without refitting anything. Rules it holds to — gameweeks split in half by time
so nothing is tuned on what it is judged by, and no monotone rescaling is tested, because
Spearman is rank correlation and cannot move under one.

Run it: `python scripts/model_search.py [season]` (defaults to 2024-25; `--refresh` re-walks).

### Result 1 — our model adds nothing to FPL's. Not a little. Nothing.

Blend weights fitted on GW9–21, scored on GW23–38:

| | test Spearman |
|---|---|
| ours alone | 0.383 |
| FPL alone | **0.601** |
| best blend (0.2 ours / 0.8 FPL) | 0.586 |
| rank-blend, z-blend, every weight | all between the two, monotone |

**The optimal weight on our model is 0.0 at every position** — GK, DEF, MID and FWD alike. Any
amount of our projection mixed into FPL's makes it worse. There is no orthogonal signal to
recover; whatever we know, they already know.

### Result 2 — our ranking is mostly "who plays", not "who returns"

Conditioning on minutes collapses us and not them:

| subgroup | ours | FPL |
|---|---|---|
| under 60 min | 0.033 | 0.298 |
| 60–85 min | 0.202 | 0.505 |
| 85+ min | 0.229 | 0.516 |

Among players we already know will play a full match, our ordering is close to noise. That is
the gap in one line, and it says the minutes model is carrying almost all of our signal.

### Result 3 — goalkeepers are the worst area, and it looks fixable

Per-position played-only Spearman: **GK 0.064** (FPL 0.438), DEF 0.300, MID 0.399, FWD 0.477.

It is not a degenerate prediction — within-gameweek spread of our GK xP is 1.36, against FPL's
1.66 — so the ordering is simply wrong. A likely cause is in `fpl_backtest`/`xpoints`: saves are
modelled as `opp_lambda × 3 × (x_minutes/90)`, i.e. proportional to expected goals conceded. That
sets clean-sheet points and save points against each other almost exactly — a good defence earns
the clean sheet, a bad one earns the saves — which flattens the ranking. Real save volume tracks
*shots faced*, which is not the same as goals conceded and is not in the model. **Fixing this
needs shots-against data**, which is the Tier-2 ingest that is currently broken upstream (§5).

### Result 4 — we are under-dispersed everywhere (real, but not the explanation)

Within-position standard deviations: ours 1.46–2.00, FPL 2.17–2.65, actual 2.76–3.45. Our
projections really are too tightly clustered. It is worth knowing for anything that reads the
*value* — captaincy margins, transfer deltas — but it cannot be the ranking gap, because
stretching a distribution monotonically leaves every rank exactly where it was.

### The strategic question this raises — for a human, not for me

§8 records a deliberate decision: FPL's own `ep_next` ships in our payload and is **never
displayed**, because there should be "one projection per player, ours". That was defensible when
the two were thought to be near-par. They are not. On the thing a manager actually wants — who
to pick — FPL's number is materially better, and we ship it and hide it.

Four options, none of them obviously right:

1. **Keep showing ours.** Consistent with the model card, which now says plainly that theirs is
   better. Costs the user accuracy in exchange for an explainable number.
2. **Show theirs.** Best for the user, and raises the obvious question of what the model is for.
3. **Show both.** Most transparent; two numbers per player is a real UX cost and invites
   "which do I trust?"
4. **Rank by theirs, explain with ours.** Our decomposition is the thing FPL genuinely does not
   provide — but the two disagree, so the explanation would not add up to the headline number.

My read: option 1 remains defensible **only because** `/model` now states the loss outright, and
the product's value was already re-based on tooling rather than forecasting. But this should be a
conscious choice, re-made now with the real numbers, not inherited from when the gap was thought
to be smaller.

### What is NOT worth trying again

- Blending with FPL's projection, in any space, at any weight, globally or per position.
- Anything justified by "the model is under-dispersed" that aims to improve *ranking*.
- LightGBM on single-gameweek points (already rejected 2026-07-27; nothing here changes that).

### What might still be worth trying

- **Saves from shots faced** (Result 3). The clearest mechanical defect found, in the position
  with the biggest gap. Blocked on Tier-2 ingest.
- **Set-piece and penalty duty as a forward-looking signal.** Skipped earlier as "xG already
  includes penalty xG" — true of *historical* xG, but a player who has just taken over penalties
  has no historical penalty xG and their future rate should reflect the duty, not the past.
- **A bonus-point model from underlying BPS components** rather than a per-90 bonus rate.

---

## 15. Where the edge actually is (2026-08-04)

§14 established that no combination of our model and FPL's beats FPL's alone. This asks the
next question — *what is FPL's number made of, and can it be reconstructed?* — and the answer
redirects the whole search. Scripts: `scripts/returns_model.py`, plus the oracle probes recorded
below.

### The target was re-posed first

The 2026-07-27 LightGBM attempt predicted a player's total points. That was the wrong target,
because it bundles a problem already solved with the one that isn't:

| | ours | FPL |
|---|---|---|
| predicting **who plays at all** | **0.744** | 0.710 |
| ranking returns among players who went 85+ min | 0.229 | **0.516** |

Our minutes model is *better than FPL's*. The entire deficit is ranking returns given a player
featured. So `returns_model.py` trains only on players who featured.

### Result: historical statistics cannot reconstruct FPL's number

Point-in-time rolling per-90s of every column the model had never touched — `threat`,
`creativity`, `influence`, `ict_index`, `bps`, `saves`, `expected_goals_conceded` — plus our own
xP, on a time-split test half:

| predictor | Spearman |
|---|---|
| ours (structured xP) | 0.334 |
| **FPL xP** | **0.562** |
| `threat` per 90 alone | 0.094 |
| recent points per 90 alone (pure form) | 0.130 |
| LightGBM on all unused columns + our xP | 0.256 |
| LightGBM *with FPL's xP handed to it as a feature* | 0.504 |

Every historical rate is near-worthless alone (~0.1). The learned model is worse than our
structured one, and it is worse than FPL's number even when given that number to work with —
it destroys signal rather than adding any. **That is the third independent null for machine
learning on this problem.** Stop trying.

### Then: how much skill is even achievable?

Oracles that cheat, as an upper bound:

| predictor | Spearman |
|---|---|
| ORACLE — each player's true season points-per-appearance | 0.421 |
| ORACLE — actual minutes played in that gameweek | 0.430 |
| ORACLE — true season rate × actual minutes | 0.553 |
| ORACLE — true season rate + our fixture model (rank-blended) | 0.442 |
| **FPL xP** | **0.571** |

**FPL's projection beats an oracle that knows both the player's true season-long scoring rate
and how many minutes they actually played.** A perfect player-quality estimate combined with our
fixture model reaches 0.442 and still loses by 0.13.

So what FPL has is not player quality, and not fixture difficulty. Both of those are bounded
above by numbers we just measured, and neither gets there. It is **match-level forward-looking
information** — who is starting, who is carrying a knock, who is being rested — which no
historical statistics table contains and no model of the past can recover.

### The one caveat that cuts in our favour

**The backtest is handicapped against us and always has been.** Production applies
`availability_factor` from the live bootstrap (injury status, `chance_of_playing_next_round`).
The historical dataset carries no such column, so `validate_xp` runs a version of our model with
availability switched off — while FPL's `xP`, recorded at the time, had that information baked
in. The published 0.373 therefore understates the shipped model by an unknown amount.

This is not an excuse and must not be used as one: the direction and rough size of the gap are
not in doubt, and the fix is to measure it, not to claim it. **Highest-value validation work
available:** capture `chance_of_playing_next_round` weekly from now on so that a future backtest
can run availability-on and quantify what it is worth. That data does not exist retroactively —
if it isn't captured starting now, this question stays unanswerable for another season.

### What this means for data sources

The evidence points in one direction, and it is not "more history".

**Worth pursuing — player prop betting odds.** Anytime-goalscorer prices are precisely the
missing quantity: a market-clearing probability that a specific player scores in a specific
match, which already incorporates the team news, rotation intelligence and sharp money that the
oracle probes say we are missing. It maps directly onto the model too — the anytime-scorer
probability substitutes for `goal_share × team_lambda`, the single largest term for attackers.
It also solves the minutes problem for free, because a player expected to be benched is priced
long. Two honest obstacles: **historical prop data for backtesting is expensive and scarce**, so
this could be built forward but not validated before committing; and it is a live weekly fetch
with a real failure mode next to a precompute that already degrades silently (§4).

**Worth pursuing — expected lineups / team news.** The same information, from the other
direction and much cheaper. Starts with the free version: capture FPL's own availability fields
weekly, as above.

**Not worth pursuing.** More historical statistics in any form, finer xG decomposition,
Understat shot zones *for this purpose* (they remain interesting for the Match Lab), and any
further machine learning on single-gameweek points. Three nulls is enough.

**And the honest option that should stay on the table:** stop competing on projection. The
oracle probes suggest a genuinely good single-gameweek projection needs inputs this project is
unlikely to obtain cheaply. The tooling — true split FDR, the optimiser, squad health, the
builder — has no equivalent in FPL and does not depend on winning this fight.

---

## 16. The benchmark was contaminated. We beat FPL. (2026-08-04)

**Supersedes §13–§15's conclusion.** Everything in those sections was measured against a column
that is not a forecast. The mechanics were right; the thing being compared to was not.

### What the `xP` column actually is

Upstream's own README, verbatim:

> The `xP` column in `gws/merged_gw.csv` is sourced from the FPL bootstrap-static API's
> `ep_this` field.
>
> The scraper runs **after** each gameweek ends, so if FPL updates `ep_this` post-match, the
> scraped value will contain information that was not available to managers before the deadline.
>
> If you are training ML models on this dataset: treat `xP` as potentially post-match. Either
> apply `shift(1)` within each `element` group, or exclude the column entirely.
>
> Using it unshifted as a feature to predict same-GW `total_points` has been observed to cause
> severe lookahead bias.

And the mechanism, from the same file: **live `ep_this` correlates ~0.98 with `form`.** FPL's
projection is essentially a function of its rolling points average — and that average absorbs a
gameweek's points the moment the gameweek ends. A value scraped afterwards has therefore already
seen the result it is being asked to predict.

### Confirmed independently, before the README was found

| test | result | reading |
|---|---|---|
| `xP(N)` → points(N) | 0.571 | suspiciously high |
| `xP(N)` → points(N+1) | 0.311 | a real forecast would not fall this far |
| `xP(N-1)` → points(N) | 0.290 | what it is worth as an actual forecast |
| `xP(N)` → goals *minus* xG (pure conversion luck) | **−0.018** | it does **not** know match detail |
| `xP(N)` → yellow cards | **−0.033** | nor unforecastable events |

The last two matter: the leak is not the match, it is the **points total** entering the form
average. Precisely what the README's 0.98 correlation predicts. It also explains the result that
first raised suspicion — the unshifted column beats a hindsight oracle that knows a player's true
season scoring rate *and* their actual minutes (0.571 vs 0.553). Nothing that forecasts can do
that. Something that has already seen the answer can.

### The corrected comparison

`ingest/vaastav.py` now emits `fpl_xp_prev` (the projection as it stood before the deadline) and
`eval/fpl_backtest.py` scores against that. Three cases are kept distinct — key absent means a
legacy caller and sets `baseline_clean=False`; key `None` means a player's first gameweek and the
row is skipped rather than scored against an implicit zero; a number is used.

2024-25, 30 gameweeks, 21,886 player-gameweeks:

| played-only | ours | FPL (clean) | FPL (as-scraped) |
|---|---|---|---|
| per-GW Spearman | **0.374** | 0.299 | 0.568 *(contaminated)* |
| MAE | **2.013** | 2.244 | — |
| all-players Spearman | **0.685** | 0.608 | 0.757 *(contaminated)* |

**We beat FPL's own projection on every measure**, by about +0.075 Spearman.

### What this invalidates

- **"The model does NOT beat FPL's xP"** — the project's central positioning since 2026-07-26,
  in `PROJECT.md`, this handoff, the README and (until today) the site. It was never measured
  against a forecast.
- **§14's "our model adds nothing to FPL's"** — the optimal-blend-weight-of-zero result was
  measured against the contaminated column, which of course dominates: it has seen the answer.
  **Rerun `scripts/model_search.py` against `fpl_xp_prev` before trusting any of it.**
- **§15's oracle framing** — the ceiling probes stand on their own (they never used `xP`), but
  "FPL beats a hindsight oracle, therefore they have match-level information we lack" was the
  wrong inference. They beat the oracle because they had already seen the gameweek.
- **§15's conclusion that historical statistics cannot reconstruct FPL's number** — true, and now
  unsurprising: no historical feature can reconstruct a value containing the outcome. That null
  says nothing about whether historical features are useful.

### What still stands

- The `_subset_metrics` coverage bug (§13) was a real, separate bug and its fix is still correct.
- The LightGBM nulls stand — those compared against our own structured model, not against `xP`.
- The minutes-vs-returns diagnostic stands in shape, though the FPL side of every number in it
  needs recomputing against the clean baseline.
- The oracle ceilings stand: player-quality-oracle 0.421, quality × actual-minutes 0.553. Our
  0.374 against those is a fair reflection of how hard single-gameweek prediction is.

### The lesson

Two measurement bugs in one day, both in the same direction: **the comparison was wrong, not the
model.** The first (§13) flattered us, the second flattered FPL, and neither was visible in code
that read correctly line by line. What was missing both times was a check on the *meaning* of the
thing being compared to — coverage in one case, timing in the other.

Any future benchmark against an external number must answer, in writing, before it is trusted:
**when was this value recorded, relative to the event it predicts?**

---

## 17. Collecting our own data — start 2026-08-21

`scripts/snapshot.py` / `make snapshot`. Written 2026-08-05, before the season starts, because
of what §16 found.

### Why

§16 established that the community dataset's `xP` is not a forecast — it is scraped after the
gameweek and absorbs the result through FPL's `form` average. The corrected benchmark works by
shifting that column back a week, which is honest but imperfect: it takes FPL's snapshot from
just after the *previous* gameweek, so it misses whatever they learn in the days before the next
deadline. FPL is being judged on a slightly stale version of itself.

Capturing our own removes the guesswork. A value this script writes is unambiguously
pre-deadline, because it is written before the deadline and stamped with how long before.

Two things become possible, and **both are lost forever for any week the capture doesn't run**:

1. **An honest benchmark, permanently.** FPL's `ep_next` recorded against the deadline it
   applies to. No shifting, no reconstruction, no argument.
2. **Availability in the backtest.** `chance_of_playing_next_round`, `status` and `news` live
   only in the live bootstrap — no historical dataset carries them. Production already uses them
   to cut an injured player's projection; the backtest cannot, so **every validation number this
   project has published describes a handicapped version of the shipped model.** A season of
   snapshots makes that measurable for the first time.

The FPL API serves only the present. There is no back-fill.

### What it does

Captures `bootstrap-static` (every player: `ep_this`, `ep_next`, `form`, `status`,
`chance_of_playing_*`, `news`, price, ownership, ICT components, BPS — plus events and teams) and
`fixtures`. Both land immutably under `data/raw/` partitioned by ingest timestamp, so a re-run
never overwrites an earlier capture. Each run appends one line to
`data/raw/snapshot_index.jsonl` recording when it ran, which gameweek it was for, how many hours
before the deadline, and how many players were flagged — so "what do we have" never means walking
the partition tree.

### Running it

```
0 */6 * * *  cd /path/to/repo && .venv/bin/python scripts/snapshot.py --if-near-deadline
```

`--if-near-deadline` exits without capturing unless a deadline is inside `--window` hours
(default 12), so a frequent cron yields roughly one useful snapshot per gameweek. Omit the flag
to force one. **Aim for 2–4 hours before the deadline** — late enough that team news has landed,
early enough that it is still a forecast.

Verified against the live API on 2026-08-05: found the GW1 deadline (2026-08-21 17:30 UTC),
captured 568 players, 527 already carrying a non-zero `ep_next`, 60 flagged. Four tests cover
deadline selection, because a snapshot filed against the wrong gameweek looks like evidence and
is not — the exact failure mode this whole effort exists to eliminate.

### What to do with it, once a season exists

1. Re-run the validation with a **real** pre-deadline FPL baseline and replace §16's shifted
   figures. That settles the comparison permanently.
2. Run the backtest with availability **on** and quantify what it is worth. This is the number
   nobody has ever been able to compute.
3. Re-run `scripts/model_search.py` against the clean baseline — §14's "our model adds nothing
   to FPL's" was measured against the contaminated column and is not to be trusted.
4. Re-examine whether the site should still hide FPL's `ep_next` (§8, §14). The reasoning
   changes now that we are ahead rather than behind.

### Worth adding later, not now

Player prop odds (anytime goalscorer) remain the most promising external source — they price
exactly the forward-looking information no historical table carries. But **historical props are
scarce and expensive**, which means a prop-based model could be built forward and not validated
before committing. Snapshotting is the cheaper move and it starts paying immediately. Revisit
props once there is a season of our own data to test against.

---

## 18. Understat is fixed, and what the saves model did with it (2026-08-05)

### The Tier-2 blocker was one request header

§5 said `getMatchData/{id}` "now 404s" and that Tier-2 was blocked upstream. Half right, and the
wrong half was the actionable one.

The match page really did stop embedding `shotsData` — that part is true and it is what breaks
every scraper written against the HTML, `soccerdata` 1.9.1 included. But `getMatchData/{id}` is
alive: it is what the site's own `match.min.js` calls, and it answers **404 to a plain GET and
200 to the same GET carrying `X-Requested-With: XMLHttpRequest`**. An unadorned request gets a
response indistinguishable from a deleted endpoint, which is how it was misread.

`ingest/understat.py` now talks to the JSON endpoints directly: `getLeagueData/{league}/{season}`
for a season's teams, players and 380 fixtures in one call, `getMatchData/{id}` for shots and
rosters. Verified live — 20 teams, 562 players, 380 fixtures, 9,878 shots for 2024-25.

Two consequences worth keeping:

- **No browser impersonation is needed.** The project's own honest User-Agent gets 200s. There is
  no Cloudflare challenge and no TLS fingerprint check on these endpoints, so the `tls_requests`
  native-library saga in §5 was *soccerdata's* transport requirement, never Understat's.
- **`soccerdata` is off the dependency list.** It was there for this module alone.

### The pitch was mirrored, and nobody had checked

`Y_ZERO_IS_LEFT` was `True`, with a comment saying it **must** be verified before anything was
labelled "left" to a user. It never was, and it was backwards.

The check is self-contained, which is why it now lives in the module: Understat's roster
`position` codes encode a side (`AML`/`AMR`, `DL`/`DR`, `ML`/`MR`, `FWL`/`FWR`). Take every player
whose codes are consistently one-sided and who took 8+ shots, compare to their mean shot Y:

| | n | mean Y | consistent |
|---|---|---|---|
| left-coded | 37 | 0.572 | 33/37 above 0.5 |
| right-coded | 33 | 0.436 | 29/33 below 0.5 |

**Low Y is the attacking team's right.** Exactly the silent flip the original comment feared —
every team's attack mirrored, every number still plausible. Re-run this probe whenever the
upstream convention is in doubt; it needs no outside knowledge of who plays where.

### What shot zones can and cannot support

Shot **origin** is ~80% central for every team, because that is where shots are taken regardless
of which flank the move came down. The only varying signal is the left/right split of the
remaining fifth, and at 150 matches **only 34% of the observed between-team spread is real** —
the rest is sampling noise. A full season puts noise sd near 0.037 against a true between-team sd
of ~0.057.

So it is a real tendency and a weak one, and it is **not** Opta's "attacks down the left", which
is built from possession chains. A better proxy that costs no new data: every shot carries
`player_assisted`, and the roster codes give that assister's side — assist-chain-by-channel is
much closer to "where the attack came from" than shot XY.

### Saves from shots faced — measured, and only half of it worked

§14 called this the clearest mechanical defect in the model. `x_saves = opp_lambda * 3 *
(x_minutes/90)` makes saves proportional to expected goals conceded, so clean-sheet points and
save points move against each other and cancel.

**The feature was validated before anything was built on it.** Understat `SavedShot` counts
against FPL's own recorded saves, 758 keeper-matches: Pearson **0.968**, 90.6% exact agreement,
97.5% within one save.

Two full walk-forwards, 2024-25, 30 gameweeks, clean baseline:

| | baseline | saves-from-shots | p |
|---|---|---|---|
| GK MAE | 2.4648 | **2.3282** | 8.5e-09 |
| GK per-GW Spearman | 0.0711 | 0.0893 | **0.40 — not significant** |
| all played MAE | 2.0107 | 2.0017 | 1.3e-08 |
| DEF / MID / FWD | unchanged | unchanged | — |

**Accuracy improves significantly. Ranking does not** — 13 of 30 gameweeks improved, 17 got
worse, and the mean gain rides on a few large ones. A hybrid taking the opponent factor from the
engine's fixture λ is worse (MAE 2.3375, Spearman back at baseline): the opponent's season-long
save-forcing rate beats the engine's view of the specific fixture, because λ predicts goals and
this term needs shots on target.

**§14's per-position table needs the §16 treatment.** It reported GK 0.064 against FPL's 0.438
and called it the model's biggest positional deficit. Against the clean pre-deadline baseline FPL
manages **0.115**. Single-gameweek goalkeeper ranking is near-noise for everyone; 0.438 was the
contaminated column again.

**Not wired to production.** Default is still `saves_mode="lambda"`; `xp_table.py` is untouched.
Turning it on means a weekly Understat fetch beside a precompute that already degrades silently
(§4). Do the loud-failure work first, then decide — the gain is a MAE improvement on one position
with no ranking gain, which does not by itself justify a new live dependency.

### Do the Understat features improve ranking? No — and this null is clean

§15 concluded that historical statistics cannot reconstruct FPL's number, but §16 voided the
reasoning: that was measured against a column containing the outcome, so it said nothing about
whether historical features are useful. This re-asks the question properly, against the clean
baseline, with features the project has never had — `xGChain` and `xGBuildup` in particular have
no FPL equivalent.

Point-in-time rolling per-90s, 2024-25, 7,168 played player-gameweeks over 30 gameweeks.

**1. Marginal — each feature alone against actual points:**

| our structured xP | xG | xGChain | xA | shots | key_passes | xGBuildup |
|---|---|---|---|---|---|---|
| **+0.331** | +0.134 | +0.130 | +0.123 | +0.124 | +0.114 | −0.017 |

**2. Orthogonal — and this is where the naive version of the test lies.** The obvious check is
whether a feature correlates with `rank(actual) − rank(our xP)`. It does, strongly and
negatively, for almost everything. That result is an **artifact**: rank residuals are bounded by
construction, so the player we rank first can only move down and the player we rank last can only
move up. Any feature correlated with our xP inherits a negative correlation for purely mechanical
reasons — and every feature here is correlated with our xP, because our xP is built from xG and
xA. Reported as-is it would have looked like a large exploitable bias.

The correct test is a partial correlation with our xP held constant: *among players we already
rate equally, does this feature separate them?*

| feature | partial r | p | within DEF / MID / FWD |
|---|---|---|---|
| key_passes | +0.068 | 0.0003 | all p > 0.08 |
| shots | +0.058 | 0.0024 | all p > 0.36 |
| xGChain | +0.056 | 0.0033 | all p > 0.28 |
| xA | +0.056 | 0.0009 | all p > 0.22 |
| xG | +0.051 | 0.0037 | all p > 0.13 |
| xGBuildup | −0.001 | 0.96 | — |

Significant pooled, tiny, and **it disappears within position** — every per-position effect is
insignificant and roughly a third the size. The pooled signal is largely *between* positions:
the features proxy for what position a player plays, which the model already knows.

**3. Conversion — time-split, weights fitted on GW9–23 and scored on GW24–38:**

| model | test Spearman | vs xP alone |
|---|---|---|
| **our xP alone** | **0.3550** | — |
| xp + xGChain | 0.3376 | −0.017 |
| xp + xGBuildup | 0.3267 | −0.028 |
| xp + chain + buildup | 0.3269 | −0.028 |
| xp + all six | 0.3004 | −0.055 |
| Understat features only | 0.1032 | −0.252 |

**Every combination is worse out of sample.** A linear rank blend, deliberately — §15 recorded
LightGBM destroying signal on this problem three times, and the partial correlations above bound
what *any* model could extract regardless of its capacity.

**This is the fourth null, and the first one that stands on its own.** The three in §14–§15 were
measured against the contaminated column and were void. This one uses the clean baseline, new
features, and a test that survives its own artifact check. Historical per-player statistics —
including ones FPL does not publish — do not improve our ranking of players who feature.

**So the Match Lab is the right home for this data**: it is genuinely interesting to *read* and
does not predict. Use it for content and matchup context, not as model features.

Caveats worth carrying: one season; 94.3% identity-join coverage with the miss skewed toward
mid-season transfers; and this tests features *added to* our xP, not a ground-up model built on
them.

---

## 19. Where the model can still improve (2026-08-05)

A survey of the remaining options — different engine, different features, different data —
measured rather than argued. **The headline: one modelling change works and it is small, and the
thing that actually matters is not a model at all.**

### The number that should drive prioritisation

`validate_xp(oracle_minutes=True)` replaces the minutes model with the minutes actually played.
It cheats; that is the point. 2024-25, played-only per-GW Spearman:

| configuration | played | all players |
|---|---|---|
| shipped | 0.3758 | 0.6866 |
| + xG-fitted engine | 0.3878 | 0.6895 |
| **+ xG engine + perfect minutes** | **0.5562** | **0.8285** |
| *(FPL clean baseline)* | *0.2993* | *0.6077* |

**Perfect team news is worth +0.168. The best modelling change found is worth +0.012.** Fourteen
to one. And +0.168 is a LOWER bound — goal and assist shares are allocated before the oracle
substitutes, so an attacker's largest term still runs on predicted minutes.

Everything below is inside the small gap. The large one is bought with data.

### What worked: fit the engine on xG, not goals

The practitioner consensus is that xG estimates team strength better than goals. The canonical
reference for combining it with Dixon-Coles (statsandsnakeoil, 2018) says outright that it never
tested the claim — "I would like to put it to the test" — so this does.

Mechanically it is a substitution: the likelihood already uses `gammaln(y+1)`, the continuous
generalisation of `log(y!)`, and that term is constant in the parameters, so feeding it
non-integer xG leaves the MLE valid.

| season | goals | xG | delta | p | gws better |
|---|---|---|---|---|---|
| 2024-25 | 0.3758 | 0.3878 | +0.0120 | 0.0015 | 20/30 |
| 2023-24 (out of sample) | 0.3714 | 0.3770 | +0.0057 | 0.076 | 18/30 |
| **pooled** | | | **+0.0088** | **0.0003** | **38/60** |

95% CI **[+0.0042, +0.0135]**. Replicated in direction on a season no parameter was chosen on,
though the out-of-sample effect is half the size and only marginal on its own.

**The control matters.** Fitting on xG silently disables Dixon-Coles' tau correction, whose masks
key on exact integer scorelines — so the comparison is really DC-on-goals against Poisson-on-xG.
Re-running goals with `+1e-9` added (identical likelihood, masks stop matching) isolates it: **tau
is worth −0.0002.** The whole gain is the xG. As a side finding, the tau correction is worth
nothing to FPL player ranking, whatever it does for exact-scoreline betting markets.

**npxG is worse than xG** (+0.0097 in 2024-25, +0.0008 in 2023-24 — not replicated). Stripping
penalties removes real signal, not noise.

Not wired in: it needs a weekly Understat fetch beside a precompute that still degrades silently
(§4), same trade as the saves model in §18, and it is small next to the team-news number.

### What did not work

- **Understat player features** (`xGChain`, `xGBuildup`, `key_passes`, shots, xG, xA) — §18. Tiny
  pooled partial correlations that vanish within position; every out-of-sample blend worse than
  our xP alone. Fourth null, first one measured against a clean baseline.
- **Saves from shots faced** — §18. Significantly better goalkeeper MAE, no ranking gain.
- **npxG** — above.

### The ranked list, with the reasoning attached

1. **Team news / expected lineups.** Worth up to +0.168, an order of magnitude beyond anything
   else. The free version is already running: `scripts/snapshot.py` captures
   `chance_of_playing_next_round`, `status` and `news` weekly from 2026-08-21, and **production
   already applies `availability_factor` while the backtest cannot** — so every published number
   understates the shipped model by an unmeasured amount. A season of snapshots makes that
   measurable and is the precondition for judging anything else here.
2. **Paid expected-lineups feed.** Sportmonks advertises 84% EPL accuracy pre-kickoff. Now has a
   price attached: a fraction of +0.168. Worth revisiting once snapshots quantify what the free
   FPL availability fields already deliver — buy the gap, not the whole thing.
3. **xG-fitted engine.** +0.0088, replicated, ready. Cheap, but carries the same weekly-fetch
   operational cost as everything else Understat-based, so it should land after the precompute
   fails loudly.
4. **Set-piece and penalty duty as a forward-looking signal.** Still untested and still the best
   remaining *feature* idea (§14). Historical xG cannot express "took over penalties last week";
   `playermeta.py` already parses the order fields and is explanatory-only today.
5. **Player prop odds.** Unchanged from §15: prices exactly the forward-looking information no
   historical table carries, and historical props remain scarce and expensive, so it can be built
   forward but not validated before committing.

### What is now firmly closed

More historical per-player statistics, in any form, from any source. That is four independent
nulls, and §18's was measured against the clean baseline with features FPL does not even publish.
The model's remaining error is not in what it knows about the past.

---

## 20. Working the §19 list, 1 to 5 (2026-08-05)

Each item measured or built rather than argued. Two produced code, two produced nulls, one
overturned a standing assumption about cost.

### 1 & 2 — team news: what each grade of it is actually worth

§19's +0.168 for perfect team news is not purchasable. Graded into things that are:

| what you know | played-only | all players |
|---|---|---|
| model minutes (shipped) | 0.3878 | 0.6895 |
| the STARTING XI | 0.5252 | 0.6947 |
| who APPEARS | 0.3906 | 0.8194 |
| EXACT minutes | 0.5562 | 0.8285 |

The two columns disagree, and that is the useful part. For ranking players who feature, knowing
the eleven is **82% of the whole prize** and knowing merely who appeared is worth nothing — that
is what "played-only" already conditions on. Across the full pool it inverts: knowing who appears
is worth +0.130 and knowing the eleven almost nothing, because the dominant error there is
projecting points for players who never get on.

**Our minutes model already names the starting XI at 78.3%** (5,024 of 6,413 slots, point-in-time).
Graded by feed accuracy:

| feed accuracy | played-only | all players |
|---|---|---|
| 78.4% (ours today) | +0.0431 | −0.0725 |
| **84% (Sportmonks' EPL claim)** | **+0.0671** | **−0.0513** |
| 90% | +0.0874 | −0.0295 |
| 100% | +0.1374 | +0.0052 |

So a paid feed is worth about **+0.067 on who-to-pick, not +0.168** — and naive integration makes
all-player ranking *worse*, because replacing the model wholesale commits ~16,000 non-starters to
a crude bench profile the continuous model handles better. A real integration would blend, so the
truth sits between the columns. Smaller and more conditional than §19 implied.

**A rejected idea, recorded because it looks obviously right.** The feed-at-our-own-accuracy row
gaining +0.043 suggests the gap is sharpness, not accuracy — our model hedges a nailed-on starter
and a rotation risk into the same 60–75 minute band. So `sharpen_minutes` takes our own top eleven
and applies the empirical starter profile: same information, discretised, no new data. **It loses**
(−0.0062 played, −0.0889 all). Committing to an XI you get right 78% of the time amplifies your
own errors; the continuous model is the better description of real uncertainty.

**Built:** `fpledge/eval/snapshots.py` reads pre-deadline captures back, and
`validate_xp(availability=...)` finally lets the backtest apply the `availability_factor`
production has always applied. Writing its test **found a real bug** — the first version applied
availability *after* `rate_shares`, so a ruled-out player scored zero appearance points while
keeping a full share of his team's attack. Production has the order right; a backtest that
disagrees measures a model nobody ships.

### 3 — the xG-fitted engine, now a supported path

`ingest/understat.substitute_xg(matches, understat_fixtures)` returns engine-ready matches plus a
coverage report. Verified on real data: 380/380 joined, all twenty teams mapped. The join needs
the date — each pairing happens twice a season, so matching on teams alone attaches the reverse
fixture's xG to half of them, plausibly. Partial coverage is reported rather than logged, because
part-xG-part-goals is a different model on different seasons.

### 4 — set-piece duty: real signal, does not convert

§14's last untested idea, and the argument for it is good: our xG per 90 already contains
historical penalty xG, so the "it double-counts" objection is right about the past and silent
about the future. Three duties built point-in-time from Understat — penalties (83 events all
season), direct free kicks (269), corner delivery via `player_assisted` on corner shots (1,619).

Partial correlation with points, our xP held constant:

| duty | all players | p | among players WITH the duty | p |
|---|---|---|---|---|
| penalty | +0.0045 | 0.64 | **+0.1575** | **0.0013** |
| freekick | +0.0022 | 0.80 | +0.0183 | 0.61 |
| corner | +0.0031 | 0.77 | −0.0203 | 0.30 |

**Penalty duty carries genuine signal among takers.** It still does not convert. A rank blend is
worse (−0.0095) for a mechanical reason — 94% of rows are zero, so `rankdata` collapses them into
one tied block and shuffles every non-taker. So it was retried the way a model would do it, as a
targeted additive bonus `xp' = xp + k·pen_share` that moves only takers: train improves
monotonically to k=1.5, **test is flat** (peak +0.0003 at k≈0.5), and choosing k honestly on train
gives **−0.0006**. Textbook overfitting on a sparse feature.

The reason is arithmetic. At 0.22 penalties per match, a designated taker's expected penalty value
is ~0.1 xP per gameweek — below the noise floor of single-gameweek scoring. **Fifth null.**

### 5 — player props are NOT scarce or expensive. §15 was wrong about this

§15 parked props because "historical props are scarce and expensive, which means a prop-based
model could be built forward and not validated before committing." That is no longer true, and it
was the only thing keeping this off the list.

[The Odds API](https://the-odds-api.com/historical-odds-data/) carries historical **player props
from 3 May 2023** at 5-minute snapshots, on every tier including free. Historical additional
markets cost 10 credits per market per region per event. Three EPL seasons is 1,140 events ×
10 credits = **~11,400 credits — one month of the $30/20K tier.**

So the whole "cannot validate before committing" objection collapses to roughly **$30 and a
weekend**. And props are strategically better than they look: an anytime-goalscorer price is a
market-clearing P(scores) that already embeds team news, so a benched player is priced long. It is
a way to buy a share of the +0.168 team-news prize *and* a quality estimate in one number, from a
source with no 84%-accuracy ceiling.

**This is now the highest-value untested idea in the project**, ahead of the lineups
subscription, and it is cheap enough to settle rather than argue.

### Revised order

1. **Buy one month of historical props and backtest them.** ~$30, three seasons, settles the
   largest open question. Was parked on an assumption that is no longer true.
2. **Snapshots from 2026-08-21.** Unchanged, free, cannot be backfilled, and the plumbing to
   consume them now exists.
3. **xG engine.** +0.0088, replicated, ready — after the precompute fails loudly.
4. **Expected-lineups feed.** +0.067 on who-to-pick, negative on all-players without blending.
   Revisit once snapshots show what the free FPL availability fields already deliver.
5. **Nothing else on the modelling side.** Five nulls now: recency-xG, returns-bonus, LightGBM
   (×3), Understat player features, set-piece duty.

---

## 21. Free routes to market data, and whether prediction markets help (2026-08-05)

§20 said props cost ~$30 to validate. Asked whether that is avoidable, three free routes exist and
one of them was already sitting in the repo.

### The free market signal we already had — and it works

`validate_xp(fixture_lambdas=)` and the production precompute both prefer market-implied lambdas
over the engine's. **That preference had never been scored on FPL player ranking**, only on match
outcomes, and it could not be: `parse_csv` carried the closing 1X2 triple but not the over/under
2.5 prices, and `market_lambdas` needs both — 1X2 fixes supremacy, O/U fixes total goals. The
`_ou_odds` helper existed and was wired only into the live path. So the historical half of a
shipped feature was unmeasurable by construction.

Two fields later, 2024-25 played-only per-GW Spearman:

| engine | played | vs shipped | p |
|---|---|---|---|
| goals (shipped) | 0.3758 | — | — |
| goals + market λ | 0.3853 | +0.0095 | 0.017 |
| **xG (§19)** | **0.3878** | **+0.0120** | **0.0015** |
| xG + market λ | 0.3853 | +0.0095 | 0.017 |

**The market-lambda preference is vindicated** against the shipped engine — assumed until now.
**And our xG-fitted engine already matches the market** (−0.0025, p=0.42, indistinguishable). Free
Football-Data closing odds, free Understat xG, and the two land in the same place.

The last row is identical to the second because `validate_xp` bypasses the engine entirely for any
fixture carrying a market lambda; at 380/380 coverage the engine is never consulted. Production
coverage is partial (books post lines ~2 weeks out), so production is a real hybrid — do not read
that row as "market and xG cancel out".

**This narrows the props case usefully.** If a team-level market view adds nothing over our own xG
engine, props are not worth buying because "the market knows the fixture better". They are worth
buying for the two things they uniquely carry: the **player-level split** of a team's goals, and
**team news priced in by construction** — a benched player is priced long, which is a share of the
+0.168 prize from §19.

### Free routes to props

| route | cost | what you get | catch |
|---|---|---|---|
| **The Odds API, forward capture** | **free** | anytime-goalscorer weekly from now | ~10 credits/gameweek against a 500/month free tier — fits ten times over. Builds history from zero, same bet as `snapshot.py` |
| **The Odds API, historical** | free, slowly | 50 events/month on the free tier | 380-match season ≈ 8 months. A 150-match sample for a first read ≈ 3 months, or $30 buys it now |
| **Betfair Exchange historical** | **free** | Basic tier, 1-minute last-traded price, back to 2016 | **no volume field** — and an illiquid last-traded price is not a market-clearing probability, so the free tier strips exactly what you would need to tell the two apart. Whether goalscorer markets are downloadable on Basic is NOT confirmed in public docs; it needs a Betfair account and ten minutes to check |

The honest recommendation: **start the free forward capture now**, alongside the snapshot cron, for
the same reason — it cannot be backfilled and it costs nothing. Buy the historical month only if
you want the answer before next May.

### Prediction markets — no, not for this

Kalshi does list EPL match markets and is CFTC-regulated with no vig, which makes it attractive in
principle. It is the wrong instrument here for reasons that are structural rather than incidental:

- **Breadth.** This model needs ~200 player-match scoring probabilities per gameweek — every
  plausible starter across ten fixtures. Kalshi's soccer props are mostly season-long futures
  (Golden Boot, relegation), not per-match goalscorer lines. Bookmakers price all 200 every week.
- **Liquidity.** A prediction market is informative in proportion to its volume, and Kalshi's
  depth sits in US sports and marquee soccer events. An EPL mid-table anytime-goalscorer contract
  would be thin or absent.
- **Redundancy where it does have coverage.** Kalshi's EPL match markets duplicate what
  Football-Data closing odds already give us for free — and the table above shows our xG engine
  already matches that signal.

Where a prediction market genuinely would help is a question with one contract and real volume —
title winner, top four, relegation, Golden Boot. Those are season-long, and this model is a
single-gameweek player-ranking model. Different question.

---

## 22. The props capture is live, and §14's blend result is now inverted (2026-08-05)

### Forward capture, running

`scripts/capture_props.py` / `make capture-props`. Weekly anytime-goalscorer prices, ~10 credits
a gameweek against a free tier of 500 a month. Same discipline as `snapshot.py`: run it from
2026-08-21, because by roughly GW10 there is enough paired data to answer whether props beat our
xP, and every week missed costs $30-scale money to recover later.

**Do this once before trusting it:** `make capture-props ARGS=--list-markets`. A wrong market key
returns an empty bookmaker list rather than an error — indistinguishable from "no book has priced
it yet" — so it would capture nothing all season and look like a quiet week every time. A capture
where every fixture returns zero bookmakers now prints that ambiguity and exits non-zero.

**The live path is unverified.** Written without an API key; offline behaviour is tested through a
fake session and no real request has been made.

### Can the model use props now? Two different questions

**Validation: no, not yet** — that is what the capture is for, and why it starts now.

**Production use: yes, technically, from GW1** — props are available live; nothing stops the
precompute consuming them. The reason not to is discipline, not capability: this project's whole
position is that it publishes measured numbers, and shipping an unvalidated signal into the
projection would be the first time it acted on a hunch. Capture now, measure around GW10, ship
after. That sequencing costs one half-season and keeps the claim honest.

### §14's headline is now inverted, not merely void

§16 said to re-run the blend against the clean baseline and nobody had. §14 concluded "the
optimal weight on our model is 0.0 at every position" — measured against a column that had
already seen the gameweek.

Clean baseline, rank space, weights fitted on GW9–23 and scored on GW24–38:

| weight on OURS | train | test |
|---|---|---|
| 0.0 (FPL alone) | 0.2792 | 0.3182 |
| 0.5 | 0.3608 | 0.3818 |
| 0.8 | 0.3834 | 0.3919 |
| **1.0 (ours alone)** | **0.3888** | 0.3869 |

Weight chosen honestly on train: **1.0**, and the gain over ours alone is **+0.0000**. Per
position the answer is 1.00 everywhere except FWD at 0.95, worth +0.0021.

**"Our model adds nothing to FPL's" is now exactly backwards: FPL's clean projection adds nothing
to ours.** One caveat kept because it is real — the test half peaks at w≈0.8 (0.3919) where the
train half peaks at 1.0. That is either noise or a small blend benefit the train half is too
short to see, and honest selection does not capture it. Not established, worth one re-run on a
second season.

**This settles the §8 / §14 strategic question.** The site shows one xP per player, ours, and
hides FPL's `ep_next`. That was defensible-but-awkward when we thought we were behind. It is now
simply correct: ours is better, and theirs adds nothing on top of it.

### What is actually left to explore

The *prediction* is close to its ceiling on public data — five nulls and two small wins this
session. The remaining upside sits in two places, and only one of them is about modelling.

**A. Data we do not have** (§19–§21): team news, and props. Both now capturing.

**B. Turning predictions into DECISIONS — never measured at all.** Every number this project has
published is a *ranking* metric. The product does not rank; it decides: which transfer, who to
captain, who to bench, when to play a chip. A +0.01 Spearman may change no decision, and a
recalibration that cannot move Spearman at all may change many.

1. **Simulate a season following the model's own advice** and report final points and rank against
   the field, as a distribution with a skill-vs-luck split. This is the number a user cares about
   and the one `/model` should arguably lead with. Never computed.
2. **Expected-rank objective instead of raw xP.** `models/xpoints.py` says outright that raw-xP
   maximisation is not rank maximisation and that captaincy and differentials should optimise
   expected rank against effective ownership. `models/rank.py` exists; the optimiser still
   maximises raw xP. A product improvement needing no new data and no better forecast.
3. **Dispersion, judged by decisions rather than by Spearman.** We are under-dispersed (ours sd
   1.46–2.00, actual 2.76–3.45). A monotone rescaling cannot move Spearman by construction — which
   is exactly why it has never been tested — but it moves every threshold that matters: whether a
   transfer clears the −4 hit, how big a captaincy edge looks.
4. **Auto-subs and bench order.** Pure optimisation, no new data, worth real points over a season.
   The optimiser currently has no bench ordering at all.
5. **Chip timing** (wildcard, bench boost, triple captain, free hit) as a Monte Carlo over the
   fixture calendar.
6. **Price-change model.** Team value compounds across a season and is entirely unmodelled.
7. **Defensive Contribution calibration.** New 2025/26 scoring, a meaningful share of DEF/MID
   points now, and `dc_point_probability` has never been validated on its own.

---

## 23. The season simulation — DECISIONS, not ranking (2026-08-05)

> **CORRECTED by §24, same day.** This section's headline — "the model beats FPL on decisions
> too" — was measured on 2024-25 alone. It does **not** replicate on 2023-24, where FPL wins by a
> similar margin. The numbers below are correct for the season they describe; the *conclusion*
> drawn from them was not, and §24 has the two-season picture. What survives is the machinery,
> the variance warning, and the dispersion null.

The first measurement of what the product actually does. Every prior number is a ranking metric
over players; this buys fifteen, picks eleven, chooses a captain and decides whether a transfer
clears −4, under FPL's rules, and counts the points. `make simulate-season`.

### The result

Eighteen starting gameweeks (GW9–GW26), each played to GW38, four policies through the identical
simulator so that every simplification cancels:

| policy | goals engine | xG engine |
|---|---|---|
| **ours** | **56.66/gw** | **57.80/gw** |
| ours, quantile-recalibrated | 56.54 | 56.94 |
| FPL's pre-deadline `ep_next` | 54.58 | 54.58 |
| template (ownership) | 53.85 | 53.85 |
| random noise | 13.63 | 13.63 |

**ours − FPL: +2.08/gw on the goals engine (12/18 starts), +3.22/gw on the xG engine (13/18).**
Over a 30-gameweek run that is roughly +60 to +95 points.

Three things worth keeping:

- **The ranking edge survives contact with decisions.** §16 established we out-rank FPL; there was
  no guarantee that converted, because the optimiser consumes magnitudes and Spearman does not
  see them. It converts.
- **The xG engine is worth more to decisions than to ranking.** +0.0088 Spearman (§19) becomes
  +1.14/gw here, about +34 points a season. Small ranking gains amplify through selection.
- **Everything beats the template, and the template barely beats nothing.** Ownership-following
  scores 53.85; the machinery on pure noise scores 13.63. The projection is doing the work.

### The methodological warning, which matters more than the number

**A single season simulation is nearly worthless as a comparison, and the first run of this one
proved it.** Started at GW9 only, it reported that our model LOSES to FPL by 4.13 points a
gameweek. Started at eighteen different gameweeks, the same code on the same data says we WIN by
2.08. Nothing changed but where the season began.

The reason is structural: the opening squad is a single decision whose consequences persist for
the entire run, so a season total is one draw from a very wide distribution. Our per-gameweek
score ranges 48.07–62.15 across starts — a fourteen-point swing from nothing but the start date.

**Caveat on the eighteen, kept because it cuts against the headline:** those windows overlap
heavily (GW9 and GW10 share 28 of 29 gameweeks), so they are not eighteen independent trials and
the spread across them understates the true uncertainty. This is one season's evidence with a
consistent direction, not a significance test. A second season is the cheap way to firm it up.

Absolute levels are plausible: 54–58 points per gameweek against a real FPL average around 50–55.

### §22's dispersion idea is now closed — it was a null

§22 listed "dispersion judged by decisions rather than Spearman" as a promising untested lead, on
the reasoning that a monotone rescale cannot move Spearman by construction yet moves every
threshold that matters. Tested properly and it does nothing: **−0.11/gw on the goals engine
(6/18 starts), −0.86/gw on the xG engine (7/18).**

**The first attempt at this test was vacuous and is worth recording as a trap.** An affine
rescale (`a·x + b`) cannot change the optimiser's answer at all: the XI always contains exactly
eleven players, so the objective becomes `a·Σx + 11b` and the same squad is optimal. The results
were identical by construction and would have been reported as "recalibration does not help"
without ever having tested it. The real test needs a monotone but NON-affine map — quantile
mapping onto the realised points distribution, which preserves Spearman exactly while changing
every magnitude.

### Two bugs the tests caught

Blank gameweeks — a squad member whose club is not playing — were treated as missing data and the
whole gameweek was **skipped**, silently deleting three of thirty from the season total. And a
mistyped projection key scored every player zero and simulated a season of arbitrary picks that
still returned a plausible-looking number; it now raises.

### Backlog — what remains from §22, with item 3 closed

1. ~~Simulate a season~~ — **done, this section.**
2. **Expected-rank objective instead of raw xP.** `models/xpoints.py` states outright that raw-xP
   maximisation is not rank maximisation and that captaincy and differentials should optimise
   expected rank against effective ownership. `models/rank.py` exists; the optimiser still
   maximises raw xP. The simulator built here is exactly the rig to test it on — and now that a
   decision-level measurement exists, this is the top remaining modelling idea.
3. ~~Dispersion~~ — **closed above. Null.**
4. **Auto-subs and bench order.** The simulator now implements auto-subs; the OPTIMISER still has
   no bench ordering, and bench points are visible in the output (92–146 a season left behind).
5. **Chip timing** (wildcard, bench boost, triple captain, free hit) as a Monte Carlo over the
   fixture calendar. The simulator models no chips at all, which handicaps it against a real
   manager and is the largest single gap between it and a real season.
6. **Price-change model.** Team value compounds across a season and is entirely unmodelled.
7. **Defensive Contribution calibration.** New 2025/26 scoring, a meaningful share of DEF/MID
   points, and `dc_point_probability` has never been validated on its own.

Plus the two data captures now running — snapshots (§17) and props (§22) — which are the only
items on any list with a deadline attached.

---

## 24. It does not replicate. We rank better; we do not decide better (2026-08-05)

§23 reported that our projection makes better DECISIONS than FPL's, worth +2.08 points a gameweek.
That was one season. Run on 2023-24 — different champion, different promoted sides, no parameter
chosen by looking at it — the sign flips.

| engine | 2024-25 | 2023-24 | mean |
|---|---|---|---|
| goals — ours − FPL | **+2.08**/gw (12/18 starts) | **−1.47**/gw (7/18) | +0.31 |
| xG — ours − FPL | **+3.22**/gw (13/18) | **−1.73**/gw (6/18) | +0.75 |

Per-start spread is sd ≈ 4.2–4.6 either way, so a mean of +0.3 to +0.8 is indistinguishable from
zero. In 2023-24 even the template beat us (60.29 vs 59.57).

**The xG engine's decision benefit does not replicate either**: +1.14/gw in 2024-25, −0.25/gw in
2023-24. Its RANKING gain does replicate (§19, +0.0088 pooled, CI excluding zero) — the decision
gain does not.

### What this actually establishes, which is more useful than the thing it refutes

**Ranking replicates. Decisions do not.**

| | 2024-25 | 2023-24 |
|---|---|---|
| played-only Spearman, ours | **0.374** | **0.371** |
| played-only Spearman, FPL | 0.299 | 0.293 |
| season sim, ours − FPL | +2.08/gw | −1.47/gw |

We out-rank FPL by ~0.075 in both seasons, consistently and measurably. That edge does **not**
convert into a reliable points advantage over a season, because the decision layer's variance
swamps it: the effect is 1–3 points a gameweek against a start-to-start spread of 4+.

So the honest claims are now bounded, and the boundary is worth stating precisely:

- **CAN claim:** our projection ranks players better than FPL's own, replicated on two seasons.
- **CANNOT claim:** using it wins you points over a season. Two seasons, opposite signs.
- **CAN claim, and it may be the most useful thing here:** single-season FPL outcomes are
  dominated by variance to a degree that makes an edge of this size undetectable within one
  season. The same code on the same data said we lose by 4.13/gw from one start and win by
  2.08/gw across eighteen, and said we win in one season and lose in the next.

That last point belongs on `/model`. It is the strongest version of this project's honesty
position — not "we are better", but "here is how much of what looks like skill in FPL is noise,
measured".

### Why this happened, and what to do differently

§23 drew a conclusion from one season while explicitly noting in its own text that one season is
one sample. The variance warning was written and then not applied to the headline directly above
it. Every future season-simulation result needs at least two seasons before it is a finding —
the rig is built now, so replication costs one command.

**Still standing from §23**, none of which depended on the season that failed to replicate:

- the simulator itself, with FPL's rules implemented and 19 tests including two leakage checks
- the dispersion null (quantile-mapped recalibration: −0.11 and −0.86/gw) — and the record of why
  the first version of that test was vacuous
- the variance finding, which is now stronger rather than weaker
- the two bugs the tests caught: skipped blank gameweeks and silent zero-scoring on a mistyped
  projection key
- a point-in-time fix found while auditing: blanked players were valued at their price from the
  LAST gameweek they appear in, i.e. the future. Re-running with it corrected changed nothing
  (+2.08 and +3.22 unchanged), which is the right outcome for a leak that small — but it was a
  leak, and this project's history is small leaks surviving review.

### The backlog is unchanged, except that item 2 is now clearly the top of it

Expected-rank objective instead of raw xP. §23 argued for it; §24 sharpens the case. If a
ranking edge of +0.075 Spearman cannot be detected in season outcomes, then optimising raw xP
harder is not the lever. Optimising for *expected rank against the field* is a different
objective, and the simulator built here is the rig that can finally test whether it pays.

---

## 25. How much of an FPL season is skill? (2026-08-05)

The last piece of the season-simulation brief, and the most quotable thing to come out of it.
Same grid as §24 — two seasons, 18 starts each, four policies — decomposed into where the points
actually come from. `make simulate-season` prints it.

| | pts/gw |
|---|---|
| having **any** sensible projection, over random noise | **+40.4** |
| **SKILL** — sd between real projections, at a fixed start | **2.14** |
| **LUCK** — sd between starts, for a fixed projection | **3.31** |
| *(best-minus-worst range between projections, for reference)* | *5.03* |

**About forty points a gameweek comes from having a model at all. Choosing between good models
moves 2.14, against 3.31 from nothing but which stretch of season you happen to play.**

So the skill in FPL projection is overwhelmingly the gap between modelling and not modelling —
not between models. Ours, FPL's and the template all sit within ~2 points a gameweek of each
other; a coin-flip projection sits forty below. That is the honest shape of the problem, and it
explains §24 without contradicting it: an edge of one to three points a gameweek is real but
cannot be demonstrated inside a season whose own draw moves the answer by three.

**Method note, kept because the first version was wrong.** Skill was initially measured as the
best-minus-worst RANGE between projections and compared against an sd. The range of three
samples runs about 1.7× their sd, so it inflated skill by roughly that factor before anyone
interpreted anything — it read 5.0 against 3.3, i.e. "skill beats luck", where the like-for-like
comparison is 2.14 against 3.31 and says the opposite. Both are printed now, labelled.

### What to put on `/model`

This, rather than an accuracy table. The measured claims are:

1. Our projection ranks players better than FPL's own — **0.374 / 0.371 vs 0.299 / 0.293**, two
   seasons, replicated.
2. That edge does **not** demonstrably win points over a season (§24), and here is the reason
   quantified: luck moves 3.31 a gameweek, the gap between good models moves 2.14.
3. Having *a* model is worth **+40** a gameweek over guessing.

Claim 3 is the honest sales pitch, claim 1 is the honest technical claim, and claim 2 is the one
almost no FPL tool states at all — which is precisely why this project should.

### The field — the last gap in §23–§25, and it closes itself

Those sections compare policies against each other, never against real managers, because
"what rank would this have finished" needs the distribution of what the field scored and **no
historical dataset carries it** — vaastav has players and fixtures, not gameweek summaries. That
was recorded as a limitation.

It turns out not to need any new work. FPL publishes `average_entry_score`, `highest_score` and
`ranked_count` on `bootstrap-static`'s `events`, and `scripts/snapshot.py` already lands the
whole bootstrap. `eval/snapshots.field_scores()` reads them back.

Two mechanics worth knowing:

- **It arrives one week in arrears, by nature.** A snapshot taken before GW N's deadline cannot
  know GW N's average, but it carries every completed gameweek before it. The weekly chain
  therefore yields the whole season, and the final gameweek needs one capture after the season
  ends — worth a calendar note in May.
- **An unplayed gameweek reports `average_entry_score` as 0, not null**, which is
  indistinguishable from a real zero by value alone. Rows with `ranked_count == 0` are dropped
  rather than recorded as a gameweek in which nobody scored, because a zero in the field series
  would drag every comparison against it downwards. Same species as §16 — a value that means
  "not yet" being read as a measurement.

So from 2026-08-21 the season simulator can finally be scored the way a manager thinks: not
"more points than FPL's projection", but **what rank this would have finished**. That is the
comparison worth putting on `/model`, and it needs a season of snapshots and no new code.

---

## 26. "Luck" was the wrong word. Here is the right one, on three seasons (2026-08-06)

Prompted by an objection that deserved the work: *short-term yes, but long-term it shouldn't be
luck.* Correct. Per-window variance is not luck in the fatalistic sense — it averages out, and
noise on a mean falls as 1/√N while a real edge stays put. So "we cannot detect it" is a claim
about sample size, and I had been sliding from that into "it is not there". Those are different.

Chasing it properly took two design fixes and produced a near-reversal that turned out to be an
artifact. The whole sequence is recorded because the lesson is entirely about sampling design.

| design | seasons | result | verdict |
|---|---|---|---|
| §23 — 18 starts, all played to GW38 | 1 | +2.08/gw | one season, retracted |
| §24 — same design | 2 | −1.47, +2.08 | right conclusion, flawed design |
| fixed 12-GW windows | 2 | **+4.47, +2.76** | looked like a reversal — **also flawed** |
| **9 NON-OVERLAPPING 10-GW windows** | **3** | **−0.80/gw, CI [−7.33, +5.73]** | **the answer** |

**Two defects, both of which inflate apparent signal.** In §23/§24 every run of a season ends at
GW38, so all 18 share GW27–38 and differ only in run-up — eighteen samples of one late-season
result, not eighteen samples of a season. Fixed-length windows cured the unequal lengths (a
12-gameweek mean is arithmetically noisier than a 30-gameweek one) but adjacent windows still
share 11 of 12 gameweeks, so nineteen "samples" a season are really two or three, and the mean
follows whichever stretch happened to go well. That is what produced the apparent reversal.

### The answer, on genuinely independent windows

Three seasons that carry both the model's inputs and a usable FPL baseline — 2022-23, 2023-24,
2024-25 — tiled into non-overlapping 10-gameweek windows, nine in total:

| season | ours − FPL | Spearman ours | Spearman FPL |
|---|---|---|---|
| 2022-23 | −6.47 | **0.361** | 0.313 |
| 2023-24 | +5.50 | **0.371** | 0.293 |
| 2024-25 | −1.43 | **0.374** | 0.299 |
| **pooled, 9 windows** | **−0.80/gw**, sd 10.00, **CI [−7.33, +5.73]**, wins 5/9 | | |

Individual windows run from **−14.90 to +16.80**. §24 stands: the decision-level difference is
not established.

**And the contrast is now overwhelming rather than suggestive.** Ranking is stable to the third
decimal across three seasons — ours 0.361 / 0.371 / 0.374 against FPL's 0.313 / 0.293 / 0.299,
an edge of +0.05 to +0.08 every single season. The same model's *decision* outcome swings by
thirty points a gameweek between windows.

### How many seasons would settle it — the number the objection asks for

From the independent windows: sd 10.00 per 10-gameweek window.

| edge to resolve | independent windows needed | ≈ seasons |
|---|---|---|
| 2.0 pts/gw | 96 | **~32** |
| 0.8 pts/gw (the observed mean) | 600 | ~200 |

**So it is not luck-forever — it is roughly thirty seasons.** And the data ceiling is four
(2022-23 through 2025-26), because FPL only began publishing `expected_goals`/`expected_assists`
in 2022-23 and the model's shares are built on them. Earlier seasons cannot run the model at all.

That is the honest end of this line of enquiry: **the decision-level question is not answerable
with the data that exists, and will not become answerable at one season a year within any
useful horizon.** Not "we measured it and it is zero" — "it cannot be measured, and here is the
arithmetic showing why."

### What survives, and is now stronger

- **The ranking edge is real and remarkably stable.** Three seasons, +0.05 to +0.08, every one.
- **Having a model at all is worth enormously more than which model.** Random scores 11–26
  pts/gw against 41–70 for any real projection, in every window of every season.
- **`/model` should say all of this.** "We rank better, consistently. Whether that converts into
  points cannot be established with fewer than about thirty seasons, and we have four." No FPL
  tool says that, and it is the strongest version of this project's position.

### Data ceiling, for anyone tempted to just add seasons

| season | model inputs | `xP` baseline | usable |
|---|---|---|---|
| 2019-20 → 2021-22 | **no** `expected_goals`/`xA`, no `starts` | — | no |
| 2022-23 | yes | 35/37 GWs | yes |
| 2023-24 | yes | 37/38 | yes |
| 2024-25 | yes | 35/38 | yes |
| 2025-26 | yes | **11/38** | our policy only — too thin to compare against |

2025-26 is a complete, unused season and worth adding for anything not needing FPL's number.
Comparing against it would recreate §13 exactly: two averages over different gameweek sets.

---

## 27. The edge is where decisions are made — and it holds on four seasons (2026-08-07)

§26 left one mechanism unresolved, and it decides how everything above should be read. Our
projection out-ranks FPL's, and that does not show up in season outcomes. Two explanations with
opposite implications:

- **A — real but unresolvable.** The edge sits among players managers actually own, so it does
  raise expected points, by less than a season's noise can detect. Then §26 is a sample-size
  statement and nothing more.
- **B — in the wrong place.** The edge is concentrated among fringe players nobody picks.
  Ordering the 400th-best asset better than FPL is worth precisely nothing. Then no number of
  seasons would ever help, and the ranking claim is close to decorative.

### A is right. B is refuted.

Restricting to the most-owned players each gameweek — a selector that depends on **neither**
projection — the edge holds everywhere and is **largest in the smallest pool**:

| candidate pool | 2022-23 | 2023-24 | 2024-25 |
|---|---|---|---|
| everyone who played (~293/gw) | +0.049 | +0.078 | +0.076 |
| the 150 most-owned | +0.050 | +0.088 | +0.073 |
| the 75 most-owned | +0.040 | +0.085 | +0.064 |
| **the 40 most-owned** (≈ a squad's real consideration pool) | **+0.059** | **+0.100** | **+0.088** |

**Nine of nine positive**, and the three largest edges in the table are the three smallest pools.
Whatever our model knows that FPL's does not, it knows it about the players people actually pick.

**A method note that matters.** Selecting by "top N by our own xP" gives an erratic picture —
2022-23 reads −0.036 at the top 100 and −0.033 at the top 50 — because that conditions the subset
on the very predictor under test. It is not a neutral filter and should not carry a conclusion.
Ownership rank is neutral, needs no denominator, and behaves cleanly. (An earlier version of this
used "ownership ≥ X% of the most-owned player's count" and called it a share of the field, which
it is not — if the top player is in 60% of squads then "10%" of him is 6% of managers.)

### Our own ranking, on four seasons

2025-26 is a complete season nobody had touched. It cannot carry a head-to-head — `xP` covers 11
of its 38 gameweeks — but it can answer whether our own quality is stable:

| season | played-only Spearman | all-players | MAE |
|---|---|---|---|
| 2022-23 | 0.361 | 0.712 | 2.089 |
| 2023-24 | 0.371 | 0.711 | 2.114 |
| 2024-25 | 0.374 | 0.685 | 2.011 |
| **2025-26** | **0.378** | 0.753 | 2.148 |

**0.361 to 0.378 over four consecutive seasons**, a range of 0.017. About as replicated as
anything in this domain gets, and the most recent season is the best of them.

### Where that leaves the claims

Four statements, each measured, in the order of how much weight they carry:

1. **Our projection ranks players better than FPL's own** — +0.05 to +0.10, three seasons with a
   clean baseline, and the edge is concentrated among the most-owned players rather than the
   tail (this section).
2. **Our ranking quality is stable** — 0.361–0.378 across four seasons.
3. **Whether that converts into points cannot be established** — nine independent windows give
   −0.80/gw, CI [−7.33, +5.73]; resolving a 2 pts/gw edge needs ~30 seasons and four exist (§26).
4. **Having a model at all is worth 30–40 pts/gw over guessing** (§25), in every window of every
   season.

Claims 1 and 2 are the technical position and are now strong. Claim 4 is the sales pitch. Claim 3
is the one nobody else states, and stating it is the whole point of `/model`.

**What NOT to say, since it is now easy to overreach:** "we rank better in the pool that matters,
therefore we win you points." §26's arithmetic still applies — the conversion is unmeasurable,
and the honest sentence is *"the edge is real, sits where it should, and is smaller than a
season's noise."*

---

## 28. Measuring a season's noise on real managers — and I was wrong about "mostly luck" (2026-08-07)

Every variance number in §23–§27 came from our own simulator, which has known simplifications:
no chips, myopic one-week transfers, an artificial GW9 start. Any of those could inflate its
variance and make "~30 seasons" more pessimistic than reality. So: measure it on humans instead.

FPL publishes it. `/entry/{id}/history/` returns `past` — every season a manager has played, with
total points and final rank percentile. 700 random entry ids sampled politely, 247 live, **115
managers with four or more seasons, 819 manager-season pairs.**

### The result

| | |
|---|---|
| consecutive-season correlation of the same manager's rank percentile | **r = 0.574** (Spearman 0.563) |
| within-manager sd of rank percentile | 15.9 percentile points |
| between-manager sd of career average | 18.1 |
| **skill share of total variance** | **56.4%** |
| luck share | 43.6% |
| within-manager sd of season total points | **211 pts ≈ 5.55/gameweek** |

### Two things follow, and they point in opposite directions

**1. I was wrong to call FPL mostly luck.** A manager's rank percentile correlates 0.574 with
their own next season. Skill is the *majority* of season-outcome variance, not the minority. And
**56% is a floor**, twice over: managers with four-plus seasons are self-selected toward engaged
players, which strips out the low-skill tail and shrinks the between-manager spread; and a
manager's skill genuinely drifts over ten seasons, which inflates the within-manager term. §25's
framing — "almost all of what looks like skill is the gap between modelling and not modelling" —
was measured on our simulator's policies and does not describe the human population. Corrected.

**2. It independently confirms the ~30-season figure.** Season-to-season sd for a fixed manager
is 5.55 pts/gw. To resolve a 2 pts/gw edge at 95% confidence needs (1.96 × 5.55 / 2)² ≈ **30
seasons** — arrived at from real manager histories, with no simulator involved, and landing on
the same number §26 got from nine independent windows. Two unrelated routes, one answer.

**These are consistent, not contradictory.** Skill dominates the gap between an engaged manager
and a casual one — between-manager sd is 18.1 percentile points, an enormous range. Our
projection's edge over FPL's is a far smaller increment sitting inside that range, and *that* is
what needs thirty seasons. Being much better than the average manager is easy to demonstrate;
being slightly better than FPL's own projection is not.

### What this changes

- **§25's skill-vs-luck framing is superseded for the human population.** It remains correct
  about our simulator's policies, which is a different question, and the +40 pts/gw
  model-vs-noise gap is unaffected.
- **The `/model` copy gets better, not worse.** "FPL rewards skill — a manager's rank correlates
  0.57 with their own next season" is a *more* attractive and equally honest opening than "much
  of it is luck", and it sits comfortably beside "our edge over FPL's own projection is real,
  sits among the players you actually own, and is smaller than one season can prove."
- **The simulator is validated rather than replaced.** Its variance is the same order as
  reality's once scaled for window length, which is the check it had never had.

Sampling caveats, stated rather than corrected: random ids over 1–9M, so managers with long
histories skew engaged; rank percentile handles the changing field size; 115 managers is enough
for a correlation and not enough to slice by skill band.

---

## 29. A team-news feed: what exists, and how to extract from it (2026-08-07)

§28 left the biggest lever unexploited. Perfect team news is worth **+0.168** (§19); FPL's own
`chance_of_playing_next_round` covers **injury** and is captured free from 2026-08-21; **rotation
is not in that field at all** and is precisely the part of starting-XI uncertainty injury status
cannot explain. Press conferences carry both. So: is there a feed?

### What was tested, not read about

| source | result |
|---|---|
| **BBC per-club RSS** | **200 for all 20 clubs**, carries manager quotes. The one that works |
| BBC / Sky general football RSS | 200, but skews transfers and features, not team news |
| Premier League official `/rss` | **404** |
| Club official sites (Arsenal) | 307 redirect, no public feed |
| Reddit `r/FantasyPL` `.rss` | works intermittently, **429 without auth** — cannot back a cron |
| Sportmonks News API (`prematchNews`) | purpose-built, **paid add-on**; free tier excludes the EPL |
| API-Football injuries | free 100 req/day; overlaps FPL's own field, so mostly redundant |

**Two BBC slugs do not follow the obvious pattern** — `afc-bournemouth` and
`brighton-and-hove-albion` — and 404 on the naive guess. Undetected, those two clubs would
silently never contribute team news all season, which is the exact shape of failure this project
keeps finding.

### What is built — `make capture-news`

`ingest/newsfeed.py` + `scripts/capture_news.py`. Verified live: 212 items, 20/20 clubs.

**RSS only, no article bodies.** A feed is published for machine consumption; an article body is
a different posture. This caps the material honestly: an item gives a headline and one line of
summary, **not** the paragraph where a manager says who is fit. The module says so rather than
implying more.

**Daily, not weekly** — the one operational difference from the other two captures. Snapshot and
props want a single reading near the deadline. Feeds are a rolling window of ~4–24 items and older
ones fall off **permanently**, so a weekly run misses the Tuesday presser. Items dedupe by guid,
so running it often is free.

**A deterministic first pass, no API key**: club-scoped whole-word matching against the live FPL
player list, plus over-inclusive intent cues (`injury` / `return` / `rotation` / `suspension`)
that route items for a closer look rather than classifying them. Club-scoping is the Understat
join's rule for the same reason — two players share a surname and only one is at the club. Live
run found *"Saliba to miss extended period with back injury"* → Saliba, `injury`+`return`, with
no model involved.

### The extraction design, for when there is an API key

This is `brief.py`'s architecture pointed at a different problem, and it inherits its discipline:
**the model never asserts a fact the source does not contain.**

1. **Land immutably**, as now. Extraction is re-runnable against the archive; the capture is not.
2. **Structured output per item**: `{element_id, signal ∈ injury|return|rotation|suspension,
   direction, confidence, quote}` — where `quote` is a **verbatim span from the item**, not a
   paraphrase.
3. **Three mechanical guards, in order of strength:**
   - **the quote must appear verbatim in the source text.** This is `brief.py`'s numeric guard
     generalised from numbers to spans, and it is the same lesson: a value-based check cannot
     separate an invented claim from a misattributed one, so scope every claim to the text it
     cites.
   - **the player must resolve to an FPL `element_id`** through the identity join, which now
     handles the naming conventions that were silently dropping players (§18).
   - **cross-check against FPL's own `chance_of_playing_next_round`.** This guard does not exist
     for briefings and is the strongest one available here. Agreement teaches nothing — FPL's
     editors watched the same presser. **Disagreement is either our error or our edge**, and it
     is the only place worth looking. Route conflicts to review; never overwrite FPL's field.
4. **Fall back to "no signal"**, never to a guess. A wrong "X is out" is worse than silence,
   because the projection acts on it.

### The honest limits, stated up front

- **Headline + summary may not be enough.** The substance often lives in the article body, which
  this deliberately does not fetch. If the corpus proves too thin, the answer is Sportmonks'
  News API — purpose-built and licensed — not a scraper.
- **No historical archive**, so like props this builds forward and cannot be backtested yet.
- **Timing.** Pressers land Thursday/Friday for a Saturday deadline, which works. The most
  valuable news is often Saturday morning and appears in no press conference.
- **Measure the residual before investing further.** From 2026-08-21 the snapshot gives FPL's
  availability free and the backtest hook to score it is built (§22). That tells you how much of
  the +0.168 FPL's own field already captures. Build against that number, not against a hunch.

### Deep research on the paid options, and the decision it produces (2026-08-07)

§29 found a free feed. This prices the alternatives properly, because "buy a team-news feed" was
about to become a €100–260/month commitment on a project with no users and no revenue.

**The decisive free check came first.** FPL's own `news` field, read live from the bootstrap: 60
of 572 players flagged, and the strings are *rich* on injury —

> `Groin injury - Expected back 21 Aug` · `Back injury - Unknown return date` ·
> `Knee injury - 75% chance of playing` · `Suspended until 29 Aug` · `Lack of match fitness`

— with **exact return dates**, which is more than the numeric `chance_of_playing` carries. And
**4 of 60 strings contain any rest/rotation language at all.**

So the hypothesis in §29 is confirmed with data rather than argued: **FPL gives away the injury
half in usable detail, and none of the rotation half.** Everything a paid feed could add is
concentrated in rotation.

#### What rotation costs

| product | what it gives | price |
|---|---|---|
| Sportmonks **Starter** | EPL data, 5 leagues | €29/mo |
| Sportmonks **News API** add-on | scout-written pre-match previews, **every** EPL match, with "tactical formations, injury updates, expected lineups" | **€99/mo** |
| Sportmonks **Expected Lineups** add-on | predicted XI + formation + bench candidates | **€159/mo yearly, €199 monthly** — and requires **Growth (€99)**, not Starter, so **≈ €258/mo floor** |
| API-Football | all endpoints incl. lineups on every tier | free 100 req/day; $19–50/mo for real volume |
| Opta / Stats Perform | the source everyone else licenses | enterprise, four figures a year (§ earlier) |

**Against a measured benefit of +0.067 played-only Spearman** for an 84%-accurate lineup feed
(§20) — which was also *negative* on all-player ranking unless blended rather than substituted.

#### The legal position changed this year, and it matters for the roadmap

The UK TDM exception (s29A CDPA) covers **non-commercial research only**, and the government
confirmed in **March 2026** that it will *not* introduce a broad commercial exception. So:

- while this is a portfolio/research project, the research exception plausibly covers analysis of
  lawfully accessed content;
- **the moment it charges for anything** — and the roadmap has a paid tier — that changes, and
  the safe posture becomes licensed data or nothing.

Consuming a published RSS feed is a different act from scraping article bodies, and extracting
facts for internal modelling is different again from republishing text. `capture_news.py` sits on
the safe side of all three lines deliberately, and that is worth keeping even when it is
inconvenient.

#### The decision

**Do not buy anything yet, and the reason is a number that does not exist yet.**

1. From **2026-08-21** the snapshot captures FPL's availability free, and the backtest hook to
   score it is already built (§22). That measures how much of the starting-XI error is *injury* —
   the part we get for nothing.
2. **The residual is the rotation half**, and it is the only thing €258/month would buy.
3. `make capture-news` accumulates the free corpus meanwhile at zero cost, so if the answer is
   "buy", there is a free baseline to price it against rather than a vendor's own accuracy claim.

Buying before step 1 means paying €3,000 a year for an unmeasured fraction of +0.067 Spearman, on
a model whose *whole* edge over FPL takes thirty seasons to demonstrate (§26, §28). Buying after
step 1 means paying for a known quantity. The wait costs one half-season and nothing else.

---

## 30. Three feeds per club: the ceiling rose, the floor fell (2026-08-11)

§29 built the team-news capture on BBC's per-club RSS and named its own ceiling: *"an RSS item
carries a headline and a one-line description, not the paragraph where the manager says who is
fit."* That was treated as a property of RSS. It is not. It is a property of **that publisher**,
and how much text a feed carries varies about twenty-fold between them.

So the capture now reads three sources per club, all of them publisher-emitted RSS — the posture
in §29 is unchanged, the reach is not.

#### What each source is worth

Measured live 2026-08-11, one capture, mean description length after stripping HTML:

| source | clubs covered | items/club | mean summary | what it is |
|---|---|---|---|---|
| BBC | **20/20** | ~4 | **112 chars** | a headline and a clause |
| Guardian | 19/20 | 20 | **740 chars** | a standfirst paragraph |
| club's own site | 9/20 | 20 | **1,579 chars** | the club speaking, in full |

One capture went from **196 items to 756**, and from **22k to 587k characters** of prose — 27x
the text, from feeds anyone may read.

No source covers everyone and none of them needs to. Brighton have **no Guardian tag at all** and
are carried by their own site; eleven clubs publish no feed of their own and are carried by the
other two. **Coverage is a union**, so a publisher going down costs coverage rather than a club,
and only a club that loses *every* source raises. That distinction is now the shape of the code.

#### The measurement that matters, and it cuts both ways

Scored against FPL's own `status`/`news` as a partial oracle (§29's method, unchanged):

| corpus | items | players named | precision | recall | rotation flags |
|---|---|---|---|---|---|
| BBC only (the §29 baseline) | 259 | 50 | 0.50 *(1/2)* | 0.079 | 6 |
| Guardian only | 284 | 116 | 0.308 *(8/26)* | 0.238 | 38 |
| club sites only | 180 | **164** | **0.048** *(4/84)* | 0.143 | 139 |
| **all three** | **723** | **261** | **0.102** *(11/108)* | **0.381** | 162 |

**Recall rose 4.8x — 0.079 to 0.381.** Of the 63 players FPL flags, the corpus now mentions 24
where it mentioned 5. Recall is *"the ceiling on what a headline-and-summary corpus can ever
see, and it is a property of the SOURCE rather than of the extractor"* (§29). That ceiling was
the binding constraint and it moved a long way.

**Precision fell to 0.102**, and the club feeds are the worst of it: 84 injury/suspension flags
for 4 confirmations. The mechanism is not mysterious — club PR is long and mentions everyone, so
"out", "ban" and "rest" appear constantly in prose about ticketing, kit launches and academy
fixtures. The naive keyword pass fires on all of it.

Note the BBC baseline's 0.50 was **1 correct out of 2 attempts**. It was never a precision
result; it was a denominator too small to mean anything, which is exactly how a thin corpus
flatters a keyword rule.

**So: more text raised the ceiling and destroyed the naive floor.** Both halves are real and the
second is not a regression to fix by reverting — a source that mentions 164 players and misreads
them beats one that mentions 50, *provided the reading improves*. What it does is move the
extraction pass from optional polish to the thing that makes any of this usable. The keyword
layer is now the bottleneck, and §29's insistence that cues are "routing, not classification" has
gone from a caveat to the operative fact.

The page was relabelled to match: **"unverified rotation flags"**, not "rotation hints". 162 hits
at 10% precision is not 162 signals, and the rule on that page is never to claim more than was
measured.

#### Two defects the volume exposed

**A 200 that lies.** An unrecognised Guardian slug does not 404. `/football/albion/rss` returns
**HTTP 200 with twenty well-formed items — from the site-wide football feed.** A typo would file
league-wide news as one club's team news and look *healthier* than a genuinely quiet club,
because it produces more items rather than fewer. Status code, parse success and item count all
report fine; only the channel title disagrees. Every Guardian and official feed now declares the
title it must announce and a mismatch is an error. BBC announces "BBC Sport" on every club feed
and so cannot be guarded this way — its protection is that a wrong slug genuinely 404s.

**"Newest first" was sorting by weekday name.** The digest ordered on the raw `published` string,
and every source emits RFC-822 (`'Fri, 07 Aug 2026 10:07:49 GMT'`), so a reverse string sort ranks
`Fri, 05 Jun` above `Mon, 10 Aug`. It was invisible while BBC supplied four items per club —
with nothing to choose between, an arbitrary order looks correct — and became a real defect at
sixty items per club, where "the newest six" silently meant "six of the sixty", some months old.
Dates are parsed now; undated items sort last, because an item that cannot be dated is not
evidence of freshness.

Both are the same family as §29's hardcoded-league bug: **a check that passes for the wrong
reason, on a page where being wrong looks exactly like being fine.**

#### `scripts/probe_news_feeds.py`

The feed tables are hardcoded, and this project has now been bitten twice by hardcoded
league-shaped constants. Publishers rename tags, drop RSS, and move behind bot protection.
Re-verification is therefore a command rather than a research session:

    python scripts/probe_news_feeds.py                # verify every configured feed
    python scripts/probe_news_feeds.py --candidates   # hunt slugs for uncovered clubs

It counts a feed as working only if it returns 200 **and** parses with items **and** announces
the expected title, because any one of those alone lies. It exits non-zero **only** when a club
has no working source at all — BBC's feeds time out under concurrency, and failing the command on
a single flaky source would train you to ignore its exit code, which is the one thing it must
never do given what it guards.

#### Open, and deliberately not guessed

**Crystal Palace** return CloudFront **403 to everything, homepage included**, with full browser
headers. That is edge blocking rather than a missing feed, and it is known to trigger on
datacenter and VPN addresses — the probe ran through a VPN. Re-probe from a residential
connection before concluding they have none; if it answers, they are a one-line addition.

**Eleven clubs publish no feed of their own** — checked at the usual paths *and* by looking for a
declared `<link rel="alternate" type="application/rss+xml">` on their homepage. That is a
boundary, not an oversight, and reaching their words means article bodies, which crosses the line
§29 drew on purpose.

---

## 31. The press-conference route: the league already aggregates it (2026-08-11)

§30 left a hole: **eleven clubs publish no feed of their own**, and their press-conference
write-ups live on their websites as article bodies — which `capture_news.py` will not fetch, on
purpose. The obvious next move was to hunt eleven bespoke routes. That was the wrong shape.

#### What was checked, and what it ruled out

| route | verdict |
|---|---|
| club RSS at conventional paths | **9/20 only.** Already in (§30). |
| `<link rel="alternate">` autodiscovery on the other 11 | **None declared.** They publish no feed; this is a boundary, not an oversight. |
| club JSON APIs (`/api/news`, `/api/v1/news`, …) | Nothing. Only Liverpool answered at all, with HTTP 500. |
| club sitemaps | Declared by 8 of 11 — but a sitemap lists **URLs, not content**. Following them means article bodies. Same line, no closer. |
| YouTube captions | Official Data API allows non-owners to *list* caption tracks, not download them. Every library that fetches transcripts uses an undocumented endpoint. Not taken. |

#### What worked: `footballapi.pulselive.com`

The Premier League runs its own content API, and it carries **club-produced content**:

    https://footballapi.pulselive.com/content/PremierLeague/text/EN/
        ?pageSize=40&page=0&tagNames=club-produced-content:manchester-united

`tagNames` filters cleanly — asking for `manchester-united` returns 10/10 Manchester United
items, `liverpool` returns 10/10 Liverpool. One pull across the league:

| source | clubs | items | mean text | names an FPL player | carries a cue |
|---|---|---|---|---|---|
| BBC | 20/20 | 259 | 147 | 22.0% | 15.4% |
| Guardian | 19/20 | 284 | 805 | 40.8% | 48.6% |
| club's own site | 9/20 | 180 | 1,622 | 33.9% | 61.1% |
| **PL content API** | **20/20** | **739** | 437 | **38.6%** | 24.6% |

**It covers all twenty clubs, and in one pull returns more items than the other three combined.**
Player-naming density (38.6%) is near the Guardian's and well above BBC's, and the headlines are
exactly the material this whole exercise is about — *"Iraola provides injury update on Bajcetic,
Bradley, Ekitike, Endo"*, *"Arsenal confirm Saliba out with injury for an 'extended period'"*.

The answer to "how do we reach the eleven clubs' own words" is therefore **not** eleven scrapers.
The league already aggregates its clubs' own content into one public, filterable endpoint.

Its lower cue rate (24.6% against the club feeds' 61.1%) is probably a *virtue* given §30:
club-site prose trips injury keywords on ticketing and kit copy at 4.8% precision, and a source
that fires less often while naming more players is the better input, not the weaker one.

#### Posture — the reason this is not merged yet

`newsfeed.py` says **"RSS ONLY, AND DELIBERATELY SO."** This is JSON, so adding it is a stated
posture being changed rather than extended, and that is a decision to take deliberately:

- **In favour.** No authentication. **No header spoofing — an honest User-Agent returns 200**, so
  it is the Understat situation (§18) rather than a pretence of being a browser. It is a
  publisher's own machine-readable interface serving its own public site, which is the same class
  of thing as RSS and a long way from scraping article bodies. `premierleague.com/robots.txt`
  carries no blanket disallow (only tracking query parameters); the API host serves no robots.txt.
- **Against.** It is undocumented and unversioned, so it can change without notice, and
  "undocumented" is not "permitted" — the s29A research-exception caveat from §29 still applies,
  and applies harder the moment anything here is charged for.

**Recommendation: add it as a fourth source**, keeping the per-source title/shape guards from
§30, and reword the module's "RSS ONLY" claim to what is actually meant — *publisher-emitted
machine interfaces only, never article bodies*. That is the line that was always doing the work;
"RSS" was a proxy for it.

#### Still open

Whether pressers are *labelled* as such anywhere. In the current corpus only 8 of 723 items match
an explicit press-conference pattern, but **225 of 284 Guardian items and 108 of 180 club items
carry quoted speech** — the pressers are there, written up as news rather than filed as
transcripts. Extraction has to read for reported speech, not for a "press conference" tag. Note
also that this corpus is entirely **pre-season**: the first competitive pressers land the week of
2026-08-21, and the presser-shaped fraction should be re-measured then rather than assumed from
an August baseline.

#### Merged, and the measurement afterwards (2026-08-11)

It is in as a fourth source, and it is the **best single source in the project**:

| source | items | mean text | names a player | precision | recall | players seen |
|---|---|---|---|---|---|---|
| BBC | 284 | 145 | 22.5% | 0.50 *(1/2)* | 0.079 | 54 |
| Guardian | 289 | 799 | 40.5% | 0.308 | 0.238 | 117 |
| club's own site | 215 | 1,536 | 34.9% | 0.048 | 0.159 | 167 |
| **PL content API** | **739** | 405 | **40.7%** | **0.176** | **0.349** | **248** |

Highest recall of any single source, highest player-naming rate, and better precision than either
the club feeds or the previous three-source blend. Adding it moved the corpus:

| | 3 sources | **all 4** |
|---|---|---|
| items | 788 | **1,527** |
| recall | 0.397 | **0.508** |
| precision | 0.102 | **0.118** |
| distinct players mentioned | 266 | **350** |

**Recall over half the players FPL flags, and precision went UP.** That is the opposite of what
the club feeds did in §30, and it is the point: the club sites bought recall by flooding the
matcher with prose, while this source names more players in less text. Restricted to the eleven
clubs with no feed of their own — the reason it was added — recall went **0.206 → 0.302** with
precision flat (0.318 → 0.314).

Three implementation notes worth keeping:

- **The tag filter fails open.** An unknown `tagNames` value is not rejected; the API ignores the
  filter and returns HTTP 200 with a valid page of *other clubs'* articles. Asking for
  `not-a-club` returns ten items across five real clubs. The guard is therefore **per item** —
  every article is checked for the club tag it was supposedly filtered by — and a response
  containing only foreign items raises, because it is not evidence that the club is quiet.
- **Brighton's slug is `brighton-&-hove-albion`, with an ampersand.** Every hyphenated variant
  returns nothing, and unencoded the `&` terminates the query string, so the filter silently does
  not apply and other clubs' items come back. It is percent-encoded on the way out.
- **The dates are ISO-8601** where the RSS sources are RFC-822. `parse_published` reads both now.
  Handling only RFC-822 would not have raised — it returns `None`, which sorts last, so the
  richest source would have been silently demoted off the page. §30's sort bug in a new costume.

Caveat on the volume figure: the PL summaries are rich for some clubs (Forest 1,656 chars, Fulham
935) and near-empty for others (Leeds 1, Sunderland 2). Most of its signal is in **titles** —
which is fine, because its titles are unusually dense (*"Iraola provides injury update on
Bajcetic, Bradley, Ekitike, Endo"*), and a 40.7% player-naming rate on 405 mean characters is the
proof. But do not expect paragraph prose from it for every club.

---

## 32. A byte-order mark had killed every market lambda (2026-09-09)

`market_lambda.py` has said since it was written that the betting market out-predicts our
engine, so where a fixture has a de-vigged line we use the market's lambdas and keep the engine
as the fallback. Measured at +0.0085 Spearman, described everywhere as live, documented as
auto-activating ~2 weeks before GW1.

**It had never once run.** Not degraded — never run. Checked against production on 2026-09-09,
every published gameweek:

| endpoint | rows | market | model |
|---|---|---|---|
| `/fixtures/3` | 160 | **0** | 160 |
| `/fixtures/4` | 160 | **0** | 160 |

### The cause, in five steps

1. football-data's `fixtures.csv` begins with a UTF-8 BOM.
2. It is served as `text/csv` with **no charset**, so `requests` falls back to ISO-8859-1 (the
   HTTP default for `text/*`) and `resp.text` returns the mark as the mojibake `ï»¿`.
3. `csv.DictReader` names the first column from that: **`ï»¿Div`**, not `Div`.
4. `fetch_upcoming` filters `if row.get("Div") != division: continue` — `None != "E0"` — so
   **every row was skipped**.
5. `[]` back to `_market_lambda_map`, `{}` forward to everything else, engine for all.

Ten Premier League fixtures with complete 1X2 + O/U lines were in the landed file that morning.
The code saw none of them.

### Why it survived four months

**Only the FIRST column is affected.** `parse_csv` reads `HomeTeam`/`FTHG` and never touches
`Div`, so the historical fit was perfect and the engine, the backtests and 533 tests were all
genuinely fine. `fetch_upcoming` is the only function in the codebase that filters on the first
column, and it is the only one that broke.

Then two pieces of deliberate, well-reasoned graceful degradation stacked:

> `fetch_upcoming`: *"Returns [] out of season / before books post lines."*
> `_market_lambda_map`: *"or {} if none are available... Never fails the precompute over odds."*

Both correct. Together they made **total failure byte-identical to a quiet Tuesday** — and
because the whole preseason genuinely was a quiet Tuesday, the silence was continuously
confirmed as correct. Same family as §16's contaminated benchmark: a number that looked fine
because nothing asked where it came from. Same family as the publish gate that read the wrong
key and reported success, and the dead capture schedule that looked like a quiet day.

**The rule worth carrying: every `return []` on a fallible path must distinguish "nothing to
report" from "I could not tell."** Here the distinguishing test was local and free — the file
held 165 rows across 20 divisions, and a division filter matching zero of them is a parse
failure, not an out-of-season condition. `fetch_upcoming` now raises on exactly that.

> **Corrected by §34.** The rule above stands; this example of it does not. A division filter
> matching zero rows is a normal day: 32 of 70 in-season copies have no Premier League rows.

### What else the investigation turned up

**Promoted clubs could never be priced.** `_market_lambda_map` resolved feed names through the
ENGINE's team map, whose candidates come from the fitted seasons — where a promoted club has
never appeared. Coventry and Hull scored 1.000 against the FPL names and still mapped to None,
so their lines were dropped: the clubs the engine is weakest on were also the ones denied the
better input. New `teammap.build_odds_team_map` resolves against the feed's own names. 8/10 →
10/10 on the landed file.

That map matches **stably**, not by best-score: "Man Utd" scores 0.667 against "Man City", above
threshold, so on a week where City play and United do not, naive matching hands City's odds to
United — a wrong lambda that looks entirely normal. An odds feed is always a partial slate, so
this is the normal case, not an edge one.

**football-data is a single point of failure, and it failed.** HTTP 503 across the whole site
from 2026-09-06 to at least 2026-09-09 — results and fixtures both. A validated input with one
unauthenticated host spends those days silently degraded. The Odds API is now the standby via
`oddsapi.upcoming_1x2_ou`, same row shape, on the BULK `/odds` endpoint: **2 credits for the
whole slate**, not 2 per fixture, against a 500/month free tier.

Verified live 2026-09-09 with football-data still down — `20/20 upcoming fixtures priced from
the market (0 unmapped, 0 malformed)`, source `the_odds_api`. 371/371 h2h markets carried
exactly {home, away, "Draw"}; 20/20 fixtures offered a 2.5 totals line; 15-21 books per event.
Prices are averaged across books because football-data's `Avg*` columns — what this project has
always fed to `market_lambdas` — are averaged decimal odds, so a fallback week stays comparable.

### The FDR band question, answered

The original worry was that market and model lambdas flowing through the same fixed bands
(`_ATTACK_BANDS`, tuned to the engine's range) would mean "attack FDR 2" says different things
in GW1 and GW7. Measured head-to-head, same 20 fixtures, both sources, n=40 team-rows:

```
lambda spread   market: mean 1.478  sd 0.465        engine: mean 1.419  sd 0.434
attack FDR      differs 19/40 (48%)  mean shift -0.07  mean |shift| 0.53
defence FDR     differs 19/40 (48%)  mean shift +0.25  mean |shift| 0.50
```

The market is ~7% more dispersed — directionally as predicted, but small. **Keep the absolute
bands.** A half-band mean disagreement with a near-zero SIGNED shift is symmetric: the sources
disagree about which teams are good, not about the scale, and no re-banding addresses that.
Percentile bands would be worse — "3" would always mean median, a genuinely easy week would
contain no 1s, and cross-week comparison is the entire purpose of a ticker.

The right response to the disagreement is disclosure, which is now shipped: `source` reaches the
UI (it was computed, serialised and served for months, and `TickerFixture` simply never declared
it), the tooltip names it per cell, and the legend states the rule — read off the payload, not
asserted, so the page describes the artifact it is actually rendering. `meta.market` carries the
same story into the artifact for the publish gate to read later.

Caveat on the numbers above: the engine side was fitted on landed copies as of 2026-08-22
because football-data was down for results too, so read 48% as an upper bound.

## 33. Two failures that only production could have (2026-09-28)

Found in a read-only audit of the live stack after three quiet weeks. Neither was visible from a
laptop, and both had a green test suite the whole time.

### The news digest outgrew its Lambda

Every `fpledge-news` run from **2026-09-26 12:00 UTC** timed out at 600s with 511 of 512 MB in
use. `load_corpus` read every capture ever landed, collected all their items, and only then
deduped. The corpus is ~150 re-reads of the same rolling feeds, so it held ~20x the unique items
at its peak. Reproduced against the production bucket before fixing:

| | unique items | peak RSS | time |
|---|---|---|---|
| before | 7,907 | **689 MB** | 46.8s |
| after (dedupe while reading, 8 captures at a time) | 7,907 | **183 MB** | 9.3s |

**Nothing was lost.** The raw capture and its index entry land *before* the digest step, so every
feed item from those runs is in S3. What broke was `serving/news.json`, frozen at 26 Sep 06:00
UTC. And the failure fed itself: EventBridge invokes asynchronously, Lambda retries a failed async
invocation twice, and each retry landed another full capture, so the next read was larger.

The alarm did fire, three times a day, and cleared itself about three hours later each time. An
alarm that flaps like that reads like noise in an inbox. That is worth a separate look.

**Runway, from the first real run on Lambda (2026-11-04): 12,665 items, 286 MB peak of 512, 129s
of 600.** The corpus load alone is 173 MB, measured from a laptop; a full run also fetches the feeds
and builds the digest. At 4.6 KB per item and ~130 new items a day, the end of the season is ~38,000
items and ~400 MB, inside 512 MB but not by much, with the runtime also growing with the capture
count. If the corpus has to outlive a season, bound the digest to a window or keep a rolling deduped
object rather than re-reading history.

The regression test asserts on what is **alive at the peak**, not on the output. The output was
correct all along, which is exactly why this shipped.

### `/model` had 404'd since launch

`GET /model` read `DATA_DIR/eval/model_card.json` straight off local disk. That file existed on
the laptop that built it and nowhere else, so on Lambda the honesty page — the page whose job is
earning trust for every other number on the site — said "No model card" from launch day. Its
test wrote the file to that same local path and passed.

Now the card is a serving artifact like `news.json`: written through `store.write_artifact`,
read through `store.read_artifact`, 503 when the store is unreachable. The card was regenerated
with current code (the only local one dated from 2026-08-04, before the September minutes-model
change) and published once. The precompute does not rebuild it: a walk-forward over a completed
season does not change week to week.

**It is built on 2024-25, not 2025-26, and the script's default now says so.** On 2025-26 the
clean pre-deadline FPL baseline covers 4 of 30 gameweeks (1,211 player-GWs), so the card would
set our 30-gameweek 0.378 against FPL's 4-gameweek 0.284. On 2024-25 it covers 29 of 30. With
current code: played-only per-GW Spearman **0.374 vs FPL 0.299**, MAE **2.013 vs 2.244**, ours
lower in 29/29 gameweeks — identical to §16.

### The family

Both are the same shape as §32 and the capture schedule before it: a path that behaved perfectly
on the machine it was written on, checked by tests that ran on that machine. The CI deploy
smoke-tests `/health`, CORS and `/team/0`, and now `/model` too: a missing card fails the deploy.

## 34. §32's guard was wrong, and half the market path was still dark (2026-11-04)

§32 made `fetch_upcoming` raise when a file had rows but none in our division, reasoning that the
file "always carries E0 in season". That was asserted from one morning's file. The first time the
check met a later file, eight weeks on, it raised on a file that had parsed perfectly.

Every refit lands `fixtures.csv`, so the assumption could simply be measured. **32 of the 70 refits
since GW1 landed a copy with other leagues' fixtures and no Premier League rows**, on top of all 15
preseason copies. It is mostly midweek: Wednesday 9 of 10 and Thursday 8 of 9 empty, against 6 of
31 from Saturday to Monday. The file carries PL rows for part of each week, not all of it.

The copy that matters most is the last one before each deadline:

| GW | deadline (UTC) | last landed | PL rows priced |
|---|---|---|---|
| 1 | Fri 08-21 17:30 | Fri 05:04 | **0** |
| 2 | Fri 08-28 17:30 | Fri 16:49 | 10 |
| 3 | Fri 09-04 17:30 | Fri 08:59 | **0** |
| 4 | Sat 09-12 12:30 | Sat 08:45 | 10 |
| 5 | Fri 09-18 17:30 | Fri 09:07 | **0** |
| 6 | Sat 10-10 10:00 | Fri 11:27 | 10 |
| 7 | Sat 10-17 10:00 | Sat 08:43 | 10 |
| 8 | Fri 10-23 17:30 | Fri 09:29 | **0** |
| 9 | Sat 10-31 11:00 | Sat 10:31 | 10 |

Every Saturday deadline had prices, with rows already there on the Friday morning. Four of five
Friday deadlines did not. GW2 did, from a run 40 minutes before its deadline.

**It is not clock time.** Friday 09-11 at 09:02 had PL rows and Friday 09-18 at 09:07 did not; what
differs is whether the round starts on the Friday. When rows appear on those days is unknown, with
GW2 the only data point, so a later refit might or might not help. The standby makes it not matter.

### What §32 would have shipped

Two faults, neither visible in its own tests:

1. **A false alarm.** On nearly half of in-season runs `meta.market.errors` would have told the
   public artifact "parse failure" about a file that parsed perfectly.
2. **A standby that could not stand by.** §32 verified the Odds API fallback live with a key in a
   local shell. The refit workflow passes no such key, so in production every one of those days fell
   back to the engine, and the report would have said only "no ODDS_API_KEY configured".

### The fix

The guard now raises only when the `Div` column is missing, which is what the BOM actually did. No
PL rows returns `[]` and falls through. `ODDS_API_KEY` is a GitHub Actions secret passed to the
fit step alone, at ~2 credits a call and roughly 30 a month.

**That key now runs beside a public artifact.** `_upcoming_odds` copies exception text into
`meta.market`, `requests` puts the full URL in its exception text, and the key travels in the query
string. `OddsApiClient._get` already built its messages without the URL, for an unrelated reason,
so a test now pins it. That test was checked by injecting the leak and watching it fail.

### The first run

A refit triggered by hand on 2026-11-04, a Wednesday with no PL rows in football-data's file:
`market odds [the_odds_api]: 20/20 upcoming fixtures priced from the market (0 unmapped, 0
malformed)`, `meta.market.errors` empty, publish gate passed. GW10 and GW11 are priced from the
market and GW12-17 from the engine. It cost 2 credits, as the bulk endpoint promises.

### Why this sat unmerged for five weeks: PuLP

`pulp>=2.8` had no ceiling and there is no lockfile, so CI installs the newest release on every run.
PuLP 4.0.0 removed `LpVariable.dicts`. Nine tests in `test_optimizer` and `test_season_sim` failed
with no change in this repo, and a red Python job blocks the deploy.

Production was not at risk: the API zip does not contain PuLP and `/team` uses `best_xi`, which is
plain Python. The ILP is offline-only. Capped at `<4`. The lockfile is still the real answer, since
any other dependency can do the same thing.

### The rule, refined

§32's rule stands: distinguish "nothing to report" from "I could not tell". The refinement is that
the test for "could not tell" must be derived from what the failure looks like, not from a belief
about what normal looks like. The BOM removed a column. Checking for the column cannot be wrong on a
normal day. Checking for "our rows are in the file" encoded an assumption nobody had measured, in a
project whose whole method is measuring those.

## 35. The daily refit learns nothing, and adding the current season as-is fails (2026-11-04)

**The refit is scheduled recomputation, not learning.** `gw.SEASONS` is three completed seasons, so
the Dixon-Coles fit gets the same data every day. Compared across published artifacts from 2026-08-21
to 2026-11-04, the same future fixture moved by at most 0.0004 expected goals. Player xG/xA, defensive
and bonus rates come from last season's totals and do not move either. What does change daily is
prices, ownership, availability and market odds, plus recent minutes once a player has four gameweeks.

Nothing scores live predictions against what happened. The publish gates catch broken, not worse.
Snapshots, news and props are collected and feed nothing. MLflow is a dependency that nothing logs to:
`experiment=` is never passed. And since the validation harness fits the current season alone, the
production configuration had never been measured at all.

### The replay

`fpledge/eval/season_fit.py`, run with `make season-fit`. It predicts 2023-24 to 2025-26 (1,140
matches) frozen, as production does, and rolling, with results to date. It is offline and changes
nothing. The decision rule is in the module docstring and was written before the first run. As a check
on the replay itself, 2025-26 next-match log-loss is 1.0484 here and 1.0482 from `walk_forward`.

Three and six weeks ahead decide, because market odds now cover the next two gameweeks:

| | cut-off | frozen | rolling | rolling, new-club guard |
|---|---|---|---|---|
| market gap (KL), all | 3 weeks | 0.0317 | 0.0257 | 0.0209 |
| | 6 weeks | 0.0317 | 0.0298 | 0.0234 |
| log-loss, all | 3 weeks | 0.9964 | 0.9826 | 0.9836 |
| | 6 weeks | 0.9964 | 0.9897 | 0.9873 |
| market gap, clubs with no history | 3 weeks | 0.0273 | **0.0755** | 0.0267 |
| | 6 weeks | 0.0273 | **0.0925** | 0.0287 |

For reference, the market's own log-loss on these matches is 0.9599.

**Verdict under the rule: DO NOT SHIP.** Plain rolling is worse on the market gap at six weeks in
rounds 5-10 (+0.0406, interval excludes zero), and its pooled gap does not clear zero.

### Why: a club with no history

The fit has no prior on a club it has barely seen, so a promoted side's rating comes from a handful
of games, up to the optimiser's bounds. Replaying this season's first rounds at next-match cut-off:

| match | rolling λ | frozen λ | market λ |
|---|---|---|---|
| Coventry v Hull, round 2 | 0.00-2.69 | 1.49-1.24 | 1.85-1.05 |
| Chelsea v Hull, round 4 | 0.01-0.93 | 2.24-0.90 | 2.75-0.71 |
| Hull v Aston Villa, round 3 | 1.50-0.01 | 1.05-1.94 | 1.06-1.71 |

**For clubs with history, rolling is clearly better at every horizon**: market gap 0.0322 to 0.0202 at
three weeks and 0.0228 at six, log-loss down 0.013 and 0.012, every interval excluding zero. Expected
goals land about a fifth closer to the closing line. This is a real signal hidden by a real defect.

Caveat: "no history" is few clubs. Luton, Ipswich and Sunderland in the verdict, Coventry and Hull in
2026-27 (direction only, 90 matches).

### The guard, tried once

Default rating until a club has 10 games in the fit. One value, chosen before running, not tuned, in a
throwaway script. It removes the new-club damage and passes everything except one line: at six weeks in
rounds 5-10 the market gap is still worse, by +0.0027 against -0.0151 in rounds 20-38. In all three
seasons individually the gap narrows at both deciding horizons, and 2026-27 agrees in direction.

**So under the rule it is still DO NOT SHIP, and the rule stands.** It was written to stop this being
argued away afterwards. This was also a second look at the same seasons, so even a pass would have been
exploratory.

### Weighting recent results more makes it worse

`half_life_days=180` was never tested: it appears in the code and nowhere in this record. Replayed at
60, 90, 120, 180, 270 and 365 days on the same three seasons, all with the guard. Gap to the market,
rolling, three weeks ahead:

| half-life | 60d | 90d | 120d | 180d | 270d | 365d |
|---|---|---|---|---|---|---|
| market gap | 0.0425 | 0.0312 | 0.0256 | 0.0209 | 0.0188 | 0.0184 |
| log-loss | 1.0069 | 0.9946 | 0.9885 | 0.9836 | 0.9818 | 0.9816 |

Shorter is worse at every horizon and in every season, with intervals excluding zero on both metrics
for 60, 90 and 120 days. Longer narrows the market gap with intervals excluding zero; its log-loss gain
over 180 does not clear zero. The gain flattens by 270. The likely reason is that goals in a single
match are noisy and club quality moves slowly, so a shorter memory mostly fits noise.

**Against production (frozen, 180 days), the guard with 270 or 365 days passes the rule on these
seasons**, including the line that failed at 180: rounds 5-10 at six weeks goes from +0.0027 to
-0.0025. This does not count as a pass. These seasons chose the setting, so they cannot also prove it.

### The held-out test

Fixed before looking: guard at 10 games, half-life 270 days, chosen over 365 because it gives up almost
nothing and reacts faster. The earlier idea of ignoring results until clubs have played about 5 games is
dropped as unnecessary. It is committed as `season_fit.CandidateEngine`, which reproduces the numbers
above exactly, and `scripts/compare_season_fit.py --held-out` runs it once, refusing if a result exists.

The test is against production on 2018-19 to 2022-23, under the same rule, with nothing dropped. All
five seasons have 380 matches with Pinnacle closing 1X2 prices, so the market gap and log-loss cover every
match. 2018-19 has no closing over/under, so the expected-goals gap, which does not decide, skips it.

"Untouched" means this: no replay has scored these seasons and no setting was chosen from them. They are
not unseen in every sense. 2020-21 to 2022-23 were training data for the development replays, and §26
and §27 scored players on 2022-23 under a different configuration.

Only SHIP moves the candidate forward, and then to a live comparison rather than to `gw.SEASONS`. Any
other verdict rejects it: changing a setting and re-running would make these development seasons too.

### Result: SHIP

Run once on 2026-11-04 from commit `0b9b50b`, which holds the candidate and the rule. 1,900 matches, each
forecast against production on the same match. Negative is better. The output is in
`data/eval/season_fit_held_out.json`, which git ignores, so this section is the record.

| | production | three weeks ahead | six weeks ahead |
|---|---|---|---|
| market gap | 0.0426 | 0.0230, −0.0197 [−0.0225, −0.0168] | 0.0258, −0.0169 [−0.0196, −0.0142] |
| log-loss | 0.9922 | 0.9696, −0.0226 [−0.0311, −0.0135] | 0.9727, −0.0195 [−0.0274, −0.0114] |

Change in the market gap, whose interval excludes zero in every cell below:

| | 2018-19 | 2019-20 | 2020-21 | 2021-22 | 2022-23 |
|---|---|---|---|---|---|
| three weeks | −0.0134 | −0.0113 | −0.0282 | −0.0204 | −0.0251 |
| six weeks | −0.0110 | −0.0088 | −0.0240 | −0.0178 | −0.0229 |

| rounds | 1-4 | 5-10 | 11-19 | 20-38 |
|---|---|---|---|---|
| three weeks | −0.0024 | −0.0049 | −0.0179 | −0.0286 |
| six weeks | −0.0026 | −0.0031 | −0.0136 | −0.0256 |

New clubs improved too: three weeks ahead the gap moved −0.0203 [−0.0285, −0.0123] and log-loss −0.0553
[−0.0934, −0.0189]. Nothing was worse in any stage on either metric.

Most of the gain is this season's results rather than the half-life. On the development seasons 270 days
alone took the frozen fit from 0.0317 to 0.0283, against 0.0188 with results added. Rounds 1-4 at six weeks
point the same way: those forecasts see almost none of the season, and the gap moves only −0.0026.

What this does not show:

- **Anything about players or points.** It scores match forecasts. Whether player rankings improve has not
  been measured, and market odds set the next two gameweeks, so the direct effect is on GW3+ of the ticker.
- **A gain in log-loss early in the season.** Rounds 1-4 and 5-10 do not separate from zero on log-loss at
  either horizon. The gain builds as results arrive.
- **Parity with the market.** The market's own log-loss here is 0.9518. It prices at kickoff and these
  forecasts are made weeks earlier, so this is not like for like, but the candidate is still behind it.
- **The production path.** The replay uses football-data's names directly and never runs `_load_inputs`.

### Next

The live comparison: the weekly scorecard, with the candidate run beside production and not published. Four
gameweeks are about 40 matches, which cannot re-prove this result. They are there to catch what a replay
cannot, which is the production path and the effect on players.

Going live changes `gw.SEASONS` and the fit in `_load_inputs`, and `scripts/fixture_ticker.py` carries its
own copy of both. The daily refit then picks up each new result with no other change. Adding 2026-27 also
maps Coventry and Hull, because `build_team_map` reads names from the matches. `knows()` then returns true
for a club still on the default rating, so `fallback_fixtures` would stop counting it.

Separately, the player-rate test (`validate_xp` extended to the production configuration) is what could
change next week's picks.

### Going live without the side-by-side run (2026-11-11)

The owner chose to ship after the held-out pass instead of running the candidate beside production for
four gameweeks. The rule's verdict was SHIP. The side-by-side was an extra step meant for the production
path, so that was checked once instead. The guard moved into `DixonColesModel(min_games=)`, and
production fits `gw.fit_engine`. The candidate's development numbers reproduce exactly after the move.

Both engines built GW11 through `build_payload` from a fresh bootstrap, sharing one market fetch:

- **Both pass `health_check` and `publish_gate`** against the live GW11 artifact. The candidate fits 100
  results from 2026-27. It maps Coventry and Hull, and fallback fixtures go from 2 to 0 because both clubs
  have 10 games, so the guard has already lifted.
- **Projections move.** Next-three-gameweek xP changes by 0.165 per player on average, and 15 of the top 20
  stay. The largest falls are Crystal Palace and Forest players, about 2 points over three gameweeks. The
  largest rises are Liverpool and Chelsea, about 1 point.
- **Hull is the one to watch.** Their expected goals against fall from 2.02 to 1.14 a game across the
  ticker, because they conceded 11 in 10. The market priced them weaker: Arsenal 2.89-0.54 at home to
  them in GW10, Brentford 1.99 away at Hull in GW8. A hard switch at 10 games is what was tested.
  Shrinking a new club towards the default would be a different candidate.
- **This season so far, direction only:** the market gap is 0.0221 for production against 0.0146 for the
  candidate on the next match, and 0.0156 three weeks ahead. Log-loss does not separate from zero on 100
  matches.

**Found on the way, not fixed here.** In the international break football-data's `fixtures.csv` still
listed GW10, played on 6 to 8 November. `_market_lambda_map` reported 10 of 10 "upcoming fixtures priced",
none of which is a GW11 fixture. Because the file had Premier League rows, the Odds API standby was never
asked. Every GW11 match and ticker row in the local build of the current engine came from the model, and
production ran the same code on the same file while its public `meta.market` says otherwise. Fix: drop
rows dated before today in `fetch_upcoming`, so a stale file falls through like an empty one. Until then
the engine prices next week too during a break, so this change moves GW11 xP by up to 1.03 points.

**Fixed 2026-11-13.** `fetch_upcoming` now drops rows dated before today, so a file left over from a played
gameweek falls through to the standby like an empty one. The live artifacts of 11 and 13 November both
carried `football_data 10/10` with every GW11 match from the model. The file had emptied by the evening of
the 13th, so GW11 would have reached the standby the next day anyway. The fix stops it recurring.

---

## 36. Player rates should update in-season, and recent form adds nothing (2026-11-13)

**Production's player rates were last season's, and zero below 270 minutes.** Per-90 xG, xA, defensive
contribution and bonus come from last season's totals all season. A player with under 270 Premier League
minutes last season gets zero for all four. On 2026-11-13 that was 53 of the 208 players with 450+ minutes
this season. Nicolas Jackson (Aston Villa, six goals, 0.54 xG+xA per 90) was projected at 2.00 points with no
goal or assist part. Rudoni, Belloumi and McBurnie were the same. Each club's expected goals are split
among players who have a rate, so their teammates were inflated too.

**The test.** `fpledge/eval/player_rates.py`, run by `scripts/compare_player_rates.py`. `validate_xp`
gained `prior_rates`, `prior_k` and `rate_half_life`, with its default path unchanged. Expected goals per
side come from closing odds, and minutes from the same model in every variant, so only the rates differ.
Scored from GW2 on players who played. The rule was committed in `0b2cb46` before any run.

Development seasons, 2023-24 to 2025-26 (111 gameweeks), each variant against production:

| variant | Spearman | change [95%] | MAE |
|---|---|---|---|
| production (last season, zero below 270) | 0.3498 | | 2.061 |
| this season only | 0.3664 | +0.0166 [+0.0098, +0.0233] | 2.067 |
| blend k=3 | 0.3744 | +0.0246 [+0.0200, +0.0293] | 2.043 |
| blend k=6 | 0.3739 | +0.0241 [+0.0196, +0.0288] | 2.041 |
| blend k=10 | 0.3734 | +0.0236 [+0.0190, +0.0280] | 2.041 |
| blend k=20 | 0.3720 | +0.0222 [+0.0177, +0.0266] | 2.042 |

The blend is `(this season's total + k x prior) / (this season's 90s + k)`. The prior is last season's
per-90 at 270+ minutes, otherwise last season's regulars at the player's position. k barely matters, and
the rule took 3. The candidate beat production in every season: +0.0228, +0.0235 and +0.0274.

**Recent form adds nothing, again.** Weighting this season's games by a 6-gameweek half-life moved the
k=3 blend by +0.0005 [-0.0003, +0.0014], so by the rule it was dropped. Recency on xG/xA alone measured
+0.002 in July. What changes a player's output, such as a new role or the penalties, shows up in a
season-to-date rate within a few weeks anyway.

**Held out, 2026-27 GW2-10, run once: SHIP.**

| | production | blend k=3 | change [95%] |
|---|---|---|---|
| all, 9 gameweeks | 0.3649 | 0.3871 | +0.0222 [+0.0132, +0.0307] |
| GW2-5 | 0.3743 | 0.3989 | +0.0246 [+0.0126, +0.0367] |
| GW6-10 | 0.3573 | 0.3776 | +0.0203 [+0.0087, +0.0319] |
| MAE | 2.092 | 2.058 | |

The size matches the development seasons. The rows came from our own landed event-live results, since
vaastav's 2026-27 copy stopped at GW6.

**What this does not show.** It is the harness, not production. Production's early-season minutes come
from last season until a player has four gameweeks, and its expected goals come from the engine beyond
the next gameweek. Points and decisions are not measured. And nine gameweeks are a confirmation of a
replicated effect, not a measurement of its size.

### Next

Put the k=3 blend into production. The per-gameweek data it needs is already landed by `pull_data.py`
and read point in time by `gw.py` for minutes. Two guards go with it. The precompute should refuse to
publish when a gameweek FPL has finalised is missing from the raw zone, since today a failed fetch only
warns and the rates would quietly run a week behind. And the artifact should record which gameweek its
rates run through.

### In production, and the player list it exposed (2026-11-13)

Building the change turned up a larger problem. Production's player list was `player_season`, the
history pull of 25 July, so identity, club and ownership were July's too:

- **117 current players had no projection at all**, 23 of them regular starters: Declan Rice (13.7%
  owned), Hull's goalkeeper Tzolakis (13.5%), Silva, Enciso, Suzuki.
- **30 players were projected for their July club**, such as Nørgaard at Arsenal (now Everton) and Konsa at
  Villa (now Arsenal), with that club's fixtures and goals.
- **Ownership was July's**: Groß 1.9% against 48.0% now, De Cuyper 2.1% against 47.7%. That breaks
  differentials, effective ownership and template risk.

`gw.current_players` now builds the list from today's bootstrap and joins last season's totals by
`code`. `models.rates` computes the k=3 blend from landed event-live gameweeks, and `compute_xp_records`
takes it through `rates=`. With `rates=None` the old path is unchanged.

**One difference from the test.** Production zeroes the attacking shares of a club whose squad has under
9,000 minutes of evidence (`LOW_COVERAGE`), and the harness never had that rule. Coverage now counts this
season's minutes as well, so Coventry, Hull and Ipswich, about ten gameweeks in, are treated like
everyone else, as the test treated them. A promoted club early next season is still protected.

**Two data guards.** The precompute refuses to publish when a gameweek FPL has finalised is not landed,
because a failed fetch used to only warn. A gameweek that has finished but is not yet finalised is a
normal day and does not block. The artifact records `source.player_data`: the rate method, the gameweek
it runs through, and any missing ones.

**GW11 built locally both ways** through `build_payload`, from a fresh bootstrap with one shared market
fetch (The Odds API, 17 of 17 fixtures, since football-data's file was empty):

- Both pass `health_check` and `publish_gate` against the live GW11 artifact. Records go from 555 to 672.
- Jackson goes from 2.00 (no goals) to 6.15, second over the next three gameweeks. Rudoni goes from 2.24 to
  5.28, McBurnie from 2.00 to 3.67. Haaland falls from 8.26 to 7.26 and Palmer from 5.94 to 5.67, partly
  because their teammates now carry shares.
- Players in both builds move 0.66 points over three gameweeks on average, and 11 of the top 20 stay.
- No negative or missing projections. The highest GW11 xP is 7.26.

The rate blend is measured (+0.022 held out). The list fix is a correction, not a model change. Their
combined effect on points is not measured; the weekly scorecard is where that will show.

## 37. Predicted vs scored on the player sheet, as published (2026-11-13)

The player sheet now shows each finished gameweek this season: what the site published before that
deadline next to what the player scored, plus season totals. `fpledge/history.py` builds it in the
daily precompute from two stored sources: each gameweek's serving artifact (`gw{N}.json`, frozen once
its deadline passes) and FPL's finalised event-live. The detail route carries it; the list route does
not.

**What it shows is what users saw, never a recalculation.** Rerunning old gameweeks with today's model
would make the past look better than it was. Three rules keep it honest:

- A projection counts only if its artifact was written after the previous deadline and before its
  own. All ten artifacts for GW1-10 pass. A later rerun, or last season's file under the same name,
  shows as "not projected".
- A player missing from that week's artifact is "not projected", never a zero, and counts in neither
  total. Rice and Tzolakis have no projection for GW1-10, because of the July player list (§36).
- The opponent comes from FPL's fixture for that week, not from the artifact. The artifact projected 30
  players for their July club. For those weeks `as_club` names that club, and the sheet says so:
  Jackson's GW1-10 projections were for Chelsea's matches while he played for Aston Villa. That
  explains his 10.2 predicted against 54 scored. A player whose club that week can't be told (he has
  moved since and is on neither side) gets no opponent rather than a guess. Twenty-five GW1-2 entries
  are like that.

The sheet leads with totals, because one player's single week is mostly noise. Haaland, for example,
was predicted 71.0 and scored 70.

Size: the history adds about 0.45 MB to the artifact now and about 1.7 MB by the end of the season.

## 38. The UI, simplified: answers first, the working one tap away (2026-11-14)

A page-by-page review (desktop and a 390 px phone, live site) found the site showed its working
as loudly as its answers: News ran to 24 phone screens, Differentials had 28 controls before the
first player, and one player sheet stacked 10 sections. It also found seven bugs, all fixed here:

1. **Developer text reached users.** With the advisor off, My team printed its setup (an API key
   and a pip command). The section is now absent while the advisor is off, and while it loads.
2. **Two pages were wider than a phone.** Predictions was 443 px (a 160 px minimum on the search
   box), which also pushed its sheet off-screen; the team page was 413 px (five 74 px shirts).
3. **The squad sheet was trapped.** The dashboard keeps `transform` from its fade-in, which made
   the sheet's `fixed` layer cover only the dashboard. `Sheet` now renders through a portal.
4. **Stale words**: "all 555" on Home; the model page's "dormant in preseason" and its script
   instructions. The model page's notes now come from `fpledge/model_notes.py` on every deploy.
5. **News repeated and mislabelled stories.** The digest now merges copies of one story (14 on
   14 Nov) and drops women's, youth, ticket and programme items that name no FPL player.
6. **Two player sheets** with different labels ("x_minutes", "λ 2.4/1.0"). Now one.
7. **Faint small text**: 40% black on white is 2.9:1. Secondary text uses one `--muted` colour
   (6.2:1 light, 8.0:1 dark) and sentences are at least 12 px.

**The structure now.** Four destinations (My team, Players, Fixtures, News), a tab bar on phones,
the model page in the footer, and a one-line footer with the legal text on Terms. Predictions and
Differentials are one Players page with views and a Filters sheet; the old routes redirect. The
player sheet shows three numbers and the next five fixtures, with the season so far, the xP
breakdown, ownership and form folded below, each with its headline on the right. Fixtures show
one number per cell. News is one collapsed row per club. The model page leads with this season's
live record, which the daily precompute now writes as `live_record.json`: over the 8 gameweeks
with FPL's forecast captured before the deadline, our ranking score averaged 0.32 against FPL's
0.29 on the same players, ahead in 6.

**A compiler trap worth knowing.** JSX text that starts with a space and contains an HTML entity
(`&apos;`) loses that space in this toolchain ("8gameweeks", "Chelseaplayer"). Where text after
a value or a tag needs an apostrophe, use a template string or an explicit `{" "}`.


**Desktop follow-up (2026-11-14, after it went live).** The phone checks passed; desktop didn't.
- **The sheet sat on the bottom edge.** It was meant to be a centred dialog, but its container always aligned to the bottom. The old sheet was tall enough to hide this; the folded one wasn't, and it climbed the screen as its sections opened. It now hangs from 7vh and grows downward.
- **The drag handle showed on desktop.** Plain CSS in `globals.css` sits outside Tailwind's layers and beat `lg:hidden`. The same flaw made the new `.text-muted` override every `hover:` colour; it's now an `@utility`.
- **Bright controls in dark mode.** With no `color-scheme: dark`, scrollbars, checkboxes and sliders rendered light.
- **The page shifted sideways when a sheet opened.** `scrollbar-gutter: stable` fixes it.
- **Controls and widths.** Mode switches share one segmented control (positions, fixture window and view, captain mode, horizon). News and the model page use a reading width.

## 39. Team news only: an allowlist, not a blocklist, and FPL's flags first (2026-11-14)

The news page still carried stories no FPL manager needs: the Christmas bear's name, shop sales,
stadium tours, quizzes, shirt auctions, award votes. §38's blocklist (women's, youth, tickets,
programme) could never keep up, because there is always another kind of junk. Of the 120 stories
on the page on 14 Nov, about 8 were team news.

**The rule (`fpledge/news_filter.py`).** A story stays only when its HEADLINE carries an
availability or selection signal (injury, suspension, return, team news / line-up / press
conference, manager change) and it is about the first team: it names a current player from that
club, it is a team-news piece, or it is a manager change. Whole words only; anything about
women's or youth sides is dropped even when a name matches (Lauren James is not Reece James).
Only the last 7 days. Reworded copies of one story merge ("Carrick sacked by Manchester United"
from the BBC and the Guardian). The old keyword cues matched fragments anywhere ("rest" in
"Forest", "ban" in "urban") and agreed with FPL 24% of the time. The old name matcher skipped
names under four letters, so it never found Tel.

**Measured on the collected corpus, 14 Nov:**
- Of 811 stories from the last week, 29 are team news: injuries and withdrawals (Manzambi,
  Xhaka, Brobbey, Guéhi, Gvardiol), Thiago's failed appeal, confirmed line-ups, press
  conferences, and the Man Utd and Palace manager changes.
- Of the 11 injury and suspension stories that name a player, 7 name one FPL has flagged
  itself. The other four were a disciplinary absence, an international-duty doubt, an
  old-injury interview and a red-card debate.

**The page.** Availability first: `flagged` in the digest is FPL's own list of doubtful,
injured and suspended players (85 on 14 Nov; "unavailable" is left out because it is mostly
loans), most-owned first, in FPL's words, with any story about each player underneath. Then
the week's team news, labelled Injury / Suspension / Return / Team news / Manager. A saved squad
narrows both to your players. The phone page went from about 6 screens (everything shown) to
about 3 (8 flagged players and 10 stories, each with "Show all").

`build_digest(..., team_news_only=True, bootstrap=boot)` is the page's mode; without it the
digest keeps its older shape for analysis. `.github/workflows/capture-news.yml` runs a capture
on demand (the Lambda still runs at 06/12/18 UTC).

**Four leaks, found on the live page the day it shipped (PR #9).** The first live capture kept
29 stories, and 9 of them were not what the rule meant:
- *The same manager change over and over.* 10 of the 29 were manager stories about two events
  (Carrick out and Pochettino in at Man Utd, Sage out at Palace): "poised to sack", "sacked",
  "sacked - live", a vox pop, a column. A club now keeps its newest manager story. This also
  freed Man Utd's six-story cap, which had been full of them: "Carrick explains Maguire injury"
  and the Man Utd line-up had been crowded out.
- *A story under the wrong club.* The Guardian tags an article with every club in it, so
  "Carrick denies risk of Manchester United sack" arrived on Aston Villa's feed. A manager story
  must now name its club in the headline (the club's FPL name, the Guardian's full name, or a
  short form: Villa, Palace, Forest, Spurs/Tottenham, Albion). "Appointed" alone no longer counts
  as a manager change: it was catching a chief executive and a sporting director.
- *Guardian columns.* The Guardian titles columns, letters and podcasts "Headline | Author"
  (141 of 1,133 Guardian items), and its news never; those are dropped. Club sites use "|" as a
  format ("TEAM NEWS | AFC BOURNEMOUTH"), so the rule is the Guardian's alone.
- *Women's sides that never say "Women".* Chelsea's and Brighton's sites run the women's head
  coach's pressers and injury news on the same feed, worded exactly like the men's ("Sonia
  Bompastor provides injury update on Buchanan and Malard"; "Albion v Liverpool | Ruiz & Symonds
  pre-match press conference"). The feeds carry no category, and a rule like "an injury update
  must name a first-team player" would also drop "Farke provides Leeds fitness update", the
  most useful kind. So the two coaches are named per club in `WOMENS_HEAD_COACHES`, from a sweep
  of every kept headline for names the corpus otherwise ties to women's football; nobody else
  turned up. "Lionesses" and "Players Cup" (the women's league cup) join the women's words.
  Coaches change, so this list needs a look when they do.

Same week, same corpus, after: 22 stories, of which 11 injury and suspension stories name a
player and 7 of those name one FPL has flagged. Still kept, because no simple rule separates them
from real news: an old-injury interview (Muniz), a red-card debate (Bogle), and two international
press conferences (King for England, Pochettino leaving the USA).

---

## 40. The match page: odds in plain numbers, predicted XIs in each club's own shape (2026-11-14)

Prompted by a look at DraftHound (drafthound.com/fpl), which shows win and clean-sheet chances
per fixture and a predicted XI per club with each player tagged by how often he starts. We had
computed both since August (`/matches/{gw}`: result, clean-sheet and over-2.5 chances, scorelines,
projected XIs) and shown neither: no page read the matches payload. This is stage 1 of the
September plan ("Match Lab"), done.

**The Fixtures grid** keeps Overall (difficulty 1-5) as its default and replaces the Attack and
Defence difficulty views with the chances themselves: Win % (from the matches payload), Goals
(expected goals, coloured by attack difficulty) and Clean sheet (coloured by defence difficulty),
so a colour means what it meant before. Rows rank by the chosen view. Every fixture links to its
match page. The page joins the two payloads by gameweek and clubs (`web/src/lib/odds.ts`); if the
matches payload fails, the grid still renders and those views print a dash.

**The match page** (`/fixtures/11-17-1`: gameweek, home id, away id): the win/draw/win bar, four
tiles (likeliest score, expected goals, clean sheets, over 2.5 and both to score), both predicted
XIs on the pitch, the six best FPL picks from the match (tap for the player sheet), and the
likeliest scores in a fold. A match in a later gameweek shows the odds and says the lineups come
in its week. The template "brief" (`brief.py`) is not shown: with no model key it only restates
the numbers already on the page.

**The predicted XI, fixed.** `lineup.projected_xi` took whichever legal formation held the most
expected minutes, which rewards any position with many part-time players: Arsenal came out 5-4-1
because five defenders each averaged 55+ minutes. It now takes the club's own shape, the FPL
position split it started with most in its last five single-fixture gameweeks
(`lineup.recent_starts`, from event-live `starts`). Over GW6-10 of 2026-27 that shape matched the
next match's 66 times in 100. Real shapes include 4-6-0 (Chelsea, Man Utd) and 3-6-1, which the
fixed formation list could not express; the list is now only the fallback, used when a club has
no recent matches or too few fit players for its shape (`basis: "minutes"`).

**The tags.** Each XI player carries `starts: [k, n]` over the same matches, and the page turns it
into a word. Measured over GW6-10 (players at clubs that played the next week, 3,360 cases): of
those who had started 5 of 5, 91% started the next match (Nailed); 4 of 5, 64% (Regular); 2 or
3, 51%, and 1, 29% (Rotation); none, 4% (No starts). FPL's own chance of playing replaces the
word when a player is flagged. In-sample and one season's worth: re-measure once more weeks land.

**A question the tags surfaced, not acted on.** Saliba (0 minutes in all ten gameweeks, now fit)
is in Arsenal's XI with "No starts" on him, at 69 expected minutes. That is the documented
fallback in `xp_table.compute_xp_records`: an all-zero minutes record cannot be told apart from
a new signing's missing data, so the player gets last season's average. For a player returning
from a long injury it is probably generous for his first games back. Changing it changes
projections, so it needs a measurement first, not a guess.

## 41. Chasing misses fails, keeper saves were wrong, and defensive contribution is under-projected (2026-11-14)

**The question.** If a player keeps scoring below his projection, should the projection come down?
Measured on the development seasons 2023-24 to 2025-26 with production's analogue (k=3 rate blend,
closing-odds lambdas), 111 gameweeks:

- A player's season-average miss (actual minus xP, weeks he played) is mostly noise: split-half
  reliability +0.33, +0.01 and +0.11.
- After GW10, the worst 10% had missed in 84% of their weeks, by 1.65 a week. Over the rest of the
  season they scored 0.11 a week *above* projection. The slope of later miss on earlier miss is
  +0.02 (after GW10) and +0.06 (after GW19).
- Adding a shrunk share of past misses, xP + β·Σmiss/(n+k) over k in 5-40 and β in 0.25-1, never
  beat production by more than +0.0006 and lost up to 0.014 at β = 1; MAE was worse every time.
- Finishing is not a within-season trait either: goals minus xG, first half against second half,
  r = +0.00, +0.06, -0.09.

So the model does not chase points. What a player does that lasts (minutes, xG, xA, defensive
actions, bonus) already reaches it through §36's rates and the recent-minutes model.

**But a persistent miss can be the model's own formula.** Roefs (Sunderland) scored 33 over
GW1-10 against about 42 projected, under in 8 of 10 weeks. His minutes were right (900 of 900),
Sunderland conceded 17 against 16.4 xGC, and he kept more clean sheets than expected. The whole
gap was saves: 20 saves for 4 save points, against about 17 projected. Two things were wrong:

- `x_saves = 3 x opponent lambda` used a constant nobody had measured. Keepers make about 2 saves
  per expected goal conceded (1.94 in 2026-27 to GW10; 2.09 in 2023-26).
- Save points were `x_saves / 3`, but FPL pays 1 per 3 saves in a match, rounded down. The
  goals-conceded penalty already does this rounding; saves never did.

Every keeper was projected about 0.8 save points a game too high (actual 0.62-0.67 a full game
against the formula's 1.46-1.47), most of all keepers of clubs that concede, whose high opponent
lambda bought them saves to cancel their missing clean sheets. In live GW11 all 19 starting keepers
sat between 3.87 and 4.80. §18's shots-based saves test addressed neither flaw.

### The test (`fpledge/eval/keeper_saves.py`, `scripts/compare_keeper_saves.py`)

The rule was committed in `34173c1` before any run. The harness gained `saves_per_goal`,
`save_points_mode` and a `breakdown_sink` for term-by-term audits; every default is unchanged.

Development, 2023-24 to 2025-26. Rule 1 measured c = **2.02** saves per expected goal conceded
(9,428 keeper fixtures). Against production:

| variant | keeper MAE | diff [95%] | keeper bias | all-player ρ change [95%] |
|---|---|---|---|---|
| floor (3.0, rounded) | 2.457 → 2.340 | -0.117 [-0.128, -0.106] | -0.36 → -0.07 | +0.0001 [-0.0004, +0.0006] |
| rate (2.02, linear) | 2.457 → 2.274 | -0.183 [-0.201, -0.167] | -0.36 → +0.06 | +0.0002 [-0.0007, +0.0011] |
| rate+floor | 2.457 → 2.176 | -0.281 [-0.309, -0.255] | -0.36 → +0.35 | -0.0009 [-0.0023, +0.0005] |

rate+floor had the lowest keeper MAE but its Spearman lower bound (-0.0023) missed the -0.002
margin, so rule 2 chose **rate**, which beat production in every season (-0.201, -0.173, -0.175).

**Held out, 2022-23, run once: SHIP.** Keeper MAE 2.757 → 2.594, -0.165 [-0.194, -0.135]; bias
-0.31 → +0.13; all-player ρ 0.3620 → 0.3619, -0.0001 [-0.0010, +0.0009]. 2026-27 GW2-10,
descriptive only because its keeper totals had been looked at: -0.168 [-0.225, -0.109], ρ
unchanged.

**In production.** `config.SAVES_PER_EXPECTED_GOAL = 2.02`, used by `xp_table`. Save points stay
linear, as the rule chose. On the live GW11 artifact every keeper falls by a third of his save
points: Verbruggen 4.80 → 4.50, Raya 4.78 → 4.47, Roefs 4.21 → 3.63, Leno 4.16 → 3.38, Walton
3.87 → 3.18. The spread widens from 0.93 to 1.32 points.

**What it leaves.** The rounding is still missing. The term audit below shows saves with the
measured constant but linear points still about 0.08 a keeper fixture above actual (roughly 0.3 a
game played). rate+floor's +0.35 played-only bias does not contradict that: on played rows only,
a backup who unexpectedly plays scores far above his projection, which inflates every
played-only bias. Testing the rounding needs a fresh rule judged on term-level calibration, on
weeks not yet played.

### The term audit: where else the formula, not the player, misses

Production's analogue on the development seasons, each expected term against the points FPL
actually awarded for it (`scratchpad audit`; not in the repo). Per player-fixture, all rows:

| | GK | DEF | MID | FWD |
|---|---|---|---|---|
| saves | 0.357 vs 0.158 | | | |
| defensive contribution | | 0.019 vs 0.058 | 0.008 vs 0.031 | |
| cards (no term) | -0.019 | -0.069 | -0.063 | -0.043 |
| assists | | 0.091 vs 0.072 | 0.176 vs 0.148 | 0.087 vs 0.115 |
| penalty saves (no term) | +0.018 | | | |

Everything else is within 0.03. 235 of 84,562 rows' rebuilt terms did not sum to FPL's total;
they were left in.

**Defensive contribution is the large one.** Pooled, it is diluted by the two seasons before the
rule. In 2025-26 alone, per game played: defenders expected 0.13, actual 0.42; midfielders 0.06
and 0.22. Part of that is the prior (2024-25 had no DC column, so the blend started at zero), but
not most: in GW21-38, with the prior down to about a tenth of the weight, defenders at full
games whom the model gave under a 10% chance hit the threshold 22% of the time, 10-20% calls hit
35%, and 20-30% calls hit 39%. `dc_point_probability` takes a Poisson tail of the player's
per-90 rate; defensive actions are far more variable game to game than Poisson (a centre-back
under siege clears 15), so the tail is too thin. The 2025-26 replay's largest defender misses
are this term: Mavropanos +23 points over the season, Truffert +15, Struijk +15, Hill +14,
Gabriel +12, Mukiele +12; and defensive midfielders: Palhinha +21, Casemiro +19.

**Cards** cost -0.21 points per 90 for defenders, -0.23 midfielders, -0.18 forwards, -0.08
keepers, and the model has no term for them. A player's own yellow rate is weakly a trait
(split-half +0.22, +0.11, +0.27). Casemiro -12, Cucurella -11 and Enzo Fernández -10 over 2025-26.

**Forwards' assists** run about 50% above the model (0.094 a game against 0.062); defenders' and
midfielders' are slightly below. FPL credits assists xA does not see (a won penalty, a shot
parried in), which xA-based shares cannot know about.

**Goals are not on this list.** The largest single misses (Haaland -37 over 2025-26, Gakpo -22,
Kroupi +29) are goals against xG, which the first part of this section shows does not carry over.

### Next

1. **Defensive contribution.** Replace the Poisson tail with an overdispersed one fitted on
   2025-26, the only finished season with the rule. 2026-27 GW2-10 is the held-out test: nothing
   here looked at this season's defensive numbers. Pre-register before running.
2. A card term at the position rate, shrunk towards it per player; forwards' assist share.
3. The start-probability model (`models/minutes.py` has promised a trained one since July): on
   these seasons, knowing who starts lifts ρ from 0.374 to 0.510, more than everything above.

## 42. Defensive contribution: the chance taken case by case, not at expected minutes (2026-11-14)

**§41's diagnosis was half wrong.** It blamed the Poisson curve and called the error threefold. On
2025-26, at a player's known mean (15+ full games), Poisson matches the hit rate within 0.03 in
every band: defenders averaging 8-10 actions hit 10 in 40% of full games, and Poisson says 40%.
Counts are only mildly overdispersed (variance/mean 1.38 for defenders, 1.13 for midfielders).
And the threefold size came from the development season's prior: 2024-25 had no defensive stat,
so 2025-26 rates started from zero and stayed shrunk. The held-out run below puts production's
real error at about 30% for defenders.

**What was actually wrong.** `dc_point_probability` takes the tail at the mean for EXPECTED
minutes, and expected minutes include the chance the player does not play. The tail is steep,
so for a rotation player that is far from "his chance if he plays, times the chance he plays": 60%
to start at 9 actions a full game gave 0.05 instead of about 0.22.

**The fix.** `xpoints.dc_point_probability_by_case` splits the minutes prediction into plays 60+
(`p_60`, at the minutes that leaves, clamped to 60-90) and comes on (`p_play - p_60`, at 22
minutes, the 2025-26 average for a 1-59 minute appearance), takes the tail in each and weights
them. The negative binomial is a second variant. Rule in `fpledge/eval/defensive_contribution.py`,
committed in `a33057d` before any run; scored by the DC Brier score over defender and midfielder
fixtures (MAE on total points is not a proper score for a mean and would punish raising a
too-low projection), with the usual all-player Spearman guard.

Development, 2025-26 (sizes fitted: defenders 20, midfielders and forwards 39):

| variant | Brier | change [95%] | all-player ρ change [95%] |
|---|---|---|---|
| by case | 0.0531 → 0.0513 | -0.0018 [-0.0022, -0.0014] | +0.0024 [+0.0015, +0.0033] |
| by case, NB | 0.0531 → 0.0507 | -0.0024 [-0.0028, -0.0020] | +0.0025 [+0.0016, +0.0035] |

The NB version was chosen and beat production in both halves (-0.0020, -0.0028).

**Held out, 2026-27 GW2-10, run once: SHIP.** Brier 0.0560 → 0.0545, -0.0014 [-0.0022, -0.0004];
all-player ρ 0.3870 → 0.3902, **+0.0033 [+0.0015, +0.0053]**, the first fix of this round to
move the ranking as well as the accuracy. DC points per projected fixture: defenders 0.157 →
0.202 against 0.219 actual, midfielders 0.059 → 0.085 against 0.083. Defender/midfielder MAE
barely moved (2.230 → 2.229, 1.876 → 1.882), as expected for a term that raises projections.

**In production.** `xp_table` calls `dc_point_probability_by_case` with
`config.DC_NB_SIZE = {"DEF": 20, "MID": 39, "FWD": 39}` and `config.SUB_APPEARANCE_MINUTES = 22`.
On live GW11 (recomputed from the published probabilities): nailed starters do not move and the
top tens barely change; rotation-risk players with high defensive rates rise. Fofana 2.36 →
2.85, Mendy 2.26 from 1.79, Disasi 2.42 → 2.83, Van Dijk 3.03 → 3.36; Mainoo 1.77 → 2.25, Lavia
2.09 → 2.46, Xhaka 2.18 → 2.48. Defenders +0.06 on average, midfielders +0.035, at most +0.49.

**What it leaves.** The split leans on `p_60` from the recent-minutes model, which is E6 in
`docs/MODEL_FIXES.md`. A start-probability model will sharpen this term too.

## 43. Cards and forwards' assists: stopped at development, and what the test itself got wrong (2026-11-14)

**The test** (`fpledge/eval/cards_assists.py`, rule committed in `58862a6` before any run): a card
term, -(yellows + 3 x reds per 90) x expected minutes / 90, with each rate blended towards last
season's position rate; and a per-position factor on assist shares. Scored by squared error of
total points over players who played, with the all-player Spearman guard. Held-out season
2022-23, never reached.

Development, 2023-24 to 2025-26. Assist factors measured: defenders 0.78, midfielders 0.84,
forwards 1.32. Card k: the position rate alone (k = inf) had the lowest squared error of the grid.

| candidate | squared error change [95%] | all-player ρ change [95%] |
|---|---|---|
| cards (position rate) | +0.0065 [-0.0040, +0.0165] | **+0.0012 [+0.0007, +0.0017]** |
| assists | -0.0014 [-0.0079, +0.0046] | +0.0001 [-0.0002, +0.0005] |
| cards + assists | +0.0175 [+0.0025, +0.0317] | +0.0011 [+0.0005, +0.0018] |

Rule 4 chose assists (lowest squared error), which beat production in 2024-25 only (+0.0003,
-0.0111, +0.0066). **Stopped: production stays, and 2022-23 is still unspent for both terms.**

**What the test got wrong.** Scoring only players who played is biased against any term that
lowers projections. A projection is an expectation over playing and not playing; the rows scored
are the ones where he played. So on those rows every outfield position already comes out under
by about 0.3 a game (defenders +0.31, midfielders +0.27, forwards +0.34; keepers, who nearly always
play when projected, +0.06), while over every projected row the §41 audit has the model *over* by
about the size of the missing cards. A card term moves the all-rows number towards zero and the
played-rows number away from it, and squared error on played rows reads that as worse. The same
effect is why rate+floor's keeper bias in §41 read +0.35. Every earlier test used played rows
too; their ranking guard is unaffected (a rank correlation within a gameweek does not care about
a level shift), but their accuracy halves are biased against downward terms.

The cards' ranking gain (+0.0012, interval above zero) is real on these seasons, and it went
nowhere because rule 4 chose by squared error. **A rerun under all-rows scoring is a change of
standard after a failure, so it waits for the user's decision**, and if made it must be
pre-registered with 2022-23 as the held-out.

**Keeper save rounding (E5) is parked.** FPL's per-match rounding takes 0.30-0.34 save points
off a keeper whatever his save volume (1.5 to 5 expected saves). A uniform shift changes no
keeper's rank and no pick; it would only make keeper totals honest. Not worth a test on its own.

### The retest, scored on players expected to play (2026-11-16)

The user asked for the retest, and for it to focus on players who are actually going to play. Both
point the same way: score every player the model **expected** to play (p_play >= 0.5 before the
deadline), whether or not he then did. The rows are chosen by the forecast, not by the result, so
the zeros of expected starters who missed out stay in. Rule committed in `2b7da80` before the run.

Development, 2023-26, on those rows:

| candidate | squared error change [95%] | all-player ρ change [95%] |
|---|---|---|
| cards (position rate) | -0.093 [-0.103, -0.083] | +0.0012 [+0.0007, +0.0017] |
| assists (0.78 / 0.84 / 1.32) | -0.031 [-0.037, -0.025] | +0.0001 [-0.0002, +0.0005] |
| cards + assists | **-0.111 [-0.124, -0.096]** | +0.0011 [+0.0005, +0.0018] |

Cards + assists was chosen and beat production in every season (-0.129, -0.124, -0.079).

**Held out, 2022-23, run once: INCONCLUSIVE.** Squared error -0.047 [-0.103, +0.009], ranking
+0.0004 [-0.0006, +0.0014]. Production stays. 2022-23 was a weaker stage than intended: with no
xG the season before, its rates run without a prior, and its midfielders and forwards were already
under-projected (+0.06, +0.22) where every other season had them over. 2026-27 GW2-10, reported
only: -0.125 [-0.150, -0.096], ranking -0.0012 [-0.0024, +0.0002].

**Confirmation, written before GW11 is played.** The same candidate, fixed, scored on 2026-27
GW11-18 only, run once after GW18 (`compare_cards_assists.py --confirm`, which refuses before).
Inconclusive again closes E3/E4.

**A finding for the minutes model (E6).** On players expected to play, the model is too high for
every position: development keepers -0.62 a game, defenders -0.35, midfielders -0.30, forwards
-0.25 (actual minus projected). Cards explain about 0.15 of the outfield gap and save rounding
about 0.3 of the keepers'; the rest says `from_recent` is too sure that a likely starter plays.
That is what a start-probability model should fix.

### Live on the owner's decision (2026-11-16)

After the inconclusive held-out run, the owner chose to put the tested candidate live: the model
over-projects every position on players expected to play, and cards are a real FPL deduction the
model ignored. **This did not pass its held-out test**, and is recorded as a decision, not a
result. The GW11-18 confirmation still runs once after GW18; if it says DO NOT SHIP, revert.

What went live is exactly the tested candidate: `config.CARD_RATES_PER90` (2025-26 regulars'
yellows and reds per 90 by position: keepers 0.073/0.0013, defenders 0.181/0.0083, midfielders
0.187/0.0048, forwards 0.147/0) through `expected_card_points`, and `config.ASSIST_SCALE` (0.78 /
0.84 / 1.32) on assist shares. The player sheet shows a Cards line so the parts still add to the
total. Refresh the card rates each summer.

On live GW11 (players above 2.5 xP): defenders -0.24 on average (-0.16 to -0.42), midfielders
-0.26 (-0.15 to -0.42), forwards -0.04 (-0.09 to +0.10). Forwards rise against midfielders:
Haaland 7.31 → 7.30 while Groß goes 6.39 → 5.97 and Palmer 5.66 → 5.35. The 2026-27 descriptive
run had the ranking slightly down (-0.0012 [-0.0024, +0.0002]); that is the risk being taken.

## 44. Minutes from a start-probability model (2026-11-16)

**What was wrong (E6, E9).** `MinutesModel.from_recent` averages the last six gameweeks, so a
player who played all six is certain to play: p_play 1.00. On 2025-26 those 6,549 player-matches
played 90% of the time and reached 60 minutes 87% of the time. That overconfidence sits on the
most-picked players, and it is why the cards retest found every position projected too high on
players expected to play. §19's oracle had already said knowing who starts is the largest gain
available (ρ 0.374 → 0.510).

**The model** (`fpledge/models/starts.py`). Four parts, each learned from a player's season-to-date
starts and minutes (14 features: starts and minutes over the last 1, 3 and 5, gameweeks since his
last start and appearance, season start rate, minutes when starting, position):
P(start), P(comes on | no start), P(60+ | start) by logistic regression, and minutes given a start
by linear regression; minutes off the bench are the training average. They combine into the same
`MinutesPrediction` as before. Serving is arithmetic on `models/start_model.json`; scikit-learn
is used only to fit, offline.

**The test** (`fpledge/eval/start_model.py`, rule committed in `0a78390` before any run). Scored by
squared error over every player either model expected to play, whether or not he did, with the
usual ranking guard. Exploration on 2025-26 had been looked at first and is disclosed in the rule.

- Rule 1: regularisation C barely mattered (log-loss 0.2476 / 0.2475 / 0.2476); C = 1.
- Rule 2, 2025-26 with the 2023-25 fit: squared error 8.243 → 7.902, -0.339 [-0.420, -0.261];
  **ranking ρ 0.3498 → 0.3716, +0.0219 [+0.0132, +0.0307]**; plays Brier 0.096 → 0.084.
- Rule 3: refit on 2023-26; that fit is `start_model.json`.

**Held out, 2026-27 GW2-10, run once: SHIP.** Squared error 7.666 → 7.463, -0.204 [-0.292,
-0.112]; ranking ρ 0.3891 → 0.3963, **+0.0073 [+0.0011, +0.0135]**; plays Brier 0.120 → 0.104.
The bias on players expected to play went from keepers -0.04, defenders -0.08, midfielders -0.17,
forwards -0.18 to +0.10, +0.01, -0.05, -0.07: E9 is gone. The ranking gain held out is a third of
development's.

**In production.** `gw.recent_history_by_code` reads starts beside minutes from event-live, and
`compute_xp_records(starts_by_gw=...)` uses the start model wherever it used `from_recent`. The
switch around it is unchanged: four gameweeks of evidence, and the all-zero guard, so Saliba
(no minutes this season) still gets last season's average and that question stays open.

GW11 built locally both ways (engine lambdas, no market odds): 672 players, mean change -0.01;
the 131 above 3.0 xP fall 0.33 on average, the old certainty taken out. The largest moves follow
the last match. Back from injury and coming off the bench: Collins 0.38 → 3.10, Wieffer 0.59 →
3.23, Ahoka 1.10 → 2.58. Off early last time: Xhaka 2.27 → 0.62 (3 minutes, calf), Dango 3.45 →
2.24 (four starts, the last two hooked at 45 or so).

**Is that right?** On 2023-26, a player who started and played under 30 minutes started the next
match 12% of the time (18% if he had started the three before); 30-55 minutes, 36% (40%); 85+,
88% (91%). Early exits are mostly knocks and tactical hooks, so the model reads them as history
says. **What it cannot do is use FPL's flag.** It was fitted without flags, and production then
multiplies by FPL's chance of playing, so a player flagged after an early exit is discounted
twice (Xhaka: the model's 0.36 to play, times FPL's 75%), and a player FPL calls fully fit gets
no credit for it. That is E6b in `docs/MODEL_FIXES.md`: fit with FPL's pre-deadline flags as
features, from our own snapshots, and test it on gameweeks not yet played.

## 45. The match page: a second opinion, and who takes the set pieces (2026-11-16)

Two sections from the original Match Lab plan ([[ai-match-analysis-plan]] in memory; §40 shipped
the rest), both built from numbers the pipeline already had. Nothing on the page is written by a
model.

**Our model's view.** A bookmaker-priced match shows the bookmakers' numbers, which the engine's
own prediction used to replace and discard. `matches.match_previews` now keeps the engine's
expected goals and result chances as `model` on every market-sourced preview (`None` when the engine
is the source, since there is nothing to compare). The page shows the two side by side, with one
sentence on the larger expected-goals gap ("Our model expects fewer Arsenal goals: 1.7 against the
bookmakers' 2.0"; under 0.2 either way reads "broadly agrees"). The explanation is the measured one:
on 1,900 held-out matches the bookmakers' closing odds scored log-loss 0.952 against the engine's
0.970 (§35), so the page leads with theirs and the model is a second opinion, not betting advice.
`model` reaches the page only after a precompute on this code; until then the section is hidden.

**Set-piece takers.** FPL's own order for penalties, direct free kicks, and corners and indirect free
kicks (`playermeta.set_pieces`, already on every asset). For each club the first taker who is in our
predicted eleven and not ruled out is highlighted. An injured or suspended taker is struck through
(Saka, thigh, GW11); a fit one outside the predicted eleven is faded, since he can still take one
off the bench (Gyökeres, Wissa). Shown for the current gameweek only, like the lineups.

Checked locally against the live API with the engine's GW11 view added by a proxy: phone 390 and
desktop 1440, dark and light, no horizontal overflow, no glued words.

**Still not built from the plan:** the written read (`brief.py` exists with its numeric guard; it
needs an Anthropic API key in the precompute), and key matchups (needs shot-location data, would
always be an approximation).

## 46. Match Lab, its own page (2026-11-16)

The owner asked for Match Lab as a destination of its own rather than a page reached by tapping a
fixture. The plan and its checklist are `docs/MATCH_LAB.md`; this is what was built.

**Two pages.** `/match-lab` is the hub: one card per match in a gameweek, kickoff order (UK time), with
the win/draw/win bar, expected goals, clean-sheet chances, the best pick from each side, an "our model
disagrees" flag when the engine's expected goals differ from the bookmakers' by 0.3 or more, and how
many of the two squads FPL has injured, doubtful or suspended. Arrows step through the eight
gameweeks in the payload; later ones are odds only. Sorting: kickoff, goals, clean sheet, model gap.
The cards are built on the server from `/matches` and `/predictions`, so the full player list never
reaches the browser. `/match-lab/[match]` is the match page moved from `/fixtures/[match]`, which now
redirects permanently (308) in `next.config.ts`; the Fixtures grid links to the new address.

**The match page's five sections**, under a sticky strip of links:

- Overview: the odds and tiles (§40), the written read when one exists, our model's view (§45), and
  form, each club's last five results, newest last, with goals for and against.
- Team news: FPL's injured, doubtful and suspended players for both clubs (as the projection used
  them), then up to three of the week's stories per club from the News digest.
- Lineups: the predicted XIs (§40, §44) and set-piece takers (§45).
- FPL: the captain pick (highest expected points in the match), a differential (highest under 10%
  owned), the best six picks, and each player's chance to score, to assist, or of a clean sheet while
  playing 60+. Score and assist chances are 1 − e^−x from the breakdown's expected goals and assists,
  which already allow for the chance he doesn't play; labelled as our model's.
- Scores: the likeliest six scores, both to score, over 2.5.

A later gameweek shows Overview and Scores and says the rest arrives in its week.

**Backend.** `matches.match_previews` gained `kickoff` (from `fixtures.kickoff_utc`) and `form`
(`matches.club_form`, every finished result this season, last five per club, newest first, unscored
rows skipped); previews now sort by kickoff within a gameweek. Both need a precompute after merge;
until then the hub shows "Gameweek N" in place of the time and form is absent.

**The flag count was wrong at first.** "Flagged" counted every player FPL lists as unavailable,
which is how it marks loanees and players who have left: one card said 22. The Match Lab now counts
only injured, doubtful and suspended (`lib/match-lab.ts isFlagged`), the News page's rule; cards read
4 to 11.

**A site-wide bug, found by the strip.** The main nav carries `sticky top-0`, but `.chrome-edge {
position: relative }` in `globals.css` sits outside Tailwind's layers and beat it, so the nav had
scrolled away with the page on every route since the interface pass of 2026-08-05; every second bar
written to stick at `--nav-h` stuck 48px below nothing. The rule now applies only to bars that are
not sticky or fixed, and the nav moved from z-30 to z-40 so in-page sticky rows (the Fixtures grid's
header) slide under it rather than over it; the sheet stays at z-50. Checked on Players, Fixtures,
News and My team at 390 and 1440: nav at the top, no overflow.

**The written read (Phase 4), wired but off.** `brief.py` now calls Claude Opus 5.5 (`claude-opus-5-5`,
effort low set explicitly since this model defaults to medium, `max_tokens` 16000 because it always
thinks) through `client.beta.messages.create` with `fallbacks="default"`, so a declined request is
re-run server-side on another model, and `generated_by` records the model that answered. The
precompute installs the `llm` extra and passes `ANTHROPIC_API_KEY` from a repository secret; with no
secret every briefing is the template and the page hides it. The run logs `n_briefs_written`: with a
key set and that at zero, narration is failing silently. The template itself said "The model makes
Arsenal 62% to win" when those were the bookmakers' odds; it now names whose odds they are. Never
run live: the first gameweek with a key must be read by hand before the section is trusted.

**Checked** locally against the live API, with a proxy adding this branch's kickoff and form:
phone 390 and desktop 1440, dark and light, no overflow, no glued words; the gameweek arrows, the
sort, the strip's anchors, a set-piece chip opening the sheet, the 308 redirect, and both empty
states (a later gameweek; a model-priced match with no comparison).

## 47. Boom, bust and score range: development passed, the held-out run failed, and the run was set up wrong (2026-11-21)

The plan is `docs/BOOM_BUST.md`. `models/distribution.py` turns a player's xP terms into the
probability of every points total by enumeration over the minutes cases; its mean is xP's
(exact for goals, assists, clean sheets, bonus and DC; within 0.01 for cards and conceded;
keepers sit lower because FPL rounds saves down, E5). The rule was committed before any run
(`812f098`, `fpledge/eval/boom_bust.py`).

**Development, 2023-26, leaving one season out: C0 (as built) chosen and every check passed.**
Pooled starter RPS: C0 1.32129, C1 (negative binomial) 1.32122, inside the tie; C2 (CDF map)
1.32317. On 33,681 starter-gameweeks: boom 0.170 predicted vs 0.173 actual, bust 0.714 vs 0.708,
10+ 0.034 vs 0.042; largest fifths gap 0.019; boom skill against a flat rate +0.0225 [+0.0176,
+0.0271]; 10+ and bust both beat the best xP-only curve; PIT deciles 0.097-0.107. The fit was
frozen in `models/points_dist.json` (`bae9eb3`).

Season by season (reported, deciding nothing), 2025-26 missed the bust rate (0.697 vs 0.662) and
2023-24 and 2025-26 each missed a fifths check. A pooled pass can hide single seasons that fail.

**Held out on 2022-23, run once: DO NOT SHIP.** Checks 1, 2, 4 and 5 failed: boom 0.179 vs 0.222,
bust 0.734 vs 0.699, 10+ 0.027 vs 0.045, top PIT decile 0.143. Boom skill passed (+0.0439).
The rule stands: nothing displays.

**The run was misconfigured, and that is most of the failure.** `compare_boom_bust.py` copied
production's k=3 rate blend from `compare_start_model.py`, whose held-out season is 2026-27. On
2022-23 the prior season is 2021-22, when FPL published no xG: every player's prior xG/90 is
0.000. The earlier 2022-23 held-outs (keeper saves, cards and assists) knew this and ran
`use_prior=False`; this one did not. So in 2022-23 every attacker's rates were dragged towards
zero: xP for midfielders 2.22 against 2.63 actual, forwards 2.25 against 2.68. By part of the
season (diagnosis after the verdict, deciding nothing):

| Gameweeks | MID/FWD xP vs actual | boom | bust | 10+ | PIT first/last decile |
|---|---|---|---|---|---|
| 2-12 | 1.69 vs 2.56 | 0.164 / 0.261 | 0.785 / 0.707 | 0.001 / 0.038 | 0.133 / 0.190 |
| 13-25 | 2.26 vs 2.59 | 0.183 / 0.225 | 0.733 / 0.693 | 0.029 / 0.045 | 0.110 / 0.142 |
| 26-38 | 2.58 vs 2.76 | 0.186 / 0.189 | 0.696 / 0.701 | 0.044 / 0.051 | 0.108 / 0.106 |

The misses shrink as the zero prior fades. 2025-26's bust miss in development has the same
shape: its prior season had no defensive-contribution stat (§42).

**What is spent.** 2022-23 is spent for this question, and its outcomes have now been looked at
part by part, so it can't decide a retest. 2026-27 is the first season whose prior has every stat
(xG and DC both exist in 2025-26), and it has not been used for this question.

**Lessons.**
- Any 2022-23 run must pass `prior_rates=None`: its prior season has no xG.
- A season whose prior lacks a stat is not a calibration test, only a comparison between
  variants, because the bias cancels in comparisons and not in calibration.
- Check the harness settings of a held-out run against the season's data, not against the last
  script's.

**Next is the owner's call:** a new rule held out on 2026-27 with the frozen fit unchanged, wait
for more 2026-27 gameweeks first, or shelve it.

## 48. Boom/bust, second rule: what really failed, the fixes, and a new test (2026-11-22)

**Correction to §47.** The misconfigured prior was not the whole story. Run on its own three
development seasons with real outcomes, the frozen first-rule fit fails the first rule's checks
in two of three full seasons (2023-24 fifths; 2025-26 rates and fifths) and in every season's
GW2-12. The pooled development pass hid this. A correctly set-up 2022-23 run would probably have
failed too.

**Taken apart (development seasons only; nothing on 2026-27).** Windowed gaps with intervals over
whole gameweeks:

| | GW2-12 bust gap | 10+ |
|---|---|---|
| 2023-24 | +0.024 [+0.013, +0.034] | under in every window |
| 2024-25 | +0.018 [+0.004, +0.033] | under in 2 of 3 windows |
| 2025-26 | -0.045 [-0.063, -0.026] | under in every window |

- **Noise.** A team's clean sheet and goals are shared by its five or so defenders, so a short
  window is far noisier than independent rows. Team clean sheets swing ±0.03-0.05 between
  windows on about 250 team-matches (SE ≈ 0.027). The first rule's point tolerances and my
  independent-draw simulation (false-fail 20% on 11 gameweeks) both understated this.
- **A thin haul tail, the one real defect in the distribution.** 10+ predicted 3.4%, actual 4.2%.
  Keepers 2.0% against 3.8%, midfielders and defenders about a fifth short, forwards right.
  Causes: a keeper's bonus after a clean sheet averages 0.04-0.39 with 0-2 saves and 2.3-2.6
  with 6+, but the table ignored saves; a defender's after a clean sheet is 0.34 without
  defensive contribution and 0.94 with it; a goal and an assist in one match come 21-25% more
  often than independence gives, while goals, assists and two-goal games are each right.
- **2025-26 is a harness artifact.** Its prior season has no defensive-contribution stat, so the
  k=3 blend held every rate near zero all season (defenders' DC points 0.08 a fixture predicted,
  0.39 actual, GW2-12). Production's prior season, 2025-26, has the stat, so this cannot happen
  live in 2026-27.
- **Season drift, mostly unfixable.** 2023-24's odds under-predicted goals (the stoppage-time
  season), so clean sheets were too high early. An in-season level correction per position and
  term was tried: it barely moved GW2-12, where there is least to correct from, and made 2024-25
  worse. Dropped.
- **Keeper xP (E5) shows here too.** Harness keeper xP runs 0.25-0.36 a fixture above actual in
  every window, all from save points: production still pays saves / 3 without FPL's rounding.
  The distribution already rounds down, so its keeper mean sits below xP. That gap must close
  (ship E5) before the distribution can display next to xP.

**The second rule** (`eval/boom_bust.py`, committed before any run of it):
- **Harness:** 2025-26 takes defensive contribution's prior from this season's position rate to
  date (`validate_xp(inseason_prior=)`).
- **Candidates**, fitted leave one season out:
  - B0, as built;
  - B1, bonus also split by keeper save points and outfield DC, both enumerated with bonus;
  - B2, B1 plus a shared goal-assist part, fitted to the actual count of goal-and-assist games.
- **Development bar:** the rates (overall and by position) in every season's windows and full
  season, judged by gameweek-block intervals that must reach inside the tolerance (boom and bust
  ±0.02; 10+ ratio 0.8-1.25); per full season, fifths, skill, not-worse-than-xP and PIT in the
  same interval form; pooled, the first rule's five checks plus the rates by position.
- **Choice:** the first of B0, B1, B2 that passes with RPS within the tie.
- **Confirmation:** 2026-27 GW2 to the last landed final gameweek (GW10 today), from our own
  landed results, run once.

**Second-rule development, run 2026-11-22: no candidate passes, so nothing displays.**
2026-27 was not touched.

| | 2023-24 | 2024-25 | 2025-26 | Pooled GK 10+ ratio | Bar |
|---|---|---|---|---|---|
| B0 | fail | fail | fail | 1.96 | FAIL |
| B1 | fail: DEF bust | fail: DEF bust GW2-12 | fail: GK 10+ GW13-25 | 1.40 | FAIL |
| B2 | = B1 | = B1 | = B1 | 1.40 | FAIL |

- **What the fixes did.**
  - The 2025-26 harness fix closed that season's bust miss: −0.035 → −0.004
    [−0.013, +0.006].
  - The B1 bonus split took keepers' 10+ from half the actual rate to 1/1.4 of it.
- **B2 is B1.** Its link was fitted at 0.0 in every fold. The "21-25% more goal-and-assist
  games" in the diagnosis was my error: I compared against independence over all rows, ignoring
  minutes. A player who doesn't play gets neither, which already links the two, and the
  distribution's minutes cases model that. Given he plays 60+, the actual count is no higher
  than independence.
- **What B1 still fails:**
  - DEF bust: 2023-24 full season +0.039 [+0.023, +0.053] and GW2-12 +0.049; 2024-25 GW2-12
    +0.049 [+0.028, +0.075].
  - Keepers' 10+ in 2025-26 GW13-25: ratio 2.74 [1.38, 4.14].
- **Cause of the DEF misses: xP's clean-sheet chance, not the distribution.** Production and the
  harness both use exp(−opponent λ) from the odds. Pooled over 2022-26 (3,040 team-matches) it
  says 25.8% against 24.2% actual, with the overstatement concentrated in strong defences (top
  fifth 43.6% against 40.8%). By season it was 2023-24 that missed: 25.0% against 20.7%. The
  other three seasons were within 1.2 points.
- **Saves are not the cause of the keeper miss.** Poisson saves slightly over-predict big-save
  games (6+: 12.1% against 10.4%).

**Where it stands.**
- The remaining defender miss lives in xP's clean-sheet term, which the site already shows. A fix
  there is a production xP change (a MODEL_FIXES entry with its own test), not a boom/bust
  candidate. E5 (keeper save rounding) is in the same position.
- Any third boom/bust rule would sit on top of those fixes. 2026-27 is still unused for this
  question.
- The owner's call: fix clean sheets and E5 in xP first, or stop boom/bust here.

## 49. Keeper save rounding (E5), and what is and is not wrong with clean sheets (2026-11-22)

**Why now.** Boom/bust's second rule failed development (§48): defenders' bust and one keeper
10+ window. The plan agreed with the owner was to fix clean sheets and E5 in xP first, each as its
own tested fix, then write a third boom/bust rule on top. Looking closer changed the clean-sheet
half.

**Clean sheets: no change at team level.** exp(−λ_opp) from closing odds against team clean
sheets, 2022-23 to 2025-26: 25.8% against 24.2% pooled, but 2023-24 alone is 25.0% against
20.7%, and every other season is within 1.2 points (−0.3, −1.2, −0.7). In 2023-24 goals ran above
the market's line until about GW26 (1.64 a team against 1.55 priced, GW1-25), and the market then
caught up. That is the market misjudging a season, not the formula. In 2025-26 keepers' clean
sheets ran 1.3 points under and defenders' 0.8 over on the same teams' matches, which is the noise
level. Goals given the market's rate are slightly less spread than Poisson (dispersion about 0.94
across parts of seasons), worth about a point: too small to tell from a season's noise. A
constant correction fitted on 2023-26 would over-correct 2025-26 and still miss most of 2023-24.

**What is wrong, and small: E10.** FPL counts a clean sheet over the minutes a player is on the
pitch. Midfielders who came off before 85 kept one 33.5% of the time, against 25.4% for the full
match and 32.8% over their minutes (3,656 fixtures, every season). Defenders who came off did not
(25.0%), because a defender comes off when his side is chasing or hurt. Midfielders' clean-sheet
points run 0.016 a fixture under; changes no pick, parked (`docs/MODEL_FIXES.md`).

**E5, keeper save rounding.** Rule committed first (`64875fe`, `fpledge/eval/save_rounding.py`),
judged on the term itself against the save points FPL awarded, over keepers the model expected
to start, at production's settings.

| 2023-26, development | 2023-24 | 2024-25 | 2025-26 | pooled |
|---|---|---|---|---|
| awarded save points a fixture | 0.668 | 0.589 | 0.541 | 0.599 |
| production (x_saves / 3), gap | −0.263 | −0.330 | −0.327 | −0.307 [−0.334, −0.279] |
| rounded, gap | +0.030 | −0.036 | −0.030 | −0.012 [−0.039, +0.016] |

Keeper squared error 7.640 → 7.539, −0.10 [−0.17, −0.03]; keeper bias −0.34 → −0.04. All-player
ρ 0.3939 → 0.3931, −0.0008 [−0.0015, −0.0001]: inside the −0.002 guard, and reliably a touch
negative, because honest keeper numbers rank keepers slightly lower against outfielders. All
three rules pass.

**In code, not merged.** `compute_xp_records` pays `expected_save_points(x_saves, x_minutes)`
(`2936980`, branch `fix/save-rounding`). GW12 built locally (engine lambdas): every keeper falls
0.24-0.31, Trafford 4.47 → 4.17, Raya 4.17 → 3.87, Walton 2.77 → 2.48; one pair swaps by 0.02.
**Next:** `python scripts/compare_save_rounding.py --confirm` once GW15 is final (about
2026-12-14), run once: SHIP if the rounded term's interval reaches within ±0.05 of awarded and
production's does not. Or the owner ships it first as a decision and the confirmation still runs.

**What this means for boom/bust.** E5 brings xP's keeper mean into line with the distribution,
which already rounds. It does not touch the cells that failed: defenders' bust in 2023-24 and in
GW2-12 of 2023-24 and 2024-25 follows the market's clean-sheet level in those stretches, and the
keeper 10+ window (2025-26 GW13-25) is the keeper tail. A third rule under the second rule's bar
would fail the same defender cells, since no formula change moves them. Whether the bar should
allow for the market's own season-level error is a change of standard after a failure, so it is
the owner's call.

**Merged on the owner's decision, 2026-11-30.** PR #17 went in before the confirmation, so live
keeper numbers carried the rounding as a decision from GW14 (the first precompute after the merge
ran after GW13's deadline).

**Confirmation, 2026-12-26: SHIP.** `python scripts/compare_save_rounding.py --confirm`, run once
on `main` at `3fade6a` after `make pull` landed GW11-16. 2026-27 GW12-15, keepers the model
expected to start, 80 keeper fixtures; closing odds priced all 160 played fixtures.

| 2026-27 GW12-15 | projected | awarded | gap | 95% interval |
|---|---|---|---|---|
| production (x_saves / 3) | 0.912 | 0.650 | −0.262 | [−0.358, −0.134], clear of ±0.05 |
| rounded | 0.604 | 0.650 | +0.046 | [−0.049, +0.173], inside |

Reported, deciding nothing: keeper squared error 8.431 → 8.473, +0.04 [−0.13, +0.26]; keeper
bias −0.11 → +0.20 over these four weeks; all-player ρ 0.2993 → 0.2995, +0.0002 [−0.0067,
+0.0055]. The rounding stays, and GW12-15 is spent for the save term. The run printed two
`ConstantInputWarning`s: they come from the harness's FPL-baseline column, which the this-season
loader leaves at zero and which plays no part in this rule.

## 50. Boom/bust, third rule: a range and labels, no percentages; development passes in part (2026-11-22)

§49 (keeper save rounding, and why clean sheets were not changed) is in PR #17.

**Why a third rule.** The second rule's B1 failed only on rates, and the failing defender cells
follow the market's clean-sheet level (§49), which no formula change removes. A displayed
percentage carries that error. A range is less exposed, and a comparison between players of one
position at a similar xP hardly at all. So the third rule (`1511f1a`, written before any run)
changes what would display: **no percentage anywhere.** Per player and gameweek, a likely range
(10th to 90th percentile) and, for outfielders, two labels against same-position players at a
similar xP: "high ceiling" (relative boom chance in the top third) and "steady" (relative bust
chance in the bottom third). Each position's range and each label is decided on its own. The
harness rounds keeper saves (E5) so xP matches production once PR #17 merges.

**Development, 2023-26, leave one season out.**

Range, worst of below/inside/above (actual minus predicted), tolerance ±0.03:

| | GK | DEF | MID | FWD |
|---|---|---|---|---|
| 2023-24 full | −0.011 | −0.018 | −0.012 | −0.005 |
| 2024-25 full | +0.005 | +0.011 | −0.007 | −0.012 |
| 2025-26 full | −0.014 | +0.007 | −0.015 | +0.009 |
| pooled | −0.010 | −0.011 | −0.011 | −0.007 |

Every GW2-18 window passes too (worst MID 2025-26, inside −0.027 [−0.036, −0.019]). **Range: all
four positions go on.**

Labels, lift over xP peers (labelled minus the rest, after a line on xP within season, position
and peer band):

| | high ceiling (boom) | steady (bust) |
|---|---|---|
| 2023-24 full / GW2-18 | +0.032 / +0.034 | −0.048 / −0.042 |
| 2024-25 full / GW2-18 | +0.044 / +0.043 | −0.055 / **−0.034 [−0.070, +0.004]** |
| 2025-26 full / GW2-18 | +0.029 / +0.020 | −0.047 / −0.045 |
| pooled DEF | **+0.015 [−0.003, +0.033]** | **−0.008** |
| pooled MID | +0.049 [+0.036, +0.061] | −0.064 |
| pooled FWD | +0.035 [+0.010, +0.063] | **−0.011** |

The model's own lift matches what happened (high ceiling, pooled: +0.037 claimed, +0.035 actual).
**High ceiling goes on for midfielders and forwards; defenders do not get it. Steady is dropped**:
it missed 2024-25 GW2-18 and was not clear for defenders or forwards. Its share also swung from
15% to 68% by season, because the defensive-contribution rule (2025-26) moved bust chances
against a reference from earlier seasons: an unstable label, rightly out.

**Saved.** B1 refit on 2023-26 with the label reference, `models/points_dist.json`.

**Next.** `python scripts/compare_boom_bust.py --confirm3` once 2026-27 GW18 is final (about
2026-12-31), run once: each position's range ships if its below/inside/above stay within ±0.03;
high ceiling ships for midfielders and forwards if its lift over them is above zero. Nothing
displays until then, and nothing is built for display yet. The same week the cards confirmation
(E3/E4) runs.

**Data side built the same day (`fde56eb`), nothing served.** `compute_xp_records(dist_sink=…)`
collects each fixture's distribution inputs and `gw.attach_outlook` stores `score_outlook` =
`{lo, hi, high_ceiling}` on each expected starter's records (`p_play` ≥ 0.5; one outlook over a
double gameweek), with a summary in `meta.score_outlook`. The API projection leaves the field out,
so nothing reaches the site; a failure is reported in the meta and never blocks a precompute
(`config.OUTLOOK_COMPUTE` turns it off). GW12 built locally: 313 starters in 0.08 s; midfielders
37% and forwards 43% labelled high ceiling. The bottom of a starter's range is nearly always 1, so
a display should lead with the top end. GW12 is unplayed and nothing on 2026-27 is scored against
results before `--confirm3`. Plan and display design: `docs/BOOM_BUST.md`.
