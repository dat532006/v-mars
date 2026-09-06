/**
 * 3b–3e — one query, from what the engine said to "I stand behind this".
 *
 * The screen changes shape at the lock, and the change is the point:
 *
 * - **before** — `MACHINE_RESULT`, a read-only table and one button. A degraded
 *   run cannot be locked here at all; the primary action becomes *Search again*
 *   and the escape hatch is labelled, because a ranking fused from two of three
 *   arms looks exactly like a complete one for the rest of the night.
 * - **after** — the three-value table and the panels the query type calls for:
 *   an answer bound to rank 1's identity for Q&A, a tuple editor for TRAKE.
 *   The gate strip itself lives in the shell, where it stays on screen while
 *   the operator is on the collision or overview tab.
 *
 * "Mark REVIEWED" is available on a query nobody has edited. A KIS the engine
 * answered correctly needs no mutation, and demanding one would teach operators
 * to click something at random to turn a gate green.
 */

import { useState } from "react";
import {
  Badge,
  Banner,
  BlockedButton,
  Icon,
  Num,
  StateTag,
  Thumb,
} from "../components/ConsoleBits";
import { ICONS } from "../components/icons";
import ReviewTable, { MachineTable } from "../components/ReviewTable";
import QuerySubmissionPanel from "../components/QuerySubmissionPanel";
import QueryReviewNotes from "../components/QueryReviewNotes";
import { armPresentation } from "../armPresentation";
import { qaReviewFrame } from "../qaReviewFrame";
import { exportFrameId, exportVideoId } from "../reviewFrame";
import type { WorkspaceController } from "../useWorkspace";
import type { QueryView } from "../workspaceTypes";

function ArmStrip({ query }: { query: QueryView }) {
  const arms = query.search_meta.arms ?? [];
  if (arms.length === 0) return null;
  const degraded = query.search_meta.degraded;
  return (
    <div
      style={{
        display: "flex",
        gap: 8,
        alignItems: "center",
        flexWrap: "wrap",
      }}
    >
      {arms.map((arm) => {
        const presentation = armPresentation(arm);
        return (
          <span
            key={arm.name}
            style={{ display: "inline-flex", alignItems: "center", gap: 5 }}
          >
            <span
              className={arm.ok ? "aic-chip" : "aic-chip aic-chip-blocked"}
              title={presentation.title}
              style={
                presentation.severity === "WARNING"
                  ? { borderColor: "var(--color-warning, #d69e2e)" }
                  : undefined
              }
            >
              {!arm.ok && <span className="aic-dot" />}
              <span className="mono">{arm.name}</span>
              <span style={{ color: "var(--color-neutral-500)" }}>
                {presentation.summary}
              </span>
            </span>
            {presentation.warnings.length > 0 && (
              <details
                className="aic-inline-details"
                title={presentation.title}
                style={{ maxWidth: 420 }}
              >
                <summary>{arm.name} ⚠</summary>
                <div
                  role="note"
                  style={{
                    maxHeight: 112,
                    overflow: "auto",
                    overflowWrap: "anywhere",
                  }}
                >
                  {presentation.warnings.map((warning, index) => (
                    <div key={`${arm.name}-warning-${index}`}>{warning}</div>
                  ))}
                </div>
              </details>
            )}
          </span>
        );
      })}
      {degraded && (
        <span
          className="aic-chip aic-chip-blocked"
          title="at least one arm failed"
        >
          <span className="aic-dot" />
          DEGRADED — fused từ {arms.filter((a) => a.ok).length}/{arms.length}{" "}
          arm
        </span>
      )}
      <span
        style={{ fontSize: 11, color: "var(--color-neutral-500)" }}
        className="mono"
      >
        {query.search_meta.elapsed_ms ?? 0} ms · snapshot{" "}
        {(query.search_meta.snapshot_id ?? "").slice(0, 12)}…
      </span>
    </div>
  );
}

function QaPanel({
  ctrl,
  query,
}: {
  ctrl: WorkspaceController;
  query: QueryView;
}) {
  const [draft, setDraft] = useState(query.answer);
  const rank1 = qaReviewFrame(query);
  const identity = rank1
    ? `${exportVideoId(rank1)} / ${exportFrameId(rank1)}`
    : "chưa có rank 1";
  const confirmation = query.answer_confirmation;

  return (
    <div className="aic-card">
      <div style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div className="aic-card-title">Đáp án</div>
          <div className="aic-field">
            <label htmlFor="aic-answer">
              Tối đa 100 ký tự ·{" "}
              <span className="mono">{draft.length}/100</span>
            </label>
            <input
              id="aic-answer"
              className="aic-input"
              maxLength={100}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onBlur={() => {
                if (draft !== query.answer)
                  void ctrl.setAnswer(query.query_id, { answer: draft });
              }}
            />
          </div>
          <div
            style={{
              display: "flex",
              gap: 8,
              marginTop: 8,
              alignItems: "center",
            }}
          >
            <BlockedButton
              variant="primary"
              small
              blockedReason={
                !draft.trim()
                  ? "an empty answer scores 0 — there is nothing to confirm"
                  : !rank1
                    ? "there is no rank 1 to bind the answer to"
                    : ""
              }
              onClick={() =>
                void ctrl.setAnswer(query.query_id, {
                  answer: draft,
                  confirm: true,
                })
              }
              title="bind this answer to rank 1's (video_id, frame_id) and the locked snapshot"
            >
              Xác nhận cho <span className="mono">{identity}</span>
            </BlockedButton>
            {query.qa_status === "ok" && (
              <span style={{ fontSize: 11, color: "var(--color-neutral-400)" }}>
                đã xác nhận {confirmation?.confirmed_at?.slice(11, 16)}
              </span>
            )}
          </div>
        </div>
        {rank1 && (
          <div style={{ flex: "none", width: 200 }}>
            <div className="aic-kicker">Frame rank 1 hiện tại</div>
            <Thumb
              url={rank1.keyframe_url}
              path={rank1.keyframe_path}
              alt={identity}
              width={192}
            />
            <div className="mono" style={{ fontSize: 11, marginTop: 4 }}>
              {identity}
            </div>
          </div>
        )}
      </div>

      {query.qa_status === "stale" && confirmation && (
        <Banner>
          <div>
            <strong>QA review stale — visual selection changed</strong> —{" "}
            {query.qa_message}
            <div
              style={{ marginTop: 4, color: "var(--color-neutral-400)" }}
              className="mono"
            >
              đã xác nhận: {confirmation.video_id} / {confirmation.frame_id} ·{" "}
              {confirmation.confirmed_at}
              <br />
              hiện tại: {identity}
            </div>
            <div style={{ marginTop: 4, color: "var(--color-neutral-400)" }}>
              Xác nhận gắn với toàn bộ thứ tự visual trong Preview, gồm video,
              frame và nguồn ảnh mapped/intermediate. Xem lại lựa chọn rồi xác
              nhận; nội dung đáp án vẫn được giữ.
            </div>
          </div>
        </Banner>
      )}
    </div>
  );
}

function TrakePanel({ query }: { query: QueryView }) {
  const width = query.n_events ?? query.events.length;
  const rows = query.slots.filter((s) => !s.removed);
  const complete = rows.filter((s) => s.frame_ids.length === width).length;
  return (
    <div className="aic-card">
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <span className="aic-card-title">TRAKE</span>
        <span className="aic-tag aic-tag-accent mono">n_events = {width}</span>
        <span
          className="mono"
          style={{ fontSize: 11, color: "var(--color-neutral-500)" }}
        >
          {complete}/{rows.length} dòng đủ tuple
        </span>
      </div>
      <ol
        style={{
          margin: 0,
          paddingLeft: 20,
          fontSize: 12,
          color: "var(--color-neutral-400)",
        }}
      >
        {query.events.map((event, i) => (
          <li key={i}>
            <span className="mono" style={{ color: "var(--color-accent-300)" }}>
              E{i + 1}
            </span>{" "}
            {event}
          </li>
        ))}
      </ol>
      {query.trake_problems.length > 0 ? (
        <Banner>
          <div>
            {query.trake_problems.map((problem, i) => (
              <div key={i}>{problem}</div>
            ))}
            <div style={{ marginTop: 4, color: "var(--color-neutral-400)" }}>
              Số frame ≠ <span className="mono">n_events</span> là{" "}
              <strong>error</strong>, không phải warning: một dòng sai
              cardinality làm cả query bằng 0.
            </div>
          </div>
        </Banner>
      ) : (
        <Banner tone="quiet">
          Mọi dòng mang đúng {width} frame. Chọn một dòng rồi dùng ô{" "}
          <span className="mono">E1…E{width}</span> trong drawer để sửa từng
          khoảnh khắc.
        </Banner>
      )}
    </div>
  );
}

function ReviewQueryPanel({ query }: { query: QueryView }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <section className="aic-review-query-panel" aria-label="Query đang review">
      <div className="aic-stage-heading">
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <span className="mono aic-tag aic-tag-neutral">{query.query_id}</span>
          <span className="aic-tag aic-tag-accent">
            {query.query_type.toUpperCase()}
          </span>
          <StateTag state={query.state} />
        </div>
        <button
          type="button"
          className="aic-btn aic-btn-sm"
          aria-expanded={expanded}
          onClick={() => setExpanded((value) => !value)}
        >
          {expanded ? "Thu gọn" : "Xem đầy đủ"}
        </button>
      </div>
      <div className="aic-review-query-text" data-expanded={expanded}>
        {query.btc_source_text}
      </div>
    </section>
  );
}

/**
 * The search text, editable right up to the lock.
 *
 * Separate from `btc_source_text`, which is frozen the moment it is saved: what
 * BTC asked is the thing the round is graded against, and what retrieval
 * receives is a working translation of it. Conflating them is how a query gets
 * quietly reworded between the question and the answer.
 *
 * The English box is not optional decoration. Two of the three baseline arms
 * search an English vector, and this round's profile has NMT off — so a query
 * imported from BTC's `.txt` (Vietnamese only) fuses from one arm and comes
 * back DEGRADED until somebody types the English or the translation cache is
 * pre-seeded. The measured cost of typing it is ~1.5 ms against ~11.5 s for
 * live NMT, which is why typing is the default path and NMT is behind the
 * advanced door.
 */
function SearchTextCard({
  ctrl,
  query,
}: {
  ctrl: WorkspaceController;
  query: QueryView;
}) {
  const [vi, setVi] = useState(query.search_text_vi);
  const [en, setEn] = useState(query.search_text_en);
  const [events, setEvents] = useState(query.events.join("\n"));
  const [eventsEn, setEventsEn] = useState((query.events_en ?? []).join("\n"));
  const [saved, setSaved] = useState("");

  const key = `${query.query_id}|${query.updated_at}`;
  const [lastKey, setLastKey] = useState(key);
  if (lastKey !== key) {
    setLastKey(key);
    setVi(query.search_text_vi);
    setEn(query.search_text_en);
    setEvents(query.events.join("\n"));
    setEventsEn((query.events_en ?? []).join("\n"));
  }

  const eventLines = events
    .split("\n")
    .map((line) => line.replace(/^\s*E\d+\s*:?\s*/i, "").trim())
    .filter((line) => line !== "");
  const eventLinesEn = eventsEn
    .split("\n")
    .map((line) => line.replace(/^\s*E\d+\s*:?\s*/i, "").trim())
    .filter((line) => line !== "");
  const dirty =
    vi !== query.search_text_vi ||
    en !== query.search_text_en ||
    (query.query_type === "trake" &&
      eventLines.join("\n") !== query.events.join("\n"));
  const eventsEnDirty =
    query.query_type === "trake" &&
    eventLinesEn.join("\n") !== (query.events_en ?? []).join("\n");

  const armsNeedingEnglish = (query.search_meta.arms ?? []).filter(
    (arm) => !arm.ok && /english/i.test(arm.error),
  ).length;

  return (
    <div className="aic-card">
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <span className="aic-card-title">Text đem đi search</span>
        <span style={{ fontSize: 11, color: "var(--color-neutral-500)" }}>
          sửa được tới khi Machine LOCK · đề bài BTC ở trên không đổi
        </span>
      </div>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <div className="aic-field" style={{ flex: "1 1 320px", minWidth: 260 }}>
          <label htmlFor="aic-svi">Search VI</label>
          <textarea
            id="aic-svi"
            className="aic-input"
            rows={3}
            value={vi}
            onChange={(e) => setVi(e.target.value)}
          />
        </div>
        {query.query_type === "trake" ? (
          <>
            <div
              className="aic-field"
              style={{ flex: "1 1 320px", minWidth: 260 }}
            >
              <label htmlFor="aic-sev">
                Sự kiện VI ·{" "}
                <span className="mono">n_events = {eventLines.length}</span>
              </label>
              <textarea
                id="aic-sev"
                className="aic-input"
                rows={3}
                value={events}
                onChange={(e) => setEvents(e.target.value)}
                placeholder="E1 …&#10;E2 …"
              />
            </div>
            <div
              className="aic-field"
              style={{ flex: "1 1 320px", minWidth: 260 }}
            >
              <label htmlFor="aic-seven">Sự kiện EN · cùng số dòng</label>
              <textarea
                id="aic-seven"
                className="aic-input"
                rows={3}
                value={eventsEn}
                onChange={(e) => setEventsEn(e.target.value)}
                placeholder="E1 the first moment…&#10;E2 …"
              />
            </div>
          </>
        ) : (
          <div
            className="aic-field"
            style={{ flex: "1 1 320px", minWidth: 260 }}
          >
            <label htmlFor="aic-sen">
              Search EN — arm1 và arm2 tìm trên vector tiếng Anh
            </label>
            <textarea
              id="aic-sen"
              className="aic-input"
              rows={3}
              value={en}
              onChange={(e) => setEn(e.target.value)}
              placeholder="type the English here — measured at ~1.5 ms against ~11.5 s for live NMT"
            />
          </div>
        )}
      </div>
      <div
        style={{
          display: "flex",
          gap: 8,
          alignItems: "center",
          flexWrap: "wrap",
        }}
      >
        <BlockedButton
          variant={dirty ? "primary" : "secondary"}
          blockedReason={
            eventLinesEn.length > 0 && eventLinesEn.length !== eventLines.length
              ? "events EN must have the same number of lines as events VI"
              : dirty || eventsEnDirty
                ? ""
                : "nothing has changed"
          }
          onClick={() => {
            void ctrl
              .updateQuery(query.query_id, {
                searchTextVi: vi,
                searchTextEn: en,
                events: query.query_type === "trake" ? eventLines : undefined,
                eventsEn:
                  query.query_type === "trake" ? eventLinesEn : undefined,
              })
              .then((next) =>
                setSaved(next ? "đã lưu — Search lại để dùng text mới" : ""),
              );
          }}
        >
          Lưu text
        </BlockedButton>
        {saved && (
          <span style={{ fontSize: 11, color: "var(--color-neutral-400)" }}>
            {saved}
          </span>
        )}
        {armsNeedingEnglish > 0 &&
          !en.trim() &&
          query.query_type !== "trake" && (
            <span style={{ fontSize: 11, color: "var(--color-accent-200)" }}>
              {armsNeedingEnglish} arm bỏ qua lần chạy vừa rồi vì không có tiếng
              Anh. Profile của vòng tắt NMT: gõ tiếng Anh vào đây rồi Search lại
              — hoặc nạp sẵn cache dịch phía server. Bật NMT là đi lệch profile,
              và ranking sẽ mang badge NON-STANDARD.
            </span>
          )}
      </div>
    </div>
  );
}

export default function ReviewScreen({ ctrl }: { ctrl: WorkspaceController }) {
  const { view, selected } = ctrl;
  const [reason, setReason] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [advK, setAdvK] = useState(3);
  const [trakePriorWeight, setTrakePriorWeight] = useState(0);
  const [trakeFusion, setTrakeFusion] = useState<"additive" | "rrf">(
    "additive",
  );
  const [maxSlotsPerVideo, setMaxSlotsPerVideo] = useState("");
  const [searchV2, setSearchV2] = useState(false);

  if (!view) return null;
  if (!selected) {
    return (
      <Banner tone="quiet">
        Chọn một query ở màn Round Workspace, hoặc dán đề bài mới.
      </Banner>
    );
  }

  const query = selected;
  const useSearchV2 = searchV2 && query.query_type !== "trake";
  const results = query.search_meta.results ?? [];
  const degraded = query.state === "machine_result_degraded";
  const duplicateSource = query.duplicate_of
    ? view.queries.find(
        (candidate) => candidate.query_id === query.duplicate_of,
      )
    : undefined;

  // --- before the lock -----------------------------------------------------
  if (!query.locked) {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        <ReviewQueryPanel key={query.query_id} query={query} />
        <QueryReviewNotes
          key={query.query_id + "-notes"}
          query={query}
          ctrl={ctrl}
        />
        <div className="aic-card">
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              flexWrap: "wrap",
            }}
          >
            <span className="mono aic-tag aic-tag-neutral">
              {query.query_id}
            </span>
            <span className="aic-tag aic-tag-accent">
              {query.query_type.toUpperCase()}
            </span>
            <StateTag state={query.state} />
            {query.search_meta.machine_result_source ===
              "search_v2_x3_final_slots" && (
              <span className="aic-tag aic-tag-accent">Search V2 · X3</span>
            )}
            <span style={{ marginLeft: "auto", display: "flex", gap: 8 }}>
              {duplicateSource?.human_review_confirmed && (
                <BlockedButton
                  variant="secondary"
                  blockedReason=""
                  onClick={() =>
                    void ctrl.copyDuplicateReview(
                      query.query_id,
                      duplicateSource.query_id,
                    )
                  }
                  title="copy the reviewed ordering; this query still needs its own REVIEWED confirmation"
                >
                  Dùng thứ tự đã duyệt từ {duplicateSource.query_id}
                </BlockedButton>
              )}
              <BlockedButton
                variant={degraded ? "secondary" : "primary"}
                blockedReason=""
                onClick={() =>
                  void ctrl.search(query.query_id, {
                    experimentalSearchV2: useSearchV2,
                  })
                }
                title="run the round's retrieval profile for this query"
              >
                <Icon path={ICONS.search} size={13} />{" "}
                {query.state === "not_searched" ? "Search" : "Search lại"}
              </BlockedButton>
              {query.query_type !== "trake" && (
                <label
                  htmlFor="aic-search-v2"
                  className="mono"
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: 5,
                    fontSize: 11,
                  }}
                >
                  <input
                    id="aic-search-v2"
                    type="checkbox"
                    checked={searchV2}
                    onChange={(event) => setSearchV2(event.target.checked)}
                  />
                  Search V2 · X3 final slots
                </label>
              )}
              <button
                type="button"
                className="aic-btn aic-btn-sm"
                onClick={() => setShowAdvanced((v) => !v)}
                title="departing from the round's profile marks the ranking NON-STANDARD"
              >
                Advanced / Debug…
              </button>
            </span>
          </div>
          {showAdvanced && (
            <div style={{ display: "flex", gap: 8, alignItems: "flex-end" }}>
              <div className="aic-field" style={{ width: 90 }}>
                <label htmlFor="aic-advk">RRF k</label>
                <input
                  id="aic-advk"
                  className="aic-input mono"
                  type="number"
                  min={1}
                  max={60}
                  value={advK}
                  onChange={(e) => setAdvK(Number(e.target.value) || 3)}
                />
              </div>
              {query.query_type === "trake" && (
                <>
                  <div className="aic-field" style={{ width: 130 }}>
                    <label htmlFor="aic-trake-weight">Metadata weight</label>
                    <input
                      id="aic-trake-weight"
                      className="aic-input mono"
                      type="number"
                      min={0}
                      step={0.01}
                      value={trakePriorWeight}
                      onChange={(e) =>
                        setTrakePriorWeight(
                          Math.max(0, Number(e.target.value) || 0),
                        )
                      }
                    />
                  </div>
                  <div className="aic-field" style={{ width: 120 }}>
                    <label htmlFor="aic-trake-fusion">Stage-1 fusion</label>
                    <select
                      id="aic-trake-fusion"
                      className="aic-input mono"
                      value={trakeFusion}
                      onChange={(e) =>
                        setTrakeFusion(e.target.value as "additive" | "rrf")
                      }
                    >
                      <option value="additive">additive</option>
                      <option value="rrf">rrf</option>
                    </select>
                  </div>
                </>
              )}
              {query.query_type !== "trake" && (
                <div className="aic-field" style={{ width: 150 }}>
                  <label htmlFor="aic-video-cap">Cap/video (experiment)</label>
                  <input
                    id="aic-video-cap"
                    className="aic-input mono"
                    type="number"
                    min={1}
                    max={100}
                    value={maxSlotsPerVideo}
                    onChange={(e) => setMaxSlotsPerVideo(e.target.value)}
                    placeholder="off"
                    title="unbenchmarked Lane B experiment; blank preserves production baseline"
                  />
                </div>
              )}
              <BlockedButton
                blockedReason=""
                onClick={() =>
                  void ctrl.search(query.query_id, {
                    experimentalSearchV2: useSearchV2,
                    advanced: {
                      k: advK,
                      trakePriorWeight,
                      trakeFusion,
                      maxSlotsPerVideo:
                        query.query_type !== "trake" && maxSlotsPerVideo
                          ? Math.max(
                              1,
                              Math.min(100, Number(maxSlotsPerVideo) || 1),
                            )
                          : null,
                    },
                  })
                }
                title="the resulting ranking carries NON-STANDARD everywhere and can never enter an official pack"
              >
                Search (NON-STANDARD)
              </BlockedButton>
              <span style={{ fontSize: 11, color: "var(--color-accent-200)" }}>
                Ranking sinh ra sẽ mang badge NON-STANDARD ở mọi màn và trong
                ledger.
              </span>
            </div>
          )}
          <ArmStrip query={query} />
        </div>

        <SearchTextCard ctrl={ctrl} query={query} />

        {query.state === "search_failed" && (
          <Banner>
            <div>
              <strong>SEARCH_FAILED</strong> — {query.search_error}
            </div>
          </Banner>
        )}

        {query.search_meta.auto_lock_error && (
          <Banner>
            <div>
              <strong>SEARCHED_LOCK_FAILED</strong> — Search đã lưu kết quả,
              nhưng LOCK chưa thành công:{" "}
              {query.search_meta.auto_lock_error.message}
              <div>
                Retry LOCK dùng lại kết quả đã lưu, không chạy retrieval lại.
              </div>
            </div>
            <BlockedButton
              variant="primary"
              blockedReason={ctrl.busy ? "Đang xử lý thao tác khác" : ""}
              onClick={() => void ctrl.retryLock(query.query_id)}
            >
              Retry LOCK
            </BlockedButton>
          </Banner>
        )}

        {results.length > 0 && (
          <>
            <div
              className="aic-card"
              style={{ flexDirection: "row", alignItems: "center", gap: 12 }}
            >
              {degraded ? (
                <>
                  <span className="aic-chip aic-chip-blocked">
                    <span className="aic-dot" /> LOCK BỊ CHẶN
                  </span>
                  <span
                    style={{
                      fontSize: 12,
                      color: "var(--color-neutral-300)",
                      flex: 1,
                    }}
                  >
                    Ranking này fuse từ một lần chạy thiếu arm. Một câu trả lời
                    official không dựng trên một lần retrieval chưa chạy xong —
                    Search lại.
                  </span>
                  <BlockedButton
                    variant="primary"
                    blockedReason=""
                    onClick={() =>
                      void ctrl.search(query.query_id, {
                        experimentalSearchV2: useSearchV2,
                      })
                    }
                  >
                    Search lại
                  </BlockedButton>
                  <BlockedButton
                    blockedReason=""
                    onClick={() =>
                      void ctrl.lock(query, {
                        debugLock: true,
                        reason: "debug lock on a degraded ranking",
                      })
                    }
                    title="locks anyway and marks the query NON-STANDARD + DEGRADED for good — it can never enter an official pack"
                  >
                    Debug LOCK…
                  </BlockedButton>
                </>
              ) : (
                <>
                  <span
                    style={{
                      fontSize: 12,
                      color: "var(--color-neutral-300)",
                      flex: 1,
                    }}
                  >
                    Đóng băng kết quả máy trước khi con người chạm vào. Sau
                    LOCK, Search bị khoá cho query này.
                  </span>
                  <BlockedButton
                    variant="primary"
                    blockedReason=""
                    onClick={() => void ctrl.lock(query)}
                  >
                    <Icon path={ICONS.lock} size={13} /> Machine LOCK ·{" "}
                    {results.length} slot
                  </BlockedButton>
                </>
              )}
            </div>
            <div className="aic-card" style={{ padding: 0 }}>
              <MachineTable results={results} thumbWidth={ctrl.thumbWidth} />
            </div>
          </>
        )}
      </div>
    );
  }

  // --- after the lock ------------------------------------------------------
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <ReviewQueryPanel key={query.query_id} query={query} />
      <QueryReviewNotes
        key={query.query_id + "-notes"}
        query={query}
        ctrl={ctrl}
      />
      <ArmStrip query={query} />
      <div
        className="aic-card"
        style={{
          flexDirection: "row",
          alignItems: "center",
          gap: 10,
          flexWrap: "wrap",
        }}
      >
        {query.badges.map((badge) => (
          <Badge key={badge} label={badge} />
        ))}
        <span className="mono aic-muted">
          {ctrl.exportable.length} slot · {ctrl.approvals.approved} approved ·{" "}
          {ctrl.imagesAvailable}/{ctrl.slots.length} ảnh
        </span>
        <details className="aic-inline-details">
          <summary>Chi tiết trạng thái</summary>
          <span className="mono aic-muted">
            sắp lại {ctrl.reorderedCount} · original{" "}
            {ctrl.approvals.bySource.original}
            {" · "}centring {ctrl.approvals.bySource.center_suggestion}
            {" · "}group {ctrl.approvals.bySource.group_reassignment}
            {" · "}decoded {ctrl.approvals.bySource.decoded_manual}
            {" · "}mapped
            {ctrl.approvals.bySource.manual_injection +
              ctrl.approvals.bySource.manual_keyframe_import +
              ctrl.approvals.bySource.within_video_search}
            {" · "}suggested {ctrl.approvals.suggested}
          </span>
        </details>
        {query.human_review_confirmed &&
          query.updated_at > query.review_confirmed_at && (
            <span
              className="aic-tag aic-tag-outline"
              title={
                "confirmed at " +
                query.review_confirmed_at +
                ", last edited at " +
                query.updated_at +
                " — the confirmation stands because no gate went red, but it was given " +
                "about the list as it was then"
              }
            >
              có thay đổi sau khi duyệt
            </span>
          )}
        <BlockedButton
          variant={query.human_review_confirmed ? "secondary" : "primary"}
          blockedReason={
            query.human_review_confirmed
              ? ""
              : query.blockers.length > 0
                ? `${query.blockers.length} issue(s) still open: ${query.blockers
                    .map((b) => b.code)
                    .join(", ")}`
                : ""
          }
          onClick={() =>
            void ctrl.confirmReview(
              query.query_id,
              !query.human_review_confirmed,
              reason,
            )
          }
          title={
            query.human_review_confirmed
              ? "take the confirmation back — the query returns to NEEDS_REVIEW"
              : "no edit is required first: a query the engine got right is confirmed, not fiddled with"
          }
        >
          {query.human_review_confirmed
            ? "Bỏ đánh dấu REVIEWED"
            : "Đánh dấu REVIEWED"}
        </BlockedButton>
        <BlockedButton
          blockedReason={
            query.in_pack || query.human_review_confirmed
              ? ""
              : "mark the query REVIEWED first — a pack is a list of answers somebody stands behind"
          }
          onClick={() => void ctrl.setPack(query.query_id, !query.in_pack)}
        >
          {query.in_pack ? "Bỏ khỏi pack" : "+ Thêm vào pack"}
        </BlockedButton>
        <BlockedButton
          variant="danger"
          blockedReason=""
          onClick={() => {
            if (
              window.confirm(
                `Discard the machine lock for ${query.query_id}?\n\n` +
                  "This drops the machine ranking and every decision about it — approvals, " +
                  "suggestions, group ids, the Q&A confirmation and the review confirmation. " +
                  "The BTC source text is kept.",
              )
            ) {
              void ctrl.discardLock(query.query_id);
            }
          }}
          title="the only way to search this query again"
        >
          Discard lock
        </BlockedButton>
      </div>

      {ctrl.mappedOnly === null && (
        <Banner>
          <strong>MANIFEST AUTHORITY UNKNOWN</strong> — server chưa trả được
          round policy. Hành động decoded bị tắt và official Freeze/Pack bị chặn
          cho tới khi đọc được.
        </Banner>
      )}

      <QuerySubmissionPanel ctrl={ctrl} query={query} />

      {query.query_type === "qa" && (
        <QaPanel key={query.query_id} ctrl={ctrl} query={query} />
      )}
      {query.query_type === "trake" && <TrakePanel query={query} />}

      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
        <span className="aic-kicker">Cỡ ảnh</span>
        <div className="aic-seg">
          {[64, 92, 128].map((width) => (
            <button
              key={width}
              type="button"
              aria-pressed={ctrl.thumbWidth === width}
              onClick={() => ctrl.setThumbWidth(width)}
              title="changes the picture size, never the column count"
            >
              {width}px
            </button>
          ))}
        </div>
        <span style={{ fontSize: 11, color: "var(--color-neutral-500)" }}>
          16:9 · <Num value={ctrl.duplicateSlots} /> slot phí ·{" "}
          <Num value={ctrl.unresolvedCollisions} /> nhóm chưa giải
        </span>
      </div>

      <div className="aic-card" style={{ padding: 0 }}>
        <ReviewTable
          workspaceId={view.workspace_id}
          queryId={query.query_id}
          queryType={query.query_type}
          slots={ctrl.slots}
          focus={ctrl.focus}
          thumbWidth={ctrl.thumbWidth}
          groups={ctrl.groups}
          mappedOnly={ctrl.mappedOnly}
          selectedOriginalRanks={query.selected_for_submission}
          onFocus={ctrl.setFocus}
          onMoveToRank={(index, rank) => ctrl.move(index, rank)}
          onToggleRemoved={ctrl.toggleRemoved}
          onApproveOriginal={(index) => ctrl.approve(index, "original")}
          onApproveSuggested={(index) =>
            ctrl.approve(index, "center_suggestion")
          }
          onApproveGroupFrame={(index, frameId) =>
            ctrl.approve(index, "group_reassignment", frameId)
          }
          onPickDecoded={(index, frame, eventIndex) =>
            ctrl.setSlotFrame(index, frame, eventIndex)
          }
          onInjectMapped={ctrl.injectMapped}
          onApproveWithinVideo={ctrl.approveWithinVideo}
          onImportKeyframe={ctrl.importKeyframe}
          onUnapprove={ctrl.unapproveSlot}
          onReason={setReason}
          onSubmissionSelection={(action, originalRank) =>
            void ctrl.mutateSubmissionSelection(
              query.query_id,
              action,
              originalRank,
            )
          }
        />
      </div>
    </div>
  );
}
