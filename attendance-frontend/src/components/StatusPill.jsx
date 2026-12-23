import { PulseDot } from "./ui";

const STATUS_STYLES = {
  present: "text-forest-700 dark:text-green-400",
  late: "text-amber dark:text-[#f0c14b]",
  absent: "text-coral dark:text-[#f0876a]",
  left_early: "text-coral dark:text-[#f0876a]",
};

const DOT_STYLES = {
  present: "bg-forest-600 dark:bg-green-400",
  late: "bg-amber dark:bg-[#f0c14b]",
  absent: "bg-coral dark:bg-[#f0876a]",
  left_early: "bg-coral dark:bg-[#f0876a]",
};

export function LiveBadge({ status = "active" }) {
  if (status !== "active") {
    return (
      <span className="rounded-full bg-black/5 px-2.5 py-1 text-[11px] font-bold uppercase tracking-[0.4px] text-black/45 dark:bg-white/10 dark:text-white/45">
        Ended
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-forest-600/10 px-2.5 py-1 text-[11px] font-bold uppercase tracking-[0.4px] text-forest-700 dark:bg-green-400/15 dark:text-green-400">
      <PulseDot />
      Live
    </span>
  );
}

export default function StatusPill({ status }) {
  const normalized = status || "absent";
  const label = normalized.replace("_", " ");

  return (
    <span className={`inline-flex items-center text-xs font-bold capitalize ${STATUS_STYLES[normalized] || STATUS_STYLES.absent}`}>
      <span className={`mr-1.5 h-2 w-2 rounded-full ${DOT_STYLES[normalized] || DOT_STYLES.absent}`} />
      {label}
    </span>
  );
}
