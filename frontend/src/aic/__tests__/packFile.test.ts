/**
 * C2: the reviewed pack has to survive the trip between two operators.
 *
 * What is being pinned is not "JSON round-trips" — it is the three properties
 * that make sharing safe on a night where exactly one person may upload:
 * identical work serialises to identical bytes, a malformed file imports
 * nothing at all, and a query that exists on both sides is never overwritten
 * without being told.
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  PACK_FILE_KIND,
  PACK_FILE_VERSION,
  buildPack,
  mergePack,
  packFilename,
  parsePack,
} from "../packFile.ts";
import type { ReviewedQuery } from "../reviewedStore.ts";

const AT = "2026-08-21T12:34:56.000Z";

function query(queryId: string, overrides: Partial<ReviewedQuery> = {}): ReviewedQuery {
  return {
    queryId,
    queryType: "kis",
    snapshotId: `${queryId}-snapshot-0123456789`,
    reviewedAt: "2026-08-21T12:00:00.000Z",
    answers: [
      { video_id: "L21_V001", frame_id: 3000, frame_ids: [3000], answer_text: "" },
      { video_id: "L21_V002", frame_id: 90, frame_ids: [90], answer_text: "" },
    ],
    ...overrides,
  };
}

describe("buildPack — deterministic bytes", () => {
  it("produces the same file whatever order the queries were reviewed in", () => {
    const a = buildPack([query("q101"), query("q102"), query("q103")], { exportedAt: AT });
    const b = buildPack([query("q103"), query("q101"), query("q102")], { exportedAt: AT });
    assert.equal(a, b);
  });

  it("stamps kind and version so a stray JSON file cannot be imported", () => {
    const file = JSON.parse(buildPack([query("q101")], { exportedAt: AT }));
    assert.equal(file.kind, PACK_FILE_KIND);
    assert.equal(file.version, PACK_FILE_VERSION);
    assert.equal(file.exportedAt, AT);
  });

  it("keeps the operator's rank order inside a query untouched", () => {
    const ordered = query("q101", {
      answers: [
        { video_id: "V3", frame_id: 3, answer_text: "" },
        { video_id: "V1", frame_id: 1, answer_text: "" },
        { video_id: "V2", frame_id: 2, answer_text: "" },
      ],
    });
    const file = JSON.parse(buildPack([ordered], { exportedAt: AT }));
    assert.deepEqual(
      file.queries[0].answers.map((a: { video_id: string }) => a.video_id),
      ["V3", "V1", "V2"],
    );
  });

  it("drops fields the format does not define instead of shipping them", () => {
    const dirty = { ...query("q101"), secret: "local note" } as ReviewedQuery;
    const file = JSON.parse(buildPack([dirty], { exportedAt: AT }));
    assert.equal("secret" in file.queries[0], false);
  });
});

describe("round trip", () => {
  it("survives export → import with every field intact", () => {
    const trake = query("q301", {
      queryType: "trake",
      answers: [{ video_id: "L26_V194", frame_id: 100, frame_ids: [100, 250, 400], answer_text: "" }],
    });
    const qa = query("q201", {
      queryType: "qa",
      answers: [{ video_id: "L21_V001", frame_id: 500, frame_ids: [500], answer_text: "5" }],
    });

    const result = parsePack(buildPack([trake, qa], { exportedAt: AT, operator: "cuong" }));
    assert.equal(result.ok, true);
    if (!result.ok) return;

    assert.equal(result.pack.operator, "cuong");
    assert.deepEqual(
      result.pack.queries.map((q) => q.queryId),
      ["q201", "q301"],
    );
    const back = result.pack.queries[1];
    assert.equal(back.queryType, "trake");
    assert.deepEqual(back.answers[0].frame_ids, [100, 250, 400]);
    assert.equal(result.pack.queries[0].answers[0].answer_text, "5");
    // Re-exporting an imported pack must give the same bytes.
    assert.equal(
      buildPack(result.pack.queries, { exportedAt: AT, operator: "cuong" }),
      buildPack([trake, qa], { exportedAt: AT, operator: "cuong" }),
    );
  });
});

describe("parsePack — fail closed", () => {
  const cases: [string, string, RegExp][] = [
    ["not JSON at all", "{oops", /not valid JSON/],
    ["a JSON array", "[]", /must be a JSON object/],
    ["someone else's JSON", JSON.stringify({ hello: "world" }), /not an operator pack/],
    [
      "a future version",
      JSON.stringify({ kind: PACK_FILE_KIND, version: 99, queries: [] }),
      /version 99/,
    ],
    [
      "no queries",
      JSON.stringify({ kind: PACK_FILE_KIND, version: PACK_FILE_VERSION, queries: [] }),
      /no queries/,
    ],
  ];

  for (const [name, text, pattern] of cases) {
    it(`rejects ${name}`, () => {
      const result = parsePack(text);
      assert.equal(result.ok, false);
      if (result.ok) return;
      assert.match(result.error, pattern);
    });
  }

  function packWith(queries: unknown[]): string {
    return JSON.stringify({ kind: PACK_FILE_KIND, version: PACK_FILE_VERSION, queries });
  }

  it("rejects the whole file when one query is malformed", () => {
    const result = parsePack(packWith([query("q101"), { ...query("q102"), queryType: "avs" }]));
    assert.equal(result.ok, false);
    if (result.ok) return;
    assert.match(result.error, /q102/);
    assert.match(result.error, /kis\|qa\|trake/);
  });

  it("rejects a frame id that is not a non-negative integer", () => {
    for (const bad of ["3000", -1, 12.5, null]) {
      const broken = query("q101", {
        answers: [{ video_id: "V1", frame_id: bad as number, answer_text: "" }],
      });
      const result = parsePack(packWith([broken]));
      assert.equal(result.ok, false, `frame_id ${JSON.stringify(bad)} was accepted`);
      if (result.ok) return;
      assert.match(result.error, /frame_id must be an integer/);
    }
  });

  it("rejects a TRAKE tuple holding a non-integer", () => {
    const broken = query("q301", {
      queryType: "trake",
      answers: [{ video_id: "V1", frame_id: 1, frame_ids: [1, "2" as unknown as number], answer_text: "" }],
    });
    const result = parsePack(packWith([broken]));
    assert.equal(result.ok, false);
  });

  it("rejects a query with no snapshot — the server could not export it anyway", () => {
    const result = parsePack(packWith([query("q101", { snapshotId: "" })]));
    assert.equal(result.ok, false);
    if (result.ok) return;
    assert.match(result.error, /snapshotId/);
  });

  it("rejects an empty answer list rather than importing a blank query", () => {
    const result = parsePack(packWith([query("q101", { answers: [] })]));
    assert.equal(result.ok, false);
  });

  it("rejects the same query id twice — there is no way to tell which is current", () => {
    const result = parsePack(packWith([query("q101"), query("q101")]));
    assert.equal(result.ok, false);
    if (result.ok) return;
    assert.match(result.error, /q101 twice/);
  });
});

describe("mergePack — never overwrite silently", () => {
  it("adds queries the receiving pack does not have", () => {
    const merged = mergePack([query("q101")], [query("q102"), query("q103")]);
    assert.deepEqual(merged.added, ["q102", "q103"]);
    assert.deepEqual(merged.conflicts, []);
    assert.deepEqual(
      merged.queries.map((q) => q.queryId),
      ["q101", "q102", "q103"],
    );
  });

  it("reports a query reviewed by both and keeps the local one", () => {
    const mine = query("q101", { reviewedAt: "2026-08-21T10:00:00.000Z" });
    const theirs = query("q101", { reviewedAt: "2026-08-21T11:00:00.000Z" });
    const merged = mergePack([mine], [theirs]);

    assert.deepEqual(merged.conflicts, ["q101"]);
    assert.deepEqual(merged.replaced, []);
    assert.equal(merged.queries[0].reviewedAt, mine.reviewedAt);
  });

  it("replaces only when the operator asks, and says which", () => {
    const mine = query("q101", { reviewedAt: "2026-08-21T10:00:00.000Z" });
    const theirs = query("q101", { reviewedAt: "2026-08-21T11:00:00.000Z" });
    const merged = mergePack([mine], [theirs], { overwrite: true });

    assert.deepEqual(merged.replaced, ["q101"]);
    assert.deepEqual(merged.conflicts, []);
    assert.equal(merged.queries[0].reviewedAt, theirs.reviewedAt);
  });

  it("leaves the receiving pack untouched when the import is empty", () => {
    const merged = mergePack([query("q101")], []);
    assert.deepEqual(
      merged.queries.map((q) => q.queryId),
      ["q101"],
    );
    assert.deepEqual(merged.added, []);
  });

  it("merges three operators into one manifest-ordered pack", () => {
    const a = [query("q101"), query("q104")];
    const b = [query("q102")];
    const c = [query("q103"), query("q105")];
    const first = mergePack(a, b);
    const second = mergePack(first.queries, c);

    assert.deepEqual(
      second.queries.map((q) => q.queryId),
      ["q101", "q102", "q103", "q104", "q105"],
    );
    assert.deepEqual(second.conflicts, []);
  });
});

describe("packFilename", () => {
  it("is sortable and carries the operator", () => {
    assert.equal(packFilename(AT, "cuong"), "aic-pack_2026-08-21T12-34-56-000Z_cuong.json");
  });

  it("strips anything that would not survive a filesystem", () => {
    assert.equal(packFilename(AT, "../etc/passwd"), "aic-pack_2026-08-21T12-34-56-000Z_etcpasswd.json");
    assert.equal(packFilename(AT, ""), "aic-pack_2026-08-21T12-34-56-000Z.json");
  });
});
