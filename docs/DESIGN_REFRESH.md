# Design refresh: proposal and implementation instructions

Written 2026-11-16. Part 1 is the proposal, for the project owner. Part 2 is the work order, for
the model that implements it. A stronger model reviews the result afterwards, using the report
described in section 9.

---

## Part 1 — The proposal

### What is wrong today

The site works and its accessibility groundwork is good, but it looks like a wireframe:

1. **One flat surface.** Every card, tile and chip is the page colour with a hairline outline,
   often an outlined box inside an outlined box.
2. **No type hierarchy.** The code uses 22 font sizes and about 80% of text is 11–13px. Page
   titles are 22px.
3. **Green means everything.** It marks the active tab, the active filter, the main button, the
   points numbers, links, badges and "easy fixture", so it no longer points at anything.
4. **Mixed shapes.** Full pills, 16px cards and 4px chips sit side by side.
5. **A heavy Fixtures grid.** Each fixture is a solid block of saturated colour.
6. **Wasted space.** Home is a 512px column on a desktop screen. My team has a small fixed pitch
   beside a mostly empty column. On a phone the squad builder's search sits below the fold.
7. **Two bugs.** Page content shows through the navigation bars, and three status pills use
   light-theme colours on the dark theme.

### What changes

| Area | Today | After |
| --- | --- | --- |
| Surfaces | Page colour everywhere, outlined | Three tones: page, card, tile inside a card |
| Light theme page | White | Off-white `#f5f6f7`, with white cards |
| Type | 22 sizes | 8 sizes; page titles 24px (28px on desktop) |
| Green | Selection, buttons, numbers, badges | Main action, projected points and links only |
| Selected states | Green fill | Neutral fill |
| Shapes | Pills, 16px, 12px, 10px, 4px | 14px cards, 8px controls, 4px badges; round only for circles and bars |
| Navigation bars | 72% opaque | 92% opaque |
| Fixture cells | Solid colour block | Tinted tile, with the number in the normal text colour |
| Match win bars | Club colours | One neutral ramp (club colours fail for blue v blue, and for white) |
| Home, desktop | One narrow column | Two columns: headline and button on the left, the live top five on the right |
| My team, desktop | Small pitch, thin right column | Larger pitch; totals, captain and transfer in the right column |
| Squad builder, phone | 15 chips above the search | The picked squad folds to one line |
| Players | Subtitle, pill row, toolbar, caption | Underlined tabs, toolbar, caption |
| Page width | News and Model are narrower, so the title jumps | One left edge on every page |

### What does not change

No behaviour, data, copy or route changes, apart from the few named below. No new dependencies.
The motion, focus rings, touch targets and reduced-motion rules stay as they are.

### Not in this round

- **An explicit home/away marker.** Capitals for home and lower case for away stays. "ARS (H)"
  does not fit a 58px phone fixture cell or the Next 3 chips, and using it in only some places
  would give the site two conventions.
- **A pitch in the home hero.** The hero shows the live top five as a ranked list instead. A
  pitch would need the squad optimiser's output on the landing page.
- **Navigation changes.** The model page stays in the footer.
- **A component library.** The hand-rolled components stay.

---

## Part 2 — Instructions for the implementer

You are changing the look of a Next.js 16, React 19, Tailwind v4 site in `web/`. Do the four
commits below in order. Each one must pass the checks in section 8 before you start the next.

Where this document gives exact code or class names, use them as written. They were compiled
against this project's Tailwind (4.3.3) and the colours were checked for contrast. Where it gives
a rule, apply the rule to every matching place, including places it does not list.

**When something does not match what this document describes, stop and write it in the report.**
Do not improvise a design decision. A smaller correct change is worth more than a larger guessed
one, because the reviewer has to find every guess.

### 1. Before you start

1. The work needs the Match Lab files. Check that `web/src/components/match-hub.tsx` exists on
   `main`:
   ```bash
   git fetch origin && git ls-tree -r origin/main --name-only | grep match-hub.tsx
   ```
   If that prints nothing, pull request #16 has not been merged. Stop and tell the owner.
2. Create the branch from `main`: `git switch -c design/refresh origin/main`.
3. Confirm the starting point is clean. All three must pass before you change anything:
   ```bash
   cd web && npx tsc --noEmit && npm run lint && npm run build
   ```
4. To see the site: run `make serve` in the repository root (the API, port 8000) and
   `cd web && npm run dev` (the site, port 3000). The local data only covers gameweeks 1 and 2,
   which is enough. The sample squad is at `/team/0`.
5. Line numbers in this document are from commit `5547538`. They drift as you edit, so search
   for the quoted text.

### 2. Rules for the whole job

- Change only files under `web/src/`. Do not touch `fpledge/`, `tests/`, `infra/` or `.github/`.
- Do not change `web/src/lib/risk.ts`. A Python test reads it.
- Do not change behaviour, data fetching, routes, types in `lib/api.ts`, or any visible text,
  except where a step says so.
- Do not add dependencies.
- Do not remove or weaken: the `:focus-visible` outline, `.tap`, `.press`, the sheet transitions,
  the reduced-motion, reduced-transparency and increased-contrast blocks in `globals.css`.
- Keep the existing comments. When you change what a comment describes, correct the comment.
- Everything drawn **on the pitch** keeps its fixed colours: pitch markings, shirt badges, name
  labels, the captain "C", and the on-pitch tags (`TONE` in `match-lab.tsx`, the points chip in
  `pitch.tsx`). The pitch is not a themed surface.
- One commit per section 4, 5, 6 and 7. Do not push and do not open a pull request unless the
  owner asks.

### 3. The system

These are the only values to use. Sections 4–7 say where.

**Surfaces**

| Token | Light | Dark | Used for |
| --- | --- | --- | --- |
| `--background` | `#f5f6f7` | `#0a0a0a` | The page |
| `--surface` | `#ffffff` | `#131415` | Cards, lists, tables, sheets, inputs |
| `--surface-2` | `#eceef0` | `#1c1d1f` | A box inside a card or sheet |

**Classes added in section 4**

| Class | What it is |
| --- | --- |
| `card` | Surface, hairline border, 14px radius. Every free-standing container. |
| `tile` | Surface-2, 8px radius, no border. A box inside a `card` or a sheet. |
| `btn-primary` | The one main action in a view. |
| `btn-quiet` | Every other button with a border. |
| `rounded-card` / `rounded-control` / `rounded-badge` | 14px / 8px / 4px |

**Type sizes (px):** 10, 11, 12, 13, 15, 18, 24, 28, 32. Also 16 on text inputs only, and 34/42
on the home headline only. Write them as `text-[15px]`; do not use `text-sm`, `text-lg` and so on.

**Green.** `var(--accent)` fills and `var(--emerald-text)` text are allowed for exactly three
things: the main action in a view, a projected-points number, and a text link. Status colours are
separate and stay: the ok/warn/info flags in `ui.tsx`, the position badges, the swap confirmation
in `pitch.tsx`, win/draw/loss squares, and the risk bands in `lib/risk.ts`.

---

### 4. Commit 1 — Foundations

Message: `style(web): surfaces, type scale, radii and accent rules`

This commit is mostly find-and-replace. It changes how every page looks but moves nothing.

#### 4.1 `web/src/app/globals.css`

**a.** In the first `:root` block, change `--background: #ffffff;` to `--background: #f5f6f7;`
and add:

```css
  --surface: #ffffff;
  --surface-2: #eceef0;
  --accent: #047857;                    /* 5.5:1 under white */
  --accent-fg: #ffffff;
  --accent-hover: #065f46;
  --rose-bg: rgba(225, 29, 72, .10);
  --card-shadow: 0 1px 2px rgba(16, 24, 40, .05);
```

**b.** In `:root[data-theme="dark"]` **and** in the `:root:not([data-theme])` block inside
`@media (prefers-color-scheme: dark)`, add:

```css
  --surface: #131415;
  --surface-2: #1c1d1f;
  --accent: #10b981;                    /* dark text on it: 6.6:1. White on it fails. */
  --accent-fg: #04231a;
  --accent-hover: #34d399;
  --rose-bg: rgba(225, 29, 72, .16);
  --card-shadow: none;
```

**c.** Directly after the existing `@theme inline { … }` block, add:

```css
@theme {
  --radius-card: 14px;
  --radius-control: 8px;
  --radius-badge: 4px;
}
```

**d.** Directly after the existing `@utility text-muted { … }` block, add:

```css
/* A free-standing container: one tone above the page, so it separates by tone and the border
   only has to be a hairline. */
@utility card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 14px;
  box-shadow: var(--card-shadow);
}

/* A box inside a card or a sheet. No border: an outline inside an outline is what made the old
   pages read as a wireframe. */
@utility tile {
  background: var(--surface-2);
  border-radius: 8px;
}

/* The one main action in a view. */
@utility btn-primary {
  background: var(--accent);
  color: var(--accent-fg);
  border-radius: 8px;
  font-weight: 600;
  &:hover { background: var(--accent-hover); }
  &:disabled { opacity: .4; cursor: not-allowed; }
}

/* Every other bordered button. */
@utility btn-quiet {
  background: var(--surface);
  color: var(--fg);
  border: 1px solid var(--line);
  border-radius: 8px;
  font-weight: 600;
  &:hover { border-color: var(--muted); }
}
```

**e.** In `.chrome`, change `72%` to `92%`. Rewrite the comment above `.chrome-strong` so it no
longer quotes 72%. Leave `.chrome-strong` itself alone.

#### 4.2 Surfaces

Apply to every file under `web/src/`.

| Find | Replace with |
| --- | --- |
| `rounded-2xl border border-[var(--line)]` | `card` |
| `rounded-2xl border border-black/10` … `shadow-sm` … `dark:border-white/10` on one element (the order varies) | `card` |
| The class string in `Card` in `components/ui.tsx` | `"card " + className` |
| `hover:bg-black/[.02] dark:hover:bg-white/[.03]` | `hover:bg-[var(--chip)]` |
| `bg-[var(--background)]` in `components/fixture-ticker.tsx` (3 places, the sticky cells) | `bg-[var(--surface)]` |
| `var(--background)` in `captain-compare.tsx`, `live-chart.tsx`, `season-history.tsx` (a ring around a dot or badge) | `var(--surface)` |

Then three named places:

- **`components/sheet.tsx`, the panel.** Replace `rounded-t-[20px] border border-black/10 bg-white`
  with `rounded-t-card border border-[var(--line)] bg-[var(--surface)]`, replace `lg:rounded-[20px]`
  with `lg:rounded-card`, and delete `dark:border-white/10 dark:bg-[#0a0a0a]`. Then delete
  `lg:rounded-[20px]` from every `<Sheet className=…>` call site.
- **`components/pitch.tsx`, `PitchFrame`.** Replace
  `rounded-2xl border border-black/10 shadow-sm dark:border-white/10` with
  `rounded-card border border-[var(--line)]`. Keep the gradient classes.
- **Boxes inside a card or a sheet.** An element that has its own border, sits inside a `card`
  or a sheet, and is not a row divider becomes a `tile`: remove its `border`, `border-…` and
  `rounded-…` classes and add `tile`. Known cases: the bench slot button in `pitch.tsx`, `Tile`
  in `match-lab.tsx`, the stat tile (line 56) and the swap option button (line 233) in
  `player-sheet.tsx`. Give a `tile` that is a button `hover:bg-[var(--chip-strong)]` in place of
  its old hover border. Leave row dividers (`border-t`, `border-b`) and the amber notice and
  risk-band boxes in `player-sheet.tsx` as they are, apart from their radius.

#### 4.3 Borders

Everywhere except the pitch markings and shirt badges in `pitch.tsx`:

| Find | Replace with |
| --- | --- |
| `border-black/10` or `border-black/15`, with its `dark:border-white/…` partner | `border-[var(--line)]` and delete the `dark:` partner |
| `border-black/[.06]`, with its `dark:` partner | `border-[var(--line)]` and delete the `dark:` partner |

#### 4.4 Radii

| Element | Radius |
| --- | --- |
| A container: card, list, table wrapper, panel, the pitch | `card` supplies it, or `rounded-card` |
| A control or chip taller than 20px: button, input, select, chip, tag, the `Segmented` track, a hover highlight | `rounded-control` |
| A badge 20px tall or less: `PEN`, a difficulty digit, a small status tag | `rounded-badge` |
| A circle (same fixed width and height), a count bubble, a bar or track (`h-1.5`, `h-2`, `h-2.5`), the sheet grip, the name label on the pitch | keep `rounded-full` |

Every other `rounded-full` becomes `rounded-control` or `rounded-badge` by the height rule. Every
`rounded`, `rounded-md`, `rounded-lg`, `rounded-xl`, `rounded-2xl` and `rounded-[…px]` becomes one
of the three named radii.

One exception: in `components/segmented.tsx` the track is `rounded-control` and each button
inside it is `rounded-[6px]`, so the inner corner follows the outer one. Also give the track
`bg-[var(--surface)]`.

#### 4.5 Type

| Find | Replace with |
| --- | --- |
| `text-[9px]` | `text-[10px]` |
| `text-xs` | `text-[12px]` |
| `text-[14px]`, `text-sm` | `text-[15px]` |
| `text-[16px]`, `text-base` | `text-[15px]`, except the two below and text inputs |
| `text-[17px]`, `text-[19px]`, `text-[20px]`, `text-lg`, `text-xl` | `text-[18px]` |
| `text-[22px]` (the three page `<h1>`s) | `text-[24px] md:text-[28px]` |
| `text-3xl` | `text-[32px]` |

- The captain's name in `captain-compare.tsx` and the points cell in the desktop table in
  `players-explorer.tsx` go from 16 to `text-[18px]`.
- Every text `<input>` gets `text-[16px] md:text-[15px]`. An input under 16px makes iPhone Safari
  zoom the page on focus. There are four: two "Search player or club" boxes, the team ID box and
  the question box in `advisor-chat.tsx`. Range and checkbox inputs are not text inputs.
  Give each `rounded-control border border-[var(--line)] bg-[var(--surface)]` and remove its old
  radius, border and background classes.
- Leave 10, 11, 12, 13, 18, 24 and the home headline's 34/42 alone.

#### 4.6 Green

| Where | Change |
| --- | --- |
| A filled main-action button or link: `bg-emerald-600 … text-white`, with any `hover:bg-emerald-500` | Remove those and its radius class; add `btn-primary`. Cases: "Build a squad", "Get my GW plan", "View my team", "Copy share link", "Show N players", "See the sample team", and the send button in `advisor-chat.tsx` |
| A bordered secondary button with a text label: "Auto-pick", "Clear", "Filters", "Reset XI", "← Edit squad", "Show 20 more", "Show all N", the suggested questions in `advisor-chat.tsx` | Remove its border, radius and `hover:border-emerald-…` classes; add `btn-quiet`. "Clear" keeps a red hover: `hover:text-[var(--rose)]` |
| Your own message bubble in `advisor-chat.tsx` (`bg-emerald-600 … text-white`) | `bg-[var(--accent)] text-[var(--accent-fg)]` |
| Any `hover:text-emerald-600` | `hover:text-[var(--fg)]` |
| `focus-visible:ring-2 focus-visible:ring-emerald-600` on a link (the match card in `match-hub.tsx`, the fixture tile in `fixture-ticker.tsx`) | Delete both classes. The global focus outline in `globals.css` already covers links |
| `chip(on)` in `players-explorer.tsx` | on: `border-transparent bg-[var(--fg)] text-[var(--background)]` |
| `ON` and `OFF` in `pagination.tsx` | `ON`: `border-transparent bg-[var(--fg)] text-[var(--background)]`. `OFF`: `border-[var(--line)] text-muted` |
| The active desktop link in `nav.tsx` | `bg-[var(--chip-strong)] text-[var(--fg)]`, with `rounded-control` |
| The active phone tab in `nav.tsx` | `text-[var(--fg)]` |
| The formation badge in `pitch.tsx` and `match-lab.tsx`, the `PEN` badge, the marked taker chip in `match-lab.tsx` | `bg-[var(--chip-strong)] text-[var(--fg)]` |
| The count bubble on "Filters" | `bg-[var(--fg)] text-[var(--background)]` |
| Any `hover:border-emerald-600` or `hover:border-emerald-500` | `hover:border-[var(--muted)]` |
| The open state of the "i" button in `explained.tsx`, the hover of the theme toggle | `border-[var(--muted)] text-[var(--fg)]` (as a `hover:` on the toggle) |
| `text-emerald-600` (wordmark, home headline, points numbers, "see all") | `text-[var(--emerald-text)]` |
| `accent-emerald-600` on range and checkbox inputs | `accent-[var(--accent)]` |
| The budget bar's `"#059669"` in `squad-builder.tsx` | `"var(--accent)"` |
| The score bars in `Scorelines` in `match-lab.tsx` (`bg-emerald-600`) | `bg-[var(--muted)]` |
| The captain "C" in `captain-compare.tsx` (not the one on the pitch) | `bg-[var(--accent)] text-[var(--accent-fg)]` |
| `RESULT_TONE.W` in `match-lab.tsx` | `bg-[var(--emerald-deep)] text-white` |

If you find a green that fits none of these rows and is not a status colour from section 3,
list it in the report and leave it.

#### 4.7 Checks for commit 1

Run from the repository root. Each must print nothing unless a result is stated.

```bash
# radii: only the three named ones
grep -rnE 'rounded-(2xl|xl|lg|md|sm)|rounded-\[|rounded([^-a-z]|$)' web/src | grep -v 'components/segmented.tsx'

# type: only the scale
grep -rnE 'text-\[(9|14|17|19|20|22)px\]|text-(xs|sm|base|lg|xl|2xl|3xl)([^a-z0-9-]|$)' web/src

# 16px is for inputs only
grep -rn 'text-\[16px\]' web/src | grep -v 'md:text-\[15px\]'

# green
grep -rnE 'emerald-600|hover:border-emerald|accent-emerald|hover:bg-emerald' web/src

# hardcoded surfaces
grep -rnE 'bg-white( |"|$)|bg-\[#0a0a0a\]|dark:bg-white/5' web/src

# borders: must print exactly 5 lines, all in web/src/components/pitch.tsx
grep -rnE 'border-(black|white)/' web/src
```

Paste the output of `grep -rn 'rounded-full' web/src` into the report, and beside each line say
which of the four kept cases in 4.4 it is.

---

### 5. Commit 2 — Fixture cells and Match Lab colours

Message: `style(web): tinted fixture cells, neutral win bars, themed status pills`

#### 5.1 `web/src/lib/clubs.ts`

Add below `fdrGlyph`. Do not change `FDR_COLOURS` or `fdrGlyph`.

```ts
/**
 * A fixture tile's background: the difficulty as a tint of the surface, not a solid block.
 * Text on a tint is always var(--fg). The lowest contrast is 9.1:1 (dark, band 1). Muted text
 * is NOT legal on bands 1 and 5 in the light theme (4.1:1 and 3.5:1).
 */
const FDR_TINT: Record<number, string> = {
  1: "color-mix(in srgb, #16a34a 36%, transparent)",
  2: "color-mix(in srgb, #16a34a 18%, transparent)",
  3: "var(--chip)",
  4: "color-mix(in srgb, #ea580c 20%, transparent)",
  5: "color-mix(in srgb, #dc2626 36%, transparent)",
};

export function fdrTint(rating: number): string {
  return FDR_TINT[rating] ?? FDR_TINT[3];
}
```

#### 5.2 `web/src/components/split-cell.tsx`

`SplitCell` prints the value only; the tile owns the colour. Remove the `style` prop from its
`<span>` and remove the `py-[5px]` padding from both of its returns. The value keeps
`text-[13px] font-bold leading-none tabular-nums`. Remove the `fdrColour` and `fdrGlyph` import
if nothing in the file uses it. Rewrite the comment above `SplitCell`, which says the band takes
the full colour.

#### 5.3 `web/src/components/fixture-ticker.tsx`

In `FixtureCell`, inside `fixtures.map`:

- Import `cellValue` from `@/components/split-cell` and `fdrTint` from `@/lib/clubs`.
- Compute `const v = cellValue(f, o, lens);`
- The tile class becomes
  `"flex h-11 flex-col items-center justify-center gap-1 rounded-control"`. Delete `overflow-hidden`
  and the border.
- Give both the `<Link>` and the `<span>` tile
  `style={{ background: v ? fdrTint(v.band) : "var(--chip)" }}`.
- On the `<Link>`, replace the hover border class with
  `hover:ring-1 hover:ring-[var(--muted)]`.
- The opponent label becomes
  `<span className="font-mono text-[11px] font-semibold leading-none">`. Delete its background,
  padding and `truncate` classes.

The blank and "later" cells become
`flex h-11 items-center justify-center rounded-control border border-dashed border-[var(--line)]`,
keeping their text classes.

In `FdrLegend`, each swatch uses `style={{ background: fdrTint(n) }}` and `text-[var(--fg)]`.

#### 5.4 `web/src/components/next3-strip.tsx`

The chip background becomes `fdrTint(f.fdr)` in place of the inline `color-mix`. The small digit
badge keeps `fdrColour` and `fdrGlyph`.

#### 5.5 Win bars: `match-hub.tsx` and `ResultBar` in `match-lab.tsx`

In both `parts` arrays, the colours become:

| Segment | Colour |
| --- | --- |
| Home | `"var(--fg)"` |
| Draw | `"color-mix(in srgb, var(--fg) 18%, transparent)"` |
| Away | `"color-mix(in srgb, var(--fg) 50%, transparent)"` |

Delete `ring-1 ring-inset ring-black/10 dark:ring-white/15` from the segments. Remove variables
that are now unused. The shirts beside the team names stay.

#### 5.6 Status pills

| Where | Change |
| --- | --- |
| "Our model disagrees" in `match-hub.tsx` | `bg-amber-100 … text-amber-900` → `bg-[var(--amber-bg)] text-[var(--amber-fg)]` |
| "N injured or doubtful" in `match-hub.tsx` | `bg-rose-100 … text-rose-900` → `bg-[var(--rose-bg)] text-[var(--rose)]` |
| The tag in `ClubNews` in `match-lab.tsx` (about line 492) | the same two swaps |

Do not change `TONE` in `match-lab.tsx`. Those tags sit on the pitch.

#### 5.7 Checks for commit 2

```bash
# must print exactly 2 lines, both inside TONE in match-lab.tsx
grep -rnE '(amber|rose)-100' web/src

# must print nothing
grep -rn 'ring-black/10' web/src
```

Look at `/fixtures` in both themes with each of the four views. The five bands must be told apart
at a glance, and every number must be easy to read.

---

### 6. Commit 3 — Players, squad builder, page width

Message: `style(web): players tabs, folding squad list on phones, one page edge`

#### 6.1 `web/src/components/page-shell.tsx`

The `<main>` always uses `max-w-5xl`. Wrap `{children}` in
`<div className={narrow ? "flex max-w-3xl flex-col gap-4" : "contents"}>`. The title then starts
at the same place on every page, and the News and Model pages keep their reading width.

#### 6.2 Players

In `web/src/app/players/page.tsx`, remove the `subtitle` prop. The caption line under the toolbar
already says the same thing.

In `players-explorer.tsx`, replace the views row (the `<div>` under `{/* views */}`) with:

```tsx
<div role="group" aria-label="View"
  className="-mx-4 flex gap-5 overflow-x-auto border-b border-[var(--line)] px-4 [scrollbar-width:none] md:mx-0 md:px-0">
  {VIEWS.map((v) => (
    <button key={v.id} onClick={() => pick(v.id)} aria-pressed={view === v.id}
      className={`press flex min-h-10 flex-none items-center border-b-2 text-[15px] font-semibold ${
        view === v.id ? "border-[var(--fg)] text-[var(--fg)]" : "border-transparent text-muted hover:text-[var(--fg)]"
      }`}>
      {v.label}
    </button>
  ))}
</div>
```

`chip()` stays. The Filters sheet still uses it.

#### 6.3 Squad builder on a phone

In `SquadBuilder` in `squad-builder.tsx`:

- Add `const [showPicks, setShowPicks] = useState(false);` beside the component's other hooks,
  **above** the `if (viewing && complete)` return. A hook below a conditional return is a bug.
- Replace `<SquadSlots picks={picks} onRemove={remove} />` with:

```tsx
<button type="button" onClick={() => setShowPicks((v) => !v)} aria-expanded={showPicks}
  className="btn-quiet press flex min-h-10 items-center justify-between px-3 text-[13px] md:hidden">
  <span>{`Your squad · ${picks.length} of ${SQUAD_SIZE} picked`}</span>
  <span className="text-muted">{showPicks ? "Hide" : "Show"}</span>
</button>
<div className={showPicks ? "" : "hidden md:block"}>
  <SquadSlots picks={picks} onRemove={remove} />
</div>
```

From tablet width up nothing changes: the button is hidden and the list is always shown.

#### 6.4 Checks for commit 3

- Switch between `/players`, `/news`, `/model` and `/fixtures` on a desktop width. The page title
  must not move sideways.
- On `/players`, pick each view, then open Filters and change the sort. No tab is underlined
  after a custom filter, and the caption reads "Your own filters."
- On `/squad` at phone width, the search box is visible without scrolling once a squad is
  picked. "Show" and "Hide" work.

---

### 7. Commit 4 — Home and My team layouts

Message: `style(web): two-column home, larger pitch and decision column on My team`

#### 7.1 Home: `web/src/app/page.tsx`

In `topPicks`, change `.slice(0, 4)` to `.slice(0, 5)`. Replace the component's `return` with the
structure below. Keep the existing headline, paragraph, helper text and the three door links
word for word.

```tsx
return (
  <main className="mx-auto grid w-full max-w-5xl flex-1 content-center gap-8 px-4 py-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,400px)] lg:items-center lg:gap-x-12 lg:py-16">
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-3 text-center lg:text-left">
        {/* the existing <h1> and <p>, unchanged */}
      </div>
      <div className="flex flex-col gap-3 lg:items-start">
        <Link href="/squad" className="btn-primary press flex items-center justify-center gap-2 px-5 py-3.5 text-[15px]">
          Build a squad <span aria-hidden>→</span>
        </Link>
        <p className="text-center text-[13px] text-muted lg:text-left">{/* the existing helper text */}</p>
        <TeamSearch collapsible />
      </div>
    </div>

    {top && (
      <Link href="/players" className="card press flex flex-col p-4 hover:border-[var(--muted)]">
        <span className="flex items-baseline justify-between pb-1 text-[12px] font-semibold text-muted">
          <span>Top projected · GW{top.gw}</span>
          <span className="text-[var(--emerald-text)]">see all →</span>
        </span>
        <ol className="flex flex-col">
          {top.players.map((p, i) => {
            const club = getClub(p.team);
            return (
              <li key={p.element_id} className="flex items-center gap-3 border-t border-[var(--line)] py-2.5 first:border-t-0">
                <span className="w-4 flex-none text-right font-mono text-[12px] tabular-nums text-muted">{i + 1}</span>
                <Jersey primary={club.primary} secondary={club.secondary} pattern={club.pattern} width={26} height={25} className="block flex-none" />
                <span className="flex min-w-0 flex-1 flex-col">
                  <span className="truncate text-[15px] font-semibold">{p.web_name}</span>
                  <span className="text-[12px] text-muted">{club.shortCode} · {p.position}</span>
                </span>
                <span className="t-title flex-none text-[18px] font-bold tabular-nums text-[var(--emerald-text)]">{p.xp.toFixed(1)}</span>
              </li>
            );
          })}
        </ol>
      </Link>
    )}

    <ul className="grid gap-2 lg:col-span-2 lg:grid-cols-3">
      {/* the existing three door <li>s; each link becomes "card press flex items-center justify-between gap-3 px-3.5 py-2.5 hover:border-[var(--muted)]" */}
    </ul>
  </main>
);
```

If `position` is not on the `Prediction` type, print the club code alone. Do not change the type.

#### 7.2 My team: `web/src/components/team-dashboard.tsx`

Move the totals `Card` into the grid and place the three blocks explicitly. The order in the code
is totals, pitch, decisions, which is also the phone order.

```tsx
<div className="grid gap-5 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] lg:grid-rows-[auto_1fr] lg:items-start">
  <Card className="p-5 lg:col-start-2 lg:row-start-1">{/* the existing three Stats */}</Card>
  <div className="min-w-0 lg:col-start-1 lg:row-span-2 lg:row-start-1">
    {/* the existing <SquadBoard … /> element, unchanged */}
  </div>
  <div className="flex min-w-0 flex-col gap-5 lg:col-start-2 lg:row-start-2">
    {/* the existing CaptainCompare, TransferCard, BalanceCard, note and AdvisorChat */}
  </div>
</div>
```

In `components/ui.tsx`, give `Stat` an optional `lead?: boolean` prop. With `lead`, the value is
`text-[32px]` and `text-[var(--emerald-text)]`. Without it, the value is `text-[18px]`. Pass
`lead` to the "projected points, best XI" stat only.

In `components/pitch.tsx`: on the starters' `<ol>`, add `lg:min-h-[540px]` beside `min-h-[452px]`.
On `PlayerToken`'s button, add `lg:max-w-[104px]` beside `max-w-[88px]`.

In `components/captain-compare.tsx`: the captain's points figure (`{pick.xp.toFixed(1)}`) becomes
`text-[18px] font-bold` with `text-[var(--emerald-text)]`. The "xP × 2" beside it stays muted.

#### 7.3 Checks for commit 4

- `/` at desktop width: text on the left, the top-five card on the right, three doors in a row
  below. At phone width: one column, in that order.
- `/team/0` at desktop width: the pitch fills the left column, the totals card sits above the
  captain card on the right, and the two columns start at the same height. At phone width:
  totals, pitch, bench, then the decision cards.
- With the API stopped, `/` still loads without the top-five card.

---

### 8. Checks after every commit

```bash
cd web && npx tsc --noEmit && npm run lint && npm run build
```

All three must pass. Then, if you have a browser tool, look at each page at 1440×900 and 390×844,
in both themes (the toggle is at the top right):

`/` · `/players` (open a player, open Filters) · `/fixtures` · `/squad` · `/team/0` ·
`/match-lab` · the first match linked from `/match-lab` · `/news` · `/model`

Look for: text that wraps or is cut off where it did not before, anything that scrolls sideways,
text that is hard to read on its background, a box with an outline inside a card, and content
showing through the top bar or the phone tab bar while scrolling.

If you have no browser tool, say so in the report. Do not describe how a page looks unless you
looked at it.

### 9. The report

When all four commits are done, write `docs/DESIGN_REFRESH_REPORT.md` and commit it on its own.
The reviewer has not seen your session and works from this file. Use these headings:

1. **Commits.** The four hashes and messages.
2. **Checks.** For each commit: the result of typecheck, lint and build, and the output of each
   command in 4.7 and 5.7.
3. **Kept `rounded-full`.** The list from 4.7, each line with its reason.
4. **Looked at.** Each page, width and theme you looked at in a browser. If none, say none.
5. **Departures.** Every place you did something other than what this document says, and why.
6. **Left alone.** Anything you found that fits no rule here: file, line, and what it is.
7. **Not done.** Any step you could not finish, and what stopped you.
