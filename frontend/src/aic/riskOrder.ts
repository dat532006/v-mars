import type { QueryView } from "./workspaceTypes";

/** Real Round-1 tokenizer audit (SigLIP budget 63), not a word-count guess. */
export const ROUND1_TRUNCATION_RISK = new Set([
  "query-p1-4-kis",
  "query-p1-5-kis",
  "query-p1-6-kis",
  "query-p1-7-kis",
  "query-p1-8-kis",
  "query-p1-11-kis",
  "query-p1-12-kis",
  "query-p1-14-kis",
  "query-p1-15-qa",
  "query-p1-16-trake",
  "query-p1-17-qa",
  "query-p1-18-kis",
  "query-p1-19-kis",
  "query-p1-20-kis",
  "query-p1-21-kis",
  "query-p1-23-kis",
  "query-p1-24-kis",
]);

const TEXT_BEARING =
  /(?:tên|chữ|biển|bảng|số|bao nhiêu|hiển thị|ghi|địa danh|giá)/iu;

export interface QueryRisk {
  score: number;
  reasons: string[];
}

export function queryRisk(query: QueryView): QueryRisk {
  const text = query.btc_source_text || query.search_text_vi;
  const words = text.trim().split(/\s+/u).filter(Boolean).length;
  const warnings = query.search_meta.warnings ?? [];
  const truncation =
    ROUND1_TRUNCATION_RISK.has(query.query_id) ||
    warnings.some((warning) => /content tokens|truncat/iu.test(warning));
  const reasons: string[] = [];
  let score = 0;
  if (truncation) {
    score += 10_000 + words;
    reasons.push("truncation");
  }
  if (query.query_type === "trake") {
    score += 5_000;
    reasons.push("TRAKE");
  }
  if (TEXT_BEARING.test(text)) {
    score += 3_000;
    reasons.push("text/OCR");
  }
  if (!query.human_review_confirmed) {
    score += 1_000;
    reasons.push("chưa duyệt");
  }
  const results = query.search_meta.results ?? [];
  if (
    results.length >= 2 &&
    Math.abs(results[0].score - results[1].score) < 0.005
  ) {
    score += 500;
    reasons.push("độ chắc thấp");
  }
  return { score, reasons };
}

export function compareRisk(left: QueryView, right: QueryView): number {
  const delta = queryRisk(right).score - queryRisk(left).score;
  return (
    delta ||
    left.query_id.localeCompare(right.query_id, undefined, { numeric: true })
  );
}
