import { ShieldCheck } from "lucide-react";

export function Footer() {
  return (
    <footer className="border-t border-slate-800/80 bg-[#030610] py-12">
      <div className="mx-auto flex max-w-7xl flex-col gap-8 px-4 sm:px-6 md:flex-row md:items-center md:justify-between lg:px-8">
        <div>
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="h-5 w-5 text-cyan-300" />
            <span className="font-[var(--font-display)] text-base font-bold text-white">
              VERITAS <span className="text-cyan-400">AI</span>
            </span>
          </div>
          <p className="mt-1.5 text-xs text-slate-400">
            Verify Before You Trust. · React, Vite, Tailwind CSS, FastAPI,
            PostgreSQL, Scikit-learn & OpenCV.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-6 text-xs text-slate-300">
          <a href="#scanner" className="hover:text-cyan-300">
            Intake Console
          </a>
          <a href="#features" className="hover:text-cyan-300">
            Capabilities
          </a>
          <a href="#authenticity" className="hover:text-cyan-300">
            AI Authenticity
          </a>
          <a href="#how-it-works" className="hover:text-cyan-300">
            How It Works
          </a>
        </div>
      </div>
    </footer>
  );
}
