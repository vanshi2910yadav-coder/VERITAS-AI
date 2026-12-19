import { motion } from "framer-motion";
import { Menu, RefreshCw, ShieldCheck, X } from "lucide-react";
import { useState } from "react";
import type { HealthResponse } from "../types/api";

interface NavbarProps {
  health: HealthResponse | null;
  healthLoading: boolean;
  healthError: string | null;
  onRefreshHealth: () => void;
}

const NAV_LINKS = [
  { label: "Scanner", href: "#scanner" },
  { label: "Capabilities", href: "#features" },
  { label: "AI Authenticity", href: "#authenticity" },
  { label: "How It Works", href: "#how-it-works" },
];

export function Navbar({
  health,
  healthLoading,
  healthError,
  onRefreshHealth,
}: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const statusTone = healthLoading
    ? "border-slate-600/60 bg-slate-800/70 text-slate-300"
    : health?.status === "ok"
      ? "border-emerald-400/35 bg-emerald-500/10 text-emerald-300"
      : health?.status === "degraded"
        ? "border-amber-400/35 bg-amber-500/10 text-amber-300"
        : "border-rose-400/35 bg-rose-500/10 text-rose-300";

  const dotColor = healthLoading
    ? "bg-slate-400"
    : health?.status === "ok"
      ? "bg-emerald-400"
      : health?.status === "degraded"
        ? "bg-amber-400"
        : "bg-rose-400";

  const statusLabel = healthLoading
    ? "Checking API..."
    : health?.status === "ok"
      ? "API Online"
      : health?.status === "degraded"
        ? "API Degraded"
        : healthError
          ? "API Offline"
          : "API Unknown";

  return (
    <header className="sticky top-0 z-50 border-b border-slate-800/80 bg-[#040814]/80 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
        <a
          href="#top"
          className="group flex items-center gap-3 focus:outline-none"
        >
          <span className="relative flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-400/30 bg-gradient-to-br from-purple-600/30 via-indigo-600/20 to-cyan-500/30 shadow-lg shadow-cyan-500/10">
            <ShieldCheck className="h-5 w-5 text-cyan-300 transition-transform duration-200 group-hover:scale-110" />
          </span>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-[var(--font-display)] text-base font-bold tracking-tight text-white sm:text-lg">
                VERITAS <span className="text-cyan-400">AI</span>
              </span>
              <span className="hidden rounded-full border border-purple-400/30 bg-purple-500/10 px-2 py-0.5 font-[var(--font-mono)] text-[10px] uppercase tracking-wider text-purple-300 sm:inline-block">
                {health?.ml.pipeline_ready ? "Stage 2 ML" : "Stage 1"}
              </span>
            </div>
            <p className="text-[11px] tracking-wide text-slate-400">
              Verify Before You Trust.
            </p>
          </div>
        </a>

        <nav className="hidden items-center gap-7 md:flex" aria-label="Primary">
          {NAV_LINKS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-slate-300 transition-colors hover:text-cyan-300"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={onRefreshHealth}
            title="Refresh live GET /api/health status"
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium transition hover:brightness-110 cursor-pointer ${statusTone}`}
          >
            <span className={`h-2 w-2 rounded-full ${dotColor}`} />
            <span>{statusLabel}</span>
            <RefreshCw
              className={`h-3 w-3 opacity-80 ${healthLoading ? "animate-spin" : ""}`}
            />
          </button>

          <a
            href="#scanner"
            className="hidden rounded-xl bg-gradient-to-r from-purple-600 to-cyan-500 px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-purple-600/20 transition hover:brightness-110 sm:inline-flex"
          >
            Verify Target
          </a>

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={mobileOpen}
            className="inline-flex items-center justify-center rounded-lg border border-slate-700/80 bg-slate-900/70 p-2 text-slate-300 transition hover:border-cyan-400/40 hover:text-white md:hidden cursor-pointer"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <motion.div
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          className="border-t border-slate-800/80 bg-[#060b1b] px-4 py-4 md:hidden"
        >
          <div className="flex flex-col gap-3">
            {NAV_LINKS.map((item) => (
              <a
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="rounded-lg px-3 py-2 text-sm font-medium text-slate-200 hover:bg-slate-800/70 hover:text-cyan-300"
              >
                {item.label}
              </a>
            ))}
            <a
              href="#scanner"
              onClick={() => setMobileOpen(false)}
              className="mt-1 inline-flex items-center justify-center rounded-xl bg-gradient-to-r from-purple-600 to-cyan-500 px-4 py-2.5 text-sm font-semibold text-white"
            >
              Open Scanner Intake
            </a>
          </div>
        </motion.div>
      )}
    </header>
  );
}
