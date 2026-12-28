"use client";
// Pick fifteen players, then get the same dashboard an FPL entry id would have given you.
//
// The entry-id path only works if you know your id and the season has started — before the
// first deadline the FPL API exposes no squads at all, so every real id 404s and the sample
// team is the only thing anyone can look at. This is the way in for everyone else.
//
// Two panes, one job. From tablet width up the squad is always visible with its empty slots
// showing, because the thing you most need to know while picking is what you still need. On a
// phone it folds to one line ("7 of 15 picked") so the search stays on screen; one tap opens it.
// The picker below defaults to whichever position still has a gap, so the common path is: open,
// tap, tap, tap.

import { useCallback, useEffect, useMemo, useState, useSyncExternalStore } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import type { PredictionRow as Prediction, TeamResponse, TickerFixture } from "@/lib/api";
import { getClub } from "@/lib/clubs";
import { POS_ORDER, countByPos, type Pos } from "@/lib/formation";
import {
  BUDGET,
  SQUAD_QUOTA,
  SQUAD_SIZE,
  autoPick,
  blockedReason,
  buildTeamResponse,
  decodeSquad,
  encodeSquad,
  totalCost,
  violations,
} from "@/lib/squad";
import { Jersey } from "@/components/jersey";
import { TeamDashboard } from "@/components/team-dashboard";
import { TeamSearch } from "@/components/team-search";
import { Segmented } from "@/components/segmented";

const STORAGE_KEY = "fpledge.squad";

/** The saved draft, read the way React wants a client-only store read.
 *
 *  localStorage doesn't exist on the server, so the obvious "read it in an effect and
 *  setState" produces a cascading render on every mount. `useSyncExternalStore` is the
 *  primitive for exactly this: an empty server snapshot, the real value on the client, and
 *  no extra render pass. The snapshot stays a STRING because the store must return a stable
 *  identity — parsing on every call would hand React a new array each time and spin. */
function useSavedDraft(): number[] {
  const raw = useSyncExternalStore(
    (onChange) => {
      window.addEventListener("storage", onChange);
      return () => window.removeEventListener("storage", onChange);
    },
    () => {
      try {
        return localStorage.getItem(STORAGE_KEY) ?? "[]";
      } catch {
        return "[]";
      }
    },
    () => "[]",
  );
  return useMemo(() => {
    try {
      const v = JSON.parse(raw);
      return Array.isArray(v) ? (v as number[]) : [];
    } catch {
      return [];   // a corrupt draft is not worth a crash
    }
  }, [raw]);
}

export function SquadBuilder({
  pool,
  fixtures,
  gw,
  meta,
}: {
  pool: Prediction[];
  fixtures: Record<string, TickerFixture[]>;
  gw: number;
  meta: TeamResponse["meta"];
}) {
  const router = useRouter();
  const params = useSearchParams();
  const byId = useMemo(() => new Map(pool.map((p) => [p.element_id, p])), [pool]);

  const saved = useSavedDraft();
  // A shared link wins over a local draft — following someone's squad should show you THEIR
  // squad, not silently reopen your own half-finished one. Both are derived during render,
  // so there is no hydration effect and no flash of an empty squad.
  const linked = useMemo(
    () => decodeSquad(params.get("s")).filter((id) => byId.has(id)),
    [params, byId],
  );
  const initial = linked.length ? linked : saved.filter((id) => byId.has(id));

  // `null` means "untouched, still showing whatever we arrived with".
  const [edited, setEdited] = useState<number[] | null>(null);
  const [viewingOverride, setViewingOverride] = useState<boolean | null>(null);
  // Phones only: the picked squad folds to one line so the search sits above the fold.
  const [showPicks, setShowPicks] = useState(false);
  const ids = edited ?? initial;
  const viewing = viewingOverride ?? linked.length > 0;

  const setIds = useCallback(
    (next: number[] | ((cur: number[]) => number[])) =>
      setEdited((cur) => (typeof next === "function" ? next(cur ?? initial) : next)),
    [initial],
  );

  // Writing to an external store IS what an effect is for.
  useEffect(() => {
    if (edited === null) return;   // nothing typed yet; don't overwrite a draft with itself
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(edited));
    } catch {
      /* private mode — the draft just doesn't survive a reload */
    }
  }, [edited]);

  const picks = useMemo(
    () => ids.map((id) => byId.get(id)).filter((p): p is Prediction => !!p),
    [ids, byId],
  );
  const cost = totalCost(picks);
  const problems = violations(picks);
  const complete = picks.length === SQUAD_SIZE && problems.length === 0;

  const add = useCallback((p: Prediction) => setIds((cur) => [...cur, p.element_id]), [setIds]);
  const remove = useCallback((id: number) => setIds((cur) => cur.filter((x) => x !== id)), [setIds]);

  const share = () => {
    const url = `${window.location.pathname}?s=${encodeSquad(ids)}`;
    router.replace(url, { scroll: false });
    navigator.clipboard?.writeText(window.location.origin + url).catch(() => {});
  };

  if (viewing && complete) {
    return (
      <div className="flex flex-col gap-3">
        <div className="mx-auto flex w-full max-w-5xl items-center justify-between gap-3 px-4 pt-4">
          <button
            type="button"
            onClick={() => setViewingOverride(false)}
            className="btn-quiet press px-3 py-1.5 text-[13px]"
          >
            ← Edit squad
          </button>
          <button
            type="button"
            onClick={share}
            className="btn-primary press px-3 py-1.5 text-[13px]"
          >
            Copy share link
          </button>
        </div>
        <TeamDashboard data={buildTeamResponse(picks, gw, meta)} fixtures={fixtures} source="manual" />
      </div>
    );
  }

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-4 px-4 py-6">
      <div className="flex flex-col gap-1">
        <h1 className="t-title text-[24px] md:text-[28px] font-bold">Build a squad</h1>
        <p className="text-[15px] text-muted">
          Fifteen players, £{BUDGET.toFixed(0)}m, at most three from one club. No account needed.
        </p>
        <TeamSearch collapsible align="left" />
      </div>

      <Summary
        picks={picks}
        cost={cost}
        problems={problems}
        complete={complete}
        onAuto={() => setIds(autoPick(pool).map((p) => p.element_id))}
        onClear={() => setIds([])}
        onView={() => setViewingOverride(true)}
      />

      <button type="button" onClick={() => setShowPicks((v) => !v)} aria-expanded={showPicks}
        className="btn-quiet press flex min-h-10 items-center justify-between px-3 text-[13px] md:hidden">
        <span>{`Your squad · ${picks.length} of ${SQUAD_SIZE} picked`}</span>
        <span className="text-muted">{showPicks ? "Hide" : "Show"}</span>
      </button>
      <div className={showPicks ? "" : "hidden md:block"}>
        <SquadSlots picks={picks} onRemove={remove} />
      </div>

      <Picker pool={pool} picks={picks} onAdd={add} />
    </main>
  );
}

// --- the running verdict --------------------------------------------------------------- //
function Summary({
  picks, cost, problems, complete, onAuto, onClear, onView,
}: {
  picks: Prediction[];
  cost: number;
  problems: { rule: string; detail: string }[];
  complete: boolean;
  onAuto: () => void;
  onClear: () => void;
  onView: () => void;
}) {
  const left = Math.round((BUDGET - cost) * 10) / 10;
  const over = left < 0;
  return (
    <div className="card flex flex-col gap-2.5 p-3">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="flex items-end gap-5">
          <Metric label="picked" value={`${picks.length}/${SQUAD_SIZE}`} />
          <Metric
            label={over ? "over budget" : "left in the bank"}
            value={`£${Math.abs(left).toFixed(1)}m`}
            tone={over ? "bad" : undefined}
          />
          <Metric label="squad xP" value={picks.reduce((s, p) => s + p.xp, 0).toFixed(1)} />
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={onAuto}
            title="Fills the remaining slots with the highest projected players that still fit the budget. A legal start to edit, not an optimal squad."
            className="btn-quiet press min-h-9 px-3 py-1.5 text-[13px]"
          >
            Auto-pick
          </button>
          {picks.length > 0 && (
            <button type="button" onClick={onClear} className="btn-quiet press min-h-9 px-3 py-1.5 text-[12px] text-muted hover:text-[var(--rose)]">
              Clear
            </button>
          )}
          <button
            type="button"
            onClick={onView}
            disabled={!complete}
            className="btn-primary press min-h-9 px-4 py-1.5 text-[12px] disabled:cursor-not-allowed disabled:opacity-40"
          >
            View my team →
          </button>
        </div>
      </div>

      {/* Budget as a bar: the number tells you how much, the bar tells you how close. */}
      <div className="h-1.5 overflow-hidden rounded-full bg-black/[.07] dark:bg-white/[.10]">
        <div
          className="h-full rounded-full transition-[width] duration-200"
          style={{
            width: `${Math.min(100, (cost / BUDGET) * 100)}%`,
            background: over ? "var(--rose)" : "var(--accent)",
          }}
        />
      </div>

      {problems.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {problems.map((v, i) => (
            <span key={i} className="rounded-control border border-[var(--amber-br)] bg-[var(--amber-bg)] px-2.5 py-1 text-[11px] font-semibold text-[var(--amber-fg)]">
              {v.rule}: {v.detail}
            </span>
          ))}
        </div>
      )}
      {picks.length === SQUAD_SIZE && problems.length === 0 && (
        <p className="text-[11px] text-emerald-700 dark:text-emerald-400">
          Legal squad — 2/5/5/3, under budget, no club over three.
        </p>
      )}
    </div>
  );
}

function Metric({ label, value, tone }: { label: string; value: string; tone?: "bad" }) {
  return (
    <div className="flex flex-col">
      <span className={`t-title text-[18px] font-bold tabular-nums ${tone === "bad" ? "text-[var(--rose)]" : ""}`}>
        {value}
      </span>
      <span className="text-[11px] text-muted">{label}</span>
    </div>
  );
}

// --- what you have, and what you still need --------------------------------------------- //
function SquadSlots({ picks, onRemove }: { picks: Prediction[]; onRemove: (id: number) => void }) {
  return (
    <div className="flex flex-col gap-2">
      {POS_ORDER.map((pos) => {
        const mine = picks.filter((p) => p.position === pos).sort((a, b) => b.xp - a.xp);
        const empty = SQUAD_QUOTA[pos] - mine.length;
        return (
          <div key={pos} className="flex items-start gap-2">
            <span className="w-9 flex-none pt-2 text-[12px] font-semibold text-muted">
              {pos}
            </span>
            <div className="flex flex-1 flex-wrap gap-1.5">
              {mine.map((p) => {
                const club = getClub(p.team);
                return (
                  <button
                    key={p.element_id}
                    type="button"
                    onClick={() => onRemove(p.element_id)}
                    title={`Remove ${p.web_name}`}
                    className="press group flex min-h-9 items-center gap-1.5 rounded-control border border-[var(--line)] py-1 pl-1 pr-2.5 hover:border-rose-500"
                  >
                    <Jersey primary={club.primary} secondary={club.secondary} pattern={club.pattern} width={18} height={17} className="block flex-none" />
                    <span className="text-[12px] font-semibold">{p.web_name}</span>
                    <span className="tabular-nums text-[11px] text-muted">£{p.price.toFixed(1)}</span>
                    <span aria-hidden className="text-[11px] text-muted group-hover:text-rose-500">✕</span>
                  </button>
                );
              })}
              {Array.from({ length: Math.max(0, empty) }, (_, i) => (
                <span
                  key={`e${i}`}
                  className="flex min-h-9 min-w-[84px] items-center justify-center rounded-control border border-dashed border-[var(--line)] px-3 text-[11px] text-muted"
                >
                  empty
                </span>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// --- the picker -------------------------------------------------------------------------- //
function Picker({ pool, picks, onAdd }: { pool: Prediction[]; picks: Prediction[]; onAdd: (p: Prediction) => void }) {
  const counts = countByPos(picks as never);
  // Default to whatever still has a gap, so the next tap is usually the right one already.
  const firstGap = POS_ORDER.find((p) => counts[p] < SQUAD_QUOTA[p]) ?? "ALL";
  const [pos, setPos] = useState<Pos | "ALL">(firstGap);
  const [q, setQ] = useState("");
  const [touched, setTouched] = useState(false);
  const [limit, setLimit] = useState(20);
  const active = touched ? pos : firstGap;

  const rows = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return pool
      .filter(
        (p) =>
          (active === "ALL" || p.position === active) &&
          (needle === "" ||
            p.web_name.toLowerCase().includes(needle) ||
            (p.team ?? "").toLowerCase().includes(needle)),
      )
      .sort((a, b) => b.xp - a.xp);
  }, [pool, active, q]);

  const chosen = new Set(picks.map((p) => p.element_id));

  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <Segmented
          label="Position"
          options={(["ALL", ...POS_ORDER] as const).map((p) => [p, p === "ALL" ? "All" : `${p} ${counts[p]}/${SQUAD_QUOTA[p]}`] as const)}
          value={active}
          onChange={(p) => { setTouched(true); setPos(p); setLimit(20); }}
        />
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search player or club"
          aria-label="Search player or club"
          className="min-h-10 w-full min-w-0 rounded-control border border-[var(--line)] bg-[var(--surface)] px-4 text-[16px] outline-none ring-[var(--focus)] focus:ring-2 md:w-auto md:max-w-sm md:flex-1 md:text-[15px]"
        />
      </div>

      <ul className="card overflow-hidden">
        {rows.length === 0 && (
          <li className="px-3 py-4 text-[13px] text-muted">No players match that.</li>
        )}
        {rows.slice(0, limit).map((p) => {
          const club = getClub(p.team);
          const picked = chosen.has(p.element_id);
          const reason = picked ? null : blockedReason(p, picks);
          const disabled = picked || reason !== null;
          return (
            <li key={p.element_id}>
              <button
                type="button"
                onClick={() => !disabled && onAdd(p)}
                disabled={disabled}
                className={`press flex min-h-12 w-full items-center gap-2 border-b border-[var(--line)] px-2.5 py-1.5 text-left ${
                  disabled ? "cursor-not-allowed opacity-45" : "hover:bg-[var(--chip)]"
                }`}
              >
                <Jersey primary={club.primary} secondary={club.secondary} pattern={club.pattern} width={22} height={21} className="block flex-none" />
                <span className="flex min-w-0 flex-1 flex-col">
                  <span className="flex min-w-0 items-center gap-1">
                    <span className="truncate text-[13px] font-semibold">{p.web_name}</span>
                    <span className="flex-none font-mono text-[11px] text-muted">{club.shortCode}</span>
                  </span>
                  <span className="text-[12px] tabular-nums text-muted">
                    {p.position} · {p.ownership.toFixed(1)}% owned
                    {reason ? <span className="text-[var(--amber-fg)]"> · {reason}</span> : null}
                  </span>
                </span>
                <span className="w-12 flex-none text-right tabular-nums text-[13px] text-muted">
                  £{p.price.toFixed(1)}
                </span>
                <span className="w-10 flex-none text-right t-title text-[15px] font-bold tabular-nums text-[var(--emerald-text)]">
                  {p.xp.toFixed(1)}
                </span>
                <span aria-hidden className="w-4 flex-none text-center text-[15px] text-muted">
                  {picked ? "✓" : disabled ? "" : "+"}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      {rows.length > limit && (
        <button
          type="button"
          onClick={() => setLimit((n) => n + 20)}
          className="btn-quiet press self-center px-4 py-2 text-[13px]"
        >
          Show 20 more of {rows.length}
        </button>
      )}
    </div>
  );
}
