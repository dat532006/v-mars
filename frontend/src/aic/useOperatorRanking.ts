import { useCallback, useMemo, useState } from "react";
import {
  assignCollisionGroups,
  collisionBlockedReason,
  collisionGroups,
  duplicateSlotCount,
  unresolvedCollisionCount,
} from "./collision.ts";
import { pickFrame, pickedFrameCount } from "./framePick.ts";
import {
  clearSavedRanking,
  ownerMatches,
  readSavedRanking,
  writeSavedRanking,
  type RankingOwner,
} from "./rankingStorage.ts";
import {
  applyCenterSuggestions,
  approvalCounts,
  approveGroupFrame,
  approveOriginal,
  approveSuggested,
  centerMovesFor,
  unapprove,
  type ApprovalSource,
  type FrameMeta,
} from "./reviewFrame.ts";
import type { AicQueryType, AicResultItem, OperatorSlot } from "./types";

/**
 * The operator's working order for one query.
 *
 * Design constraint from Plan32GB §2.2: the engine puts the answer somewhere in
 * the top 100 for 67% of queries but at rank 1 for only 22%. The whole point of
 * this screen is letting a human close that gap fast, so every mutation here is
 * a *reorder of the ranked list*, never a "pick one answer" — the submission is
 * always the full ordered list.
 *
 * State survives a reload (localStorage, keyed by query id). At 2 a.m. with 10
 * minutes per query, losing a reviewed order to an accidental refresh is a real
 * scoring risk, not a cosmetic one.
 *
 * **Every list carries its owner** (`{queryId, queryType, snapshotId}`, set from
 * the search response that produced it, never from the live form). That is the
 * R01 fix: changing the query id box no longer re-points this hook's storage
 * key at a different query, and `stale` tells the screen the list on display
 * does not belong to the query now selected.
 */
export function useOperatorRanking(queryId: string, queryType: AicQueryType) {
  const [slots, setSlots] = useState<OperatorSlot[]>([]);
  const [owner, setOwner] = useState<RankingOwner | null>(null);
  const [focus, setFocus] = useState(0);
  const [dirty, setDirty] = useState(false);
  /**
   * The last persist attempt failed (quota, private mode, storage disabled).
   * Reordering still works in memory; the point is that the operator learns
   * this now rather than from an empty screen after a refresh.
   */
  const [persistFailed, setPersistFailed] = useState(false);

  /** True when slots are on screen but belong to a different query/type. */
  const stale = slots.length > 0 && !ownerMatches(owner, queryId, queryType);

  /**
   * Adopt a fresh search result. Identity comes from the *response*, not from
   * the current props: an in-flight search that lands after the operator has
   * moved on must still be labelled with the query it was actually run for.
   */
  const load = useCallback(
    (results: AicResultItem[], nextOwner: RankingOwner): boolean => {
      setSlots(
        results.map((r) => ({
          ...r,
          originalRank: r.rank,
          removed: false,
        })),
      );
      setOwner(nextOwner);
      setFocus(0);
      setDirty(false);
      setPersistFailed(false);
      return true;
    },
    [],
  );

  /** Restore a saved order for this query, if one exists. Returns true if restored. */
  const restore = useCallback((): boolean => {
    const saved = readSavedRanking(window.localStorage, queryId);
    if (saved === null || saved.queryType !== queryType) return false;
    setSlots(saved.slots);
    setOwner({
      queryId: saved.queryId,
      queryType: saved.queryType,
      snapshotId: saved.snapshotId,
    });
    setFocus(0);
    setDirty(true);
    // Just read from storage; there is nothing to write back, and any earlier
    // failure no longer describes what is on screen.
    setPersistFailed(false);
    return true;
  }, [queryId, queryType]);

  /**
   * Write the order through to storage and record whether it landed.
   *
   * Called from the mutations rather than from an effect on `slots`: persisting
   * is something a keystroke *does*, not state React has to synchronise, and
   * setting `persistFailed` from inside an effect is the cascading render
   * `react-hooks/set-state-in-effect` warns about. Keyed off `owner.queryId`,
   * so it can only ever write into the storage slot of the query the list came
   * from (R01).
   */
  const persist = useCallback(
    (next: OperatorSlot[]) => {
      if (owner === null || next.length === 0) return;
      setPersistFailed(!writeSavedRanking(window.localStorage, owner, next));
    },
    [owner],
  );

  /**
   * Land a change: re-detect collisions, then set and persist.
   *
   * Group ids have to be recomputed on every mutation, not stamped once when
   * the centring report is loaded. Accepting a suggestion is precisely what
   * *creates* a collision — the report is advisory, so at load time there is
   * nothing to detect yet — and a group that exists but carries no id renders
   * nowhere, which would leave the operator with a blocked export and no panel
   * to resolve it in.
   *
   * Stamping is unconditional. It used to run only while a CLI ranking was
   * pinned, which left the search path in the one state nothing can act on:
   * `collisionBlockedReason` is computed for every list and would refuse the
   * export, while the panel that resolves a group had no group id to render.
   * Retrieval does not produce duplicate slots, so on the search path this
   * costs a pass over the array and changes nothing.
   */
  const commit = useCallback(
    (next: OperatorSlot[]) => {
      const stamped = assignCollisionGroups(next);
      setSlots(stamped);
      setDirty(true);
      persist(stamped);
    },
    [persist],
  );

  /**
   * Load an `aic_center_in_shot --report` file as *suggestions*.
   *
   * Writes `centerSuggestedFrameId` and the collision group ids, and nothing
   * else. No exported frame moves; that is the measured bar (8100 rows, zero
   * changes) and the reason this is not simply a rewrite of the ranking.
   */
  const loadSuggestions = useCallback(
    (
      report: unknown,
      metaFor?: Map<string, FrameMeta>,
    ): { applied: number; mismatched: number; groups: number } => {
      if (owner === null) return { applied: 0, mismatched: 0, groups: 0 };
      const moves = centerMovesFor(report, owner.queryId);
      const result = applyCenterSuggestions(slots, moves, metaFor);
      commit(result.slots);
      return {
        applied: result.applied,
        mismatched: result.mismatched,
        groups: collisionGroups(assignCollisionGroups(result.slots)).length,
      };
    },
    [owner, slots, commit],
  );

  /**
   * Record a human decision about one slot's frame.
   *
   * The only writer of `approvedFrameId`. `decoded_manual` is not routed here —
   * it arrives through `setSlotFrame`, because picking a decoded frame is the
   * same gesture it has always been and goes through `pickFrame`.
   */
  const approve = useCallback(
    (index: number, source: ApprovalSource, frameId?: number, meta?: FrameMeta) => {
      let next = slots;
      if (source === "original") next = approveOriginal(slots, index);
      else if (source === "center_suggestion") next = approveSuggested(slots, index, meta);
      else if (source === "group_reassignment" && frameId !== undefined) {
        next = approveGroupFrame(slots, index, frameId, meta);
      }
      if (next === slots) return;
      commit(next);
    },
    [slots, commit],
  );

  /** Withdraw an approval; the engine's frame comes back with its own metadata. */
  const unapproveSlot = useCallback(
    (index: number) => {
      const next = unapprove(slots, index);
      if (next === slots) return;
      commit(next);
    },
    [slots, commit],
  );

  const move = useCallback(
    (from: number, to: number) => {
      if (from < 0 || from >= slots.length) return;
      const target = Math.max(0, Math.min(slots.length - 1, to));
      if (target === from) return;
      const next = slots.slice();
      const [item] = next.splice(from, 1);
      next.splice(target, 0, item);
      setSlots(next);
      setFocus(target);
      setDirty(true);
      persist(next);
    },
    [slots, persist],
  );

  /** The one-key action: send the focused candidate to rank 1. */
  const promoteToTop = useCallback(
    (index: number) => move(index, 0),
    [move],
  );

  const nudge = useCallback(
    (index: number, delta: number) => move(index, index + delta),
    [move],
  );

  /**
   * Exclude a slot. Not a delete: an excluded slot stays in the list, greyed,
   * so the operator can see and undo what they dropped. Only non-excluded slots
   * are exported.
   */
  const toggleRemoved = useCallback(
    (index: number) => {
      const next = slots.map((s, i) => (i === index ? { ...s, removed: !s.removed } : s));
      commit(next);
    },
    [slots, commit],
  );

  /**
   * Replace a slot's frame with one the operator decoded from the video (A4).
   *
   * Persisted like any other mutation: a picked frame is the most expensive
   * thing on the screen to reproduce — it took opening the video and looking —
   * so losing it to a refresh would be worse than losing a reorder.
   */
  const setSlotFrame = useCallback(
    (index: number, frameId: number, eventIndex = 0) => {
      const next = pickFrame(slots, index, frameId, eventIndex);
      if (next === slots) return;
      commit(next);
    },
    [slots, commit],
  );

  const reset = useCallback(() => {
    const next = slots
      .map((s) => ({ ...s, removed: false }))
      .sort((a, b) => a.originalRank - b.originalRank);
    setSlots(next);
    setFocus(0);
    setDirty(false);
    setPersistFailed(false);
    if (owner === null) return;
    clearSavedRanking(window.localStorage, owner.queryId);
  }, [owner, slots]);

  const moveFocus = useCallback(
    (delta: number) =>
      setFocus((f) => Math.max(0, Math.min(slots.length - 1, f + delta))),
    [slots.length],
  );

  /** Slots that will actually be submitted, in submission order. */
  const exportable = useMemo(() => slots.filter((s) => !s.removed), [slots]);

  /** How many of the top 20 the human actually touched — shown in the header. */
  const reorderedCount = useMemo(
    () => slots.filter((s, i) => s.originalRank !== i + 1).length,
    [slots],
  );

  /** How many slots now hold a frame decoded from the video, not a keyframe. */
  const pickedCount = useMemo(() => pickedFrameCount(slots), [slots]);

  /** The collision groups as the panel shows them, recomputed on every change. */
  const groups = useMemo(() => collisionGroups(slots), [slots]);
  const unresolvedCollisions = useMemo(() => unresolvedCollisionCount(slots), [slots]);
  /** Wasted slots — the number that has to reach zero, not the group count. */
  const duplicateSlots = useMemo(() => duplicateSlotCount(slots), [slots]);
  /** Empty when nothing collides; fed straight into the export gate. */
  const collisionBlocked = useMemo(() => collisionBlockedReason(slots), [slots]);
  const approvals = useMemo(() => approvalCounts(slots), [slots]);

  return {
    slots,
    owner,
    stale,
    persistFailed,
    focus,
    setFocus,
    dirty,
    load,
    restore,
    move,
    promoteToTop,
    nudge,
    toggleRemoved,
    setSlotFrame,
    reset,
    moveFocus,
    exportable,
    reorderedCount,
    pickedCount,
    // Review layer. Inert until something writes a `machine` record on a slot;
    // see the note on `loadMachineSlots` in reviewFrame.ts.
    loadSuggestions,
    approve,
    unapproveSlot,
    groups,
    unresolvedCollisions,
    duplicateSlots,
    collisionBlocked,
    approvals,
  };
}
