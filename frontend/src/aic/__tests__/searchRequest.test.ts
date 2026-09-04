import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { workspaceSearchPayload } from "../searchRequest.ts";

describe("workspace Search V2 request seam", () => {
  it("keeps the default and explicit OFF path on the legacy flag value", () => {
    assert.deepEqual(workspaceSearchPayload(), {
      advanced: false,
      experimental_search_v2: false,
      auto_lock: true,
    });
    assert.deepEqual(workspaceSearchPayload({ experimentalSearchV2: false }), {
      advanced: false,
      experimental_search_v2: false,
      auto_lock: true,
    });
  });

  it("uses the existing experimental_search_v2 field without opening Advanced", () => {
    assert.deepEqual(workspaceSearchPayload({ experimentalSearchV2: true }), {
      advanced: false,
      experimental_search_v2: true,
      auto_lock: true,
    });
  });

  it("keeps Search V2 independent from the existing NON-STANDARD controls", () => {
    assert.deepEqual(
      workspaceSearchPayload({
        experimentalSearchV2: true,
        advanced: { k: 17, maxSlotsPerVideo: 3 },
      }),
      {
        advanced: true,
        experimental_search_v2: true,
        auto_lock: true,
        arms: [],
        k: 17,
        top: null,
        allow_nmt: false,
        trake_prior_weight: 0,
        trake_fusion: "additive",
        max_slots_per_video: 3,
      },
    );
  });
});
