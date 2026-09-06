import { batchCounts, initialBatchItems } from "../batchSearch";
import type { WorkspaceController } from "../useWorkspace";
import { BlockedButton, Num } from "./ConsoleBits";

export default function BatchSearchPanel({
  ctrl,
  onOpen,
}: {
  ctrl: WorkspaceController;
  onOpen: (queryId: string) => void;
}) {
  if (!ctrl.view) return null;
  const items = ctrl.batchSearch?.items ?? initialBatchItems(ctrl.view);
  const counts = batchCounts(items);
  const failures = items.filter((item) =>
    ["FAILED", "SEARCHED_LOCK_FAILED"].includes(item.state),
  );
  const firstReview = ctrl.view.queries.find(
    (query) => query.state === "needs_review",
  );
  const running = ctrl.batchSearch?.running ?? false;

  return (
    <section className="aic-card aic-batch-panel" aria-label="Search tất cả">
      <div className="aic-stage-heading">
        <div>
          <div className="aic-card-title">Search cả round</div>
          <div className="aic-muted">
            Tuần tự an toàn · concurrency <span className="mono">1</span> · dùng
            đúng Search và Machine LOCK hiện có
          </div>
        </div>
        <div className="aic-batch-actions">
          <BlockedButton
            variant="primary"
            blockedReason={
              running || ctrl.busy
                ? "Đang xử lý thao tác trước"
                : ctrl.offline
                  ? "Backend mất kết nối"
                  : ""
            }
            onClick={() => void ctrl.searchAll()}
          >
            Search tất cả
          </BlockedButton>
          <BlockedButton
            blockedReason={
              running || ctrl.busy
                ? "Search tất cả đang chạy"
                : failures.length === 0
                  ? "Không có query lỗi"
                  : ctrl.offline
                    ? "Backend mất kết nối"
                    : ""
            }
            onClick={() => void ctrl.retryFailedSearches()}
          >
            Thử lại câu lỗi ({failures.length})
          </BlockedButton>
          {firstReview && (
            <BlockedButton
              variant="secondary"
              blockedReason={running ? "Chờ batch hiện tại kết thúc" : ""}
              onClick={() => onOpen(firstReview.query_id)}
            >
              Review kết quả
            </BlockedButton>
          )}
        </div>
      </div>

      {ctrl.batchSearch ? (
        <>
          <div className="aic-batch-progress" aria-live="polite">
            <strong>
              <Num value={counts.complete} /> / <Num value={counts.total} />{" "}
              hoàn tất
            </strong>
            <span>✓ {counts.success} thành công</span>
            <span>✕ {counts.failed} lỗi</span>
            <span>↷ {counts.skipped} bỏ qua</span>
            <span>{counts.running} đang chạy</span>
            <span>{counts.pending} chờ</span>
          </div>
          <details className="aic-details">
            <summary>Chi tiết từng query</summary>
            <div className="aic-batch-list">
              {items.map((item) => (
                <button
                  key={item.queryId}
                  type="button"
                  className="aic-batch-row"
                  onClick={() => onOpen(item.queryId)}
                >
                  <span className="mono">{item.queryId}</span>
                  <span className="mono">{item.state}</span>
                  <span>{item.message}</span>
                </button>
              ))}
            </div>
          </details>
        </>
      ) : (
        <div className="aic-batch-progress">
          <span>
            Chưa Search <Num value={ctrl.view.counts.not_searched} />
          </span>
          <span>
            Cần review <Num value={ctrl.view.counts.needs_review} />
          </span>
          <span>
            Đã review <Num value={ctrl.view.counts.confirmed_review_count} /> /{" "}
            <Num value={ctrl.view.counts.total} />
          </span>
          <span>
            Ready <Num value={ctrl.view.counts.ready} /> /{" "}
            <Num value={ctrl.view.counts.total} />
          </span>
        </div>
      )}
    </section>
  );
}
