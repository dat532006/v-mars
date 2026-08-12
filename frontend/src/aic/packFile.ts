/**
 * Moving a reviewed pack between operators (C2).
 *
 * The pack lives in one browser's `localStorage`. On competition night two or
 * three people review in parallel and exactly one of them is allowed to submit
 * (`Force_Last`: the last upload is the one scored, so a second person pressing
 * upload replaces the first person's work). Until this file existed there was
 * no way to combine their evenings — the reviewer who did not hold the submit
 * seat had no path from their screen to the ZIP.
 *
 * Three rules, all learned from the storage bugs that came before:
 *
 * 1. **Deterministic bytes.** Same queries in, same file out, regardless of the
 *    order they were reviewed in. Two operators can then diff their packs and
 *    see the difference in the *work*, not in the serialisation.
 * 2. **Fail closed on import.** One malformed row rejects the whole file. A
 *    partial import is indistinguishable on screen from a complete one, and the
 *    thing being partially imported is a submission.
 * 3. **Never overwrite silently.** A query already in the receiving pack is
 *    reported as a conflict and left alone unless the operator says otherwise.
 *    Two people reviewing the same query is a fact worth seeing, not a race to
 *    be resolved by import order.
 */

import type { ExportAnswer } from "./api";
import type { ReviewedQuery } from "./reviewedStore";
import type { AicQueryType } from "./types";

/** Written into every file and required on read — this is not "some JSON". */
export const PACK_FILE_KIND = "vmars.aic.operator-pack";
export const PACK_FILE_VERSION = 1;

export interface PackFile {
  kind: string;
  version: number;
  /** ISO timestamp, supplied by the caller so the bytes stay reproducible. */
  exportedAt: string;
  /** Free text: who reviewed this. Shown at import so a pack has a face. */
  operator: string;
  queries: ReviewedQuery[];
}

export type ParseResult =
  | { ok: true; pack: PackFile }
  | { ok: false; error: string };

export interface MergeResult {
  queries: ReviewedQuery[];
  /** Query ids new to the receiving pack. */
  added: string[];
  /** Query ids that existed and were replaced (only with `overwrite`). */
  replaced: string[];
  /** Query ids that existed and were left alone. Nothing was lost. */
  conflicts: string[];
}

function isQueryType(value: unknown): value is AicQueryType {
  return value === "kis" || value === "qa" || value === "trake";
}

function isFrameId(value: unknown): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0;
}

/**
 * Validate one answer row. Stricter than the in-browser store on purpose: this
 * data crossed a machine boundary, so "it came out of our own code" no longer
 * holds. A `frame_id` that is a string here becomes a string in the CSV.
 */
function answerError(answer: unknown, where: string): string {
  if (answer === null || typeof answer !== "object") return `${where}: not an object`;
  const a = answer as Partial<ExportAnswer>;
  if (typeof a.video_id !== "string" || a.video_id.trim() === "") {
    return `${where}: video_id must be a non-empty string`;
  }
  if (!isFrameId(a.frame_id)) return `${where}: frame_id must be an integer >= 0`;
  if (a.frame_ids !== undefined) {
    if (!Array.isArray(a.frame_ids) || a.frame_ids.length === 0) {
      return `${where}: frame_ids must be a non-empty array when present`;
    }
    if (!a.frame_ids.every(isFrameId)) return `${where}: frame_ids must all be integers >= 0`;
  }
  if (typeof a.answer_text !== "string") return `${where}: answer_text must be a string`;
  return "";
}

function queryError(query: unknown, index: number): string {
  const where = `queries[${index}]`;
  if (query === null || typeof query !== "object") return `${where}: not an object`;
  const q = query as Partial<ReviewedQuery>;
  if (typeof q.queryId !== "string" || q.queryId.trim() === "") {
    return `${where}: queryId must be a non-empty string`;
  }
  if (!isQueryType(q.queryType)) return `${where} (${q.queryId}): queryType must be kis|qa|trake`;
  if (typeof q.snapshotId !== "string" || q.snapshotId === "") {
    // The server refuses an export whose snapshot was issued for another query;
    // a pack that dropped it would produce rows that cannot be exported at all.
    return `${where} (${q.queryId}): snapshotId is required`;
  }
  if (typeof q.reviewedAt !== "string" || q.reviewedAt === "") {
    return `${where} (${q.queryId}): reviewedAt is required`;
  }
  if (!Array.isArray(q.answers) || q.answers.length === 0) {
    return `${where} (${q.queryId}): answers must be a non-empty array`;
  }
  for (let i = 0; i < q.answers.length; i += 1) {
    const error = answerError(q.answers[i], `${where} (${q.queryId}).answers[${i}]`);
    if (error) return error;
  }
  return "";
}

/** Rebuild one query with a fixed key order, dropping anything unrecognised. */
function canonicalQuery(query: ReviewedQuery): ReviewedQuery {
  return {
    queryId: query.queryId,
    queryType: query.queryType,
    snapshotId: query.snapshotId,
    reviewedAt: query.reviewedAt,
    answers: query.answers.map((answer) => {
      const row: ExportAnswer = {
        video_id: answer.video_id,
        frame_id: answer.frame_id,
        answer_text: answer.answer_text,
      };
      // Rank order inside a query is the submission order and is never sorted.
      if (answer.frame_ids !== undefined) row.frame_ids = [...answer.frame_ids];
      return row;
    }),
  };
}

/**
 * Serialise a pack to the bytes that get shared.
 *
 * `exportedAt` is a parameter rather than `new Date()` so the output is a pure
 * function of its input — otherwise "deterministic" would be untestable and
 * two exports of identical work would never compare equal.
 */
export function buildPack(
  queries: ReviewedQuery[],
  options: { exportedAt: string; operator?: string },
): string {
  const file: PackFile = {
    kind: PACK_FILE_KIND,
    version: PACK_FILE_VERSION,
    exportedAt: options.exportedAt,
    operator: options.operator ?? "",
    // Sorted by query id, like the manifest: review order is an accident of the
    // evening and must not change the bytes.
    queries: [...queries]
      .sort((a, b) => a.queryId.localeCompare(b.queryId, "en"))
      .map(canonicalQuery),
  };
  return `${JSON.stringify(file, null, 2)}\n`;
}

/** Parse and fully validate a shared pack. One bad row rejects the file. */
export function parsePack(text: string): ParseResult {
  let parsed: unknown;
  try {
    parsed = JSON.parse(text);
  } catch (err) {
    return { ok: false, error: `not valid JSON: ${(err as Error).message}` };
  }
  if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
    return { ok: false, error: "top level must be a JSON object" };
  }
  const file = parsed as Partial<PackFile>;
  if (file.kind !== PACK_FILE_KIND) {
    return {
      ok: false,
      error: `not an operator pack (kind=${JSON.stringify(file.kind ?? null)}, expected ${PACK_FILE_KIND})`,
    };
  }
  if (file.version !== PACK_FILE_VERSION) {
    return {
      ok: false,
      error: `pack version ${String(file.version)} cannot be read by this build (expected ${PACK_FILE_VERSION})`,
    };
  }
  if (!Array.isArray(file.queries)) return { ok: false, error: "queries must be an array" };
  if (file.queries.length === 0) return { ok: false, error: "pack contains no queries" };

  const seen = new Set<string>();
  for (let i = 0; i < file.queries.length; i += 1) {
    const error = queryError(file.queries[i], i);
    if (error) return { ok: false, error };
    const id = (file.queries[i] as ReviewedQuery).queryId;
    if (seen.has(id)) {
      // Two takes on one query with no way to tell which is current.
      return { ok: false, error: `queries contains ${id} twice` };
    }
    seen.add(id);
  }

  return {
    ok: true,
    pack: {
      kind: PACK_FILE_KIND,
      version: PACK_FILE_VERSION,
      exportedAt: typeof file.exportedAt === "string" ? file.exportedAt : "",
      operator: typeof file.operator === "string" ? file.operator : "",
      queries: (file.queries as ReviewedQuery[]).map(canonicalQuery),
    },
  };
}

/**
 * Fold an imported pack into the one already on this machine.
 *
 * Without `overwrite`, a query that exists on both sides is left as it is and
 * named in `conflicts`. The operator then knows two people reviewed it and can
 * choose — which is the whole point, because the alternative is that whoever
 * imported last wins and nobody finds out.
 */
export function mergePack(
  existing: ReviewedQuery[],
  incoming: ReviewedQuery[],
  options: { overwrite?: boolean } = {},
): MergeResult {
  const overwrite = options.overwrite === true;
  const byId = new Map(existing.map((q) => [q.queryId, q]));
  const added: string[] = [];
  const replaced: string[] = [];
  const conflicts: string[] = [];

  for (const query of incoming) {
    if (!byId.has(query.queryId)) {
      byId.set(query.queryId, canonicalQuery(query));
      added.push(query.queryId);
    } else if (overwrite) {
      byId.set(query.queryId, canonicalQuery(query));
      replaced.push(query.queryId);
    } else {
      conflicts.push(query.queryId);
    }
  }

  return {
    queries: [...byId.values()].sort((a, b) => a.queryId.localeCompare(b.queryId, "en")),
    added,
    replaced,
    conflicts,
  };
}

/** Filename for a shared pack — sortable, and it says which machine made it. */
export function packFilename(exportedAt: string, operator: string): string {
  const stamp = exportedAt.replace(/[:.]/g, "-");
  const who = operator.replace(/[^A-Za-z0-9_-]/g, "").slice(0, 24);
  return `aic-pack_${stamp}${who ? `_${who}` : ""}.json`;
}
