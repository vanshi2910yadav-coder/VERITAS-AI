import { motion } from "framer-motion";
import { Database, Fingerprint, Link2, ScanSearch } from "lucide-react";

const FEATURES = [
  {
    icon: Link2,
    title: "URL Structure & Domain Telemetry",
    description:
      "Canonicalizes incoming links, validates RFC schemes and hostnames, and prepares lexical URL feature extraction for phishing detection.",
    accent: "text-cyan-300 border-cyan-400/30 bg-cyan-500/10",
    badge: "Active Intake + Stage 2 ML",
  },
  {
    icon: Fingerprint,
    title: "Cryptographic File Fingerprinting",
    description:
      "Streams uploads safely with byte-limit enforcement, inspects magic-byte headers, and computes SHA-256 digests without trusting filenames.",
    accent: "text-purple-300 border-purple-400/30 bg-purple-500/10",
    badge: "Active in Stage 1",
  },
  {
    icon: ScanSearch,
    title: "Image & Video Forensic Screening",
    description:
      "Screens images and videos using OpenCV-based forensic analysis. Trained deepfake and AI-image classifiers are available locally but disabled in production.",
    accent: "text-indigo-300 border-indigo-400/30 bg-indigo-500/10",
    badge: "OpenCV Screening Active",
  },
  {
    icon: Database,
    title: "PostgreSQL Audit & Incident Trail",
    description:
      "Persists validated scan and intake records in PostgreSQL so analysts can trace scan IDs, hashes, risk levels, and timestamps.",
    accent: "text-emerald-300 border-emerald-400/30 bg-emerald-500/10",
    badge: "Active in Stage 1",
  },
];

export function FeaturesSection() {
  return (
    <section
      id="features"
      className="border-t border-slate-800/60 bg-slate-950/35 py-20"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <span className="font-[var(--font-mono)] text-xs font-semibold uppercase tracking-widest text-purple-300">
            Core Capabilities
          </span>
          <h2 className="mt-2 font-[var(--font-display)] text-3xl font-bold text-white sm:text-4xl">
            Built for Verifiable Digital Defense
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-slate-300 sm:text-base">
            Every layer of VERITAS AI separates strict input validation, forensic
            metadata persistence, and machine learning inference into auditable
            services.
          </p>
        </div>

        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <motion.article
                key={feature.title}
                initial={{ opacity: 0, y: 18 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.2 }}
                transition={{ duration: 0.35, delay: index * 0.06 }}
                className="glass-card glass-card-hover flex flex-col justify-between rounded-2xl p-6"
              >
                <div>
                  <div
                    className={`inline-flex h-11 w-11 items-center justify-center rounded-xl border ${feature.accent}`}
                  >
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-5 font-[var(--font-display)] text-lg font-semibold text-white">
                    {feature.title}
                  </h3>
                  <p className="mt-2.5 text-sm leading-relaxed text-slate-300">
                    {feature.description}
                  </p>
                </div>

                <div className="mt-6 border-t border-slate-800/80 pt-3">
                  <span className="font-[var(--font-mono)] text-[11px] text-slate-400">
                    {feature.badge}
                  </span>
                </div>
              </motion.article>
            );
          })}
        </div>
      </div>
    </section>
  );
}
