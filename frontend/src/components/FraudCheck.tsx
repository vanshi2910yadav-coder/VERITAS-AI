import { spamScore } from "../lib/spamModel";
import { useState, type ChangeEvent } from "react";
import jsQR from "jsqr";
import { useLang } from "../lib/i18n";

export const RULES: [string, RegExp][] = [
  ["Asks for an OTP, PIN, CVV or password", /\b(otp|pin|cvv|password)\b/i],
  ["Asks you to pay a fee or deposit first", /(registration|processing|security|training|joining) (fee|charge|deposit|amount)|pay .{0,20}(first|to (claim|receive|confirm))/i],
  ["Prize, lottery or gift claim", /lottery|lucky draw|you (have )?won|prize|kbc|free gift/i],
  ["Guaranteed or very high returns", /guaranteed (return|profit|income)|double your money|daily (profit|income|earning)/i],
  ["Easy job or earn-from-home offer", /earn .{0,20}(per day|daily)|like .{0,10}videos|part[- ]time job.{0,30}(whatsapp|telegram)|no interview/i],
  ["Instant loan offer", /instant loan|pre-?approved loan|loan .{0,20}without (documents|cibil)/i],
  ["Threatens arrest or legal action", /digital arrest|arrest|police case|cbi|customs|narcotics|legal action/i],
  ["Threatens to block your account or service", /(account|kyc|sim|electricity|card).{0,30}(block|suspend|expire|disconnect)/i],
  ["Pressures you to act quickly", /urgent|immediately|within \d+ ?(hours?|minutes?)|today only|last chance|turant|abhi/i],
  ["Asks you to install an app or share your screen", /anydesk|teamviewer|quick ?support|screen ?shar|\.apk/i],
  ["Contains a shortened link", /bit\.ly|tinyurl|t\.co\/|cutt\.ly|rb\.gy/i],
];

const BRANDS: Record<string, string[]> = {
  sbi: ["sbi.co.in", "onlinesbi.sbi", "sbi.bank.in"], hdfc: ["hdfcbank.com", "hdfc.bank.in"],
  icici: ["icicibank.com", "icici.bank.in"], paytm: ["paytm.com"], phonepe: ["phonepe.com"],
  amazon: ["amazon.in", "amazon.com"], flipkart: ["flipkart.com"], google: ["google.com", "google.co.in"],
  microsoft: ["microsoft.com"], instagram: ["instagram.com"], whatsapp: ["whatsapp.com"],
  netflix: ["netflix.com"], irctc: ["irctc.co.in"], uidai: ["uidai.gov.in"], npci: ["npci.org.in"],
};

export function checkSite(value: string): string[] {
  let url: URL;
  try {
    url = new URL(value.includes("://") ? value.trim() : `https://${value.trim()}`);
  } catch {
    return ["This is not a valid web address."];
  }
  const host = url.hostname.replace(/^www\./, "");
  const found: string[] = [];
  if (url.protocol === "http:" && value.startsWith("http:")) found.push("Uses HTTP, which is not encrypted.");
  if (/^\d+(\.\d+){3}$/.test(host)) found.push("Uses a bare IP address instead of a name.");
  if (host.includes("xn--")) found.push("Uses special characters that can imitate other letters.");
  const plain = host.replace(/0/g, "o").replace(/1/g, "l").replace(/rn/g, "m");
  for (const [brand, official] of Object.entries(BRANDS)) {
    const genuine = official.some((d) => host === d || host.endsWith(`.${d}`));
    const words = plain.split(/[.-]/);
    if (!genuine && words.some((w) => w.includes(brand))) found.push(`Mentions "${brand}" but is not on its listed official domain.`);
  }
  return found;
}

function checkUpi(text: string): string[] {
  if (!text.toLowerCase().startsWith("upi://")) return [`QR contains: ${text}`, ...(text.includes(".") ? checkSite(text) : [])];
  const q = new URLSearchParams(text.slice(text.indexOf("?") + 1));
  return [
    `Money goes to UPI ID: ${q.get("pa") ?? "not given"}`,
    `Name shown in QR (not verified): ${q.get("pn") ?? "not given"}`,
    `Amount: ${q.get("am") ? `₹${q.get("am")}` : "you will enter it"}`,
    "Scanning and entering your PIN SENDS money. You never need a PIN to receive it.",
  ];
}

export function FraudCheck() {
  const { t } = useLang();
  const [message, setMessage] = useState("");
  const [site, setSite] = useState("");
  const [result, setResult] = useState<{ title: string; lines: string[] } | null>(null);

  const checkMessage = () => {
    const lines = RULES.filter(([, rule]) => rule.test(message)).map(([label]) => label);
    if (spamScore(message) >= 0.5) lines.push("A trained spam model also flags this message");
    setResult({
      title: lines.length >= 2 ? "High risk: several warning signs" : lines.length ? "Be careful: one warning sign" : "No known warning signs found",
      lines,
    });
  };

  async function readQr(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    try {
      const image = await createImageBitmap(file);
      const scale = Math.min(1, 1200 / Math.max(image.width, image.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(image.width * scale);
      canvas.height = Math.round(image.height * scale);
      const context = canvas.getContext("2d")!;
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      const data = context.getImageData(0, 0, canvas.width, canvas.height);
      const code = jsQR(data.data, data.width, data.height);
      setResult(code ? { title: "QR code details", lines: checkUpi(code.data) } : { title: "No QR code found", lines: [] });
    } catch {
      setResult({ title: "Could not read that image", lines: [] });
    }
  }

  const field = "w-full rounded-lg border border-line bg-subtle px-3 py-2 text-ink";
  const button = "cursor-pointer rounded-lg bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50";

  return (
    <section id="fraud-check" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
      <h2 className="text-3xl font-bold text-ink">{t("Fraud Check")}</h2>
      <p className="mt-2 text-sm text-muted">{t("Runs in your browser. Finds common warning signs, not proof of fraud or safety.")}</p>
      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <div className="glass-card space-y-3 p-5">
          <h3 className="font-semibold text-ink">{t("Scam message or call")}</h3>
          <textarea rows={5} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Paste the message, job offer, or what the caller said" className={field} />
          <button type="button" onClick={checkMessage} disabled={!message.trim()} className={button}>{t("Check message")}</button>
        </div>
        <div className="glass-card space-y-3 p-5">
          <h3 className="font-semibold text-ink">{t("Lookalike website")}</h3>
          <input value={site} onChange={(e) => setSite(e.target.value)} placeholder="sbi-kyc-update.com" className={field} />
          <button type="button" disabled={!site.trim()} className={button}
            onClick={() => { const lines = checkSite(site); setResult({ title: lines.length ? "Warning signs found" : "No lookalike signs found", lines }); }}>
            {t("Check website")}
          </button>
        </div>
        <div className="glass-card space-y-3 p-5">
          <h3 className="font-semibold text-ink">{t("Payment QR code")}</h3>
          <p className="text-sm text-muted">{t("Upload a QR image to see who gets paid before you pay.")}</p>
          <input type="file" accept="image/*" onChange={readQr} className="w-full text-sm text-muted" />
        </div>
      </div>
      {result && (
        <div role="status" className="glass-card mt-4 p-5">
          <h3 className="font-semibold text-ink">{t(result.title)}</h3>
          <ul className="mt-2 list-disc break-all pl-5 text-sm text-muted">{result.lines.map((l) => <li key={l}>{t(l)}</li>)}</ul>
        </div>
      )}
      <p className="mt-4 rounded-xl border border-line bg-tint p-4 text-sm text-ink">
        <strong>{t("Lost money?")}</strong> {t("Call this number now, tell your bank, and report online:")} <a href="tel:1930" className="font-bold text-brand">1930</a>{" "}
        <a href="https://cybercrime.gov.in" target="_blank" rel="noreferrer" className="text-brand underline">cybercrime.gov.in</a>.
      </p>
    </section>
  );
}
