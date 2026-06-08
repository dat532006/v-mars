import { useEffect, useCallback, useMemo } from "react";
import type { NeighborFrame, TemporalNeighborContext } from "../types";
import ImageWithFallback from "./ImageWithFallback";
import { getImageUrl } from "../utils/api";
import { formatTime } from "../utils/time";

interface TemporalNavProps {
  context?: TemporalNeighborContext;
  loading: boolean;
  disabled?: boolean;
  onNavigate: (frame: NeighborFrame) => void;
}

export default function TemporalNav({
  context,
  loading,
  disabled,
  onNavigate,
}: TemporalNavProps) {
  const frames = useMemo(
    () =>
      context ? [...context.before, context.current, ...context.after] : [],
    [context],
  );
  const currentIndex = context ? context.before.length : -1;

  const handleNavigate = useCallback(
    (frame: NeighborFrame) => {
      if (disabled || loading || !context) return;
      if (frame.frame_id === context.current.frame_id) return;
      onNavigate(frame);
    },
    [disabled, loading, context, onNavigate],
  );

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (disabled || loading || !context) return;

      const target = e.target as HTMLElement;
      if (
        ["INPUT", "TEXTAREA", "SELECT", "BUTTON"].includes(target.tagName) ||
        target.isContentEditable ||
        target.getAttribute("type") === "range"
      ) {
        return;
      }

      if (e.key === "[") {
        if (currentIndex > 0) {
          e.preventDefault();
          handleNavigate(frames[currentIndex - 1]);
        }
      } else if (e.key === "]") {
        if (currentIndex !== -1 && currentIndex < frames.length - 1) {
          e.preventDefault();
          handleNavigate(frames[currentIndex + 1]);
        }
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [disabled, loading, context, currentIndex, frames, handleNavigate]);

  if (!context || !context.current) {
    return (
      <div className="w-full h-24 flex items-center justify-center bg-zinc-900 text-zinc-500 text-sm rounded border border-zinc-800">
        Chua co du lieu frame lan can
      </div>
    );
  }

  return (
    <div className="w-full">
      <div className="text-xs text-zinc-500 mb-2 font-medium uppercase">
        Lan can ( [ ] nhay frame lan can )
      </div>
      <div className="flex flex-row overflow-x-auto gap-2 pb-2 scroll-smooth items-center">
        {frames.map((frame, index) => {
          const isCurrent = index === currentIndex;
          const showDivider = frame.is_shot_boundary_before;

          return (
            <div
              key={`${frame.frame_id}-${index}`}
              className="flex flex-row items-center gap-2 shrink-0"
            >
              {showDivider && (
                <div className="w-px h-12 bg-zinc-700" aria-hidden="true" />
              )}
              <button
                type="button"
                className={`flex flex-col items-center gap-1 shrink-0 bg-transparent p-0 border-2 rounded ${
                  isCurrent
                    ? "border-indigo-500"
                    : "border-transparent hover:border-zinc-700"
                } transition-colors outline-none focus:ring-2 focus:ring-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed`}
                onClick={() => handleNavigate(frame)}
                disabled={disabled || loading || isCurrent}
                aria-current={isCurrent ? "true" : undefined}
                aria-label={`Frame ${frame.frame_id} at ${formatTime(frame.timestamp)}`}
              >
                <div className="relative w-24 h-16 bg-zinc-900 rounded overflow-hidden">
                  {loading && isCurrent ? (
                    <div className="absolute inset-0 animate-pulse bg-zinc-800" />
                  ) : (
                    <ImageWithFallback
                      src={getImageUrl(frame.thumbnail_url)}
                      alt={`Frame ${frame.frame_id}`}
                      className="w-full h-full object-cover"
                      loading="lazy"
                    />
                  )}
                </div>
                <span
                  className={`text-xs ${isCurrent ? "text-indigo-400 font-medium" : "text-zinc-400"}`}
                >
                  {formatTime(frame.timestamp)}
                </span>
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
