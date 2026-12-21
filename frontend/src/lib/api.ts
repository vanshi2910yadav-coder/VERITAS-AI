
import type {
  EmailScanResponse,
  MediaScanResponse,
  FileIntakeResponse,
  HealthResponse,
  RecentScanHistoryItem,
  URLIntakeResponse,
  URLScanResponse,
} from "../types/api";

const RAW_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";
const API_BASE_URL = RAW_BASE_URL.trim().replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function buildUrl(path: string): string {
  return API_BASE_URL ? `${API_BASE_URL}${path}` : path;
}

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as {
      detail?: unknown;
      message?: unknown;
    };

    if (typeof data.detail === "string" && data.detail.trim()) {
      return data.detail;
    }

    if (typeof data.message === "string" && data.message.trim()) {
      return data.message;
    }
  } catch {
    // Response body is not JSON; fall back to HTTP status text.
  }

  return `Request failed with HTTP ${response.status}${response.statusText ? ` (${response.statusText})` : ""}.`;
}

async function requestJson<T>(
  path: string,
  init?: RequestInit,
  timeoutMs = 12000,
): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(buildUrl(path), {
      ...init,
      signal: controller.signal,
    });

    if (!response.ok) {
      throw new ApiError(await parseErrorMessage(response), response.status);
    }

    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) {
      throw err;
    }

    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError(
        "Backend request timed out. Please verify the API server is running.",
        504,
      );
    }

    throw new ApiError(
      "Unable to reach the VERITAS AI backend. Start FastAPI on port 8000 or verify VITE_API_BASE_URL.",
      0,
    );
  } finally {
    window.clearTimeout(timer);
  }
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/api/health", {
    method: "GET",
    headers: { Accept: "application/json" },
  });
}

export function fetchRecentScanHistory(
  limit = 10,
): Promise<RecentScanHistoryItem[]> {
  const boundedLimit = Math.max(1, Math.min(Math.floor(limit), 50));

  return requestJson<RecentScanHistoryItem[]>(
    `/api/scans/history?limit=${boundedLimit}`,
    {
      method: "GET",
      headers: { Accept: "application/json" },
    },
  );
}

export function submitUrlIntake(url: string): Promise<URLIntakeResponse> {
  return requestJson<URLIntakeResponse>("/api/intake/url", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify({ url }),
  });
}

export function scanUrlWithMl(url: string): Promise<URLScanResponse> {
  return requestJson<URLScanResponse>("/api/scan/url", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify({ url }),
  });
}

export function submitFileIntake(file: File): Promise<FileIntakeResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return requestJson<FileIntakeResponse>(
    "/api/intake/file",
    {
      method: "POST",
      headers: { Accept: "application/json" },
      body: formData,
    },
    25000,
  );
}

export function scanEmailWithAnalysis(file: File): Promise<EmailScanResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return requestJson<EmailScanResponse>(
    "/api/scan/email",
    {
      method: "POST",
      headers: { Accept: "application/json" },
      body: formData,
    },
    30000,
  );
}

export function scanMediaWithAnalysis(file: File): Promise<MediaScanResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return requestJson<MediaScanResponse>(
    "/api/scan/media",
    {
      method: "POST",
      headers: { Accept: "application/json" },
      body: formData,
    },
    60000,
  );
}


