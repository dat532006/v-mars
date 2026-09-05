import type { QueryView } from "./workspaceTypes";

/** The QA review picture must be the first canonical submission row. */
export function qaReviewFrame(query: QueryView) {
  const first = query.submission_preview?.final_order?.[0];
  if (!first) return undefined;
  return query.slots.find((slot) => slot.originalRank === first.machine_rank);
}
