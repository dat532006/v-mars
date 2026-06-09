/* eslint-disable react-hooks/set-state-in-effect */
import React, { useRef, useState, useEffect, useCallback } from "react";
import ReactPlayer from "react-player";
import type { ResolvedVideoSource } from "../types";
import { clamp, formatTime, toPlayerTime, toAbsoluteTime } from "../utils/time";

interface VideoPreviewProps {
  source: ResolvedVideoSource | null;
  targetTimestamp: number | null;
  loading: boolean;
  error?: string | null;
  onTimestampChange?: (absoluteTime: number) => void;
}

export const VideoPreview: React.FC<VideoPreviewProps> = ({
  source,
  targetTimestamp,
  loading,
  error,
  onTimestampChange,
}) => {
  const playerRef = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(false);
  const [duration, setDuration] = useState(0);
  const [playerTime, setPlayerTime] = useState(0);
  const [playerError, setPlayerError] = useState(false);
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    setPlayerError(false);
    setPlaying(false);
    setDuration(0);
    setPlayerTime(0);
    setIsReady(false);
  }, [source?.video_url]);

  const safeSeek = useCallback(
    (time: number) => {
      if (!playerRef.current || !duration || Number.isNaN(time)) return;
      const clampedTime = clamp(time, 0, duration);
      playerRef.current.currentTime = clampedTime;
      setPlayerTime(clampedTime);
    },
    [duration],
  );

  useEffect(() => {
    if (isReady && source && targetTimestamp !== null) {
      const targetPTime = toPlayerTime(
        targetTimestamp,
        source.start,
        duration || Infinity,
      );
      safeSeek(targetPTime);
    }
  }, [isReady, source, targetTimestamp, duration, safeSeek]);

  if (loading) {
    return (
      <div className="animate-pulse bg-gray-800 h-64 flex items-center justify-center rounded text-gray-400">
        Loading video...
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-900/50 text-red-400 p-4 rounded">{error}</div>
    );
  }

  if (!source) {
    return (
      <div className="bg-gray-800 h-64 flex items-center justify-center rounded text-gray-500">
        Video preview chua san sang
      </div>
    );
  }

  if (playerError) {
    return (
      <div className="bg-gray-800 h-64 flex flex-col items-center justify-center rounded">
        <span className="text-red-400 mb-2">Video khong kha dung</span>
        <button
          type="button"
          onClick={() => setPlayerError(false)}
          className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm text-white"
        >
          Retry
        </button>
      </div>
    );
  }

  const handleTimeUpdate = (e: React.SyntheticEvent<HTMLVideoElement>) => {
    const currentTime = e.currentTarget.currentTime;
    setPlayerTime(currentTime);
    if (onTimestampChange && source) {
      onTimestampChange(toAbsoluteTime(currentTime, source.start));
    }
  };

  const handleDurationChange = (e: React.SyntheticEvent<HTMLVideoElement>) => {
    setDuration(e.currentTarget.duration);
  };

  const handleScrub = (e: React.ChangeEvent<HTMLInputElement>) => {
    const nextTime = parseFloat(e.target.value);
    safeSeek(nextTime);
    if (onTimestampChange && source) {
      onTimestampChange(toAbsoluteTime(nextTime, source.start));
    }
  };

  const handleSkip = (seconds: number) => {
    if (!duration) return;
    const nextTime = clamp(playerTime + seconds, 0, duration);
    safeSeek(nextTime);
    if (onTimestampChange && source) {
      onTimestampChange(toAbsoluteTime(nextTime, source.start));
    }
  };

  return (
    <div className="flex flex-col gap-2 p-2 bg-gray-900 rounded border border-gray-800">
      <div className="relative aspect-video bg-black rounded overflow-hidden">
        <ReactPlayer
          ref={playerRef}
          src={source.video_url}
          playing={playing}
          controls={false}
          width="100%"
          height="100%"
          onReady={() => setIsReady(true)}
          onDurationChange={handleDurationChange}
          onTimeUpdate={handleTimeUpdate}
          onEnded={() => setPlaying(false)}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onError={() => setPlayerError(true)}
        />
      </div>

      <div className="flex flex-col gap-2 mt-2">
        <input
          type="range"
          min={0}
          max={duration || 100}
          step="0.1"
          value={playerTime}
          onChange={handleScrub}
          aria-label="Video timeline"
          aria-valuetext={formatTime(toAbsoluteTime(playerTime, source.start))}
          className="w-full h-1 bg-gray-700 rounded appearance-none cursor-pointer"
        />

        <div className="flex items-center justify-between">
          <div className="flex gap-2">
            <button
              type="button"
              aria-label="Skip backward 10s"
              onClick={() => handleSkip(-10)}
              className="px-2 py-1 text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 rounded"
            >
              -10s
            </button>
            <button
              type="button"
              aria-label="Skip backward 5s"
              onClick={() => handleSkip(-5)}
              className="px-2 py-1 text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 rounded"
            >
              -5s
            </button>
            <button
              type="button"
              aria-label={playing ? "Pause" : "Play"}
              onClick={() => setPlaying(!playing)}
              className="px-4 py-1 text-xs font-bold bg-blue-600 hover:bg-blue-500 text-white rounded transition-colors"
            >
              {playing ? "Pause" : "Play"}
            </button>
            <button
              type="button"
              aria-label="Skip forward 5s"
              onClick={() => handleSkip(5)}
              className="px-2 py-1 text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 rounded"
            >
              +5s
            </button>
            <button
              type="button"
              aria-label="Skip forward 10s"
              onClick={() => handleSkip(10)}
              className="px-2 py-1 text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 rounded"
            >
              +10s
            </button>
          </div>
          <div className="text-sm font-mono text-gray-400">
            {formatTime(toAbsoluteTime(playerTime, source.start))}
          </div>
        </div>
      </div>
    </div>
  );
};
