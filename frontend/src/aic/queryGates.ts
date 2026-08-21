/**
 * The gate strip: every reason a query cannot enter the pack, as named lights.
 *
 * The rule the whole screen rests on — *everything that can block a submission
 * is a light with a name, the action is dark while a light is red, and each
 * light says its own number.*
 *
 * Two things this module is careful about.
 *
 * **Order.** It follows `exportBlockedReason`'s order, because that is the
 * order the server will report failures in and an operator who fixes them
 * top-to-bottom should not be sent back up. A wasted slot is a property of
 * *the list*, so it is reported before anything about answers or manifests,
 * which are properties of the submission around it.
 *
 * **"Does not apply" is not "passes".** A KIS has no Q&A answer to give and a
 * TRAKE has no collision domain to be in. Those lights are drawn quietly, with
 * an info icon, and are left out of the `n / m` denominator — counting them
 * would let a query sit at "6 / 7" forever on a gate it can never satisfy, and
 * the operator would go looking for work that does not exist.
 *
 * The verdicts themselves come from the server (`QueryView.blockers`), derived
 * by the same function the Overview counts with. This file decides only which
 * lights exist, what they are called, and which of them this query has to pass.
 */

import type { Blocker, QueryView } from "./workspaceTypes";

export type GateState = "pass" | "blocked" | "na";

export interface GateLight {
  id: string;
  label: string;
  state: GateState;
  /** Shown as the chip's tooltip; the full sentence when blocked. */
  detail: string;
}

export interface GateContext {
  /** `GET /api/aic/config` answered — otherwise nothing here can be official. */
  manifestAuthority: boolean;
  /** The round's policy, or `null` when the server could not read it. */
  mappedOnly: boolean | null;
  /** Slots that are not excluded — what would actually be written. */
  exportableCount: number;
}

function find(blockers: Blocker[], code: string): Blocker | undefined {
  return blockers.find((b) => b.code === code);
}

/**
 * The lights for one query, in `exportBlockedReason` order.
 *
 * An unlocked query has no gate strip at all: there is nothing to submit and
 * nothing to review, and drawing seven grey lights would suggest otherwise.
 */
export function gateLights(query: QueryView, context: GateContext): GateLight[] {
  if (!query.locked) return [];
  const lights: GateLight[] = [];

  lights.push({
    id: "slots",
    label:
      context.exportableCount > 0
        ? `${context.exportableCount} slot(s) will be submitted`
        : "nothing to submit",
    state: context.exportableCount > 0 ? "pass" : "blocked",
    detail:
      context.exportableCount > 0
        ? "every row that is not excluded travels into the pack"
        : "every slot is excluded — there is nothing to export",
  });

  const snapshot = query.lock?.snapshot_id ?? "";
  lights.push({
    id: "identity",
    label: snapshot ? "search identity" : "no search identity",
    state: snapshot ? "pass" : "blocked",
    detail: snapshot
      ? `snapshot ${snapshot} — the server checks this was issued for ${query.query_id} (${query.query_type})`
      : "this ranking cannot prove which search produced it — discard the lock and search again",
  });

  const nonStandard = find(query.blockers, "non_standard");
  lights.push({
    id: "profile",
    label: nonStandard ? "NON-STANDARD ranking" : "baseline profile",
    state: nonStandard ? "blocked" : "pass",
    detail:
      nonStandard?.message ??
      "the ranking came from the round's own retrieval profile, unmodified",
  });

  const collision = find(query.blockers, "collision");
  if (query.query_type === "trake") {
    lights.push({
      id: "collision",
      label: "duplicate-frame gate does not apply",
      state: "na",
      // The domain rule is the *type*, never `frame_ids.length > 1`: a TRAKE
      // with one event still answers with a tuple, and typing the rule the
      // other way puts it in the KIS domain where a legitimate repeat reads
      // as a wasted slot.
      detail:
        'query.type === "trake" — a TRAKE answer\'s identity is its whole event tuple, ' +
        "which stays true when n_events is 1",
    });
  } else {
    lights.push({
      id: "collision",
      label: collision
        ? `duplicate frames: ${query.duplicate_slots} wasted slot(s)`
        : "no duplicate frames",
      state: collision ? "blocked" : "pass",
      detail:
        collision?.message ??
        "no two ranks answer with the same (video_id, frame_id)",
    });
  }

  if (query.query_type === "qa") {
    const qa =
      find(query.blockers, "qa_missing") ?? find(query.blockers, "qa_stale");
    lights.push({
      id: "qa",
      label: qa
        ? query.qa_status === "stale"
          ? "Q&A_STALE"
          : "Q&A answer missing"
        : "Q&A confirmed",
      state: qa ? "blocked" : "pass",
      detail:
        qa?.message ??
        "the answer is confirmed against rank 1's (video_id, frame_id) and the locked snapshot",
    });
  } else {
    lights.push({
      id: "qa",
      label: "Q&A does not apply",
      state: "na",
      detail: `query.type === "${query.query_type}" — no answer text is submitted`,
    });
  }

  if (query.query_type === "trake") {
    const trake = find(query.blockers, "trake_invalid");
    lights.push({
      id: "trake",
      label: trake
        ? "TRAKE tuples invalid"
        : `TRAKE tuples complete (n_events ${query.n_events ?? "?"})`,
      state: trake ? "blocked" : "pass",
      detail:
        query.trake_problems.join(" · ") ||
        "every row carries exactly n_events frames, in time order",
    });
  } else {
    lights.push({
      id: "trake",
      label: "TRAKE checks do not apply",
      state: "na",
      detail: `query.type === "${query.query_type}"`,
    });
  }

  const mapped = find(query.blockers, "mapped_only");
  const policyUnknown = find(query.blockers, "policy_unknown");
  const decoded = query.slots.filter(
    (s) => !s.removed && s.approvalSource === "decoded_manual",
  ).length;
  if (context.mappedOnly === null) {
    lights.push({
      id: "mapped",
      label: "round policy unknown",
      state: "blocked",
      detail:
        policyUnknown?.message ??
        "the server could not report whether this round is mapped-only — decoded frames are " +
          "unavailable and nothing here can be called official until it can",
    });
  } else if (!context.mappedOnly) {
    lights.push({
      id: "mapped",
      label: "mapped-only is off this round",
      state: "na",
      detail: "decoded frames are permitted; provenance still decides at export",
    });
  } else {
    lights.push({
      id: "mapped",
      label: mapped
        ? `${decoded} decoded slot(s) — round is mapped-only`
        : "mapped-only satisfied",
      state: mapped ? "blocked" : "pass",
      detail:
        mapped?.message ??
        "every submitted frame is a BTC keyframe, which is what this round accepts",
    });
  }

  lights.push({
    id: "manifest",
    label: context.manifestAuthority ? "manifest authority" : "MANIFEST AUTHORITY UNKNOWN",
    state: context.manifestAuthority ? "pass" : "blocked",
    detail: context.manifestAuthority
      ? "GET /api/aic/config answered — coverage will be measured against the official manifest"
      : "the server's config could not be read. Compiled-in values are diagnostic only and " +
        "never make an official light green; Freeze and Pack are blocked.",
  });

  lights.push({
    id: "reviewed",
    label: query.human_review_confirmed ? "reviewed by a person" : "not reviewed yet",
    state: query.human_review_confirmed ? "pass" : "blocked",
    detail: query.human_review_confirmed
      ? "somebody pressed “Mark REVIEWED” for this query"
      : "a machine result nobody has confirmed is not an answer — press “Mark REVIEWED” when " +
        "you have looked at it. No edit is required first.",
  });

  return lights;
}

/** `n / m` over the lights that **apply**. `na` is in neither number. */
export function gateScore(lights: GateLight[]): { passed: number; applicable: number } {
  const applicable = lights.filter((light) => light.state !== "na");
  return {
    passed: applicable.filter((light) => light.state === "pass").length,
    applicable: applicable.length,
  };
}

/** Every blocking light joined into the one sentence row 2 of the strip shows. */
export function blockingSentence(lights: GateLight[]): string {
  return lights
    .filter((light) => light.state === "blocked")
    .map((light) => light.detail)
    .join(" · ");
}

/**
 * Why an action is unavailable, or `""`.
 *
 * Used as the `title` of every disabled control, so hovering answers "why can I
 * not press this" without a click that fails.
 */
export function actionBlockedReason(lights: GateLight[]): string {
  const blocked = lights.filter((light) => light.state === "blocked");
  if (blocked.length === 0) return "";
  const { applicable, passed } = gateScore(lights);
  return `${applicable - passed} of ${applicable} gate(s) still red: ${blocked
    .map((light) => light.label)
    .join(", ")}`;
}
