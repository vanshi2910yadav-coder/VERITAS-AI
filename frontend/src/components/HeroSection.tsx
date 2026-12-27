import { motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  Cpu,
  Database,
  RefreshCw,
  Server,
  ShieldAlert,
} from "lucide-react";
import type { HealthResponse } from "../types/api";

interface HeroSectionProps {
  health: HealthResponse | null;
  healthLoading: boolean;
  healthError: string | null;
  lastCheckedAt: string | null;
  onRefreshHealth: () => void;
}

export function HeroSection({
  health,
  healthLoading,
  healthError,
  lastCheckedAt,
  onRefreshHealth,
}: HeroSectionProps) {
  return (
    <section
      id="top"
      className="relative overflow-hidden border-b border-slate-800/60 pt-14 pb-20 sm:pt-20 sm:pb-24"
    >
      <div className="cyber-grid pointer-events-none absolute inset-0 opacity-50" />
      <div className="pointer-events-none absolute -top-24 left-1/2 h-96 w-[44rem] -translate-x-1/2 rounded-full bg-gradient-to-r from-purple-600/20 via-indigo-500/15 to-cyan-500/20 blur-3xl" />

      <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-12 lg:px-8">
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="lg:col-span-7"
        >
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-3.5 py-1.5 text-xs font-medium text-cyan-200">
            <span className="h-2 w-2 rounded-full bg-cyan-400" />
            <span>VERITAS AI â€¢ Digital Authenticity & Cyber Defense</span>
          </div>

          <h1 className="font-[var(--font-display)] text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl">
            Verify Before{" "}
            <span className="bg-gradient-to-r from-purple-400 via-indigo-300 to-cyan-300 bg-clip-text text-transparent">
              You Trust.
            </span>
          </h1>

          <p className="mt-5 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
            Inspect suspicious URLs, cryptographic file signatures, and synthetic
            media payloads from a unified cybersecurity operations workspace backed
            by FastAPI, PostgreSQL, Scikit-learn, and OpenCV.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <a
              href="#scanner"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-purple-600 to-cyan-500 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-purple-600/25 transition hover:brightness-110"
            >
              <span>Inspect URL or File</span>
              <ArrowRight className="h-4 w-4" />
            </a>

            <button
              type="button"
              onClick={onRefreshHealth}
              disabled={healthLoading}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/70 px-5 py-3 text-sm font-medium text-slate-200 transition hover:border-cyan-400/50 hover:text-white disabled:opacity-60 cursor-pointer"
            >
              <RefreshCw
                className={`h-4 w-4 text-cyan-300 ${healthLoading ? "animate-spin" : ""}`}
              />
              <span>{healthLoading ? "Checking /api/health..." : "Ping Backend Health"}</span>
            </button>
          </div>

          <div className="mt-10 grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-slate-800/90 bg-slate-900/50 p-3.5">
              <p className="font-[var(--font-mono)] text-[11px] uppercase tracking-wider text-slate-400">
                API Endpoint
              </p>
              <p className="mt-1 font-[var(--font-mono)] text-sm font-semibold text-cyan-300">
                GET /api/health
              </p>
            </div>
            <div className="rounded-xl border border-slate-800/90 bg-slate-900/50 p-3.5">
              <p className="font-[var(--font-mono)] text-[11px] uppercase tracking-wider text-slate-400">
                Persistence Layer
              </p>
              <p className="mt-1 text-sm font-semibold text-slate-100">
                {health?.database.engine === "postgresql" ? "PostgreSQL" : health?.database.engine === "sqlite" ? "SQLite (WAL Mode)" : "Checking database..."}
              </p>
            </div>
            <div className="rounded-xl border border-slate-800/90 bg-slate-900/50 p-3.5">
              <p className="font-[var(--font-mono)] text-[11px] uppercase tracking-wider text-slate-400">
                Active Phase
              </p>
              <p className="mt-1 text-sm font-semibold text-purple-300">
                {health?.ml.pipeline_ready ? "Stage 2 (URL ML Active)" : "Stage 1 Foundation"}
              </p>
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="lg:col-span-5"
        >
          <div className="glass-card rounded-2xl p-5 sm:p-6">
            <div className="flex items-center justify-between border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-400/25 bg-cyan-500/10">
                  <Activity className="h-4 w-4 text-cyan-300" />
                </div>
                <div>
                  <h2 className="font-[var(--font-display)] text-sm font-semibold text-white">
                    Live Backend Telemetry
                  </h2>
                  <p className="font-[var(--font-mono)] text-[11px] text-slate-400">
                    Real-time /api/health response
                  </p>
                </div>
              </div>

              <span
                className={`rounded-full border px-2.5 py-1 font-[var(--font-mono)] text-[11px] font-medium ${
                  health?.status === "ok"
                    ? "border-emerald-400/35 bg-emerald-500/10 text-emerald-300"
                    : health?.status === "degraded"
                      ? "border-amber-400/35 bg-amber-500/10 text-amber-300"
                      : "border-rose-400/35 bg-rose-500/10 text-rose-300"
                }`}
              >
                {health ? health.status.toUpperCase() : healthLoading ? "LOADING" : "OFFLINE"}
              </span>
            </div>

            {healthError && !health ? (
              <div className="mt-4 rounded-xl border border-rose-500/35 bg-rose-500/10 p-4 text-sm text-rose-200">
                <div className="flex items-start gap-2.5">
                  <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-300" />
                  <div>
                    <p className="font-semibold text-rose-100">
                      Backend connection unavailable
                    </p>
                    <p className="mt-1 text-xs leading-relaxed text-rose-200/90">
                      {healthError}
                    </p>
                  </div>
                </div>
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                <div className="flex items-center justify-between rounded-xl border border-slate-800/80 bg-slate-950/50 px-3.5 py-2.5">
                  <div className="flex items-center gap-2.5 text-xs text-slate-300">
                    <Server className="h-4 w-4 text-purple-300" />
                    <span>FastAPI Service</span>
                  </div>
                  <span className="font-[var(--font-mono)] text-xs text-slate-100">
                    {health
                      ? `v${health.version} (${health.uptime_seconds}s uptime)`
                      : "â€”"}
                  </span>
                </div>

                <div className="flex items-center justify-between rounded-xl border border-slate-800/80 bg-slate-950/50 px-3.5 py-2.5">
                  <div className="flex items-center gap-2.5 text-xs text-slate-300">
                    <Database className="h-4 w-4 text-cyan-300" />
                    <span>Database Health</span>
                  </div>
                  <span className="font-[var(--font-mono)] text-xs text-slate-100">
                    {health?.database.connected
                      ? `Connected Â· ${health.database.latency_ms ?? 0} ms Â· ${health.database.intake_records ?? 0} logs`
                      : health
                        ? "Disconnected"
                        : "â€”"}
                  </span>
                </div>

                <div className="rounded-xl border border-slate-800/80 bg-slate-950/50 p-3.5">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-xs text-slate-300">
                      <Cpu className="h-4 w-4 text-indigo-300" />
                      <span>ML Engine Readiness</span>
                    </div>
                    <span
                      className={`font-[var(--font-mono)] text-[11px] ${
                        health?.ml.pipeline_ready ? "text-emerald-300" : "text-amber-300"
                      }`}
                    >
                      {health?.ml.pipeline_ready
                        ? `URL Model Active (${
                            health.ml.url_model?.test_accuracy != null
                              ? `${(health.ml.url_model.test_accuracy * 100).toFixed(1)}% Test Acc`
                              : "Ready"
                          })`
                        : "Stage 2 Queued"}
                    </span>
                  </div>

                  {health && (
                    <div className="mt-2.5 flex flex-wrap gap-2">
                      {Object.entries(health.ml.libraries).map(([lib, ready]) => (
                        <span
                          key={lib}
                          className={`rounded-md border px-2 py-0.5 font-[var(--font-mono)] text-[11px] ${
                            ready
                              ? "border-emerald-400/30 bg-emerald-500/10 text-emerald-300"
                              : "border-slate-700 bg-slate-900 text-slate-400"
                          }`}
                        >
                          {lib}: {ready ? "installed" : "not installed"}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}

            <div className="mt-4 flex items-center justify-between border-t border-slate-800/80 pt-3 text-[11px] text-slate-400">
              <span className="font-[var(--font-mono)]">
                {lastCheckedAt ? `Checked ${lastCheckedAt}` : "Awaiting check"}
              </span>
              <button
                type="button"
                onClick={onRefreshHealth}
                className="font-medium text-cyan-300 hover:text-cyan-200 cursor-pointer"
              >
                Re-check now
              </button>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}


