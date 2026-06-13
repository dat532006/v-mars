import { memo } from "react";
import { List as GridList } from "react-window";
import { AutoSizer } from "react-virtualized-auto-sizer";
import type { SearchResult } from "../types";
import FrameCard from "./FrameCard";

interface ResultGridProps {
  results: SearchResult[];
  onSelect: (result: SearchResult) => void;
  onSearchSimilar?: (result: SearchResult) => void;
  focusedIndex?: number;
}

const areEqual = (
  prev: Record<string, unknown>,
  next: Record<string, unknown>,
) => {
  return (
    prev.index === next.index &&
    (prev.data as Record<string, unknown>).results ===
      (next.data as Record<string, unknown>).results &&
    (prev.data as Record<string, unknown>).focusedIndex ===
      (next.data as Record<string, unknown>).focusedIndex &&
    (prev.data as Record<string, unknown>).columns ===
      (next.data as Record<string, unknown>).columns
  );
};

const Row = memo(
  ({
    data,
    index,
    style,
  }: {
    data: Record<string, unknown>;
    index: number;
    style: React.CSSProperties;
  }) => {
    const {
      results,
      onSelect,
      onSearchSimilar,
      focusedIndex,
      columns,
      itemWidth,
      gap,
    } = data as Record<string, unknown>;
    const startIndex = index * (columns as number);
    const rowItems = (results as SearchResult[]).slice(
      startIndex,
      startIndex + (columns as number),
    );

    return (
      <div
        style={{
          ...style,
          display: "flex",
          gap: `${gap}px`,
          paddingBottom: `${gap}px`,
        }}
      >
        {rowItems.map((result: SearchResult, i: number) => {
          const absoluteIndex = startIndex + i;
          return (
            <div key={result.frame_id} style={{ flex: `0 0 ${itemWidth}px` }}>
              <FrameCard
                result={result}
                onClick={onSelect as (r: SearchResult) => void}
                onSearchSimilar={onSearchSimilar as (r: SearchResult) => void}
                isFocused={absoluteIndex === focusedIndex}
              />
            </div>
          );
        })}
      </div>
    );
  },
  areEqual,
);

export default function ResultGrid({
  results,
  onSelect,
  onSearchSimilar,
  focusedIndex = -1,
}: ResultGridProps) {
  const itemWidth = 180;
  const itemHeight = 160;
  const gap = 16;

  if (results.length === 0) return null;

  return (
    <div className="flex-1 w-full h-full" style={{ minHeight: "400px" }}>
      {/* @ts-expect-error auto-sizer typing mismatch */}
      <AutoSizer>
        {({ height, width }: { height: number; width: number }) => {
          const columns = Math.max(1, Math.floor(width / (itemWidth + gap)));
          const rowCount = Math.ceil(results.length / columns);
          const itemData = {
            results,
            onSelect,
            onSearchSimilar,
            focusedIndex,
            columns,
            itemWidth,
            gap,
          };
          const TypedGridList = GridList as React.ElementType;

          return (
            <TypedGridList
              height={height}
              itemCount={rowCount}
              itemSize={itemHeight + gap}
              width={width}
              itemData={itemData}
            >
              {Row as unknown as React.ReactNode}
            </TypedGridList>
          );
        }}
      </AutoSizer>
    </div>
  );
}
