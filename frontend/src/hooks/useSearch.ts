import { useState, useRef, useEffect } from "react";
import axios from "axios";
import api from "../utils/api";
import type { SearchResult, SearchResponse, SearchFilters } from "../types";
import { MOCK_OCR_RESPONSE, MOCK_VECTOR_RESPONSE } from "../mocks/ocrMockData";

const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";

export default function useSearch() {
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [queryTime, setQueryTime] = useState(0);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [modelsUsed, setModelsUsed] = useState<string[]>([]);
  const [hasSearched, setHasSearched] = useState(false);

  // AbortController ref (nullable): hủy request cũ khi user gõ query mới
  const abortRef = useRef<AbortController | null>(null);

  // Cleanup: abort request active khi component unmount
  useEffect(() => {
    return () => {
      abortRef.current?.abort();
      abortRef.current = null;
    };
  }, []);

  const normalizeSearchFilters = (filters?: SearchFilters) => {
    if (!filters) return undefined;
    const clean: Record<string, unknown> = {};
    // Vector/model channel flags
    if (filters.use_openclip !== undefined) clean.use_openclip = filters.use_openclip;
    if (filters.use_siglip !== undefined) clean.use_siglip = filters.use_siglip;
    if (filters.use_caption !== undefined) clean.use_caption = filters.use_caption;
    if (filters.use_rerank !== undefined) clean.use_rerank = filters.use_rerank;
    // Hybrid channel flags
    if (filters.use_ocr !== undefined) clean.use_ocr = filters.use_ocr;
    if (filters.use_asr !== undefined) clean.use_asr = filters.use_asr;
    if (filters.use_objects !== undefined) clean.use_objects = filters.use_objects;
    // Fusion/rerank mode
    if (filters.fusion_method !== undefined) clean.fusion_method = filters.fusion_method;
    if (filters.rerank_mode !== undefined) clean.rerank_mode = filters.rerank_mode;
    // Scope / video filtering
    if (filters.scope_id !== undefined && filters.scope_id !== null)
      clean.scope_id = filters.scope_id;
    clean.video_ids = filters.video_ids ?? [];
    // Entity/time filters
    if (filters.objects !== undefined) clean.objects = filters.objects;
    if (filters.colors !== undefined) clean.colors = filters.colors;
    if (filters.time_range !== undefined) clean.time_range = filters.time_range;
    return clean;
  };

  const applySearchResponse = (res: SearchResponse) => {
    if (res.success) {
      setResults(res.data.results);
      setTotal(res.data.total);
      setQueryTime(res.meta.query_time_ms);
      setWarnings(res.meta.warnings ?? []);
      setModelsUsed(res.meta.models_used ?? []);
    } else {
      setError(res.message || "Search failed");
      setResults([]);
      setWarnings([]);
      setModelsUsed([]);
    }
  };

  const search = async (query: string, filters?: SearchFilters) => {
    // Hủy request đang pending (nếu có) trước khi gửi request mới
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);
    setHasSearched(true);

    if (USE_MOCK) {
      // Giả lập delay mạng nhẹ để trải nghiệm loading skeleton
      await new Promise((resolve) => setTimeout(resolve, 400));
      if (abortRef.current !== controller) return;

      const response = filters?.use_ocr
        ? MOCK_OCR_RESPONSE
        : MOCK_VECTOR_RESPONSE;
      applySearchResponse(response);
      setLoading(false);
      abortRef.current = null;
      return;
    }

    try {
      const cleanFilters = normalizeSearchFilters(filters);
      const res = await api.post<SearchResponse>(
        "/api/search",
        {
          query,
          top_k: filters?.top_k ?? 50,
          filters: cleanFilters ?? {
            scope_id: "all",
            video_ids: [],
            use_ocr: false,
          },
          mode: "manual",
        },
        { signal: controller.signal },
      );

      // Guard success path: chỉ update state nếu đây vẫn là request mới nhất
      if (abortRef.current !== controller) return;

      applySearchResponse(res.data);
    } catch (err: unknown) {
      // Bỏ qua lỗi do abort (user gõ query mới) — không cập nhật state
      if (axios.isCancel(err)) return;

      // Guard catch path: không ghi đè state nếu request đã bị thay thế
      if (abortRef.current !== controller) return;

      // Trích xuất message từ backend error response (api_contract.md §1)
      if (axios.isAxiosError(err) && err.response?.data) {
        const serverMsg =
          err.response.data.message || `Lỗi server (${err.response.status})`;
        setError(serverMsg);
      } else {
        setError("Không thể kết nối server");
      }
      setResults([]);
      setWarnings([]);
    } finally {
      // Chỉ clear loading + dọn ref nếu đây vẫn là request mới nhất
      if (abortRef.current === controller) {
        setLoading(false);
        abortRef.current = null;
      }
    }
  };

  return {
    results,
    loading,
    queryTime,
    total,
    error,
    warnings,
    modelsUsed,
    hasSearched,
    search,
  };
}
