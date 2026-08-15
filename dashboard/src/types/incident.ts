export type IncidentStatus = "new" | "pr_created" | "ignored";

export type PullRequest = {
  id: number;
  url: string;
  branch_name: string;
  explanation: string;
  created_at: string;
};

export type Incident = {
  id: number;
  fingerprint: string;
  service_name: string;
  error_message: string;
  stack_trace: string;
  status: IncidentStatus;
  created_at: string;
  pull_request: PullRequest | null;
};

export type HealthCheck = {
  django: string;
  loki: string;
  ai_provider: string;
  gemini_configured: boolean;
  deepseek_configured: boolean;
  github_configured: boolean;
  resend_configured: boolean;
};
