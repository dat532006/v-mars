/* eslint-disable react-hooks/set-state-in-effect */
import { useState, useEffect, useRef } from "react";
import type { FrameDetail } from "../types";
import { getMockFrameDetail } from "../mocks/w3MockData";
import type { W3MockScenario } from "../mocks/w3MockData";

interface UseFrameDetailResult {
  frameDetail: FrameDetail | null;
  frameWarnings: string[];
  loading: boolean;
  error: string | null;
}

const normalizeError = (err: unknown): string => {
  if (err instanceof Error) return err.message;
  return String(err);
};

export function useFrameDetail(frameId: string | null): UseFrameDetailResult {
  const [frameDetail, setFrameDetail] = useState<FrameDetail | null>(null);
  const [frameWarnings, setFrameWarnings] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const activeRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!frameId) {
      setFrameDetail(null);
      setFrameWarnings([]);
      setError(null);
      setLoading(false);
      return;
    }

    const controller = new AbortController();
    activeRef.current?.abort();
    activeRef.current = controller;

    setFrameDetail(null);
    setFrameWarnings([]);
    setError(null);
    setLoading(true);

    const isMock = import.meta.env.VITE_USE_MOCK === "true";
    const mockScenario = (import.meta.env.VITE_W3_MOCK_SCENARIO ||
      "full") as W3MockScenario;

    const loadFrame = async (id: string, signal: AbortSignal) => {
      if (isMock) {
        await new Promise((r) => setTimeout(r, 200));
        return getMockFrameDetail(mockScenario, id);
      }
      const response = await fetch(
        `${import.meta.env.VITE_API_BASE_URL || ""}/api/frame/${encodeURIComponent(id)}`,
        { signal },
      );
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return response.json();
    };

    loadFrame(frameId, controller.signal)
      .then((response) => {
        if (activeRef.current !== controller || controller.signal.aborted)
          return;
        if (!response.success || !response.data) {
          throw new Error(response.message || "Frame detail failed");
        }
        setFrameDetail(response.data);
        setFrameWarnings(response.meta?.warnings ?? []);
      })
      .catch((err) => {
        if (controller.signal.aborted || activeRef.current !== controller)
          return;
        setError(normalizeError(err));
      })
      .finally(() => {
        if (activeRef.current === controller) {
          setLoading(false);
          activeRef.current = null;
        }
      });

    return () => controller.abort();
  }, [frameId]);

  return { frameDetail, frameWarnings, loading, error };
}
