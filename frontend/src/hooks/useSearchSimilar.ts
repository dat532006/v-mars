import { useCallback, useState } from "react";
import api from "../utils/api";
import type {
  ApiEnvelope,
  SearchResult,
  SimilarSearchResponse,
} from "../types";

export default function useSearchSimilar() {
  const [similarResults, setSimilarResults] = useState<SearchResult[]>([]);
  const [similarLoading, setSimilarLoading] = useState(false);
  const [similarError, setSimilarError] = useState<string | null>(null);
  const [isSimilarMode, setIsSimilarMode] = useState(false);

  const searchSimilar = useCallback(async (frameId: string, topK = 50) => {
    setSimilarLoading(true);
    setSimilarError(null);
    setIsSimilarMode(true);
    try {
      const response = await api.post<ApiEnvelope<SimilarSearchResponse>>(
        "/api/search/similar",
        { frame_id: frameId, top_k: topK, model: "openclip" },
      );
      if (response.data.success) {
        setSimilarResults(response.data.data?.results ?? []);
      } else {
        setSimilarResults([]);
        setSimilarError(response.data.message || "Search similar failed");
      }
    } catch (err) {
      setSimilarResults([]);
      setSimilarError(err instanceof Error ? err.message : "Network error");
    } finally {
      setSimilarLoading(false);
    }
  }, []);

  const clearSimilar = useCallback(() => {
    setSimilarResults([]);
    setSimilarError(null);
    setIsSimilarMode(false);
  }, []);

  return {
    similarResults,
    similarLoading,
    similarError,
    isSimilarMode,
    searchSimilar,
    clearSimilar,
  };
}
