import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { parseTimestamp } from "../mappedRescue.ts";

describe("mapped rescue timestamp parsing", () => {
  it("accepts seconds, mm:ss, and hh:mm:ss", () => {
    assert.equal(parseTimestamp("83.5"), 83.5);
    assert.equal(parseTimestamp("01:23.5"), 83.5);
    assert.equal(parseTimestamp("1:01:23"), 3683);
  });

  it("rejects empty, malformed, and out-of-range clocks", () => {
    assert.equal(parseTimestamp(""), null);
    assert.equal(parseTimestamp("one minute"), null);
    assert.equal(parseTimestamp("1:60"), null);
  });
});
