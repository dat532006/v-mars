export type PreflightStatus = "READY" | "WARNING" | "INVALID";

export interface PreflightCheck {
  name: string;
  status: PreflightStatus;
  summary: string;
  resolved: string;
  details: unknown;
  action: string;
  required: boolean;
}

export interface ContestPreflight {
  contest_ready: boolean;
  CONTEST_READY: boolean;
  deployment_id: string;
  deployment_digest: string;
  config_drift?: boolean;
  checks: PreflightCheck[];
  invalid_count: number;
  warning_count: number;
}

export function preflightPresentation(preflight: ContestPreflight) {
  const invalid = preflight.checks.filter(
    (check) => check.required && check.status === "INVALID",
  );
  const warnings = preflight.checks.filter(
    (check) => check.status === "WARNING",
  );
  return {
    contestReady: preflight.contest_ready && invalid.length === 0,
    invalid,
    warnings,
    label:
      preflight.contest_ready && invalid.length === 0
        ? "CONTEST READY"
        : "CONTEST READY = false",
  };
}
