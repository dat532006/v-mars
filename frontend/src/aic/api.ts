import axios from "axios";
import type {
  AicConfig,
  AicExportResponse,
  AicFilmstrip,
  AicFrameContext,
  AicQueryType,
  AicSearchResponse,
  AicStatus,
} from "./types";

/**
 * The AIC operator API runs as its own process (`backend/aic_app.py`), separate
 * from the generic W1–W4 FastAPI app, so it gets its own base URL. Default port
 * 8010; override with VITE_AIC_API_BASE_URL.
 */
export const AIC_API_BASE_URL =
  import.meta.env.VITE_AIC_API_BASE_URL || "http://localhost:8010";

const aicApi = axios.create({ baseURL: AIC_API_BASE_URL, timeout: 600_000 });

/**
 * Absolute URL for an API-relative asset path (`keyframe_url`).
 *
 * The server returns the path without a host so this file stays the only place
 * the API origin is written down. Empty in, empty out — an empty `keyframe_url`
 * means "no image on disk", and it must not become a request for `/`.
 */
export function aicAssetUrl(path: string): string {
  return path ? `${AIC_API_BASE_URL}${path}` : "";
}

export interface SearchArgs {
  queryVi: string;
  queryEn: string;
  queryId: string;
  queryType: AicQueryType;
  arms: string[];
  k: number;
  top: number;
  allowNmt: boolean;
  /** TRAKE only: one description per event moment, in order. */
  events?: string[];
}

export async function aicSearch(args: SearchArgs): Promise<AicSearchResponse> {
  const { data } = await aicApi.post<AicSearchResponse>("/api/aic/search", {
    query_vi: args.queryVi,
    query_en: args.queryEn,
    query_id: args.queryId,
    query_type: args.queryType,
    arms: args.arms,
    k: args.k,
    top: args.top,
    allow_nmt: args.allowNmt,
    events: args.events ?? [],
  });
  return data;
}

export async function aicFrame(
  videoId: string,
  frameIdx: number,
  neighbors = 4,
): Promise<AicFrameContext> {
  const { data } = await aicApi.get<{ data: AicFrameContext }>(
    `/api/aic/frame/${encodeURIComponent(videoId)}/${frameIdx}`,
    { params: { neighbors } },
  );
  return data.data;
}

/**
 * Real frames decoded around `centerFrame` (A4).
 *
 * Slow by nature — it opens the video and seeks — so the panel asks for it on
 * demand rather than on every focus move. The server answers
 * `{available:false, reason}` instead of erroring when the videos are not on
 * this machine, so this resolves rather than throws in the common case.
 */
export async function aicFilmstrip(
  videoId: string,
  centerFrame: number,
  radius = 2.0,
  stride = 1,
  limit = 25,
): Promise<AicFilmstrip> {
  const { data } = await aicApi.get<{ data: AicFilmstrip }>(
    `/api/aic/filmstrip/${encodeURIComponent(videoId)}`,
    { params: { center: centerFrame, radius, stride, limit } },
  );
  return data.data;
}

export async function aicStatus(): Promise<AicStatus> {
  const { data } = await aicApi.get<{ data: AicStatus }>("/api/aic/status");
  return data.data;
}

/** R5-02: the official-manifest identity the server currently gates on. */
export async function aicConfig(): Promise<AicConfig> {
  const { data } = await aicApi.get<AicConfig>("/api/aic/config");
  return data;
}

export interface ExportAnswer {
  video_id: string;
  frame_id: number;
  /** TRAKE only: the whole event tuple. Omitted means `[frame_id]`. */
  frame_ids?: number[];
  answer_text: string;
  /**
   * A4: this row carries a frame the operator decoded from the source video
   * and looked at, not just a re-ranked keyframe. Threaded into the export's
   * decoded-frames provenance log — the only thing that lets
   * `--allow-decoded-frames` tell a real decode apart from a `--density`
   * guess, since both are a bare integer between two keyframes.
   */
  picked_frame?: boolean;
}

export interface ExportQuery {
  query_id: string;
  type: AicQueryType;
  /** Issued by `/search`; the server checks it against `query_id`/`type`. */
  snapshot_id: string;
  answers: ExportAnswer[];
}

export async function aicExport(
  queries: ExportQuery[],
  manifestPath: string,
  requireComplete: boolean,
  label = "",
  debugExport = false,
): Promise<AicExportResponse> {
  const { data } = await aicApi.post<AicExportResponse>("/api/aic/export", {
    queries,
    manifest_path: manifestPath,
    require_complete: requireComplete,
    debug_export: debugExport,
    label,
  });
  return data;
}

export default aicApi;
