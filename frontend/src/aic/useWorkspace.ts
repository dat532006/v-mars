/**
 * The operator's working copy of one Round Workspace.
 *
 * The rule this hook exists to enforce: **the server is the authority, the
 * browser is the editor.** Mutations are computed here with the same pure
 * functions the review model has always used (`reviewFrame`, `collision`,
 * `framePick`) because reordering and approving are array transforms that
 * belong beside the renderer — but the result is sent to the server, and what
 * comes back replaces local state wholesale. Nothing on screen is a fact this
 * process invented and nowhere else knows about.
 *
 * `localStorage` appears exactly twice, and neither is authority:
 *
 * - **preferences** (which workspace was open, the operator's name, thumbnail
 *   size) — losing these costs a click;
 * - **a crash cache** of the slots for the query being reviewed, mirrored
 *   *after* a successful server save. It is read only when the API is
 *   unreachable, and then the screen goes read-only and says so. It can never
 *   be newer than the server, because it is only ever written after the server
 *   has already accepted the same bytes.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  assignCollisionGroups,
  collisionBlockedReason,
  collisionGroups,
  duplicateSlotCount,
  unresolvedCollisionCount,
} from "./collision.ts";
import { groupsWithRoles } from "./collisionRoles.ts";
import { pickFrame, pickedFrameCount } from "./framePick.ts";
import { readSavedRanking, writeSavedRanking } from "./rankingStorage.ts";
import {
  approvalCounts,
  approveGroupFrame,
  approveMappedFrame,
  approveOriginal,
  approveSuggested,
  exportFrameId,
  exportVideoId,
  injectMappedFrame,
  loadMachineSlots,
  unapprove,
  type ApprovalSource,
  type FrameMeta,
} from "./reviewFrame.ts";
import {
  queueBatchItems,
  runSequentialBatch,
  type BatchQueryItem,
  type BatchSearchState,
} from "./batchSearch.ts";
import type {
  AicFilmstripFrame,
  AicQueryType,
  OperatorSlot,
} from "./types";
import * as api from "./workspaceApi.ts";
import type {
  QueryView,
  SubmissionPolicy,
  WorkspaceView,
} from "./workspaceTypes";

const LAST_WORKSPACE_KEY = "vmars.aic.workspace.last";
const OPERATOR_KEY = "vmars.aic.operator";
const THUMB_KEY = "vmars.aic.thumb";

/** Read a preference without letting a disabled storage break the app. */
function pref(key: string, fallback = ""): string {
  try {
    return window.localStorage.getItem(key) ?? fallback;
  } catch {
    return fallback;
  }
}

function setPref(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    /* private mode — a lost preference is not worth a banner */
  }
}

export type ReviewMutation = {
  kind: api.ReviewKind;
  rank?: number | null;
  from?: string;
  to?: string;
  source?: string;
  reason?: string;
};

export function useWorkspace() {
  const [view, setView] = useState<WorkspaceView | null>(null);
  const [workspaceId, setWorkspaceId] = useState<string>(() =>
    pref(LAST_WORKSPACE_KEY),
  );
  const [selectedId, setSelectedId] = useState<string>("");
  const [busy, setBusy] = useState<string>("");
  const [error, setError] = useState<string>("");
  const [notice, setNotice] = useState<string>("");
  /** True when the last load failed and the screen is showing a cached copy. */
  const [offline, setOffline] = useState(false);
  const [operatorName, setOperatorNameState] = useState(() =>
    pref(OPERATOR_KEY),
  );
  const [thumbWidth, setThumbWidthState] = useState(
    () => Number(pref(THUMB_KEY, "92")) || 92,
  );
  /**
   * Local working copy of the selected query's slots.
   *
   * Kept separate from `view` so a mutation renders in the same frame the key
   * was pressed rather than after a round trip. Every write to it is followed
   * by a server save, and the server's answer overwrites it.
   */
  const [draft, setDraft] = useState<OperatorSlot[] | null>(null);
  const [focus, setFocus] = useState(0);
  const [batchSearch, setBatchSearch] = useState<BatchSearchState | null>(null);

  /**
   * Monotonic request counter. A slow response for the query the operator has
   * already moved on from must not paint over the one they are looking at now
   * — the same rule the old single-query screen kept with `searchSeq`, applied
   * to every workspace call rather than only to search.
   */
  const seq = useRef(0);
  const batchActive = useRef(false);

  const apply = useCallback((next: WorkspaceView) => {
    setView(next);
    setOffline(false);
    setWorkspaceId(next.workspace_id);
    setPref(LAST_WORKSPACE_KEY, next.workspace_id);
  }, []);

  const run = useCallback(
    async <T>(label: string, task: () => Promise<T>): Promise<T | null> => {
      if (batchActive.current) return null;
      const mine = ++seq.current;
      setBusy(label);
      setError("");
      try {
        const result = await task();
        return result;
      } catch (err) {
        if (mine === seq.current) {
          setError(api.apiErrorMessage(err));
          // A refusal leaves the console usable; a dead socket does not. The
          // screens go read-only until a load succeeds, because every control
          // on them writes through the server.
          if (api.isOffline(err)) setOffline(true);
        }
        return null;
      } finally {
        if (mine === seq.current) setBusy("");
      }
    },
    [],
  );

  /** Run a call whose answer is the whole workspace. */
  const mutate = useCallback(
    async (label: string, task: () => Promise<WorkspaceView>) => {
      const next = await run(label, task);
      if (next) apply(next);
      return next;
    },
    [run, apply],
  );

  const refresh = useCallback(
    async (id: string) => {
      if (!id) return;
      try {
        apply(await api.getWorkspace(id));
      } catch (err) {
        setError(api.apiErrorMessage(err));
        setOffline(true);
      }
    },
    [apply],
  );

  // Reopen the last workspace on mount. An operator who refreshes mid-review
  // lands back where they were rather than on a chooser. The fetch is written
  // out here rather than delegated to `refresh` so every state write happens in
  // a promise callback: nothing lands synchronously while the effect runs.
  useEffect(() => {
    const last = pref(LAST_WORKSPACE_KEY);
    if (!last) return;
    let cancelled = false;
    api
      .getWorkspace(last)
      .then((next) => {
        if (!cancelled) apply(next);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(api.apiErrorMessage(err));
        setOffline(true);
      });
    return () => {
      cancelled = true;
    };
  }, [apply]);

  const selected: QueryView | null = useMemo(() => {
    if (!view) return null;
    return view.queries.find((q) => q.query_id === selectedId) ?? null;
  }, [view, selectedId]);

  // The draft follows the selection and the server's copy of it. Reset on
  // identity change rather than merged: two different queries' slot arrays have
  // nothing to reconcile.
  const draftKey = `${selected?.query_id ?? ""}|${selected?.updated_at ?? ""}`;
  const lastDraftKey = useRef("");
  useEffect(() => {
    if (lastDraftKey.current === draftKey) return;
    lastDraftKey.current = draftKey;
    setDraft(selected ? selected.slots : null);
    setFocus(0);
  }, [draftKey, selected]);

  /**
   * Memoised because the fallback is a fresh `[]` on every render, and every
   * review action closes over this array: without it each render hands the
   * table a new `move`, `approve` and `toggleRemoved`, and a hundred-row list
   * re-renders on every keystroke in an unrelated box.
   */
  const slots = useMemo(
    () => draft ?? selected?.slots ?? [],
    [draft, selected],
  );

  /** Mirror the accepted slots so a dead API still shows the last good state. */
  const cache = useCallback((query: QueryView, next: OperatorSlot[]) => {
    const snapshot = query.lock?.snapshot_id;
    if (!snapshot) return;
    writeSavedRanking(
      window.localStorage,
      {
        queryId: query.query_id,
        queryType: query.query_type,
        snapshotId: snapshot,
      },
      next,
    );
  }, []);

  /** The cached slots for a query, when the server cannot be reached. */
  const cachedSlots = useCallback((queryId: string): OperatorSlot[] | null => {
    const saved = readSavedRanking(window.localStorage, queryId);
    return saved ? saved.slots : null;
  }, []);

  /**
   * Land a review mutation: stamp collision groups, show it, then save it.
   *
   * Stamping is unconditional, exactly as `commit()` in the old hook did after
   * the cleanup: `collisionBlockedReason` is computed for every list, so a
   * group that exists without an id would block the export with no panel to
   * resolve it in.
   */
  const commit = useCallback(
    async (next: OperatorSlot[], mutation: ReviewMutation) => {
      if (!view || !selected) return;
      const stamped = assignCollisionGroups(next);
      setDraft(stamped);
      const saved = await mutate("saving", () =>
        api.saveReview(view.workspace_id, selected.query_id, {
          slots: stamped,
          kind: mutation.kind,
          rank: mutation.rank,
          from: mutation.from,
          to: mutation.to,
          source: mutation.source,
          reason: mutation.reason,
          revision: view.revision,
        }),
      );
      if (saved) {
        const query = saved.queries.find(
          (q) => q.query_id === selected.query_id,
        );
        if (query) cache(query, query.slots);
      } else {
        // The save was refused — a stale revision, or a machine record the
        // server would not accept. Showing the rejected list would be a lie
        // about what is stored, so the server's copy comes back.
        setDraft(selected.slots);
      }
    },
    [view, selected, mutate, cache],
  );

  // --- review actions ------------------------------------------------------

  const move = useCallback(
    (from: number, to: number) => {
      if (from < 0 || from >= slots.length) return;
      const target = Math.max(0, Math.min(slots.length - 1, to));
      if (target === from) return;
      const next = slots.slice();
      const [item] = next.splice(from, 1);
      next.splice(target, 0, item);
      setFocus(target);
      void commit(next, {
        kind: "rank",
        rank: item.originalRank,
        from: String(from + 1),
        to: String(target + 1),
        source: "human",
      });
    },
    [slots, commit],
  );

  const promoteToTop = useCallback((index: number) => move(index, 0), [move]);
  const nudge = useCallback(
    (index: number, delta: number) => move(index, index + delta),
    [move],
  );

  const toggleRemoved = useCallback(
    (index: number) => {
      const slot = slots[index];
      if (!slot) return;
      const next = slots.map((s, i) =>
        i === index ? { ...s, removed: !s.removed } : s,
      );
      void commit(next, {
        kind: "exclude",
        rank: slot.originalRank,
        from: slot.removed ? "excluded" : "included",
        to: slot.removed ? "included" : "excluded",
        source: "human",
      });
    },
    [slots, commit],
  );

  const approve = useCallback(
    (
      index: number,
      source: ApprovalSource,
      frameId?: number,
      meta?: FrameMeta,
    ) => {
      const slot = slots[index];
      if (!slot) return;
      let next = slots;
      if (source === "original") next = approveOriginal(slots, index);
      else if (source === "center_suggestion")
        next = approveSuggested(slots, index, meta);
      else if (source === "group_reassignment" && frameId !== undefined) {
        next = approveGroupFrame(slots, index, frameId, meta);
      }
      if (next === slots) return;
      void commit(next, {
        kind: source === "group_reassignment" ? "group" : "approval",
        rank: slot.originalRank,
        from: String(slot.machine?.frameId ?? slot.frame_id),
        to: String(next[index].frame_id),
        source,
      });
    },
    [slots, commit],
  );

  const unapproveSlot = useCallback(
    (index: number) => {
      const slot = slots[index];
      const next = unapprove(slots, index);
      if (next === slots) return;
      void commit(next, {
        kind: "approval",
        rank: slot?.originalRank,
        from: String(slot?.approvedFrameId ?? ""),
        to: `machine ${slot?.machine?.frameId ?? ""}`,
        source: "human",
        reason: "approval withdrawn",
      });
    },
    [slots, commit],
  );

  /** A frame the operator decoded from the video and looked at (A4). */
  const setSlotFrame = useCallback(
    (index: number, frame: AicFilmstripFrame, eventIndex = 0) => {
      const slot = slots[index];
      const frameId = frame.serialized_frame_id;
      const next = pickFrame(slots, index, frameId, eventIndex, {
        ...frame.provenance,
        decoder_ordinal: frame.decoder_ordinal,
        serialized_frame_id: frame.serialized_frame_id,
        decoded_pts: frame.pts_time,
        decoded_pts_time: frame.pts_time,
        nominal_time: frame.nominal_time,
        serialization_rule: "DECODER_ORDINAL_N",
        numbering_evidence_class: "VIDEO_BACKED_N_OR_N_PLUS_1",
      });
      if (next === slots) return;
      void commit(next, {
        kind:
          eventIndex > 0 || (slot?.frame_ids.length ?? 1) > 1
            ? "trake_event"
            : "approval",
        rank: slot?.originalRank,
        from: String(slot?.frame_ids[eventIndex] ?? ""),
        to: String(frameId),
        source: "decoded_manual",
      });
    },
    [slots, commit],
  );

  /** Insert one backend-verified mapped frame at a chosen destination rank. */
  const injectMapped = useCallback(
    (
      videoId: string,
      frameId: number,
      destination: number,
      meta: FrameMeta,
    ) => {
      const next = injectMappedFrame(
        slots,
        destination,
        videoId,
        frameId,
        meta,
      );
      if (next === slots) return;
      void commit(next, {
        kind: "manual_injection",
        rank: destination + 1,
        from: `outside ranking; displaced rank ${slots.length}`,
        to: `${videoId}:${frameId}`,
        source: "manual_injection",
      });
    },
    [slots, commit],
  );

  /** Approve a frame chosen from the complete official timeline of this video. */
  const approveWithinVideo = useCallback(
    (index: number, videoId: string, frameId: number, meta: FrameMeta) => {
      const slot = slots[index];
      const next = approveMappedFrame(
        slots,
        index,
        videoId,
        frameId,
        meta,
        "within_video_search",
      );
      if (next === slots) return;
      void commit(next, {
        kind: "within_video_search",
        rank: slot?.originalRank,
        from: slot ? `${exportVideoId(slot)}:${exportFrameId(slot)}` : "",
        to: `${videoId}:${frameId}`,
        source: "within_video_search",
      });
    },
    [slots, commit],
  );

  const importKeyframe = useCallback(
    async (
      queryId: string,
      videoId: string,
      frameIdx: number,
      destinationRank: number,
    ) => {
      if (!view) return null;
      const next = await mutate("importing frame", () =>
        api.importKeyframe(view.workspace_id, queryId, {
          videoId,
          frameIdx,
          destinationRank,
          revision: view.revision,
        }),
      );
      if (next) {
        setFocus(Math.max(0, destinationRank - 1));
        setNotice(
          `Đã thêm ${videoId}:${frameIdx} tại rank ${destinationRank}; candidate cuối đã rời danh sách.`,
        );
      }
      return next;
    },
    [view, mutate],
  );

  // --- workspace-level actions --------------------------------------------

  const createWorkspace = useCallback(
    async (name: string) => {
      const next = await mutate("creating", () =>
        api.createWorkspace(name, operatorName),
      );
      if (next) setSelectedId("");
      return next;
    },
    [mutate, operatorName],
  );

  const openWorkspace = useCallback(
    async (id: string) => {
      if (busy || batchSearch?.running) return null;
      const next = await run("opening workspace", () => api.getWorkspace(id));
      if (next) {
        apply(next);
        setSelectedId("");
        setDraft(null);
        if (id !== workspaceId) setBatchSearch(null);
      }
      return next;
    },
    [apply, batchSearch?.running, busy, run, workspaceId],
  );

  const createQuery = useCallback(
    async (args: api.CreateQueryArgs) => {
      if (!view) return null;
      const next = await mutate("saving query", () =>
        api.createQuery(view.workspace_id, args),
      );
      if (next) setSelectedId(args.queryId);
      return next;
    },
    [view, mutate],
  );

  const updateQuery = useCallback(
    async (queryId: string, patch: api.UpdateQueryArgs) => {
      if (!view) return null;
      const id = view.workspace_id;
      return mutate("saving", () => api.updateQuery(id, queryId, patch));
    },
    [view, mutate],
  );

  const removeQuery = useCallback(
    async (queryId: string) => {
      if (!view) return null;
      const next = await mutate("removing", () =>
        api.deleteQuery(view.workspace_id, queryId),
      );
      if (next && selectedId === queryId) setSelectedId("");
      return next;
    },
    [view, mutate, selectedId],
  );

  const copyDuplicateReview = useCallback(
    async (queryId: string, sourceQueryId: string) => {
      if (!view) return null;
      return mutate("saving", () =>
        api.copyDuplicateReview(view.workspace_id, queryId, sourceQueryId),
      );
    },
    [view, mutate],
  );

  const search = useCallback(
    async (
      queryId: string,
      advanced?: Parameters<typeof api.searchQuery>[2],
    ) => {
      if (!view) return null;
      const next = await mutate("searching", () =>
        api.searchQuery(view.workspace_id, queryId, advanced),
      );
      const query = next?.queries.find((item) => item.query_id === queryId);
      if (query?.search_meta.auto_lock_error) {
        setError(
          `SEARCHED_LOCK_FAILED · ${queryId}: ${query.search_meta.auto_lock_error.message}`,
        );
      }
      return next;
    },
    [view, mutate],
  );

  const runSearchBatch = useCallback(
    async (mode: "all" | "retry_failed") => {
      if (!view || busy || batchActive.current) return null;
      const workspaceIdAtStart = view.workspace_id;
      let items = queueBatchItems(view, mode, batchSearch?.items ?? []);
      const queued = items.filter((item) => item.state === "QUEUED");
      setBatchSearch({ running: queued.length > 0, mode, items });
      if (queued.length === 0) {
        setNotice(
          mode === "retry_failed"
            ? "Không có query lỗi để thử lại."
            : "Không có query an toàn nào cần Search.",
        );
        return view;
      }

      batchActive.current = true;

      setBusy(mode === "all" ? "searching all" : "retrying failed");
      setError("");
      setNotice("");
      let latest: WorkspaceView = view;

      const update = (queryId: string, patch: Partial<BatchQueryItem>) => {
        items = items.map((item) =>
          item.queryId === queryId ? { ...item, ...patch } : item,
        );
        setBatchSearch({ running: true, mode, items });
      };

      // Intentionally sequential. The encoder/model initialization path is
      // serialized and GPU-heavy; concurrency=1 is the bounded safe setting.
      await runSequentialBatch(
        queued,
        async (queuedItem) => {
          update(queuedItem.queryId, {
            state: "SEARCHING",
            stage: queuedItem.action === "retry_lock" ? "lock" : "search",
            errorCategory: "",
            message: "",
          });
          latest =
            queuedItem.action === "retry_lock"
              ? await api.retryStoredLock(
                  workspaceIdAtStart,
                  queuedItem.queryId,
                )
              : await api.searchQuery(workspaceIdAtStart, queuedItem.queryId, {
                  autoLock: true,
                });
          apply(latest);
          const query = latest.queries.find(
            (item) => item.query_id === queuedItem.queryId,
          );
          if (!query) {
            update(queuedItem.queryId, {
              state: "FAILED",
              stage: "search",
              errorCategory: "MISSING_QUERY",
              message: "Backend không trả lại query sau thao tác.",
            });
          } else if (query.search_state === "search_failed") {
            update(queuedItem.queryId, {
              state: "FAILED",
              stage: "search",
              errorCategory: "SEARCH_FAILED",
              message: query.search_error || "Search thất bại.",
            });
          } else if (query.search_meta.auto_lock_error) {
            update(queuedItem.queryId, {
              state: "SEARCHED_LOCK_FAILED",
              stage: "lock",
              errorCategory: query.search_meta.auto_lock_error.category,
              message: query.search_meta.auto_lock_error.message,
            });
          } else if (query.locked) {
            update(queuedItem.queryId, {
              state: query.state === "needs_review" ? "NEEDS_REVIEW" : "LOCKED",
              stage: "",
              errorCategory: "",
              message: "Search + Auto-LOCK hoàn tất.",
            });
          } else {
            update(queuedItem.queryId, {
              state: "SEARCHED_LOCK_FAILED",
              stage: "lock",
              errorCategory: "LOCK_NOT_APPLIED",
              message: "Search xong nhưng query chưa LOCK; thử lại LOCK.",
            });
          }
        },
        (queuedItem, err) => {
          const message = api.apiErrorMessage(err);
          update(queuedItem.queryId, {
            state:
              queuedItem.action === "retry_lock"
                ? "SEARCHED_LOCK_FAILED"
                : "FAILED",
            stage: queuedItem.action === "retry_lock" ? "lock" : "search",
            errorCategory: api.isOffline(err) ? "OFFLINE" : "REQUEST_FAILED",
            message,
          });
          if (api.isOffline(err)) setOffline(true);
        },
      );

      setBatchSearch({ running: false, mode, items });
      batchActive.current = false;
      setBusy("");
      setNotice(
        mode === "all"
          ? "Search tất cả đã kết thúc; mở chi tiết để xem từng query."
          : "Đã thử lại đúng các query lỗi.",
      );
      return latest;
    },
    [view, batchSearch, busy, apply],
  );

  const searchAll = useCallback(() => runSearchBatch("all"), [runSearchBatch]);
  const retryFailedSearches = useCallback(
    () => runSearchBatch("retry_failed"),
    [runSearchBatch],
  );

  /**
   * Machine LOCK — the production call site of `loadMachineSlots`.
   *
   * The results come from the server's stored copy of its own search, and the
   * server re-checks every `machine` record this produces against that copy.
   * So this is the seam the cleanup kept, wired, without the lock becoming
   * something the browser asserts.
   */
  const lock = useCallback(
    async (
      query: QueryView,
      options?: { debugLock?: boolean; reason?: string },
    ) => {
      if (!view) return null;
      const results = query.search_meta.results ?? [];
      if (results.length === 0) {
        setError(
          `${query.query_id} has no machine result to lock — run Search first`,
        );
        return null;
      }
      const slotsToLock = loadMachineSlots(results);
      return mutate("locking", () =>
        api.lockQuery(view.workspace_id, query.query_id, slotsToLock, options),
      );
    },
    [view, mutate],
  );

  const retryLock = useCallback(
    async (queryId: string) => {
      if (!view) return null;
      return mutate("retrying lock", () =>
        api.retryStoredLock(view.workspace_id, queryId),
      );
    },
    [view, mutate],
  );

  const discardLock = useCallback(
    async (queryId: string) => {
      if (!view) return null;
      return mutate("discarding", () =>
        api.discardLock(view.workspace_id, queryId),
      );
    },
    [view, mutate],
  );

  const confirmReview = useCallback(
    async (queryId: string, confirmed: boolean, reason = "") => {
      if (!view) return null;
      return mutate("confirming", () =>
        api.confirmReview(
          view.workspace_id,
          queryId,
          confirmed,
          operatorName,
          reason,
        ),
      );
    },
    [view, mutate, operatorName],
  );

  const updateReviewNotes = useCallback(async (queryId: string, notes: api.ReviewNotesArgs) => {
    if (!view) return null;
    return mutate("saving source notes", () => api.updateReviewNotes(view.workspace_id, queryId, notes, view.revision));
  }, [view, mutate]);

  const bindManifest = useCallback(async (binding: api.ManifestBindingArgs) => {
    if (!view) return null;
    return mutate("binding manifest", () => api.bindManifest(view.workspace_id, binding, view.revision));
  }, [view, mutate]);

  const setAnswer = useCallback(
    async (queryId: string, args: { answer?: string; confirm?: boolean }) => {
      if (!view) return null;
      return mutate("saving answer", () =>
        api.setAnswer(view.workspace_id, queryId, {
          ...args, revision: view.revision,
          expect_visual_sha256: view.queries.find((q) => q.query_id === queryId)?.qa_visual_sha256,
        }),
      );
    },
    [view, mutate],
  );

  const setPack = useCallback(
    async (queryId: string, inPack: boolean, allowUnreviewed = false) => {
      if (!view) return null;
      return mutate("updating pack", () =>
        api.setPack(view.workspace_id, queryId, inPack, "", allowUnreviewed),
      );
    },
    [view, mutate],
  );

  /**
   * The safety pack: every locked query in, with no review, in one action.
   *
   * The runbook schedules this before the review round as insurance against
   * losing the night (SoiMat §3, 19g55). It is sequential on purpose — each
   * call returns the whole workspace and the next one must act on the result,
   * not on a view three writes stale — and it stops at the first refusal so a
   * half-packed round is never mistaken for a full one.
   */
  const packEveryLockedQuery = useCallback(
    async (allowUnreviewed = true) => {
      if (!view) return null;
      const pending = view.queries.filter(
        (q) =>
          q.locked &&
          !q.in_pack &&
          !q.blockers.length &&
          (allowUnreviewed || q.human_review_confirmed),
      );
      let last: WorkspaceView | null = null;
      for (const query of pending) {
        last = await mutate("updating pack", () =>
          api.setPack(
            view.workspace_id,
            query.query_id,
            true,
            allowUnreviewed
              ? "test pack preparation"
              : "reviewed final pack preparation",
            allowUnreviewed,
          ),
        );
        if (!last) return null;
      }
      return last;
    },
    [view, mutate],
  );

  const freeze = useCallback(
    async (note = "", allowIncomplete = false) => {
      if (!view) return null;
      return mutate("freezing", () =>
        api.freezeWorkspace(view.workspace_id, note, allowIncomplete),
      );
    },
    [view, mutate],
  );

  const setFramePolicy = useCallback(
    async (
      policy:
        | "SAFE_MAPPED_ONLY"
        | "VALIDATED_INTERMEDIATE_KIS_QA",
    ) => {
      if (!view) return null;
      return mutate("changing frame policy", () =>
        api.setFramePolicy(
          view.workspace_id,
          policy,
          view.revision,
          "explicit operator selection",
        ),
      );
    },
    [view, mutate],
  );

  const setSubmissionPolicy = useCallback(
    async (policy: SubmissionPolicy) => {
      if (!view) return null;
      return mutate("changing global submission policy", () =>
        api.setSubmissionPolicy(
          view.workspace_id,
          policy,
          view.revision,
          "explicit operator global default",
        ),
      );
    },
    [view, mutate],
  );

  const setQuerySubmissionPolicy = useCallback(
    async (queryId: string, policy: SubmissionPolicy | null) => {
      if (!view) return null;
      return mutate("changing query submission policy", () =>
        api.setQuerySubmissionPolicy(
          view.workspace_id,
          queryId,
          policy,
          view.revision,
          policy ? "explicit per-query override" : "inherit global submission policy",
        ),
      );
    },
    [view, mutate],
  );

  const mutateSubmissionSelection = useCallback(
    async (
      queryId: string,
      action: api.SubmissionSelectionAction,
      originalRank?: number,
      orderedOriginalRanks?: number[],
    ) => {
      if (!view) return null;
      return mutate("updating submission selection", () =>
        api.mutateSubmissionSelection(view.workspace_id, queryId, {
          action,
          originalRank,
          orderedOriginalRanks,
          revision: view.revision,
          reason: action,
        }),
      );
    },
    [view, mutate],
  );

  const pack = useCallback(
    async (packageMode: "test" | "final", attempt?: 1 | 2 | 3) => {
      if (!view?.freeze) return null;
      return mutate("packing", () =>
        api.packWorkspace(view.workspace_id, {
          expectReviewedSha256: view.freeze!.reviewed_sha256,
          requireComplete: packageMode === "final",
          debugExport: packageMode === "test",
          packageMode,
          attempt,
        }),
      );
    },
    [view, mutate],
  );

  const importFiles = useCallback(
    async (
      files: api.ImportFilePayload[],
      options: { commit: boolean; replace?: string[] },
    ) => {
      if (!view) return null;
      const result = await run("importing", () =>
        api.importQueries(view.workspace_id, files, options),
      );
      if (result?.committed) await refresh(view.workspace_id);
      return result;
    },
    [view, run, refresh],
  );

  const setOperatorName = useCallback((name: string) => {
    setOperatorNameState(name);
    setPref(OPERATOR_KEY, name);
  }, []);

  const setThumbWidth = useCallback((width: number) => {
    setThumbWidthState(width);
    setPref(THUMB_KEY, String(width));
  }, []);

  // --- derived review state ------------------------------------------------

  const exportable = useMemo(() => slots.filter((s) => !s.removed), [slots]);
  const reorderedCount = useMemo(
    () => slots.filter((s, i) => s.originalRank !== i + 1).length,
    [slots],
  );
  const pickedCount = useMemo(() => pickedFrameCount(slots), [slots]);
  const groups = useMemo(
    () => groupsWithRoles(collisionGroups(slots)),
    [slots],
  );
  const unresolvedCollisions = useMemo(
    () => unresolvedCollisionCount(slots),
    [slots],
  );
  const duplicateSlots = useMemo(() => duplicateSlotCount(slots), [slots]);
  const collisionBlocked = useMemo(
    () => collisionBlockedReason(slots),
    [slots],
  );
  const approvals = useMemo(() => approvalCounts(slots), [slots]);
  const imagesAvailable = useMemo(
    () => slots.filter((slot) => slot.keyframe_available).length,
    [slots],
  );

  /**
   * Whether the round's policy permits a decoded frame.
   *
   * `null` means the server could not tell us, and `null` is not "no": the UI
   * disables the action and says why, rather than offering something that will
   * be refused at the last gate of the night.
   */
  const mappedOnly: boolean | null = view
    ? view.policy_readable
      ? (view.round_policy.mapped_only ?? null)
      : null
    : null;

  return {
    view,
    workspaceId,
    selected,
    selectedId,
    setSelectedId,
    slots,
    focus,
    setFocus,
    busy,
    error,
    setError,
    notice,
    setNotice,
    offline,
    operatorName,
    setOperatorName,
    thumbWidth,
    setThumbWidth,
    mappedOnly,
    cachedSlots,
    refresh,
    // workspace
    createWorkspace,
    openWorkspace,
    createQuery,
    updateQuery,
    removeQuery,
    copyDuplicateReview,
    importFiles,
    batchSearch,
    searchAll,
    retryFailedSearches,
    // query lifecycle
    search,
    lock,
    retryLock,
    discardLock,
    confirmReview,
    setAnswer,
    updateReviewNotes,
    bindManifest,
    setPack,
    packEveryLockedQuery,
    freeze,
    setFramePolicy,
    setSubmissionPolicy,
    setQuerySubmissionPolicy,
    mutateSubmissionSelection,
    pack,
    // review
    move,
    promoteToTop,
    nudge,
    toggleRemoved,
    approve,
    unapproveSlot,
    setSlotFrame,
    injectMapped,
    approveWithinVideo,
    importKeyframe,
    // derived
    exportable,
    reorderedCount,
    pickedCount,
    groups,
    unresolvedCollisions,
    duplicateSlots,
    collisionBlocked,
    approvals,
    imagesAvailable,
  };
}

export type WorkspaceController = ReturnType<typeof useWorkspace>;
export type { AicQueryType };
