/* eslint-disable react-hooks/set-state-in-effect */
import { useState, useEffect, useRef } from "react";
import type { ResolvedVideoSource, VideoPreviewApiResponse } from "../types";
import { getMockVideoPreview } from "../mocks/w3MockData";

interface UseVideoPreviewResult {
  videoSource: ResolvedVideoSource | null;
  loading: boolean;
  error: string | null;
  sourceWarning: string | null;
}

const normalizeError = (err: unknown): string => {
  if (err instanceof Error) return err.message;
  return String(err);
};

export function useVideoPreview(
  videoId: string | null,
  timestamp: number | null,
): UseVideoPreviewResult {
  const [videoSource, setVideoSource] = useState<ResolvedVideoSource | null>(
    null,
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sourceWarning, setSourceWarning] = useState<string | null>(null);

  const activeRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!videoId || timestamp === null) {
      setVideoSource(null);
      setLoading(false);
      setError(null);
      setSourceWarning(null);
      return;
    }

    const controller = new AbortController();
    activeRef.current?.abort();
    activeRef.current = controller;

    setVideoSource(null);
    setLoading(true);
    setError(null);
    setSourceWarning(null);

    const isMock = import.meta.env.VITE_USE_MOCK === "true";
    const mockUrl = import.meta.env.VITE_MOCK_VIDEO_URL;
    const template = import.meta.env.VITE_VIDEO_URL_TEMPLATE;

    const resolveFallback = () => {
      if (template && template.includes("{video_id}")) {
        const url = template.replace("{video_id}", encodeURIComponent(videoId));
        setVideoSource({
          video_url: url,
          start: 0,
          end: null,
          source: "configured-static",
        });
      } else {
        setSourceWarning("preview_api_unavailable_and_no_fallback");
      }
    };

    const loadPreview = async (
      vId: string,
      ts: number,
      signal: AbortSignal,
    ) => {
      if (isMock) {
        await new Promise((r) => setTimeout(r, 200));
        const mockResponse = getMockVideoPreview(mockUrl);
        if (mockResponse) {
          return {
            video_url: mockResponse.video_url,
            start: mockResponse.start,
            end: mockResponse.end,
            source: "mock-configured" as const,
          };
        }
        return null;
      }

      const response = await fetch(
        `${import.meta.env.VITE_API_BASE_URL || ""}/api/video/${encodeURIComponent(vId)}/preview?t=${ts}&range=10`,
        { signal },
      );

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = (await response.json()) as VideoPreviewApiResponse;
      if (!data.success || !data.data?.video_url) {
        throw new Error(
          data.message || "API success=false or missing video_url",
        );
      }

      return {
        video_url: data.data.video_url,
        start: data.data.start,
        end: data.data.end,
        source: "api" as const,
      };
    };

    loadPreview(videoId, timestamp, controller.signal)
      .then((resolved) => {
        if (activeRef.current !== controller || controller.signal.aborted)
          return;
        if (resolved) {
          setVideoSource(resolved);
        } else {
          resolveFallback();
        }
      })
      .catch((err) => {
        if (controller.signal.aborted || activeRef.current !== controller)
          return;
        console.error("API Video Preview error:", normalizeError(err));
        resolveFallback();
      })
      .finally(() => {
        if (activeRef.current === controller) {
          setLoading(false);
          activeRef.current = null;
        }
      });

    return () => controller.abort();
  }, [videoId, timestamp]);

  return { videoSource, loading, error, sourceWarning };
}
