
import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError, fetchRecentScanHistory } from "../lib/api";
import type { RecentScanHistoryItem } from "../types/api";

function formatDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Unknown date";
  }

  return date.toLocaleString();
}

function RiskBadge({ level }: { level: RecentScanHistoryItem["risk_level"] }) {
  const styles = {
    low: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
    medium: "border-amber-400/20 bg-amber-400/10 text-amber-300",
    high: "border-rose-400/20 bg-rose-400/10 text-rose-300",
  };

  return (
    <span
      className={`inline-flex rounded-full border px-3 py-1 text-xs font-semibold uppercase tracking-wider ${styles[level]}`}
    >
      {level}
    </span>
  );
}

function ScanTypeBadge({
  type,
}: {
  type: RecentScanHistoryItem["scan_type"];
}) {
  const styles = {
    url: "bg-cyan-400/10 text-cyan-300",
    file: "bg-violet-400/10 text-violet-300",
    email: "bg-violet-400/10 text-violet-300",
  };

  return (
    <span
      className={`inline-flex rounded-md px-2.5 py-1 text-xs font-semibold uppercase tracking-wider ${styles[type]}`}
    >
      {type}
    </span>
  );
}

const RISKS = [
  { key: "low", label: "Low", color: "bg-emerald-500" },
  { key: "medium", label: "Medium", color: "bg-amber-500" },
  { key: "high", label: "High", color: "bg-rose-500" },
] as const;

export function ScanDashboard() {
  const [scans, setScans] = useState<RecentScanHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const history = await fetchRecentScanHistory(10);
      setScans(history);
      setLastUpdated(new Date().toLocaleTimeString());
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to load recent scan history.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;

    fetchRecentScanHistory(10)
      .then((history) => {
        if (cancelled) return;

        setScans(history);
        setLastUpdated(new Date().toLocaleTimeString());
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;

        setError(
          err instanceof ApiError
            ? err.message
            : "Unable to load recent scan history.",
        );
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const summary = useMemo(() => {
    return {
      total: scans.length,
      url: scans.filter((scan) => scan.scan_type === "url").length,
      file: scans.filter((scan) => scan.scan_type === "file").length,
      email: scans.filter((scan) => scan.scan_type === "email").length,
      high: scans.filter((scan) => scan.risk_level === "high").length,
      medium: scans.filter((scan) => scan.risk_level === "medium").length,
      low: scans.filter((scan) => scan.risk_level === "low").length,
    };
  }, [scans]);

  return (
    <section
      id="scan-dashboard"
      className="relative overflow-hidden border-y border-line bg-surface px-5 py-20 sm:px-8"
    >
      <div className="mx-auto max-w-7xl">
        <div className="mb-10 flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.25em] text-cyan-400">
              Security overview
            </p>
            <h2 className="mt-3 text-3xl font-bold text-ink sm:text-4xl">
              Scan Dashboard
            </h2>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-400">
              Monitor recent URL, file, and email scans with a unified view of
              their risk levels.
            </p>
          </div>

          <button
            type="button"
            onClick={() => void loadHistory()}
            disabled={loading}
            className="rounded-xl border border-cyan-400/30 bg-cyan-400/10 px-5 py-3 text-sm font-semibold text-cyan-300 transition hover:bg-cyan-400/20 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Refreshing..." : "Refresh history"}
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="mb-8 rounded-xl border border-rose-400/20 bg-rose-400/10 p-4 text-sm text-rose-200"
          >
            <p className="font-semibold">Could not load scan history</p>
            <p className="mt-1">{error}</p>
            <button
              type="button"
              onClick={() => void loadHistory()}
              className="mt-3 font-semibold text-rose-300 underline underline-offset-4"
            >
              Try again
            </button>
          </div>
        )}

        <div className="grid gap-4 lg:grid-cols-3">
          <div className="rounded-2xl bg-gradient-to-br from-[#4c1d95] to-[#7c3aed] p-6 text-white">
            <p className="text-sm text-white">Recent scans</p>
            <p className="mt-2 text-5xl font-bold tabular-nums">{summary.total}</p>
            <dl className="mt-6 grid grid-cols-3 gap-2 text-sm">
              {(["url", "file", "email"] as const).map((type) => (
                <div key={type} className="rounded-lg bg-white/10 px-3 py-2">
                  <dt className="capitalize">{type === "url" ? "URL" : type}</dt>
                  <dd className="text-lg font-semibold tabular-nums">{summary[type]}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="glass-card p-6 lg:col-span-2">
            <h3 className="font-semibold text-ink">Risk levels</h3>
            <p className="mt-1 text-xs text-muted">Across the latest {summary.total} scans</p>
            <div className="mt-6 flex h-3 overflow-hidden rounded-full bg-tint" aria-hidden="true">
              {RISKS.map(({ key, color }) => (
                <div key={key} className={color} style={{ width: `${summary.total ? (summary[key] / summary.total) * 100 : 0}%` }} />
              ))}
            </div>
            <dl className="mt-6 grid grid-cols-3 gap-4">
              {RISKS.map(({ key, label, color }) => (
                <div key={key}>
                  <dt className="flex items-center gap-2 text-sm text-muted">
                    <span className={`h-2.5 w-2.5 rounded-full ${color}`} />
                    {label}
                  </dt>
                  <dd className="mt-1 text-3xl font-bold tabular-nums text-ink">{summary[key]}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>

        <div className="glass-card mt-4 overflow-hidden">
          <div className="flex flex-col justify-between gap-2 border-b border-line px-6 py-5 sm:flex-row sm:items-center">
            <div>
              <h3 className="text-lg font-semibold text-ink">
                Recent scan history
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                Latest 10 records, newest first
              </p>
            </div>
            {lastUpdated && (
              <p className="text-xs text-slate-500">
                Updated at {lastUpdated}
              </p>
            )}
          </div>

          {loading && scans.length === 0 ? (
            <div className="px-6 py-12 text-center text-sm text-slate-400">
              Loading scan history...
            </div>
          ) : scans.length === 0 && !error ? (
            <div className="px-6 py-12 text-center">
              <p className="font-medium text-slate-300">
                No scans recorded yet.
              </p>
              <p className="mt-2 text-sm text-slate-500">
                Your recent scans will appear here after analysis.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[720px] text-left">
                <thead className="bg-subtle text-xs uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-6 py-4 font-semibold">Scan target</th>
                    <th className="px-6 py-4 font-semibold">Type</th>
                    <th className="px-6 py-4 font-semibold">Risk score</th>
                    <th className="px-6 py-4 font-semibold">Risk level</th>
                    <th className="px-6 py-4 font-semibold">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {scans.map((scan) => (
                    <tr
                      key={scan.scan_id}
                      className="transition hover:bg-subtle"
                    >
                      <td className="max-w-[280px] px-6 py-4">
                        <p className="truncate text-sm font-medium text-slate-200">
                          {scan.target_label || "Unknown target"}
                        </p>
                        {scan.scan_type === "email" && scan.sender && (
                          <p className="mt-1 truncate text-xs text-slate-500">
                            From: {scan.sender}
                          </p>
                        )}
                      </td>
                      <td className="px-6 py-4">
                        <ScanTypeBadge type={scan.scan_type} />
                      </td>
                      <td className="px-6 py-4 text-sm font-semibold tabular-nums text-slate-200">
                        {scan.risk_score.toFixed(1)}/100
                      </td>
                      <td className="px-6 py-4">
                        <RiskBadge level={scan.risk_level} />
                      </td>
                      <td className="px-6 py-4 text-xs text-slate-400">
                        {formatDate(scan.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <p className="mt-5 text-xs leading-5 text-slate-500">
          Risk scores are generated by the platform's URL model or static
          analysis heuristics. They are screening indicators, not definitive
          malware or phishing verdicts. Summary counts reflect the latest 10
          records returned by the API, not lifetime totals.
        </p>
      </div>
    </section>
  );
}
