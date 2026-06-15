import { useState } from "react";

const hints = [
  { key: "Ctrl+Enter / /", desc: "Focus search" },
  { key: "Enter", desc: "Tìm kiếm / Submit answer" },
  { key: "↑ ↓ ← →", desc: "Di chuyển grid" },
  { key: "Space", desc: "Chọn frame" },
  { key: "S", desc: "Tìm tương tự" },
  { key: "P", desc: "Xem trước" },
  { key: "[ ]", desc: "Neighbor trước/sau" },
  { key: "Esc", desc: "Bỏ chọn / đóng modal" },
  { key: "Ctrl+Z", desc: "Undo submit" },
  { key: "1-9", desc: "Chọn nhanh" },
];

export default function KeyboardHints() {
  const [expanded, setExpanded] = useState(false);

  return (
    <div
      className="fixed right-4 bottom-4 z-30 text-[10px] font-label"
      style={{ color: "var(--text-muted)" }}
    >
      <button
        type="button"
        onClick={() => setExpanded((value) => !value)}
        className="cursor-pointer px-3 py-2 text-[10px] font-semibold"
        style={{
          background: "var(--color-surface)",
          border: "1px solid var(--border-subtle)",
          borderRadius: "var(--rounded-sm)",
          color: "var(--color-secondary)",
          boxShadow: "0 8px 24px rgba(15, 23, 42, 0.12)",
        }}
        aria-expanded={expanded}
      >
        Phím tắt
      </button>

      {expanded && (
        <div
          className="mt-2 grid gap-2 p-3"
          style={{
            width: "min(280px, calc(100vw - 32px))",
            background: "var(--color-surface)",
            border: "1px solid var(--border-subtle)",
            borderRadius: "var(--rounded-sm)",
            boxShadow: "0 12px 32px rgba(15, 23, 42, 0.16)",
          }}
        >
          {hints.map((hint) => (
            <div
              key={hint.key}
              className="grid items-center gap-3"
              style={{ gridTemplateColumns: "88px 1fr" }}
            >
              <kbd
                className="px-1.5 py-0.5 text-center font-label"
                style={{
                  background: "var(--color-neutral)",
                  border: "1px solid var(--border-subtle)",
                  borderRadius: "var(--rounded-sm)",
                  color: "var(--color-primary)",
                }}
              >
                {hint.key}
              </kbd>
              <span>{hint.desc}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
