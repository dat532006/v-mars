import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AIC_API_BASE_URL,
  aicConfig,
  aicExport,
  aicFrame,
  aicPin,
  aicSearch,
  aicStatus,
} from "./api";
import type { ExportAnswer } from "./api";
import CollisionPanel from "./components/CollisionPanel";
import FrameReviewPanel from "./components/FrameReviewPanel";
import PinnedBar from "./components/PinnedBar";
import SlotRow from "./components/SlotRow";
import { slotsToAnswers } from "./framePick";
import { canRunSearch, searchBlockedReason, type PinnedSource } from "./pinnedSource";
import { centerMovesFor, type FrameMeta } from "./reviewFrame";
import { buildPack, mergePack, packFilename, parsePack } from "./packFile";
import {
  OFFICIAL_MANIFEST,
  englishToSend,
  exportBlockedReason,
  isStaleAutoEnglish,
  manifestBlockedReason,
  normalisePath,
} from "./exportGate";
import {
  putReviewed,
  readReviewed,
  removeReviewed,
  toExportQueries,
  type ReviewedQuery,
} from "./reviewedStore";
import { useOperatorRanking } from "./useOperatorRanking";
import type {
  AicConfig,
  AicExportResponse,
  AicQueryType,
  AicSearchResponse,
  AicStatus,
} from "./types";

const ALL_ARMS = ["arm1", "arm2", "arm3"];
/** Where this browser remembers which operator is sitting at it (C2). */
const OPERATOR_NAME_KEY = "vmars.aic.operator";
// One source of truth with the gate that checks it: a second copy of this
// string is a second thing to forget to change.
const DEFAULT_MANIFEST = OFFICIAL_MANIFEST;

/**
 * What the last successful search was run with. Compared field-by-field against
 * the live form so an edit to *any* of it disables export: the ranked list on
 * screen answers the old query, and exporting it under the new one is R01 with
 * extra steps.
 */
interface SearchIdentity {
  snapshotId: string;
  queryId: string;
  queryType: AicQueryType;
  queryVi: string;
  queryEn: string;
  events: string;
  arms: string;
  k: number;
}

/** TRAKE: one event description per line, blank lines ignored. */
function parseEvents(raw: string): string[] {
  return raw
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line !== "");
}

const HELP_ROWS: [string, string][] = [
  ["j / ↓", "focus next candidate"],
  ["k / ↑", "focus previous candidate"],
  ["t", "promote focused candidate to rank 1"],
  ["Shift+↑ / Shift+↓", "nudge focused candidate one rank"],
  ["x", "exclude / restore focused candidate"],
  ["o", "open focused moment on YouTube"],
  ["g / G", "jump to first / last"],
  ["/", "focus the Vietnamese query box"],
  ["Enter (in query box)", "run search"],
  ["a", "add this reviewed order to the pack"],
  ["e", "export reviewed order → official ZIP"],
  ["r", "reset to the engine's order"],
  ["?", "toggle this help"],
];

function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as HTMLElement | null;
  if (!el) return false;
  const tag = el.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || el.isContentEditable;
}

export default function AicOperatorApp() {
  const [queryVi, setQueryVi] = useState("");
  const [queryEn, setQueryEn] = useState("");
  const [queryId, setQueryId] = useState("q101");
  const [queryType, setQueryType] = useState<AicQueryType>("kis");
  /**
   * Q&A answers **per query id**, not one box for the whole session.
   *
   * As a single string it survived every query change: reviewing q101, typing
   * its answer, then moving to q102 left q101's answer in the box, and it was
   * the string that got exported for q102 — a wrong answer on frames that may
   * have been perfect. Keyed like this, going back to q101 also gets its answer
   * back instead of a blank.
   */
  const [answers, setAnswers] = useState<Record<string, string>>({});
  /**
   * Which Vietnamese text produced the English now in the box, or null when a
   * human typed it. The English field is shared between "what the operator
   * wrote" and "what the NMT returned", and without this the difference is
   * invisible: editing only the Vietnamese re-ran the search with the previous
   * query's English, and the backend then cached that pair as ground truth.
   */
  const [autoEnFor, setAutoEnFor] = useState<string | null>(null);
  const [eventsText, setEventsText] = useState("");
  const [arms, setArms] = useState<string[]>(ALL_ARMS);
  const [k, setK] = useState(3);
  const [allowNmt, setAllowNmt] = useState(false);
  const [manifestPath, setManifestPath] = useState(DEFAULT_MANIFEST);
  const [requireComplete, setRequireComplete] = useState(true);
  /**
   * "This pack is not being judged against the official manifest, and I know."
   *
   * Off by default and never remembered: the operator has to say it again for
   * every debug export, because the state that makes a submission unsafe must
   * not be the state the tool boots into (R4-01).
   */
  const [debugExport, setDebugExport] = useState(false);

  const [response, setResponse] = useState<AicSearchResponse | null>(null);
  const [status, setStatus] = useState<AicStatus | null>(null);
  /**
   * R5-02: the official-manifest identity from `GET /api/aic/config`, fetched
   * once at mount. `null` before it resolves *and* if it fails — both cases
   * fall back to the compiled-in `OFFICIAL_MANIFEST` below, with a banner
   * (`configFetchFailed`) only for the failure case so a slow-but-successful
   * fetch doesn't flash a warning for no reason.
   */
  const [serverConfig, setServerConfig] = useState<AicConfig | null>(null);
  const [configFetchFailed, setConfigFetchFailed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);
  const [exportResult, setExportResult] = useState<AicExportResponse | null>(null);
  const [showHelp, setShowHelp] = useState(false);
  const [lastLatencyMs, setLastLatencyMs] = useState<number | null>(null);
  const [lastSearch, setLastSearch] = useState<SearchIdentity | null>(null);
  // Lazy initialiser, not an effect: the pack is read once at mount and
  // `react-hooks/set-state-in-effect` is right that an effect would be a
  // cascading render for no reason.
  const [pack, setPack] = useState<ReviewedQuery[]>(() => readReviewed(window.localStorage));
  const [assembling, setAssembling] = useState(false);
  /** A pack write did not reach localStorage — see `ReviewedWrite.persisted`. */
  const [packUnsaved, setPackUnsaved] = useState(false);
  /**
   * Who is at this keyboard (C2). Remembered per browser and written into any
   * pack this machine shares, so a merged pack can say where each query came
   * from. Free text — it names a seat, it does not authenticate anyone.
   */
  const [operatorName, setOperatorName] = useState(
    () => window.localStorage.getItem(OPERATOR_NAME_KEY) ?? "",
  );
  /** Result of the last pack import/share, shown next to the buttons. */
  const [packImportNote, setPackImportNote] = useState("");
  /** An imported file whose conflicts the operator has not resolved yet. */
  const [pendingPack, setPendingPack] = useState<File | null>(null);

  // --- pinned CLI ranking (plan §E Phase 1) -------------------------------
  const [pinPath, setPinPath] = useState("");
  const [pinning, setPinning] = useState(false);
  const [pinNote, setPinNote] = useState("");
  const [centerNote, setCenterNote] = useState("");

  const ranking = useOperatorRanking(queryId, queryType);
  const queryRef = useRef<HTMLTextAreaElement | null>(null);
  const listRef = useRef<HTMLUListElement | null>(null);
  // Monotonic search counter: a slow response for the query the operator has
  // already moved on from must not overwrite the list they are looking at now.
  const searchSeq = useRef(0);

  useEffect(() => {
    aicStatus().then(setStatus).catch(() => setStatus(null));
  }, []);

  useEffect(() => {
    aicConfig()
      .then((cfg) => {
        setServerConfig(cfg);
        setConfigFetchFailed(false);
      })
      .catch(() => {
        // Falls back to the compiled-in OFFICIAL_MANIFEST below. That constant
        // can go stale the moment an operator repoints AIC_OFFICIAL_MANIFEST
        // (R5-02) — this banner is so a fetch failure doesn't silently mean
        // "trust the old value".
        setServerConfig(null);
        setConfigFetchFailed(true);
      });
  }, []);

  /**
   * The manifest identity actually gated on right now. Server value when the
   * fetch succeeded; the shipped default otherwise — see `configFetchFailed`
   * for whether that fallback is because the fetch is still in flight (fine)
   * or because it failed (banner below).
   */
  const officialManifest = serverConfig?.official_manifest ?? OFFICIAL_MANIFEST;

  const events = useMemo(() => parseEvents(eventsText), [eventsText]);

  /** The answer for the query in the boxes right now. */
  const answerText = answers[queryId] ?? "";
  const setAnswerText = useCallback(
    (value: string) => setAnswers((prev) => ({ ...prev, [queryId]: value })),
    [queryId],
  );
  /**
   * The English in the box was machine-produced for a *different* Vietnamese
   * text. Sending it would search the new query with the old query's vector on
   * two of the three arms.
   */
  const staleEnglish = isStaleAutoEnglish(autoEnFor, queryVi);

  const runSearch = useCallback(async () => {
    // FE-5, and the reason pinned mode exists. Below, `ranking.load(...)` runs
    // unconditionally on the response, so a pinned list is destroyed by any
    // Search that gets as far as the server. The refusal has to be here — in
    // front of the request — not in the handler that paints the answer.
    const pinBlocked = searchBlockedReason(ranking.pinnedSource);
    if (pinBlocked) {
      setError(pinBlocked);
      return;
    }
    if (queryType === "trake" ? events.length < 2 : !queryVi.trim() && !queryEn.trim()) return;
    const seq = searchSeq.current + 1;
    searchSeq.current = seq;
    setLoading(true);
    setError("");
    setExportResult(null);
    const started = performance.now();
    try {
      const data = await aicSearch({
        queryVi,
        // Auto-filled English for the *previous* Vietnamese text is dropped
        // rather than sent: the server re-translates (or says it cannot), which
        // is always better than searching with a translation of another query.
        queryEn: englishToSend(queryEn, autoEnFor, queryVi),
        queryId,
        queryType,
        arms,
        k,
        top: 100,
        allowNmt,
        events,
      });
      // A newer search was fired while this one was in flight: drop this
      // response entirely rather than paint it over the newer query's list.
      if (seq !== searchSeq.current) return;
      setResponse(data);
      // Identity comes from the response, so the list is labelled with the
      // query it was actually run for — not with whatever the boxes say now.
      ranking.load(data.results, {
        queryId: data.query_id,
        queryType: data.query_type,
        snapshotId: data.snapshot_id,
      });
      setLastSearch({
        snapshotId: data.snapshot_id,
        queryId: data.query_id,
        queryType: data.query_type,
        // TRAKE's identity is its event list, which the server echoes back
        // newline-joined in query_vi.
        queryVi: data.query_type === "trake" ? "" : data.query_vi,
        queryEn: data.query_en,
        events: events.join("\n"),
        arms: [...arms].sort().join(","),
        k,
      });
      setLastLatencyMs(Math.round(performance.now() - started));
      if (queryType !== "trake" && (staleEnglish || !queryEn)) {
        // Mirror whatever the server actually used — including the empty string
        // when translation was unavailable. Leaving the previous query's
        // English on screen would misreport what this ranking was built from.
        setQueryEn(data.query_en);
        setAutoEnFor(data.query_en ? data.query_vi : null);
      }
    } catch (err) {
      if (seq !== searchSeq.current) return;
      const detail =
        (err as { response?: { data?: { detail?: string } }; message?: string })?.response
          ?.data?.detail ?? (err as Error)?.message;
      setError(String(detail ?? "search failed"));
    } finally {
      if (seq === searchSeq.current) setLoading(false);
    }
  }, [
    queryVi,
    queryEn,
    autoEnFor,
    staleEnglish,
    queryId,
    queryType,
    arms,
    k,
    allowNmt,
    events,
    ranking,
  ]);

  /**
   * Adopt the ranking the CLI produced for the query in the box.
   *
   * Retrieval does not run on the server, and nothing is re-scored here: the
   * rows arrive exactly as the CSV holds them, with keyframe metadata attached.
   * The hash the server computed from the file's bytes is what `/export` will
   * check later, so it is stored, shown, and never re-derived in the browser.
   */
  const runPin = useCallback(async () => {
    const source = pinPath.trim();
    if (!source) return;
    setPinning(true);
    setError("");
    setPinNote("");
    setCenterNote("");
    try {
      const data = await aicPin({ source, queryLayout: "standalone", manifestPath });
      const entry = data.queries.find((q) => q.query_id === queryId);
      if (!entry) {
        const sample = data.queries.slice(0, 5).map((q) => q.query_id).join(", ");
        setError(
          `${data.source} has no rows for ${queryId}. It holds ${data.queries.length} ` +
            `queries (${sample}${data.queries.length > 5 ? ", …" : ""}). ` +
            `Put one of those in the query id box and pin again.`,
        );
        return;
      }
      const pinned: PinnedSource = {
        sourceSha256: data.source_sha256,
        sourcePath: data.source,
        queryLayout: data.query_layout,
        pinnedAt: new Date().toISOString(),
      };
      ranking.loadPinned(
        entry.results,
        {
          queryId: entry.query_id,
          queryType: entry.query_type,
          snapshotId: entry.snapshot_id,
        },
        pinned,
      );
      // The list's type is now the CSV's, not the form's; keeping the form on a
      // different one would mark the freshly pinned list stale on arrival.
      setQueryType(entry.query_type);
      setResponse(null);
      setLastSearch(null);
      setExportResult(null);
      setPinNote(
        `pinned ${data.total_rows} rows across ${data.queries.length} queries in ` +
          `${data.elapsed_ms} ms · showing ${entry.query_id} (${entry.results.length} slots)` +
          (data.missing_queries.length
            ? ` · ${data.missing_queries.length} manifest queries have no rows in this file`
            : "") +
          (entry.answers_owed ? " · Q&A: an answer is still owed for this query" : ""),
      );
    } catch (err) {
      const detail =
        (err as { response?: { data?: { detail?: string } }; message?: string })?.response
          ?.data?.detail ?? (err as Error)?.message;
      setError(String(detail ?? "pin failed"));
    } finally {
      setPinning(false);
    }
  }, [pinPath, manifestPath, queryId, ranking]);

  /** Leave pinned mode. The only thing that re-enables Search. */
  const discardPin = useCallback(() => {
    ranking.discardPin();
    setPinNote("");
    setCenterNote("");
    setError("");
    setExportResult(null);
  }, [ranking]);

  /**
   * Load an `aic_center_in_shot --suggest-only --report` file as suggestions.
   *
   * Nothing on screen moves. What changes is that each row learns what centring
   * would propose and which rows would then be answering with the same picture
   * — which is the information the rehearsal did not have until after the pack
   * was built.
   */
  const loadCenterReport = useCallback(
    (file: File) => {
      setCenterNote("");
      file
        .text()
        .then(async (text) => {
          let report: unknown;
          try {
            report = JSON.parse(text);
          } catch {
            setError(`${file.name} is not JSON — expected an aic_center_in_shot report`);
            return;
          }
          // Look the suggested frames up now, while nothing has been approved,
          // and keep the answer on the slot. Fetching at approval time instead
          // would mean an async result landing on a list the operator may have
          // changed in the meantime; the row would also lose its picture for as
          // long as the request took, which is the moment it is most wanted.
          const moves = centerMovesFor(report, queryId);
          const wanted = new Map<string, { videoId: string; frameId: number }>();
          for (const move of moves.values()) {
            wanted.set(`${move.videoId}#${move.to}`, {
              videoId: move.videoId,
              frameId: move.to,
            });
          }
          const metaFor = new Map<string, FrameMeta>();
          await Promise.all(
            [...wanted].map(async ([key, { videoId, frameId }]) => {
              try {
                const context = await aicFrame(videoId, frameId, 0);
                metaFor.set(key, {
                  n: context.target.n,
                  ptsTime: context.target.pts_time,
                  keyframeUrl: context.target.keyframe_url,
                  keyframePath: context.target.keyframe_path,
                });
              } catch {
                // No metadata is not a failure: the suggestion is still
                // recorded, the row simply says it has no picture for it.
              }
            }),
          );
          const { applied, mismatched, groups } = ranking.loadSuggestions(report, metaFor);
          setCenterNote(
            `${file.name}: ${applied} suggestion(s) recorded for ${queryId}` +
              (mismatched
                ? ` · ${mismatched} ignored — they describe a different ranking than the ` +
                  `pinned one, so they were not applied`
                : "") +
              ` · ${groups} collision group(s) detected · no exported frame changed`,
          );
        })
        .catch(() => setError(`could not read ${file.name}`));
    },
    [ranking, queryId],
  );

  /**
   * The query changed after the search that produced the list on screen. Not
   * the same thing as `ranking.stale` (which is a query id/type mismatch): this
   * catches an edited query text, a toggled arm or a changed k.
   */
  const searchDrift = useMemo(() => {
    if (lastSearch === null) return false;
    return (
      lastSearch.queryId !== queryId ||
      lastSearch.queryType !== queryType ||
      (queryType !== "trake" && lastSearch.queryVi !== queryVi.trim()) ||
      (queryType !== "trake" && lastSearch.queryEn !== queryEn.trim()) ||
      lastSearch.events !== events.join("\n") ||
      lastSearch.arms !== [...arms].sort().join(",") ||
      lastSearch.k !== k
    );
  }, [lastSearch, queryId, queryType, queryVi, queryEn, events, arms, k]);

  /** Applies to any export, single or assembled — see `exportGate.ts`. */
  const manifestBlocked = manifestBlockedReason(
    requireComplete,
    manifestPath,
    debugExport,
    officialManifest,
  );

  /** The Q&A answer belonging to the list on screen, which is what gets exported. */
  const ownerAnswer = answers[ranking.owner?.queryId ?? queryId] ?? "";

  /** Why export is refused right now — empty string means it is allowed. */
  const exportBlocked = useMemo(
    () =>
      exportBlockedReason({
        exportableCount: ranking.exportable.length,
        owner: ranking.owner,
        stale: ranking.stale,
        searchDrift,
        formQueryId: queryId,
        formQueryType: queryType,
        ownerAnswer,
        requireComplete,
        manifestPath,
        debugExport,
        officialManifest,
        // Phase 3a: empty for any list that came from /search — nothing
        // retrieval produces can put two ranks on one identity.
        collisionBlocked: ranking.collisionBlocked,
      }),
    [
      ranking.exportable.length,
      ranking.owner,
      ranking.stale,
      ranking.collisionBlocked,
      searchDrift,
      queryId,
      queryType,
      ownerAnswer,
      requireComplete,
      manifestPath,
      debugExport,
      officialManifest,
    ],
  );

  /**
   * The reviewed order as export rows — shared by single export and the pack.
   *
   * The mapping itself lives in `framePick.ts` so a test can follow a frame the
   * operator picked out of the video all the way into this payload without
   * mounting the app (A4's export-parity gate).
   */
  const currentAnswers = useMemo<ExportAnswer[]>(
    // The owner's answer, never the live box: those differ exactly when the
    // list on screen belongs to another query, which is when it matters.
    () => slotsToAnswers(ranking.exportable, ranking.owner?.queryType ?? queryType, ownerAnswer),
    [ranking.exportable, ranking.owner, queryType, ownerAnswer],
  );

  const runExport = useCallback(async () => {
    const owner = ranking.owner;
    if (owner === null || exportBlocked !== "") return;
    setExporting(true);
    setError("");
    try {
      const data = await aicExport(
        [
          {
            // Identity taken from the list's owner, never from the live boxes.
            query_id: owner.queryId,
            type: owner.queryType,
            snapshot_id: owner.snapshotId,
            answers: currentAnswers,
          },
        ],
        manifestPath,
        requireComplete,
        owner.queryId,
        debugExport,
      );
      setExportResult(data);
    } catch (err) {
      const detail =
        (err as { response?: { data?: { detail?: string } }; message?: string })?.response
          ?.data?.detail ?? (err as Error)?.message;
      setError(String(detail ?? "export failed"));
    } finally {
      setExporting(false);
    }
  }, [ranking.owner, exportBlocked, currentAnswers, manifestPath, requireComplete, debugExport]);

  /** Put the query now on screen into the pack (replacing any earlier take). */
  const addToPack = useCallback(() => {
    const owner = ranking.owner;
    if (owner === null || exportBlocked !== "") return;
    const written = putReviewed(window.localStorage, {
      queryId: owner.queryId,
      queryType: owner.queryType,
      snapshotId: owner.snapshotId,
      answers: currentAnswers,
      reviewedAt: new Date().toISOString(),
    });
    setPack(written.queries);
    // The chip must not be the only feedback: without this, a failed write in a
    // private window looked exactly like a successful one.
    setPackUnsaved(!written.persisted);
  }, [ranking.owner, exportBlocked, currentAnswers]);

  /** Write the pack to a file the other operators can import (C2). */
  const downloadPack = useCallback(() => {
    if (pack.length === 0) return;
    const exportedAt = new Date().toISOString();
    const text = buildPack(pack, { exportedAt, operator: operatorName });
    const url = URL.createObjectURL(new Blob([text], { type: "application/json" }));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = packFilename(exportedAt, operatorName);
    anchor.click();
    // Deferred: revoking in the same tick cancels the download in some browsers,
    // and a share button that silently does nothing is worse than a leaked URL.
    setTimeout(() => URL.revokeObjectURL(url), 0);
    setPackImportNote(`shared ${pack.length} quer${pack.length === 1 ? "y" : "ies"}`);
  }, [pack, operatorName]);

  /**
   * Merge another operator's pack.
   *
   * Fail-closed on the file (one bad row imports nothing) and non-destructive
   * on conflicts: a query both people reviewed is reported, not silently
   * replaced. Replacing needs a second, deliberate click.
   */
  const importPack = useCallback(
    async (file: File, overwrite = false) => {
      const parsed = parsePack(await file.text());
      if (!parsed.ok) {
        setPackImportNote("");
        setError(`pack rejected: ${parsed.error}`);
        return;
      }
      const merged = mergePack(pack, parsed.pack.queries, { overwrite });
      let persisted = true;
      for (const query of [...merged.added, ...merged.replaced]) {
        const entry = merged.queries.find((q) => q.queryId === query);
        if (!entry) continue;
        const written = putReviewed(window.localStorage, entry);
        persisted = persisted && written.persisted;
      }
      setPack(readReviewed(window.localStorage));
      setPackUnsaved(!persisted);
      setError("");
      setPendingPack(merged.conflicts.length > 0 ? file : null);
      setPackImportNote(
        `imported ${merged.added.length} from ${parsed.pack.operator || "(unnamed)"}` +
          (merged.replaced.length > 0 ? ` · replaced ${merged.replaced.length}` : "") +
          (merged.conflicts.length > 0
            ? ` · ${merged.conflicts.length} already reviewed here, kept mine: ${merged.conflicts.join(", ")}`
            : ""),
      );
    },
    [pack],
  );

  /**
   * One `/export` call for every reviewed query. This is the path that turns an
   * evening of review into a submission; before it existed the only complete
   * pack came from the CLI, which regenerates the machine order and discards
   * everything the human did (R02).
   */
  const assembleAll = useCallback(async () => {
    if (pack.length === 0) return;
    if (manifestBlocked) {
      setError(manifestBlocked);
      return;
    }
    setAssembling(true);
    setError("");
    try {
      const data = await aicExport(
        toExportQueries(pack),
        manifestPath,
        requireComplete,
        `pack${pack.length}`,
        debugExport,
      );
      setExportResult(data);
    } catch (err) {
      const detail =
        (err as { response?: { data?: { detail?: string } }; message?: string })?.response
          ?.data?.detail ?? (err as Error)?.message;
      setError(String(detail ?? "assemble failed"));
    } finally {
      setAssembling(false);
    }
  }, [pack, manifestPath, requireComplete, manifestBlocked, debugExport]);

  // --- keyboard workflow --------------------------------------------------
  // Reordering must be one keystroke, not a drag: at ~10 minutes per query the
  // mouse round-trip is the bottleneck (Plan32GB §2.3).
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        (document.activeElement as HTMLElement | null)?.blur();
        setShowHelp(false);
        return;
      }
      if (isTypingTarget(event.target)) {
        if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
          event.preventDefault();
          void runSearch();
        }
        return;
      }
      const focus = ranking.focus;
      switch (event.key) {
        case "j":
        case "ArrowDown":
          event.preventDefault();
          if (event.shiftKey) ranking.nudge(focus, 1);
          else ranking.moveFocus(1);
          break;
        case "k":
        case "ArrowUp":
          event.preventDefault();
          if (event.shiftKey) ranking.nudge(focus, -1);
          else ranking.moveFocus(-1);
          break;
        case "t":
          event.preventDefault();
          ranking.promoteToTop(focus);
          break;
        case "x":
          event.preventDefault();
          ranking.toggleRemoved(focus);
          break;
        case "g":
          event.preventDefault();
          ranking.setFocus(0);
          break;
        case "G":
          event.preventDefault();
          ranking.setFocus(Math.max(0, ranking.slots.length - 1));
          break;
        case "o": {
          const slot = ranking.slots[focus];
          if (slot?.youtube_url) window.open(slot.youtube_url, "_blank", "noreferrer");
          break;
        }
        case "/":
          event.preventDefault();
          queryRef.current?.focus();
          break;
        case "e":
          event.preventDefault();
          void runExport();
          break;
        case "a":
          event.preventDefault();
          addToPack();
          break;
        case "r":
          event.preventDefault();
          ranking.reset();
          break;
        case "?":
          event.preventDefault();
          setShowHelp((v) => !v);
          break;
        default:
          break;
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [ranking, runSearch, runExport, addToPack]);

  // Keep the focused row visible while navigating by keyboard.
  useEffect(() => {
    const el = listRef.current?.querySelector<HTMLElement>(
      `[data-rank="${ranking.focus + 1}"]`,
    );
    el?.scrollIntoView({ block: "nearest" });
  }, [ranking.focus]);

  const focusedSlot = ranking.slots[ranking.focus];
  const armOrder = useMemo(() => response?.arms.map((a) => a.name) ?? ALL_ARMS, [response]);
  /**
   * F1/F7 — how many rows on screen have a keyframe image that really exists.
   *
   * Measured per row from what the server sent, not from whether a directory
   * exists: a partial keyframe download makes the directory check true and then
   * the panel promises pictures it cannot show. Zero is said out loud.
   */
  const imagesAvailable = useMemo(
    () => ranking.slots.filter((slot) => slot.keyframe_available).length,
    [ranking.slots],
  );
  /** Whether Search may run at all right now — see `pinnedSource.ts`. */
  const searchAllowed = canRunSearch(ranking.pinnedSource);

  return (
    <div className="flex h-screen flex-col" style={{ background: "var(--color-neutral)" }}>
      {/* header */}
      <header
        className="flex items-center gap-4 border-b px-4 py-2"
        style={{ background: "var(--color-surface)", borderColor: "var(--border-subtle)" }}
      >
        <div className="font-semibold">
          V-MARS <span style={{ color: "var(--color-tertiary)" }}>AIC Operator</span>
        </div>
        <div className="text-[11px] text-slate-500">
          three-arm · RRF k={k} · mapped-only · {AIC_API_BASE_URL}
        </div>
        <div className="ml-auto flex items-center gap-3 text-[11px]">
          {status ? (
            (() => {
              // R6-09: load_error was declared in types.ts and rendered nowhere,
              // so the only thing the operator saw was "N/3 towers hot" — which
              // read 3/3 even when every arm had failed to load its weights.
              // A broken arm now says so, in amber, with the reason.
              const hot = status.arms.filter((a) => a.encoder_loaded).length;
              const broken = status.arms.filter((a) => a.load_error);
              return (
                <span className={broken.length ? "text-amber-600" : "text-slate-500"}>
                  {hot}/{status.arms.length} towers hot
                  {status.nmt_loaded ? " · NMT resident" : ""}
                  {broken.length > 0 && (
                    <>
                      {" · "}
                      <span title={broken.map((a) => `${a.name}: ${a.load_error}`).join("\n")}>
                        {broken.length} failed ({broken.map((a) => a.name).join(", ")}):{" "}
                        {broken[0].load_error}
                      </span>
                    </>
                  )}
                </span>
              );
            })()
          ) : (
            <span className="text-amber-600">API unreachable</span>
          )}
          <button
            type="button"
            onClick={() => setShowHelp((v) => !v)}
            className="rounded border px-2 py-1"
            style={{ borderColor: "var(--border-subtle)" }}
          >
            ? keys
          </button>
        </div>
      </header>

      {/* query bar */}
      <section
        className="grid grid-cols-12 gap-3 border-b px-4 py-3"
        style={{ background: "var(--color-surface)", borderColor: "var(--border-subtle)" }}
      >
        {queryType === "trake" ? (
          <div className="col-span-10">
            <label className="mb-1 block text-[11px] font-semibold uppercase text-slate-500">
              TRAKE — một dòng cho mỗi khoảnh khắc, đúng thứ tự ({events.length} events)
            </label>
            <textarea
              ref={queryRef}
              value={eventsText}
              onChange={(e) => setEventsText(e.target.value)}
              rows={3}
              className="w-full rounded border px-2 py-1 font-mono text-[13px]"
              style={{ borderColor: "var(--border-subtle)" }}
              placeholder={"vận động viên chuẩn bị xuất phát\nvận động viên bật khỏi bục\n…"}
            />
          </div>
        ) : (
          <>
            <div className="col-span-5">
              <label className="mb-1 block text-[11px] font-semibold uppercase text-slate-500">
                Truy vấn tiếng Việt
              </label>
              <textarea
                ref={queryRef}
                value={queryVi}
                onChange={(e) => setQueryVi(e.target.value)}
                rows={3}
                className="w-full rounded border px-2 py-1 text-sm"
                style={{ borderColor: "var(--border-subtle)" }}
                placeholder="Mô tả cảnh cần tìm… (Ctrl+Enter để chạy)"
              />
            </div>
            <div className="col-span-5">
              <label className="mb-1 flex items-center gap-2 text-[11px] font-semibold uppercase text-slate-500">
                English (optional — bypasses the 11.5 s NMT)
                {autoEnFor !== null && (
                  <span
                    className={`rounded px-1 py-0.5 text-[10px] font-normal normal-case ${
                      staleEnglish
                        ? "bg-amber-100 text-amber-800"
                        : "bg-slate-100 text-slate-500"
                    }`}
                    title={
                      staleEnglish
                        ? `machine-translated from: “${autoEnFor}” — the Vietnamese has changed since`
                        : `machine-translated from the Vietnamese above`
                    }
                  >
                    {staleEnglish ? "stale auto-translation" : "auto-translated"}
                  </span>
                )}
              </label>
              <textarea
                value={queryEn}
                onChange={(e) => {
                  setQueryEn(e.target.value);
                  // Typed by a human from here on: it must not be discarded as
                  // a stale machine translation when the Vietnamese changes.
                  setAutoEnFor(null);
                }}
                rows={3}
                className="w-full rounded border px-2 py-1 text-sm"
                style={{ borderColor: "var(--border-subtle)" }}
                placeholder="Type your own English here to skip translation entirely"
              />
            </div>
          </>
        )}
        <div className="col-span-2 flex flex-col gap-1 text-[12px]">
          <div className="flex items-center gap-1">
            <span className="w-14 text-slate-500">query id</span>
            <input
              value={queryId}
              onChange={(e) => setQueryId(e.target.value)}
              className="w-full rounded border px-1 py-0.5 font-mono"
              style={{ borderColor: "var(--border-subtle)" }}
            />
          </div>
          <div className="flex items-center gap-1">
            <span className="w-14 text-slate-500">type</span>
            <select
              value={queryType}
              onChange={(e) => setQueryType(e.target.value as AicQueryType)}
              className="w-full rounded border px-1 py-0.5"
              style={{ borderColor: "var(--border-subtle)" }}
            >
              <option value="kis">kis</option>
              <option value="qa">qa</option>
              <option value="trake">trake</option>
            </select>
          </div>
          <div className="flex items-center gap-1">
            <span className="w-14 text-slate-500">RRF k</span>
            <input
              type="number"
              min={1}
              max={60}
              value={k}
              onChange={(e) => setK(Number(e.target.value) || 3)}
              className="w-full rounded border px-1 py-0.5 font-mono"
              style={{ borderColor: "var(--border-subtle)" }}
            />
          </div>
          <button
            type="button"
            onClick={() => void runSearch()}
            disabled={loading}
            title={searchAllowed ? "" : searchBlockedReason(ranking.pinnedSource)}
            className="mt-1 rounded px-2 py-1 text-white disabled:opacity-50"
            style={{
              // Left clickable on purpose while pinned: the click is refused
              // before any request goes out, and the banner it raises names the
              // file, the hash and the Discard button. A greyed-out control
              // would say "broken" where this says "not while that is pinned".
              background: searchAllowed ? "var(--color-tertiary)" : "var(--color-quaternary)",
            }}
          >
            {loading ? "searching…" : searchAllowed ? "Search" : "Search (pinned)"}
          </button>
        </div>

        <div className="col-span-12 flex flex-wrap items-center gap-4 text-[12px]">
          {ALL_ARMS.map((arm) => (
            <label key={arm} className="flex items-center gap-1">
              <input
                type="checkbox"
                checked={arms.includes(arm)}
                onChange={(e) =>
                  setArms((prev) =>
                    e.target.checked ? [...prev, arm].sort() : prev.filter((a) => a !== arm),
                  )
                }
              />
              {arm}
            </label>
          ))}
          <label className="flex items-center gap-1" title="Costs ~11.5 s/query on this CPU">
            <input
              type="checkbox"
              checked={allowNmt}
              onChange={(e) => setAllowNmt(e.target.checked)}
            />
            allow live NMT (slow)
          </label>
          {qaTypeHint(queryType)}
          {queryType === "qa" && (
            <input
              value={answerText}
              onChange={(e) => setAnswerText(e.target.value)}
              // Naming the query in the placeholder is the cheap version of the
              // fix: the answer is per query id now, and the box should look
              // like it belongs to one.
              placeholder={`Q&A answer for ${queryId} (≤100 chars)`}
              maxLength={100}
              className="w-72 rounded border px-2 py-0.5"
              style={{ borderColor: "var(--border-subtle)" }}
            />
          )}
        </div>
      </section>

      <PinnedBar
        pinnedSource={ranking.pinnedSource}
        sourcePath={pinPath}
        onSourcePathChange={setPinPath}
        onPin={() => void runPin()}
        onDiscard={discardPin}
        pinning={pinning}
        note={pinNote}
        imagesAvailable={imagesAvailable}
        rowsShown={ranking.slots.length}
        onLoadCenterReport={loadCenterReport}
        centerNote={centerNote}
        approvedCount={ranking.approvals.approved}
        suggestedCount={ranking.approvals.suggested}
      />

      <CollisionPanel
        groups={ranking.groups}
        duplicateSlots={ranking.duplicateSlots}
        blockedReason={ranking.collisionBlocked}
        onApproveOriginal={(index) => ranking.approve(index, "original")}
        onApproveSuggested={(index) => ranking.approve(index, "center_suggestion")}
        onAssign={(index, frameId, meta) =>
          ranking.approve(index, "group_reassignment", frameId, meta)
        }
        onFocus={ranking.setFocus}
      />

      {/* banners */}
      {error && (
        <div
          className="px-4 py-2 text-sm"
          style={{
            background: "var(--danger-bg)",
            borderBottom: "1px solid var(--danger-border)",
            color: "var(--danger-text)",
          }}
        >
          {error}
        </div>
      )}
      {configFetchFailed && (
        <div className="border-b border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900">
          <strong>USING BUILT-IN MANIFEST CONFIG</strong> — <code>GET /api/aic/config</code>{" "}
          failed, so the manifest border/coverage checks below are comparing against the
          compiled-in default (<code>{OFFICIAL_MANIFEST}</code>), not whatever the server is
          actually gated on right now. If <code>AIC_OFFICIAL_MANIFEST</code> was repointed
          today, this UI does not know it — the server's own 422 is still authoritative.
        </div>
      )}
      {(ranking.stale || (searchDrift && ranking.slots.length > 0)) && (
        <div className="border-b border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900">
          <strong>STALE REVIEW</strong> — {exportBlocked}. The list below is still
          {" "}
          {ranking.owner ? `${ranking.owner.queryId}'s work` : "an earlier query's work"} and is
          kept so nothing is lost; export stays disabled until Search is re-run.
        </div>
      )}
      {(packUnsaved || ranking.persistFailed) && (
        <div className="border-b border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900">
          <strong>NOT SAVED TO THIS BROWSER</strong> — localStorage refused the write
          (private window, or storage full). {packUnsaved ? "The pack" : "The reviewed order"}{" "}
          exists in this tab only and a reload will lose it. Export or assemble before
          closing the tab.
        </div>
      )}
      {staleEnglish && (
        <div className="border-b border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900">
          <strong>ENGLISH IS FROM THE PREVIOUS QUERY</strong> — it was machine-translated
          from “{autoEnFor}”. The next Search drops it and translates the Vietnamese
          on screen; type your own English to keep control of it.
        </div>
      )}
      {response?.degraded && (
        <div className="border-b border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900">
          <strong>DEGRADED</strong> — {response.arms.filter((a) => !a.ok).map((a) => a.name).join(", ")}{" "}
          did not contribute. This is <em>not</em> the measured 0.5240 configuration.
          {response.arms
            .filter((a) => !a.ok)
            .map((a) => (
              <div key={a.name} className="font-mono text-[11px]">
                {a.name}: {a.error}
              </div>
            ))}
        </div>
      )}
      {response?.warnings.map((w) => (
        <div key={w} className="border-b border-slate-200 bg-slate-50 px-4 py-1 text-[12px] text-slate-600">
          {w}
        </div>
      ))}

      {/* main */}
      <div className="flex min-h-0 flex-1">
        <main className="flex min-w-0 flex-1 flex-col">
          <div
            className="flex items-center gap-4 border-b px-4 py-1.5 text-[12px]"
            style={{ background: "var(--color-surface)", borderColor: "var(--border-subtle)" }}
          >
            <span>
              <strong>{ranking.exportable.length}</strong> slots to submit
              {ranking.slots.length !== ranking.exportable.length &&
                ` (${ranking.slots.length - ranking.exportable.length} excluded)`}
            </span>
            <span className="text-slate-500">
              {ranking.reorderedCount} reordered by hand
              {ranking.pickedCount > 0 && ` · ${ranking.pickedCount} frame-exact`}
            </span>
            {response && (
              <span className="text-slate-500">
                engine {response.elapsed_ms} ms
                {lastLatencyMs !== null && ` · round-trip ${lastLatencyMs} ms`} · translation:{" "}
                {response.translation_source}
              </span>
            )}
            {response?.arms.map((a) => (
              <span
                key={a.name}
                className={`font-mono ${a.ok ? "text-slate-500" : "text-red-600"}`}
                title={a.error || `${a.label} · chunking=${a.chunking}`}
              >
                {a.name}:{a.ok ? `${a.elapsed_ms}ms` : "FAILED"}
              </span>
            ))}
            <button
              type="button"
              onClick={() => {
                // Pinned first: a pinned review is the more expensive of the
                // two to lose and the one whose blob the legacy reader would
                // refuse anyway. `restorePinned` returns false when there is
                // none, and `restore` refuses to run while pinned, so the two
                // can never overwrite each other.
                if (!ranking.restorePinned()) ranking.restore();
              }}
              className="ml-auto rounded border px-2 py-0.5"
              style={{ borderColor: "var(--border-subtle)" }}
              title="Restore the saved review for this query id (pinned review first)"
            >
              restore saved
            </button>
            <button
              type="button"
              onClick={ranking.reset}
              className="rounded border px-2 py-0.5"
              style={{ borderColor: "var(--border-subtle)" }}
              title="Back to the engine's order (key: r)"
            >
              reset (r)
            </button>
          </div>

          <ul ref={listRef} className="min-h-0 flex-1 overflow-y-auto bg-white">
            {ranking.slots.map((slot, index) => (
              <SlotRow
                key={`${slot.video_id}-${slot.frame_id}`}
                slot={slot}
                index={index}
                focused={index === ranking.focus}
                armOrder={armOrder}
                onFocus={ranking.setFocus}
                onPromote={ranking.promoteToTop}
                onToggleRemoved={ranking.toggleRemoved}
                // Only a pinned row has three frames to rule on; passing these
                // for a legacy row would offer a decision the model cannot
                // record.
                onApprove={slot.machine ? ranking.approve : undefined}
                onUnapprove={slot.machine ? ranking.unapproveSlot : undefined}
              />
            ))}
            {ranking.slots.length === 0 && !loading && (
              <li className="p-8 text-center text-sm text-slate-400">
                No results yet. Type a Vietnamese query and press Search.
              </li>
            )}
          </ul>

          {/* export bar */}
          <div
            className="flex flex-wrap items-center gap-3 border-t px-4 py-2 text-[12px]"
            style={{ background: "var(--color-surface)", borderColor: "var(--border-subtle)" }}
          >
            <label className="flex items-center gap-1">
              manifest
              <input
                value={manifestPath}
                onChange={(e) => setManifestPath(e.target.value)}
                className="w-72 rounded border px-1 py-0.5 font-mono"
                title={`official: ${officialManifest}`}
                style={{
                  borderColor:
                    normalisePath(manifestPath) === normalisePath(officialManifest)
                      ? "var(--border-subtle)"
                      : "var(--color-danger, #dc2626)",
                }}
              />
            </label>
            <label
              className="flex items-center gap-1"
              title="Refuse to call a pack upload-ready when a manifest query has no file"
            >
              <input
                type="checkbox"
                checked={requireComplete}
                onChange={(e) => setRequireComplete(e.target.checked)}
              />
              require complete coverage
            </label>
            <label
              className="flex items-center gap-1"
              title={
                "Export against something other than the official manifest. " +
                "The pack can never be upload-ready — a small manifest is covered by a small pack."
              }
            >
              <input
                type="checkbox"
                checked={debugExport}
                onChange={(e) => setDebugExport(e.target.checked)}
              />
              debug export (never upload-ready)
            </label>
            <button
              type="button"
              onClick={() => void runExport()}
              disabled={exporting || exportBlocked !== ""}
              title={exportBlocked || "Pack the reviewed order into the official ZIP"}
              className="rounded px-3 py-1 text-white disabled:opacity-50"
              style={{ background: "var(--color-primary)" }}
            >
              {exporting ? "packing…" : "Export reviewed order (e)"}
            </button>
            <button
              type="button"
              onClick={addToPack}
              disabled={exportBlocked !== ""}
              title={
                exportBlocked ||
                "Keep this reviewed order in the pack (key: a), then assemble every query into one ZIP"
              }
              className="rounded border px-3 py-1 disabled:opacity-50"
              style={{ borderColor: "var(--border-subtle)" }}
            >
              + add to pack (a)
            </button>
            <button
              type="button"
              onClick={() => void assembleAll()}
              disabled={assembling || pack.length === 0}
              title="One /export call with every reviewed query"
              className="rounded px-3 py-1 text-white disabled:opacity-50"
              style={{ background: "var(--color-tertiary)" }}
            >
              {assembling ? "assembling…" : `Assemble all (${pack.length})`}
            </button>
            {/*
              C2: the pack lives in one browser. On competition night 2–3 people
              review in parallel and exactly one may upload (Force_Last), so the
              others need a way to hand their evening over.
            */}
            <button
              type="button"
              onClick={downloadPack}
              disabled={pack.length === 0}
              title="Write this pack to a JSON file another operator can import"
              className="rounded border px-3 py-1 disabled:opacity-50"
              style={{ borderColor: "var(--border-subtle)" }}
            >
              ↓ share pack
            </button>
            <label
              className="cursor-pointer rounded border px-3 py-1"
              style={{ borderColor: "var(--border-subtle)" }}
              title="Merge another operator's pack. Queries you already reviewed are never overwritten silently."
            >
              ↑ import pack
              <input
                type="file"
                accept="application/json,.json"
                className="hidden"
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  event.target.value = "";
                  if (file) void importPack(file);
                }}
              />
            </label>
            <input
              value={operatorName}
              onChange={(e) => {
                setOperatorName(e.target.value);
                try {
                  window.localStorage.setItem(OPERATOR_NAME_KEY, e.target.value);
                } catch {
                  /* private window: the name is a label, not state worth failing over */
                }
              }}
              placeholder="operator"
              title="Written into any pack this machine shares"
              className="w-24 rounded border px-2 py-1 text-[11px]"
              style={{ borderColor: "var(--border-subtle)" }}
            />
            {pendingPack !== null && (
              <button
                type="button"
                onClick={() => void importPack(pendingPack, true)}
                title="Take their version of every conflicting query. Yours is overwritten."
                className="rounded border px-2 py-1 text-[11px] text-amber-800"
                style={{ borderColor: "var(--border-subtle)" }}
              >
                take theirs for the conflicts
              </button>
            )}
            {packImportNote && (
              <span className="font-mono text-[11px] text-slate-600">{packImportNote}</span>
            )}
            {exportBlocked !== "" && ranking.slots.length > 0 && (
              <span className="text-amber-700">export blocked: {exportBlocked}</span>
            )}
            {pack.length > 0 && (
              <span className="w-full font-mono text-[11px] text-slate-500">
                pack:{" "}
                {pack.map((q) => (
                  <button
                    key={q.queryId}
                    type="button"
                    onClick={() => {
                      const written = removeReviewed(window.localStorage, q.queryId);
                      setPack(written.queries);
                      setPackUnsaved(!written.persisted);
                    }}
                    title={`${q.answers.length} slots, reviewed ${q.reviewedAt.slice(0, 19)} — click to drop`}
                    className="mr-1 rounded border px-1 hover:bg-slate-100"
                    style={{ borderColor: "var(--border-subtle)" }}
                  >
                    {q.queryId}:{q.queryType}·{q.answers.length}
                  </button>
                ))}
              </span>
            )}
            {exportResult && (
              <span
                className={`font-mono ${
                  exportResult.upload_ready ? "text-emerald-700" : "text-red-600"
                }`}
              >
                {exportResult.upload_ready ? "UPLOAD-READY" : "NOT UPLOAD-READY"} ·{" "}
                {exportResult.files} file(s), {exportResult.total_rows} rows · sha
                {exportResult.zip_sha256.slice(0, 12)}…
                {exportResult.missing_queries.length > 0 &&
                  ` · missing ${exportResult.missing_queries.length}: ${exportResult.missing_queries
                    .slice(0, 5)
                    .join(", ")}`}
              </span>
            )}
            {exportResult && !exportResult.upload_ready && (
              <span className="w-full font-mono text-[11px] text-red-600">
                {[...exportResult.validator_errors, ...exportResult.ranked_errors]
                  .slice(0, 4)
                  .map((e) => `${e.field || "-"}: ${e.message}`)
                  .join(" · ") ||
                  (exportResult.debug_export
                    ? "debug export — never upload-ready by construction"
                    : !exportResult.manifest_is_official
                      ? `not judged against the official manifest ` +
                        `(${exportResult.manifest_queries}/${exportResult.expected_queries} queries)`
                      : "coverage gate refused this pack")}
              </span>
            )}
            {/* Which ruler produced that verdict. Runbook §9 has the operator
                read these back before uploading, because "upload-ready" is only
                as good as the manifest it was measured against (R4-01). */}
            {exportResult && (
              <span className="w-full font-mono text-[11px] text-slate-500">
                manifest: {exportResult.manifest_queries}/{exportResult.expected_queries} queries ·
                official={String(exportResult.manifest_is_official)}
                {exportResult.manifest_sha256 &&
                  ` · sha${exportResult.manifest_sha256.slice(0, 12)}…`}
              </span>
            )}
            {exportResult && (
              <span className="w-full break-all font-mono text-[11px] text-slate-500">
                {exportResult.zip_path}
              </span>
            )}
          </div>
        </main>

        <aside
          className="w-[380px] shrink-0 border-l"
          style={{ background: "var(--color-surface)", borderColor: "var(--border-subtle)" }}
        >
          <FrameReviewPanel
            slot={focusedSlot}
            neighbors={4}
            onJumpFrame={(videoId, frameId) => {
              const index = ranking.slots.findIndex(
                (s) => s.video_id === videoId && s.frame_id === frameId,
              );
              if (index >= 0) ranking.setFocus(index);
            }}
            // The frame the human picked out of the video replaces the engine's
            // keyframe in *this* slot; `currentAnswers` reads straight off the
            // slots, so the export carries the picked index with no second path.
            onPickFrame={(frameId, eventIndex) =>
              ranking.setSlotFrame(ranking.focus, frameId, eventIndex)
            }
          />
        </aside>
      </div>

      {showHelp && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40"
          onClick={() => setShowHelp(false)}
        >
          <div
            className="w-[520px] rounded-lg p-5"
            style={{ background: "var(--color-surface)" }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-3 font-semibold">Keyboard workflow</div>
            <table className="w-full text-sm">
              <tbody>
                {HELP_ROWS.map(([keys, what]) => (
                  <tr key={keys}>
                    <td className="w-44 py-0.5 font-mono text-[12px]">{keys}</td>
                    <td className="py-0.5 text-slate-600">{what}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-3 text-[11px] text-slate-500">
              The submission is always the full ordered list, never a single pick.
              Excluded slots are dropped from the export but stay visible so the
              decision is reversible.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

function qaTypeHint(queryType: AicQueryType) {
  if (queryType !== "qa") return null;
  return (
    <span className="text-[11px] text-amber-700">
      Q&amp;A rows carry the same answer on every slot — an empty answer scores 0.
    </span>
  );
}
