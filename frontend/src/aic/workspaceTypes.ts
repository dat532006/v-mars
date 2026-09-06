/**
 * Wire types for the Round Workspace API (`/api/aic/workspace*`).
 *
 * These mirror `backend/api/aic_workspace_models.py`. The important thing
 * about them is what they *do not* contain: no client-side notion of a query's
 * state, no client-side list of blockers, no client-side count of anything the
 * Overview shows. All of that arrives already derived, from one function on the
 * server, so the Review screen and the Overview cannot disagree about whether a
 * query is finished — they are rendering the same field.
 */

import type { AicQueryType, AicResultItem, OperatorSlot } from "./types";

/**
 * The eight query states. `LOCKED` is deliberately absent: it is a badge, not a
 * state. A clean KIS that nobody has looked at is still work to do, and making
 * "locked" a state is what used to make it vanish out of the queue.
 */
export type QueryState =
  | "not_searched"
  | "searching"
  | "search_failed"
  | "machine_result"
  | "machine_result_degraded"
  | "needs_review"
  | "reviewed"
  | "ready";

export type QueryBadge =
  | "LOCKED"
  | "HUMAN_TOUCHED"
  | "HUMAN_REVIEW_CONFIRMED"
  | "NON-STANDARD"
  | "DEGRADED";

export interface Blocker {
  /** Machine-readable; the UI groups and links on this, never on the prose. */
  code: string;
  message: string;
}

export interface ArmMeta {
  name: string;
  label: string;
  ok: boolean;
  slots: number;
  elapsed_ms: number;
  vector_lang: string;
  chunking: string;
  error: string;
  warnings: string[];
}

export interface SearchMeta {
  snapshot_id?: string;
  query_vi?: string;
  query_en?: string;
  translation_source?: string;
  k?: number;
  top?: number;
  degraded?: boolean;
  elapsed_ms?: number;
  arms?: ArmMeta[];
  warnings?: string[];
  searched_at?: string;
  profile?: RetrievalProfile;
  profile_used?: {
    arms: string[];
    k: number;
    top: number;
    allow_nmt: boolean;
    trake_prior_weight?: number;
    trake_fusion?: "additive" | "rrf";
    max_slots_per_video?: number | null;
    experimental_search_v2?: boolean;
  };
  /** The ranking came from something other than the round's baseline profile. */
  non_standard?: boolean;
  /** Which server-owned machine ranking initialized `results`. */
  machine_result_source?:
    | "legacy"
    | "search_v2_x3_final_slots"
    | "legacy_search_v2_fallback";
  experimental_search_v2?: boolean;
  search_v2_final_slot_count?: number;
  failed_at?: string;
  /** Set when a mutation reopened a gate and dropped the review confirmation. */
  review_reopened?: string;
  auto_lock_error?: {
    at: string;
    stage: "lock";
    category: string;
    message: string;
  };
  /**
   * The engine's ranking, present only while the query is **unlocked**.
   *
   * Two jobs, both before a lock exists: the machine-only table renders it, and
   * `loadMachineSlots` turns it into review slots at LOCK. Once locked, the
   * slots carry all of it and the server stops sending this — a second copy of
   * every ranking on every response is how 24 queries become megabytes.
   */
  results?: AicResultItem[];
}

export interface LockMeta {
  locked_at: string;
  snapshot_id: string;
  degraded: boolean;
  debug_lock: boolean;
  non_standard: boolean;
  profile: { arms?: string[]; k?: number; top?: number; allow_nmt?: boolean };
  operator: string;
  slots: number;
}

/** The confirmation binds an identity *pair*, never a bare frame number. */
export interface AnswerConfirmation {
  answer: string;
  video_id: string;
  frame_id: number;
  snapshot_id: string;
  confirmed_at: string;
}

export interface QueryView {
  query_id: string;
  query_type: AicQueryType;
  /** Verbatim BTC text. Immutable once saved — the search text is what moves. */
  btc_source_text: string;
  btc_source_sha256: string;
  search_text_vi: string;
  search_text_en: string;
  events: string[];
  events_en?: string[];
  n_events: number | null;
  normalized_query_sha256?: string;
  duplicate_of?: string;
  source_filename: string;
  created_at: string;
  updated_at: string;
  state: QueryState;
  badges: QueryBadge[];
  blockers: Blocker[];
  search_state: QueryState;
  search_error: string;
  search_meta: SearchMeta;
  locked: boolean;
  lock: LockMeta | null;
  slots: OperatorSlot[];
  human_touched: boolean;
  human_review_confirmed: boolean;
  /** When the operator pressed REVIEWED, and who. Empty when they have not. */
  review_confirmed_at: string;
  review_confirmed_by: string;
  answer: string;
  answer_confirmation: AnswerConfirmation | null;
  qa_visual_sha256?: string;
  source_note?: string;
  ambiguity_flag?: boolean;
  interpretation_note?: string;
  qa_status: "ok" | "missing" | "stale" | "n/a";
  qa_message: string;
  trake_problems: string[];
  duplicate_slots: number;
  in_pack: boolean;
  /** Immutable machine ranks in exact operator-controlled submission order. */
  selected_for_submission: number[];
  submission_policy_override: SubmissionPolicy | null;
  submission_selection_explicit: boolean;
  submission_policy_source: "global" | "query_override";
  submission_preview: SubmissionPreview;
}

export interface RetrievalProfile {
  name: string;
  arms: string[];
  k: number;
  top: number;
  allow_nmt: boolean;
  max_slots_per_video?: number | null;
}

export interface RoundPolicy {
  mapped_only?: boolean;
  submission_frame_policy?: SubmissionFramePolicy;
  default_submission_frame_policy?: SubmissionFramePolicy;
  validated_intermediate_kis_qa_available?: boolean;
  intermediate_trake?: boolean;
  intermediate_kis_qa_final_authority?: string;
  experimental_frame_serialization_rule?: string;
  /**
   * BTC's own query-file directory, when the round is configured with one.
   *
   * Set means the export refuses any BTC file that has no answer — correct on
   * submission night, and it also makes a partial pack impossible, which the
   * submission screen has to say before the operator tries.
   */
  btc_query_files?: string;
}

export type SubmissionFramePolicy =
  | "SAFE_MAPPED_ONLY"
  | "VALIDATED_INTERMEDIATE_KIS_QA";

export type SubmissionMode =
  | "SELECTED_ONLY"
  | "TOP_N"
  | "HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL";

export interface SubmissionPolicy {
  mode: SubmissionMode;
  depth: number;
  fill_with_machine_fallback: boolean;
}

export interface SubmissionPreviewRow {
  submission_rank: number;
  machine_rank: number;
  selection_source: "human" | "machine";
  video_id: string;
  frame_id: number | null;
  frame_ids: number[];
  identity: string;
  frame_kind: "MAP_KEYFRAME" | "VIDEO_BACKED_INTERMEDIATE";
  approval_source: string;
}

export interface SubmissionPreviewIssue {
  code: string;
  message: string;
  identity: string;
  affected_ranks: number[];
}

export interface SubmissionPreview extends SubmissionPolicy {
  selected_count: number;
  human_selected_rows: number;
  machine_fallback_rows: number;
  final_rows: number;
  mapped_rows: number;
  intermediate_rows: number;
  final_order: SubmissionPreviewRow[];
  errors: SubmissionPreviewIssue[];
  warnings: SubmissionPreviewIssue[];
  ready: boolean;
}

export interface ConfigSnapshot {
  official_manifest?: string;
  expected_queries?: number;
  official_manifest_sha256_pin?: string;
  round_policy?: RoundPolicy;
  retrieval_profile?: RetrievalProfile;
  captured_at?: string;
}

export interface FreezeRecord {
  frozen_at: string;
  revision: number;
  /** Computed on the server from bytes on disk. The browser never hashes. */
  reviewed_sha256: string;
  ranked_csv: string;
  freeze_json: string;
  queries: string[];
  rows: number;
  note: string;
  /** Frozen without covering the manifest — a rehearsal, never a submission. */
  incomplete?: boolean;
  rehearsal?: boolean;
  unreviewed?: string[];
  selection_sha256?: string;
  per_query_selection_sha256?: Record<string, string>;
  selection_snapshot?: Record<string, unknown>;
}

/** `AicExportResponse` plus how the pack was reached. */
export interface SubmissionRecord {
  package_mode?: "test" | "final";
  packed_at: string;
  reviewed_sha256: string;
  out_dir: string;
  ranked_csv: string;
  zip_path: string;
  zip_sha256: string;
  files: number;
  total_rows: number;
  manifest_queries: number;
  manifest_sha256: string;
  manifest_is_official: boolean;
  expected_queries: number;
  debug_export: boolean;
  from_incomplete_freeze?: boolean;
  missing_queries: string[];
  validator_valid: boolean;
  validator_errors: { row: number; field: string; message: string }[];
  validator_warnings: string[];
  ranked_valid: boolean;
  ranked_errors: { row: number; field: string; message: string }[];
  provenance_valid?: boolean;
  provenance_errors?: string[];
  provenance_counts?: Record<string, number>;
  decoded_frames_count?: number;
  decoded_frames_refused?: [string, number][];
  coverage_ok: boolean;
  /** The only field the operator may act on. */
  upload_ready: boolean;
}

export interface RoundCounts {
  total: number;
  not_searched: number;
  searching: number;
  search_failed: number;
  machine_result: number;
  machine_result_degraded: number;
  needs_review: number;
  reviewed: number;
  ready: number;
  /** All explicit human confirmations, including queries already READY. */
  confirmed_review_count: number;
  /** Has a machine result nobody has reviewed — not the same as "reviewed". */
  locked_unreviewed: number;
  unresolved_collisions: number;
  qa_missing_or_stale: number;
  trake_invalid: number;
  non_standard: number;
  in_pack: number;
}

export interface WorkspaceView {
  schema_version: number;
  workspace_id: string;
  name: string;
  created_at: string;
  updated_at: string;
  revision: number;
  operator: string;
  config_snapshot: ConfigSnapshot;
  manifest_status?: {
    authority_valid: boolean;
    coverage_ok: boolean;
    errors: string[];
    expected_query_count: number;
    actual_imported_query_count: number;
    binding: {
      round_id: string;
      manifest_path: string;
      manifest_sha256: string;
      expected_query_count: number;
    } | null;
  };
  queries: QueryView[];
  counts: RoundCounts;
  freeze: FreezeRecord | null;
  submission: SubmissionRecord | null;
  submission_frame_policy: SubmissionFramePolicy;
  submission_policy: SubmissionPolicy;
  submission_attempts: SubmissionAttemptRecord[];
  round_policy: RoundPolicy;
  /**
   * False when the server could not read its own round policy. Not a warning:
   * it makes decoded approvals unavailable and blocks the official pack, so an
   * unknown policy can never be rendered as a permitted one.
   */
  policy_readable: boolean;
}

export interface SubmissionAttemptRecord {
  attempt: 1 | 2 | 3;
  created_at: string;
  zip_path: string;
  zip_sha256: string;
  workspace_revision: number;
  candidate_digest: string;
  frame_policy: SubmissionFramePolicy;
  per_query_hashes: Record<string, string>;
  attempt_manifest?: string;
  diff_manifest?: string;
  changed_from_attempt_1?: {
    query_id: string;
    query_type: "kis" | "qa";
    rank: number;
    video_id: string;
    from_frame_id: number;
    to_frame_id: number;
  }[];
}

export interface WorkspaceSummary {
  workspace_id: string;
  readable: boolean;
  name: string;
  created_at: string;
  updated_at: string;
  revision: number;
  queries: number;
  error: string;
}

export interface ImportVerdict {
  filename: string;
  ok: boolean;
  code: string;
  message: string;
  query_id: string;
  query_type: string;
  n_events: number;
  preview: string;
  conflict: "" | "exists" | "locked" | "will_replace";
}

export interface ImportResponse {
  committed: boolean;
  verdicts: ImportVerdict[];
  imported: string[];
  replaced: string[];
  rejected: number;
  conflicts: string[];
}

export interface LedgerEntry {
  at: string;
  workspace_id: string;
  kind: string;
  query_id?: string;
  rank?: number | null;
  from?: string;
  to?: string;
  source?: string;
  reason?: string;
  operator?: string;
  [key: string]: unknown;
}

export interface LedgerResponse {
  workspace_id: string;
  entries: LedgerEntry[];
  total: number;
}

export interface OfficialKeyframeItem {
  video_id: string;
  n: number;
  frame_idx: number;
  pts_time: number;
  relative_seconds: number | null;
  shot_id: number | null;
  keyframe_path: string;
  keyframe_url: string;
  keyframe_available: boolean;
  official_mapped: true;
  inspect_only: false;
  provenance: "official_corpus_keyframe";
}

export interface TemporalNeighborsResponse {
  source: "official_corpus_keyframes";
  corpus_dir: string;
  video_id: string;
  radius_seconds: number;
  center: OfficialKeyframeItem;
  items: OfficialKeyframeItem[];
}

export interface KeyframeBrowserResponse {
  authorized_root: string;
  root_present: boolean;
  arbitrary_filesystem_access: false;
  corpus_dir: string;
  video_id: string;
  video_query: string;
  page: number;
  page_size: number;
  total: number;
  items: OfficialKeyframeItem[];
}
