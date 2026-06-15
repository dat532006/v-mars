/* eslint-disable react-hooks/set-state-in-effect */
import { useState, useEffect } from "react";
import { FiSave } from "react-icons/fi";

interface ScoreLogItem {
  public_score: string;
  private_score: string;
  config_version: string;
  index_version: string;
  notes: string;
  created_at: string;
}

const SCORE_LOG_KEY = "v-mars-score-log";

interface ScoreLogPanelProps {
  configVersion: string;
  indexVersion: string;
}

export default function ScoreLogPanel({
  configVersion,
  indexVersion,
}: ScoreLogPanelProps) {
  const [showScoreLog, setShowScoreLog] = useState(false);
  const [scoreLog, setScoreLog] = useState<ScoreLogItem[]>(() => {
    try {
      return JSON.parse(localStorage.getItem(SCORE_LOG_KEY) ?? "[]");
    } catch {
      return [];
    }
  });

  const [scoreForm, setScoreForm] = useState({
    public_score: "",
    private_score: "",
    config_version: configVersion,
    index_version: indexVersion,
    notes: "",
  });

  useEffect(() => {
    setScoreForm((prev) => {
      const isConfigUnknown =
        prev.config_version === "unknown" || !prev.config_version;
      const isIndexUnknown =
        prev.index_version === "unknown" || !prev.index_version;
      if (!isConfigUnknown && !isIndexUnknown) return prev;

      return {
        ...prev,
        config_version: isConfigUnknown ? configVersion : prev.config_version,
        index_version: isIndexUnknown ? indexVersion : prev.index_version,
      };
    });
  }, [configVersion, indexVersion]);

  const saveScore = () => {
    const item = { ...scoreForm, created_at: new Date().toISOString() };
    const next = [item, ...scoreLog].slice(0, 20);
    setScoreLog(next);
    localStorage.setItem(SCORE_LOG_KEY, JSON.stringify(next));
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setShowScoreLog((value) => !value)}
        className="mt-4 text-[10px] font-semibold uppercase cursor-pointer"
      >
        Score Log ({scoreLog.length})
      </button>
      {showScoreLog && (
        <div className="mt-2 space-y-2">
          <div className="grid grid-cols-2 gap-2">
            <input
              placeholder="Public score"
              value={scoreForm.public_score}
              onChange={(event) =>
                setScoreForm({ ...scoreForm, public_score: event.target.value })
              }
              className="px-2 py-1 text-xs"
            />
            <input
              placeholder="Private score"
              value={scoreForm.private_score}
              onChange={(event) =>
                setScoreForm({
                  ...scoreForm,
                  private_score: event.target.value,
                })
              }
              className="px-2 py-1 text-xs"
            />
          </div>
          <textarea
            placeholder="Notes"
            value={scoreForm.notes}
            onChange={(event) =>
              setScoreForm({ ...scoreForm, notes: event.target.value })
            }
            className="w-full px-2 py-1 text-xs"
          />
          <button
            type="button"
            onClick={saveScore}
            className="flex items-center gap-2 px-3 py-2 text-xs cursor-pointer"
          >
            <FiSave size={13} />
            Lưu score
          </button>
          {scoreLog.map((item) => (
            <div key={item.created_at} className="text-[10px]">
              {item.public_score || "-"} / {item.private_score || "-"} |{" "}
              {item.notes} | {item.config_version}
            </div>
          ))}
        </div>
      )}
    </>
  );
}
