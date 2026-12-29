import { useEffect, useState, type FormEvent, type ReactNode } from "react";

const API = ((import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "").trim().replace(/\/+$/, "");
const KEY = "veritas-token";
const nativeFetch = window.fetch.bind(window);

function logout() {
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
        {localStorage.getItem(KEY) && (
          <button onClick={logout} className="glass-card fixed bottom-4 right-4 z-50 cursor-pointer px-4 py-2 text-sm text-ink">
            Log out
          </button>
        )}
      </>
    );

  const field = "w-full rounded-lg border border-line bg-subtle px-3 py-2.5 text-ink";
  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      {state === "loading" ? (
        <p className="text-muted">Waking the server, this can take a minute…</p>
      ) : (
        <form onSubmit={submit} className="glass-card w-full max-w-sm space-y-4 p-6">
          <h1 className="text-2xl font-bold text-ink">VERITAS AI</h1>
          <p className="text-sm text-muted">{register ? "Create your account" : "Log in to continue"}</p>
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
