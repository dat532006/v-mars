export interface WorkspaceSearchAdvanced {
  arms?: string[];
  k?: number;
  top?: number;
  allowNmt?: boolean;
  trakePriorWeight?: number;
  trakeFusion?: "additive" | "rrf";
  maxSlotsPerVideo?: number | null;
}

export interface WorkspaceSearchOptions {
  experimentalSearchV2?: boolean;
  advanced?: WorkspaceSearchAdvanced;
  /** Normal operator flow; API-only callers may explicitly leave it false. */
  autoLock?: boolean;
}

/** Wire payload for the one workspace search endpoint. */
export function workspaceSearchPayload(options?: WorkspaceSearchOptions) {
  const advanced = options?.advanced;
  return {
    advanced: advanced !== undefined,
    experimental_search_v2: options?.experimentalSearchV2 ?? false,
    auto_lock: options?.autoLock ?? true,
    ...(advanced
      ? {
          arms: advanced.arms ?? [],
          k: advanced.k ?? null,
          top: advanced.top ?? null,
          allow_nmt: advanced.allowNmt ?? false,
          trake_prior_weight: advanced.trakePriorWeight ?? 0,
          trake_fusion: advanced.trakeFusion ?? "additive",
          max_slots_per_video: advanced.maxSlotsPerVideo ?? null,
        }
      : {}),
  };
}
