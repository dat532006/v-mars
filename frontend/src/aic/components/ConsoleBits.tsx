/**
 * The small shared pieces of the operator console.
 *
 * Three of them carry rules rather than styling:
 *
 * - `GateChip` has three states and they are not interchangeable. A chip that
 *   does **not apply** to this query is quiet *and* excluded from the `n / m`
 *   count, because a gate that cannot fail is not a gate this query has to
 *   pass. Counting it would let a KIS report "6 / 7" forever on a Q&A gate it
 *   can never satisfy.
 * - `BlockedButton` never renders a bright control that reports a failure after
 *   the click. If there is a reason, the button is disabled and the reason is
 *   its `title`.
 * - `Thumb` is 16:9 with `object-fit: cover`, at whatever width the size slider
 *   set. A missing image says "no image" and shows the path in BTC's archive —
 *   never a broken `<img>`, and never an empty box that reads as "nothing
 *   matched".
 */

import type { ReactNode } from "react";
import { aicAssetUrl } from "../api";
import { ICONS } from "./icons";

/** Phosphor, inline, `fill: currentColor` — no icon font, no network. */
export function Icon({
  path,
  size = 14,
  title,
}: {
  path: string;
  size?: number;
  title?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 256 256"
      fill="currentColor"
      aria-hidden={title ? undefined : true}
      role={title ? "img" : undefined}
      style={{ display: "block", flex: "none" }}
    >
      {title ? <title>{title}</title> : null}
      <path d={path} />
    </svg>
  );
}

export type ChipState = "pass" | "blocked" | "na";

/**
 * One gate light.
 *
 * `na` is not a weaker `pass`. It is drawn quietly, carries an info icon, and
 * the caller must leave it out of the `n / m` denominator.
 */
export function GateChip({
  state,
  children,
  title,
}: {
  state: ChipState;
  children: ReactNode;
  title?: string;
}) {
  const className =
    state === "blocked"
      ? "aic-chip aic-chip-blocked"
      : state === "na"
        ? "aic-chip aic-chip-na"
        : "aic-chip";
  return (
    <span className={className} title={title}>
      {state === "blocked" ? (
        <span className="aic-dot" />
      ) : state === "na" ? (
        <span className="aic-tick">
          <Icon path={ICONS.info} size={11} />
        </span>
      ) : (
        <span className="aic-tick">
          <Icon path={ICONS.check} size={11} />
        </span>
      )}
      {children}
    </span>
  );
}

/**
 * A button that is disabled *before* it is pressed, with the reason on it.
 *
 * `blockedReason` empty means enabled. Anything else disables the control and
 * becomes its `title`, so hovering answers "why can I not do this" without a
 * click that fails.
 */
export function BlockedButton({
  blockedReason,
  onClick,
  children,
  variant = "secondary",
  small,
  title,
}: {
  blockedReason: string;
  onClick: () => void;
  children: ReactNode;
  variant?: "primary" | "secondary" | "danger";
  small?: boolean;
  title?: string;
}) {
  const classes = ["aic-btn"];
  if (variant === "primary") classes.push("aic-btn-primary");
  if (variant === "danger") classes.push("aic-btn-danger");
  if (small) classes.push("aic-btn-sm");
  return (
    <button
      type="button"
      className={classes.join(" ")}
      disabled={blockedReason !== ""}
      title={blockedReason || title}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

/**
 * A 16:9 keyframe, or an honest statement that there is no image.
 *
 * A partial keyframe download makes a directory check pass and then the panel
 * promises pictures it cannot show, so availability is read per row from what
 * the server sent about *that* row.
 */
export function Thumb({
  url,
  path,
  alt,
  width,
}: {
  url: string;
  path: string;
  alt: string;
  width?: number;
}) {
  const style = width ? ({ width: `${width}px` } as const) : undefined;
  if (!url) {
    return (
      <span
        className="aic-thumb-missing"
        style={style}
        title={path ? `no image on this machine — BTC archive path: ${path}` : "no image"}
      >
        no image
      </span>
    );
  }
  return (
    <img className="aic-thumb" style={style} src={aicAssetUrl(url)} alt={alt} loading="lazy" />
  );
}

export function Badge({ label }: { label: string }) {
  const className =
    label === "LOCKED" || label === "HUMAN_REVIEW_CONFIRMED"
      ? "aic-tag aic-tag-neutral"
      : label === "NON-STANDARD" || label === "DEGRADED"
        ? "aic-tag aic-tag-outline"
        : "aic-tag aic-tag-neutral";
  const title =
    label === "LOCKED"
      ? "the machine frames are frozen and Search is closed — a property, not a state"
      : label === "HUMAN_TOUCHED"
        ? "somebody has changed something on this query"
        : label === "HUMAN_REVIEW_CONFIRMED"
          ? "somebody pressed “Mark REVIEWED”"
          : label === "NON-STANDARD"
            ? "locked from a degraded or non-baseline retrieval run — cannot enter an official pack"
            : label === "DEGRADED"
              ? "the ranking was fused from a run where at least one arm failed"
              : undefined;
  return (
    <span className={className} title={title}>
      {label}
    </span>
  );
}

const STATE_LABEL: Record<string, string> = {
  not_searched: "NOT_SEARCHED",
  searching: "SEARCHING",
  search_failed: "SEARCH_FAILED",
  machine_result: "MACHINE_RESULT",
  machine_result_degraded: "MACHINE_RESULT_DEGRADED",
  needs_review: "NEEDS_REVIEW",
  reviewed: "REVIEWED",
  ready: "READY",
};

export function StateTag({ state }: { state: string }) {
  const className =
    state === "ready"
      ? "aic-tag aic-tag-ready"
      : state === "reviewed"
        ? "aic-tag aic-tag-accent"
        : state === "needs_review" || state === "machine_result_degraded"
          ? "aic-tag aic-tag-outline"
          : "aic-tag aic-tag-neutral";
  return (
    <span
      className={className}
      title={
        state === "needs_review"
          ? "locked, but nobody has said they reviewed it — LOCK does not take a query out of the queue"
          : undefined
      }
    >
      {STATE_LABEL[state] ?? state}
    </span>
  );
}

export function Kicker({ children }: { children: ReactNode }) {
  return <div className="aic-kicker">{children}</div>;
}

export function Banner({
  tone = "blocked",
  children,
}: {
  tone?: "blocked" | "quiet";
  children: ReactNode;
}) {
  return (
    <div className={tone === "quiet" ? "aic-banner aic-banner-quiet" : "aic-banner"}>
      {children}
    </div>
  );
}

/** `1 234` — the counts in this console are read down columns, so they align. */
export function Num({ value }: { value: number | string }) {
  return <span className="mono">{value}</span>;
}
