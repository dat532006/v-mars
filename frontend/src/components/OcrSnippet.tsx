import type { ReactNode } from "react";
import type { OcrMatch } from "../types";

export default function OcrSnippet({
  ocrMatches,
}: {
  ocrMatches?: OcrMatch[];
}) {
  if (!ocrMatches || ocrMatches.length === 0) return null;
  const first = ocrMatches.find((m) => m?.text);
  if (!first?.text) return null;

  return (
    <p
      className="text-[10px] font-label mt-1 truncate text-left"
      style={{ color: "var(--text-muted)" }}
      title={ocrMatches.map((m) => m.text).join(" | ")}
    >
      <span
        style={{
          color: "var(--color-on-primary)",
          background: "var(--color-tertiary)",
          padding: "1px 4px",
          borderRadius: "var(--rounded-sm)",
          marginRight: "4px",
          fontSize: "9px",
          fontWeight: 600,
        }}
      >
        OCR
      </span>
      {first.matched_terms?.length
        ? highlightTerms(first.text, first.matched_terms)
        : first.text}
    </p>
  );
}

function highlightTerms(text: string, terms: string[]): ReactNode {
  const validTerms = terms.map((t) => t.trim()).filter((t) => t.length > 0);

  for (const term of validTerms) {
    const idx = text.toLowerCase().indexOf(term.toLowerCase());
    if (idx >= 0) {
      return (
        <>
          {text.slice(0, idx)}
          <strong style={{ color: "var(--color-primary)", fontWeight: 800 }}>
            {text.slice(idx, idx + term.length)}
          </strong>
          {text.slice(idx + term.length)}
        </>
      );
    }
  }
  return text;
}
