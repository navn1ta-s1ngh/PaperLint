// Thin fetch wrapper around apps/api. Contains no business logic or rule
// interpretation (spec §6.3) -- it forwards requests and returns
// whatever the API responds with. This is the only network boundary --
// no raw `fetch` calls belong anywhere else in the app.

import type {
  AuthTokens,
  Issue,
  PresignedUpload,
  Project,
  Report,
  Version,
} from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
    credentials: "include",
  });

  if (!response.ok) {
    throw new ApiError(response.status, `${init?.method ?? "GET"} ${path} failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

// Wire-shape helpers -- the backend uses snake_case, our types are
// camelCase (spec §6.3: the frontend never reinterprets values, only
// reshapes field names when talking to the wire).
interface AuthTokensWire {
  access_token: string;
  token_type: string;
}

function fromAuthTokensWire(wire: AuthTokensWire): AuthTokens {
  return { accessToken: wire.access_token, tokenType: wire.token_type };
}

interface PresignedUploadWire {
  upload_url: string;
  storage_key: string;
}

function fromPresignedUploadWire(wire: PresignedUploadWire): PresignedUpload {
  return { uploadUrl: wire.upload_url, storageKey: wire.storage_key };
}

export const apiClient = {
  health: () => request<{ status: string }>("/health"),

  register: (email: string, password: string) =>
    request<AuthTokensWire>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }).then(fromAuthTokensWire),

  login: (email: string, password: string) =>
    request<AuthTokensWire>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }).then(fromAuthTokensWire),

  refresh: () =>
    request<AuthTokensWire>("/auth/refresh", { method: "POST" }).then(fromAuthTokensWire),

  listProjects: () => request<Project[]>("/projects"),

  getProject: (projectId: string) => request<Project>(`/projects/${projectId}`),

  createProject: (title: string, templateId: string) =>
    request<Project>("/projects", {
      method: "POST",
      body: JSON.stringify({ title, template_id: templateId }),
    }),

  presignUpload: (projectId: string) =>
    request<PresignedUploadWire>(`/projects/${projectId}/versions/presign`, {
      method: "POST",
    }).then(fromPresignedUploadWire),

  registerVersion: (projectId: string, storageKey: string, fileHash: string) =>
    request<Version>(`/projects/${projectId}/versions`, {
      method: "POST",
      body: JSON.stringify({ storage_key: storageKey, file_hash: fileHash }),
    }),

  getVersion: (projectId: string, versionId: string) =>
    request<Version>(`/projects/${projectId}/versions/${versionId}`),

  getReport: (reportId: string) => request<Report>(`/reports/${reportId}`),

  getReportIssues: (reportId: string) => request<Issue[]>(`/reports/${reportId}/issues`),
};
