import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  preflightPresentation,
  type ContestPreflight,
  type PreflightCheck,
  type PreflightStatus,
} from "../preflightPresentation.ts";

function check(status: PreflightStatus, required = true): PreflightCheck {
  return {
    name: `check-${status}`,
    status,
    summary: status,
    resolved: "",
    details: {},
    action: "",
    required,
  };
}

function preflight(
  checks: PreflightCheck[],
  contestReady: boolean,
): ContestPreflight {
  return {
    contest_ready: contestReady,
    CONTEST_READY: contestReady,
    deployment_id: "test",
    deployment_digest: "abc",
    checks,
    invalid_count: checks.filter((row) => row.status === "INVALID").length,
    warning_count: checks.filter((row) => row.status === "WARNING").length,
  };
}

describe("contest preflight presentation", () => {
  it("keeps warning-only readiness green", () => {
    const view = preflightPresentation(
      preflight([check("READY"), check("WARNING")], true),
    );
    assert.equal(view.contestReady, true);
    assert.equal(view.warnings.length, 1);
    assert.equal(view.label, "CONTEST READY");
  });

  it("shows a required invalid subsystem as blocking", () => {
    const view = preflightPresentation(
      preflight([check("READY"), check("INVALID")], false),
    );
    assert.equal(view.contestReady, false);
    assert.equal(view.invalid.length, 1);
    assert.equal(view.label, "CONTEST READY = false");
  });

  it("does not invent readiness when the server verdict is false", () => {
    assert.equal(
      preflightPresentation(preflight([check("READY")], false)).contestReady,
      false,
    );
  });
});
