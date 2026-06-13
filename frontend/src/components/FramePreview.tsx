import { useEffect, useCallback, useRef, useState } from "react";
import type { ReactNode } from "react";
import { FiX } from "react-icons/fi";
import type { SearchResult } from "../types";
import FrameDetailContent from "./FrameDetailContent";

interface FramePreviewProps {
  initialResult: SearchResult;
  onClose: () => void;
  onCurrentFrameChange?: (frame: SearchResult) => void;
  children?: ReactNode;
}

export default function FramePreview({
  initialResult,
  onClose,
  onCurrentFrameChange,
  children,
}: FramePreviewProps) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const [titleProps, setTitleProps] = useState<{
    title: string;
    rank?: number;
  }>({
    title: "Chi tiết Khung hình",
    rank: initialResult.rank,
  });

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    },
    [onClose],
  );

  useEffect(() => {
    document.addEventListener("keydown", handleKeyDown);
    // Tự động focus vào hộp thoại khi mount để phím tắt hoạt động ngay lập tức
    dialogRef.current?.focus();
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 text-left"
      style={{ background: "rgba(0, 0, 0, 0.5)", backdropFilter: "blur(8px)" }}
      onClick={onClose}
      role="presentation"
    >
      <div
        ref={dialogRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
        className="p-6 max-w-xl w-full relative focus:outline-none transition-all duration-300 text-left max-h-[90vh] overflow-y-auto"
        style={{
          background: "var(--color-surface)",
          border: "1px solid var(--border-subtle)",
          borderRadius: "var(--rounded-lg)",
          boxShadow: "0 25px 50px -12px rgba(0, 0, 0, 0.5)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header Modal */}
        <div
          className="flex items-center justify-between mb-4 pb-3 sticky top-0 bg-[var(--color-surface)] z-10"
          style={{ borderBottom: "1px solid var(--border-subtle)" }}
        >
          <h3
            id="modal-title"
            className="text-base font-bold flex items-center gap-2"
            style={{ color: "var(--color-primary)" }}
          >
            <span
              className="w-2.5 h-2.5 rounded-full animate-ping shrink-0"
              style={{ background: "var(--color-tertiary)" }}
            ></span>
            {titleProps.title}{" "}
            {titleProps.rank !== undefined ? `#${titleProps.rank}` : ""}
          </h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng hộp thoại"
            className="p-1.5 transition-colors cursor-pointer shrink-0
                       focus-visible:ring-2 focus-visible:outline-none"
            style={{
              color: "var(--color-secondary)",
              borderRadius: "var(--rounded-md)",
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.color =
                "var(--color-primary)";
              (e.currentTarget as HTMLElement).style.background =
                "var(--color-neutral)";
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.color =
                "var(--color-secondary)";
              (e.currentTarget as HTMLElement).style.background = "transparent";
            }}
          >
            <FiX size={20} />
          </button>
        </div>

        {/* Content Area */}
        <FrameDetailContent
          initialResult={initialResult}
          setTitleProps={setTitleProps}
          onCurrentFrameChange={onCurrentFrameChange}
        />

        {children}

        {/* Keyboard hint */}
        <p
          className="text-[10px] text-center mt-4"
          style={{ color: "var(--text-muted)" }}
        >
          Nhấn{" "}
          <kbd
            className="px-1.5 py-0.5 font-label"
            style={{
              background: "var(--color-neutral)",
              border: "1px solid var(--border-subtle)",
              borderRadius: "var(--rounded-sm)",
              color: "var(--color-secondary)",
            }}
          >
            Esc
          </kbd>{" "}
          hoặc click ngoài vùng để đóng hộp thoại
        </p>
      </div>
    </div>
  );
}
