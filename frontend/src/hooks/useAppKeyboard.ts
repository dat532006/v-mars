import { useMemo } from "react";
import useKeyboardShortcuts from "./useKeyboardShortcuts";
import type {
  QueryItem,
  QueryBatch,
  SearchResult,
  SearchFilters,
  SubmitRequest,
} from "../types";

interface UseAppKeyboardProps {
  searchQuery: string;
  handleSearch: (query: string) => void;
  selected: SearchResult | null;
  currentQuery: QueryItem | null;
  currentBatch: QueryBatch | null;
  searchFilters: SearchFilters;
  submit: (request: SubmitRequest) => void;
  displayResults: SearchResult[];
  focusedIndex: number;
  setFocusedIndex: (index: number) => void;
  setSelected: (result: SearchResult | null) => void;
  handleSearchSimilar: () => void;
  undoLast: () => void;
}

export default function useAppKeyboard({
  searchQuery,
  handleSearch,
  selected,
  currentQuery,
  currentBatch,
  searchFilters,
  submit,
  displayResults,
  focusedIndex,
  setFocusedIndex,
  setSelected,
  handleSearchSimilar,
  undoLast,
}: UseAppKeyboardProps) {
  const keyboardActions = useMemo(
    () => ({
      onFocusSearch: () => {
        document.getElementById("search-input")?.focus();
      },
      onSubmitSearch: () => handleSearch(searchQuery),
      onSubmitAnswer: () => {
        if (selected) {
          const skipConfirm =
            localStorage.getItem("v-mars-skip-submit-confirm") === "true";
          if (!skipConfirm) {
            const confirmed = window.confirm(
              `Submit ${selected.frame_id} cho query ${currentQuery?.query_id ?? "manual"}?`,
            );
            if (!confirmed) return;
          }
          submit({
            batch_id: currentBatch?.batch_id ?? "default",
            query_id: currentQuery?.query_id ?? "manual",
            query_type: currentQuery?.query_type ?? "kis",
            query_text: currentQuery?.query_text ?? searchQuery,
            dataset_scope:
              currentQuery?.scope_id ?? searchFilters.scope_id ?? "all",
            frame_id: selected.frame_id,
            video_id: selected.video_id,
            timestamp: selected.timestamp,
            answer_text: null,
            method: "manual",
            confidence: selected.score,
            adapter: "generic_csv",
          });
        }
      },
      onNavigateGrid: (dir: "up" | "down" | "left" | "right") => {
        if (displayResults.length === 0) return;
        const columns = 3;
        const current = focusedIndex >= 0 ? focusedIndex : 0;
        const delta =
          dir === "left"
            ? -1
            : dir === "right"
              ? 1
              : dir === "up"
                ? -columns
                : columns;
        const next = Math.max(
          0,
          Math.min(displayResults.length - 1, current + delta),
        );
        setFocusedIndex(next);
      },
      onSelectFrame: () => {
        const target = displayResults[focusedIndex];
        if (target) setSelected(target);
      },
      onSearchSimilar: handleSearchSimilar,
      onTogglePreview: () => {
        if (selected) setSelected(null);
        else if (displayResults[focusedIndex])
          setSelected(displayResults[focusedIndex]);
      },
      onTemporalPrev: () =>
        window.dispatchEvent(new CustomEvent("temporalPrev")),
      onTemporalNext: () =>
        window.dispatchEvent(new CustomEvent("temporalNext")),
      onClearSelection: () => {
        if (selected) setSelected(null);
        else setFocusedIndex(-1);
      },
      onUndoSubmit: undoLast,
      onQuickSelect: (n: number) => {
        const target = displayResults[n - 1];
        if (target) {
          setFocusedIndex(n - 1);
          setSelected(target);
        }
      },
    }),
    [
      currentBatch,
      currentQuery,
      displayResults,
      focusedIndex,
      handleSearch,
      handleSearchSimilar,
      searchFilters.scope_id,
      searchQuery,
      selected,
      setFocusedIndex,
      setSelected,
      submit,
      undoLast,
    ],
  );

  useKeyboardShortcuts(keyboardActions);
}
