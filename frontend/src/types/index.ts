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
    ocr_matches?: unknown[];
    asr_matches?: unknown[];
    objects?: unknown[];
    caption?: string | null;
  };
}

export interface SearchResponse {
  success: boolean;
  data: {
    query_plan?: {
      query_en?: string;
      query_type?: string;
      ocr_keywords?: string[];
      objects?: string[];
    };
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
