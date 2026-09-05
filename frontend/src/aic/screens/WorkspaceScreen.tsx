/**
 * 3a — Round Workspace: getting BTC's queries into the round.
 *
 * Two intake paths, and after the query exists they are the same query: paste
 * the text, or drop the `.txt` files BTC shipped. Neither is a prerequisite for
 * the other, and there is exactly one Search path behind both.
 *
 * The distinction the form keeps is between **BTC source** — verbatim, frozen
 * once saved, and the thing that stays on screen during review — and **search
 * text**, which is what retrieval receives and which stays editable right up
 * until Machine LOCK. Conflating them is how a query gets quietly reworded
 * between what was asked and what was answered.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Badge,
  BlockedButton,
  Icon,
  Kicker,
  Num,
  StateTag,
} from "../components/ConsoleBits";
import BatchSearchPanel from "../components/BatchSearchPanel";
import { ICONS } from "../components/icons";
import type { AicQueryType } from "../types";
import type { WorkspaceController } from "../useWorkspace";
import { listWorkspaces } from "../workspaceApi";
import type {
  ImportVerdict,
  QueryView,
  WorkspaceSummary,
} from "../workspaceTypes";

const TYPES: AicQueryType[] = ["kis", "qa", "trake"];

/** BTC has shipped both `E1: …` and `E1 …`; accept either without changing text. */
function parseEventLines(raw: string): string[] {
  return raw
    .split("\n")
    .map((line) => line.replace(/^\s*E\d+\s*:?\s*/i, "").trim())
    .filter((line) => line !== "");
}

function shortState(query: QueryView): string {
  if (query.state === "search_failed") return query.search_error.slice(0, 60);
  if (query.locked && !query.human_review_confirmed)
    return "LOCKED · nobody has reviewed it";
  if (query.duplicate_slots > 0)
    return `${query.duplicate_slots} wasted slot(s)`;
  if (query.qa_status === "stale") return "Q&A_STALE";
  if (query.qa_status === "missing" && query.locked) return "answer missing";
  if (query.trake_problems.length > 0)
    return query.trake_problems[0].slice(0, 60);
  if (query.state === "machine_result_degraded") {
    const arms = query.search_meta.arms ?? [];
    return `${arms.filter((a) => a.ok).length}/${arms.length} arms`;
  }
  return "";
}

/**
 * What the console shows before a round exists.
 *
 * Not a nicety: without it the first thing an operator ever sees is an empty
 * screen with no way forward, and the fallback becomes the CLI — which is
 * precisely what the console is here to stop being mandatory.
 *
 * A workspace that cannot be read is listed anyway, with its error. Hiding it
 * would present a round that exists on disk as one that never happened.
 */
export function WorkspaceChooser({
  ctrl,
  onBack,
  onOpened,
}: {
  ctrl: WorkspaceController;
  onBack?: () => void;
  onOpened?: () => void;
}) {
  const [name, setName] = useState("");
  const [rounds, setRounds] = useState<WorkspaceSummary[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    listWorkspaces()
      .then((list) => {
        if (!cancelled) setRounds(list);
      })
      .catch((err: unknown) => {
        if (!cancelled)
          setError((err as Error)?.message ?? "could not list workspaces");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div
      style={{
        display: "flex",
        gap: 12,
        alignItems: "flex-start",
        flexWrap: "wrap",
      }}
    >
      <div className="aic-card" style={{ flex: "1 1 320px", minWidth: 300 }}>
        <div className="aic-card-title">Mở một Round Workspace</div>
        <div style={{ fontSize: 12, color: "var(--color-neutral-400)" }}>
          Round Workspace là chỗ duy nhất giữ trạng thái vòng thi, và nó nằm
          trên đĩa ở phía server (<span className="mono">runs/workspaces/</span>
          ). Đóng trình duyệt, khởi động lại backend, hay đổi máy đều không mất
          — nên không thao tác nào phải làm lại từ đầu.
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "flex-end" }}>
          <div className="aic-field" style={{ flex: 1 }}>
            <label htmlFor="aic-ws-name">Tên vòng</label>
            <input
              id="aic-ws-name"
              className="aic-input"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Vòng sơ loại 2026 — buổi 1"
            />
          </div>
          <BlockedButton
            variant="primary"
            blockedReason=""
            onClick={async () => {
              if (await ctrl.createWorkspace(name.trim() || "Round")) onOpened?.();
            }}
          >
            Tạo round mới
          </BlockedButton>
          {onBack && (
            <BlockedButton blockedReason="" onClick={onBack}>
              Quay lại
            </BlockedButton>
          )}
        </div>
        {error && (
          <div style={{ fontSize: 11, color: "var(--color-accent-200)" }}>
            Không đọc được danh sách round: {error}
          </div>
        )}
      </div>

      <div
        className="aic-card"
        style={{ flex: "1 1 320px", minWidth: 300, padding: 0 }}
      >
        <div style={{ padding: "10px 12px" }}>
          <span className="aic-card-title">Round đã có trên server</span>
        </div>
        <table className="aic-table">
          <thead>
            <tr>
              <th>Round</th>
              <th style={{ width: 62 }}>Query</th>
              <th style={{ width: 128 }}>Sửa lần cuối</th>
              <th style={{ width: 62 }} />
            </tr>
          </thead>
          <tbody>
            {(rounds ?? []).map((round) => (
              <tr key={round.workspace_id}>
                <td>
                  <div>{round.name || round.workspace_id}</div>
                  <div
                    className="mono"
                    style={{ fontSize: 10, color: "var(--color-neutral-500)" }}
                  >
                    {round.workspace_id}
                    {!round.readable && ` · ${round.error}`}
                  </div>
                </td>
                <td className="mono">{round.readable ? round.queries : "—"}</td>
                <td className="mono" style={{ fontSize: 10 }}>
                  {round.updated_at.slice(0, 16).replace("T", " ")}
                </td>
                <td>
                  <BlockedButton
                    small
                    blockedReason={
                      round.readable
                        ? ""
                        : "this workspace could not be read — it is listed so it is not silently lost, but it cannot be opened"
                    }
                    onClick={async () => {
                      if (await ctrl.openWorkspace(round.workspace_id)) onOpened?.();
                    }}
                  >
                    Mở
                  </BlockedButton>
                </td>
              </tr>
            ))}
            {rounds !== null && rounds.length === 0 && (
              <tr>
                <td colSpan={4} style={{ color: "var(--color-neutral-500)" }}>
                  Chưa có round nào trên server.
                </td>
              </tr>
            )}
            {rounds === null && !error && (
              <tr>
                <td colSpan={4} style={{ color: "var(--color-neutral-500)" }}>
                  đang đọc…
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function WorkspaceScreen({
  ctrl,
  onOpen,
  onWorkspaceList,
}: {
  ctrl: WorkspaceController;
  /** Selecting a query here is also how an operator gets to its review screen. */
  onOpen: (queryId: string) => void;
  onWorkspaceList: () => void;
}) {
  const { view } = ctrl;
  const [queryId, setQueryId] = useState("");
  const [queryType, setQueryType] = useState<AicQueryType>("kis");
  const [sourceText, setSourceText] = useState("");
  const [searchVi, setSearchVi] = useState("");
  const [searchEn, setSearchEn] = useState("");
  const [eventsText, setEventsText] = useState("");
  const [eventsEnText, setEventsEnText] = useState("");
  const [replaceExisting, setReplaceExisting] = useState(false);
  const [importVerdicts, setImportVerdicts] = useState<ImportVerdict[] | null>(
    null,
  );
  const [importFiles, setImportFiles] = useState<
    { filename: string; content: string }[]
  >([]);
  const [importNote, setImportNote] = useState("");
  const fileRef = useRef<HTMLInputElement | null>(null);

  const profile = view?.config_snapshot.retrieval_profile;
  const events = useMemo(() => parseEventLines(eventsText), [eventsText]);
  const eventsEn = useMemo(() => parseEventLines(eventsEnText), [eventsEnText]);

  const savePaste = useCallback(async () => {
    if (!queryId.trim()) return;
    const source = sourceText.trim() || searchVi.trim();
    const next = await ctrl.createQuery({
      queryId: queryId.trim(),
      queryType,
      btcSourceText: source,
      searchTextVi: searchVi.trim() || source,
      searchTextEn: searchEn.trim(),
      events: queryType === "trake" ? events : [],
      eventsEn: queryType === "trake" ? eventsEn : [],
      onConflict: replaceExisting ? "replace" : "reject",
    });
    if (next) {
      setQueryId("");
      setSourceText("");
      setSearchVi("");
      setSearchEn("");
      setEventsText("");
      setEventsEnText("");
      setReplaceExisting(false);
    }
  }, [
    ctrl,
    queryId,
    queryType,
    sourceText,
    searchVi,
    searchEn,
    events,
    eventsEn,
    replaceExisting,
  ]);

  /**
   * Read dropped files as UTF-8 and ask the server for a verdict on each.
   *
   * `readAsText(file, "utf-8")` is where a non-UTF-8 file fails, so the code
   * reported here is the same `ENCODING_ERROR` the server would have used —
   * one vocabulary regardless of which side noticed.
   */
  const readFiles = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0 || !view) return;
      const payload: { filename: string; content: string }[] = [];
      const local: ImportVerdict[] = [];
      for (const file of Array.from(files)) {
        try {
          const text = await file.text();
          if (text.includes("�")) {
            local.push({
              filename: file.name,
              ok: false,
              code: "ENCODING_ERROR",
              message:
                "not valid UTF-8 — a Vietnamese query read with replacement characters is a " +
                "different query, so it is refused rather than imported damaged",
              query_id: "",
              query_type: "",
              n_events: 0,
              preview: "",
              conflict: "",
            });
            continue;
          }
          payload.push({ filename: file.name, content: text });
        } catch {
          local.push({
            filename: file.name,
            ok: false,
            code: "ENCODING_ERROR",
            message: "the file could not be read as text",
            query_id: "",
            query_type: "",
            n_events: 0,
            preview: "",
            conflict: "",
          });
        }
      }
      setImportFiles(payload);
      const result = await ctrl.importFiles(payload, { commit: false });
      setImportVerdicts(
        [...(result?.verdicts ?? []), ...local].sort((a, b) =>
          a.filename.localeCompare(b.filename),
        ),
      );
      setImportNote("");
    },
    [ctrl, view],
  );

  const commitImport = useCallback(
    async (replace: string[]) => {
      const result = await ctrl.importFiles(importFiles, {
        commit: true,
        replace,
      });
      if (!result) return;
      setImportNote(
        `imported ${result.imported.length}` +
          (result.replaced.length
            ? ` · replaced ${result.replaced.length}`
            : "") +
          (result.rejected ? ` · ${result.rejected} left unresolved` : ""),
      );
      setImportVerdicts(result.verdicts);
      setImportFiles([]);
      if (fileRef.current) fileRef.current.value = "";
    },
    [ctrl, importFiles],
  );

  if (!view) return <WorkspaceChooser ctrl={ctrl} />;

  const okCount = (importVerdicts ?? []).filter((v) => v.ok).length;
  const replaceable = (importVerdicts ?? [])
    .filter((v) => v.conflict === "exists")
    .map((v) => v.query_id);

  return (
    <div className="aic-round-layout">
      {/* left: intake */}
      <div
        style={{
          flex: "1 1 0",
          minWidth: 0,
          display: "flex",
          flexDirection: "column",
          gap: 12,
        }}
      >
        <div className="aic-card">
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span className="aic-card-title">Dán đề bài BTC</span>
            <span style={{ fontSize: 11, color: "var(--color-neutral-500)" }}>
              không cần file nào — đây là đường chính
            </span>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "flex-end" }}>
            <div className="aic-field" style={{ width: 220 }}>
              <label htmlFor="aic-qid">Query ID</label>
              <input
                id="aic-qid"
                className="aic-input mono"
                value={queryId}
                onChange={(e) => setQueryId(e.target.value)}
                placeholder="query-p1-2-kis"
              />
            </div>
            <div className="aic-field">
              <label htmlFor="aic-qtype">Loại</label>
              <div className="aic-seg" id="aic-qtype">
                {TYPES.map((type) => (
                  <button
                    key={type}
                    type="button"
                    aria-pressed={queryType === type}
                    onClick={() => setQueryType(type)}
                  >
                    {type.toUpperCase()}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="aic-field">
            <label htmlFor="aic-src">
              BTC source — nguyên văn, khoá lại sau khi lưu
            </label>
            <textarea
              id="aic-src"
              className="aic-input"
              rows={3}
              value={sourceText}
              onChange={(e) => {
                setSourceText(e.target.value);
                if (!searchVi.trim()) setSearchVi(e.target.value);
              }}
              placeholder="Dán đề bài ở đây…"
            />
          </div>

          {queryType === "trake" ? (
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <div className="aic-field" style={{ flex: "1 1 320px" }}>
                <label htmlFor="aic-events">
                  Sự kiện VI — mỗi dòng một khoảnh khắc (
                  <span className="mono">n_events = {events.length}</span>)
                </label>
                <textarea
                  id="aic-events"
                  className="aic-input mono"
                  rows={4}
                  value={eventsText}
                  onChange={(e) => setEventsText(e.target.value)}
                  placeholder={"E1 khoảnh khắc đầu tiên…\nE2 …"}
                />
              </div>
              <div className="aic-field" style={{ flex: "1 1 320px" }}>
                <label htmlFor="aic-events-en">Sự kiện EN — cùng số dòng</label>
                <textarea
                  id="aic-events-en"
                  className="aic-input mono"
                  rows={4}
                  value={eventsEnText}
                  onChange={(e) => setEventsEnText(e.target.value)}
                  placeholder={"E1 the first moment…\nE2 …"}
                />
              </div>
            </div>
          ) : (
            <div style={{ display: "flex", gap: 8 }}>
              <div className="aic-field" style={{ flex: 1 }}>
                <label htmlFor="aic-vi">Search VI</label>
                <textarea
                  id="aic-vi"
                  className="aic-input"
                  rows={2}
                  value={searchVi}
                  onChange={(e) => setSearchVi(e.target.value)}
                />
              </div>
              <div className="aic-field" style={{ flex: 1 }}>
                <label htmlFor="aic-en">
                  Search EN (tuỳ chọn — bỏ qua NMT)
                </label>
                <textarea
                  id="aic-en"
                  className="aic-input"
                  rows={2}
                  value={searchEn}
                  onChange={(e) => setSearchEn(e.target.value)}
                />
              </div>
            </div>
          )}

          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <BlockedButton
              variant="primary"
              blockedReason={
                !queryId.trim()
                  ? "a query needs an id — BTC's own file stem is the safest one"
                  : queryType === "trake" && events.length === 0
                    ? "a TRAKE query needs at least one event line"
                    : queryType === "trake" &&
                        eventsEn.length > 0 &&
                        eventsEn.length !== events.length
                      ? "events EN must have the same number of lines as events VI"
                      : !sourceText.trim() && !searchVi.trim()
                        ? "paste the query text first"
                        : ""
              }
              onClick={() => void savePaste()}
            >
              Lưu vào workspace
            </BlockedButton>
            <label
              style={{
                display: "flex",
                alignItems: "center",
                gap: 6,
                fontSize: 11,
              }}
              title="Replacing an existing query is never automatic — this says it out loud."
            >
              <input
                type="checkbox"
                checked={replaceExisting}
                onChange={(e) => setReplaceExisting(e.target.checked)}
              />
              ghi đè nếu query id đã tồn tại
            </label>
          </div>
        </div>

        {/* import */}
        <div className="aic-card">
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span className="aic-card-title">Import .txt của BTC</span>
            <span style={{ fontSize: 11, color: "var(--color-neutral-500)" }}>
              <span className="mono">
                query-p&lt;phase&gt;-&lt;n&gt;-&lt;type&gt;.txt
              </span>{" "}
              · nhiều file · xem trước rồi mới nhập
            </span>
            <button
              type="button"
              className="aic-btn aic-btn-sm"
              style={{ marginLeft: "auto" }}
              onClick={() => fileRef.current?.click()}
            >
              <Icon path={ICONS.upload} size={13} /> Chọn file…
            </button>
          </div>
          <input
            ref={fileRef}
            type="file"
            accept=".txt,text/plain"
            multiple
            style={{ display: "none" }}
            onChange={(e) => void readFiles(e.target.files)}
          />
          {importNote && (
            <div style={{ fontSize: 11, color: "var(--color-accent-200)" }}>
              {importNote}
            </div>
          )}
          {importVerdicts && importVerdicts.length > 0 && (
            <>
              <div style={{ maxHeight: 260, overflow: "auto" }}>
                <table className="aic-table">
                  <thead>
                    <tr>
                      <th>File</th>
                      <th>Query</th>
                      <th>Loại</th>
                      <th>Events</th>
                      <th>Trạng thái</th>
                    </tr>
                  </thead>
                  <tbody>
                    {importVerdicts.map((v) => (
                      <tr key={v.filename}>
                        <td className="mono">{v.filename}</td>
                        <td className="mono">{v.query_id || "—"}</td>
                        <td>{v.query_type || "—"}</td>
                        <td className="mono">{v.n_events || ""}</td>
                        <td>
                          {v.ok ? (
                            <span style={{ color: "var(--color-neutral-400)" }}>
                              {v.conflict === "will_replace"
                                ? "sẽ ghi đè"
                                : "sẵn sàng"}
                              {v.preview ? ` — ${v.preview}` : ""}
                            </span>
                          ) : (
                            <span style={{ color: "var(--color-accent-200)" }}>
                              <span className="mono">{v.code}</span> —{" "}
                              {v.message}
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {importFiles.length > 0 && (
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    flexWrap: "wrap",
                  }}
                >
                  <BlockedButton
                    variant="primary"
                    blockedReason={
                      okCount === 0
                        ? "no file in this drop can be imported"
                        : ""
                    }
                    onClick={() => void commitImport([])}
                  >
                    Import {okCount} file hợp lệ
                    {importVerdicts.length - okCount > 0
                      ? `, để lại ${importVerdicts.length - okCount} lỗi`
                      : ""}
                  </BlockedButton>
                  {replaceable.length > 0 && (
                    <BlockedButton
                      blockedReason=""
                      onClick={() => void commitImport(replaceable)}
                      title="Overwrites queries that already exist here. Locked queries are never replaced this way."
                    >
                      Ghi đè {replaceable.length} query đã có
                    </BlockedButton>
                  )}
                  <span
                    style={{ fontSize: 11, color: "var(--color-neutral-500)" }}
                  >
                    File lỗi không bị bỏ im lặng — sửa bằng Copy/Paste ở trên.
                  </span>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* right: the round */}
      <div
        style={{
          width: 460,
          flex: "none",
          display: "flex",
          flexDirection: "column",
          gap: 12,
        }}
      >
        <BatchSearchPanel ctrl={ctrl} onOpen={onOpen} />

        <div className="aic-card">
          <Kicker>Retrieval profile</Kicker>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              flexWrap: "wrap",
            }}
          >
            <span className="aic-tag aic-tag-neutral">
              {profile?.name ?? "unknown"}
            </span>
            <span
              className="mono"
              style={{ fontSize: 11, color: "var(--color-neutral-400)" }}
            >
              {(profile?.arms ?? []).join(" · ")} · RRF k {profile?.k ?? "?"} ·
              top {profile?.top ?? "?"} · NMT{" "}
              {profile?.allow_nmt ? "on" : "off"}
            </span>
          </div>
          <div style={{ fontSize: 11, color: "var(--color-neutral-500)" }}>
            Read-only trong normal mode. Ranking sinh từ profile khác mang badge{" "}
            <span className="mono">NON-STANDARD</span> và không vào được pack
            official.
          </div>
        </div>

        <div className="aic-card" style={{ padding: 0, overflow: "hidden" }}>
          <div
            style={{
              padding: "10px 12px",
              display: "flex",
              alignItems: "center",
              gap: 8,
            }}
          >
            <span className="aic-card-title">Query trong round</span>
            <button
              type="button"
              className="aic-btn aic-btn-sm"
              onClick={onWorkspaceList}
              title="open another round, or start one — this one stays on disk exactly as it is"
            >
              Round khác…
            </button>
            <span
              className="mono"
              style={{ fontSize: 11, color: "var(--color-neutral-500)" }}
            >
              {view.counts.total} /{" "}
              {view.manifest_status?.binding?.expected_query_count ?? "?"} theo manifest
            </span>
          </div>
          <div style={{ maxHeight: "56vh", overflow: "auto" }}>
            <table className="aic-table">
              <thead>
                <tr>
                  <th>Query</th>
                  <th>Loại</th>
                  <th>Trạng thái</th>
                </tr>
              </thead>
              <tbody>
                {view.queries.map((query) => (
                  <tr
                    key={query.query_id}
                    style={{ cursor: "pointer" }}
                    onClick={() => onOpen(query.query_id)}
                    data-focused={ctrl.selectedId === query.query_id}
                  >
                    <td className="mono">{query.query_id}</td>
                    <td>{query.query_type}</td>
                    <td>
                      <div
                        style={{
                          display: "flex",
                          gap: 5,
                          alignItems: "center",
                          flexWrap: "wrap",
                        }}
                      >
                        <StateTag state={query.state} />
                        {query.badges
                          .filter(
                            (b) => b === "NON-STANDARD" || b === "DEGRADED",
                          )
                          .map((b) => (
                            <Badge key={b} label={b} />
                          ))}
                        {shortState(query) && (
                          <span
                            style={{
                              fontSize: 10,
                              color: "var(--color-neutral-500)",
                            }}
                          >
                            {shortState(query)}
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {view.queries.length === 0 && (
                  <tr>
                    <td
                      colSpan={3}
                      style={{ color: "var(--color-neutral-500)" }}
                    >
                      Chưa có query nào. Dán đề bài bên trái, hoặc import file
                      .txt.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="aic-card">
          <Kicker>Vòng đời</Kicker>
          <div
            style={{
              fontSize: 11,
              color: "var(--color-neutral-400)",
              lineHeight: 1.7,
            }}
          >
            <span className="mono">
              NOT_SEARCHED → MACHINE_RESULT → LOCK → NEEDS_REVIEW → REVIEWED →
              READY
            </span>
            <br />
            <strong>
              LOCK không đưa query ra khỏi hàng chờ người duyệt.
            </strong>{" "}
            Một KIS máy trả đúng vẫn là{" "}
            <span className="mono">NEEDS_REVIEW</span> cho tới khi có người bấm
            “Đánh dấu REVIEWED” — và <em>không</em> cần sửa gì để bấm được.
          </div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            <Badge label="LOCKED" />
            <Badge label="HUMAN_TOUCHED" />
            <Badge label="HUMAN_REVIEW_CONFIRMED" />
            <Badge label="NON-STANDARD" />
          </div>
          <div style={{ fontSize: 11, color: "var(--color-neutral-500)" }}>
            Đã có <Num value={view.counts.locked_unreviewed} /> query locked mà
            chưa ai duyệt.
          </div>
        </div>
      </div>
    </div>
  );
}
