/**
 * The rules that decide whether the list on screen may become a submission.
 *
 * Pulled out of `AicOperatorApp` because this is the part that must not be
 * wrong: every bug this file exists to prevent — exporting q104's ranking as
 * q105, exporting q102 with q101's Q&A answer, ticking a coverage gate with no
 * manifest to measure against — produced a *valid-looking* submission for the
 * wrong query. A pure function can be tested without a DOM
 * (`__tests__/exportGate.test.ts`); the same logic inside a component could
 * only be tested by rendering one, which would mean a test stack this project
 * does not have.
 */

import type { RankingOwner } from "./rankingStorage";
import type { AicQueryType } from "./types";

export interface ExportGateInput {
  /** Slots that are not excluded — what would actually be written. */
  exportableCount: number;
  /** The search that produced the list, or null if it came from nowhere. */
  owner: RankingOwner | null;
  /** The list belongs to a different query id/type than the form shows. */
  stale: boolean;
  /** The query text/arms/k changed after the search that built the list. */
  searchDrift: boolean;
  formQueryId: string;
  formQueryType: AicQueryType;
  /** The Q&A answer stored under the **owner's** query id, not the live box. */
  ownerAnswer: string;
  requireComplete: boolean;
  manifestPath: string;
}

/**
 * Coverage is measured against the manifest, so demanding complete coverage
 * without one is a promise nothing can keep. The server returns 422 for this;
 * the UI says it first so the operator does not learn it from a failed export.
 */
export function manifestBlockedReason(requireComplete: boolean, manifestPath: string): string {
  return requireComplete && !manifestPath.trim()
    ? "coverage needs a manifest — give a manifest path, or untick “require complete coverage”"
    : "";
}

/** Why export is refused right now. Empty string means it is allowed. */
export function exportBlockedReason(input: ExportGateInput): string {
  if (input.exportableCount === 0) return "nothing to export — run Search first";
  if (input.owner === null) return "this list has no search identity — run Search again";
  if (input.stale) {
    return (
      `the reviewed list belongs to ${input.owner.queryId} (${input.owner.queryType}); ` +
      `the form says ${input.formQueryId} (${input.formQueryType}) — ` +
      `run Search for ${input.formQueryId} first`
    );
  }
  if (input.searchDrift) return "the query changed after this search — run Search again";
  if (input.owner.queryType === "qa" && !input.ownerAnswer.trim()) {
    return "Q&A needs a non-empty answer — an empty answer scores 0";
  }
  return manifestBlockedReason(input.requireComplete, input.manifestPath);
}

/**
 * The English text that should be sent with this search.
 *
 * `autoEnFor` is the Vietnamese the box's English was machine-translated from,
 * or null when a human typed it. When the Vietnamese has moved on, the English
 * is dropped rather than sent: two of the three arms search on the English
 * vector, so keeping it means answering the new query with the old query's
 * meaning — and the server then caches that pair as if a human had asserted it.
 */
export function englishToSend(
  queryEn: string,
  autoEnFor: string | null,
  queryVi: string,
): string {
  return isStaleAutoEnglish(autoEnFor, queryVi) ? "" : queryEn;
}

/** The English in the box was translated from a Vietnamese text that has changed. */
export function isStaleAutoEnglish(autoEnFor: string | null, queryVi: string): boolean {
  return autoEnFor !== null && autoEnFor !== queryVi.trim();
}
