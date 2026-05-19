import { useState, useRef } from 'react';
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

  // AbortController ref: hủy request cũ khi user gõ query mới
  const abortRef = useRef<AbortController | null>(null);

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
          filters: { scope_id: 'all', video_ids: [] },
          mode: 'manual',
        },
        { signal: controller.signal }
      );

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
      setLoading(false);
    }
  };

  return { results, loading, queryTime, total, error, warnings, hasSearched, search };
}
