import type { QueryView, WorkspaceView } from "./workspaceTypes";

export type BatchQueryState =
  | "NOT_SEARCHED"
  | "QUEUED"
  | "SEARCHING"
  | "SEARCHED"
  | "LOCKED"
  | "NEEDS_REVIEW"
  | "FAILED"
  | "SEARCHED_LOCK_FAILED"
  | "SKIPPED";

export type BatchAction = "search" | "retry_lock" | "skip";

export interface BatchQueryItem {
  queryId: string;
  state: BatchQueryState;
  action: BatchAction;
  stage: "" | "search" | "lock";
  errorCategory: string;
  message: string;
}

export interface BatchSearchState {
  running: boolean;
  mode: "all" | "retry_failed";
  items: BatchQueryItem[];
}

/** Shared execution seam: only one request in flight; one failure cannot
 * prevent later queries from running. UI callbacks record safe error details. */
export async function runSequentialBatch<T>(
  items: readonly T[],
  run: (item: T) => Promise<void>,
  onFailure: (item: T, error: unknown) => void,
): Promise<void> {
  for (const item of items) {
    try {
      await run(item);
    } catch (error) {
      onFailure(item, error);
    }
  }
}

function protectedFromRerun(query: QueryView, view: WorkspaceView): string {
  if (query.human_touched) return "HUMAN_TOUCHED";
  if (query.human_review_confirmed) return "REVIEWED";
  if (query.in_pack) return "IN_PACK";
  if (view.freeze?.queries.includes(query.query_id)) return "FROZEN";
  if (query.locked) return "LOCKED";
  return "";
}

export function initialBatchItems(view: WorkspaceView): BatchQueryItem[] {
  return view.queries.map((query) => {
    const protectedState = protectedFromRerun(query, view);
    if (protectedState) {
      return {
        queryId: query.query_id,
        state: "SKIPPED",
        action: "skip",
        stage: "",
        errorCategory: "",
        message: `Giữ nguyên ${protectedState}`,
      };
    }
    if (query.search_meta.auto_lock_error) {
      return {
        queryId: query.query_id,
        state: "SEARCHED_LOCK_FAILED",
        action: "retry_lock",
        stage: "lock",
        errorCategory: query.search_meta.auto_lock_error.category,
        message: query.search_meta.auto_lock_error.message,
      };
    }
    if (query.search_state === "search_failed") {
      return {
        queryId: query.query_id,
        state: "FAILED",
        action: "search",
        stage: "search",
        errorCategory: "SEARCH_FAILED",
        message: query.search_error,
      };
    }
    if (query.search_state !== "not_searched") {
      return {
        queryId: query.query_id,
        state: "SKIPPED",
        action: "skip",
        stage: "",
        errorCategory: "",
        message: "Đã Search thành công; không tự ghi đè",
      };
    }
    return {
      queryId: query.query_id,
      state: "NOT_SEARCHED",
      action: "search",
      stage: "",
      errorCategory: "",
      message: "",
    };
  });
}

export function queueBatchItems(
  view: WorkspaceView,
  mode: "all" | "retry_failed",
  previous: BatchQueryItem[] = [],
): BatchQueryItem[] {
  const initial = initialBatchItems(view);
  const failed = new Map(
    previous
      .filter((item) => ["FAILED", "SEARCHED_LOCK_FAILED"].includes(item.state))
      .map((item) => [item.queryId, item]),
  );
  return initial.map((item) => {
    // A former failure may since have been locked/reviewed in another action.
    // Fresh protected state always outranks the previous batch's retry list.
    if (item.action === "skip") return item;
    const prior = failed.get(item.queryId);
    if (mode === "retry_failed") {
      const retry =
        prior ??
        (["FAILED", "SEARCHED_LOCK_FAILED"].includes(item.state)
          ? item
          : undefined);
      return retry
        ? { ...retry, state: "QUEUED", message: "" }
        : { ...item, state: "SKIPPED", action: "skip" };
    }
    return item.action === "search"
      ? { ...item, state: "QUEUED", message: "" }
      : item;
  });
}

export function batchCounts(items: BatchQueryItem[]) {
  const running = items.filter((item) => item.state === "SEARCHING").length;
  const pending = items.filter((item) => item.state === "QUEUED").length;
  const failed = items.filter((item) =>
    ["FAILED", "SEARCHED_LOCK_FAILED"].includes(item.state),
  ).length;
  const skipped = items.filter((item) => item.state === "SKIPPED").length;
  const success = items.filter((item) =>
    ["LOCKED", "NEEDS_REVIEW"].includes(item.state),
  ).length;
  return {
    total: items.length,
    pending,
    running,
    success,
    failed,
    skipped,
    complete: items.length - pending - running,
  };
}
