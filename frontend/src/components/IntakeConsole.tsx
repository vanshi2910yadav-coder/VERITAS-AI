import { WhyResult } from "./WhyResult";
import { ScanShield } from "./ScanShield";

import { motion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  FileCheck2,
  Globe,
  Info,
  Loader2,
  Mail,
  ShieldAlert,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useRef, useState } from "react";
import { FileSearch, Image as ImageIcon } from "lucide-react";
import {
  ApiError,
  scanEmailWithAnalysis,
  scanMediaWithAnalysis,
  scanUrlWithMl,
  submitFileIntake,
} from "../lib/api";
import type {
  EmailScanResponse,
  MediaScanResponse,
  FileIntakeResponse,
  URLScanResponse,
} from "../types/api";

interface IntakeConsoleProps {
  onIntakeRecorded: () => void;
}

const MAX_FILE_BYTES = 25 * 1024 * 1024;

const ALLOWED_EXTENSIONS = [
  ".png",
  ".jpg",
  ".jpeg",
  ".webp",
  ".gif",
  ".mp4",
  ".mov",
  ".webm",
  ".mp3",
  ".wav",
  ".pdf",
  ".txt",
  ".json",
  ".eml",
];

function validateClientUrl(raw: string): string | null {
  const trimmed = raw.trim();

  if (!trimmed) {
    return "Enter a URL starting with http:// or https://.";
  }

  if (/\s/.test(trimmed)) {
    return "URL cannot contain spaces or whitespace.";
  }

  try {
    const parsed = new URL(trimmed);

    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
      return "Only http:// and https:// URLs are supported.";
    }

    if (
      !parsed.hostname ||
      (!parsed.hostname.includes(".") && parsed.hostname !== "localhost")
    ) {
      return "Enter a valid domain name (for example, https://example.com).";
    }

    return null;
  } catch {
    return "Invalid URL format. Include http:// or https://.";
  }
}

function validateClientFile(file: File): string | null {
  if (file.size === 0) {
    return "The selected file is empty (0 bytes).";
  }

  if (file.size > MAX_FILE_BYTES) {
    return "File exceeds the 25 MB upload limit.";
  }

  const dotIdx = file.name.lastIndexOf(".");
  const ext = dotIdx >= 0 ? file.name.slice(dotIdx).toLowerCase() : "";

  if (!ALLOWED_EXTENSIONS.includes(ext)) {
    return `Unsupported file type '${ext || "unknown"}'. Supported: ${ALLOWED_EXTENSIONS.join(", ")}.`;
  }

  return null;
}

function validateEmailFile(file: File): string | null {
  if (file.size === 0) {
    return "The selected email file is empty.";
  }

  if (file.size > MAX_FILE_BYTES) {
    return "Email file exceeds the 25 MB upload limit.";
  }

  if (!file.name.toLowerCase().endsWith(".eml")) {
    return "Only .eml email files are supported by the Email Scanner.";
  }

  return null;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function getThreatColor(level: string): string {
  if (level === "high") return "text-rose-300";
  if (level === "medium") return "text-amber-300";
  return "text-emerald-300";
}

function getThreatBorder(level: string): string {
  if (level === "high") return "border-rose-500/40";
  if (level === "medium") return "border-amber-400/40";
  return "border-emerald-400/30";
}

function getThreatBarColor(level: string): string {
  if (level === "high") return "bg-rose-500";
  if (level === "medium") return "bg-amber-400";
  return "bg-emerald-400";
}

function getIndicatorSeverityColor(severity: string): string {
  if (severity === "high") return "bg-rose-500/20 text-rose-300";
  if (severity === "medium") return "bg-amber-500/20 text-amber-300";
  return "bg-slate-700/70 text-slate-300";
}

function getUrlVerdictColor(verdict: string | null): string {
  if (verdict === "high_phishing_risk") return "text-rose-300";
  if (verdict === "suspicious") return "text-amber-300";
  return "text-emerald-300";
}

const TABS = [
  { id: "url", label: "URL", icon: Globe },
  { id: "file", label: "File", icon: FileSearch },
  { id: "email", label: "Email", icon: Mail },
  { id: "media", label: "Image & video", icon: ImageIcon },
] as const;

export function IntakeConsole({ onIntakeRecorded }: IntakeConsoleProps) {
  // URL scanner state
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("url");
  const [urlInput, setUrlInput] = useState("");
  const [urlLoading, setUrlLoading] = useState(false);
  const [urlError, setUrlError] = useState<string | null>(null);
  const [urlResult, setUrlResult] = useState<URLScanResponse | null>(null);

  // File intake state
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [fileLoading, setFileLoading] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);
  const [fileResult, setFileResult] = useState<FileIntakeResponse | null>(null);

  // Email scanner state
  const emailInputRef = useRef<HTMLInputElement | null>(null);
  const [selectedEmail, setSelectedEmail] = useState<File | null>(null);
  const [emailLoading, setEmailLoading] = useState(false);
  const [emailError, setEmailError] = useState<string | null>(null);
  const [emailResult, setEmailResult] = useState<EmailScanResponse | null>(null);
  // Image and video forensic screening state
  const mediaInputRef = useRef<HTMLInputElement | null>(null);
  const [selectedMedia, setSelectedMedia] = useState<File | null>(null);
  const [mediaLoading, setMediaLoading] = useState(false);
  const [mediaError, setMediaError] = useState<string | null>(null);
  const [mediaResult, setMediaResult] = useState<MediaScanResponse | null>(null);

  async function handleUrlSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setUrlError(null);
    setUrlResult(null);

    const validationError = validateClientUrl(urlInput);

    if (validationError) {
      setUrlError(validationError);
      return;
    }

    setUrlLoading(true);

    try {
      const response = await scanUrlWithMl(urlInput.trim());
      setUrlResult(response);
      onIntakeRecorded();
    } catch (err) {
      if (err instanceof ApiError) {
        setUrlError(err.message);
      } else {
        setUrlError("Unexpected error scanning URL.");
      }
    } finally {
      setUrlLoading(false);
    }
  }

  function handleSelectFile(file: File | null) {
    setFileError(null);
    setFileResult(null);

    if (!file) {
      setSelectedFile(null);
      return;
    }

    const validationError = validateClientFile(file);

    if (validationError) {
      setSelectedFile(null);
      setFileError(validationError);
      return;
    }

    setSelectedFile(file);
  }

  async function handleFileSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFileError(null);
    setFileResult(null);

    if (!selectedFile) {
      setFileError("Select or drop a supported file before submitting.");
      return;
    }

    const validationError = validateClientFile(selectedFile);

    if (validationError) {
      setFileError(validationError);
      return;
    }

    setFileLoading(true);

    try {
      const response = await submitFileIntake(selectedFile);
      setFileResult(response);
      onIntakeRecorded();
    } catch (err) {
      if (err instanceof ApiError) {
        setFileError(err.message);
      } else {
        setFileError("Unexpected error uploading file intake.");
      }
    } finally {
      setFileLoading(false);
    }
  }

  function handleSelectEmail(file: File | null) {
    setEmailError(null);
    setEmailResult(null);

    if (!file) {
      setSelectedEmail(null);
      return;
    }

    const validationError = validateEmailFile(file);

    if (validationError) {
      setSelectedEmail(null);
      setEmailError(validationError);
      return;
    }

    setSelectedEmail(file);
  }

  async function handleEmailSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setEmailError(null);
    setEmailResult(null);

    if (!selectedEmail) {
      setEmailError("Select an .eml email file before scanning.");
      return;
    }

    const validationError = validateEmailFile(selectedEmail);

    if (validationError) {
      setEmailError(validationError);
      return;
    }

    setEmailLoading(true);

    try {
      const response = await scanEmailWithAnalysis(selectedEmail);
      setEmailResult(response);
      onIntakeRecorded();
    } catch (err) {
      if (err instanceof ApiError) {
        setEmailError(err.message);
      } else {
        setEmailError("Unexpected error scanning email.");
      }
    } finally {
      setEmailLoading(false);
    }
  }

  function handleSelectMedia(file: File | null) {
    setMediaError(null);
    setMediaResult(null);
    if (!file) {
      setSelectedMedia(null);
      return;
    }

    const extension = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
    const allowed = [".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp4", ".mov", ".webm"];
    if (!allowed.includes(extension)) {
      setSelectedMedia(null);
      setMediaError("Supported formats: JPG, PNG, WEBP, GIF, MP4, MOV and WEBM.");
      return;
    }
    if (file.size === 0 || file.size > MAX_FILE_BYTES) {
      setSelectedMedia(null);
      setMediaError(file.size === 0 ? "The selected media file is empty." : "Media exceeds the 25 MB upload limit.");
      return;
    }
    setSelectedMedia(file);
  }

  async function handleMediaSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMediaError(null);
    setMediaResult(null);
    if (!selectedMedia) {
      setMediaError("Choose an image or video before screening.");
      return;
    }

    setMediaLoading(true);
    try {
      setMediaResult(await scanMediaWithAnalysis(selectedMedia));
    } catch (err) {
      setMediaError(err instanceof ApiError ? err.message : "Unexpected error screening media.");
    } finally {
      setMediaLoading(false);
    }
  }
  return (
    <section id="scanner" className="relative py-20">
      <ScanShield active={urlLoading || fileLoading || emailLoading || mediaLoading} />
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mb-10 max-w-3xl">
          <span className="font-[var(--font-mono)] text-xs font-semibold uppercase tracking-widest text-cyan-300">
            Live Verification Console
          </span>

          <h2 className="mt-2 font-[var(--font-display)] text-3xl font-bold text-ink sm:text-4xl">
            URL, Email & Media Verification Workspace
          </h2>

          <p className="mt-3 text-sm leading-relaxed text-slate-300 sm:text-base">
            VERITAS AI combines trained URL phishing detection, email
            phishing heuristics, file SHA-256 fingerprinting, file signature
            verification, and static file threat characteristic analysis.
            These checks provide security signals, not guaranteed safety or
            antivirus verdicts.
          </p>
        </div>

        <div className="mb-6 grid grid-cols-2 gap-2 rounded-2xl border border-line bg-subtle p-2 sm:grid-cols-4">
          {TABS.map(({ id, label, icon: Icon }) => (
            <button key={id} type="button" aria-pressed={tab === id} onClick={() => setTab(id)}
              className={`flex cursor-pointer items-center justify-center gap-2 rounded-xl px-3 py-3 text-sm font-semibold transition ${tab === id ? "bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] text-white" : "text-muted hover:bg-tint hover:text-ink"}`}>
              <Icon className="h-4 w-4" />
              {label}
            </button>
          ))}
        </div>

        <div className="mx-auto max-w-3xl">
          <div hidden={tab !== "url"}>
          {/* URL Scanner Card */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.4 }}
            className="glass-card glass-card-hover flex flex-col justify-between rounded-2xl p-6"
          >
            <div>
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-cyan-400/30 bg-cyan-500/10">
                    <Globe className="h-5 w-5 text-cyan-300" />
                  </div>

                  <div>
                    <h3 className="font-[var(--font-display)] text-lg font-semibold text-ink">
                      ML Phishing URL Scanner
                    </h3>
                    <p className="font-[var(--font-mono)] text-xs text-slate-400">
                      Checks a link for phishing signs
                    </p>
                  </div>
                </div>

                <span className="rounded-full border border-cyan-400/30 bg-cyan-500/10 px-2.5 py-1 font-[var(--font-mono)] text-[11px] text-cyan-200">
                  Scikit-learn ML
                </span>
              </div>

              <form onSubmit={handleUrlSubmit} className="mt-6 space-y-4" noValidate>
                <div>
                  <label
                    htmlFor="veritas-url-input"
                    className="block text-xs font-medium uppercase tracking-wider text-slate-300"
                  >
                    Target URL
                  </label>

                  <div className="mt-2 flex flex-col gap-2.5 sm:flex-row">
                    <input
                      id="veritas-url-input"
                      type="url"
                      value={urlInput}
                      onChange={(e) => {
                        setUrlInput(e.target.value);
                        if (urlError) setUrlError(null);
                      }}
                      placeholder="https://example.com/auth/verify"
                      aria-invalid={Boolean(urlError)}
                      className="w-full rounded-xl border border-slate-700/90 bg-slate-950/80 px-4 py-3 font-[var(--font-mono)] text-sm text-ink placeholder-slate-500 transition focus:border-cyan-400 focus:outline-none focus:ring-2 focus:ring-cyan-400/20"
                    />

                    <button
                      type="submit"
                      disabled={urlLoading}
                      className="inline-flex shrink-0 cursor-pointer items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-purple-600 to-cyan-500 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-cyan-500/15 transition hover:brightness-110 disabled:opacity-60"
                    >
                      {urlLoading ? (
                        <>
                          <Loader2 className="h-4 w-4 animate-spin" />
                          <span>Analyzing...</span>
                        </>
                      ) : (
                        <span>Scan URL</span>
                      )}
                    </button>
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>
                    Strict URL validation + Scikit-learn probability scoring
                  </span>

                  {(urlInput || urlResult || urlError) && (
                    <button
                      type="button"
                      onClick={() => {
                        setUrlInput("");
                        setUrlError(null);
                        setUrlResult(null);
                      }}
                      className="inline-flex cursor-pointer items-center gap-1 text-slate-300 hover:text-ink"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      <span>Clear</span>
                    </button>
                  )}
                </div>
              </form>

              {urlError && (
                <div
                  role="alert"
                  className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5 text-xs text-rose-200"
                >
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-300" />
                  <span>{urlError}</span>
                </div>
              )}

              {urlResult && <WhyResult result={urlResult} />}
              {urlResult && (
                <div
                  className={`mt-5 rounded-xl border bg-slate-950/75 p-4 ${
                    urlResult.verdict === "high_phishing_risk"
                      ? "border-rose-500/45"
                      : urlResult.verdict === "suspicious"
                        ? "border-amber-400/45"
                        : "border-cyan-400/35"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
                    <div className="flex items-center gap-2 text-xs font-semibold">
                      {urlResult.verdict === "high_phishing_risk" ? (
                        <ShieldAlert className="h-4 w-4 text-rose-400" />
                      ) : urlResult.verdict === "suspicious" ? (
                        <AlertTriangle className="h-4 w-4 text-amber-300" />
                      ) : (
                        <CheckCircle2 className="h-4 w-4 text-cyan-300" />
                      )}

                      <span
                        className={
                          urlResult.verdict === "high_phishing_risk"
                            ? "text-rose-300"
                            : urlResult.verdict === "suspicious"
                              ? "text-amber-300"
                              : "text-cyan-200"
                        }
                      >
                        {urlResult.verdict === "high_phishing_risk"
                          ? "High Phishing Risk Detected"
                          : urlResult.verdict === "suspicious"
                            ? "Suspicious URL Patterns"
                            : "Low Predicted Phishing Pattern"}
                      </span>
                    </div>

                    <span className="font-[var(--font-mono)] text-[11px] text-slate-300">
                      Risk Score: {urlResult.risk_score}/100
                    </span>
                  </div>

                  <div className="mt-3">
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
                      <div
                        className={`h-full transition-all duration-300 ${
                          urlResult.verdict === "high_phishing_risk"
                            ? "bg-rose-500"
                            : urlResult.verdict === "suspicious"
                              ? "bg-amber-400"
                              : "bg-cyan-400"
                        }`}
                        style={{
                          width: `${Math.min(100, Math.max(4, urlResult.risk_score))}%`,
                        }}
                      />
                    </div>
                  </div>

                  <dl className="mt-3 grid grid-cols-1 gap-2 font-[var(--font-mono)] text-[11px] sm:grid-cols-2">
                    <div className="rounded-lg bg-slate-900/80 p-2.5">
                      <dt className="text-slate-400">
                        Model Confidence (This URL)
                      </dt>
                      <dd className="mt-0.5 text-sm font-semibold text-ink">
                        {(urlResult.model_confidence * 100).toFixed(1)}%{" "}
                        <span className="text-[11px] font-normal text-slate-300">
                          ({urlResult.predicted_label})
                        </span>
                      </dd>
                    </div>

                    <div className="rounded-lg bg-slate-900/80 p-2.5">
                      <dt className="text-slate-400">
                        Test Benchmark Accuracy
                      </dt>
                      <dd className="mt-0.5 text-sm font-semibold text-cyan-200">
                        {urlResult.model_test_metrics.accuracy != null
                          ? `${(urlResult.model_test_metrics.accuracy * 100).toFixed(1)}%`
                          : "N/A"}{" "}
                        <span className="text-[11px] font-normal text-slate-400">
                          (ROC-AUC{" "}
                          {urlResult.model_test_metrics.roc_auc != null
                            ? urlResult.model_test_metrics.roc_auc.toFixed(3)
                            : "—"}
                          )
                        </span>
                      </dd>
                    </div>

                    <div className="rounded-lg bg-slate-900/80 p-2">
                      <dt className="text-slate-400">Phishing Probability</dt>
                      <dd className="mt-0.5 text-slate-100">
                        {(urlResult.phishing_probability * 100).toFixed(1)}%
                      </dd>
                    </div>

                    <div className="rounded-lg bg-slate-900/80 p-2">
                      <dt className="text-slate-400">Hostname</dt>
                      <dd className="mt-0.5 truncate text-cyan-200">
                        {urlResult.parsed.hostname}
                      </dd>
                    </div>
                  </dl>

                  {urlResult.signals.length > 0 && (
                    <div className="mt-3 space-y-1.5">
                      <p className="font-[var(--font-mono)] text-[11px] uppercase tracking-wider text-slate-400">
                        Observed URL Signals
                      </p>

                      <ul className="space-y-1.5">
                        {urlResult.signals.map((signal) => (
                          <li
                            key={signal.code}
                            className="rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2 text-xs"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-medium text-slate-100">
                                {signal.label}
                              </span>

                              <span
                                className={`rounded px-1.5 py-0.5 font-[var(--font-mono)] text-[10px] uppercase ${getIndicatorSeverityColor(signal.severity)}`}
                              >
                                {signal.severity}
                              </span>
                            </div>

                            <p className="mt-1 text-[11px] text-slate-400">
                              {signal.detail}
                            </p>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="mt-3 flex items-start gap-2 rounded-lg border border-amber-400/25 bg-amber-500/10 p-2.5 text-[11px] leading-relaxed text-amber-100">
                    <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-300" />
                    <span>
                      {urlResult.safety_disclaimer} Confidence reflects how
                      strongly this URL matches learned patterns, not
                      guaranteed accuracy on this individual link.
                    </span>
                  </div>

                  <p className="mt-2.5 truncate font-[var(--font-mono)] text-[10px] text-slate-400">
                    {urlResult.model_version} · SHA-256{" "}
                    {urlResult.parsed.url_sha256}
                  </p>
                </div>
              )}
            </div>
          </motion.div>
          </div>
          <div hidden={tab !== "file"}>
          {/* File Upload Interface Card */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.4, delay: 0.08 }}
            className="glass-card glass-card-hover flex flex-col justify-between rounded-2xl p-6"
          >
            <div>
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-purple-400/30 bg-purple-500/10">
                    <UploadCloud className="h-5 w-5 text-purple-300" />
                  </div>

                  <div>
                    <h3 className="font-[var(--font-display)] text-lg font-semibold text-ink">
                      File Upload Interface
                    </h3>
                    <p className="font-[var(--font-mono)] text-xs text-slate-400">
                      Checks a file's signature and contents
                    </p>
                  </div>
                </div>

                <span className="rounded-full border border-slate-700 bg-slate-900/70 px-2.5 py-1 font-[var(--font-mono)] text-[11px] text-slate-300">
                  Max 25 MB
                </span>
              </div>

              <form onSubmit={handleFileSubmit} className="mt-6 space-y-4">
                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    setIsDragging(true);
                  }}
                  onDragLeave={() => setIsDragging(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setIsDragging(false);
                    const dropped = e.dataTransfer.files?.[0] ?? null;
                    handleSelectFile(dropped);
                  }}
                  className={`rounded-xl border border-dashed p-5 text-center transition ${
                    isDragging
                      ? "border-cyan-400 bg-cyan-500/10"
                      : "border-slate-700 bg-slate-950/60 hover:border-purple-400/50"
                  }`}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept={ALLOWED_EXTENSIONS.join(",")}
                    onChange={(e) =>
                      handleSelectFile(e.target.files?.[0] ?? null)
                    }
                    className="sr-only"
                    id="veritas-file-input"
                  />

                  <FileCheck2 className="mx-auto h-7 w-7 text-purple-300" />

                  <p className="mt-2 text-sm font-medium text-slate-200">
                    {selectedFile
                      ? `${selectedFile.name} (${formatBytes(selectedFile.size)})`
                      : "Drag & drop an image, video, audio, or document"}
                  </p>

                  <p className="mt-1 text-xs text-slate-400">
                    PNG, JPG, WEBP, MP4, WAV, PDF, JSON, EML · Real SHA-256 hashing
                  </p>

                  <div className="mt-4 flex flex-wrap items-center justify-center gap-2.5">
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      className="cursor-pointer rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-200 transition hover:border-cyan-400/50 hover:text-ink"
                    >
                      Choose File
                    </button>

                    <button
                      type="submit"
                      disabled={!selectedFile || fileLoading}
                      className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-gradient-to-r from-purple-600 to-cyan-500 px-4 py-2 text-xs font-semibold text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      {fileLoading ? (
                        <>
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          <span>Analyzing & Logging...</span>
                        </>
                      ) : (
                        <span>Upload & Analyze File</span>
                      )}
                    </button>

                    {(selectedFile || fileResult || fileError) && (
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedFile(null);
                          setFileError(null);
                          setFileResult(null);

                          if (fileInputRef.current) {
                            fileInputRef.current.value = "";
                          }
                        }}
                        className="inline-flex cursor-pointer items-center gap-1 rounded-lg px-2.5 py-2 text-xs text-slate-300 hover:text-ink"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        <span>Reset</span>
                      </button>
                    )}
                  </div>
                </div>
              </form>

              {fileError && (
                <div
                  role="alert"
                  className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5 text-xs text-rose-200"
                >
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-300" />
                  <span>{fileError}</span>
                </div>
              )}

              {fileResult && <WhyResult result={fileResult} />}
              {fileResult && (
                <div className="mt-5 rounded-xl border border-emerald-400/30 bg-slate-950/70 p-4">
                  <div className="flex items-center justify-between gap-2 border-b border-slate-800 pb-2.5">
                    <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
                      <CheckCircle2 className="h-4 w-4" />
                      <span>File Intake Recorded</span>
                    </div>

                    <span className="font-[var(--font-mono)] text-[11px] text-cyan-300">
                      Signature: {fileResult.signature_analysis.analysis_status}
                    </span>
                  </div>

                  <p className="mt-2.5 text-xs leading-relaxed text-slate-300">
                    {fileResult.message}
                  </p>

                  <dl className="mt-3 grid grid-cols-1 gap-2 font-[var(--font-mono)] text-[11px] sm:grid-cols-2">
                    <div className="rounded-lg bg-slate-900/80 p-2">
                      <dt className="text-slate-400">Filename & Size</dt>
                      <dd className="mt-0.5 truncate text-cyan-200">
                        {fileResult.metadata.filename} ·{" "}
                        {formatBytes(fileResult.metadata.byte_size)}
                      </dd>
                    </div>

                    <div className="rounded-lg bg-slate-900/80 p-2">
                      <dt className="text-slate-400">Magic Header (Hex)</dt>
                      <dd className="mt-0.5 text-slate-100">
                        {fileResult.metadata.header_hex || "N/A"}
                      </dd>
                    </div>

                    <div className="rounded-lg bg-slate-900/80 p-2 sm:col-span-2">
                      <dt className="text-slate-400">File SHA-256</dt>
                      <dd className="mt-0.5 break-all text-purple-200">
                        {fileResult.metadata.sha256}
                      </dd>
                    </div>
                  </dl>

                  <div className="mt-3 rounded-lg border border-slate-800 bg-slate-900/80 p-3">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                      File Signature Analysis
                    </p>

                    <dl className="mt-2 grid grid-cols-2 gap-2 font-[var(--font-mono)] text-[11px]">
                      <div>
                        <dt className="text-slate-400">Detected Type</dt>
                        <dd className="mt-1 text-cyan-200">
                          {fileResult.signature_analysis.detected_type.toUpperCase()}
                        </dd>
                      </div>

                      <div>
                        <dt className="text-slate-400">Signature Valid</dt>
                        <dd
                          className={
                            fileResult.signature_analysis.signature_valid
                              ? "mt-1 text-emerald-300"
                              : "mt-1 text-amber-300"
                          }
                        >
                          {fileResult.signature_analysis.signature_valid
                            ? "Yes"
                            : "No"}
                        </dd>
                      </div>
                    </dl>

                    <p className="mt-2 text-xs leading-relaxed text-slate-300">
                      {fileResult.signature_analysis.explanation}
                    </p>

                    <p className="mt-2 text-[10px] leading-relaxed text-slate-500">
                      Signature checks identify file formats from their header
                      bytes. They do not establish that a file is safe or free
                      of malware.
                    </p>
                  </div>

                  <div
                    className={`mt-3 rounded-lg border bg-slate-900/80 p-3 ${getThreatBorder(fileResult.threat_analysis.risk_level)}`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <ShieldAlert
                          className={`h-4 w-4 ${getThreatColor(fileResult.threat_analysis.risk_level)}`}
                        />
                        <p className="text-xs font-semibold uppercase tracking-wider text-slate-200">
                          File Threat Characteristics
                        </p>
                      </div>

                      <span
                        className={`font-[var(--font-mono)] text-xs font-bold uppercase ${getThreatColor(fileResult.threat_analysis.risk_level)}`}
                      >
                        {fileResult.threat_analysis.risk_level} risk
                      </span>
                    </div>

                    <div className="mt-3 flex items-end justify-between gap-3">
                      <div>
                        <p className="font-[var(--font-mono)] text-[10px] uppercase tracking-wider text-slate-400">
                          Heuristic Risk Score
                        </p>
                        <p
                          className={`mt-1 text-3xl font-bold ${getThreatColor(fileResult.threat_analysis.risk_level)}`}
                        >
                          {fileResult.threat_analysis.risk_score}
                          <span className="text-sm font-medium text-slate-400">
                            /100
                          </span>
                        </p>
                      </div>

                      <span className="text-right font-[var(--font-mono)] text-[10px] text-slate-400">
                        {fileResult.threat_analysis.indicators.length} indicator(s)
                        detected
                      </span>
                    </div>

                    <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-800">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${getThreatBarColor(fileResult.threat_analysis.risk_level)}`}
                        style={{
                          width: `${Math.min(100, Math.max(0, fileResult.threat_analysis.risk_score))}%`,
                        }}
                      />
                    </div>

                    <p className="mt-3 text-xs leading-relaxed text-slate-300">
                      {fileResult.threat_analysis.summary}
                    </p>

                    {fileResult.threat_analysis.indicators.length > 0 ? (
                      <div className="mt-3 space-y-2">
                        <p className="font-[var(--font-mono)] text-[10px] uppercase tracking-wider text-slate-400">
                          Detected Indicators
                        </p>

                        <ul className="space-y-2">
                          {fileResult.threat_analysis.indicators.map(
                            (indicator, index) => (
                              <li
                                key={`${indicator.code}-${index}`}
                                className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5"
                              >
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <span className="text-xs font-medium text-slate-100">
                                    {indicator.label}
                                  </span>

                                  <div className="flex items-center gap-2">
                                    <span
                                      className={`rounded px-1.5 py-0.5 font-[var(--font-mono)] text-[10px] uppercase ${getIndicatorSeverityColor(indicator.severity)}`}
                                    >
                                      {indicator.severity}
                                    </span>

                                    <span className="font-[var(--font-mono)] text-[10px] text-slate-400">
                                      +{indicator.points} pts
                                    </span>
                                  </div>
                                </div>

                                <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
                                  {indicator.detail}
                                </p>
                              </li>
                            ),
                          )}
                        </ul>
                      </div>
                    ) : (
                      <div className="mt-3 flex items-center gap-2 rounded-lg border border-emerald-400/20 bg-emerald-500/5 p-2.5 text-xs text-emerald-200">
                        <CheckCircle2 className="h-4 w-4 shrink-0" />
                        <span>
                          No configured suspicious characteristics were detected.
                        </span>
                      </div>
                    )}

                    <div className="mt-3 flex items-start gap-2 rounded-lg border border-amber-400/20 bg-amber-500/5 p-2.5 text-[10px] leading-relaxed text-amber-100">
                      <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-300" />
                      <span>
                        This score is based on static metadata and filename
                        heuristics. It is a prioritization signal, not a
                        malware probability or antivirus verdict. Files are not
                        executed or deeply inspected.
                      </span>
                    </div>

                    <p className="mt-2 font-[var(--font-mono)] text-[10px] text-slate-500">
                      Analysis method:{" "}
                      {fileResult.threat_analysis.analysis_method}
                    </p>
                  </div>
                </div>
              )}
            </div>
          </motion.div>
          </div>
          <div hidden={tab !== "email"}>
          {/* Email Phishing Scanner Card */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.4, delay: 0.16 }}
            className="glass-card glass-card-hover flex flex-col justify-between rounded-2xl p-6"
          >
            <div>
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-amber-400/30 bg-amber-500/10">
                    <Mail className="h-5 w-5 text-amber-300" />
                  </div>

                  <div>
                    <h3 className="font-[var(--font-display)] text-lg font-semibold text-ink">
                      Email Phishing Scanner
                    </h3>
                    <p className="font-[var(--font-mono)] text-xs text-slate-400">
                      Checks a saved email for warning signs
                    </p>
                  </div>
                </div>

                <span className="rounded-full border border-amber-400/30 bg-amber-500/10 px-2.5 py-1 font-[var(--font-mono)] text-[11px] text-amber-200">
                  Static Analysis
                </span>
              </div>

              <form onSubmit={handleEmailSubmit} className="mt-6 space-y-4">
                <div className="rounded-xl border border-dashed border-slate-700 bg-slate-950/60 p-5 text-center">
                  <input
                    ref={emailInputRef}
                    type="file"
                    accept=".eml,message/rfc822"
                    onChange={(e) =>
                      handleSelectEmail(e.target.files?.[0] ?? null)
                    }
                    className="sr-only"
                    id="veritas-email-input"
                  />

                  <Mail className="mx-auto h-7 w-7 text-amber-300" />

                  <p className="mt-2 text-sm font-medium text-slate-200">
                    {selectedEmail
                      ? `${selectedEmail.name} (${formatBytes(selectedEmail.size)})`
                      : "Select an email message (.eml)"}
                  </p>

                  <p className="mt-1 text-xs text-slate-400">
                    Upload a saved email file for phishing analysis.
                  </p>

                  <div className="mt-4 flex flex-wrap items-center justify-center gap-2.5">
                    <button
                      type="button"
                      onClick={() => emailInputRef.current?.click()}
                      className="cursor-pointer rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-200 transition hover:border-amber-400/50 hover:text-ink"
                    >
                      Choose Email
                    </button>

                    <button
                      type="submit"
                      disabled={!selectedEmail || emailLoading}
                      className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] px-4 py-2 text-xs font-semibold text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      {emailLoading ? (
                        <>
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          <span>Analyzing Email...</span>
                        </>
                      ) : (
                        <span>Scan Email</span>
                      )}
                    </button>

                    {(selectedEmail || emailResult || emailError) && (
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedEmail(null);
                          setEmailError(null);
                          setEmailResult(null);

                          if (emailInputRef.current) {
                            emailInputRef.current.value = "";
                          }
                        }}
                        className="inline-flex cursor-pointer items-center gap-1 rounded-lg px-2.5 py-2 text-xs text-slate-300 hover:text-ink"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        <span>Reset</span>
                      </button>
                    )}
                  </div>
                </div>
              </form>

              {emailError && (
                <div
                  role="alert"
                  className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5 text-xs text-rose-200"
                >
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-300" />
                  <span>{emailError}</span>
                </div>
              )}

              {emailResult && <WhyResult result={emailResult} />}
              {emailResult && (
                <div
                  className={`mt-5 rounded-xl border bg-slate-950/75 p-4 ${getThreatBorder(emailResult.risk_level)}`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
                    <div className="flex items-center gap-2">
                      <ShieldAlert
                        className={`h-4 w-4 ${getThreatColor(emailResult.risk_level)}`}
                      />
                      <span
                        className={`text-xs font-semibold uppercase ${getThreatColor(emailResult.risk_level)}`}
                      >
                        {emailResult.risk_level} email risk
                      </span>
                    </div>

                    <span className="font-[var(--font-mono)] text-xs text-slate-300">
                      Risk Score: {emailResult.risk_score}/100
                    </span>
                  </div>

                  <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${getThreatBarColor(emailResult.risk_level)}`}
                      style={{
                        width: `${Math.min(100, Math.max(0, emailResult.risk_score))}%`,
                      }}
                    />
                  </div>

                  <dl className="mt-3 space-y-2 text-xs">
                    <div className="rounded-lg bg-slate-900/80 p-2.5">
                      <dt className="text-slate-400">Sender</dt>
                      <dd className="mt-1 break-all text-cyan-200">
                        {emailResult.sender || "Not available"}
                      </dd>
                    </div>

                    <div className="rounded-lg bg-slate-900/80 p-2.5">
                      <dt className="text-slate-400">Reply-To</dt>
                      <dd className="mt-1 break-all text-slate-200">
                        {emailResult.reply_to || "Not provided"}
                      </dd>
                    </div>

                    <div className="rounded-lg bg-slate-900/80 p-2.5">
                      <dt className="text-slate-400">Subject</dt>
                      <dd className="mt-1 break-words text-slate-100">
                        {emailResult.subject || "(No subject)"}
                      </dd>
                    </div>
                  </dl>

                  <p className="mt-3 text-xs leading-relaxed text-slate-300">
                    {emailResult.summary}
                  </p>

                  <div className="mt-3">
                    <p className="font-[var(--font-mono)] text-[10px] uppercase tracking-wider text-slate-400">
                      Threat Indicators ({emailResult.indicators.length})
                    </p>

                    {emailResult.indicators.length > 0 ? (
                      <ul className="mt-2 space-y-2">
                        {emailResult.indicators.map((indicator, index) => (
                          <li
                            key={`${indicator.code}-${index}`}
                            className="rounded-lg border border-slate-800 bg-slate-900/70 p-2.5"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="text-xs font-medium text-slate-100">
                                {indicator.label}
                              </span>

                              <div className="flex items-center gap-2">
                                <span
                                  className={`rounded px-1.5 py-0.5 font-[var(--font-mono)] text-[10px] uppercase ${getIndicatorSeverityColor(indicator.severity)}`}
                                >
                                  {indicator.severity}
                                </span>
                                <span className="font-[var(--font-mono)] text-[10px] text-slate-400">
                                  +{indicator.points} pts
                                </span>
                              </div>
                            </div>

                            <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
                              {indicator.detail}
                            </p>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-2 rounded-lg bg-slate-900/70 p-3 text-xs text-slate-300">
                        No configured suspicious email indicators were detected.
                      </p>
                    )}
                  </div>

                  <div className="mt-3">
                    <p className="font-[var(--font-mono)] text-[10px] uppercase tracking-wider text-slate-400">
                      Extracted URLs ({emailResult.extracted_urls.length})
                    </p>

                    {emailResult.extracted_urls.length > 0 ? (
                      <ul className="mt-2 space-y-1.5">
                        {emailResult.extracted_urls.map((url, index) => (
                          <li
                            key={`${url}-${index}`}
                            className="break-all rounded-lg border border-slate-800 bg-slate-900/70 p-2 text-[11px] text-cyan-200"
                          >
                            {url}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-2 text-xs text-slate-400">
                        No URLs were extracted from this email.
                      </p>
                    )}
                  </div>

                  <div className="mt-3">
                    <p className="font-[var(--font-mono)] text-[10px] uppercase tracking-wider text-slate-400">
                      URL ML Predictions
                    </p>

                    {!emailResult.url_ml_available && (
                      <p className="mt-2 rounded-lg border border-amber-400/20 bg-amber-500/5 p-2.5 text-[11px] text-amber-200">
                        The URL ML model was unavailable during this scan.
                      </p>
                    )}

                    {emailResult.url_predictions.length > 0 ? (
                      <ul className="mt-2 space-y-2">
                        {emailResult.url_predictions.map((prediction, index) => (
                          <li
                            key={`${prediction.url}-${index}`}
                            className="rounded-lg border border-slate-800 bg-slate-900/70 p-2.5"
                          >
                            <p className="break-all text-[11px] text-cyan-200">
                              {prediction.url}
                            </p>

                            {prediction.error ? (
                              <p className="mt-1 text-[11px] text-amber-300">
                                Prediction unavailable: {prediction.error}
                              </p>
                            ) : (
                              <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                                <span
                                  className={`text-[11px] font-semibold ${getUrlVerdictColor(prediction.verdict)}`}
                                >
                                  {prediction.verdict || "No verdict"}
                                </span>

                                <span className="font-[var(--font-mono)] text-[10px] text-slate-300">
                                  {prediction.phishing_probability != null
                                    ? `Phishing: ${(prediction.phishing_probability * 100).toFixed(1)}%`
                                    : "Probability unavailable"}
                                </span>
                              </div>
                            )}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-2 text-xs text-slate-400">
                        No URL predictions are available.
                      </p>
                    )}
                  </div>

                  <div className="mt-3 rounded-lg border border-slate-800 bg-slate-900/70 p-3">
                    <p className="text-xs font-semibold text-slate-200">
                      Email Body Preview
                    </p>
                    <p className="mt-2 max-h-48 overflow-y-auto whitespace-pre-wrap break-words text-[11px] leading-relaxed text-slate-400">
                      {emailResult.body_text || "No readable body text found."}
                    </p>
                  </div>

                  <div className="mt-3 flex items-start gap-2 rounded-lg border border-amber-400/20 bg-amber-500/5 p-2.5 text-[10px] leading-relaxed text-amber-100">
                    <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-300" />
                    <span>{emailResult.safety_disclaimer}</span>
                  </div>

                  <p className="mt-2 font-[var(--font-mono)] text-[10px] text-slate-500">
                    Analysis method: {emailResult.analysis_method}
                  </p>
                </div>
              )}
            </div>
          </motion.div>
          </div>
          <div hidden={tab !== "media"}>
          {/* Image and Video Forensic Screening Card */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.4, delay: 0.24 }}
            className="glass-card glass-card-hover flex flex-col rounded-2xl p-6"
          >
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-violet-400/30 bg-violet-500/10">
                  <ShieldAlert className="h-5 w-5 text-violet-300" />
                </div>
                <div>
                  <h3 className="font-[var(--font-display)] text-lg font-semibold text-ink">
                    Image & Video Screening
                  </h3>
                  <p className="font-[var(--font-mono)] text-xs text-slate-400">
                    Screens images and videos
                  </p>
                </div>
              </div>
              <span className="rounded-full border border-violet-400/30 bg-violet-500/10 px-2.5 py-1 font-[var(--font-mono)] text-[11px] text-violet-200">
                OpenCV
              </span>
            </div>

            <form onSubmit={handleMediaSubmit} className="mt-6 space-y-4">
              <div className="rounded-xl border border-dashed border-slate-700 bg-slate-950/60 p-5 text-center">
                <p className="mb-2 text-xs text-muted">When AI detection is on, images are sent to Sightengine, a third-party service. Do not upload private photos.</p>
                  <input
                  ref={mediaInputRef}
                  type="file"
                  accept=".jpg,.jpeg,.png,.webp,.gif,.mp4,.mov,.webm"
                  onChange={(e) => handleSelectMedia(e.target.files?.[0] ?? null)}
                  className="sr-only"
                  id="veritas-media-input"
                />
                <UploadCloud className="mx-auto h-7 w-7 text-violet-300" />
                <p className="mt-2 break-all text-sm font-medium text-slate-200">
                  {selectedMedia
                    ? `${selectedMedia.name} (${formatBytes(selectedMedia.size)})`
                    : "Select an image or video for screening"}
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  JPG, PNG, WEBP, GIF, MP4, MOV, WEBM · Max 25 MB
                </p>
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  <button
                    type="button"
                    onClick={() => mediaInputRef.current?.click()}
                    className="cursor-pointer rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-200 hover:border-violet-400/50 hover:text-ink"
                  >
                    Choose Media
                  </button>
                  <button
                    type="submit"
                    disabled={!selectedMedia || mediaLoading}
                    className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-gradient-to-r from-violet-600 to-cyan-500 px-4 py-2 text-xs font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {mediaLoading ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        Screening...
                      </>
                    ) : "Screen Media"}
                  </button>
                  {(selectedMedia || mediaResult || mediaError) && (
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedMedia(null);
                        setMediaResult(null);
                        setMediaError(null);
                        if (mediaInputRef.current) mediaInputRef.current.value = "";
                      }}
                      className="rounded-lg px-2.5 py-2 text-xs text-slate-300 hover:text-ink"
                    >
                      Reset
                    </button>
                  )}
                </div>
              </div>
            </form>

            {mediaError && (
              <div role="alert" className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5 text-xs text-rose-200">
                <AlertTriangle className="mr-2 inline h-4 w-4" />
                {mediaError}
              </div>
            )}

            {mediaResult && <WhyResult result={mediaResult} />}
            {mediaResult && (
              <div className="mt-5 rounded-xl border border-amber-400/30 bg-slate-950/75 p-4">
                <div className="flex items-center gap-2 border-b border-slate-800 pb-3 text-xs font-semibold text-amber-200">
                  <Info className="h-4 w-4" />
                  Media Analysis Complete
                </div>

                <dl className="mt-3 grid grid-cols-2 gap-2 font-[var(--font-mono)] text-[11px]">
                  <div className="rounded-lg bg-slate-900/80 p-2.5">
                    <dt className="text-slate-400">Media Type</dt>
                    <dd className="mt-1 text-cyan-200">{mediaResult.media_type.toUpperCase()}</dd>
                  </div>
                  <div className="rounded-lg bg-slate-900/80 p-2.5">
                    <dt className="text-slate-400">Frames Analyzed</dt>
                    <dd className="mt-1 text-cyan-200">{mediaResult.frames_analyzed}</dd>
                  </div>
                  <div className="col-span-2 rounded-lg bg-slate-900/80 p-2.5">
                    <dt className="text-slate-400">File</dt>
                    <dd className="mt-1 break-all text-slate-200">{mediaResult.filename}</dd>
                  </div>
                  {mediaResult.duration_seconds != null && (
                    <div className="rounded-lg bg-slate-900/80 p-2.5">
                      <dt className="text-slate-400">Duration</dt>
                      <dd className="mt-1 text-cyan-200">{mediaResult.duration_seconds.toFixed(2)} s</dd>
                    </div>
                  )}
                </dl>

                {mediaResult.media_type === "image" && (
                  <>
                    <div className="mt-4 rounded-lg border border-cyan-400/20 bg-slate-900/70 p-3">
                      <h3 className="text-xs font-semibold text-cyan-200">Face Deepfake Assessment</h3>
                      <p className="mt-2 text-sm text-slate-200">
                        {mediaResult.deepfake_model_available
                          ? mediaResult.verdict === "likely_fake"
                            ? "Likely manipulated face"
                            : mediaResult.verdict === "likely_real"
                              ? "Likely authentic face"
                              : "Inconclusive"
                          : "Model unavailable"}
                      </p>
                      <p className="mt-1 text-[11px] text-slate-400">
                        Face detected: {mediaResult.face_detected == null ? "Unknown" : mediaResult.face_detected ? "Yes" : "No"}
                        {mediaResult.face_confidence != null && ` · Face confidence: ${mediaResult.face_confidence.toFixed(1)}%`}
                      </p>
                      {mediaResult.fake_confidence != null && mediaResult.real_confidence != null && (
                        <p className="mt-1 text-[11px] text-slate-400">
                          Fake: {mediaResult.fake_confidence.toFixed(1)}% · Real: {mediaResult.real_confidence.toFixed(1)}%
                        </p>
                      )}
                    </div>

                    <div className="mt-3 rounded-lg border border-violet-400/20 bg-slate-900/70 p-3">
                      <h3 className="text-xs font-semibold text-violet-200">AI-Generated Image Assessment</h3>
                      <p className="mt-2 text-sm text-slate-200">
                        {!mediaResult.ai_image_model_available
                          ? "Model unavailable"
                          : mediaResult.ai_image_verdict === "likely_ai_generated"
                            ? "Likely AI-generated"
                            : mediaResult.ai_image_verdict === "likely_real"
                              ? "Likely real"
                              : "Inconclusive"}
                      </p>
                      {mediaResult.ai_probability != null && mediaResult.real_image_probability != null && (
                        <p className="mt-1 text-[11px] text-slate-400">
                          AI probability: {mediaResult.ai_probability.toFixed(1)}% · Real probability: {mediaResult.real_image_probability.toFixed(1)}%
                        </p>
                      )}
                      {mediaResult.ai_image_summary && (
                        <p className="mt-2 text-xs leading-relaxed text-slate-300">{mediaResult.ai_image_summary}</p>
                      )}
                    </div>
                  </>
                )}

                {mediaResult.media_type === "video" && (
                  <div className="mt-4 rounded-lg border border-amber-400/25 bg-amber-500/10 p-3 text-[11px] leading-relaxed text-amber-100">
                    Video analysis currently uses OpenCV forensic screening only. A trained video deepfake classifier and temporal analysis are not configured.
                  </div>
                )}

                <p className="mt-3 text-xs leading-relaxed text-slate-300">
                  {mediaResult.summary}
                </p>

                <div className="mt-3 rounded-lg border border-amber-400/25 bg-amber-500/10 p-3 text-[11px] leading-relaxed text-amber-100">
                  Model predictions are estimates, not proof of authenticity or manipulation. The face deepfake and whole-image AI assessments use separate models and should be interpreted independently.
                </div>

                <p className="mt-2 font-[var(--font-mono)] text-[10px] text-slate-500">
                  Method: {mediaResult.analysis_method}
                  {" · Face model: "}{mediaResult.deepfake_model_available ? "Available" : "Unavailable"}
                  {mediaResult.media_type === "image" && ` · AI image model: ${mediaResult.ai_image_model_available ? "Available" : "Unavailable"}`}
                </p>
              </div>
            )}
          </motion.div>
          </div>
        </div>
      </div>
    </section>
  );
}


