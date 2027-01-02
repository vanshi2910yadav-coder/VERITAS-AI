import { useEffect, useState } from "react";
import { RULES, checkSite } from "./FraudCheck";
import { spamScore } from "../lib/spamModel";
import { useLang } from "../lib/i18n";

type Stage = "received" | "clicked" | "shared" | "paid";

const TEXT = {
  en: {
    title: "Scam Action Plan", intro: "Paste the message, say what happened, and get your next steps.",
    stages: { received: "Only received it", clicked: "Clicked a link", shared: "Shared OTP, PIN or password", paid: "Sent money" },
    steps: {
      received: ["Do not reply, click or call back.", "Check with the company using its official website.", "Block and report the sender."],
      clicked: ["Close the page and enter nothing.", "Delete any app or file it downloaded and run a security scan.", "If you typed a password, change it now."],
      shared: ["Call your bank on its official number and block the card or account access.", "Change your passwords and PIN.", "Call 1930 and report at cybercrime.gov.in."],
      paid: ["Call 1930 immediately.", "Tell your bank and give the transaction ID.", "Report at cybercrime.gov.in and keep screenshots."],
    },
  },
  hi: {
    title: "ठगी से बचाव योजना", intro: "संदेश चिपकाएँ, बताएँ क्या हुआ, और अगले कदम जानें।",
    stages: { received: "सिर्फ़ संदेश मिला", clicked: "लिंक पर क्लिक किया", shared: "OTP, PIN या पासवर्ड बताया", paid: "पैसे भेज दिए" },
    steps: {
      received: ["जवाब न दें, क्लिक न करें, वापस कॉल न करें।", "कंपनी की आधिकारिक वेबसाइट से पुष्टि करें।", "भेजने वाले को ब्लॉक और रिपोर्ट करें।"],
      clicked: ["पेज बंद करें और कुछ न भरें।", "डाउनलोड हुई ऐप या फ़ाइल हटाएँ और सुरक्षा जाँच चलाएँ।", "पासवर्ड भरा था तो तुरंत बदलें।"],
      shared: ["बैंक के आधिकारिक नंबर पर कॉल करके कार्ड या खाता ब्लॉक कराएँ।", "पासवर्ड और PIN बदलें।", "1930 पर कॉल करें और cybercrime.gov.in पर शिकायत करें।"],
      paid: ["तुरंत 1930 पर कॉल करें।", "बैंक को बताएँ और ट्रांज़ैक्शन ID दें।", "cybercrime.gov.in पर शिकायत करें और स्क्रीनशॉट रखें।"],
    },
  },
  mr: {
    title: "फसवणूक कृती योजना", intro: "संदेश पेस्ट करा, काय झाले ते सांगा आणि पुढील पावले जाणून घ्या.",
    stages: { received: "फक्त संदेश आला", clicked: "लिंकवर क्लिक केले", shared: "OTP, PIN किंवा पासवर्ड सांगितला", paid: "पैसे पाठवले" },
    steps: {
      received: ["उत्तर देऊ नका, क्लिक करू नका, परत कॉल करू नका.", "कंपनीच्या अधिकृत वेबसाइटवरून खात्री करा.", "पाठवणाऱ्याला ब्लॉक आणि रिपोर्ट करा."],
      clicked: ["पेज बंद करा आणि काहीही भरू नका.", "डाउनलोड झालेले ॲप किंवा फाइल काढा आणि सुरक्षा तपासणी करा.", "पासवर्ड टाकला असल्यास लगेच बदला."],
      shared: ["बँकेच्या अधिकृत क्रमांकावर कॉल करून कार्ड किंवा खाते ब्लॉक करा.", "पासवर्ड आणि PIN बदला.", "1930 वर कॉल करा आणि cybercrime.gov.in वर तक्रार करा."],
      paid: ["लगेच 1930 वर कॉल करा.", "बँकेला कळवा आणि ट्रान्झॅक्शन ID द्या.", "cybercrime.gov.in वर तक्रार करा आणि स्क्रीनशॉट ठेवा."],
    },
  },
};

const find = (text: string, pattern: RegExp) => [...new Set(text.match(pattern) ?? [])];

function analyse(message: string, stage: Stage) {
  const signs = RULES.filter(([, rule]) => rule.test(message));
  if (spamScore(message) >= 0.5) signs.push(["A trained spam model also flags this message", /$^/]);
  const links = find(message, /(https?:\/\/|www\.)[^\s]+|\b[a-z0-9-]+\.(com|in|net|org|xyz|top|info)\b[^\s]*/gi).map((l) => l.replace(/[.,;:!?)]+$/, ""));
  const upi = find(message, /\b[\w.-]{2,}@[a-z]{2,}\b(?!\.)/gi);
  const phones = find(message, /(\+91[\s-]?)?\b[6-9]\d{9}\b/g);
  const amounts = find(message, /(₹|rs\.?|inr)\s?[\d,]+/gi);
  const list = (items: string[]) => items.join(", ") || "none found";
  const draft = `Subject: Report of a suspected online fraud

What happened: ${TEXT.en.stages[stage]}
Date and time: [fill in]
My name and contact: [fill in]
Bank and transaction ID: ${stage === "paid" ? "[fill in]" : "not applicable"}

Links: ${list(links)}
UPI IDs: ${list(upi)}
Phone numbers: ${list(phones)}
Amounts mentioned: ${list(amounts)}
Warning signs: ${list(signs.map(([label]) => label))}

Message received:
"${message.trim()}"

I request that this be looked into.`;
  const marks = signs.flatMap(([, rule]) => message.match(rule)?.[0] ?? []).filter(Boolean);
  const siteSigns = links.flatMap((link) => checkSite(link).map((s) => `${link}: ${s}`));
  return { signs: signs.map(([label]) => label), siteSigns, marks: [...new Set(marks)], draft };
}

export function ActionPlan() {
  const { lang, t } = useLang();
  const text = TEXT[lang === "hi" ? "hi" : lang === "mr" ? "mr" : "en"];
  const [message, setMessage] = useState(() => {
    const shared = new URLSearchParams(window.location.search);
    return [shared.get("text"), shared.get("url")].filter(Boolean).join(" ").slice(0, 5000);
  });
  useEffect(() => {
    if (!window.location.search) return;
    const timer = window.setTimeout(() => document.getElementById("action-plan")?.scrollIntoView(), 300);
    return () => window.clearTimeout(timer);
  }, []);
  const [stage, setStage] = useState<Stage>("received");
  const [plan, setPlan] = useState<ReturnType<typeof analyse> | null>(null);
  const [draft, setDraft] = useState("");
  const [note, setNote] = useState("");

  const field = "w-full rounded-lg border border-line bg-subtle px-3 py-2 text-ink";
  const button = "cursor-pointer rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50";

  const run = () => {
    const next = analyse(message, stage);
    setPlan(next);
    setDraft(next.draft);
    setNote("");
  };

  const highlighted = () => {
    if (!plan?.marks.length) return message;
    const escaped = plan.marks.map((m) => m.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    return message.split(new RegExp(`(${escaped.join("|")})`, "g")).map((part, i) =>
      plan.marks.includes(part) ? <mark key={i} className="rounded bg-amber-300 px-0.5 text-black">{part}</mark> : part);
  };

  const speak = () => {
    window.speechSynthesis.cancel();
    const voice = new SpeechSynthesisUtterance(text.steps[stage].join(" "));
    voice.lang = lang === "hi" ? "hi-IN" : lang === "mr" ? "mr-IN" : "en-IN";
    window.speechSynthesis.speak(voice);
  };

  return (
    <section id="action-plan" className="mx-auto max-w-7xl px-4 pb-16 sm:px-6 lg:px-8">
      <div className="glass-card space-y-3 p-5">
        <h2 className="text-2xl font-bold text-ink">{text.title}</h2>
        <p className="text-sm text-muted">{text.intro}</p>
        <textarea rows={4} value={message} onChange={(e) => { setMessage(e.target.value); setPlan(null); }} className={field} aria-label={text.title} />
        <select value={stage} onChange={(e) => { setStage(e.target.value as Stage); setPlan(null); }} className={field}>
          {(Object.keys(text.stages) as Stage[]).map((k) => <option key={k} value={k}>{text.stages[k]}</option>)}
        </select>
        <button type="button" onClick={run} disabled={!message.trim()} className={button}>Make my plan</button>
        {plan && (
          <div className="space-y-4 text-sm text-ink">
            <ol className="list-decimal pl-5">{text.steps[stage].map((s) => <li key={s}>{s}</li>)}</ol>
            <button type="button" onClick={speak} className="cursor-pointer text-brand underline">Read aloud</button>
            <p className="whitespace-pre-wrap break-words rounded-lg bg-subtle p-3">{highlighted()}</p>
            <ul className="list-disc break-all pl-5 text-muted">
              {[...plan.signs.map((s) => t(s)), ...plan.siteSigns].map((s) => <li key={s}>{s}</li>)}
              {!plan.signs.length && !plan.siteSigns.length && <li>No known warning signs found. This does not prove it is safe.</li>}
            </ul>
            <h3 className="font-semibold">Complaint draft (check and edit before sending)</h3>
            <textarea rows={12} value={draft} onChange={(e) => setDraft(e.target.value)} className={field} aria-label="Complaint draft" />
            <button type="button" className={button}
              onClick={() => navigator.clipboard.writeText(draft).then(() => setNote("Copied"), () => setNote("Select the text and copy it"))}>
              Copy draft
            </button>
            <span role="status" className="ml-3 text-muted">{note}</span>
          </div>
        )}
      </div>
    </section>
  );
}
