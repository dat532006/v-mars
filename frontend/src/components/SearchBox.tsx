import { useRef, useEffect } from "react";
import type { FormEvent } from "react";
import { FiSearch, FiLoader } from "react-icons/fi";

interface SearchBoxProps {
  value: string;
  onChange: (query: string) => void;
  onSearch: (query: string) => void;
  loading: boolean;
}

export default function SearchBox({
  value,
  onChange,
  onSearch,
  loading,
}: SearchBoxProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (value.trim()) onSearch(value.trim());
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="flex gap-3 min-w-0 flex-1 items-center"
    >
      <input
        ref={inputRef}
        id="search-input"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Nhập truy vấn tìm kiếm để định vị khung hình..."
        aria-label="Truy vấn tìm kiếm hình ảnh"
        className="flex-1 min-w-0 py-3 px-4 text-[0.95rem] leading-[1.55] transition-all duration-200
                   focus:outline-none focus-visible:ring-2"
        style={{
          height: "48px",
          borderRadius: "var(--rounded-md)",
          border: "1px solid var(--border-subtle)",
          background: "var(--color-surface)",
          color: "var(--color-primary)",
          fontFamily: "var(--font-display)",
        }}
      />
      <button
        type="submit"
        disabled={loading || !value.trim()}
        aria-label="Tìm kiếm"
        className="flex items-center justify-center transition-all duration-200
                   disabled:opacity-40 disabled:cursor-not-allowed
                   focus-visible:ring-2 focus-visible:outline-none cursor-pointer
                   hover:opacity-85 active:scale-95"
        style={{
          width: "48px",
          height: "48px",
          flexShrink: 0,
          borderRadius: "var(--rounded-md)",
          background: "var(--color-tertiary)",
          color: "var(--color-on-primary)",
          border: "none",
        }}
      >
        {loading ? (
          <FiLoader className="animate-spin-slow" size={20} />
        ) : (
          <FiSearch size={20} />
        )}
      </button>
    </form>
  );
}
