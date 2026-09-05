/**
 * The drawer under the focused row: the large picture, the candidates, and the
 * four approval actions.
 *
 * The four actions map one-to-one onto `reviewFrame.ts` — there is no fifth
 * gesture that writes a frame, and no gesture that writes `machine`:
 *
 *   "Engine đúng (M …)"      → approveOriginal        → `original`
 *   "Nhận centring (S …)"    → approveSuggested       → `center_suggestion`
 *   "Lấy identity của rank N"→ approveGroupFrame      → `group_reassignment`
 *   pick a decoded frame     → pickFrame/setSlotFrame → `decoded_manual`
 *   "Rút approval"           → unapprove              → machine frame returns
 *
 * The decoded action is the one a round policy can forbid. When the round is
 * mapped-only — or when the server could not tell us what the round is — the
 * control is disabled with the reason on it rather than offered and refused
 * eight hours later at the provenance gate.
 *
 * Opening the drawer must not move the page. It renders in a row of its own
 * inside the same table, at a fixed height, so the rows below do not jump under
 * the cursor and nothing calls `scrollIntoView`.
 */

import { useCallback, useEffect, useState } from "react";
import {
  aicAssetUrl,
  aicFilmstrip,
  aicFrame,
  aicMappedPreview,
  aicSearchInVideo,
  type MappedLocator,
} from "../api";
import { parseTimestamp } from "../mappedRescue";
import { exportFrameId, exportVideoId, type FrameMeta } from "../reviewFrame";
import { temporalNeighbors } from "../workspaceApi";
import type {
  AicFilmstrip,
  AicFilmstripFrame,
  AicFrameContext,
  AicMappedPreview,
  AicQueryType,
  AicWithinVideoResponse,
  OperatorSlot,
} from "../types";
import type { TemporalNeighborsResponse } from "../workspaceTypes";
import { BlockedButton, Icon } from "./ConsoleBits";
import { ICONS } from "./icons";
import KeyframeBrowser from "./KeyframeBrowser";

export interface FrameDrawerProps {
  workspaceId: string;
  queryId: string;
  queryType: AicQueryType;
  slot: OperatorSlot;
  allSlots: OperatorSlot[];
  index: number;
  /** Frames other members of this slot's collision group have vacated. */
  groupCandidates: { frameId: number; fromRank: number; keyframeUrl: string }[];
  /** `true` blocks decoded picks; `null` means the policy is unknown — also blocks. */
  mappedOnly: boolean | null;
  slotCount: number;
  onApproveOriginal: (index: number) => void;
  onApproveSuggested: (index: number) => void;
  onApproveGroupFrame: (index: number, frameId: number) => void;
  onPickDecoded: (
    index: number,
    frame: AicFilmstripFrame,
    eventIndex: number,
  ) => void;
  onInjectMapped: (
    videoId: string,
    frameId: number,
    destination: number,
    meta: FrameMeta,
  ) => void;
  onApproveWithinVideo: (
    index: number,
    videoId: string,
    frameId: number,
    meta: FrameMeta,
  ) => void;
  onImportKeyframe: (
    queryId: string,
    videoId: string,
    frameIdx: number,
    destinationRank: number,
  ) => Promise<unknown>;
  onUnapprove: (index: number) => void;
  onReason: (reason: string) => void;
  /** TRAKE: which moment of the tuple a pick replaces. */
  eventIndex: number;
  onEventIndex: (index: number) => void;
}

export default function FrameDrawer({
  workspaceId,
  queryId,
  queryType,
  slot,
  allSlots,
  index,
  groupCandidates,
  mappedOnly,
  slotCount,
  onApproveOriginal,
  onApproveSuggested,
  onApproveGroupFrame,
  onPickDecoded,
  onInjectMapped,
  onApproveWithinVideo,
  onImportKeyframe,
  onUnapprove,
  onReason,
  eventIndex,
  onEventIndex,
}: FrameDrawerProps) {
  /**
   * Everything fetched here is stamped with the row it belongs to.
   *
   * Clearing it in an effect when the focus moves would paint the previous
   * row's picture for one frame and, worse, leave a slow response free to land
   * on the wrong row. Keyed state cannot: what does not match the row on screen
   * simply is not shown.
   */
  const [context, setContext] = useState<{
    key: string;
    data: AicFrameContext | null;
  }>({
    key: "",
    data: null,
  });
  const [strip, setStrip] = useState<{
    key: string;
    data: AicFilmstrip | null;
    error: string;
  }>({
    key: "",
    data: null,
    error: "",
  });
  const [stripLoading, setStripLoading] = useState("");
  const [reason, setReason] = useState("");
  const [stripRadius, setStripRadius] = useState(2);
  const [rescueVideo, setRescueVideo] = useState("");
  const [rescueMode, setRescueMode] = useState<
    "timestamp" | "keyframe_n" | "frame_idx"
  >("timestamp");
  const [rescueTime, setRescueTime] = useState("");
  const [destination, setDestination] = useState("1");
  const [mappedPreview, setMappedPreview] = useState<AicMappedPreview | null>(
    null,
  );
  const [mappedBusy, setMappedBusy] = useState(false);
  const [mappedError, setMappedError] = useState("");
  const [timeline, setTimeline] = useState<{
    key: string;
    data: AicWithinVideoResponse | null;
    error: string;
  }>({ key: "", data: null, error: "" });
  const [timelineBusy, setTimelineBusy] = useState("");
  const [timelineOrder, setTimelineOrder] = useState<"score" | "time">("score");
  const [neighborRadius, setNeighborRadius] = useState<2 | 5 | 15>(2);
  const [neighbors, setNeighbors] = useState<{
    key: string;
    data: TemporalNeighborsResponse | null;
    error: string;
  }>({ key: "", data: null, error: "" });
  const [showBrowser, setShowBrowser] = useState(false);

  const activeVideo = exportVideoId(slot);
  const key = `${activeVideo}:${slot.frame_id}`;
  const submitted = exportFrameId(slot);
  const mappedAnchor = slot.videoBackedProvenance?.parent_mapped_anchor;
  const neighborFrame = mappedAnchor?.video_id === activeVideo ? mappedAnchor.frame_id : submitted;
  const neighborKey = `${activeVideo}:${neighborFrame}:${neighborRadius}`;

  useEffect(() => {
    if (!activeVideo || slot.frame_ids.length > 1) return;
    let cancelled = false;
    temporalNeighbors(activeVideo, neighborFrame, neighborRadius)
      .then((data) => {
        if (!cancelled) setNeighbors({ key: neighborKey, data, error: "" });
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setNeighbors({
            key: neighborKey,
            data: null,
            error: (err as Error)?.message ?? "temporal neighbours failed",
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [activeVideo, neighborKey, neighborRadius, slot.frame_ids.length, neighborFrame]);

  useEffect(() => {
    let cancelled = false;
    aicFrame(activeVideo, slot.frame_id, 4)
      .then((data) => {
        if (!cancelled) setContext({ key, data });
      })
      .catch(() => {
        if (!cancelled) setContext({ key, data: null });
      });
    return () => {
      cancelled = true;
    };
  }, [key, activeVideo, slot.frame_id]);

  // The filmstrip opens the video and seeks, so it is asked for on demand
  // rather than on every focus move.
  const loadStrip = useCallback(async () => {
    setStripLoading(key);
    try {
      const data = await aicFilmstrip(
        exportVideoId(slot),
        slot.frame_id,
        stripRadius,
      );
      setStrip({ key, data, error: "" });
    } catch (err) {
      setStrip({
        key,
        data: null,
        error: (err as Error)?.message ?? "filmstrip failed",
      });
    } finally {
      setStripLoading("");
    }
  }, [key, slot, stripRadius]);

  const previewMapped = useCallback(async () => {
    let locator: MappedLocator | null = null;
    if (rescueMode === "timestamp") {
      const timestamp = parseTimestamp(rescueTime);
      if (timestamp !== null) locator = { timestamp };
    } else {
      const value = Number(rescueTime);
      if (
        Number.isInteger(value) &&
        value >= (rescueMode === "keyframe_n" ? 1 : 0)
      ) {
        locator =
          rescueMode === "keyframe_n"
            ? { keyframe_n: value }
            : { frame_idx: value };
      }
    }
    if (!rescueVideo.trim() || locator === null) {
      setMappedError(
        "Nhập video_id và locator hợp lệ; timestamp nhận giây, mm:ss hoặc hh:mm:ss.",
      );
      setMappedPreview(null);
      return;
    }
    setMappedBusy(true);
    setMappedError("");
    try {
      setMappedPreview(await aicMappedPreview(rescueVideo.trim(), locator, 2));
    } catch (err) {
      setMappedPreview(null);
      setMappedError((err as Error)?.message ?? "mapped preview failed");
    } finally {
      setMappedBusy(false);
    }
  }, [rescueMode, rescueTime, rescueVideo]);

  const timelineKey = `${workspaceId}:${queryId}:${activeVideo}`;
  const openTimeline = useCallback(async () => {
    setTimelineBusy(timelineKey);
    try {
      const data = await aicSearchInVideo(workspaceId, queryId, activeVideo);
      setTimeline({ key: timelineKey, data, error: "" });
    } catch (err) {
      setTimeline({
        key: timelineKey,
        data: null,
        error: (err as Error)?.message ?? "within-video search failed",
      });
    } finally {
      setTimelineBusy("");
    }
  }, [activeVideo, queryId, timelineKey, workspaceId]);

  const frameContext = context.key === key ? context.data : null;
  const filmstrip = strip.key === key ? strip.data : null;
  const filmstripError = strip.key === key ? strip.error : "";
  const loading = stripLoading === key;
  const timelineData = timeline.key === timelineKey ? timeline.data : null;
  const timelineError = timeline.key === timelineKey ? timeline.error : "";
  const searchingTimeline = timelineBusy === timelineKey;
  const timelineResults = timelineData
    ? [...timelineData.results].sort((left, right) =>
        timelineOrder === "score"
          ? left.rank - right.rank
          : (left.pts_time ?? Number.POSITIVE_INFINITY) -
              (right.pts_time ?? Number.POSITIVE_INFINITY) ||
            (left.n ?? 0) - (right.n ?? 0),
      )
    : [];

  const machine = slot.machine;
  const suggested = slot.centerSuggestedFrameId;
  const isTrake = queryType === "trake";
  const neighborData = neighbors.key === neighborKey ? neighbors.data : null;
  const neighborError = neighbors.key === neighborKey ? neighbors.error : "";

  const decodedBlocked =
    isTrake
      ? "TRAKE remains mapped-only; intermediate tolerance is KIS/QA-only"
      : mappedOnly === null
      ? "the round policy could not be read — decoded frames are unavailable until /api/aic/config answers"
      : mappedOnly
        ? "this round is mapped-only: only BTC keyframes may be submitted"
        : "";

  const commitReason = useCallback(
    (action: () => void) => {
      action();
      if (reason.trim()) {
        onReason(reason.trim());
        setReason("");
      }
    },
    [reason, onReason],
  );

  return (
    <div
      className="aic-drawer"
      style={{ display: "flex", gap: 16, minHeight: 260 }}
    >
      <div style={{ flex: "none", width: 320 }}>
        {slot.keyframe_url ? (
          <img
            src={aicAssetUrl(slot.keyframe_url)}
            alt={`${exportVideoId(slot)} frame ${submitted}`}
            style={{
              width: 320,
              aspectRatio: "16 / 9",
              objectFit: "cover",
              borderRadius: "var(--radius-sm)",
              display: "block",
            }}
          />
        ) : (
          <div
            style={{
              width: 320,
              aspectRatio: "16 / 9",
              borderRadius: "var(--radius-sm)",
              background: "var(--color-neutral-900)",
              display: "grid",
              placeItems: "center",
              fontSize: 11,
              color: "var(--color-neutral-500)",
              textAlign: "center",
              padding: 8,
            }}
          >
            no image on this machine
            <br />
            <span className="mono" style={{ fontSize: 10 }}>
              {slot.keyframe_path || "(no archive path)"}
            </span>
          </div>
        )}
        <div
          className="mono"
          style={{
            fontSize: 11,
            marginTop: 6,
            color: "var(--color-accent-100)",
          }}
        >
          A {submitted} · {exportVideoId(slot)}
          {slot.shot_id !== null && ` · shot ${slot.shot_id}`}
          {slot.n !== null && ` · n=${slot.n}`}
        </div>
        {frameContext && !frameContext.exact_match && !slot.videoBackedProvenance && (
          <div
            style={{
              fontSize: 10,
              color: "var(--color-accent-200)",
              marginTop: 3,
            }}
          >
            nearest mapped keyframe shown — {submitted} is not itself on the
            grid
          </div>
        )}
        {slot.videoBackedProvenance && (
          <div className="aic-video-provenance" style={{ fontSize: 10, marginTop: 7 }}>
            <strong>VIDEO FRAME</strong>
            <br />
            frame_id candidate {slot.videoBackedProvenance.serialized_frame_id ?? submitted}
            <br />
            decoder ordinal {slot.videoBackedProvenance.decoder_ordinal ?? submitted}
            <br />
            PTS {slot.videoBackedProvenance.decoded_pts_time?.toFixed(3) ?? "—"}s
            <br />
            source {slot.videoBackedProvenance.source_video ?? activeVideo}
            <br />
            provenance {slot.videoBackedProvenance.pixel_sha256?.slice(0, 12) ?? "pending"}…
            <br />
            Video-backed frame · numbering ambiguity ±1 covered by BTC tolerance evidence
          </div>
        )}
      </div>

      <div
        style={{
          flex: 1,
          minWidth: 0,
          display: "flex",
          flexDirection: "column",
          gap: 8,
        }}
      >
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          <BlockedButton
            small
            blockedReason={
              machine
                ? ""
                : "this slot has no machine record — lock the ranking first"
            }
            onClick={() => commitReason(() => onApproveOriginal(index))}
            title="the engine was right — approve its own frame"
          >
            Engine đúng (M {machine?.frameId ?? "—"})
          </BlockedButton>
          <BlockedButton
            small
            blockedReason={
              suggested == null ? "centring proposed nothing for this row" : ""
            }
            onClick={() => commitReason(() => onApproveSuggested(index))}
            title="accept the centring proposal for this row"
          >
            Nhận centring (S {suggested ?? "—"})
          </BlockedButton>
          <BlockedButton
            small
            blockedReason={
              slot.approvedFrameId == null
                ? "nothing has been approved on this row"
                : ""
            }
            onClick={() => commitReason(() => onUnapprove(index))}
            title="withdraw the approval; the engine's frame comes back with its own metadata"
          >
            Rút approval
          </BlockedButton>
        </div>

        {groupCandidates.length > 0 && (
          <div
            style={{
              display: "flex",
              gap: 6,
              alignItems: "center",
              flexWrap: "wrap",
            }}
          >
            <span style={{ fontSize: 10, color: "var(--color-neutral-500)" }}>
              Lấy identity của:
            </span>
            {groupCandidates.map((candidate) => (
              <BlockedButton
                key={candidate.frameId}
                small
                blockedReason={
                  candidate.frameId === submitted
                    ? "this row already submits that frame"
                    : ""
                }
                onClick={() =>
                  commitReason(() =>
                    onApproveGroupFrame(index, candidate.frameId),
                  )
                }
                title={`take ${candidate.frameId}, rank ${candidate.fromRank}'s machine frame`}
              >
                rank {candidate.fromRank} →{" "}
                <span className="mono">{candidate.frameId}</span>
              </BlockedButton>
            ))}
          </div>
        )}

        {isTrake && (
          <div
            style={{
              display: "flex",
              gap: 6,
              alignItems: "center",
              flexWrap: "wrap",
            }}
          >
            <span style={{ fontSize: 10, color: "var(--color-neutral-500)" }}>
              Sửa moment:
            </span>
            <div className="aic-seg">
              {slot.frame_ids.map((frameId, i) => (
                <button
                  key={i}
                  type="button"
                  aria-pressed={eventIndex === i}
                  onClick={() => onEventIndex(i)}
                  title={`E${i + 1} — currently frame ${frameId}`}
                >
                  E{i + 1} <span className="mono">{frameId}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {!isTrake && (
          <section className="aic-neighbor-panel">
            <div className="aic-stage-heading">
              <div>
                <div className="aic-card-title">Frame lân cận thật</div>
                <div className="aic-muted">
                  Mapped anchor {activeVideo}:{neighborFrame} · official mapped keyframes
                </div>
              </div>
              <div className="aic-seg" aria-label="Temporal neighbour radius">
                {([2, 5, 15] as const).map((radius) => (
                  <button
                    key={radius}
                    type="button"
                    aria-pressed={neighborRadius === radius}
                    onClick={() => setNeighborRadius(radius)}
                  >
                    ±{radius}s
                  </button>
                ))}
              </div>
            </div>
            {neighborError && <div className="aic-gate-error">{neighborError}</div>}
            <div className="aic-neighbor-strip">
              {(neighborData?.items ?? []).map((item) => {
                const center = item.frame_idx === neighborData?.center.frame_idx;
                const delta = item.relative_seconds ?? 0;
                return (
                  <article
                    key={`${item.video_id}:${item.n}`}
                    className="aic-neighbor-card"
                    data-center={center}
                  >
                    {item.keyframe_url ? (
                      <img
                        src={aicAssetUrl(item.keyframe_url)}
                        alt={`${item.video_id} n=${item.n}`}
                      />
                    ) : (
                      <div className="aic-keyframe-placeholder">OFFICIAL n={item.n}</div>
                    )}
                    <div className="mono">
                      {center
                        ? "CENTER"
                        : `${delta > 0 ? "+" : ""}${delta.toFixed(3)}s`}
                      <br />
                      {item.pts_time.toFixed(3)}s · n={item.n}
                      <br />
                      frame {item.frame_idx}
                    </div>
                    {!center && (
                      <BlockedButton
                        small
                        blockedReason=""
                        onClick={() =>
                          commitReason(() =>
                            onApproveWithinVideo(
                              index,
                              item.video_id,
                              item.frame_idx,
                              {
                                n: item.n,
                                ptsTime: item.pts_time,
                                keyframeUrl: item.keyframe_url,
                                keyframePath: item.keyframe_path,
                              },
                            ),
                          )
                        }
                      >
                        Chọn official
                      </BlockedButton>
                    )}
                  </article>
                );
              })}
            </div>
          </section>
        )}

        {!isTrake && (
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "1.2fr 1fr 72px auto",
              gap: 6,
              alignItems: "end",
            }}
          >
            <div className="aic-seg" style={{ gridColumn: "1 / -1" }}>
              {(
                [
                  ["timestamp", "timestamp"],
                  ["keyframe_n", "keyframe n"],
                  ["frame_idx", "frame_idx"],
                ] as const
              ).map(([mode, label]) => (
                <button
                  key={mode}
                  type="button"
                  aria-pressed={rescueMode === mode}
                  onClick={() => {
                    setRescueMode(mode);
                    setRescueTime("");
                    setMappedPreview(null);
                  }}
                >
                  {label}
                </button>
              ))}
            </div>
            <div className="aic-field">
              <label htmlFor="aic-rescue-video">
                Official mapped rescue · video_id
              </label>
              <input
                id="aic-rescue-video"
                className="aic-input mono"
                value={rescueVideo}
                onChange={(event) => {
                  setRescueVideo(event.target.value);
                  setMappedPreview(null);
                }}
                placeholder="L26_V041"
              />
            </div>
            <div className="aic-field">
              <label htmlFor="aic-rescue-time">{rescueMode}</label>
              <input
                id="aic-rescue-time"
                className="aic-input mono"
                value={rescueTime}
                onChange={(event) => {
                  setRescueTime(event.target.value);
                  setMappedPreview(null);
                }}
                placeholder={rescueMode === "timestamp" ? "01:23.5" : "123"}
              />
            </div>
            <div className="aic-field">
              <label htmlFor="aic-rescue-rank">Rank</label>
              <input
                id="aic-rescue-rank"
                className="aic-input mono"
                type="number"
                min={1}
                max={slotCount}
                value={destination}
                onChange={(event) => setDestination(event.target.value)}
              />
            </div>
            <BlockedButton
              small
              blockedReason=""
              onClick={() => void previewMapped()}
            >
              Preview mapped
            </BlockedButton>
          </div>
        )}

        {!isTrake && (
          <div>
            <BlockedButton
              small
              blockedReason=""
              onClick={() => setShowBrowser((value) => !value)}
            >
              {showBrowser ? "Đóng kho frame" : "Thêm frame từ kho"}
            </BlockedButton>
          </div>
        )}
        {showBrowser && !isTrake && (
          <KeyframeBrowser
            currentVideo={activeVideo}
            currentRank={index + 1}
            slotCount={slotCount}
            existing={allSlots.map((candidate, candidateIndex) => ({
              videoId: exportVideoId(candidate),
              frameIdx: exportFrameId(candidate),
              rank: candidateIndex + 1,
            }))}
            onImport={(videoId, frameIdx, destinationRank) =>
              onImportKeyframe(queryId, videoId, frameIdx, destinationRank)
            }
          />
        )}
        {mappedBusy && <span className="aic-spin" />}
        {mappedError && (
          <span style={{ fontSize: 10, color: "var(--color-accent-200)" }}>
            {mappedError}
          </span>
        )}
        {mappedPreview && (
          <div
            style={{
              display: "flex",
              gap: 8,
              alignItems: "center",
              flexWrap: "wrap",
            }}
          >
            {mappedPreview.target.keyframe_url && (
              <img
                src={aicAssetUrl(mappedPreview.target.keyframe_url)}
                alt={`${mappedPreview.video_id} mapped preview`}
                style={{
                  width: 112,
                  aspectRatio: "16 / 9",
                  objectFit: "cover",
                }}
              />
            )}
            <span className="mono" style={{ fontSize: 10 }}>
              requested {mappedPreview.requested_timestamp?.toFixed(3)}s → n=
              {mappedPreview.snapped_keyframe_n} / frame{" "}
              {mappedPreview.snapped_frame_idx} · Δ
              {mappedPreview.snap_delta_seconds?.toFixed(3)}s
            </span>
            <BlockedButton
              small
              blockedReason={
                Number.isInteger(Number(destination)) &&
                Number(destination) >= 1 &&
                Number(destination) <= slotCount
                  ? ""
                  : "destination rank is invalid"
              }
              onClick={() => {
                const rank = Number(destination) - 1;
                onInjectMapped(
                  mappedPreview.video_id,
                  mappedPreview.snapped_frame_idx,
                  rank,
                  {
                    n: mappedPreview.target.n,
                    ptsTime: mappedPreview.target.pts_time,
                    keyframeUrl: mappedPreview.target.keyframe_url,
                    keyframePath: mappedPreview.target.keyframe_path,
                  },
                );
                setMappedPreview(null);
              }}
              title="explicitly confirm this previewed official mapped frame"
            >
              Confirm chèn rank {destination}
            </BlockedButton>
          </div>
        )}

        {!isTrake && (
          <div
            style={{
              borderTop: "1px solid var(--color-neutral-800)",
              paddingTop: 8,
              display: "flex",
              flexDirection: "column",
              gap: 7,
            }}
          >
            <div
              style={{
                display: "flex",
                gap: 7,
                alignItems: "center",
                flexWrap: "wrap",
              }}
            >
              <BlockedButton
                small
                blockedReason={activeVideo ? "" : "slot has no video identity"}
                onClick={() => void openTimeline()}
                title="semantic rerank over every official keyframe in this video, including frames absent from global top-100"
              >
                Open/Search this video
              </BlockedButton>
              {searchingTimeline && <span className="aic-spin" />}
              {timelineData && (
                <>
                  <span className="mono" style={{ fontSize: 10 }}>
                    {timelineData.candidate_count} official frames ·{" "}
                    {timelineData.arm}/{timelineData.vector_lang} ·{" "}
                    {timelineData.elapsed_ms} ms
                  </span>
                  <div className="aic-seg">
                    <button
                      type="button"
                      aria-pressed={timelineOrder === "score"}
                      onClick={() => setTimelineOrder("score")}
                      title="semantic local rerank"
                    >
                      score
                    </button>
                    <button
                      type="button"
                      aria-pressed={timelineOrder === "time"}
                      onClick={() => setTimelineOrder("time")}
                      title="sort the complete semantic result for this video by time"
                    >
                      thời gian · toàn video
                    </button>
                  </div>
                </>
              )}
            </div>
            {timelineError && (
              <span style={{ fontSize: 10, color: "var(--color-accent-200)" }}>
                {timelineError}
              </span>
            )}
            {timelineData && (
              <div
                style={{
                  display: "flex",
                  gap: 6,
                  overflowX: "auto",
                  padding: "2px 1px 7px",
                }}
              >
                {timelineResults.map((item) => (
                  <div
                    key={item.image_identity}
                    style={{
                      flex: "0 0 142px",
                      border: "1px solid var(--color-neutral-800)",
                      borderRadius: "var(--radius-sm)",
                      padding: 5,
                    }}
                  >
                    {item.keyframe_url ? (
                      <img
                        src={aicAssetUrl(item.keyframe_url)}
                        alt={`${item.image_identity} within-video candidate`}
                        style={{
                          width: "100%",
                          aspectRatio: "16 / 9",
                          objectFit: "cover",
                          display: "block",
                        }}
                      />
                    ) : (
                      <div
                        className="mono"
                        style={{
                          width: "100%",
                          aspectRatio: "16 / 9",
                          display: "grid",
                          placeItems: "center",
                          background: "var(--color-neutral-900)",
                          color: "var(--color-neutral-500)",
                          fontSize: 9,
                        }}
                      >
                        {item.image_identity}
                      </div>
                    )}
                    <div className="mono" style={{ fontSize: 9, marginTop: 4 }}>
                      semantic #{item.rank} · n={item.n ?? "—"}
                      <br />
                      frame {item.frame_id} · {item.pts_time?.toFixed(3) ?? "—"}
                      s
                      <br />
                      score {item.score.toFixed(5)}
                    </div>
                    <div
                      style={{
                        display: "flex",
                        gap: 4,
                        alignItems: "center",
                        marginTop: 4,
                      }}
                    >
                      {item.youtube_url && (
                        <a
                          href={item.youtube_url}
                          target="_blank"
                          rel="noreferrer"
                          style={{ fontSize: 9 }}
                        >
                          raw video
                        </a>
                      )}
                      <BlockedButton
                        small
                        blockedReason=""
                        onClick={() =>
                          commitReason(() =>
                            onApproveWithinVideo(
                              index,
                              item.video_id,
                              item.frame_id,
                              {
                                n: item.n,
                                ptsTime: item.pts_time,
                                keyframeUrl: item.keyframe_url,
                                keyframePath: item.keyframe_path,
                              },
                            ),
                          )
                        }
                        title="human approval of this official mapped frame; records within_video_search provenance"
                      >
                        Chọn frame
                      </BlockedButton>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <BlockedButton
            small
            blockedReason={activeVideo ? "" : "slot has no video identity"}
            onClick={() => void loadStrip()}
            title="inspect a bounded raw-frame window around this keyframe"
          >
            <Icon path={ICONS.image} size={12} /> Inspect raw ±{stripRadius}s
          </BlockedButton>
          {[2, 5, 15].map((radius) => (
            <button
              key={radius}
              type="button"
              className="aic-mini-button"
              aria-pressed={stripRadius === radius}
              onClick={() => setStripRadius(radius)}
            >
              ±{radius}s
            </button>
          ))}
          {loading && <span className="aic-spin" />}
          {decodedBlocked && (
            <span style={{ fontSize: 10, color: "var(--color-accent-200)" }}>
              INSPECT ONLY · {decodedBlocked}. Dùng “Chọn official” hoặc kho
              keyframe để đưa frame vào bài.
            </span>
          )}
          {filmstripError && (
            <span style={{ fontSize: 10, color: "var(--color-accent-200)" }}>
              {filmstripError}
            </span>
          )}
        </div>

        {filmstrip && !filmstrip.available && (
          <div style={{ fontSize: 11, color: "var(--color-neutral-400)" }}>
            {filmstrip.reason}
          </div>
        )}
        {filmstrip?.available && (
          <div
            style={{
              display: "flex",
              gap: 4,
              overflowX: "auto",
              paddingBottom: 4,
            }}
          >
            {filmstrip.frames.map((frame) => (
              <button
                key={frame.frame_idx}
                type="button"
                onClick={() =>
                  commitReason(() =>
                    onPickDecoded(index, frame, eventIndex),
                  )
                }
                disabled={decodedBlocked !== ""}
                title={
                  decodedBlocked ||
                  `frame ${frame.frame_idx} at ${frame.pts_time.toFixed(2)}s — picking this records decoded provenance`
                }
                style={{
                  border: 0,
                  padding: 0,
                  background: "transparent",
                  cursor: decodedBlocked ? "not-allowed" : "pointer",
                  opacity: decodedBlocked ? 0.4 : 1,
                }}
              >
                <img
                  src={aicAssetUrl(frame.image_url)}
                  alt={`frame ${frame.frame_idx}`}
                  style={{
                    width: 84,
                    aspectRatio: "16 / 9",
                    objectFit: "cover",
                    borderRadius: "var(--radius-sm)",
                    boxShadow: frame.is_center
                      ? "0 0 0 1px var(--color-accent)"
                      : undefined,
                    display: "block",
                  }}
                />
                <span
                  className="mono"
                  style={{ fontSize: 9, color: "var(--color-neutral-500)" }}
                >
                  {frame.frame_idx}
                </span>
                <span style={{ display: "block", fontSize: 9 }}>
                  Dùng frame này
                </span>
              </button>
            ))}
          </div>
        )}

        <div className="aic-field" style={{ marginTop: "auto" }}>
          <label htmlFor="aic-reason">
            Lý do (ghi vào ledger cùng hành động tiếp theo)
          </label>
          <input
            id="aic-reason"
            className="aic-input"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="vì sao đổi frame này…"
          />
        </div>
      </div>
    </div>
  );
}
