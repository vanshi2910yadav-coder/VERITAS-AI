import { useLang } from "../lib/i18n";

type Finding = string | { label?: string; detail?: string; description?: string; message?: string };
type Level = "high" | "medium" | "low" | "unknown";

const TEXT = {
  en: {
    title: "Why this result?", next: "What to do now", none: "No specific warning signs were reported.",
    high: "Do not click, open, reply or pay. Confirm through an official website or number you find yourself.",
    medium: "Pause and verify with the sender through a different, trusted channel before acting.",
    low: "No strong warning was found, but this is not proof of safety. Never share an OTP or PIN.",
    unknown: "The result is not conclusive. Check the source before trusting or sharing it.",
  },
  hi: {
    title: "यह परिणाम क्यों?", next: "अब क्या करें", none: "कोई विशेष चेतावनी संकेत नहीं बताया गया।",
    high: "क्लिक, ओपन, जवाब या भुगतान न करें। खुद खोजी हुई आधिकारिक वेबसाइट या नंबर से पुष्टि करें।",
    medium: "रुकें और कुछ करने से पहले किसी दूसरे भरोसेमंद तरीके से भेजने वाले की पुष्टि करें।",
    low: "कोई गंभीर चेतावनी नहीं मिली, पर यह सुरक्षा का प्रमाण नहीं है। OTP या PIN कभी साझा न करें।",
    unknown: "परिणाम निर्णायक नहीं है। भरोसा या साझा करने से पहले स्रोत जाँचें।",
  },
  mr: {
    title: "हा निकाल का?", next: "आता काय करावे", none: "कोणतेही विशिष्ट धोक्याचे चिन्ह नोंदवले नाही.",
    high: "क्लिक करू नका, उघडू नका, उत्तर देऊ नका किंवा पैसे देऊ नका. स्वतः शोधलेल्या अधिकृत वेबसाइट किंवा क्रमांकावरून खात्री करा.",
    medium: "थांबा आणि कृती करण्यापूर्वी दुसऱ्या विश्वासार्ह मार्गाने पाठवणाऱ्याची खात्री करा.",
    low: "मोठा धोका आढळला नाही, पण हा सुरक्षिततेचा पुरावा नाही. OTP किंवा PIN कधीही सांगू नका.",
    unknown: "निकाल निर्णायक नाही. विश्वास ठेवण्यापूर्वी किंवा शेअर करण्यापूर्वी स्रोत तपासा.",
  },
};

function levelOf(r: Record<string, any>): Level {
  const words = [r.risk_level, r.threat_analysis?.risk_level, r.verdict, r.ai_image_verdict].join(" ");
  if (/high|likely_fake|likely_ai|phishing_risk\b/.test(words) && !/low_predicted/.test(words)) return "high";
  if (/medium|suspicious/.test(words)) return "medium";
  if (/low|likely_real/.test(words)) return "low";
  return "unknown";
}

export function WhyResult({ result }: { result: object }) {
  const { lang } = useLang();
  const text = TEXT[lang === "hi" ? "hi" : lang === "mr" ? "mr" : "en"];
  const r = result as Record<string, any>;
  const found: Finding[] = [
    ...(r.signals ?? []), ...(r.indicators ?? []), ...(r.threat_analysis?.indicators ?? []),
    ...[r.signature_analysis?.explanation, r.summary, r.ai_image_summary].filter(Boolean),
  ];
  return (
    <div className="mt-4 rounded-xl border border-line bg-tint p-4 text-sm">
      <h4 className="font-semibold text-ink">{text.title}</h4>
      <ul className="mt-2 list-disc break-words pl-5 text-muted">
        {found.map((f, i) => (
          <li key={i}>{typeof f === "string" ? f : [f.label, f.detail ?? f.description ?? f.message].filter(Boolean).join(": ")}</li>
        ))}
        {!found.length && <li>{text.none}</li>}
      </ul>
      <h4 className="mt-3 font-semibold text-ink">{text.next}</h4>
      <p className="mt-1 text-muted">{text[levelOf(r)]}</p>
    </div>
  );
}
