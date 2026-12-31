import { useState, type ChangeEvent } from "react";

const FREE = ["gmail.com", "yahoo.com", "yahoo.in", "outlook.com", "hotmail.com", "rediffmail.com", "proton.me"];

async function fingerprint(file: File) {
  const hash = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return Array.from(new Uint8Array(hash), (b) => b.toString(16).padStart(2, "0")).join("");
}

export function download(name: string, text: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
  link.download = name;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function checkSender(email: string, company: string) {
  const domain = email.trim().toLowerCase().split("@")[1];
  if (!domain || !domain.includes(".")) return "Enter a full email address.";
  if (FREE.includes(domain)) return `Warning: ${domain} is a free email service. Companies usually write from their own domain.`;
  const name = company.toLowerCase().replace(/[^a-z0-9]/g, "");
  if (name && !domain.replace(/[^a-z0-9]/g, "").includes(name))
    return `Check carefully: ${domain} does not contain the company name. Compare it with the official website.`;
  return `No obvious mismatch in ${domain}. A sender address can still be faked.`;
}

export function TrustTools() {
  const [email, setEmail] = useState("");
  const [company, setCompany] = useState("");
  const [sender, setSender] = useState("");
  const [expected, setExpected] = useState("");
  const [status, setStatus] = useState("");

  async function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    try {
      const hash = await fingerprint(file);
      const wanted = expected.trim().toLowerCase();
      if (wanted) return setStatus(wanted === hash ? "Match: same file as the fingerprint." : "No match: this file is different.");
      download("veritas-certificate.txt",
        `VERITAS AI file certificate\nFile: ${file.name}\nSize: ${file.size} bytes\nSHA-256: ${hash}\nCreated: ${new Date().toISOString()}\n\n` +
        "This identifies the file. It does not prove the content is genuine or safe, and this text file is not digitally signed.\n");
      setStatus(`Certificate downloaded. SHA-256: ${hash}`);
    } catch {
      setStatus("Could not read that file.");
    }
  }

  const field = "w-full rounded-lg border border-line bg-subtle px-3 py-2 text-ink";
  return (
    <section id="trust-tools" className="mx-auto grid max-w-7xl gap-4 px-4 pb-16 sm:px-6 lg:grid-cols-2 lg:px-8">
      <div className="glass-card space-y-3 p-5">
        <h3 className="font-semibold text-ink">Sender email check</h3>
        <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="hr@company.com" className={field} />
        <input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Company they claim to be" className={field} />
        <button type="button" onClick={() => setSender(checkSender(email, company))} className="cursor-pointer rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold text-white">
          Check sender
        </button>
        <p role="status" className="text-sm text-muted">{sender}</p>
      </div>
      <div className="glass-card space-y-3 p-5">
        <h3 className="font-semibold text-ink">File certificate</h3>
        <p className="text-sm text-muted">Choose a file to download its certificate. To verify a file, paste its SHA-256 first. The file stays on your device.</p>
        <input value={expected} onChange={(e) => setExpected(e.target.value)} placeholder="SHA-256 to verify (optional)" className={field} />
        <input type="file" onChange={onFile} className="w-full text-sm text-muted" />
        <p role="status" className="break-all text-sm text-ink">{status}</p>
      </div>
    </section>
  );
}
