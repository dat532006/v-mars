import type {
  FrameDetailResponse,
  VideoPreviewResponse,
  FrameDetail,
} from "../types";

export type W3MockScenario =
  | "full"
  | "empty"
  | "frame-warning"
  | "frame-error"
  | "preview-unavailable"
  | "edge-of-video";

const createBaseFrame = (): FrameDetail => ({
  frame_id: "video_006_f0006",
  video_id: "video_006",
  timestamp: 10.0,
  frame_url: "/frames/video_006/frame_0006_10.000s.jpg",
  thumbnail_url: "/thumbnails/video_006/thumb_0006.jpg",
  ocr: [],
  asr: [],
  objects: [],
  caption: null,
  neighbors: {
    before: [
      {
        frame_id: "video_006_f0001",
        video_id: "video_006",
        timestamp: 5.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0001.jpg",
      },
      {
        frame_id: "video_006_f0002",
        video_id: "video_006",
        timestamp: 6.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0002.jpg",
      },
      {
        frame_id: "video_006_f0003",
        video_id: "video_006",
        timestamp: 7.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0003.jpg",
      },
      {
        frame_id: "video_006_f0004",
        video_id: "video_006",
        timestamp: 8.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0004.jpg",
      },
      {
        frame_id: "video_006_f0005",
        video_id: "video_006",
        timestamp: 9.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0005.jpg",
        is_shot_boundary_before: true,
      },
    ],
    current: {
      frame_id: "video_006_f0006",
      video_id: "video_006",
      timestamp: 10.0,
      thumbnail_url: "/thumbnails/video_006/thumb_0006.jpg",
      shot_id: "shot_001",
    },
    after: [
      {
        frame_id: "video_006_f0007",
        video_id: "video_006",
        timestamp: 11.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0007.jpg",
      },
      {
        frame_id: "video_006_f0008",
        video_id: "video_006",
        timestamp: 12.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0008.jpg",
      },
      {
        frame_id: "video_006_f0009",
        video_id: "video_006",
        timestamp: 13.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0009.jpg",
      },
      {
        frame_id: "video_006_f0010",
        video_id: "video_006",
        timestamp: 14.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0010.jpg",
        is_shot_boundary_before: true,
      },
      {
        frame_id: "video_006_f0011",
        video_id: "video_006",
        timestamp: 15.0,
        thumbnail_url: "/thumbnails/video_006/thumb_0011.jpg",
      },
    ],
  },
});

const scenarios: Record<W3MockScenario, FrameDetailResponse> = {
  full: {
    success: true,
    data: {
      ...createBaseFrame(),
      ocr: [{ text: "MOCK OCR", confidence: 0.9 }],
      asr: [
        { transcript: "mock asr transcript", start_time: 9.0, end_time: 11.0 },
      ],
      objects: [{ label: "person", confidence: 0.99 }],
    },
    message: "",
    meta: { query_time_ms: 10, warnings: [] },
  },
  empty: {
    success: true,
    data: createBaseFrame(),
    message: "",
    meta: { query_time_ms: 10, warnings: [] },
  },
  "frame-warning": {
    success: true,
    data: { ...createBaseFrame(), ocr: [], asr: [], objects: [] },
    message: "",
    meta: {
      query_time_ms: 10,
      warnings: ["Database connection degraded", "OCR service unavailable"],
    },
  },
  "frame-error": {
    success: false,
    data: null,
    message: "Internal Server Error: Mock simulated failure",
    meta: { query_time_ms: 5, warnings: [] },
  },
  "preview-unavailable": {
    success: true,
    data: createBaseFrame(),
    message: "",
    meta: { query_time_ms: 10, warnings: [] },
  },
  "edge-of-video": {
    success: true,
    data: {
      ...createBaseFrame(),
      neighbors: {
        before: [
          {
            frame_id: "video_006_f0001",
            video_id: "video_006",
            timestamp: 5.0,
            thumbnail_url: "/thumbnails/video_006/thumb_0001.jpg",
          },
        ],
        current: {
          frame_id: "video_006_f0006",
          video_id: "video_006",
          timestamp: 10.0,
          thumbnail_url: "/thumbnails/video_006/thumb_0006.jpg",
          shot_id: "shot_001",
        },
        after: [
          {
            frame_id: "video_006_f0007",
            video_id: "video_006",
            timestamp: 11.0,
            thumbnail_url: "/thumbnails/video_006/thumb_0007.jpg",
          },
          {
            frame_id: "video_006_f0008",
            video_id: "video_006",
            timestamp: 12.0,
            thumbnail_url: "/thumbnails/video_006/thumb_0008.jpg",
          },
          {
            frame_id: "video_006_f0009",
            video_id: "video_006",
            timestamp: 13.0,
            thumbnail_url: "/thumbnails/video_006/thumb_0009.jpg",
          },
          {
            frame_id: "video_006_f0010",
            video_id: "video_006",
            timestamp: 14.0,
            thumbnail_url: "/thumbnails/video_006/thumb_0010.jpg",
            is_shot_boundary_before: true,
          },
          {
            frame_id: "video_006_f0011",
            video_id: "video_006",
            timestamp: 15.0,
            thumbnail_url: "/thumbnails/video_006/thumb_0011.jpg",
          },
        ],
      },
    },
    message: "",
    meta: { query_time_ms: 10, warnings: [] },
  },
};

export function getMockFrameDetail(
  scenario: W3MockScenario,
): FrameDetailResponse {
  return scenarios[scenario];
}

export function getMockVideoPreview(
  configuredUrl?: string,
): VideoPreviewResponse | null {
  if (!configuredUrl) return null;
  return { video_url: configuredUrl, start: 0, end: 39 };
}
