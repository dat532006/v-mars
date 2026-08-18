// Merge the three operator packs through the real UI code, not a re-implementation.
//
// Runbook §4.0 has unit tests for mergePack but no run where the merged result
// went on to /api/aic/export. Re-implementing the merge in Python here would
// have proved nothing about the code the operators actually click, so this
// imports frontend/src/aic/packFile.ts directly -- Node 24 strips the types.
//
//   node runs/a1_rehearsal/merge_packs.mjs
//
// Writes runs/a1_rehearsal/ui/pack_merged.json, and prints added/conflicts per
// import so a query two people reviewed is visible rather than silently kept.

import { readFileSync, writeFileSync } from "node:fs";
import { parsePack, mergePack, buildPack } from "../../frontend/src/aic/packFile.ts";

const dir = new URL("./ui/", import.meta.url);
const files = ["pack_op1.json", "pack_op2.json", "pack_op3.json"];

let merged = [];
for (const name of files) {
  const parsed = parsePack(readFileSync(new URL(name, dir), "utf8"));
  if (!parsed.ok) {
    console.error(`${name}: REFUSED -- ${parsed.error}`);
    process.exit(1);
  }
  const result = mergePack(merged, parsed.pack.queries);
  merged = result.queries;
  console.log(
    `${name}: operator=${parsed.pack.operator} incoming=${parsed.pack.queries.length} ` +
      `added=${result.added.length} conflicts=${result.conflicts.length} ` +
      `replaced=${result.replaced.length}`,
  );
}

const bytes = buildPack(merged, { exportedAt: "2026-08-18T00:00:00.000Z", operator: "submit-seat" });
writeFileSync(new URL("pack_merged.json", dir), bytes);
console.log(`merged pack: ${merged.length} query(ies) -> ui/pack_merged.json`);

// Determinism is the property that lets two operators diff their evenings, so
// check it here rather than trusting the unit test to cover the real data.
const again = buildPack([...merged].reverse(), {
  exportedAt: "2026-08-18T00:00:00.000Z",
  operator: "submit-seat",
});
console.log(`deterministic bytes on reversed input: ${again === bytes}`);
