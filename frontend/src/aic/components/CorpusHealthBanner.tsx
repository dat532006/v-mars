import { useEffect, useState } from "react";
import aicApi from "../api";

export default function CorpusHealthBanner() {
  const [health, setHealth] = useState({ ready: false, message: "OFFICIAL_CORPUS=UNKNOWN — đang kiểm tra" });
  useEffect(() => {
    let alive = true;
    const refresh = async () => {
      try {
        const { data } = await aicApi.get("/api/aic/health");
        if (alive) setHealth({ ready: data.OFFICIAL_CORPUS === "READY", message: data.official_corpus?.message ?? "OFFICIAL_CORPUS=UNKNOWN — backend chưa có kiểm tra corpus" });
      } catch {
        if (alive) setHealth({ ready: false, message: "OFFICIAL_CORPUS=UNKNOWN — không đọc được health" });
      }
    };
    void refresh();
    const timer = window.setInterval(() => void refresh(), 15000);
    return () => { alive = false; window.clearInterval(timer); };
  }, []);
  return <div role="status" className={health.ready ? "aic-chip" : "aic-chip aic-chip-blocked"} style={{ whiteSpace: "normal", overflowWrap: "anywhere" }}>
    {health.message}{!health.ready && " · Kiểm tra cấu hình trước Search cả round."}
  </div>;
}
