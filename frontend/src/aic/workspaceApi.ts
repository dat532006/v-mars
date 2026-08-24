/**
 * Client for the Round Workspace API.
 *
 * Every mutating call returns the **whole** workspace view rather than a patch.
 * That is deliberate and it is the reason state on this screen cannot drift:
 * a query's state, its blockers and the round's twelve counts are all derived
 * by one function on the server, so re-rendering from a fresh view is the only
 * way the Review screen and the Overview are guaranteed to be describing the
 * same thing. The payload is a few hundred kilobytes over localhost.
 */

import aicApi, { AIC_API_BASE_URL } from "./api";
import type { OperatorSlot } from "./types";
import type {
  ImportResponse,
  LedgerResponse,
  WorkspaceSummary,
  WorkspaceView,
} from "./workspaceTypes";

const BASE = "/api/aic";

export async function listWorkspaces(): Promise<WorkspaceSummary[]> {
  const { data } = await aicApi.get<WorkspaceSummary[]>(`${BASE}/workspaces`);
  return data;
}

export async function createWorkspace(
  name: string,
  operator: string,
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(`${BASE}/workspaces`, {
    name,
    operator,
  });
  return data;
}

export async function getWorkspace(
  workspaceId: string,
): Promise<WorkspaceView> {
  const { data } = await aicApi.get<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}`,
  );
  return data;
}

export interface CreateQueryArgs {
  queryId: string;
  queryType: "kis" | "qa" | "trake";
  btcSourceText: string;
  searchTextVi: string;
  searchTextEn?: string;
  events?: string[];
  eventsEn?: string[];
  /** Never "replace" unless the operator said so in as many words. */
  onConflict?: "reject" | "replace";
}

export async function createQuery(
  workspaceId: string,
  args: CreateQueryArgs,
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query`,
    {
      query_id: args.queryId,
      query_type: args.queryType,
      btc_source_text: args.btcSourceText,
      search_text_vi: args.searchTextVi,
      search_text_en: args.searchTextEn ?? "",
      events: args.events ?? [],
      events_en: args.eventsEn ?? [],
      on_conflict: args.onConflict ?? "reject",
    },
  );
  return data;
}

/**
 * What a locked query may **not** change is enforced on the server; what may
 * change is only ever the search text and the TRAKE event list. `btc_source_text`
 * is deliberately absent: BTC's words are what the round is graded against, so
 * they are recorded once and never edited.
 */
export interface UpdateQueryArgs {
  searchTextVi?: string;
  searchTextEn?: string;
  events?: string[];
  eventsEn?: string[];
}

export async function updateQuery(
  workspaceId: string,
  queryId: string,
  patch: UpdateQueryArgs,
): Promise<WorkspaceView> {
  const { data } = await aicApi.patch<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}`,
    {
      search_text_vi: patch.searchTextVi,
      search_text_en: patch.searchTextEn,
      events: patch.events,
      events_en: patch.eventsEn,
    },
  );
  return data;
}

export async function copyDuplicateReview(
  workspaceId: string,
  queryId: string,
  sourceQueryId: string,
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/copy-review/${encodeURIComponent(sourceQueryId)}`,
  );
  return data;
}

export async function deleteQuery(
  workspaceId: string,
  queryId: string,
): Promise<WorkspaceView> {
  const { data } = await aicApi.delete<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}`,
  );
  return data;
}

export interface ImportFilePayload {
  filename: string;
  content: string;
}

export async function importQueries(
  workspaceId: string,
  files: ImportFilePayload[],
  options: { commit: boolean; replace?: string[] },
): Promise<ImportResponse> {
  const { data } = await aicApi.post<ImportResponse>(
    `${BASE}/workspace/${workspaceId}/import`,
    { files, commit: options.commit, replace: options.replace ?? [] },
  );
  return data;
}

/**
 * Run the round's retrieval profile for one query.
 *
 * The server runs it, so there is no second retrieval path for an imported
 * query versus a pasted one — both arrive here. `advanced` is the only way to
 * depart from the profile and it marks the ranking NON-STANDARD for good.
 */
export async function searchQuery(
  workspaceId: string,
  queryId: string,
  advanced?: {
    arms?: string[];
    k?: number;
    top?: number;
    allowNmt?: boolean;
    trakePriorWeight?: number;
    trakeFusion?: "additive" | "rrf";
    maxSlotsPerVideo?: number | null;
  },
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/search`,
    advanced
      ? {
          advanced: true,
          arms: advanced.arms ?? [],
          k: advanced.k ?? null,
          top: advanced.top ?? null,
          allow_nmt: advanced.allowNmt ?? false,
          trake_prior_weight: advanced.trakePriorWeight ?? 0,
          trake_fusion: advanced.trakeFusion ?? "additive",
          max_slots_per_video: advanced.maxSlotsPerVideo ?? null,
        }
      : { advanced: false },
  );
  return data;
}

/**
 * Machine LOCK: freeze the engine's answer into review slots.
 *
 * `slots` must be exactly what `loadMachineSlots(results)` produced. The server
 * checks each `machine` record against the results it stored at search time and
 * refuses the whole lock on any difference — so this is the seam
 * `loadMachineSlots` was kept for, wired without the server having to take the
 * browser's word for anything.
 */
export async function lockQuery(
  workspaceId: string,
  queryId: string,
  slots: OperatorSlot[],
  options?: { debugLock?: boolean; reason?: string },
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/lock`,
    {
      slots,
      debug_lock: options?.debugLock ?? false,
      reason: options?.reason ?? "",
    },
  );
  return data;
}

export async function discardLock(
  workspaceId: string,
  queryId: string,
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/discard-lock`,
    {},
  );
  return data;
}

export type ReviewKind =
  | "approval"
  | "group"
  | "rank"
  | "exclude"
  | "trake_event"
  | "suggestion"
  | "manual_injection"
  | "within_video_search"
  | "reset";

export interface ReviewSaveArgs {
  slots: OperatorSlot[];
  kind: ReviewKind;
  rank?: number | null;
  from?: string;
  to?: string;
  source?: string;
  reason?: string;
  /** The revision the client last read; a stale one is refused, not merged. */
  revision?: number;
}

export async function saveReview(
  workspaceId: string,
  queryId: string,
  args: ReviewSaveArgs,
): Promise<WorkspaceView> {
  const { data } = await aicApi.put<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/review`,
    {
      slots: args.slots,
      kind: args.kind,
      rank: args.rank ?? null,
      from_value: args.from ?? "",
      to_value: args.to ?? "",
      source: args.source ?? "",
      reason: args.reason ?? "",
      revision: args.revision ?? null,
    },
  );
  return data;
}

export async function confirmReview(
  workspaceId: string,
  queryId: string,
  confirmed: boolean,
  operator = "",
  reason = "",
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/confirm-review`,
    { confirmed, operator, reason },
  );
  return data;
}

export async function setAnswer(
  workspaceId: string,
  queryId: string,
  args: { answer?: string; confirm?: boolean; reason?: string },
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/answer`,
    {
      answer: args.answer ?? null,
      confirm: args.confirm ?? false,
      reason: args.reason ?? "",
    },
  );
  return data;
}

/**
 * Put one query into the pack, or take it out.
 *
 * `allowUnreviewed` is the rehearsal path: a locked query goes in without a
 * REVIEWED mark. The server still checks every other gate, and the freeze it
 * lands in is stamped so the pack can never come back `upload_ready` — which
 * is what makes it safe to offer at all.
 */
export async function setPack(
  workspaceId: string,
  queryId: string,
  inPack: boolean,
  reason = "",
  allowUnreviewed = false,
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/pack`,
    { in_pack: inPack, reason, allow_unreviewed: allowUnreviewed },
  );
  return data;
}

export async function getLedger(
  workspaceId: string,
  limit = 500,
): Promise<LedgerResponse> {
  const { data } = await aicApi.get<LedgerResponse>(
    `${BASE}/workspace/${workspaceId}/ledger`,
    { params: { limit } },
  );
  return data;
}

export async function freezeWorkspace(
  workspaceId: string,
  note = "",
  allowIncomplete = false,
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/freeze`,
    { note, allow_incomplete: allowIncomplete },
  );
  return data;
}

/**
 * Build the official ZIP from a freeze that already exists.
 *
 * `expectReviewedSha256` is the CLI's `--expect-ranked-sha256` promise: the
 * server refuses if the rows on disk are not the rows that were frozen, or if
 * the round moved since. Nothing here computes a hash — the value came from
 * the freeze response and goes straight back.
 */
export async function packWorkspace(
  workspaceId: string,
  args: {
    expectReviewedSha256: string;
    manifestPath?: string;
    requireComplete?: boolean;
    debugExport?: boolean;
  },
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/pack`,
    {
      expect_reviewed_sha256: args.expectReviewedSha256,
      manifest_path: args.manifestPath ?? "",
      require_complete: args.requireComplete ?? true,
      debug_export: args.debugExport ?? false,
    },
  );
  return data;
}

/** The message an axios failure is actually carrying, or a readable fallback. */
export function apiErrorMessage(err: unknown): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } })
    ?.response?.data?.detail;
  if (typeof detail === "string" && detail) return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    // FastAPI validation errors arrive as a list of {loc, msg, type}.
    const first = detail[0] as { msg?: string; loc?: unknown[] };
    if (first?.msg)
      return `${(first.loc ?? []).slice(1).join(".")}: ${first.msg}`;
  }
  if (isOffline(err)) {
    return (
      `không gọi được backend tại ${AIC_API_BASE_URL} — thao tác vừa rồi ` +
      `KHÔNG được lưu. Round Workspace trên đĩa vẫn nguyên vẹn; bật lại backend ` +
      `rồi thử lại.`
    );
  }
  const message = (err as Error)?.message;
  return message || "request failed";
}

/**
 * True when the request never reached the server.
 *
 * Worth telling apart from a refusal: a 409 means the server looked and said
 * no, and the screen should show what it said. A dead socket means nobody
 * looked, the operator's last action did not happen, and the console must stop
 * pretending otherwise — the raw "Network Error" axios puts in `message` says
 * neither.
 */
export function isOffline(err: unknown): boolean {
  const e = err as { response?: unknown; code?: string; message?: string };
  if (e?.response) return false;
  return (
    e?.code === "ERR_NETWORK" ||
    e?.code === "ECONNABORTED" ||
    /network error|failed to fetch/i.test(e?.message ?? "")
  );
}
