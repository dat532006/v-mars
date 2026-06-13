/* eslint-disable react-hooks/set-state-in-effect */
import { useState, useCallback, useEffect, lazy, Suspense } from "react";
import type { SearchResult, NeighborFrame } from "../types";
import { getImageUrl } from "../utils/api";
import ImageWithFallback from "./ImageWithFallback";
import OcrEvidencePanel from "./OcrEvidencePanel";
import AsrPanel from "./AsrPanel";
import ObjectPanel from "./ObjectPanel";
import TemporalNav from "./TemporalNav";
import { useFrameDetail } from "../hooks/useFrameDetail";
import { useVideoPreview } from "../hooks/useVideoPreview";

// Code-split player: react-player (hls.js/dashjs ~1.3MB) chỉ tải khi mở modal.
const VideoPreview = lazy(() =>
  import("./VideoPreview").then((m) => ({ default: m.VideoPreview })),
);

interface FrameAnchor {
  frame_id: string;
  video_id: string;
  timestamp: number;
  thumbnail_url: string;
  frame_url?: string;
  rank?: number;
  score?: number;
}

interface FrameDetailContentProps {
  initialResult: SearchResult;
  setTitleProps: (props: { title: string; rank?: number }) => void;
  onCurrentFrameChange?: (frame: SearchResult) => void;
}

function fromSearchResult(result: SearchResult): FrameAnchor {
  return {
    frame_id: result.frame_id,
    video_id: result.video_id,
    timestamp: result.timestamp,
    thumbnail_url: result.thumbnail_url,
    frame_url: result.frame_url,
    rank: result.rank,
    score: result.score,
  };
}

export default function FrameDetailContent({
  initialResult,
  setTitleProps,
  onCurrentFrameChange,
}: FrameDetailContentProps) {
  const [anchor, setAnchor] = useState<FrameAnchor>(() =>
    fromSearchResult(initialResult),
  );

  // Khi initialResult.frame_id đổi (ví dụ parent thay selected mà modal không unmount), reset anchor
  useEffect(() => {
    setAnchor(fromSearchResult(initialResult));
  }, [initialResult]);

  useEffect(() => {
    if (anchor.frame_id === initialResult.frame_id) {
      setTitleProps({ title: `Chi tiết Khung hình`, rank: anchor.rank });
    } else {
      setTitleProps({
        title: `Frame ${anchor.frame_id} / ${anchor.timestamp.toFixed(2)}s`,
        rank: undefined,
      });
    }
  }, [anchor, initialResult.frame_id, setTitleProps]);

  const {
    frameDetail,
    frameWarnings,
    loading: detailLoading,
    error: detailError,
  } = useFrameDetail(anchor.frame_id);

  const effectiveVideoId = frameDetail?.video_id ?? anchor.video_id;
  const effectiveTimestamp = frameDetail?.timestamp ?? anchor.timestamp;

  useEffect(() => {
    onCurrentFrameChange?.({
      frame_id: anchor.frame_id,
      video_id: effectiveVideoId,
      timestamp: effectiveTimestamp,
      score: anchor.score ?? initialResult.score,
      rank: anchor.rank ?? initialResult.rank,
      thumbnail_url: frameDetail?.thumbnail_url ?? anchor.thumbnail_url,
      frame_url: frameDetail?.frame_url ?? anchor.frame_url,
      evidence: initialResult.evidence,
    });
  }, [
    anchor,
    effectiveTimestamp,
    effectiveVideoId,
    frameDetail?.frame_url,
    frameDetail?.thumbnail_url,
    initialResult.evidence,
    initialResult.rank,
    initialResult.score,
    onCurrentFrameChange,
  ]);

  const {
    videoSource,
    loading: previewLoading,
    error: previewError,
  } = useVideoPreview(effectiveVideoId, effectiveTimestamp);

  const handleNavigate = useCallback((frame: NeighborFrame) => {
    setAnchor({
      frame_id: frame.frame_id,
      video_id: frame.video_id,
      timestamp: frame.timestamp,
      thumbnail_url: frame.thumbnail_url,
    });
  }, []);

  useEffect(() => {
    const handlePrev = () => {
      const prev =
        frameDetail?.neighbors?.before?.[
          frameDetail.neighbors.before.length - 1
        ];
      if (prev) handleNavigate(prev);
    };
    const handleNext = () => {
      const next = frameDetail?.neighbors?.after?.[0];
      if (next) handleNavigate(next);
    };
    window.addEventListener("temporalPrev", handlePrev);
    window.addEventListener("temporalNext", handleNext);
    return () => {
      window.removeEventListener("temporalPrev", handlePrev);
      window.removeEventListener("temporalNext", handleNext);
    };
  }, [frameDetail?.neighbors, handleNavigate]);

  // Precedence logic
  const displayImageUrl = getImageUrl(
    frameDetail?.frame_url ??
      frameDetail?.thumbnail_url ??
      anchor.frame_url ??
      anchor.thumbnail_url,
  );
  const displayScore = anchor.score; // Only valid for initial anchor
  const displayOcr = frameDetail
    ? frameDetail.ocr
    : initialResult.evidence?.ocr_matches;
  const displayWarnings = frameDetail ? frameWarnings : [];

  return (
    <div className="flex flex-col gap-4 text-left">
      {/* Frame image */}
      <div
        className="relative overflow-hidden flex items-center justify-center p-1"
        style={{
          background: "var(--color-neutral)",
          border: "1px solid var(--border-subtle)",
          borderRadius: "var(--rounded-md)",
        }}
      >
        <ImageWithFallback
          key={displayImageUrl}
          src={displayImageUrl}
          alt={`Khung hình phóng to số ${anchor.frame_id}`}
          className="w-full max-h-[380px] object-contain transition-opacity"
          style={{
            borderRadius: "var(--rounded-md)",
            opacity: detailLoading ? 0.7 : 1,
          }}
        />
        {detailLoading && (
          <div className="absolute inset-0 bg-black/20 flex items-center justify-center pointer-events-none">
            <div className="animate-pulse bg-zinc-900 border border-zinc-700 rounded px-4 py-2 text-sm font-medium text-zinc-300">
              Đang tải chi tiết...
            </div>
          </div>
        )}
      </div>

      {detailError && (
        <div className="p-3 text-xs bg-red-900/30 text-red-400 border border-red-800 rounded flex items-center gap-2">
          <span>⚠️</span> Không thể tải chi tiết: {detailError}
        </div>
      )}

      {/* Video Preview (code-split: tải react-player khi modal mở) */}
      <Suspense
        fallback={
          <div className="aspect-video bg-gray-800 rounded animate-pulse" />
        }
      >
        <VideoPreview
          source={videoSource}
          targetTimestamp={effectiveTimestamp}
          loading={previewLoading}
          error={previewError}
        />
      </Suspense>

      {/* Temporal Navigation */}
      <TemporalNav
        context={frameDetail?.neighbors}
        loading={detailLoading}
        onNavigate={handleNavigate}
      />

      {/* Frame metadata grid */}
      <div className="space-y-3 mt-2">
        <div className="grid grid-cols-2 gap-3 text-sm">
          {[
            { label: "Mã Frame", value: anchor.frame_id, isAccent: false },
            { label: "Mã Video", value: effectiveVideoId, isAccent: false },
            {
              label: "Thời điểm",
              value: `${effectiveTimestamp.toFixed(2)}s`,
              isAccent: true,
            },
            {
              label: "Độ tương đồng",
              value: displayScore ? displayScore.toFixed(5) : "N/A",
              isAccent: true,
            },
          ].map((item) => (
            <div
              key={item.label}
              className="p-3"
              style={{
                background: "var(--color-neutral)",
                border: "1px solid var(--border-subtle)",
                borderRadius: "var(--rounded-md)",
              }}
            >
              <span
                className="text-[10px] font-semibold uppercase tracking-wider font-label block text-left"
                style={{ color: "var(--text-muted)", letterSpacing: "0.06em" }}
              >
                {item.label}
              </span>
              <p
                className={`font-label text-xs truncate mt-0.5 text-left ${item.isAccent ? "text-sm font-bold" : ""}`}
                title={typeof item.value === "string" ? item.value : undefined}
                style={{
                  color: item.isAccent
                    ? "var(--color-tertiary)"
                    : "var(--color-primary)",
                }}
              >
                {item.value}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Evidence Panels */}
      <div className="flex flex-col gap-3 mt-2">
        <OcrEvidencePanel ocrMatches={displayOcr} warnings={displayWarnings} />
        <AsrPanel segments={frameDetail?.asr} warnings={displayWarnings} />
        <ObjectPanel
          objects={frameDetail?.objects}
          warnings={displayWarnings}
        />
      </div>
    </div>
  );
}
