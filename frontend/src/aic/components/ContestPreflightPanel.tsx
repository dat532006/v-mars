import { useCallback, useEffect, useState } from "react";
import aicApi from "../api";
import {
  preflightPresentation,
  type ContestPreflight,
  type PreflightCheck,
} from "../preflightPresentation";

function CheckChip({ check }: { check: PreflightCheck }) {
  return (
    <span
      className={`aic-preflight-check aic-preflight-${check.status.toLowerCase()}`}
      title={`${check.summary}${check.action ? ` · ${check.action}` : ""}`}
    >
      {check.name} <strong>{check.status}</strong>
    </span>
  );
}

export default function ContestPreflightPanel() {
  const [preflight, setPreflight] = useState<ContestPreflight | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await aicApi.get<ContestPreflight>("/api/aic/preflight");
      setPreflight(data);
    } catch {
      setError("Không đọc được Contest Preflight");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    void aicApi
      .get<ContestPreflight>("/api/aic/preflight")
      .then(({ data }) => {
        if (active) setPreflight(data);
      })
      .catch(() => {
        if (active) setError("Không đọc được Contest Preflight");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const presentation = preflight ? preflightPresentation(preflight) : null;

  return (
    <section className="aic-preflight-panel" aria-label="AIC Contest Preflight">
      <div className="aic-preflight-heading">
        <span className="aic-gate-label">AIC CONTEST PREFLIGHT</span>
        <span
          className={
            presentation?.contestReady
              ? "aic-preflight-verdict aic-preflight-ready"
              : "aic-preflight-verdict aic-preflight-invalid"
          }
        >
          {presentation?.label ?? "ĐANG KIỂM TRA"}
        </span>
        {preflight && (
          <span className="mono aic-preflight-identity">
            {preflight.deployment_id} ·{" "}
            {preflight.deployment_digest.slice(0, 12)}
          </span>
        )}
        <button
          type="button"
          className="aic-btn aic-btn-sm"
          disabled={loading}
          onClick={() => void refresh()}
        >
          {loading ? "Đang kiểm…" : "Recheck"}
        </button>
      </div>
      {error && <span className="aic-gate-error">{error}</span>}
      {preflight && (
        <>
          <div className="aic-preflight-checks">
            {preflight.checks.map((check) => (
              <CheckChip key={check.name} check={check} />
            ))}
          </div>
          <details className="aic-preflight-details">
            <summary>
              Details · configured/effective paths và hướng xử lý
            </summary>
            <div className="aic-preflight-detail-grid">
              {preflight.checks.map((check) => (
                <div key={check.name} className="aic-preflight-detail-row">
                  <strong>{check.name}</strong>
                  <span>{check.summary}</span>
                  {check.resolved && <code>{check.resolved}</code>}
                  {check.action && <span>Action: {check.action}</span>}
                  {check.details != null && (
                    <details className="aic-preflight-diagnostic">
                      <summary>Diagnostic</summary>
                      <pre>{JSON.stringify(check.details, null, 2)}</pre>
                    </details>
                  )}
                </div>
              ))}
            </div>
          </details>
        </>
      )}
    </section>
  );
}
