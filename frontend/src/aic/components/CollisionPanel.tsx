/**
 * FE-9 — the collision groups, side by side, with the pictures.
 *
 * The rehearsal resolved 43 groups by opening two JPEGs from a CSV column and
 * comparing them by eye. This is that, without the file manager: every member
 * of a group on one row, the engine's frame and the frame it would submit as
 * images next to each other, and the candidates as buttons — because every
 * candidate worth choosing is already some member's machine frame.
 *
 * It resolves nothing on its own. Each button is one person's decision, and
 * `resolved` is recomputed from the frames afterwards, so a group that has been
 * clicked at twice without becoming unique still reads UNRESOLVED.
 */

import { aicAssetUrl } from "../api.ts";
import type { CollisionGroup, CollisionMember } from "../collision.ts";
import type { FrameMeta } from "../reviewFrame.ts";

export interface CollisionPanelProps {
  groups: CollisionGroup[];
  duplicateSlots: number;
  blockedReason: string;
  onApproveOriginal: (index: number) => void;
  onApproveSuggested: (index: number) => void;
  onAssign: (index: number, frameId: number, meta?: FrameMeta) => void;
  onFocus: (index: number) => void;
}

/** One candidate a member may be sent to, with the picture that proves it. */
interface Candidate {
  frameId: number;
  meta: FrameMeta;
  fromRank: number;
}

function candidatesFor(group: CollisionGroup): Candidate[] {
  const seen = new Set<number>();
  const out: Candidate[] = [];
  for (const member of group.members) {
    if (member.machineFrameId == null || seen.has(member.machineFrameId)) continue;
    seen.add(member.machineFrameId);
    out.push({
      frameId: member.machineFrameId,
      fromRank: member.rank,
      meta: {
        n: member.machineN,
        ptsTime: member.machinePtsTime,
        keyframeUrl: member.machineKeyframeUrl,
        keyframePath: member.machineKeyframePath,
      },
    });
  }
  return out.sort((a, b) => a.frameId - b.frameId);
}

function Thumb({ url, label }: { url: string; label: string }) {
  if (!url) {
    return (
      <div
        className="flex h-16 w-24 shrink-0 items-center justify-center rounded border text-[10px] text-slate-400"
        style={{ borderColor: "var(--border-subtle)" }}
        title="no keyframe image on this server"
      >
        no image
      </div>
    );
  }
  return (
    <img
      src={aicAssetUrl(url)}
      alt={label}
      title={label}
      loading="lazy"
      className="h-16 w-24 shrink-0 rounded border object-cover"
      style={{ borderColor: "var(--border-subtle)" }}
    />
  );
}

function MemberRow({
  member,
  candidates,
  onApproveOriginal,
  onApproveSuggested,
  onAssign,
  onFocus,
}: {
  member: CollisionMember;
  candidates: Candidate[];
} & Omit<CollisionPanelProps, "groups" | "duplicateSlots" | "blockedReason">) {
  const machine = member.machineFrameId;
  return (
    <div
      className="flex items-start gap-3 border-t px-3 py-2"
      style={{ borderColor: "var(--border-subtle)" }}
    >
      <button
        type="button"
        onClick={() => onFocus(member.index)}
        className="w-14 shrink-0 text-left font-mono text-[12px] underline decoration-dotted"
        title="show this rank in the list"
      >
        #{member.rank}
      </button>

      <Thumb url={member.machineKeyframeUrl} label={`machine ${machine ?? "?"}`} />
      <Thumb url={member.currentKeyframeUrl} label={`submits ${member.exportFrameId}`} />

      <div className="min-w-0 flex-1 font-mono text-[11px] leading-5">
        <div>
          <span className="text-slate-500">machine</span> {machine ?? "—"}
          {member.suggestedFrameId != null && (
            <>
              {" · "}
              <span className="text-slate-500">suggested</span> {member.suggestedFrameId}
            </>
          )}
          {" · "}
          <span className="text-slate-500">approved</span>{" "}
          {member.approvedFrameId ?? "—"}
          {member.approvalSource ? ` (${member.approvalSource})` : ""}
        </div>
        <div>
          <span className="text-slate-500">submits</span>{" "}
          <strong>{member.exportFrameId}</strong>
          {member.removed && <span className="ml-2 text-amber-700">excluded</span>}
        </div>
      </div>

      <div className="flex shrink-0 flex-wrap items-center gap-1 text-[11px]">
        <button
          type="button"
          onClick={() => onApproveOriginal(member.index)}
          className="rounded border px-2 py-0.5"
          style={{ borderColor: "var(--border-subtle)" }}
          title="approve the frame retrieval chose for this rank"
        >
          keep {machine ?? "machine"}
        </button>
        <button
          type="button"
          onClick={() => onApproveSuggested(member.index)}
          disabled={member.suggestedFrameId == null}
          className="rounded border px-2 py-0.5 disabled:opacity-40"
          style={{ borderColor: "var(--border-subtle)" }}
          title="approve the centring suggestion for this rank"
        >
          suggestion
        </button>
        {candidates
          .filter((candidate) => candidate.frameId !== machine)
          .map((candidate) => (
            <button
              key={candidate.frameId}
              type="button"
              onClick={() => onAssign(member.index, candidate.frameId, candidate.meta)}
              className="rounded border px-2 py-0.5"
              style={{ borderColor: "var(--border-subtle)" }}
              title={`take #${candidate.fromRank}'s machine frame — a group decision, recorded as group_reassignment`}
            >
              take {candidate.frameId}
            </button>
          ))}
      </div>
    </div>
  );
}

export default function CollisionPanel({
  groups,
  duplicateSlots,
  blockedReason,
  onApproveOriginal,
  onApproveSuggested,
  onAssign,
  onFocus,
}: CollisionPanelProps) {
  if (groups.length === 0) return null;
  const unresolved = groups.filter((group) => !group.resolved);

  return (
    <section
      className="border-b"
      style={{ background: "var(--color-surface)", borderColor: "var(--border-subtle)" }}
    >
      <div className="flex flex-wrap items-center gap-3 px-4 py-2 text-[12px]">
        <strong>COLLISION GROUPS</strong>
        <span className="font-mono">
          {groups.length} group(s) · {unresolved.length} unresolved · {duplicateSlots} wasted
          slot(s)
        </span>
        {blockedReason ? (
          <span className="text-amber-800">{blockedReason}</span>
        ) : (
          <span className="text-emerald-700">
            every group resolved — no slot answers with a frame another rank already
            answers with
          </span>
        )}
      </div>

      <div className="max-h-72 overflow-y-auto">
        {groups.map((group) => {
          const candidates = candidatesFor(group);
          return (
            <div
              key={group.id}
              className="border-t"
              style={{ borderColor: "var(--border-subtle)" }}
            >
              <div className="flex items-center gap-3 px-3 py-1 text-[11px]">
                <strong className="font-mono">{group.id}</strong>
                <span className="font-mono text-slate-500">{group.videoId}</span>
                <span className="text-slate-500">{group.members.length} members</span>
                <span
                  className={
                    group.resolved
                      ? "rounded bg-emerald-100 px-1.5 py-0.5 text-emerald-800"
                      : "rounded bg-amber-100 px-1.5 py-0.5 text-amber-800"
                  }
                >
                  {group.resolved ? "resolved" : "UNRESOLVED"}
                </span>
              </div>
              {group.members.map((member) => (
                <MemberRow
                  key={`${group.id}-${member.rank}`}
                  member={member}
                  candidates={candidates}
                  onApproveOriginal={onApproveOriginal}
                  onApproveSuggested={onApproveSuggested}
                  onAssign={onAssign}
                  onFocus={onFocus}
                />
              ))}
            </div>
          );
        })}
      </div>
    </section>
  );
}
