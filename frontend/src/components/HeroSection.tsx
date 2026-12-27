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
      className="relative overflow-hidden border-b border-line pt-14 pb-20 sm:pt-20 sm:pb-24"
    >
      <div className="cyber-grid pointer-events-none absolute inset-0 opacity-50" />
      <div className="pointer-events-none absolute -top-24 left-1/2 h-96 w-[44rem] -translate-x-1/2 rounded-full bg-gradient-to-r from-tint/70 via-tint/70 to-tint/70 blur-3xl" />

      <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-12 lg:px-8">
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="lg:col-span-7"
        >
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-line bg-tint px-3.5 py-1.5 text-xs font-medium text-brand">
            <span className="h-2 w-2 rounded-full bg-brand2" />
            <span>VERITAS AI • Digital Authenticity & Cyber Defense</span>
          </div>

          <h1 className="font-[var(--font-display)] text-4xl font-bold tracking-tight text-ink sm:text-5xl lg:text-6xl">
            Verify Before{" "}
            <span className="bg-gradient-to-r from-brand via-brand to-brand2 bg-clip-text text-transparent">
              You Trust.
            </span>
          </h1>

          <p className="mt-5 max-w-2xl text-base leading-relaxed text-muted sm:text-lg">
            Inspect suspicious URLs, cryptographic file signatures, and synthetic
            media payloads from a unified cybersecurity operations workspace backed
            by FastAPI, PostgreSQL, Scikit-learn, and OpenCV.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <a
              href="#scanner"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] px-6 py-3 text-sm font-semibold text-ink shadow-lg shadow-brand/15 transition hover:brightness-110"
            >
              <span>Inspect URL or File</span>
              <ArrowRight className="h-4 w-4" />
            </a>

            <button
              type="button"
              onClick={onRefreshHealth}
              disabled={healthLoading}
              className="inline-flex items-center gap-2 rounded-xl border border-line bg-surface px-5 py-3 text-sm font-medium text-ink transition hover:border-cyan-400/50 hover:text-ink disabled:opacity-60 cursor-pointer"
            >
              <RefreshCw
                className={`h-4 w-4 text-brand ${healthLoading ? "animate-spin" : ""}`}
              />
              <span>{healthLoading ? "Checking /api/health..." : "Ping Backend Health"}</span>
            </button>
          </div>

          <div className="mt-10 grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-line bg-surface p-3.5">
              <p className="font-[var(--font-mono)] text-[11px] uppercase tracking-wider text-muted">
                API Endpoint
              </p>
              <p className="mt-1 font-[var(--font-mono)] text-sm font-semibold text-brand">
                GET /api/health
              </p>
            </div>
            <div className="rounded-xl border border-line bg-surface p-3.5">
              <p className="font-[var(--font-mono)] text-[11px] uppercase tracking-wider text-muted">
                Persistence Layer
              </p>
              <p className="mt-1 text-sm font-semibold text-ink">
                {health?.database.engine === "postgresql" ? "PostgreSQL" : health?.database.engine === "sqlite" ? "SQLite (WAL Mode)" : "Checking database..."}
              </p>
            </div>
            <div className="rounded-xl border border-line bg-surface p-3.5">
              <p className="font-[var(--font-mono)] text-[11px] uppercase tracking-wider text-muted">
                Active Phase
              </p>
              <p className="mt-1 text-sm font-semibold text-brand">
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
            <div className="flex items-center justify-between border-b border-line pb-4">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-400/25 bg-cyan-500/10">
                  <Activity className="h-4 w-4 text-brand" />
                </div>
                <div>
                  <h2 className="font-[var(--font-display)] text-sm font-semibold text-ink">
                    Live Backend Telemetry
                  </h2>
                  <p className="font-[var(--font-mono)] text-[11px] text-muted">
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
                <div className="flex items-center justify-between rounded-xl border border-line bg-subtle px-3.5 py-2.5">
                  <div className="flex items-center gap-2.5 text-xs text-muted">
                    <Server className="h-4 w-4 text-brand" />
                    <span>FastAPI Service</span>
                  </div>
                  <span className="font-[var(--font-mono)] text-xs text-ink">
                    {health
                      ? `v${health.version} (${health.uptime_seconds}s uptime)`
                      : "—"}
                  </span>
                </div>

                <div className="flex items-center justify-between rounded-xl border border-line bg-subtle px-3.5 py-2.5">
                  <div className="flex items-center gap-2.5 text-xs text-muted">
                    <Database className="h-4 w-4 text-brand" />
                    <span>Database Health</span>
                  </div>
                  <span className="font-[var(--font-mono)] text-xs text-ink">
                    {health?.database.connected
                      ? `Connected · ${health.database.latency_ms ?? 0} ms · ${health.database.intake_records ?? 0} logs`
                      : health
                        ? "Disconnected"
                        : "—"}
                  </span>
                </div>

                <div className="rounded-xl border border-line bg-subtle p-3.5">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-xs text-muted">
                      <Cpu className="h-4 w-4 text-brand2" />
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
                              : "border-line bg-slate-900 text-muted"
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

            <div className="mt-4 flex items-center justify-between border-t border-line pt-3 text-[11px] text-muted">
              <span className="font-[var(--font-mono)]">
                {lastCheckedAt ? `Checked ${lastCheckedAt}` : "Awaiting check"}
              </span>
              <button
                type="button"
                onClick={onRefreshHealth}
                className="font-medium text-brand hover:text-brand cursor-pointer"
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


