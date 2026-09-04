import { useEffect, useState } from "react";
import { aicAssetUrl } from "../api";
import { apiErrorMessage, browseKeyframes } from "../workspaceApi";
import type { KeyframeBrowserResponse } from "../workspaceTypes";
import { BlockedButton } from "./ConsoleBits";

export interface KeyframeBrowserProps {
  currentVideo: string;
  currentRank: number;
  slotCount: number;
  existing: { videoId: string; frameIdx: number; rank: number }[];
  onImport: (
    videoId: string,
    frameIdx: number,
    destinationRank: number,
  ) => Promise<unknown>;
}

export default function KeyframeBrowser({
  currentVideo,
  currentRank,
  slotCount,
  existing,
  onImport,
}: KeyframeBrowserProps) {
  const [videoQuery, setVideoQuery] = useState(currentVideo);
  const [keyframeN, setKeyframeN] = useState("");
  const [frameIdx, setFrameIdx] = useState("");
  const [ptsFrom, setPtsFrom] = useState("");
  const [ptsTo, setPtsTo] = useState("");
  const [destinationRank, setDestinationRank] = useState(currentRank);
  const [page, setPage] = useState(1);
  const [refreshToken, setRefreshToken] = useState(0);
  const [response, setResponse] = useState<{
    key: string;
    data: KeyframeBrowserResponse | null;
    error: string;
  }>({ key: "", data: null, error: "" });
  const [notice, setNotice] = useState("");
  const requestKey = JSON.stringify([
    videoQuery,
    keyframeN,
    frameIdx,
    ptsFrom,
    ptsTo,
    page,
    refreshToken,
  ]);

  useEffect(() => {
    let cancelled = false;
    browseKeyframes({
      videoQuery: videoQuery.trim(),
      keyframeN: keyframeN ? Number(keyframeN) : null,
      frameIdx: frameIdx ? Number(frameIdx) : null,
      ptsFrom: ptsFrom ? Number(ptsFrom) : null,
      ptsTo: ptsTo ? Number(ptsTo) : null,
      page,
      pageSize: 24,
    })
      .then((data) => {
        if (!cancelled) setResponse({ key: requestKey, data, error: "" });
      })
      .catch((err: unknown) => {
        if (!cancelled)
          setResponse({
            key: requestKey,
            data: null,
            error: apiErrorMessage(err),
          });
      });
    return () => {
      cancelled = true;
    };
  }, [frameIdx, keyframeN, page, ptsFrom, ptsTo, requestKey, videoQuery]);

  const busy = response.key !== requestKey;
  const data = busy ? null : response.data;
  const error = busy ? "" : response.error;

  const pages = Math.max(1, Math.ceil((data?.total ?? 0) / 24));

  return (
    <section className="aic-keyframe-browser">
      <div className="aic-stage-heading">
        <div>
          <div className="aic-card-title">Kho keyframe được phép</div>
          <div className="aic-muted">
            Chỉ identity official từ corpus; không nhận đường dẫn ổ đĩa.
          </div>
        </div>
        {data && (
          <span className="mono aic-muted" title={data.authorized_root}>
            root {data.root_present ? "READY" : "NO IMAGES"} · {data.total}{" "}
            frame
          </span>
        )}
      </div>

      <div className="aic-browser-filters">
        <div className="aic-field">
          <label htmlFor="aic-browser-video">video_id</label>
          <input
            id="aic-browser-video"
            className="aic-input mono"
            value={videoQuery}
            onChange={(event) => {
              setVideoQuery(event.target.value);
              setPage(1);
            }}
            placeholder="L24_V030"
          />
        </div>
        <div className="aic-field">
          <label htmlFor="aic-browser-n">keyframe n</label>
          <input
            id="aic-browser-n"
            className="aic-input mono"
            type="number"
            min={1}
            value={keyframeN}
            onChange={(event) => {
              setKeyframeN(event.target.value);
              setPage(1);
            }}
            placeholder="mọi n"
          />
        </div>
        <div className="aic-field">
          <label htmlFor="aic-browser-frame">frame_idx</label>
          <input
            id="aic-browser-frame"
            className="aic-input mono"
            type="number"
            min={0}
            value={frameIdx}
            onChange={(event) => {
              setFrameIdx(event.target.value);
              setPage(1);
            }}
            placeholder="mọi frame"
          />
        </div>
        <div className="aic-field">
          <label htmlFor="aic-browser-from">Từ giây</label>
          <input
            id="aic-browser-from"
            className="aic-input mono"
            type="number"
            min={0}
            step="any"
            value={ptsFrom}
            onChange={(event) => {
              setPtsFrom(event.target.value);
              setPage(1);
            }}
            placeholder="timestamp ≥"
          />
        </div>
        <div className="aic-field">
          <label htmlFor="aic-browser-to">Đến giây</label>
          <input
            id="aic-browser-to"
            className="aic-input mono"
            type="number"
            min={0}
            step="any"
            value={ptsTo}
            onChange={(event) => {
              setPtsTo(event.target.value);
              setPage(1);
            }}
            placeholder="timestamp ≤"
          />
        </div>
        <div className="aic-field">
          <label htmlFor="aic-browser-destination">Chèn tại rank</label>
          <input
            id="aic-browser-destination"
            className="aic-input mono"
            type="number"
            min={1}
            max={slotCount}
            value={destinationRank}
            onChange={(event) => setDestinationRank(Number(event.target.value))}
          />
        </div>
        <BlockedButton
          small
          blockedReason=""
          onClick={() => setRefreshToken((value) => value + 1)}
        >
          Lọc
        </BlockedButton>
      </div>

      {busy && <div className="aic-muted">đang đọc metadata official…</div>}
      {error && <div className="aic-gate-error">{error}</div>}
      {notice && <div className="aic-muted">{notice}</div>}

      <div className="aic-keyframe-grid">
        {(data?.items ?? []).map((item) => {
          const duplicate = existing.find(
            (candidate) =>
              candidate.videoId === item.video_id &&
              candidate.frameIdx === item.frame_idx,
          );
          return (
            <article
              key={`${item.video_id}:${item.n}`}
              className="aic-keyframe-card"
            >
              {item.keyframe_url ? (
                <img
                  src={aicAssetUrl(item.keyframe_url)}
                  alt={`${item.video_id} n=${item.n}`}
                />
              ) : (
                <div className="aic-keyframe-placeholder">NO LOCAL IMAGE</div>
              )}
              <div className="mono">
                {item.video_id} · n={item.n}
                <br />
                frame {item.frame_idx} · {item.pts_time.toFixed(3)}s
              </div>
              <BlockedButton
                small
                blockedReason={
                  duplicate
                    ? `Already in candidate list — rank ${duplicate.rank}`
                    : !Number.isInteger(destinationRank) ||
                        destinationRank < 1 ||
                        destinationRank > slotCount
                      ? `Rank phải nằm trong 1–${slotCount}`
                      : ""
                }
                onClick={async () => {
                  setNotice("");
                  const result = await onImport(
                    item.video_id,
                    item.frame_idx,
                    destinationRank,
                  );
                  if (result) {
                    setNotice(
                      `Đã thêm ${item.video_id}:${item.frame_idx} tại rank ${destinationRank}.`,
                    );
                  }
                }}
              >
                Thêm candidate
              </BlockedButton>
              {duplicate && (
                <span className="aic-muted">Đã có ở rank {duplicate.rank}</span>
              )}
            </article>
          );
        })}
      </div>

      <div className="aic-browser-pager">
        <BlockedButton
          small
          blockedReason={page <= 1 ? "Đang ở trang đầu" : ""}
          onClick={() => setPage((value) => Math.max(1, value - 1))}
        >
          ← Trước
        </BlockedButton>
        <span className="mono aic-muted">
          trang {page}/{pages}
        </span>
        <BlockedButton
          small
          blockedReason={page >= pages ? "Đang ở trang cuối" : ""}
          onClick={() => setPage((value) => Math.min(pages, value + 1))}
        >
          Sau →
        </BlockedButton>
        <span className="aic-muted">
          Danh sách giữ tối đa {slotCount} slot; import đẩy candidate cuối ra.
        </span>
      </div>
    </section>
  );
}
