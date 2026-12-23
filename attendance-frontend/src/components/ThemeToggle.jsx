import { useTheme } from "../context/ThemeContext";

export default function ThemeToggle() {
  const { mode, setMode } = useTheme();

  return (
    <div className="flex rounded-full bg-black/5 p-1 dark:bg-white/10">
      {["light", "dark"].map((item) => (
        <button
          key={item}
          type="button"
          onClick={() => setMode(item)}
          className={`rounded-full px-3.5 py-1.5 text-xs font-bold capitalize transition active:scale-95 ${
            mode === item
              ? "bg-forest-700 text-white dark:bg-cream dark:text-forest-950"
              : "text-ink/50 dark:text-cream/50"
          }`}
        >
          {item}
        </button>
      ))}
    </div>
  );
}
