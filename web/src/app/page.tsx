// Home page.
//
// One action, then proof. The previous version led with the FPL-team-id field, which is the
// one path that cannot work before the first deadline — the FPL API exposes no manager squads
// until then, so every real id a visitor typed returned a 404 through the whole preseason
// acquisition window. Building a squad works for anyone, with nothing to look up, and the result
// is a shareable link. So that is the main button. Once the season is under way most visitors
// already have a team, so the id field shows beneath it, open, with a quiet button (2026-12-28).
//
// The proof, the live top five (beside the action on a desktop, under it on a phone), is REAL
// data from the live payload, not a mocked screenshot. On a site whose entire position is "we
// show you our working", an illustrative fake squad would be the one thing on the page we
// couldn't stand behind.

import Link from "next/link";
import { getLatestGw, getPredictions, type Prediction } from "@/lib/api";
import { getClub } from "@/lib/clubs";
import { Jersey } from "@/components/jersey";
import { TeamSearch } from "@/components/team-search";

export const revalidate = 3600;

const pages = (n: number | null): [string, string, string][] => [
  ["/players", "Every player, ranked", `Projected points for ${n ? `all ${n}` : "every"} players, low-owned picks and penalty takers.`],
  ["/fixtures", "Fixture difficulty", "The next eight gameweeks for every club, for attack and defence."],
  ["/model", "How the model does", "This season's projections against FPL's own, week by week."],
];

async function topPicks(): Promise<{ gw: number; players: Prediction[]; total: number } | null> {
  try {
    const gw = await getLatestGw();
    const { predictions } = await getPredictions(gw);
    const players = predictions
      .filter((p) => !p.low_coverage)
      .sort((a, b) => b.xp - a.xp)
      .slice(0, 5);
    return players.length ? { gw, players, total: predictions.length } : null;
  } catch {
    return null;   // a landing page must never depend on the API being up
  }
}

export default async function Home() {
  const top = await topPicks();

  return (
    <main className="mx-auto grid w-full max-w-5xl flex-1 content-center gap-8 px-4 py-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,400px)] lg:items-center lg:gap-x-12 lg:py-16">
      <div className="flex flex-col gap-6">
        <div className="flex flex-col gap-3 text-center lg:text-left">
          <h1 className="t-display text-[34px] font-bold sm:text-[42px]">
            Pick 15. See what they&apos;ll <span className="text-[var(--emerald-text)]">score.</span>
          </h1>
          <p className="text-[15px] leading-relaxed text-muted">
            A projected score for every player, the best captain and a squad check, from a match
            model rather than a tip sheet.
          </p>
        </div>
        <div className="flex flex-col gap-3 lg:items-start">
          <Link href="/squad" className="btn-primary press flex items-center justify-center gap-2 px-5 py-3.5 text-[15px]">
            Build a squad <span aria-hidden>→</span>
          </Link>
          <p className="text-center text-[13px] text-muted lg:text-left">The real rules: £100m, at most three per club. No account.</p>
          <TeamSearch quiet />
        </div>
      </div>

      {/* Live proof: the actual top of the actual table, rendered by the actual components. */}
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

      {/* Three doors, not four claims. Each one is a page you can go and check. */}
      <ul className="grid gap-2 lg:col-span-2 lg:grid-cols-3">
        {pages(top?.total ?? null).map(([href, title, sub]) => (
          <li key={href}>
            <Link
              href={href}
              className="card press flex items-center justify-between gap-3 px-3.5 py-2.5 hover:border-[var(--muted)]"
            >
              <span className="flex flex-col">
                <span className="text-[15px] font-semibold">{title}</span>
                <span className="text-[13px] leading-relaxed text-muted">{sub}</span>
              </span>
              <span aria-hidden className="flex-none text-muted">→</span>
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
