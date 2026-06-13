import { memo } from "react";
import type { SearchResult } from "../types";
import { getImageUrl } from "../utils/api";
import ImageWithFallback from "./ImageWithFallback";
import OcrSnippet from "./OcrSnippet";

interface FrameCardProps {
  result: SearchResult;
  onClick: (result: SearchResult) => void;
  onSearchSimilar?: (result: SearchResult) => void;
  isFocused?: boolean;
}

function FrameCard({
  result,
  onClick,
  onSearchSimilar,
  isFocused = false,
}: FrameCardProps) {
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      onClick(result);
    }
  };

  const handleContextMenu = (e: React.MouseEvent) => {
    e.preventDefault();
    onSearchSimilar?.(result);
  };

  return (
    <div
      onClick={() => onClick(result)}
      onContextMenu={handleContextMenu}
      onKeyDown={handleKeyDown}
      tabIndex={0}
      role="button"
      aria-label={`Kết quả rank ${result.rank}, score ${result.score.toFixed(2)}, video ${result.video_id}`}
      className="relative group cursor-pointer overflow-hidden flex flex-col justify-between text-left
                 transition-all duration-200
                 focus-visible:ring-2 focus-visible:outline-none"
      style={{
        borderRadius: "var(--rounded-lg)",
        background: "var(--color-surface)",
        border: isFocused
          ? "2px solid var(--color-tertiary)"
          : "1px solid var(--border-subtle)",
        boxShadow: isFocused ? "0 0 0 3px rgba(44, 94, 245, 0.12)" : "none",
      }}
      onMouseEnter={(e) => {
        (e.currentTarget as HTMLElement).style.borderColor =
          "var(--color-tertiary)";
      }}
      onMouseLeave={(e) => {
        (e.currentTarget as HTMLElement).style.borderColor = isFocused
          ? "var(--color-tertiary)"
          : "var(--border-subtle)";
      }}
    >
      {/* Container ảnh */}
      <div
        className="relative overflow-hidden flex items-center justify-center"
        style={{
          aspectRatio: "1",
          height: "150px",
          background: "var(--color-neutral)",
        }}
      >
        {/* Rank badge top-left */}
        <span
          className="absolute top-2 left-2 text-xs font-semibold z-10 font-label"
          style={{
            background: "rgba(0, 0, 0, 0.6)",
            border: "1px solid var(--border-subtle)",
            color: "var(--color-surface)",
            padding: "2px 6px",
            borderRadius: "var(--rounded-sm)",
            backdropFilter: "blur(4px)",
          }}
        >
          #{result.rank}
        </span>

        {/* Score badge top-right */}
        <span
          className="absolute top-2 right-2 text-xs font-semibold z-10 font-label"
          style={{
            background: "rgba(0, 0, 0, 0.65)",
            border: "1px solid var(--border-subtle)",
            color: "var(--color-surface)",
            padding: "2px 6px",
            borderRadius: "var(--rounded-sm)",
            backdropFilter: "blur(4px)",
          }}
        >
          {result.score.toFixed(2)}
        </span>

        {/* Thumbnail */}
        <ImageWithFallback
          key={getImageUrl(result.thumbnail_url)}
          src={getImageUrl(result.thumbnail_url)}
          alt={`Frame ${result.frame_id}`}
          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
          loading="lazy"
        />
      </div>

      {/* Footer thông tin */}
      <div
        className="p-3 flex-1 flex flex-col justify-between text-left"
        style={{
          background: "var(--color-surface)",
          borderTop: "1px solid var(--border-subtle)",
        }}
      >
        <p
          className="text-xs font-medium truncate mb-1 text-left"
          title={result.video_id}
          style={{ color: "var(--color-primary)" }}
        >
          {result.video_id}
        </p>

        {/* Reserved OCR Snippet Slot */}
        <div className="mt-1 min-h-[16px] text-left">
          <OcrSnippet ocrMatches={result.evidence?.ocr_matches} />
        </div>

        <div
          className="flex justify-between items-center text-[10px] font-label mt-2"
          style={{ color: "var(--color-secondary)" }}
        >
          <span>
            Thời gian:{" "}
            <span style={{ color: "var(--color-tertiary)", fontWeight: 600 }}>
              {result.timestamp.toFixed(1)}s
            </span>
          </span>
          <span style={{ color: "var(--text-muted)" }}>
            ID: {result.frame_id.split("_").pop()}
          </span>
        </div>
      </div>
    </div>
  );
}

export default memo(FrameCard);
