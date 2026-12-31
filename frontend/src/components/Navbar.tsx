import { AccountButton } from "./AccountButton";
import { useState } from "react";
import { Menu, RefreshCw, ShieldCheck, X, LayoutDashboard, ScanLine, History, Fingerprint, Layers, Workflow } from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";
import type { HealthResponse } from "../types/api";

interface NavbarProps {
  health: HealthResponse | null;
  healthLoading: boolean;
  healthError: string | null;
  onRefreshHealth: () => void;
}

const LINKS = [
  { label: "Dashboard", href: "#scan-dashboard", icon: LayoutDashboard },
  { label: "Scan", href: "#scanner", icon: ScanLine },
  { label: "Fraud Check", href: "#fraud-check", icon: ShieldCheck },
  { label: "History", href: "#scan-dashboard", icon: History },
  { label: "Capabilities", href: "#features", icon: Layers },
  { label: "AI Authenticity", href: "#authenticity", icon: Fingerprint },
  { label: "How It Works", href: "#how-it-works", icon: Workflow },
];

export function Navbar({ health, healthLoading, healthError, onRefreshHealth }: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const online = health?.status === "ok";
  const status = healthLoading ? "Checking API" : online ? "System operational" : healthError ? "API offline" : "API unknown";

  return (
    <>
      <aside className="fixed inset-y-0 left-0 z-50 hidden w-[258px] flex-col bg-side px-5 py-7 text-[#f5f3ff] shadow-xl lg:flex">
        <a href="#top" className="mb-12 flex items-center gap-3 px-2">
          <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-violet-200 text-[#2e1065]">
            <ShieldCheck size={25} />
          </span>
          <span>
            <span className="block text-lg font-bold tracking-wide">VERITAS AI</span>
            <span className="text-[10px] tracking-[.18em] text-[#c4b5fd]">DIGITAL TRUST PLATFORM</span>
          </span>
        </a>

        <AccountButton className="mb-5 text-[#f5f3ff] border-white/15" />
        <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[.2em] text-[#c4b5fd]">Workspace</p>
        <nav className="flex flex-col gap-2">
          {LINKS.map(({ label, href, icon: Icon }, index) => (
            <a key={label} href={href} className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm transition hover:bg-white/10 hover:text-white ${index === 0 ? "bg-violet-200 font-semibold text-[#2e1065] hover:bg-violet-200 hover:text-[#2e1065]" : "text-[#ede9fe]"}`}>
              <Icon size={18} strokeWidth={1.8} /> {label}
            </a>
          ))}
        </nav>

        <div className="mt-auto rounded-2xl border border-white/10 bg-white/5 p-4">
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold">
            <span className={`h-2 w-2 rounded-full ${online ? "bg-emerald-400" : healthLoading ? "bg-amber-300" : "bg-rose-400"}`} />
            {status}
          </div>
          <p className="mb-3 text-[11px] leading-relaxed text-[#ddd6fe]">Verify before you trust. Your digital security workspace.</p>
          <button onClick={onRefreshHealth} className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/15 px-3 py-2 text-xs hover:bg-white/10">
            <RefreshCw size={13} className={healthLoading ? "animate-spin" : ""} /> Refresh connection
          </button>
        </div>
        <ThemeToggle className="mt-3 border-white/15 text-[#ede9fe]" />
        <p className="mt-5 px-2 text-[10px] text-[#c4b5fd]">VERITAS AI</p>
      </aside>

      <header className="sticky top-0 z-50 flex items-center justify-between border-b border-line bg-canvas/95 px-4 py-3 backdrop-blur lg:hidden">
        <AccountButton compact className="mr-2 border-line text-ink" />
        <a href="#top" className="flex items-center gap-2 font-bold text-ink">
          <ShieldCheck size={25} /> VERITAS AI
        </a>
        <ThemeToggle className="ml-auto mr-2 border-line text-ink" />
        <button onClick={() => setMobileOpen(!mobileOpen)} aria-label="Toggle navigation" className="rounded-lg border border-line p-2 text-ink">
          {mobileOpen ? <X size={21} /> : <Menu size={21} />}
        </button>
      </header>
      {mobileOpen && (
        <nav className="fixed inset-x-0 top-[57px] z-50 flex flex-col gap-1 border-b border-line bg-canvas p-4 shadow-lg lg:hidden">
          {LINKS.map(({ label, href, icon: Icon }) => (
            <a key={label} href={href} onClick={() => setMobileOpen(false)} className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm text-ink hover:bg-tint">
              <Icon size={18} /> {label}
            </a>
          ))}
          <button onClick={onRefreshHealth} className="flex items-center gap-2 px-3 py-3 text-left text-sm text-ink">
            <RefreshCw size={16} /> {status}
          </button>
        </nav>
      )}
    </>
  );
}
