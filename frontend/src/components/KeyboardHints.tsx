export default function KeyboardHints() {
  const hints = [
    { key: "/", desc: "Tìm kiếm" },
    { key: "Enter", desc: "Submit" },
    { key: "S", desc: "Similar" },
    { key: "P", desc: "Preview" },
    { key: "[ / ]", desc: "Prev/Next" },
    { key: "1-9", desc: "Chọn nhanh" },
    { key: "Ctrl+Z", desc: "Undo" },
  ];

  return (
    <div
      className="hidden md:flex flex-wrap items-center justify-center gap-4 mt-6 pt-4 text-xs"
      style={{
        borderTop: "1px dashed var(--border-subtle)",
        color: "var(--text-muted)",
      }}
    >
      <span
        className="font-semibold"
        style={{ color: "var(--color-secondary)" }}
      >
        Phím tắt:
      </span>
      {hints.map((hint) => (
        <span key={hint.key} className="flex items-center gap-1.5">
          <kbd
            className="px-1.5 py-0.5 font-label"
            style={{
              background: "var(--color-neutral)",
              border: "1px solid var(--border-subtle)",
              borderRadius: "var(--rounded-sm)",
              color: "var(--color-primary)",
            }}
          >
            {hint.key}
          </kbd>
          {hint.desc}
        </span>
      ))}
    </div>
  );
}
