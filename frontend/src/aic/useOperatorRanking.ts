import { useCallback, useMemo, useState } from "react";
import { pickFrame, pickedFrameCount } from "./framePick";
import {
  clearSavedRanking,
  ownerMatches,
  readSavedRanking,
  writeSavedRanking,
  type RankingOwner,
} from "./rankingStorage";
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
  const load = useCallback((results: AicResultItem[], nextOwner: RankingOwner) => {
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
  }, []);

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
      setSlots(next);
      setDirty(true);
      persist(next);
    },
    [slots, persist],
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
      setSlots(next);
      setDirty(true);
      persist(next);
    },
    [slots, persist],
  );

  const reset = useCallback(() => {
    setSlots((prev) =>
      prev
        .map((s) => ({ ...s, removed: false }))
        .sort((a, b) => a.originalRank - b.originalRank),
    );
    setFocus(0);
    setDirty(false);
    setPersistFailed(false);
    if (owner !== null) clearSavedRanking(window.localStorage, owner.queryId);
  }, [owner]);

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
  };
}
