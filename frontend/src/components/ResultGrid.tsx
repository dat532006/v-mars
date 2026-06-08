import type { SearchResult } from "../types";
import FrameCard from "./FrameCard";

interface ResultGridProps {
  results: SearchResult[];
  onSelect: (result: SearchResult) => void;
}

export default function ResultGrid({ results, onSelect }: ResultGridProps) {
  return (
    <div
      className="grid gap-4"
      style={{
        gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))",
      }}
    >
      {results.map((result) => (
        <FrameCard key={result.frame_id} result={result} onClick={onSelect} />
      ))}
    </div>
  );
}
