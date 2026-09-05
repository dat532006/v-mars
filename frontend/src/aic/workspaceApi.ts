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
import {
  workspaceSearchPayload,
  type WorkspaceSearchOptions,
} from "./searchRequest";
import type { OperatorSlot } from "./types";
import type {
  ImportResponse,
  KeyframeBrowserResponse,
  LedgerResponse,
  TemporalNeighborsResponse,
  WorkspaceSummary,
  WorkspaceView,
  SubmissionFramePolicy,
  SubmissionPolicy,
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

export async function setFramePolicy(
  workspaceId: string,
  policy: SubmissionFramePolicy,
  revision: number,
  reason = "",
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/frame-policy`,
    { policy, revision, reason },
  );
  return data;
}

export async function setSubmissionPolicy(
  workspaceId: string,
  policy: SubmissionPolicy,
  revision: number,
  reason = "",
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/submission-policy`,
    { policy, revision, reason },
  );
  return data;
}

export async function setQuerySubmissionPolicy(
  workspaceId: string,
  queryId: string,
  policy: SubmissionPolicy | null,
  revision: number,
  reason = "",
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/submission-policy`,
    { policy, revision, reason },
  );
  return data;
}

export type SubmissionSelectionAction =
  | "add"
  | "remove"
  | "move_up"
  | "move_down"
  | "move_first"
  | "reorder"
  | "restore_machine";

export async function mutateSubmissionSelection(
  workspaceId: string,
  queryId: string,
  args: {
    action: SubmissionSelectionAction;
    originalRank?: number;
    orderedOriginalRanks?: number[];
    reason?: string;
    revision: number;
  },
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/submission-selection`,
    {
      action: args.action,
      original_rank: args.originalRank ?? null,
      ordered_original_ranks: args.orderedOriginalRanks ?? [],
      reason: args.reason ?? "",
      revision: args.revision,
    },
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
  options?: WorkspaceSearchOptions,
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/search`,
    workspaceSearchPayload(options),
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

/** Retry only Machine LOCK against the already persisted search result. */
export async function retryStoredLock(
  workspaceId: string,
  queryId: string,
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/lock`,
    {
      slots: [],
      use_stored_results: true,
      reason: "retry Auto-LOCK without rerunning Search",
    },
  );
  return data;
}

export async function temporalNeighbors(
  videoId: string,
  centerFrameIdx: number,
  radius: 2 | 5 | 15,
): Promise<TemporalNeighborsResponse> {
  const { data } = await aicApi.get<TemporalNeighborsResponse>(
    `${BASE}/temporal-neighbors/${encodeURIComponent(videoId)}`,
    { params: { center_frame_idx: centerFrameIdx, radius } },
  );
  return data;
}

export async function browseKeyframes(args: {
  videoId?: string;
  videoQuery?: string;
  keyframeN?: number | null;
  frameIdx?: number | null;
  ptsFrom?: number | null;
  ptsTo?: number | null;
  page?: number;
  pageSize?: number;
}): Promise<KeyframeBrowserResponse> {
  const { data } = await aicApi.get<KeyframeBrowserResponse>(
    `${BASE}/keyframes`,
    {
      params: {
        video_id: args.videoId ?? "",
        video_query: args.videoQuery ?? "",
        keyframe_n: args.keyframeN ?? undefined,
        frame_idx: args.frameIdx ?? undefined,
        pts_from: args.ptsFrom ?? undefined,
        pts_to: args.ptsTo ?? undefined,
        page: args.page ?? 1,
        page_size: args.pageSize ?? 24,
      },
    },
  );
  return data;
}

export async function importKeyframe(
  workspaceId: string,
  queryId: string,
  args: {
    videoId: string;
    frameIdx: number;
    destinationRank: number;
    revision: number;
  },
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/import-frame`,
    {
      video_id: args.videoId,
      frame_idx: args.frameIdx,
      destination_rank: args.destinationRank,
      revision: args.revision,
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

export interface ReviewNotesArgs { source_note: string; ambiguity_flag: boolean; interpretation_note: string }
export interface ManifestBindingArgs { round_id: string; manifest_path: string; manifest_sha256: string; expected_query_count: number; confirmed: true }

export async function updateReviewNotes(workspaceId: string, queryId: string, notes: ReviewNotesArgs, revision: number): Promise<WorkspaceView> {
  return (await aicApi.put<WorkspaceView>(`${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/review-notes`, { ...notes, revision })).data;
}

export async function bindManifest(workspaceId: string, binding: ManifestBindingArgs, revision: number): Promise<WorkspaceView> {
  return (await aicApi.post<WorkspaceView>(`${BASE}/workspace/${workspaceId}/manifest-binding`, { ...binding, revision })).data;
}

export async function setAnswer(
  workspaceId: string,
  queryId: string,
  args: { answer?: string; confirm?: boolean; reason?: string; revision?: number; expect_visual_sha256?: string },
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/query/${encodeURIComponent(queryId)}/answer`,
    {
      revision: args.revision,
      expect_visual_sha256: args.expect_visual_sha256,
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
    packageMode?: "test" | "final";
    attempt?: 1 | 2 | 3;
  },
): Promise<WorkspaceView> {
  const { data } = await aicApi.post<WorkspaceView>(
    `${BASE}/workspace/${workspaceId}/pack`,
    {
      expect_reviewed_sha256: args.expectReviewedSha256,
      manifest_path: args.manifestPath ?? "",
      require_complete: args.requireComplete ?? true,
      debug_export: args.debugExport ?? false,
      package_mode: args.packageMode,
      attempt: args.attempt,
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
      `Không nhận được phản hồi từ backend tại ${AIC_API_BASE_URL}. ` +
      `Chưa xác định thao tác đã được lưu hay chưa. Mở lại workspace từ ` +
      `“Tất cả workspace” để đọc trạng thái server trước khi thử lại.`
    );
  }
  const message = (err as Error)?.message;
  return message || "request failed";
}

/**
 * True when no response was received; a write may already have reached the server.
 *
 * Worth telling apart from a refusal: a 409 means the server looked and said
 * no, and the screen should show what it said. A dead socket leaves the write
 * outcome uncertain: reload server state before retrying a mutation.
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
