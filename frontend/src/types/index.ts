export type BBoxXYWH = [
  number | null,
  number | null,
  number | null,
  number | null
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
    objects?: unknown[];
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
