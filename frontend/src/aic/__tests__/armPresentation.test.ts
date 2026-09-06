import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { armPresentation } from "../armPresentation.ts";
import type { ArmMeta } from "../workspaceTypes.ts";

function arm(over: Partial<ArmMeta> = {}): ArmMeta {
  return {
    name: "arm2",
    label: "Arm 2",
    ok: true,
    slots: 100,
    elapsed_ms: 42,
    vector_lang: "en",
    chunking: "none",
    error: "",
    warnings: [],
    ...over,
  };
}

describe("retrieval arm presentation", () => {
  it("shows a successful arm warning without marking the arm failed", () => {
    const view = armPresentation(
      arm({ warnings: ["72 content tokens > budget63"] }),
    );

    assert.equal(view.severity, "WARNING");
    assert.match(view.summary, /WARNING/);
    assert.doesNotMatch(view.summary, /ERROR/);
    assert.deepEqual(view.warnings, ["72 content tokens > budget63"]);
    assert.equal(view.title, "72 content tokens > budget63");
  });

  it("distinguishes an arm error from warnings", () => {
    const view = armPresentation(
      arm({ ok: false, error: "index unavailable", warnings: ["cached"] }),
    );

    assert.equal(view.severity, "ERROR");
    assert.match(view.summary, /index unavailable/);
  });

  it("keeps an arm with no warning in the successful state", () => {
    assert.equal(armPresentation(arm()).severity, "OK");
  });
});
