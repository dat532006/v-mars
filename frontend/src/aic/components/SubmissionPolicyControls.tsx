import { useState } from "react";

import {
  modeLabel,
  policyWith,
  TOP_N_PRESETS,
  validDepth,
} from "../submissionSelection";
import type { SubmissionMode, SubmissionPolicy } from "../workspaceTypes";

const MODES: SubmissionMode[] = [
  "SELECTED_ONLY",
  "TOP_N",
  "HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL",
];

export default function SubmissionPolicyControls({
  policy,
  disabled = false,
  onChange,
}: {
  policy: SubmissionPolicy;
  disabled?: boolean;
  onChange: (policy: SubmissionPolicy) => void;
}) {
  const [custom, setCustom] = useState(String(policy.depth));
  const customDepth = Number(custom);
  const preset = TOP_N_PRESETS.includes(
    policy.depth as (typeof TOP_N_PRESETS)[number],
  );

  return (
    <div className="aic-submission-policy-controls">
      <div className="aic-submission-mode" role="radiogroup" aria-label="Submission mode">
        {MODES.map((mode) => (
          <label key={mode} className="aic-policy-choice aic-policy-choice-compact">
            <input
              type="radio"
              name="submission-mode"
              checked={policy.mode === mode}
              disabled={disabled}
              onChange={() => onChange(policyWith(policy, { mode }))}
            />
            <span>{modeLabel(mode)}</span>
          </label>
        ))}
      </div>
      {policy.mode !== "SELECTED_ONLY" && (
        <div className="aic-action-row">
          <span className="aic-kicker">Depth</span>
          <div className="aic-seg" aria-label="Top-N presets">
            {TOP_N_PRESETS.map((depth) => (
              <button
                key={depth}
                type="button"
                aria-pressed={policy.depth === depth}
                disabled={disabled}
                onClick={() => {
                  setCustom(String(depth));
                  onChange(policyWith(policy, { depth }));
                }}
              >
                {depth}
              </button>
            ))}
          </div>
          <label className="aic-field aic-custom-depth">
            <span>Custom N</span>
            <input
              className="aic-input mono"
              type="number"
              min={1}
              max={100}
              value={custom}
              aria-invalid={!validDepth(customDepth)}
              disabled={disabled}
              onChange={(event) => setCustom(event.target.value)}
              onBlur={() => {
                if (validDepth(customDepth) && (!preset || customDepth !== policy.depth))
                  onChange(policyWith(policy, { depth: customDepth }));
              }}
              onKeyDown={(event) => {
                if (event.key === "Enter" && validDepth(customDepth))
                  onChange(policyWith(policy, { depth: customDepth }));
              }}
            />
          </label>
          {!validDepth(customDepth) && (
            <span className="aic-gate-error">N phải là số nguyên 1..100</span>
          )}
        </div>
      )}
      {policy.mode !== "SELECTED_ONLY" && (
        <label className="aic-action-row">
          <input
            type="checkbox"
            checked={policy.fill_with_machine_fallback}
            disabled={disabled}
            onChange={(event) =>
              onChange(
                policyWith(policy, {
                  fill_with_machine_fallback: event.target.checked,
                }),
              )
            }
          />
          Fill with untouched machine fallback
        </label>
      )}
    </div>
  );
}
