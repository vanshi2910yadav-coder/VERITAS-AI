import { Moon, Sun } from "lucide-react";
import { useSyncExternalStore } from "react";

const root = document.documentElement;

function subscribe(onChange: () => void) {
  const observer = new MutationObserver(onChange);
  observer.observe(root, { attributeFilter: ["data-theme"] });
  return () => observer.disconnect();
}

export function ThemeToggle({ className = "" }: { className?: string }) {
  const theme = useSyncExternalStore(subscribe, () => root.dataset.theme);
  const next = theme === "dark" ? "light" : "dark";

  function toggle() {
    root.dataset.theme = next;
    try {
      localStorage.setItem("veritas-theme", next);
    } catch {
      /* storage blocked: the theme still applies for this visit */
    }
  }

  return (
    <button type="button" onClick={toggle} aria-label={`Switch to ${next} mode`}
      className={`flex cursor-pointer items-center justify-center gap-2 rounded-lg border p-2 text-xs ${className}`}>
      {next === "dark" ? <Moon size={16} /> : <Sun size={16} />}
      <span className="hidden sm:inline">{next === "dark" ? "Dark mode" : "Light mode"}</span>
    </button>
  );
}
