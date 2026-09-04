/**
 * 3g — the round at a glance, and the list of what is left to do.
 *
 * Every number here comes from `workspace.counts`, which the server derives
 * from the same functions that decide whether a query may be packed. A count
 * the browser tallied itself could disagree with the gate that actually blocks
 * the submission, and the operator would trust the friendlier one.
 *
 * The map is the round: one cell per query, coloured by state. At 24 queries it
 * fits on one line of a 1366-wide screen, which is the point — "what still
 * needs me" should be answerable without scrolling or sorting.
 */

import { useEffect, useMemo, useState } from "react";
import { Banner, Icon, Num, StateTag } from "../components/ConsoleBits";
import { ICONS } from "../components/icons";
import { compareRisk, queryRisk } from "../riskOrder";
import { roundMapQueryPresentation } from "../roundMapPresentation";
import type { WorkspaceController } from "../useWorkspace";
import type { QueryView, RoundCounts } from "../workspaceTypes";

type Filter =
  | "all"
  | "needs_work"
  | "not_searched"
  | "locked_unreviewed"
  | "collision"
  | "qa"
  | "trake"
  | "non_standard"
  | "in_pack";

const FILTERS: { id: Filter; label: string; hint: string }[] = [
  { id: "all", label: "Tất cả", hint: "every query in the round" },
  {
    id: "needs_work",
    label: "Còn việc",
    hint: "anything not yet REVIEWED — the working set for the evening",
  },
  {
    id: "not_searched",
    label: "Chưa search",
    hint: "no machine result at all yet",
  },
  {
    id: "locked_unreviewed",
    label: "Đã LOCK, chưa duyệt",
    hint: "has a machine answer nobody has confirmed — the most dangerous state to leave",
  },
  {
    id: "collision",
    label: "Va chạm",
    hint: "still submits a duplicate identity",
  },
  { id: "qa", label: "Q&A hở", hint: "answer missing or stale" },
  { id: "trake", label: "TRAKE sai", hint: "a row's tuple width is wrong" },
  {
    id: "non_standard",
    label: "NON-STANDARD",
    hint: "debug lock or a non-baseline profile — can never enter an official pack",
  },
  { id: "in_pack", label: "Trong pack", hint: "picked for the submission" },
];

function matches(query: QueryView, filter: Filter): boolean {
  switch (filter) {
    case "all":
      return true;
    case "needs_work":
      return query.state !== "reviewed" && query.state !== "ready";
    case "not_searched":
      return query.state === "not_searched" || query.state === "search_failed";
    case "locked_unreviewed":
      return query.locked && !query.human_review_confirmed;
    case "collision":
      return query.blockers.some((b) => b.code === "collision");
    case "qa":
      return query.query_type === "qa" && query.qa_status !== "ok";
    case "trake":
      return query.query_type === "trake" && query.trake_problems.length > 0;
    case "non_standard":
      return (
        query.badges.includes("NON-STANDARD") ||
        query.badges.includes("DEGRADED")
      );
    case "in_pack":
      return query.in_pack;
    default:
      return true;
  }
}

/** The twelve numbers. `work` marks the ones that are a to-do, not a total. */
function metrics(
  counts: RoundCounts,
): { label: string; value: number; work: boolean; hint: string }[] {
  return [
    {
      label: "query",
      value: counts.total,
      work: false,
      hint: "queries in this round",
    },
    {
      label: "chưa search",
      value: counts.not_searched,
      work: counts.not_searched > 0,
      hint: "no machine result yet",
    },
    {
      label: "search hỏng",
      value: counts.search_failed,
      work: counts.search_failed > 0,
      hint: "retrieval raised an error",
    },
    {
      label: "có kết quả máy",
      value: counts.machine_result,
      work: false,
      hint: "searched, all required arms answered, not locked yet",
    },
    {
      label: "degraded",
      value: counts.machine_result_degraded,
      work: counts.machine_result_degraded > 0,
      hint: "at least one required arm failed — normal LOCK is blocked, search again",
    },
    {
      label: "đã LOCK chưa duyệt",
      value: counts.locked_unreviewed,
      work: counts.locked_unreviewed > 0,
      hint: "a machine answer nobody has confirmed",
    },
    {
      label: "cần duyệt",
      value: counts.needs_review,
      work: counts.needs_review > 0,
      hint: "locked and open — the working set",
    },
    {
      label: "đã duyệt",
      value: counts.reviewed,
      work: false,
      hint: "a person confirmed it",
    },
    {
      label: "slot phí",
      value: counts.unresolved_collisions,
      work: counts.unresolved_collisions > 0,
      hint: "wasted slots across the round — two ranks answering with one identity",
    },
    {
      label: "Q&A hở",
      value: counts.qa_missing_or_stale,
      work: counts.qa_missing_or_stale > 0,
      hint: "an answer that is missing, or bound to an identity that has since moved",
    },
    {
      label: "TRAKE sai",
      value: counts.trake_invalid,
      work: counts.trake_invalid > 0,
      hint: "a row whose tuple width is not n_events",
    },
    {
      label: "trong pack",
      value: counts.in_pack,
      work: false,
      hint: "picked for the submission",
    },
  ];
}

export default function OverviewScreen({
  ctrl,
  onOpen,
}: {
  ctrl: WorkspaceController;
  onOpen: (queryId: string) => void;
}) {
  const { view } = ctrl;
  const [filter, setFilter] = useState<Filter>("needs_work");
  const [now, setNow] = useState(0);
  const [deadline, setDeadline] = useState("");

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  const rows = useMemo(
    () =>
      view
        ? view.queries
            .filter((query) => matches(query, filter))
            .slice()
            .sort(compareRisk)
        : [],
    [view, filter],
  );

  if (!view) return null;
  const counts = view.counts;
  const unreviewed = view.queries.filter(
    (query) => !query.human_review_confirmed,
  ).length;
  const remainingMs = deadline
    ? Math.max(0, new Date(deadline).getTime() - now)
    : 0;
  const perQueryMinutes = unreviewed ? remainingMs / 60_000 / unreviewed : 0;
  const hh = Math.floor(remainingMs / 3_600_000);
  const mm = Math.floor((remainingMs % 3_600_000) / 60_000);
  const ss = Math.floor((remainingMs % 60_000) / 1000);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div className="aic-card">
        <div style={{ display: "flex", gap: 8, alignItems: "baseline" }}>
          <span className="aic-card-title">{view.name}</span>
          <span
            className="mono"
            style={{ fontSize: 11, color: "var(--color-neutral-500)" }}
          >
            {view.workspace_id} · revision {view.revision} · lưu lúc{" "}
            {view.updated_at.slice(0, 19).replace("T", " ")}
          </span>
        </div>
        <div
          style={{
            display: "flex",
            gap: 10,
            alignItems: "flex-end",
            flexWrap: "wrap",
          }}
        >
          <div className="aic-field" style={{ width: 210 }}>
            <label htmlFor="aic-review-deadline">Hạn chót duyệt</label>
            <input
              id="aic-review-deadline"
              className="aic-input mono"
              type="datetime-local"
              value={deadline}
              onChange={(event) => {
                setDeadline(event.target.value);
                window.localStorage.setItem(
                  "aic-review-deadline",
                  event.target.value,
                );
              }}
            />
          </div>
          <span className="mono" style={{ color: "var(--color-accent-200)" }}>
            còn {String(hh).padStart(2, "0")}:{String(mm).padStart(2, "0")}:
            {String(ss).padStart(2, "0")} · {perQueryMinutes.toFixed(1)}{" "}
            phút/query chưa duyệt
          </span>
        </div>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(104px, 1fr))",
            gap: 8,
          }}
        >
          {metrics(counts).map((metric) => (
            <div
              key={metric.label}
              className="aic-metric"
              data-work={metric.work}
              title={metric.hint}
            >
              <span className="aic-metric-value">
                <Num value={metric.value} />
              </span>
              <span className="aic-metric-label">{metric.label}</span>
            </div>
          ))}
        </div>
      </div>

      {counts.non_standard > 0 && (
        <Banner>
          <strong>{counts.non_standard} query NON-STANDARD</strong> — sinh từ
          Debug LOCK hoặc một profile khác baseline. Chúng không bao giờ vào
          được pack official; chỉ Discard lock rồi Search lại bằng profile của
          vòng mới đưa được trở lại.
        </Banner>
      )}

      <div className="aic-card">
        <div className="aic-kicker aic-map-heading">
          Bản đồ vòng — {view.queries.length} query
        </div>
        <div className="aic-map">
          {view.queries.map((query) => {
            const presentation = roundMapQueryPresentation(query);
            const selected = query.query_id === ctrl.selectedId;
            const completed =
              query.state === "reviewed" || query.state === "ready";
            const warning =
              query.state === "search_failed" ||
              query.state === "machine_result_degraded";

            return (
              <button
                key={query.query_id}
                type="button"
                className="aic-map-cell"
                data-state={query.state}
                data-selected={selected}
                data-type={query.query_type}
                aria-current={selected ? "true" : undefined}
                aria-label={presentation.ariaLabel}
                onClick={() => onOpen(query.query_id)}
                title={presentation.title}
              >
                <span className="aic-map-id">{presentation.label}</span>
                <span className="aic-map-meta" aria-hidden="true">
                  <span className="aic-map-type" data-type={query.query_type}>
                    {presentation.typeLabel}
                  </span>
                  <span className="aic-map-state" data-state={query.state}>
                    {completed ? (
                      <Icon path={ICONS.check} size={9} />
                    ) : warning ? (
                      "!"
                    ) : (
                      <span className="aic-map-state-dot" />
                    )}
                  </span>
                </span>
                {query.in_pack && (
                  <span className="aic-map-pack" aria-hidden="true">
                    <Icon path={ICONS.package} size={10} />
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      <div
        style={{
          display: "flex",
          gap: 6,
          flexWrap: "wrap",
          alignItems: "center",
        }}
      >
        {FILTERS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={
              filter === item.id
                ? "aic-btn aic-btn-sm aic-btn-primary"
                : "aic-btn aic-btn-sm"
            }
            onClick={() => setFilter(item.id)}
            title={item.hint}
          >
            {item.label}
          </button>
        ))}
        <span
          style={{
            fontSize: 11,
            color: "var(--color-neutral-500)",
            marginLeft: "auto",
          }}
        >
          <Num value={rows.length} /> / {view.queries.length} query
        </span>
      </div>

      <div className="aic-card" style={{ padding: 0 }}>
        <table className="aic-table">
          <thead>
            <tr>
              <th style={{ width: 168 }}>Query</th>
              <th style={{ width: 62 }}>Loại</th>
              <th style={{ width: 132 }}>Trạng thái</th>
              <th style={{ width: 170 }}>Ưu tiên rủi ro</th>
              <th style={{ width: 54 }}>Slot</th>
              <th>Việc còn lại</th>
              <th style={{ width: 150 }}>Badge</th>
              <th style={{ width: 58 }}>Pack</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((query) => (
              <tr
                key={query.query_id}
                data-focused={query.query_id === ctrl.selectedId}
                style={{ cursor: "pointer" }}
                onClick={() => onOpen(query.query_id)}
              >
                <td className="mono">{query.query_id}</td>
                <td className="mono">{query.query_type.toUpperCase()}</td>
                <td>
                  <StateTag state={query.state} />
                </td>
                <td style={{ color: "var(--color-accent-200)", fontSize: 11 }}>
                  {queryRisk(query).reasons.join(" · ") || "thấp"}
                </td>
                <td className="mono">
                  {query.slots.filter((s) => !s.removed).length}
                </td>
                <td style={{ color: "var(--color-neutral-400)" }}>
                  {query.blockers.length === 0
                    ? query.human_review_confirmed
                      ? "—"
                      : "chờ đánh dấu REVIEWED"
                    : query.blockers
                        .map((blocker) => blocker.message)
                        .join(" · ")}
                </td>
                <td>
                  <span
                    style={{ display: "inline-flex", gap: 4, flexWrap: "wrap" }}
                  >
                    {query.badges
                      .filter((badge) => badge !== "LOCKED")
                      .map((badge) => (
                        <span key={badge} className="aic-tag aic-tag-outline">
                          {badge}
                        </span>
                      ))}
                  </span>
                </td>
                <td>
                  {query.in_pack ? <Icon path={ICONS.package} size={13} /> : ""}
                </td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr>
                <td colSpan={8} style={{ color: "var(--color-neutral-500)" }}>
                  Không có query nào khớp bộ lọc này.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
