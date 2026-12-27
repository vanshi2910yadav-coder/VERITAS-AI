import { motion } from "framer-motion";

const STEPS = [
  {
    step: "01",
    title: "Ingest & Strict Validation",
    description:
      "URLs and files are validated on the client and re-verified by FastAPI Pydantic schemas, extension allowlists, and upload size caps.",
  },
  {
    step: "02",
    title: "Normalize & SHA-256 Hash",
    description:
      "URLs are canonicalized to lowercase hostnames while uploaded files are streamed to compute real SHA-256 digests and magic-byte headers.",
  },
  {
    step: "03",
    title: "Persist Audit Record",
    description:
      "Every validated intake receives a UUID and timestamp stored safely in PostgreSQL through the backend database layer.",
  },
  {
    step: "04",
    title: "ML Threat & Authenticity Scoring",
    description:
      "The active URL phishing model scores suspicious links, while OpenCV screens image and video files. Trained media classifiers remain disabled in production.",
  },
];

export function HowItWorksSection() {
  return (
    <section
      id="how-it-works"
      className="border-t border-slate-800/60 bg-slate-950/35 py-20"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="text-center">
          <span className="font-[var(--font-mono)] text-xs font-semibold uppercase tracking-widest text-cyan-300">
            Architecture Flow
          </span>
          <h2 className="mt-2 font-[var(--font-display)] text-3xl font-bold text-white sm:text-4xl">
            How VERITAS AI Works
          </h2>
          <p className="mx-auto mt-3 max-w-2xl text-sm leading-relaxed text-slate-300 sm:text-base">
            A clean, decoupled React + FastAPI pipeline built for Vercel and
            Render deployment.
          </p>
        </div>

        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((item, idx) => (
            <motion.div
              key={item.step}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.35, delay: idx * 0.06 }}
              className="glass-card glass-card-hover rounded-2xl p-6"
            >
              <span className="inline-flex rounded-lg border border-cyan-400/30 bg-cyan-500/10 px-2.5 py-1 font-[var(--font-mono)] text-xs font-semibold text-cyan-300">
                STEP {item.step}
              </span>
              <h3 className="mt-4 font-[var(--font-display)] text-lg font-semibold text-white">
                {item.title}
              </h3>
              <p className="mt-2.5 text-sm leading-relaxed text-slate-300">
                {item.description}
              </p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
