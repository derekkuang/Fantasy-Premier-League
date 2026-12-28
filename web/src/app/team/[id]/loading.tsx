// Next renders this automatically while the async page above is awaiting its data
// (App Router wires it up via Suspense — you don't import it anywhere). A few pulsing
// grey blocks so the page never flashes blank.
//
// The blocks sit in the page's own frame (team-dashboard.tsx): the same width, the same
// two-column grid on a desktop, in the page's order and at roughly its sizes, measured on
// /team/0 at 390 and 1440 (2026-12-28). So the content lands where the blocks were.

function Block({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-card bg-black/5 dark:bg-white/10 ${className}`} />;
}

export default function Loading() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-5 px-4 py-6">
      <div className="flex flex-col gap-1">
        <Block className="h-5 w-24" />
        <Block className="h-9 w-56 md:h-10 md:w-80" />
      </div>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] lg:grid-rows-[auto_1fr] lg:items-start">
        {/* projected points, bank, free transfers */}
        <Block className="h-24 lg:col-start-2 lg:row-start-1" />
        {/* the squad */}
        <Block className="h-[712px] lg:col-start-1 lg:row-span-2 lg:row-start-1 lg:h-[732px]" />
        {/* captain, transfer, balance */}
        <div className="flex flex-col gap-5 lg:col-start-2 lg:row-start-2">
          <Block className="h-36" />
          <Block className="h-20" />
          <Block className="h-24" />
        </div>
      </div>
    </main>
  );
}
