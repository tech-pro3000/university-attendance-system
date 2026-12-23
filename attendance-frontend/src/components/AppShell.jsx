import ThemeToggle from "./ThemeToggle";

export default function AppShell({ children, maxWidth = "max-w-[480px]" }) {
  return (
    <div className="min-h-screen bg-cream text-ink transition-colors duration-300 dark:bg-forest-950 dark:text-cream">
      <header className="border-b border-black/10 px-5 py-4 dark:border-white/10">
        <div className="mx-auto flex max-w-5xl items-center justify-between">
          <div className="flex items-center gap-2 font-display text-xl font-bold">
            <span className="h-2.5 w-2.5 rounded-full bg-forest-600 dark:bg-green-400" />
            Attendance
          </div>
          <ThemeToggle />
        </div>
      </header>
      <main className={`mx-auto w-full ${maxWidth} px-5 pb-20 pt-8`}>{children}</main>
    </div>
  );
}
