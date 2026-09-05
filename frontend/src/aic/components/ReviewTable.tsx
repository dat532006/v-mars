/**
 * The dense ranking table — the screen an operator spends the evening in.
 *
 * Two shapes, one component. Before Machine LOCK it is **machine-only**: rank,
 * picture, identity, score, arms. No M/S/A column, no approve buttons, no group
 * ids. That separation is the point of the lock — before it there is nothing to
 * record a decision *about*, and offering the controls would invite one.
 *
 * After the lock, each row carries the three-value model as three tokens rather
 * than three columns of digits, so "the engine said 2986, centring proposes
 * 3010, a person chose 3010" reads in one glance.
 *
 * The rank cell of the focused row is an input: typing a number and pressing
 * Enter moves the row there. At ten minutes a query the mouse round-trip is the
 * bottleneck, and "drag from rank 47 to rank 3" in a hundred-row list is the
 * worst version of it.
 */

import { Fragment, useState } from "react";
import type { RoledGroup } from "../collisionRoles";
import { exportFrameId, exportVideoId, type FrameMeta } from "../reviewFrame";
import { reviewVideoTitle } from "../reviewTitle";
import type {
  AicFilmstripFrame,
  AicQueryType,
  AicResultItem,
  OperatorSlot,
} from "../types";
import FrameDrawer from "./FrameDrawer";
import { Thumb } from "./ConsoleBits";

function armSummary(item: {
  arms: string[];
  arm_ranks: Record<string, number>;
}): string {
  return item.arms
    .map((arm) => `${arm}#${item.arm_ranks[arm] ?? "?"}`)
    .join(" ");
}

function clock(pts: number | null): string {
  if (pts === null) return "—";
  const total = Math.max(0, Math.round(pts));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

/** Before LOCK: what retrieval said, with nothing to act on. */
export function MachineTable({
  results,
  thumbWidth,
}: {
  results: AicResultItem[];
  thumbWidth: number;
}) {
  const withImages = results.filter((r) => r.keyframe_available).length;
  return (
    <>
      <table className="aic-table">
        <thead>
          <tr>
            <th style={{ width: 48 }}>Rank</th>
            <th style={{ width: thumbWidth + 24 }}>Ảnh</th>
            <th>Video / frame</th>
            <th style={{ width: 64 }}>Giờ</th>
            <th style={{ width: 72 }}>Score</th>
            <th>Tiêu đề</th>
            <th style={{ width: 150 }}>Arms</th>
          </tr>
        </thead>
        <tbody>
          {results.map((item) => (
            <tr key={`${item.rank}-${item.video_id}-${item.frame_id}`}>
              <td className="mono">{item.rank}</td>
              <td>
                <Thumb
                  url={item.keyframe_url}
                  path={item.keyframe_path}
                  alt={`${item.video_id} ${item.frame_id}`}
                  width={thumbWidth}
                />
              </td>
              <td className="mono">
                {item.video_id} / {item.frame_id}
              </td>
              <td className="mono">{clock(item.pts_time)}</td>
              <td className="mono">{item.score.toFixed(4)}</td>
              <td
                style={{
                  maxWidth: 320,
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                  color: "var(--color-neutral-400)",
                }}
              >
                {item.title}
              </td>
              <td
                className="mono"
                style={{ color: "var(--color-neutral-500)" }}
              >
                {armSummary(item)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div
        style={{
          padding: "8px 16px",
          fontSize: 11,
          color: "var(--color-neutral-500)",
        }}
      >
        ảnh keyframe {withImages}/{results.length}
        {withImages < results.length &&
          ` — ${results.length - withImages} slot chỉ có keyframe_path trong kho BTC`}
      </div>
    </>
  );
}

export interface ReviewTableProps {
  workspaceId: string;
  queryId: string;
  queryType: AicQueryType;
  slots: OperatorSlot[];
  focus: number;
  thumbWidth: number;
  groups: RoledGroup[];
  mappedOnly: boolean | null;
  selectedOriginalRanks: number[];
  onFocus: (index: number) => void;
  onMoveToRank: (index: number, rank: number) => void;
  onToggleRemoved: (index: number) => void;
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
  onSubmissionSelection: (action: "add" | "remove", originalRank: number) => void;
}

export default function ReviewTable({
  workspaceId,
  queryId,
  queryType,
  slots,
  focus,
  thumbWidth,
  groups,
  mappedOnly,
  selectedOriginalRanks,
  onFocus,
  onMoveToRank,
  onToggleRemoved,
  onApproveOriginal,
  onApproveSuggested,
  onApproveGroupFrame,
  onPickDecoded,
  onInjectMapped,
  onApproveWithinVideo,
  onImportKeyframe,
  onUnapprove,
  onReason,
  onSubmissionSelection,
}: ReviewTableProps) {
  /**
   * Both of these belong to *the focused row*, so they are stamped with it and
   * derived rather than reset in an effect: when the focus moves, last row's
   * half-typed rank and chosen moment are simply not the current row's, and
   * there is no frame in which the new row is drawn with the old row's values.
   */
  const [rankEdit, setRankEdit] = useState({ focus: -1, value: "" });
  const [eventPick, setEventPick] = useState({ focus: -1, index: 0 });
  const rankDraft =
    rankEdit.focus === focus ? rankEdit.value : String(focus + 1);
  const eventIndex = eventPick.focus === focus ? eventPick.index : 0;
  const setEventIndex = (index: number) => setEventPick({ focus, index });

  const roleOf = (slot: OperatorSlot): string => {
    if (!slot.collisionGroupId) return "";
    const group = groups.find((g) => g.id === slot.collisionGroupId);
    const member = group?.members.find((m) => m.rank === slot.originalRank);
    return member?.role ?? "";
  };

  /** Frames the *other* members of this row's group hold or have vacated. */
  const candidatesFor = (slot: OperatorSlot) => {
    const group = groups.find((g) => g.id === slot.collisionGroupId);
    if (!group) return [];
    const seen = new Set<number>();
    const out: { frameId: number; fromRank: number; keyframeUrl: string }[] =
      [];
    for (const member of group.members) {
      if (member.machineFrameId === null || seen.has(member.machineFrameId))
        continue;
      seen.add(member.machineFrameId);
      out.push({
        frameId: member.machineFrameId,
        fromRank: member.rank,
        keyframeUrl: member.machineKeyframeUrl,
      });
    }
    return out.sort((a, b) => a.frameId - b.frameId);
  };

  return (
    <table className="aic-table">
      <thead>
        <tr>
          <th style={{ width: 56 }}>Rank</th>
          <th style={{ width: thumbWidth + 24 }}>Ảnh</th>
          <th>Video / frame</th>
          <th style={{ width: 60 }}>Giờ</th>
          <th style={{ width: 180 }}>M / S / A</th>
          <th style={{ width: 130 }}>Nhóm</th>
          <th style={{ width: 66 }}>Score</th>
          <th>Tiêu đề</th>
          <th style={{ width: 130 }}>Arms</th>
          <th style={{ width: 145 }}>Submission</th>
          <th style={{ width: 60 }} />
        </tr>
      </thead>
      <tbody>
        {slots.map((slot, index) => {
          const focused = index === focus;
          const submitted = exportFrameId(slot);
          const videoTitle = reviewVideoTitle(slot, slots);
          const role = roleOf(slot);
          const decoded = slot.approvalSource === "decoded_manual";
          const manualImport = ["manual_keyframe_import", "manual_injection", "within_video_search"].includes(slot.approvalSource ?? "");
          const humanCandidate = manualImport || slot.approvalSource === "decoded_manual";
          const decodedBlocked = decoded && mappedOnly !== false;
          const submittedPosition = selectedOriginalRanks.indexOf(slot.originalRank) + 1;
          return (
            <Fragment key={`${slot.originalRank}-${slot.video_id}`}>
              <tr
                data-rank={index + 1}
                data-focused={focused}
                data-removed={slot.removed}
                onClick={() => onFocus(index)}
                style={{ cursor: "pointer" }}
              >
                <td className="mono">
                  {focused ? (
                    <input
                      className="aic-input mono"
                      style={{
                        width: 46,
                        minHeight: 22,
                        padding: "1px 4px",
                        fontSize: 11,
                      }}
                      value={rankDraft}
                      onChange={(e) =>
                        setRankEdit({ focus, value: e.target.value })
                      }
                      onKeyDown={(e) => {
                        if (e.key !== "Enter") return;
                        e.preventDefault();
                        const target = Number(rankDraft);
                        if (Number.isInteger(target) && target >= 1) {
                          onMoveToRank(index, target - 1);
                        }
                      }}
                      onClick={(e) => e.stopPropagation()}
                      title="type a rank and press Enter to move this row there"
                    />
                  ) : (
                    index + 1
                  )}
                </td>
                <td>
                  <Thumb
                    url={slot.keyframe_url}
                    path={slot.keyframe_path}
                    alt={`${exportVideoId(slot)} ${submitted}`}
                    width={thumbWidth}
                  />
                </td>
                <td className="mono">
                  {exportVideoId(slot)} / {submitted}
                  {slot.frame_ids.length > 1 && (
                    <span style={{ color: "var(--color-neutral-500)" }}>
                      {" "}
                      +{slot.frame_ids.length - 1}
                    </span>
                  )}
                </td>
                <td className="mono">{clock(slot.pts_time)}</td>
                <td>
                  <span className="aic-msa">
                    <span
                      className="aic-m"
                      title={`Machine evidence: ${slot.machine?.videoId ?? "?"}:${slot.machine?.frameId ?? "?"} — immutable retrieval carrier`}
                    >
                      M {slot.machine?.frameId ?? "—"}
                    </span>
                    <span
                      className="aic-s"
                      title={
                        slot.centerSuggestedFrameId == null
                          ? "centring proposed nothing for this row"
                          : "centring's proposal — advisory until approved"
                      }
                    >
                      S {slot.centerSuggestedFrameId ?? "—"}
                    </span>
                    <span
                      className="aic-a"
                      title={
                        slot.approvedFrameId == null
                          ? "nobody has ruled on this row"
                          : `approved by a person: ${slot.approvalSource}`
                      }
                    >
                      A {slot.approvedFrameId ?? "—"}
                    </span>
                  </span>
                  {manualImport && (
                    <span
                      className="aic-tag aic-tag-outline"
                      title="Human review edit; immutable machine evidence is retained separately"
                    >
                      HUMAN IMPORT
                    </span>
                  )}
                  {decoded && (
                    <span
                      className="aic-tag aic-tag-outline"
                      style={{ marginLeft: 6 }}
                      title={
                        decodedBlocked
                          ? "this round is mapped-only (or the policy is unknown) — a decoded frame blocks the pack"
                          : "a frame decoded from the video and looked at"
                      }
                    >
                      VIDEO FRAME{decodedBlocked ? " · chặn" : ""}
                    </span>
                  )}
                </td>
                <td>
                  {slot.collisionGroupId && (
                    <span
                      style={{
                        display: "inline-flex",
                        gap: 5,
                        alignItems: "center",
                      }}
                    >
                      <span className="mono" style={{ fontSize: 11 }}>
                        {slot.collisionGroupId}
                      </span>
                      {role && (
                        <span
                          className={
                            role === "STAYER"
                              ? "aic-tag aic-tag-accent"
                              : "aic-tag aic-tag-neutral"
                          }
                          title={
                            role === "STAYER"
                              ? "what this row submits is still its own machine identity — the label follows identity, not position, so reordering does not change it"
                              : "a suggestion or an approval sent this row to a different identity"
                          }
                        >
                          {role}
                        </span>
                      )}
                    </span>
                  )}
                </td>
                <td
                  className="mono"
                  title={
                    humanCandidate
                      ? "No retrieval score for this human-selected candidate; machine evidence is retained separately"
                      : undefined
                  }
                >
                  {humanCandidate ? "—" : slot.score.toFixed(4)}
                </td>
                <td
                  title={videoTitle || "Chưa có tiêu đề cho video này"}
                  style={{
                    minWidth: 160,
                    maxWidth: 320,
                    whiteSpace: "normal",
                    overflowWrap: "anywhere",
                    color: "var(--color-neutral-400)",
                  }}
                >
                  {videoTitle || "—"}
                </td>
                <td
                  className="mono"
                  style={{ color: "var(--color-neutral-500)", fontSize: 10 }}
                >
                  {humanCandidate ? "human edit" : armSummary(slot)}
                </td>
                <td>
                  <button
                    type="button"
                    className={
                      submittedPosition
                        ? "aic-btn aic-btn-sm aic-btn-selected"
                        : "aic-btn aic-btn-sm"
                    }
                    disabled={Boolean(slot.removed)}
                    onClick={(event) => {
                      event.stopPropagation();
                      onSubmissionSelection(
                        submittedPosition ? "remove" : "add",
                        slot.originalRank,
                      );
                    }}
                    title={
                      slot.removed
                        ? "Restore this candidate before selecting it"
                        : submittedPosition
                          ? `Explicitly selected as submission #${submittedPosition}; REVIEWED is separate`
                          : "Add this candidate to the explicit submission list"
                    }
                  >
                    {submittedPosition
                      ? `✓ Submitted #${submittedPosition}`
                      : "Add to submission"}
                  </button>
                </td>
                <td>
                  <button
                    type="button"
                    className="aic-btn aic-btn-sm"
                    onClick={(e) => {
                      e.stopPropagation();
                      onToggleRemoved(index);
                    }}
                    title={
                      slot.removed
                        ? "put this row back into the submission"
                        : "exclude this row — it stays visible so the decision can be undone"
                    }
                  >
                    {slot.removed ? "khôi phục" : "loại"}
                  </button>
                </td>
              </tr>
              {focused && (
                <tr>
                   <td colSpan={11} style={{ padding: "6px 16px 12px" }}>
                    <FrameDrawer
                      workspaceId={workspaceId}
                      queryId={queryId}
                      queryType={queryType}
                      slot={slot}
                      allSlots={slots}
                      index={index}
                      groupCandidates={candidatesFor(slot)}
                      mappedOnly={mappedOnly}
                      slotCount={slots.length}
                      onApproveOriginal={onApproveOriginal}
                      onApproveSuggested={onApproveSuggested}
                      onApproveGroupFrame={onApproveGroupFrame}
                      onPickDecoded={onPickDecoded}
                      onInjectMapped={onInjectMapped}
                      onApproveWithinVideo={onApproveWithinVideo}
                      onImportKeyframe={onImportKeyframe}
                      onUnapprove={onUnapprove}
                      onReason={onReason}
                      eventIndex={eventIndex}
                      onEventIndex={setEventIndex}
                    />
                  </td>
                </tr>
              )}
            </Fragment>
          );
        })}
      </tbody>
    </table>
  );
}
