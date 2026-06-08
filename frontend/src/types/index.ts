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
