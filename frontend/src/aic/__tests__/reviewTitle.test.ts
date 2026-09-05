import assert from "node:assert/strict";
import { it } from "node:test";
import { reviewVideoTitle } from "../reviewTitle.ts";
import type { OperatorSlot } from "../types.ts";

function slot(
  videoId: string,
  title: string,
  approvedVideoId: string | null = null,
) {
  return { video_id: videoId, title, approvedVideoId } as OperatorSlot;
}

it("shows the stored Vietnamese title after LOCK without changing the slot", () => {
  const original = Object.freeze(slot("L26_V161", "CÁ SÒNG NƯỚNG MUỐI HẠT"));
  assert.equal(
    reviewVideoTitle(original, [original]),
    "CÁ SÒNG NƯỚNG MUỐI HẠT",
  );
});

it("keeps the title for an approved frame within the same video", () => {
  const approved = slot("L26_V161", "Món ngon mỗi ngày", "L26_V161");
  assert.equal(reviewVideoTitle(approved, [approved]), "Món ngon mỗi ngày");
});

it("uses the current video's known title after a cross-video human import", () => {
  const imported = slot("L24_V022", "Old carrier title", "L24_V026");
  const sameVideo = slot("L24_V026", "Current video title");
  assert.equal(
    reviewVideoTitle(imported, [imported, sameVideo]),
    "Current video title",
  );
});

it("does not label an imported video with its carrier's title when metadata is absent", () => {
  const imported = slot("L24_V022", "Unrelated carrier title", "L24_V026");
  assert.equal(reviewVideoTitle(imported, [imported]), "");
  assert.equal(reviewVideoTitle(slot("L24_V026", ""), []), "");
});
