/**
 * The AIC operator console — shell.
 *
 * Layout is fixed and the chrome never moves: a 56px rail of screens, a 56px
 * header that always shows *which query is open and what it asks*, a two-row
 * gate strip, the screen itself, and a 40px footer. On a competition evening
 * the operator's eyes go to the same three places every time; a layout that
 * reflows when a banner appears costs a second per query and a hundred queries
 * of confidence.
 *
 * The shell owns four things and nothing else:
 *
 * 1. **Which screen is showing.**
 * 2. **The gate strip**, computed from `gateLights` for the open query, so the
 *    reason a query cannot be packed is on screen while it is being reviewed
 *    rather than discovered at Freeze.
 * 3. **The keyboard workflow.** Every key maps to a `useWorkspace` action; none
 *    of them writes state the server does not see.
 * 4. **Connection honesty.** When the API is unreachable the header says so and
 *    the screens go read-only — a console that keeps accepting clicks into a
 *    dead socket is how an evening's decisions disappear.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import "./console.css";
import { GateChip, Icon, Num } from "./components/ConsoleBits";
import { ICONS } from "./components/icons";
import { blockingSentence, gateLights, gateScore } from "./queryGates";
import CollisionScreen from "./screens/CollisionScreen";
import LedgerScreen from "./screens/LedgerScreen";
import OverviewScreen from "./screens/OverviewScreen";
import ReviewScreen from "./screens/ReviewScreen";
import SubmissionScreen from "./screens/SubmissionScreen";
import WorkspaceScreen, { WorkspaceChooser } from "./screens/WorkspaceScreen";
import { useWorkspace } from "./useWorkspace";
import { AIC_API_BASE_URL } from "./api";
import CorpusHealthBanner from "./components/CorpusHealthBanner";
import ContestPreflightPanel from "./components/ContestPreflightPanel";

type ScreenId =
  | "workspace"
  | "review"
  | "collision"
  | "overview"
  | "ledger"
  | "submission";

const SCREENS: { id: ScreenId; label: string; icon: string; hint: string }[] = [
  {
    id: "workspace",
    label: "Round",
    icon: ICONS.list,
    hint: "1 — nhập / import query, vòng đời",
  },
  {
    id: "review",
    label: "Review",
    icon: ICONS.search,
    hint: "2 — search, LOCK, duyệt frame",
  },
  {
    id: "collision",
    label: "Va chạm",
    icon: ICONS.collision,
    hint: "3 — hai rank cùng một frame",
  },
  {
    id: "overview",
    label: "Tổng quan",
    icon: ICONS.grid,
    hint: "4 — cả vòng, còn việc gì",
  },
  {
    id: "ledger",
    label: "Sổ",
    icon: ICONS.ledger,
    hint: "5 — mọi quyết định đã ghi",
  },
  {
    id: "submission",
    label: "Nộp bài",
    icon: ICONS.package,
    hint: "6 — freeze, pack, validate",
  },
];

const HELP: [string, string][] = [
  ["1 – 6", "chuyển màn"],
  ["j / k · ↓ / ↑", "chuyển dòng đang xem"],
  ["Shift+↓ / Shift+↑", "đẩy dòng xuống / lên một bậc"],
  ["t", "đưa dòng lên rank 1"],
  ["x", "loại / khôi phục dòng"],
  ["a", "duyệt frame của máy (M)"],
  ["s", "nhận đề xuất centring (S)"],
  ["u", "rút approval"],
  ["g / G", "về đầu / cuối danh sách"],
  ["[ / ]", "query trước / sau"],
  ["?", "bật tắt bảng phím"],
];

function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as HTMLElement | null;
  if (!el) return false;
  return (
    el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.isContentEditable
  );
}

export default function AicOperatorApp() {
  const ctrl = useWorkspace();
  const [screen, setScreen] = useState<ScreenId>("workspace");
  const [showHelp, setShowHelp] = useState(false);
  const [workspaceList, setWorkspaceList] = useState(false);

  const { view, selected } = ctrl;

  const lights = useMemo(
    () =>
      selected && view
        ? gateLights(selected, {
            manifestAuthority: view.manifest_status?.authority_valid === true,
            mappedOnly: ctrl.mappedOnly,
            exportableCount: ctrl.exportable.length,
          })
        : [],
    [selected, view, ctrl.mappedOnly, ctrl.exportable.length],
  );
  const score = gateScore(lights);
  const blocking = blockingSentence(lights);

  const openQuery = useCallback(
    (queryId: string) => {
      ctrl.setSelectedId(queryId);
      setScreen("review");
    },
    [ctrl],
  );

  const stepQuery = useCallback(
    (delta: number) => {
      if (!view || view.queries.length === 0) return;
      const index = view.queries.findIndex(
        (q) => q.query_id === ctrl.selectedId,
      );
      const next =
        view.queries[
          (index + delta + view.queries.length) % view.queries.length
        ];
      if (next) ctrl.setSelectedId(next.query_id);
    },
    [view, ctrl],
  );

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.metaKey || event.ctrlKey || event.altKey) return;
      if (isTypingTarget(event.target)) return;

      const digit = Number(event.key);
      if (Number.isInteger(digit) && digit >= 1 && digit <= SCREENS.length) {
        event.preventDefault();
        setScreen(SCREENS[digit - 1].id);
        return;
      }

      switch (event.key) {
        case "?":
          event.preventDefault();
          setShowHelp((value) => !value);
          return;
        case "[":
          event.preventDefault();
          stepQuery(-1);
          return;
        case "]":
          event.preventDefault();
          stepQuery(1);
          return;
        default:
          break;
      }

      // Everything below acts on the focused row, which only exists once a
      // machine ranking has been locked into slots.
      if (
        !selected?.locked ||
        ctrl.slots.length === 0 ||
        ctrl.busy ||
        ctrl.batchSearch?.running
      )
        return;
      const last = ctrl.slots.length - 1;

      switch (event.key) {
        case "j":
        case "ArrowDown":
          event.preventDefault();
          if (event.shiftKey) ctrl.nudge(ctrl.focus, 1);
          else ctrl.setFocus(Math.min(last, ctrl.focus + 1));
          break;
        case "k":
        case "ArrowUp":
          event.preventDefault();
          if (event.shiftKey) ctrl.nudge(ctrl.focus, -1);
          else ctrl.setFocus(Math.max(0, ctrl.focus - 1));
          break;
        case "g":
          event.preventDefault();
          ctrl.setFocus(0);
          break;
        case "G":
          event.preventDefault();
          ctrl.setFocus(last);
          break;
        case "t":
          event.preventDefault();
          ctrl.promoteToTop(ctrl.focus);
          break;
        case "x":
          event.preventDefault();
          ctrl.toggleRemoved(ctrl.focus);
          break;
        case "a":
          event.preventDefault();
          ctrl.approve(ctrl.focus, "original");
          break;
        case "s":
          event.preventDefault();
          ctrl.approve(ctrl.focus, "center_suggestion");
          break;
        case "u":
          event.preventDefault();
          ctrl.unapproveSlot(ctrl.focus);
          break;
        default:
          break;
      }
    }

    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [ctrl, selected, stepQuery]);

  const counts = view?.counts;

  return (
    <div className="aic-root">
      <nav className="aic-rail" aria-label="Màn hình">
        {SCREENS.map((item, index) => (
          <button
            key={item.id}
            type="button"
            className="aic-rail-btn"
            aria-current={screen === item.id ? "page" : undefined}
            onClick={() => setScreen(item.id)}
            title={item.hint}
          >
            <Icon path={item.icon} size={18} />
            <span className="aic-rail-label">{item.label}</span>
            <span className="aic-rail-key mono">{index + 1}</span>
            {item.id === "collision" && ctrl.unresolvedCollisions > 0 && (
              <span className="aic-rail-badge">
                {ctrl.unresolvedCollisions}
              </span>
            )}
            {item.id === "overview" && counts && counts.needs_review > 0 && (
              <span className="aic-rail-badge">{counts.needs_review}</span>
            )}
          </button>
        ))}
      </nav>

      <div className="aic-main">
        <header className="aic-header">
          <button
            type="button"
            className="aic-btn aic-btn-sm aic-workspace-switch"
            disabled={Boolean(ctrl.busy || ctrl.batchSearch?.running)}
            onClick={() => setWorkspaceList(true)}
            title="Mở danh sách workspace; mọi review đã lưu vẫn ở server"
          >
            ← Tất cả workspace
          </button>
          <span className="aic-brand mono">
            AIC · {view?.name ?? "chưa mở round nào"}
          </span>
          {selected ? (
            <>
              <span className="mono aic-tag aic-tag-neutral">
                {selected.query_id}
              </span>
              <span className="aic-tag aic-tag-accent">
                {selected.query_type.toUpperCase()}
              </span>
              {screen === "review" ? (
                <span className="aic-header-query aic-muted">
                  Query đầy đủ được ghim trong vùng Review
                </span>
              ) : (
                <span
                  className="aic-header-query"
                  title={selected.btc_source_text}
                >
                  {selected.btc_source_text}
                </span>
              )}
            </>
          ) : (
            <span
              className="aic-header-query"
              style={{ color: "var(--color-neutral-500)" }}
            >
              Chưa chọn query — mở màn Round để dán hoặc import đề bài.
            </span>
          )}
          <button
            type="button"
            className="aic-btn aic-btn-sm"
            onClick={() => stepQuery(-1)}
            title="query trước ([)"
            disabled={!view || view.queries.length < 2}
          >
            ‹
          </button>
          <button
            type="button"
            className="aic-btn aic-btn-sm"
            onClick={() => stepQuery(1)}
            title="query sau (])"
            disabled={!view || view.queries.length < 2}
          >
            ›
          </button>
          <input
            className="aic-input aic-operator-input"
            value={ctrl.operatorName}
            onChange={(e) => ctrl.setOperatorName(e.target.value)}
            placeholder="tên người vận hành"
            title="ghi kèm mọi dòng trong sổ quyết định"
          />
          {ctrl.busy && (
            <span className="aic-busy">
              <span className="aic-spin" /> {ctrl.busy}…
            </span>
          )}
        </header>

        <div className="aic-gate">
          <ContestPreflightPanel />
          <CorpusHealthBanner />
          <div className="aic-gate-row">
            {selected?.locked ? (
              <>
                <span className="aic-gate-label">Gate</span>
                <span
                  className="mono"
                  style={{ fontSize: 12, color: "var(--color-accent-200)" }}
                >
                  {score.passed} / {score.applicable}
                </span>
                {lights
                  .filter((light) => light.state !== "pass")
                  .map((light) => (
                    <GateChip
                      key={light.id}
                      state={light.state}
                      title={light.detail}
                    >
                      {light.label}
                    </GateChip>
                  ))}
                {lights.some((light) => light.state === "pass") && (
                  <details className="aic-inline-details">
                    <summary>Gate đã qua</summary>
                    <span className="aic-inline-gates">
                      {lights
                        .filter((light) => light.state === "pass")
                        .map((light) => (
                          <GateChip
                            key={light.id}
                            state={light.state}
                            title={light.detail}
                          >
                            {light.label}
                          </GateChip>
                        ))}
                    </span>
                  </details>
                )}
              </>
            ) : (
              <>
                <span className="aic-gate-label">Vòng</span>
                {counts ? (
                  <>
                    <span className="aic-chip aic-chip-na">
                      <Num value={counts.total} /> query
                    </span>
                    <span
                      className={
                        counts.not_searched
                          ? "aic-chip aic-chip-blocked"
                          : "aic-chip"
                      }
                    >
                      chưa search <Num value={counts.not_searched} />
                    </span>
                    <span
                      className={
                        counts.locked_unreviewed
                          ? "aic-chip aic-chip-blocked"
                          : "aic-chip"
                      }
                    >
                      LOCK chưa duyệt <Num value={counts.locked_unreviewed} />
                    </span>
                    <span className="aic-chip aic-chip-na">
                      Đã review <Num value={counts.confirmed_review_count} />/{" "}
                      <Num value={counts.total} />
                    </span>
                    <span className="aic-chip aic-chip-na">
                      Ready <Num value={counts.ready} />/{" "}
                      <Num value={counts.total} />
                    </span>
                    <span className="aic-chip aic-chip-na">
                      trong pack <Num value={counts.in_pack} />
                    </span>
                  </>
                ) : (
                  <span
                    style={{ fontSize: 12, color: "var(--color-neutral-500)" }}
                  >
                    Chưa mở Round Workspace nào.
                  </span>
                )}
              </>
            )}
            <span className="aic-gate-tail mono">
              {ctrl.mappedOnly === null
                ? "mapped-only UNKNOWN"
                : ctrl.mappedOnly
                  ? "mapped-only"
                  : "decoded cho phép"}
              {view?.freeze ? ` · freeze rev ${view.freeze.revision}` : ""}
              {view?.submission?.upload_ready ? " · UPLOAD-READY" : ""}
            </span>
          </div>
          <div className="aic-gate-row">
            {ctrl.error ? (
              <span className="aic-gate-error">
                <span className="aic-dot" /> {ctrl.error}
                <button
                  type="button"
                  className="aic-btn aic-btn-sm"
                  onClick={() => ctrl.setError("")}
                >
                  bỏ qua
                </button>
              </span>
            ) : ctrl.offline ? (
              <span className="aic-gate-error">
                <span className="aic-dot" /> Mất kết nối backend (
                {AIC_API_BASE_URL}). Màn hình đang ở chế độ chỉ đọc — không thao
                tác cho tới khi kết nối lại.
                <button
                  type="button"
                  className="aic-btn aic-btn-sm"
                  onClick={() => void ctrl.refresh(ctrl.workspaceId)}
                >
                  thử lại
                </button>
              </span>
            ) : selected?.locked && blocking ? (
              <span style={{ fontSize: 12, color: "var(--color-neutral-400)" }}>
                Chưa vào pack được: {blocking}
              </span>
            ) : (
              <span style={{ fontSize: 12, color: "var(--color-neutral-500)" }}>
                Gate cuối cùng vẫn là server:{" "}
                <span className="mono">/api/aic/export</span> chạy validator
                official, coverage và provenance trước khi trả lời.
              </span>
            )}
          </div>
        </div>

        <main className="aic-content">
          {workspaceList ? (
            <WorkspaceChooser
              ctrl={ctrl}
              onBack={() => setWorkspaceList(false)}
              onOpened={() => {
                setWorkspaceList(false);
                setScreen("workspace");
              }}
            />
          ) : (
            <>
              {screen === "workspace" && (
                <WorkspaceScreen
                  ctrl={ctrl}
                  onOpen={openQuery}
                  onWorkspaceList={() => setWorkspaceList(true)}
                />
              )}
              {screen === "review" && <ReviewScreen ctrl={ctrl} />}
              {screen === "collision" && <CollisionScreen ctrl={ctrl} />}
              {screen === "overview" && (
                <OverviewScreen ctrl={ctrl} onOpen={openQuery} />
              )}
              {screen === "ledger" && <LedgerScreen ctrl={ctrl} />}
              {screen === "submission" && <SubmissionScreen ctrl={ctrl} />}
            </>
          )}

          {showHelp && (
            <div className="aic-card" style={{ marginTop: 12 }}>
              <div className="aic-card-title">Phím tắt</div>
              <table className="aic-table">
                <tbody>
                  {HELP.map(([key, what]) => (
                    <tr key={key}>
                      <td className="mono" style={{ width: 160 }}>
                        {key}
                      </td>
                      <td style={{ color: "var(--color-neutral-400)" }}>
                        {what}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </main>

        <footer className="aic-footer">
          <span className="mono">{view?.workspace_id ?? "—"}</span>
          <span className="mono">rev {view?.revision ?? 0}</span>
          <span className="mono">{AIC_API_BASE_URL}</span>
          <span style={{ marginLeft: "auto" }}>
            Round Workspace nằm trên đĩa ở phía server; trình duyệt chỉ giữ tuỳ
            chọn hiển thị và một bản cache phòng khi mất kết nối.
          </span>
          <button
            type="button"
            className="aic-btn aic-btn-sm"
            onClick={() => setShowHelp((v) => !v)}
          >
            ? phím tắt
          </button>
        </footer>
      </div>
    </div>
  );
}
