import { useSyncExternalStore } from "react";

const TEXT: Record<string, [string, string]> = {
  "Fraud Check": ["धोखाधड़ी जाँच", "फसवणूक तपासणी"],
  "Scam message or call": ["ठगी वाला संदेश या कॉल", "फसवा संदेश किंवा कॉल"],
  "Lookalike website": ["नकली जैसी वेबसाइट", "हुबेहूब दिसणारी वेबसाइट"],
  "Payment QR code": ["भुगतान QR कोड", "पेमेंट QR कोड"],
  "Check message": ["संदेश जाँचें", "संदेश तपासा"],
  "Check website": ["वेबसाइट जाँचें", "वेबसाइट तपासा"],
  "Runs in your browser. Finds common warning signs, not proof of fraud or safety.": ["यह आपके ब्राउज़र में चलता है। यह चेतावनी के संकेत ढूँढता है, धोखाधड़ी या सुरक्षा का प्रमाण नहीं देता।", "हे तुमच्या ब्राउझरमध्ये चालते. ते धोक्याची चिन्हे शोधते; फसवणूक किंवा सुरक्षिततेचा पुरावा देत नाही."],
  "Upload a QR image to see who gets paid before you pay.": ["भुगतान से पहले QR की तस्वीर अपलोड करके देखें कि पैसा किसे जाएगा।", "पैसे देण्यापूर्वी QR चा फोटो अपलोड करून पैसे कोणाला जाणार ते पाहा."],
  "High risk: several warning signs": ["अधिक जोखिम: कई चेतावनी संकेत", "जास्त धोका: अनेक धोक्याची चिन्हे"],
  "Be careful: one warning sign": ["सावधान: एक चेतावनी संकेत", "सावध राहा: एक धोक्याचे चिन्ह"],
  "No known warning signs found": ["कोई ज्ञात चेतावनी संकेत नहीं मिला", "ओळखीचे धोक्याचे चिन्ह आढळले नाही"],
  "Asks for an OTP, PIN, CVV or password": ["OTP, PIN, CVV या पासवर्ड माँगता है", "OTP, PIN, CVV किंवा पासवर्ड मागतो"],
  "Asks you to pay a fee or deposit first": ["पहले शुल्क या जमा राशि माँगता है", "आधी शुल्क किंवा अनामत रक्कम मागतो"],
  "Prize, lottery or gift claim": ["इनाम, लॉटरी या उपहार का दावा", "बक्षीस, लॉटरी किंवा भेटवस्तूचा दावा"],
  "Guaranteed or very high returns": ["पक्के या बहुत अधिक मुनाफ़े का वादा", "हमखास किंवा खूप जास्त परताव्याचे आश्वासन"],
  "Easy job or earn-from-home offer": ["आसान नौकरी या घर बैठे कमाई का प्रस्ताव", "सोपी नोकरी किंवा घरबसल्या कमाईची ऑफर"],
  "Instant loan offer": ["तुरंत लोन का प्रस्ताव", "तत्काळ कर्जाची ऑफर"],
  "Threatens arrest or legal action": ["गिरफ़्तारी या कानूनी कार्रवाई की धमकी", "अटक किंवा कायदेशीर कारवाईची धमकी"],
  "Threatens to block your account or service": ["खाता या सेवा बंद करने की धमकी", "खाते किंवा सेवा बंद करण्याची धमकी"],
  "Pressures you to act quickly": ["जल्दी करने का दबाव", "घाई करण्यासाठी दबाव"],
  "Asks you to install an app or share your screen": ["ऐप इंस्टॉल करने या स्क्रीन साझा करने को कहता है", "ॲप इन्स्टॉल करायला किंवा स्क्रीन शेअर करायला सांगतो"],
  "Contains a shortened link": ["इसमें छोटा किया गया लिंक है", "यात लहान केलेली लिंक आहे"],
  "Lost money?": ["पैसे चले गए?", "पैसे गेले?"],
  "Call this number now, tell your bank, and report online:": ["इस नंबर पर तुरंत कॉल करें, बैंक को बताएँ और ऑनलाइन शिकायत करें:", "या क्रमांकावर लगेच कॉल करा, बँकेला कळवा आणि ऑनलाइन तक्रार करा:"],
  "My account": ["मेरा खाता", "माझे खाते"],
  "Language": ["भाषा", "भाषा"],
  "Library": ["लाइब्रेरी", "संग्रह"],
  "Log out": ["लॉग आउट", "लॉग आउट"],
  "Delete account": ["खाता हटाएँ", "खाते हटवा"],
  "Enter your password to permanently delete your account": ["खाता हमेशा के लिए हटाने हेतु पासवर्ड डालें", "खाते कायमचे हटवण्यासाठी पासवर्ड टाका"],
};

let current = "en";
try {
  current = localStorage.getItem("veritas-lang") ?? "en";
} catch {
  /* storage blocked: stay in English */
}
const listeners = new Set<() => void>();

function setLang(next: string) {
  current = next;
  try {
    localStorage.setItem("veritas-lang", next);
  } catch {
    /* choice lasts for this visit only */
  }
  listeners.forEach((notify) => notify());
}

export function useLang() {
  const lang = useSyncExternalStore(
    (notify) => { listeners.add(notify); return () => { listeners.delete(notify); }; },
    () => current,
  );
  const t = (text: string) => {
    const [hi, mr] = TEXT[text] ?? [text, text];
    return lang === "hi" ? hi : lang === "mr" ? mr : text;
  };
  return { lang, setLang, t };
}
