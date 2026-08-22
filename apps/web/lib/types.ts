// Wire types mirroring apps/api/app/schemas -- the frontend never
// interprets rules or computes violations (spec §6.3), only renders
// what the API returns.

export type Severity = "error" | "warning";
export type EngineSource = "deterministic" | "llm";
export type ReportStatus = "pending" | "running" | "completed" | "failed";

export interface IssueLocation {
  blockId: string;
  paragraphIndex: number;
  sectionPath: string;
}

export interface Issue {
  id: string;
  ruleId: string;
  severity: Severity;
  engineSource: EngineSource;
  location: IssueLocation;
  message: string;
  source: string;
  suggestion: string | null;
}

export interface Report {
  id: string;
  versionId: string;
  status: ReportStatus;
  engineVersion: string;
  specVersion: string;
  startedAt: string | null;
  completedAt: string | null;
  issues: Issue[];
}

export interface Project {
  id: string;
  title: string;
  templateId: string;
  createdAt: string;
}

export interface Version {
  id: string;
  projectId: string;
  versionNo: number;
  uploadedAt: string;
}

export interface AuthTokens {
  accessToken: string;
  tokenType: string;
}

export interface PresignedUpload {
  uploadUrl: string;
  storageKey: string;
}
