import type { ArmMeta } from "./workspaceTypes";

export type ArmSeverity = "OK" | "WARNING" | "ERROR";

export interface ArmPresentation {
  severity: ArmSeverity;
  summary: string;
  title: string;
  warnings: string[];
}

/** Keep warning observability independent from the arm success/failure bit. */
export function armPresentation(arm: ArmMeta): ArmPresentation {
  const warnings = arm.warnings ?? [];
  const warningTitle = warnings.join("\n");
  if (!arm.ok) {
    return {
      severity: "ERROR",
      summary: `ERROR · ${arm.error.slice(0, 60)}`,
      title: arm.error || warningTitle || `${arm.label} · ${arm.vector_lang}`,
      warnings,
    };
  }
  if (warnings.length > 0) {
    return {
      severity: "WARNING",
      summary: `⚠ WARNING · ${arm.slots} slot · ${arm.elapsed_ms} ms`,
      title: warningTitle,
      warnings,
    };
  }
  return {
    severity: "OK",
    summary: `${arm.slots} slot · ${arm.elapsed_ms} ms`,
    title: `${arm.label} · ${arm.vector_lang}`,
    warnings,
  };
}
