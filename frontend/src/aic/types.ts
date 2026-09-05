/**
 * Wire types for the AIC operator API (`/api/aic/*`).
 *
 * Kept separate from `src/types/index.ts`, which describes the generic W1–W4
 * stack (one selected answer per query, SQLite frame ids). The competition path
 * is a ranked list of 100 slots fused from named arms — a different shape.
 */

import type { ApprovalSource, FrameMeta, MachineFrame } from "./reviewFrame";

/** The official task types. Mirrors `QueryType` in `backend/api/aic_models.py`. */
export type AicQueryType = "kis" | "qa" | "trake";

export interface AicArmStatus {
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

export interface AicOcrProvenance {
  ocr_enabled: boolean;
  ocr_gate_reason: string;
  ocr_gate_config: string;
  ocr_detector_version: string;
  ocr_artifact_sha256: string;
  ocr_schema_version: number | null;
  ocr_artifact_complete: boolean;
  ocr_score_config: string;
}

export interface AicOcrEvidenceOccurrence {
  source_video_id: string;
  source_n: number;
  resolved_frame_idx: number;
  /** 1-based rank in the deterministic OCR lexical result. */
  ocr_rank: number;
  ocr_score: number;
  /** Zero unless this occurrence won max-by-final-frame aggregation. */
  ocr_score_contribution: number;
  ocr_text: string;
  ocr_conf: number | null;
  ocr_n_boxes: number;
  selected_for_candidate_score: boolean;
}

export interface AicOcrEvidence {
  schema_version: 2;
  candidate_video_id: string;
  candidate_frame_idx: number;
  /** Actual pre-OCR visual score used for this candidate. */
  visual_score: number;
  ocr_score: number;
  ocr_score_contribution: number;
  ocr_text: string;
  ocr_conf: number | null;
  ocr_n_boxes: number;
  ocr_provenance_digest: string;
  /** Canonically ordered, one-to-many source evidence. */
  occurrences: AicOcrEvidenceOccurrence[];
}

export interface AicResultItem {
  rank: number;
  video_id: string;
  /** For TRAKE this is the tuple's first moment; `frame_ids` is the answer. */
  frame_id: number;
  /** One frame for KIS/Q&A, `n_events` frames for TRAKE. */
  frame_ids: number[];
  score: number;
  /** Arms that returned this frame, in arm order. */
  arms: string[];
  /** 0-based rank the frame held inside each contributing arm. */
  arm_ranks: Record<string, number>;
  n: number | null;
  pts_time: number | null;
  shot_id: number | null;
  title: string;
  youtube_url: string;
  thumbnail_url: string;
  /** Where the image lives in BTC's archive — shown when it is not on disk. */
  keyframe_path: string;
  /** `/api/aic/keyframe/...` when the JPEG exists, `""` when it does not. */
  keyframe_url: string;
  keyframe_available: boolean;
  /**
   * `aic_center_in_shot`'s proposal for this slot — a frame nearer the middle
   * of the same shot, so a hit is not thrown out for sitting on a cut.
   *
   * Advisory, and offered only inside the round's centring band (rank <=
   * `retrieval_profile.center_max_rank`). It becomes the exported frame only
   * when a human approves it; the CLI's rewrite mode, which decides row by row,
   * is what put 44 duplicate slots into the Round 1 pack.
   */
  center_suggested_frame_id?: number | null;
  center_suggested_n?: number | null;
  center_suggested_pts_time?: number | null;
  center_suggested_keyframe_url?: string;
  center_suggested_keyframe_path?: string;
  /** Present only for the opt-in OCR experiment; absent in production defaults. */
  ocr_evidence?: AicOcrEvidence | null;
}

export interface AicSearchResponse {
  query_id: string;
  query_type: AicQueryType;
  /**
   * Identity of this search run (`backend/aic/snapshot.py`). Carried through
   * review and handed back at export time; the server refuses an export whose
   * snapshot was issued for a different query id or type.
   */
  snapshot_id: string;
  query_vi: string;
  query_en: string;
  translation_source: string;
  k: number;
  top: number;
  degraded: boolean;
  elapsed_ms: number;
  arms: AicArmStatus[];
  results: AicResultItem[];
  warnings: string[];
  /** Present only for the opt-in OCR experiment; absent in production defaults. */
  ocr_provenance?: AicOcrProvenance | null;
}

export interface AicWithinVideoItem extends AicResultItem {
  official_mapped: true;
  /** Stable image identity in the official map: `${video_id}:${n}`. */
  image_identity: string;
  provenance: "official_corpus_keyframe";
}

export interface AicWithinVideoResponse {
  workspace_id: string;
  query_id: string;
  query_type: AicQueryType;
  video_id: string;
  mode: "semantic";
  query_vi: string;
  query_en: string;
  vector_text: string;
  vector_lang: string;
  translation_source: string;
  arm: string;
  corpus_dir: string;
  candidate_count: number;
  elapsed_ms: number;
  results: AicWithinVideoItem[];
  warnings: string[];
}

export interface AicFrameRow {
  video_id: string;
  frame_id: number;
  n: number;
  pts_time: number;
  shot_id: number;
  is_target: boolean;
  keyframe_path: string;
  keyframe_url: string;
  keyframe_available: boolean;
  youtube_url: string;
}

export interface AicFrameContext {
  video_id: string;
  frame_id: number;
  exact_match: boolean;
  corpus_dir: string;
  target: AicFrameRow;
  neighbors: AicFrameRow[];
  media: {
    title: string;
    author: string;
    publish_date: string;
    watch_url: string;
    thumbnail_url: string;
    length: number | null;
    description: string;
  };
  keyframes_dir_present: boolean;
}

/** A human locator snapped to one official mapped keyframe. */
export interface AicMappedPreview extends AicFrameContext {
  requested_timestamp: number | null;
  requested_frame_idx: number | null;
  requested_keyframe_n: number | null;
  snapped_frame_idx: number;
  snapped_keyframe_n: number;
  snap_delta_seconds: number | null;
  official_mapped: true;
}

export interface AicExportResponse {
  out_dir: string;
  ranked_csv: string;
  zip_path: string;
  zip_sha256: string;
  files: number;
  total_rows: number;
  manifest_queries: number;
  /** sha256 of the manifest the verdict was computed against, "" when none. */
  manifest_sha256: string;
  /** The manifest was the official one, at the expected query count (R4-01). */
  manifest_is_official: boolean;
  /** How many queries the official manifest must hold this competition. */
  expected_queries: number;
  debug_export: boolean;
  missing_queries: string[];
  validator_valid: boolean;
  validator_errors: { row: number; field: string; message: string }[];
  validator_warnings: string[];
  /** The stricter internal profile (`validate_aic_ranked_csv`) over the same rows. */
  ranked_valid: boolean;
  ranked_errors: { row: number; field: string; message: string }[];
  /** The pack covers every manifest query — says nothing about *which* manifest. */
  coverage_ok: boolean;
  /** The only field the operator may act on. */
  upload_ready: boolean;
}

/**
 * What `/api/aic/export` currently treats as "official" (R5-02).
 *
 * Before this, `exportGate.ts`'s `OFFICIAL_MANIFEST` was a compiled-in copy of
 * the server's env-driven value. Changing `AIC_OFFICIAL_MANIFEST` on
 * competition day desynced the two silently — the UI kept marking the old
 * path as correct. `GET /api/aic/config` is the one place both sides read.
 */
export interface AicConfig {
  official_manifest: string;
  expected_queries: number;
  /** "" when no content pin is configured (the default). */
  official_manifest_sha256_pin: string;
}

export interface AicStatus {
  arms: {
    name: string;
    label: string;
    corpus_dir: string;
    encoder: string;
    query_source: string;
    query_chunking: string;
    use_objects: boolean;
    corpus_loaded: boolean;
    encoder_loaded: boolean;
    load_error: string;
  }[];
  corpora: Record<
    string,
    {
      rows: number;
      dim: number;
      embed_space: string;
      model_name: string;
      videos: number;
    }
  >;
  objects_loaded: string[];
  media_videos: number;
  translations_cached: number;
  nmt_loaded: boolean;
  verify_hash: boolean;
}

/** One decoded frame of `/api/aic/filmstrip` — a real frame, not a keyframe. */
export interface AicFilmstripFrame {
  /** The submittable original-video frame index. */
  frame_idx: number;
  /** Presentation time the decoder reported for this frame. */
  pts_time: number;
  /** `frame_idx / fps` with BTC's fps — derived, shown next to `pts_time`. */
  nominal_time: number;
  image_url: string;
  is_center: boolean;
  decoder_ordinal: number;
  serialized_frame_id: number;
  provenance: VideoBackedProvenance;
}

export interface VideoBackedProvenance {
  video_id?: string;
  serialized_frame_id?: number;
  decoder_ordinal?: number;
  decoded_pts?: number;
  decoded_pts_time?: number;
  nominal_time?: number;
  source_video?: string;
  video_stable_identity?: string;
  video_size_bytes?: number;
  video_mtime_ns?: number;
  decoder_backend?: string;
  decoder_version?: string;
  pixel_sha256?: string;
  pixel_shape?: number[];
  serialization_rule?: "DECODER_ORDINAL_N";
  numbering_evidence_class?: "VIDEO_BACKED_N_OR_N_PLUS_1";
  decoded_at?: string;
  selected_at?: string;
  selected_by?: string;
  operator_action?: string;
  parent_mapped_anchor?: { video_id: string; frame_id: number; rank: number };
}

/**
 * A window of frames decoded from the source video.
 *
 * `available: false` is the normal answer on a machine without the 77.3 GB
 * video download; `reason` carries the sentence the panel shows, so "the videos
 * are not here" never renders as "nothing matched".
 */
export interface AicFilmstrip {
  video_id: string;
  available: boolean;
  reason: string;
  fps?: number;
  center_frame: number;
  radius_frames?: number;
  stride?: number;
  /** False when the fast seek was refused and the file was read from frame 0. */
  seek_exact?: boolean;
  frames: AicFilmstripFrame[];
}

/** A slot in the operator's working order — the thing that actually gets exported. */
export interface OperatorSlot extends AicResultItem {
  /** Rank the engine gave it, kept so the UI can show what the human changed. */
  originalRank: number;
  removed: boolean;
  /**
   * The frame id came from a human picking a decoded frame, not from the
   * engine's keyframe. Shown in the list and counted in the header, because a
   * reviewed order that looks identical but points at different frames is
   * exactly the state worth being able to see.
   */
  pickedFrame?: boolean;
  /**
   * Which frames of this row the operator actually decoded and picked.
   *
   * Per frame, not per row. `pickedFrame` alone used to travel to the server as
   * one boolean covering a whole TRAKE tuple, so picking moment 2 of 4 granted
   * decoded provenance to the three moments nobody had looked at (F-PROV-002).
   */
  pickedFrameIds?: number[];
  /** Server-authored after save; client hints are discarded and rebuilt. */
  videoBackedProvenance?: VideoBackedProvenance;
  /**
   * What retrieval said, frozen at pin time and never written again.
   *
   * Present only on a slot that came from a pinned CLI ranking; `undefined` on
   * the ordinary search path, which is what keeps that path unchanged. See
   * `reviewFrame.ts` for the three-value model these five fields make up.
   */
  machine?: MachineFrame;
  /** `aic_center_in_shot`'s proposal. Advisory: never the exported frame. */
  centerSuggestedFrameId?: number | null;
  /**
   * The keyframe record for that proposal, looked up when the report was
   * loaded.
   *
   * Kept on the slot rather than fetched at approval time so that approving is
   * synchronous: an async lookup that lands after the operator has clicked
   * something else would apply to a list that has moved on. It also survives a
   * reload, which a lookup cache would not.
   */
  centerSuggestedMeta?: FrameMeta | null;
  /** The frame a person chose. `null` until they do. */
  approvedFrameId?: number | null;
  /** Video paired with an official mapped human approval. */
  approvedVideoId?: string | null;
  /** Which kind of human decision produced `approvedFrameId`. */
  approvalSource?: ApprovalSource | null;
  /** `G001…` when this row shares an identity with another rank of this query. */
  collisionGroupId?: string | null;
}
