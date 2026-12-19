
export interface DatabaseHealth {
  engine: "sqlite";
  connected: boolean;
  latency_ms: number | null;
  intake_records: number | null;
  error: string | null;
}

export interface URLModelStatus {
  model_version: string | null;
  test_accuracy: number | null;
  test_f1_score: number | null;
  test_roc_auc: number | null;
}

export interface MLModuleStatus {
  stage: string;
  pipeline_ready: boolean;
  libraries: Record<string, boolean>;
  url_model?: URLModelStatus | null;
  note: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  stage: string;
  timestamp: string;
  uptime_seconds: number;
  database: DatabaseHealth;
  modules: Record<string, boolean>;
  ml: MLModuleStatus;
}

export interface ParsedURLMetadata {
  canonical_url: string;
  scheme: string;
  hostname: string;
  port: number | null;
  path: string;
  query_param_count: number;
  url_sha256: string;
}

export interface URLIntakeResponse {
  id: string;
  intake_type: "url";
  status: "validated_stage1_intake";
  ml_analysis_available: boolean;
  message: string;
  parsed: ParsedURLMetadata;
  created_at: string;
}

export interface URLRiskSignal {
  code: string;
  label: string;
  detail: string;
  severity: "low" | "medium" | "high";
}

export interface ModelTestMetrics {
  accuracy: number | null;
  precision: number | null;
  recall: number | null;
  f1_score: number | null;
  roc_auc: number | null;
  samples: number | null;
}

export interface URLScanResponse {
  scan_id: string;
  intake_id: string;
  parsed: ParsedURLMetadata;
  predicted_label: "phishing" | "legitimate";
  verdict: "high_phishing_risk" | "suspicious" | "low_predicted_risk";
  phishing_probability: number;
  legitimate_probability: number;
  model_confidence: number;
  risk_score: number;
  model_version: string;
  model_test_metrics: ModelTestMetrics;
  signals: URLRiskSignal[];
  safety_disclaimer: string;
  created_at: string;
}

export interface FileMetadata {
  filename: string;
  content_type: string;
  extension: string;
  byte_size: number;
  sha256: string;
  header_hex: string;
}

export interface FileSignatureAnalysis {
  detected_type: string;
  signature_valid: boolean;
  extension_matches: boolean | null;
  analysis_status: "verified" | "mismatch" | "unverified";
  explanation: string;
}

export interface FileThreatIndicator {
  code: string;
  label: string;
  detail: string;
  severity: "low" | "medium" | "high";
  points: number;
}

export interface FileThreatAnalysis {
  risk_score: number;
  risk_level: "low" | "medium" | "high";
  indicators: FileThreatIndicator[];
  summary: string;
  analysis_method: "static_heuristics";
}

export interface FileIntakeResponse {
  id: string;
  intake_type: "file";
  status: "validated_stage1_intake";
  ml_analysis_available: boolean;
  message: string;
  metadata: FileMetadata;
  signature_analysis: FileSignatureAnalysis;
  threat_analysis: FileThreatAnalysis;
  created_at: string;
}
