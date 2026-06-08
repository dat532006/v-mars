import type { SearchResult, SearchResponse } from "../types";

export const MOCK_OCR_RESULTS: SearchResult[] = [
  {
    frame_id: "video_001_f0032",
    video_id: "video_001",
    timestamp: 32.5,
    score: 0.87,
    rank: 1,
    thumbnail_url: "/thumbnails/video_001/thumb_0032.jpg",
    evidence: {
      ocr_matches: [
        {
          text: "UBND PHƯỜNG 5",
          normalized: "ubnd phuong 5",
          bbox: [10, 20, 100, 40],
          confidence: 0.92,
          matched_terms: ["UBND"],
        },
      ],
    },
  },
  {
    frame_id: "video_002_f0015",
    video_id: "video_002",
    timestamp: 15.0,
    score: 0.75,
    rank: 2,
    thumbnail_url: "/thumbnails/video_002/thumb_0015.jpg",
    evidence: { ocr_matches: [] },
  },
  {
    frame_id: "video_003_f0088",
    video_id: "video_003",
    timestamp: 88.0,
    score: 0.68,
    rank: 3,
    thumbnail_url: "/thumbnails/video_003/thumb_0088.jpg",
    evidence: undefined,
  },
  {
    frame_id: "video_004_f0120",
    video_id: "video_004",
    timestamp: 120.2,
    score: 0.65,
    rank: 4,
    thumbnail_url: "/thumbnails/video_004/thumb_0120.jpg",
    evidence: {
      ocr_matches: [
        {
          text: "Cửa hàng xe máy Hùng Vương",
          normalized: "cua hang xe may hung vuong",
          bbox: [50, 150, 200, 50],
          confidence: 0.85,
          matched_terms: ["xe máy"],
        },
      ],
    },
  },
  {
    frame_id: "video_005_f0001",
    video_id: "video_005",
    timestamp: 1.5,
    score: 0.58,
    rank: 5,
    thumbnail_url: "/thumbnails/video_005/thumb_0001.jpg",
    evidence: {
      ocr_matches: [
        {
          text: "Học sinh mặc áo trắng đi học",
          normalized: "hoc sinh mac ao trang di hoc",
          bbox: [100, 120, 180, 40],
          confidence: 0.78,
          matched_terms: ["áo trắng"],
        },
      ],
    },
  },
  {
    frame_id: "video_006_f0045",
    video_id: "video_006",
    timestamp: 45.3,
    score: 0.5,
    rank: 6,
    thumbnail_url: "/thumbnails/video_006/thumb_0045.jpg",
    evidence: {
      ocr_matches: [
        {
          text: "Cảnh sát giao thông tại ngã tư",
          normalized: "canh sat giao thong tai nga tu",
          bbox: [30, 80, 120, 30],
          confidence: 0.62,
          matched_terms: [],
        },
      ],
    },
  },
];

export const MOCK_OCR_RESPONSE: SearchResponse = {
  success: true,
  data: { results: MOCK_OCR_RESULTS, total: MOCK_OCR_RESULTS.length },
  message: "Mock OCR search",
  meta: { query_time_ms: 42, warnings: [] },
};

// Mock response với OCR warning (api_contract.md §3 line 208) — dùng để test warning branch
export const MOCK_OCR_WARNING_RESPONSE: SearchResponse = {
  success: true,
  data: { results: MOCK_OCR_RESULTS.slice(1, 3), total: 2 },
  message: "Mock OCR with engine warning",
  meta: { query_time_ms: 55, warnings: ["ocr_engine_not_available"] },
};

export const MOCK_VECTOR_RESULTS: SearchResult[] = MOCK_OCR_RESULTS.map(
  (result) => ({
    ...result,
    evidence: undefined,
  }),
);

export const MOCK_VECTOR_RESPONSE: SearchResponse = {
  success: true,
  data: {
    results: MOCK_VECTOR_RESULTS,
    total: MOCK_VECTOR_RESULTS.length,
  },
  message: "Mock vector-only search",
  meta: { query_time_ms: 35, warnings: [] },
};
