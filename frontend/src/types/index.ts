export type BBoxXYWH = [
  number | null,
  number | null,
  number | null,
  number | null,
];

export interface OcrMatch {
  text: string | null;
  normalized?: string | null;
  bbox?: BBoxXYWH;
  confidence?: number | null;
  language?: string | null;
  matched_terms?: string[];
}

export interface SearchQueryPlan {
  query_vi?: string;
  query_en?: string | null;
  query_variants_en?: string[];
  vector_query?: string;
  query_type?: string;
  ocr_keywords?: string[];
  objects?: string[];
  scope_id?: string;
}

export interface SearchFilters {
  use_openclip?: boolean;
  use_siglip?: boolean;
  use_ocr?: boolean;
  use_asr?: boolean;
  use_objects?: boolean;
  use_caption?: boolean;
  use_rerank?: boolean;
  fusion_method?: "auto" | "rrf" | "weighted";
  rerank_mode?: "frame" | "clip";
  scope_id?: string | null;
  video_ids?: string[];
  time_range?: { start: number | null; end: number | null };
  objects?: Array<Record<string, unknown>>;
  colors?: string[];
  top_k?: number;
}

export interface SearchRequest {
  query: string;
  query_vi?: string | null;
  query_en?: string | null;
  query_variants_en?: string[];
  ocr_keywords?: string[];
  top_k?: number;
  filters?: SearchFilters;
  mode?: string;
}

export interface SearchResult {
  frame_id: string;
  video_id: string;
  timestamp: number;
  score: number;
  rank: number;
  thumbnail_url: string;
  frame_url?: string;
  channel_scores?: Record<string, number | null>;
  evidence?: {
    ocr_matches?: OcrMatch[];
    asr_matches?: unknown[];
    objects?: SearchObjectEvidence[];
    caption?: string | null;
  };
}

export interface SearchResponse {
  success: boolean;
  data: {
    query_plan?: SearchQueryPlan;
    results: SearchResult[];
    total: number;
  };
  message: string;
  meta: {
    query_time_ms: number;
    models_used?: string[];
    warnings?: string[];
    request_id?: string;
  };
}

export interface SimilarSearchResponse {
  anchor_frame_id: string;
  results: SearchResult[];
}

export type QueryType = "kis" | "qa" | "temporal" | "unknown";
export type QueryStatus =
  | "todo"
  | "searching"
  | "selected"
  | "validated"
  | "exported"
  | "submitted";

export interface SelectedAnswer {
  type: QueryType;
  video_id?: string;
  frame_id?: string;
  timestamp?: number;
  start_time?: number;
  end_time?: number;
  answer_text?: string;
  evidence_frame_id?: string;
}

export interface SubmitRequest {
  batch_id: string;
  query_id: string;
  query_type: QueryType;
  query_text: string;
  dataset_scope: string;
  frame_id: string;
  video_id: string;
  timestamp: number;
  answer_text?: string | null;
  /** For qa queries: the frame_id that contains the text/visual evidence */
  evidence_frame_id?: string | null;
  method: "manual" | "agent";
  confidence?: number | null;
  adapter?: string;
  config_version?: string;
  index_version?: string;
}

export interface SubmitResponse {
  submission_id: number;
  export_status: string;
  submitted_frame: string;
}

export interface SubmissionRecord {
  id: number;
  frame_id: string;
  video_id: string;
  timestamp: number;
  query_id: string;
  batch_id: string;
  created_at: string;
}

export interface QueryItem {
  query_id: string;
  query_text: string;
  query_type: QueryType;
  status: QueryStatus;
  scope_id?: string;
  owner?: string | null;
  selected_answer?: SelectedAnswer | null;
  confidence?: number | null;
  notes?: string;
}

export interface QueryBatch {
  batch_id: string;
  scope_id?: string;
  total: number;
  status_counts: Record<string, number>;
  queries: QueryItem[];
}

export interface ExportRequest {
  batch_id: string;
  adapter: "generic_csv";
  output_path: string;
  include_confidence?: boolean;
}

export interface ValidateResponse {
  valid: boolean;
  errors: Array<{ row: number; field: string; message: string }>;
  warnings: string[];
}

export interface AsrSegment {
  transcript: string;
  normalized?: string | null;
  start_time: number;
  end_time: number;
  confidence?: number | null;
  language?: string | null;
}

export interface ObjectInstance {
  label: string;
  bbox?: BBoxXYWH;
  confidence?: number | null;
  color_primary?: string | null;
  area_ratio?: number | null;
  position?: string | null;
}

export interface SearchObjectEvidence {
  label: string;
  count: number;
}

export interface VideoPreviewResponse {
  video_url: string;
  start: number;
  end: number;
}

export interface ApiMeta {
  query_time_ms: number;
  request_id?: string;
  models_used?: string[];
  warnings?: string[];
}

export interface ApiEnvelope<T> {
  success: boolean;
  data: T | null;
  message: string;
  meta: ApiMeta;
}

export interface NeighborFrame {
  frame_id: string;
  video_id: string;
  timestamp: number;
  thumbnail_url: string;
  shot_id?: string | null;
  is_shot_boundary_before?: boolean;
}

export interface TemporalNeighborContext {
  before: NeighborFrame[];
  current: NeighborFrame;
  after: NeighborFrame[];
}

export interface FrameDetail {
  frame_id: string;
  video_id: string;
  timestamp: number;
  frame_url: string;
  thumbnail_url: string;
  ocr: OcrMatch[];
  asr: AsrSegment[];
  objects: ObjectInstance[];
  caption?: string | null;
  neighbors?: TemporalNeighborContext;
}

export type FrameDetailResponse = ApiEnvelope<FrameDetail>;
export type VideoPreviewApiResponse = ApiEnvelope<VideoPreviewResponse>;

export interface ResolvedVideoSource {
  video_url: string;
  start: number;
  end: number | null;
  source: "api" | "configured-static" | "mock-configured";
}
