import type {
  QueryView,
  SubmissionMode,
  SubmissionPolicy,
  SubmissionPreview,
} from "./workspaceTypes";

export const TOP_N_PRESETS = [1, 5, 10, 20, 50, 100] as const;
export const SCORE_CUTOFFS = [1, 5, 20, 50, 100] as const;

export function effectiveSubmissionPolicy(
  query: QueryView,
  global: SubmissionPolicy,
): SubmissionPolicy {
  return query.submission_policy_override ?? global;
}

export function policyWith(
  policy: SubmissionPolicy,
  patch: Partial<SubmissionPolicy>,
): SubmissionPolicy {
  return { ...policy, ...patch };
}

export function validDepth(value: number): boolean {
  return Number.isInteger(value) && value >= 1 && value <= 100;
}

export function modeLabel(mode: SubmissionMode): string {
  if (mode === "SELECTED_ONLY") return "Selected only";
  if (mode === "TOP_N") return "Top N";
  return "Human first + fallback";
}

export function selectedPosition(query: QueryView, machineRank: number): number {
  const index = query.selected_for_submission.indexOf(machineRank);
  return index < 0 ? 0 : index + 1;
}

export function coverageState(
  finalRows: number,
  cutoff: number,
): "covered" | "partial" | "none" {
  if (finalRows >= cutoff) return "covered";
  if (finalRows > 0) return "partial";
  return "none";
}

export function previewStatus(preview: SubmissionPreview): "READY" | "BLOCKED" {
  return preview.ready && preview.final_rows >= 1 && preview.final_rows <= 100
    ? "READY"
    : "BLOCKED";
}
