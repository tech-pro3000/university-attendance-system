export function SectionLabel({ children }) {
  return (
    <div className="mb-8 pt-6 text-[11px] font-bold uppercase tracking-[1.5px] text-forest-600 dark:text-amber">
      {children}
    </div>
  );
}

export function Eyebrow({ children, live = false }) {
  return (
    <div className="mb-5 inline-flex items-center gap-1.5 rounded-full border border-forest-700/20 bg-forest-700/10 px-3 py-1.5 text-xs font-semibold text-forest-700 dark:border-amber/30 dark:bg-amber/10 dark:text-amber">
      {live && <PulseDot />}
      {children}
    </div>
  );
}

export function PulseDot() {
  return <span className="h-[7px] w-[7px] rounded-full bg-forest-600 pulse-dot dark:bg-green-400" />;
}

export function Card({ children, className = "" }) {
  return (
    <div className={`rounded-[18px] border border-black/[0.04] bg-white p-6 shadow-card dark:border-white/10 dark:bg-forest-900 ${className}`}>
      {children}
    </div>
  );
}

export function Field({ label, children }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-[11px] font-bold uppercase tracking-[0.8px] text-ink/55 dark:text-cream/55">
        {label}
      </span>
      {children}
    </label>
  );
}

export function TextInput(props) {
  return (
    <input
      {...props}
      className={`w-full rounded-[10px] border-[1.5px] border-black/10 bg-cream px-3.5 py-3 text-[15px] text-inherit transition focus:border-forest-600 focus:outline-none dark:border-white/10 dark:bg-forest-950 dark:focus:border-green-400 ${props.className || ""}`}
    />
  );
}

export function PrimaryButton({ children, className = "", ...props }) {
  return (
    <button
      {...props}
      className={`w-full rounded-xl bg-forest-700 px-4 py-3.5 text-[15px] font-bold text-white shadow-green transition hover:bg-forest-600 active:scale-[0.98] disabled:opacity-60 dark:bg-green-400 dark:text-forest-950 ${className}`}
    >
      {children}
    </button>
  );
}

export function SecondaryButton({ children, className = "", ...props }) {
  return (
    <button
      {...props}
      className={`rounded-xl border border-black/10 px-4 py-3 text-sm font-bold transition hover:bg-black/5 active:scale-[0.98] dark:border-white/10 dark:hover:bg-white/10 ${className}`}
    >
      {children}
    </button>
  );
}

export function Message({ type, children }) {
  const styles =
    type === "success"
      ? "border-forest-600/20 bg-forest-600/10 text-forest-700 dark:text-green-400"
      : "border-coral/20 bg-coral/10 text-coral";

  return <div className={`rounded-xl border px-3 py-2 text-sm ${styles}`}>{children}</div>;
}
