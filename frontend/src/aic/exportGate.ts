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
  /** "I know this is not the official manifest" — forces a not-upload-ready pack. */
  debugExport: boolean;
  /**
   * The manifest the server is currently gating on, from `GET /api/aic/config`
   * (R5-02). Defaults to `OFFICIAL_MANIFEST` — the shipped value — when the
   * caller hasn't fetched it yet or the fetch failed, so this stays optional
   * for every existing call site and test.
   */
  officialManifest?: string;
  /**
   * Why the collision state blocks this list, from
   * `collision.collisionBlockedReason` — empty when nothing collides.
   *
   * Passed in rather than recomputed here so that the rule and its wording live
   * in one file and this one keeps deciding only *order*: a duplicate slot is a
   * property of the list, so it is reported before anything about answers or
   * manifests, which are properties of the submission around it.
   *
   * Optional, and empty by default, so the ordinary unpinned review path is
   * unaffected — no ranking that came from `/search` can collide.
   */
  collisionBlocked?: string;
}

/**
 * The manifest the competition is scored against **by default**
 * (`AIC_OFFICIAL_MANIFEST` unset). The server is the source of truth — see
 * `GET /api/aic/config` and `AicConfig` in `types.ts` — because it can also
 * count the queries inside the file, which the browser cannot, and because an
 * operator can repoint the server at a different manifest without a frontend
 * rebuild (R5-02: before this the app had no way to learn that happened). This
 * constant is the fallback shown before that fetch resolves, or if it fails.
 */
export const OFFICIAL_MANIFEST = "data/eval/query_manifest_btc.jsonl";

/** `./data/x.jsonl`, `data\\x.jsonl` and `data/x.jsonl` are the same path here. */
export function normalisePath(path: string): string {
  return path.trim().replace(/\\/g, "/").replace(/^\.\//, "");
}

/**
 * Why the manifest box blocks export.
 *
 * Two different failures, both ending in a promise nothing keeps:
 *
 * - Demanding complete coverage with no manifest — nothing to measure against.
 * - Measuring against a manifest that is not the official one. This is the
 *   R4-01 hole: coverage was computed against whatever path the box held, so a
 *   one-query pack checked against a one-query debug manifest was fully covered
 *   and came back upload-ready. `debugExport` is the way to say that is
 *   deliberate; it makes the pack permanently not-upload-ready.
 */
export function manifestBlockedReason(
  requireComplete: boolean,
  manifestPath: string,
  debugExport = false,
  officialManifest: string = OFFICIAL_MANIFEST,
): string {
  const path = normalisePath(manifestPath);
  const official = normalisePath(officialManifest);
  if (requireComplete && !path) {
    return "coverage needs a manifest — give a manifest path, or untick “require complete coverage”";
  }
  if (!debugExport && path !== official) {
    return (
      `coverage must be measured against ${official}` +
      `${path ? ` — this is ${path}` : " — the manifest box is empty"}. ` +
      `A smaller manifest is covered by a smaller pack, which is how a one-query ` +
      `export passes a coverage gate. Point at the official manifest, or tick ` +
      `“debug export” (never upload-ready).`
    );
  }
  return "";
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
  if (input.collisionBlocked) return input.collisionBlocked;
  if (input.owner.queryType === "qa" && !input.ownerAnswer.trim()) {
    return "Q&A needs a non-empty answer — an empty answer scores 0";
  }
  return manifestBlockedReason(
    input.requireComplete,
    input.manifestPath,
    input.debugExport,
    input.officialManifest ?? OFFICIAL_MANIFEST,
  );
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
