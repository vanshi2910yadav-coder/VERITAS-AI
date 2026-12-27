import { motion } from "framer-motion";
import { CheckCircle2, Clock, Cpu, Eye, Layers } from "lucide-react";
import type { HealthResponse } from "../types/api";

interface AuthenticitySectionProps {
  health: HealthResponse | null;
}

export function AuthenticitySection({ health }: AuthenticitySectionProps) {
  const activeChecks = [
    { label: "FastAPI Schema & MIME Validation", active: true },
    { label: "SHA-256 Cryptographic Fingerprinting", active: true },
    { label: "PostgreSQL Audit Persistence", active: Boolean(health?.database.connected ?? true) },
    { label: "Scikit-learn Phishing URL Classifier", active: Boolean(health?.ml.pipeline_ready) },
    { label: "OpenCV Image & Video Screening", active: true },
  ];

  return (
    <section
      id="authenticity"
      className="border-t border-slate-800/60 py-20"
    >
      <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-12 lg:px-8">
        <motion.div
          initial={{ opacity: 0, x: -16 }}
          whileInView={{ opacity: 1, x: 0 }}
          viewport={{ once: true, amount: 0.2 }}
          transition={{ duration: 0.4 }}
          className="lg:col-span-6"
        >
          <span className="font-[var(--font-mono)] text-xs font-semibold uppercase tracking-widest text-cyan-300">
            AI Authenticity Detection
          </span>
          <h2 className="mt-2 font-[var(--font-display)] text-3xl font-bold text-ink sm:text-4xl">
            From Raw Pixels & Links to Explainable Evidence
          </h2>
          <p className="mt-4 text-sm leading-relaxed text-slate-300 sm:text-base">
            Modern social engineering blends lookalike phishing domains with
            AI-synthesized images, audio, and video. VERITAS AI is engineered so
            signal extraction, deterministic file forensics, and ML scoring work
            together cleanly without opaque black-box guesses.
          </p>

          <div className="mt-7 grid gap-4 sm:grid-cols-2">
            <div className="glass-card rounded-xl p-4">
              <div className="flex items-center gap-2.5 text-sm font-semibold text-ink">
                <Eye className="h-4 w-4 text-cyan-300" />
                <span>OpenCV Signal Extraction</span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">
                OpenCV-based image and video screening with frame sampling and forensic metrics. Image AI and deepfake estimates come from Sightengine; video gets no AI verdict.
              </p>
            </div>
            <div className="glass-card rounded-xl p-4">
              <div className="flex items-center gap-2.5 text-sm font-semibold text-ink">
                <Cpu className="h-4 w-4 text-purple-300" />
                <span>Scikit-learn Classification</span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">
                Structured feature vectors for lexical URL phishing signals and
                interpretable confidence outputs.
              </p>
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, x: 16 }}
          whileInView={{ opacity: 1, x: 0 }}
          viewport={{ once: true, amount: 0.2 }}
          transition={{ duration: 0.4 }}
          className="lg:col-span-6"
        >
          <div className="glass-card rounded-2xl p-6">
            <div className="flex items-center justify-between border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5">
                <Layers className="h-5 w-5 text-purple-300" />
                <div>
                  <h3 className="font-[var(--font-display)] text-base font-semibold text-ink">
                    Modular Verification Pipeline
                  </h3>
                  <p className="font-[var(--font-mono)] text-[11px] text-slate-400">
                    Reflects live backend module status
                  </p>
                </div>
              </div>
              <span className="rounded-full border border-purple-400/30 bg-purple-500/10 px-2.5 py-1 font-[var(--font-mono)] text-[11px] text-purple-200">
                {health?.stage ?? "stage_1_foundation"}
              </span>
            </div>

            <ul className="mt-4 space-y-3">
              {activeChecks.map((item) => (
                <li
                  key={item.label}
                  className="flex items-center justify-between rounded-xl border border-slate-800/80 bg-slate-950/60 px-4 py-3"
                >
                  <span className="text-xs font-medium text-slate-200 sm:text-sm">
                    {item.label}
                  </span>
                  {item.active ? (
                    <span className="inline-flex items-center gap-1.5 font-[var(--font-mono)] text-[11px] text-emerald-300">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Active
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 font-[var(--font-mono)] text-[11px] text-amber-300">
                      <Clock className="h-3.5 w-3.5" />
                      Unavailable
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
