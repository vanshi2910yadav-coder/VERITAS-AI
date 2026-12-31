import { download } from "./TrustTools";
import { useEffect, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { logout } from "./AuthGate";
import { useLang } from "../lib/i18n";

const API = ((import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "").trim().replace(/\/+$/, "");
type Profile = { email: string; name: string; phone: string };
type Item = { id: string; kind: string; label: string; result: string; created_at: string };
type Old = { scan_id: string; scan_type: string; target_label: string; risk_level: string; created_at: string };
const TABS = ["all", "url", "file", "email", "image", "video"];
const field = "w-full rounded-lg border border-line bg-subtle px-3 py-2 text-ink";

export function AccountButton({ className = "", compact = false }: { className?: string; compact?: boolean }) {
  const { t, lang, setLang } = useLang();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<Item[]>([]);
  const [old, setOld] = useState<Old[]>([]);
  const [tab, setTab] = useState("all");
  const [note, setNote] = useState("");

  useEffect(() => {
    if (!localStorage.getItem("veritas-token")) return;
    void fetch(`${API}/api/auth/me`).then(async (r) => r.ok && setProfile(await r.json())).catch(() => {});
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const load = async <T,>(path: string, set: (value: T) => void) => {
      const r = await fetch(`${API}${path}`);
      if (r.ok) set(await r.json());
    };
    void load("/api/auth/library", setItems);
    void load("/api/scans/history", setOld);
  }, [open]);

  if (!profile) return null;
  const name = profile.name || profile.email;

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const r = await fetch(`${API}/api/auth/me`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget))),
    });
    if (r.ok) setProfile(await r.json());
    setNote(r.ok ? "Saved" : "Could not save");
  }

  async function remove() {
    const password = window.prompt(t("Enter your password to permanently delete your account"));
    if (!password) return;
    const r = await fetch(`${API}/api/auth/delete`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password }),
    });
    if (r.ok) logout();
    else setNote("Could not delete the account. Check your password.");
  }

  const shown = items.filter((i) => tab === "all" || i.kind === tab);
  const listed = new Set(items.map((i) => i.label));
  const earlier = old.filter((o) => !listed.has(o.target_label));
  const row = (id: string, kind: string, label: string, result: string, date: string) => (
    <li key={id} className="flex justify-between gap-3 border-b border-line py-2 text-sm">
      <span className="min-w-0">
        <span className="block truncate text-ink">{label}</span>
        <span className="text-xs text-muted">{kind} · {new Date(date).toLocaleString()}</span>
      </span>
      <span className="shrink-0 text-xs text-brand">{result.replaceAll("_", " ")}</span>
    </li>
  );

  return (
    <>
      <button type="button" onClick={() => { setNote(""); setOpen(true); }} aria-label="My account"
        className={`flex min-w-0 cursor-pointer items-center gap-2 rounded-xl border p-2 text-left ${className}`}>
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-violet-600 font-bold text-white">
          {name[0].toUpperCase()}
        </span>
        {!compact && (
          <span className="min-w-0">
            <span className="block truncate text-sm font-semibold">{name}</span>
            <span className="text-xs opacity-70">My account</span>
          </span>
        )}
      </button>
      {open && createPortal(
        <div role="dialog" aria-modal="true" aria-label="My account" className="fixed inset-0 z-[70] flex justify-start bg-black/50">
          <div className="h-full w-full max-w-md overflow-y-auto bg-surface p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold text-ink">{t("My account")}</h2>
              <button type="button" onClick={() => setOpen(false)} className="cursor-pointer text-muted">Close</button>
            </div>
            <form onSubmit={save} className="mt-4 space-y-2">
              <input name="name" defaultValue={profile.name} placeholder="What's your name?" maxLength={60} className={field} />
              <input name="phone" type="tel" defaultValue={profile.phone} placeholder="Phone number (optional)" maxLength={20} className={field} />
              <input value={profile.email} readOnly aria-label="Email" className={field} />
              <button className="cursor-pointer rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold text-white">Save</button>
              <span role="status" className="ml-3 text-sm text-muted">{note}</span>
            </form>
            <label className="mt-4 block text-sm text-ink">
              {t("Language")}
              <select value={lang} onChange={(e) => setLang(e.target.value)} className={field}>
                <option value="en">English</option>
                <option value="hi">हिन्दी</option>
                <option value="mr">मराठी</option>
              </select>
            </label>
            <h3 className="mt-6 font-semibold text-ink">{t("Library")}</h3>
            <p className="text-xs text-muted">Names and results of your scans. Uploaded files are not stored here.</p>
            <div className="mt-2 flex flex-wrap gap-1">
              {TABS.map((t) => (
                <button key={t} type="button" onClick={() => setTab(t)} aria-pressed={tab === t}
                  className={`cursor-pointer rounded-full px-3 py-1 text-xs capitalize ${tab === t ? "bg-violet-600 text-white" : "bg-tint text-ink"}`}>
                  {t}
                </button>
              ))}
            </div>
            {shown.length > 0 && (
              <button type="button" className="mt-2 cursor-pointer text-sm text-brand underline"
                onClick={() => download("veritas-report.txt", "VERITAS AI scan report\n\n" +
                  shown.map((i) => `${new Date(i.created_at).toLocaleString()} | ${i.kind} | ${i.label} | ${i.result}`).join("\n") +
                  "\n\nResults are screening estimates, not proof. If unsure, do not click, pay or share details.\n")}>
                Download report
              </button>
            )}
            <ul className="mt-2">
              {shown.map((i) => row(i.id, i.kind, i.label, i.result, i.created_at))}
              {!shown.length && <li className="py-3 text-sm text-muted">Nothing here yet.</li>}
            </ul>
            {earlier.length > 0 && (
              <>
                <h3 className="mt-6 font-semibold text-ink">Earlier scans</h3>
                <ul>{earlier.map((o) => row(o.scan_id, o.scan_type, o.target_label, o.risk_level, o.created_at))}</ul>
              </>
            )}
            <button type="button" onClick={logout} className="mt-6 w-full cursor-pointer rounded-lg border border-line py-2 text-sm text-ink">{t("Log out")}</button>
            <button type="button" onClick={remove} className="mt-2 w-full cursor-pointer py-2 text-sm text-rose-500">{t("Delete account")}</button>
          </div>
        </div>,
        document.body,
      )}
    </>
  );
}
