import { useEffect, useMemo, useRef, useState } from "react";
import { FixedSizeGrid as Grid } from "react-window";
import type { GridChildComponentProps } from "react-window";
import type { SearchResult } from "../types";
import FrameCard from "./FrameCard";

interface ResultGridProps {
  results: SearchResult[];
  onSelect: (result: SearchResult) => void;
  onSearchSimilar?: (result: SearchResult) => void;
  focusedIndex?: number;
}

interface CellData extends Required<Pick<ResultGridProps, "results" | "onSelect">> {
  onSearchSimilar?: (result: SearchResult) => void;
  focusedIndex: number;
  columnCount: number;
}

const COLUMN_WIDTH = 200;
const ROW_HEIGHT = 220;
const GAP = 16;
const VIRTUALIZE_THRESHOLD = 50;

function useContainerWidth() {
  const ref = useRef<HTMLDivElement | null>(null);
  const [width, setWidth] = useState(0);

  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => {
      setWidth(entry.contentRect.width);
    });
    observer.observe(element);
    setWidth(element.getBoundingClientRect().width);
    return () => observer.disconnect();
  }, []);

  return { ref, width };
}

function ResultCell({
  columnIndex,
  data,
  rowIndex,
  style,
}: GridChildComponentProps<CellData>) {
  const { columnCount, focusedIndex, onSearchSimilar, onSelect, results } =
    data;
  const index = rowIndex * columnCount + columnIndex;
  const result = results[index];
  if (!result) return null;

  return (
    <div style={{ ...style, paddingRight: GAP, paddingBottom: GAP }}>
      <FrameCard
        result={result}
        onClick={onSelect}
        onSearchSimilar={onSearchSimilar}
        isFocused={focusedIndex === index}
      />
    </div>
  );
}

export default function ResultGrid({
  results,
  onSelect,
  onSearchSimilar,
  focusedIndex = -1,
}: ResultGridProps) {
  const { ref, width } = useContainerWidth();
  const shouldVirtualize = results.length > VIRTUALIZE_THRESHOLD;
  const columnCount = Math.max(1, Math.floor(width / COLUMN_WIDTH));
  const rowCount = Math.ceil(results.length / columnCount);
  const itemData = useMemo<CellData>(
    () => ({ results, onSelect, onSearchSimilar, focusedIndex, columnCount }),
    [columnCount, focusedIndex, onSearchSimilar, onSelect, results],
  );

  if (results.length === 0) return null;
  if (!shouldVirtualize) {
    return (
      <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))" }}>
        {results.map((result, index) => (
          <FrameCard
            key={result.frame_id}
            result={result}
            onClick={onSelect}
            onSearchSimilar={onSearchSimilar}
            isFocused={focusedIndex === index}
          />
        ))}
      </div>
    );
  }

  return (
    <div ref={ref} className="w-full" style={{ minHeight: "400px" }}>
      {width > 0 && (
        <Grid
          columnCount={columnCount}
          columnWidth={Math.floor(width / columnCount)}
          height={Math.min(rowCount * ROW_HEIGHT, 720)}
          itemData={itemData}
          rowCount={rowCount}
          rowHeight={ROW_HEIGHT}
          overscanCount={2}
          className="w-full"
          aria-label="Virtualized search results"
          width={width}
        >
          {ResultCell}
        </Grid>
      )}
    </div>
  );
}
