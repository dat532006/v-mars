import type { AicQueryType } from "./types";
import type { QueryState } from "./workspaceTypes";

export interface RoundMapQueryPresentation {
  label: string;
  typeLabel: string;
  stateLabel: string;
  title: string;
  ariaLabel: string;
}

/**
 * Keep the stable query id in data and navigation while removing the repeated
 * `query-` prefix and type suffix from the compact map label.
 */
export function compactRoundMapQueryId(queryId: string): string {
  const match = /^query-([^-]+)-(\d+)-[^-]+$/i.exec(queryId);
  if (!match) return queryId.replace(/^query-/i, "");

  const [, round, sequence] = match;
  return `${round.toUpperCase()}-${sequence.padStart(2, "0")}`;
}

export function roundMapQueryPresentation(query: {
  query_id: string;
  query_type: AicQueryType;
  state: QueryState;
  blockers: { code: string }[];
  in_pack: boolean;
}): RoundMapQueryPresentation {
  const label = compactRoundMapQueryId(query.query_id);
  const typeLabel = query.query_type.toUpperCase();
  const stateLabel = query.state.toUpperCase();
  const blockerLabel = query.blockers.length
    ? ` · ${query.blockers.map((blocker) => blocker.code).join(", ")}`
    : "";
  const packLabel = query.in_pack ? " · IN_PACK" : "";

  return {
    label,
    typeLabel,
    stateLabel,
    title: `${query.query_id} · ${typeLabel} · ${stateLabel}${blockerLabel}${packLabel}`,
    ariaLabel: `${label}; full query ID ${query.query_id}; type ${typeLabel}; state ${stateLabel}${
      query.in_pack ? "; in pack" : ""
    }`,
  };
}
