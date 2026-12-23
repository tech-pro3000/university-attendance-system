import { Card } from "./ui";
import { LiveBadge } from "./StatusPill";

export function StatCard({ value, label }) {
  return (
    <Card className="rounded-[14px] p-4">
      <div className="font-display text-[26px] font-bold leading-none">{value}</div>
      <div className="mt-1 text-xs text-ink/55 dark:text-cream/55">{label}</div>
    </Card>
  );
}

export function SessionCard({ course, meta, status = "active", onClick }) {
  const Wrapper = onClick ? "button" : "div";

  return (
    <Wrapper
      type={onClick ? "button" : undefined}
      onClick={onClick}
      className="flex w-full items-center justify-between rounded-2xl border border-black/[0.04] bg-white px-5 py-4 text-left transition hover:border-forest-600/20 active:scale-[0.99] dark:border-white/10 dark:bg-forest-900"
    >
      <div>
        <div className="text-[15px] font-bold">{course}</div>
        <div className="mt-1 text-xs text-ink/55 dark:text-cream/55">{meta}</div>
      </div>
      <LiveBadge status={status} />
    </Wrapper>
  );
}
