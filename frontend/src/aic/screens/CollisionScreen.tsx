/**
 * 3f — the collision panel.
 *
 * A collision is two ranks answering with the same `(video_id, frame_id)`. The
 * second one scores nothing, so the panel counts **wasted slots**, not groups:
 * three ranks on one frame waste two slots, and an operator told "1 collision"
 * would fix one of them and move on.
 *
 * Three deliberate absences:
 *
 * - **No "Auto fix all".** The one rule that could be automated — leave the row
 *   that did not move, re-point the others — was measured on the real q8 round
 *   and took 44 wasted slots to 24. A button that half-works on a submission
 *   deadline is worse than no button.
 * - **Excluding a member is not a resolution.** It removes the duplicate by
 *   removing the answer. The panel says so where the button is.
 * - **No TRAKE.** The domain is decided by `query.type`, so a TRAKE round with
 *   `n_events = 1` is still out of scope here — its identity is the tuple.
 */

import { useMemo, useState } from "react";
import { Banner, BlockedButton, Icon, Num, Thumb } from "../components/ConsoleBits";
import { ICONS } from "../components/icons";
import { nextUnresolved, stayerNote } from "../collisionRoles";
import type { RoledGroup, RoledMember } from "../collisionRoles";
import type { WorkspaceController } from "../useWorkspace";

function MemberCard({
  member,
  group,
  ctrl,
}: {
  member: RoledMember;
  group: RoledGroup;
  ctrl: WorkspaceController;
}) {
  const seen = new Set<number>();
  const candidates = group.members.filter((other) => {
    if (other.machineFrameId === null) return false;
    if (other.machineFrameId === member.exportFrameId) return false;
    if (seen.has(other.machineFrameId)) return false;
    seen.add(other.machineFrameId);
    return true;
  });

  return (
    <div
      className="aic-card"
      style={{
        flex: "1 1 240px",
        minWidth: 240,
        opacity: member.removed ? 0.55 : 1,
        borderColor:
          member.role === "STAYER" ? "var(--color-accent-700)" : "var(--color-neutral-800)",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <span className="mono" style={{ fontSize: 12 }}>
          rank {member.rank}
        </span>
        <span
          className={
            member.role === "STAYER" ? "aic-tag aic-tag-accent" : "aic-tag aic-tag-neutral"
          }
          title={
            member.role === "STAYER"
              ? "still submits its own machine identity — this label follows identity, never rank"
              : member.role === "MOVER"
                ? "a suggestion or an approval sent this row onto another identity"
                : "no machine record — this slot never went through a lock"
          }
        >
          {member.role}
        </span>
        {member.removed && <span className="aic-tag aic-tag-outline">đã loại</span>}
      </div>

      <Thumb
        url={member.currentKeyframeUrl || member.machineKeyframeUrl}
        path={member.machineKeyframePath}
        alt={`${member.videoId} ${member.exportFrameId}`}
        width={ctrl.thumbWidth + 40}
      />

      <div className="mono" style={{ fontSize: 11, lineHeight: 1.6 }}>
        <div>
          <span style={{ color: "var(--color-neutral-500)" }}>M </span>
          {member.machineFrameId ?? "—"}
          <span style={{ color: "var(--color-neutral-500)" }}> · S </span>
          {member.suggestedFrameId ?? "—"}
          <span style={{ color: "var(--color-neutral-500)" }}> · A </span>
          {member.approvedFrameId ?? "—"}
        </div>
        <div style={{ color: "var(--color-accent-100)" }}>
          nộp: {member.videoId} / {member.exportFrameId}
        </div>
      </div>

      <div style={{ display: "flex", gap: 5, flexWrap: "wrap" }}>
        <BlockedButton
          small
          blockedReason={
            member.machineFrameId === null
              ? "this slot has no machine record"
              : member.exportFrameId === member.machineFrameId
                ? "this row already submits its own machine frame"
                : ""
          }
          onClick={() => ctrl.approve(member.index, "original")}
          title="send this row back to the frame retrieval chose"
        >
          Về M {member.machineFrameId ?? "—"}
        </BlockedButton>
        {candidates.map((other) => (
          <BlockedButton
            key={other.rank}
            small
            blockedReason=""
            onClick={() =>
              ctrl.approve(member.index, "group_reassignment", other.machineFrameId ?? undefined)
            }
            title={`take frame ${other.machineFrameId}, rank ${other.rank}'s machine identity`}
          >
            → <span className="mono">{other.machineFrameId}</span>
          </BlockedButton>
        ))}
        <BlockedButton
          small
          blockedReason=""
          onClick={() => ctrl.toggleRemoved(member.index)}
          title={
            member.removed
              ? "put this row back — the collision comes back with it"
              : "excluding removes the answer, it does not resolve the collision: the group loses a slot instead of gaining an identity"
          }
        >
          {member.removed ? "khôi phục" : "loại"}
        </BlockedButton>
      </div>
    </div>
  );
}

export default function CollisionScreen({ ctrl }: { ctrl: WorkspaceController }) {
  const { selected, groups } = ctrl;
  const [openId, setOpenId] = useState<string | null>(null);

  const unresolved = useMemo(() => groups.filter((g) => !g.resolved), [groups]);
  const open = useMemo(
    () => groups.find((g) => g.id === openId) ?? unresolved[0] ?? groups[0] ?? null,
    [groups, openId, unresolved],
  );

  if (!selected) {
    return <Banner tone="quiet">Chọn một query đã LOCK để xem va chạm.</Banner>;
  }
  if (!selected.locked) {
    return (
      <Banner tone="quiet">
        Chưa Machine LOCK — chưa có quyết định nào để va chạm với nhau.
      </Banner>
    );
  }
  if (selected.query_type === "trake") {
    return (
      <Banner tone="quiet">
        TRAKE không nằm trong miền va chạm: identity của một đáp án TRAKE là cả tuple sự kiện, không
        phải khoảnh khắc đầu tiên. Miền được quyết bằng <span className="mono">query.type</span>, nên
        n_events = 1 vẫn nằm ngoài.
      </Banner>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div className="aic-card" style={{ flexDirection: "row", alignItems: "center", gap: 14 }}>
        <div className="aic-metric">
          <span className="aic-metric-value">
            <Num value={ctrl.duplicateSlots} />
          </span>
          <span className="aic-metric-label">slot phí</span>
        </div>
        <div className="aic-metric">
          <span className="aic-metric-value">
            <Num value={unresolved.length} />
          </span>
          <span className="aic-metric-label">nhóm chưa giải</span>
        </div>
        <div className="aic-metric">
          <span className="aic-metric-value">
            <Num value={groups.length} />
          </span>
          <span className="aic-metric-label">tổng nhóm</span>
        </div>
        <div style={{ flex: 1, fontSize: 12, color: "var(--color-neutral-400)" }}>
          Ba rank cùng một frame làm phí <strong>hai</strong> slot, không phải một. Con số phải về 0
          là số slot phí.
        </div>
        <BlockedButton
          blockedReason={unresolved.length === 0 ? "every group is resolved" : ""}
          onClick={() => setOpenId(nextUnresolved(groups, open?.id ?? null)?.id ?? null)}
          title="open the next group that still submits a duplicate"
        >
          <Icon path={ICONS.collision} size={13} /> Nhóm chưa giải tiếp theo
        </BlockedButton>
      </div>

      {groups.length === 0 ? (
        <Banner tone="quiet">
          Không có hai rank nào cùng nộp một <span className="mono">(video_id, frame_id)</span>.
        </Banner>
      ) : (
        <>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {groups.map((group) => (
              <button
                key={group.id}
                type="button"
                className={
                  group.id === open?.id
                    ? "aic-btn aic-btn-sm aic-btn-primary"
                    : "aic-btn aic-btn-sm"
                }
                onClick={() => setOpenId(group.id)}
                title={`${group.videoId} frame ${group.collidingFrameId} · ${group.members.length} rank`}
              >
                <span className="mono">{group.id}</span>
                {!group.resolved && <span className="aic-dot" style={{ marginLeft: 4 }} />}
              </button>
            ))}
          </div>

          {open && (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span className="mono aic-tag aic-tag-neutral">{open.id}</span>
                <span className="mono" style={{ fontSize: 12 }}>
                  {open.videoId} / {open.collidingFrameId}
                </span>
                <span className="aic-tag aic-tag-outline">{open.members.length} rank</span>
                {open.resolved ? (
                  <span className="aic-chip">đã giải</span>
                ) : (
                  <span className="aic-chip aic-chip-blocked">
                    <span className="aic-dot" /> còn trùng
                  </span>
                )}
              </div>

              {stayerNote(open) && <Banner tone="quiet">{stayerNote(open)}</Banner>}

              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                {open.members.map((member) => (
                  <MemberCard key={member.rank} member={member} group={open} ctrl={ctrl} />
                ))}
              </div>
            </div>
          )}
        </>
      )}

      <Banner tone="quiet">
        Không có nút “Auto fix all”. Luật duy nhất tự động hoá được — giữ dòng chưa bị dời, trỏ
        những dòng còn lại sang frame khác — đo trên vòng q8 thật chỉ đưa 44 slot phí xuống 24. Một
        nút đúng một nửa vào đêm nộp bài tệ hơn là không có nút.
      </Banner>
    </div>
  );
}
