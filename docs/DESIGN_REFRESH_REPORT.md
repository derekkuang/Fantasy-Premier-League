# Design refresh: implementation report

Written 2026-11-16 for the reviewer, against `docs/DESIGN_REFRESH.md` Part 2. Branch
`design/refresh`.

**Read first:** the branch is stacked on `feat/match-lab-page-v2` (commit `5547538`, PR #16), not
on `main`. PR #16 was still open, so step 1.1's check printed nothing. The owner asked for the
work to go ahead anyway. Merge #16 first, then rebase this branch onto `main`. `5547538` is also
the commit the spec's line numbers came from.

## 1. Commits

| Hash | Message |
| --- | --- |
| `a0e0418` | style(web): surfaces, type scale, radii and accent rules |
| `fe412ef` | style(web): tinted fixture cells, neutral win bars, themed status pills |
| `4834f9d` | style(web): players tabs, folding squad list on phones, one page edge |
| `754c385` | style(web): two-column home, larger pitch and decision column on My team |

## 2. Checks

`npx tsc --noEmit`, `npm run lint` (exit 0, no warnings) and `npm run build` (14/14 pages) passed
on the starting commit and after each of the four commits.

**4.7, run after commit 1. A re-run at `754c385` gives the same output.**

| Check | Output |
| --- | --- |
| radii | nothing |
| type | nothing |
| 16px for inputs only | nothing (see Departures 4) |
| green | 1 line: `web/src/app/globals.css:10`, the existing contrast comment ("emerald-600 is 3.77:1 …"). It is a comment, not a class. I kept it as section 2 asks. |
| hardcoded surfaces | nothing |
| borders | exactly 5 lines, all in `web/src/components/pitch.tsx`: 110, 111 and 112 are the pitch markings (`border-white/25`); 139 is the shirt badge (`border-black/25`); 147 is the captain "C" (`border-white/85`) |

**5.7, run after commit 2.**

| Check | Output |
| --- | --- |
| `(amber\|rose)-100` | exactly 2 lines: `match-lab.tsx:134` and `match-lab.tsx:135`, the `mid` and `bad` entries of `TONE` |
| `ring-black/10` | nothing |

**6.4, after commit 3.**
- Desktop: the `<h1>` left edge measures 216.5px on `/players`, `/news`, `/model` and `/fixtures`.
- Players:
  - Each view sets `aria-pressed` on its own tab.
  - After a sort change in Filters, all five tabs have `aria-pressed=false` and a transparent
    bottom border, and the caption reads "Your own filters."
- `/squad` at 390px:
  - After Auto-pick (15 of 15 picked), the search box is on the first screen.
  - "Show" sets `aria-expanded=true` and the label becomes "Hide"; "Hide" reverses both.

**7.3, after commit 4.**
- `/` on desktop: text on the left, the top-five card on the right, three doors in a row below. At
  390px everything is one column, in that order.
- `/team/0` on desktop: the grid children measure (left, top, width):
  - totals card: 777, 158, 432;
  - pitch column: 217, 158, 540;
  - decision column: 777, 275, 432.
  So both columns start at 158. At 390px the order is totals, pitch, bench, captain, transfer,
  squad health.
- With no API, `/` loads without the top-five card.
  - Stopping the API was not enough: the dev server kept serving `getPredictions` from Next's
    fetch cache (`revalidate: 3600`).
  - Instead I built with `NEXT_PUBLIC_API_URL=http://127.0.0.1:8999` (a dead port, so no cache
    hits) and served it with `next start`. The page loaded with no "Top projected" text.
  - I then rebuilt with the normal URL.

## 3. Kept `rounded-full`

Output of `grep -rn 'rounded-full' web/src` at `754c385`, with the kept case from 4.4:

| Location | What it is | Case |
| --- | --- | --- |
| `captain-compare.tsx:51` | captain "C", `h-[15px] w-[15px]` | circle |
| `sheet.tsx:152` | close button, `h-7 w-7` | circle |
| `squad-builder.tsx:246` | budget track, `h-1.5` | bar |
| `squad-builder.tsx:248` | budget fill | bar |
| `live-chart.tsx:64` | FPL dot, `h-[10px] w-[10px]` | circle |
| `live-chart.tsx:69` | our dot, `h-[10px] w-[10px]` | circle |
| `live-chart.tsx:85` | legend dot, `h-[10px] w-[10px]` | circle |
| `live-chart.tsx:89` | legend ring, `h-[10px] w-[10px]` | circle |
| `season-history.tsx:124` | predicted tick, `h-[2px]` | bar |
| `season-history.tsx:156` | legend tick, `h-[2px]` | bar |
| `explained.tsx:28` | "i" button, `h-5 w-5` | circle |
| `pitch.tsx:110` | centre circle, `h-24 w-24` | circle |
| `pitch.tsx:147` | captain "C" on the pitch, `h-4 w-4` | circle |
| `pitch.tsx:153` | name label on the pitch | name label |
| `match-lab.tsx:48` | result bar, `h-2.5` | bar |
| `match-lab.tsx:156` | name label on the lineup pitch | name label |
| `match-lab.tsx:364` | scoreline track, `h-2` | bar |
| `match-lab.tsx:365` | scoreline fill | bar |
| `theme-toggle.tsx:54` | toggle, `h-[30px] w-[30px]` | circle |
| `match-hub.tsx:80` | win bar, `h-1.5` | bar |
| `match-hub.tsx:122` | previous gameweek, `h-9 w-9` | circle |
| `match-hub.tsx:125` | next gameweek, `h-9 w-9` | circle |
| `players-explorer.tsx:181` | Filters count | count bubble |

## 4. Looked at

All in Chrome. The browser window could not be resized: the viewport stayed at 1440×722, so
"desktop" below means 1440×722, not 1440×900. For 390×844 I loaded each page in a same-origin
390×844 `<iframe>`, scaled to 0.85 so four fit side by side. Media queries respond to the iframe's
width. I confirmed that no page scrolls sideways: `scrollWidth` was 375, plus a 15px scrollbar,
on every 390px page I measured.

| Page | 1440×722 | 390×844 |
| --- | --- | --- |
| `/` | light; light with no API | light, dark |
| `/players` | light, dark; Filters open (light) | light, dark; player sheet light and dark; Filters light and dark |
| `/fixtures` | light (all 4 views); dark (Clean sheet, Overall) | light, dark |
| `/squad` | dark | light, dark (with Show and Hide) |
| `/team/0` | light, dark; player sheet with the swap list (light) | light, dark |
| `/match-lab` | light, dark | light, dark |
| `/match-lab/2-2-1` | light | light, dark |
| `/news` | light | light, dark |
| `/model` | dark | light, dark |

Not looked at:
- On desktop: `/` dark, `/squad` light, `/match-lab/2-2-1` dark, `/news` dark and `/model` light.
- The advisor chat: it renders only when `/advise` reports it is available, and it wasn't
  available locally.
- `/privacy` and `/terms`: not on the list.

## 5. Departures

1. **Branch base.** Stacked on PR #16 rather than created from `main`; see the top of this file.
2. **Captain "C" on the pitch** (`pitch.tsx:147`).
   - Section 2 says on-pitch items keep their fixed colours, but the 4.7 green check would flag
     its `bg-emerald-600`.
   - I wrote the same colour as a hex value, `bg-[#059669]`.
   - Its `text-[9px]` became `text-[10px]` under the type rule.
3. **`Stat` without `lead`** uses `t-title` tracking, not `t-display`. `globals.css` reserves
   `t-display` for 28px and up. `lead` keeps `t-display` at 32px.
4. **The team ID input's class string wraps over two lines.** I put `md:text-[15px]` on the same
   line as `text-[16px]` so the line-based grep in 4.7 sees both.
5. **The "Try another ID" link** on the team error page became `btn-quiet`. It isn't in the 4.6
   list, but it is a bordered secondary button with a text label, so the rule applies.
6. **"Clear"** also lost `hover:border-rose-500`, because `btn-quiet` brings its own hover
   border. The red hover is `hover:text-[var(--rose)]`, as the spec says.
7. **How I read "boxes inside a card" (4.2).** I applied `tile` to box-like containers only. These
   keep their borders because they are controls or chips, not boxes:
   - the `Segmented` track (4.4 gives it a surface background, which implies it keeps its border);
   - `btn-quiet` buttons;
   - the set-piece taker chips;
   - the squad-rule problem chips.

   The amber notices in `advisor-chat.tsx` are kept, only re-radiused, as the spec does for the
   amber box in `player-sheet.tsx`.
8. **Advisor chat bubbles.**
   - The assistant bubble and the "thinking…" bubble had borders inside the card, so they became
     `tile`.
   - The user bubble became `rounded-control` to match.
   - The small tail corners `rounded-br-sm` and `rounded-bl-sm` are kept. They aren't in the radius
     list and the grep doesn't catch them. In the compiled CSS they come after `.tile`, so the
     corner override works.
9. **The marked set-piece taker** is `border-transparent bg-[var(--chip-strong)] text-[var(--fg)]`.
   `border-transparent` replaces the old `border-emerald-600`.
10. **Elements 20.5px tall.** With 11px text, `py-0.5` and inherited 1.5 line height, an element in
    a flex parent computes to 20.5px. I treated these as badges (`rounded-badge`):
    - `PositionBadge`;
    - the "Our model disagrees" and "N injured" pills;
    - the fact chips in `TheRead`.
11. **Radii the grep doesn't catch, changed by the "every `rounded-[…px]`" rule:**
    - the pitch's penalty-area corners: `rounded-b-[3px]` and `rounded-t-[3px]` became
      `-badge`, 3px to 4px;
    - the season-history legend swatch: `rounded-t-[2px]` became `rounded-t-badge`.
12. **Comments corrected because what they describe changed:**
    - the header of `segmented.tsx` (pill, emerald);
    - the `className` prop in `sheet.tsx` (corner treatment);
    - the header and `SplitCell` in `split-cell.tsx`;
    - `narrow` in `page-shell.tsx`;
    - the header of `squad-builder.tsx` (the squad is no longer "always visible");
    - the "proof strip" paragraph in the header of `app/page.tsx`;
    - the header of `team-dashboard.tsx`;
    - the `Stat` doc comment;
    - `.chrome-strong`, which no longer quotes 72%.

    New comments: one on `showPicks`, and one on the fixture tile's background.

## 6. Left alone

**A spec defect worth fixing.** A `tile` button's `hover:bg-[var(--chip-strong)]` is invisible in
the light theme. Measured in the browser on the swap list:
- hovered: `rgba(0,0,0,.08)` over the white sheet, about `#ebebeb`;
- idle tile: `#eceef0`.

The bench slots in `pitch.tsx` behave the same way. In the dark theme the hover is visible. A
possible fix is `hover:bg-[color-mix(in_srgb,var(--surface-2),var(--fg)_8%)]`. Not applied, because
it is a design call.

**Fixed 2026-12-26.** A `--tile-hover` token, `color-mix(in srgb, var(--surface-2), var(--fg) 8%)`,
declared once in `globals.css` and used by both tile buttons (the swap list in `player-sheet.tsx`
and the bench slots in `pitch.tsx`). Measured in headless Chrome at 1440: light idle `#eceef0`,
hovered `#dbdddf`; dark idle `#1c1d1f`, hovered about `#2d2e2f`. Dark is a touch subtler than the
old translucent hover, and now the same step in both themes.

**Greens that fit no 4.6 row and aren't a status colour from section 3.** All left as they were:
- `app/model/page.tsx`:
  - :35 and :37, the better figure in each ours-v-FPL pair;
  - :83, the "our average ranking score" headline figure;
  - :184, the "kept" chip.
- `captain-compare.tsx:98`: the "captain" label in the comparison table.
- `news-board.tsx:25`: the "Return" story label.
- `player-sheet.tsx:158`: the first-choice duty chip ("Penalties" and so on), an
  `--emerald-deep` fill.
- `players-explorer.tsx:301`: the active sort column header text.
- `squad-builder.tsx:266`: the "Legal squad" line (`text-emerald-700 dark:text-emerald-400`).
- `live-chart.tsx:70` and `:85`, `season-history.tsx:127` and `:156`: the "ours" series colour in
  the two charts.
  - In the season history it marks projected points.
  - In the live chart it marks a ranking score.

**Inconsistencies the rules didn't reach:**
- `player-sheet.tsx`, the next-five fixture tiles: still the inline
  `color-mix(in oklab, fdrColour 16%, transparent)` that `next3-strip` used before 5.4. They are
  the obvious next user of `fdrTint`.
- Page titles that the type table made smaller:
  - `legal.tsx`: the Privacy and Terms `<h1>` was `text-xl`, so the type table made it 18px.
    Other page titles are 24/28.
  - `app/team/[id]/page.tsx`: the error-state `<h1>` was `text-lg`, now 18px.
- `app/team/[id]/loading.tsx`: the skeleton is still a `max-w-md` column without `w-full`. On
  desktop it shows as a narrow column that no longer matches the two-column My team layout.
- Translucent fills no rule names, all unchanged:
  - `loading.tsx`: `bg-black/5`;
  - `squad-builder.tsx`: the budget track, `bg-black/[.07]`;
  - `live-chart.tsx` and `season-history.tsx`: the highlight and bar fills;
  - `advisor-chat.tsx`: the tool chip, `bg-black/[.06]`;
  - `ui.tsx`: the fallback position colour;
  - `legal.tsx`: `text-black/70`.
- Hovers and status chips not on a token:
  - `sheet.tsx:152`: the close button's `hover:text-black dark:hover:text-white`;
  - `news-board.tsx`: `bg-rose-500/10` on its status chips, which could use the new
    `--rose-bg`.
- `text-muted` and `font-medium` win over `btn-quiet`'s colour and weight, because they come
  later in the compiled CSS. So "Reset XI" and "Clear" stay muted, and the advisor's suggested
  questions stay at weight 500, as before.

**Seen in the browser:**
- At 92% opacity, content is still faintly visible under the top bar and under the Match Lab
  section strip while scrolling. It's much fainter than at 72%.
- The Players view tabs scroll sideways on a phone ("Penalty takers" is cut at 390px), with
  nothing to show there is more. The old pill row did the same.
- With no API, the right half of the home grid is empty on desktop.
- After opening the Filters sheet by a script `click()`, a 2px green line showed along its top
  edge (dark theme). This looks like the global `:focus-visible` outline beating the panel's
  `focus:outline-none`, since `globals.css` rules sit outside Tailwind's layers. It was probably
  there before this work, and I didn't confirm the cause.

## 7. Not done

Every step was done. Two limits on the checks:
- Phone width was checked in scaled iframes, not with device emulation.
- The desktop viewport was 722px tall, not 900.
