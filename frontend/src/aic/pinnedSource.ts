/**
 * Pinned mode: the ranking on screen came from a CLI run, not from this app.
 *
 * The bug this exists to stop is one line long. `AicOperatorApp.runSearch`
 * calls `ranking.load(...)` unconditionally, so pressing Search — the most
 * reflexive key on the screen — replaces the list wholesale. When the list was
 * produced by the CLI that will actually be scored, that keystroke silently
 * swaps the submitted ranking for a different one built with whatever the boxes
 * happened to hold. Nothing on screen says it happened, and the two rankings
 * look alike.
 *
 * So pinned mode is not a badge. It is a hard gate on the one code path that
 * can destroy the pinned list, and unpinning is an explicit act with its own
 * button. Everything here is pure so the gate is testable without a DOM — the
 * component may only *render* the answer these functions give.
 */

/** Where the pinned ranking came from, as the server measured it. */
export interface PinnedSource {
  /** sha256 of the ranked CSV, computed by the server from the file's bytes. */
  sourceSha256: string;
  /** Repo-relative path of that CSV. */
  sourcePath: string;
  /** Always `"standalone"`; the server refuses anything else (lineage). */
  queryLayout: string;
  /** ISO timestamp of the pin, for the ledger and the on-screen line. */
  pinnedAt: string;
}

/** True when a CLI ranking owns the screen. */
export function isPinned(source: PinnedSource | null | undefined): boolean {
  return source != null && source.sourceSha256 !== "";
}

/**
 * The first 12 characters of a hash — enough to compare against the CLI's own
 * output by eye, short enough to sit in a header.
 *
 * The full hash is what the server checks at export time; this is only ever
 * for a human to recognise.
 */
export function shortSha(sha: string): string {
  return sha.slice(0, 12);
}

/**
 * Why Search is refused right now. Empty string means it may run.
 *
 * Names the way out, because a gate whose escape hatch is not written next to
 * it gets worked around by reloading the page — which loses the same list the
 * gate was protecting.
 */
export function searchBlockedReason(source: PinnedSource | null | undefined): string {
  if (!isPinned(source)) return "";
  const pinned = source as PinnedSource;
  return (
    `this ranking is pinned to ${pinned.sourcePath} (${shortSha(pinned.sourceSha256)}) — ` +
    `searching would replace it with a different ranking. ` +
    `Press “Discard pinned ranking” first if that is what you want.`
  );
}

/** The gate itself: may `runSearch` proceed? */
export function canRunSearch(source: PinnedSource | null | undefined): boolean {
  return searchBlockedReason(source) === "";
}

/** Leave pinned mode. Separate from clearing slots — the caller decides that. */
export function discardPinned(): null {
  return null;
}
