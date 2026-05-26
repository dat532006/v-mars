import { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import api from '../utils/api';
import type { SearchResult, SearchResponse } from '../types';

export default function useSearch() {
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [queryTime, setQueryTime] = useState(0);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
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

  const search = async (query: string) => {
    // Hủy request đang pending (nếu có) trước khi gửi request mới
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);
    setHasSearched(true);

    try {
      const res = await api.post<SearchResponse>(
        '/api/search',
        {
          query,
          top_k: 50,
          // W1 vector baseline: W2 FilterPanel should own this flag once hybrid is ready.
          filters: { scope_id: 'all', video_ids: [], use_ocr: false },
          mode: 'manual',
        },
        { signal: controller.signal }
      );

      // Guard success path: chỉ update state nếu đây vẫn là request mới nhất
      if (abortRef.current !== controller) return;

      if (res.data.success) {
        setResults(res.data.data.results);
        setTotal(res.data.data.total);
        setQueryTime(res.data.meta.query_time_ms);
        setWarnings(res.data.meta.warnings ?? []);
      } else {
        setError(res.data.message || 'Search failed');
        setResults([]);
      }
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
        setError('Không thể kết nối server');
      }
      setResults([]);
    } finally {
      // Chỉ clear loading + dọn ref nếu đây vẫn là request mới nhất
      if (abortRef.current === controller) {
        setLoading(false);
        abortRef.current = null;
      }
    }
  };

  return { results, loading, queryTime, total, error, warnings, hasSearched, search };
}
