import { ShieldCheck } from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";

const API = ((import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "").trim().replace(/\/+$/, "");
const KEY = "veritas-token";
const nativeFetch = window.fetch.bind(window);

export function logout() {
  localStorage.removeItem(KEY);
  window.location.reload();
}

window.fetch = async (input, init = {}) => {
  const url = input instanceof Request ? input.url : String(input);
  const token = localStorage.getItem(KEY);
  if (!token || !url.startsWith(`${API}/api/`)) return nativeFetch(input, init);
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);
  const response = await nativeFetch(input, { ...init, headers });
  if (response.status === 401) logout();
  return response;
};

export function AuthGate({ children }: { children: ReactNode }) {
  const [state, setState] = useState<"loading" | "login" | "open">("loading");
  const [register, setRegister] = useState(false);
  const [welcome, setWelcome] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let timer = 0;
    const check = () =>
      nativeFetch(`${API}/api/auth/status`)
        .then(async (r) => {
          if (r.status === 404) return setState("open");
          const { enabled } = await r.json();
          setState(enabled && !localStorage.getItem(KEY) ? "login" : "open");
        })
        .catch(() => { timer = window.setTimeout(check, 4000); });
    void check();
    return () => window.clearTimeout(timer);
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const response = await nativeFetch(`${API}/api/auth/${register ? "register" : "login"}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget))),
      });
      const data = await response.json();
      if (!response.ok) return setError(data.detail ?? "Something went wrong.");
      localStorage.setItem(KEY, data.token);
      setState("open");
    } catch {
      setError("Could not reach the server.");
    } finally {
      setBusy(false);
    }
  }

  if (state === "open")
    return (
      <>
        {children}
      </>
    );

  const start = (signUp: boolean) => {
    setRegister(signUp);
    setError("");
    setWelcome(false);
  };

  if (state === "login" && welcome)
    return (
      <main className="cyber-grid flex min-h-screen flex-col items-center justify-center px-4 text-center">
        <span className="flex h-24 w-24 items-center justify-center rounded-3xl bg-gradient-to-br from-[#4c1d95] to-[#7c3aed] text-white shadow-2xl">
          <ShieldCheck size={52} />
        </span>
        <h1 className="mt-8 text-5xl font-bold tracking-tight text-ink sm:text-7xl">VERITAS AI</h1>
        <p className="mt-4 text-xl font-semibold text-brand">Verify Before You Trust.</p>
        <p className="mt-3 max-w-md text-muted">Check links, emails, files and images for warning signs.</p>
        <div className="mt-10 flex w-full max-w-sm flex-col gap-3 sm:flex-row">
          <button type="button" onClick={() => start(true)} className="flex-1 cursor-pointer rounded-xl bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] py-3 font-semibold text-white">
            Create account
          </button>
          <button type="button" onClick={() => start(false)} className="flex-1 cursor-pointer rounded-xl border border-line bg-surface py-3 font-semibold text-ink">
            Log in
          </button>
        </div>
        <ThemeToggle className="mt-8 border-line text-ink" />
      </main>
    );

  const field = "w-full rounded-lg border border-line bg-subtle px-3 py-2.5 text-ink";
  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      {state === "loading" ? (
        <p className="text-muted">Waking the server, this can take a minute…</p>
      ) : (
        <form onSubmit={submit} className="glass-card w-full max-w-sm space-y-4 p-6">
          <button type="button" onClick={() => setWelcome(true)} className="cursor-pointer text-sm text-muted">← Back</button>
          <h1 className="text-2xl font-bold text-ink">VERITAS AI</h1>
          <p className="text-sm text-muted">{register ? "Create your account" : "Log in to continue"}</p>
          {register && <input name="name" maxLength={60} placeholder="What's your name? (optional)" autoComplete="name" className={field} />}
          <input name="email" type="email" required placeholder="Email" autoComplete="email" className={field} />
          <input name="password" type="password" required minLength={8} placeholder="Password (8+ characters)"
            autoComplete={register ? "new-password" : "current-password"} className={field} />
          {error && <p role="alert" className="text-sm text-rose-400">{error}</p>}
          <button disabled={busy} className="w-full cursor-pointer rounded-lg bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] py-2.5 font-semibold text-white disabled:opacity-60">
            {busy ? "Please wait…" : register ? "Sign up" : "Log in"}
          </button>
          <button type="button" onClick={() => { setRegister(!register); setError(""); }} className="w-full cursor-pointer text-sm text-brand">
            {register ? "I already have an account" : "Create an account"}
          </button>
        </form>
      )}
    </div>
  );
}
