/* eslint-disable react-hooks/set-state-in-effect */
import { useState, useEffect } from "react";
import { FiSave } from "react-icons/fi";
import type {
  QueryItem,
  SearchResult,
  QueryBatch,
  SelectedAnswer,
} from "../types";

interface SaveSelectionControlsProps {
  activeQuery: QueryItem | null;
  selectedFrame?: SearchResult | null;
  displayBatch: QueryBatch;
  saveSelection: (
    queryId: string,
    batchId: string,
    answerData: SelectedAnswer,
    confidence?: number,
    notes?: string,
  ) => Promise<void>;
}

export default function SaveSelectionControls({
  activeQuery,
  selectedFrame,
  displayBatch,
  saveSelection,
}: SaveSelectionControlsProps) {
  const [answerText, setAnswerText] = useState("");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");

  useEffect(() => {
    if (selectedFrame) {
      setStartTime(Math.max(0, selectedFrame.timestamp - 5).toFixed(2));
      setEndTime((selectedFrame.timestamp + 5).toFixed(2));
    }
  }, [selectedFrame]);

  const handleSaveSelection = () => {
    if (!selectedFrame || !activeQuery) return;

    let answerData: SelectedAnswer = { type: activeQuery.query_type };

    if (activeQuery.query_type === "kis") {
      answerData = {
        ...answerData,
        video_id: selectedFrame.video_id,
        frame_id: selectedFrame.frame_id,
        timestamp: selectedFrame.timestamp,
      };
    } else if (activeQuery.query_type === "qa") {
      answerData = {
        ...answerData,
        answer_text: answerText,
        evidence_frame_id: selectedFrame.frame_id,
      };
    } else if (activeQuery.query_type === "temporal") {
      answerData = {
        ...answerData,
        video_id: selectedFrame.video_id,
        start_time: parseFloat(startTime),
        end_time: parseFloat(endTime),
      };
    } else {
      answerData = {
        ...answerData,
        video_id: selectedFrame.video_id,
        frame_id: selectedFrame.frame_id,
        timestamp: selectedFrame.timestamp,
        evidence_frame_id: selectedFrame.frame_id,
      };
    }

    saveSelection(
      activeQuery.query_id,
      displayBatch.batch_id,
      answerData,
      selectedFrame.score,
      "Saved from UI W4",
    );
  };

  if (!activeQuery) return null;

  return (
    <div className="mt-4 space-y-2">
      {activeQuery.query_type === "qa" && (
        <input
          placeholder="Câu trả lời (answer_text)"
          className="w-full px-3 py-2 text-xs"
          style={{
            border: "1px solid var(--border-subtle)",
            borderRadius: "var(--rounded-md)",
          }}
          value={answerText}
          onChange={(e) => setAnswerText(e.target.value)}
        />
      )}
      {activeQuery.query_type === "temporal" && (
        <div className="grid grid-cols-2 gap-2">
          <input
            placeholder="Start Time"
            className="px-3 py-2 text-xs"
            style={{
              border: "1px solid var(--border-subtle)",
              borderRadius: "var(--rounded-md)",
            }}
            value={startTime}
            onChange={(e) => setStartTime(e.target.value)}
          />
          <input
            placeholder="End Time"
            className="px-3 py-2 text-xs"
            style={{
              border: "1px solid var(--border-subtle)",
              borderRadius: "var(--rounded-md)",
            }}
            value={endTime}
            onChange={(e) => setEndTime(e.target.value)}
          />
        </div>
      )}
      <button
        type="button"
        onClick={handleSaveSelection}
        disabled={!selectedFrame}
        className="w-full flex items-center justify-center gap-2 px-3 py-2 text-xs font-semibold cursor-pointer disabled:opacity-40"
        style={{
          border: "1px solid var(--border-subtle)",
          borderRadius: "var(--rounded-md)",
        }}
      >
        <FiSave size={13} />
        Lưu đáp án
      </button>
    </div>
  );
}
