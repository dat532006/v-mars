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

const MOCK_FRAME_INTERVAL_SECONDS = 1;
// Mock giả định mỗi video có đúng số frame này. Dùng để chặn `after` không
// fabricate frame vượt cuối video → cho phép demo edge-of-video (ít hơn 5 sau).
const MOCK_VIDEO_FRAME_COUNT = 40;

export function getMockFrameDetail(
  scenario: W3MockScenario,
  frameId?: string | null,
): FrameDetailResponse {
  const baseResponse = scenarios[scenario];

  if (!frameId || !baseResponse.data || !baseResponse.success) {
    return baseResponse;
  }

  const match = frameId.match(/^(.+)_f(\d+)$/);
  if (!match) {
    return baseResponse;
  }

  const videoId = match[1];
  const frameNumberStr = match[2];
  const frameNumber = parseInt(frameNumberStr, 10);
  const paddingLen = frameNumberStr.length;

  const formatFrameStr = (n: number) => n.toString().padStart(paddingLen, "0");
  const getTimestamp = (n: number) =>
    (n - 1) * MOCK_FRAME_INTERVAL_SECONDS + 5.0;

  const response: FrameDetailResponse = { ...baseResponse };
  if (response.data) {
    response.data = { ...response.data };
    response.data.frame_id = frameId;
    response.data.video_id = videoId;
    response.data.timestamp = getTimestamp(frameNumber);
    response.data.frame_url = `/frames/${videoId}/frame_${frameNumberStr}_${response.data.timestamp.toFixed(3)}s.jpg`;
    response.data.thumbnail_url = `/thumbnails/${videoId}/thumb_${frameNumberStr}.jpg`;

    if (response.data.neighbors) {
      response.data.neighbors = { ...response.data.neighbors };

      response.data.neighbors.before = [];
      for (let i = 5; i > 0; i--) {
        const neighborNum = frameNumber - i;
        if (neighborNum > 0) {
          response.data.neighbors.before.push({
            frame_id: `${videoId}_f${formatFrameStr(neighborNum)}`,
            video_id: videoId,
            timestamp: getTimestamp(neighborNum),
            thumbnail_url: `/thumbnails/${videoId}/thumb_${formatFrameStr(neighborNum)}.jpg`,
          });
        }
      }

      response.data.neighbors.current = {
        ...response.data.neighbors.current,
        frame_id: frameId,
        video_id: videoId,
        timestamp: getTimestamp(frameNumber),
        thumbnail_url: `/thumbnails/${videoId}/thumb_${frameNumberStr}.jpg`,
      };

      response.data.neighbors.after = [];
      // UI-P2-2: edge-of-video scenario phải giữ after ngắn (< 5 frame)
      // để test edge case cuối video. Dùng effectiveMaxFrame giới hạn.
      const effectiveMaxFrame =
        scenario === "edge-of-video" ? frameNumber + 2 : MOCK_VIDEO_FRAME_COUNT;
      for (let i = 1; i <= 5; i++) {
        const neighborNum = frameNumber + i;
        // Chặn ở cuối video: không tạo frame vượt giới hạn.
        if (neighborNum > effectiveMaxFrame) break;
        response.data.neighbors.after.push({
          frame_id: `${videoId}_f${formatFrameStr(neighborNum)}`,
          video_id: videoId,
          timestamp: getTimestamp(neighborNum),
          thumbnail_url: `/thumbnails/${videoId}/thumb_${formatFrameStr(neighborNum)}.jpg`,
        });
      }
    }
  }

  return response;
}

export function getMockVideoPreview(
  configuredUrl?: string,
): VideoPreviewResponse | null {
  if (!configuredUrl) return null;
  return { video_url: configuredUrl, start: 0, end: 39 };
}
