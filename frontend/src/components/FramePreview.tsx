import { useEffect, useCallback } from 'react';
import { FiX } from 'react-icons/fi';
import type { SearchResult } from '../types';
import { getImageUrl } from '../utils/api';
import ImageWithFallback from './ImageWithFallback';

interface FramePreviewProps {
  result: SearchResult;
  onClose: () => void;
}

export default function FramePreview({ result, onClose }: FramePreviewProps) {
  const frameSrc = getImageUrl(result.frame_url ?? result.thumbnail_url);

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    },
    [onClose]
  );

  useEffect(() => {
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  return (
    <div
      className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center
                 backdrop-blur-sm animate-fade-in"
      onClick={onClose}
    >
      <div
        className="bg-slate-900 rounded-xl p-5 max-w-lg w-full mx-4 relative
                   border border-slate-700 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Close button */}
        <button
          onClick={onClose}
          className="absolute top-3 right-3 text-slate-400 hover:text-white
                     transition-colors p-1 rounded-lg hover:bg-slate-800"
        >
          <FiX size={22} />
        </button>

        {/* Frame image */}
        <ImageWithFallback
          key={frameSrc}
          src={frameSrc}
          alt={result.frame_id}
          className="w-full max-h-[336px] object-contain rounded-lg bg-slate-800"
        />

        {/* Frame metadata */}
        <div className="mt-4 grid grid-cols-2 gap-2 text-sm">
          <div className="bg-slate-800 rounded-lg px-3 py-2">
            <span className="text-slate-500 text-xs">Frame</span>
            <p className="text-slate-200 font-mono truncate">{result.frame_id}</p>
          </div>
          <div className="bg-slate-800 rounded-lg px-3 py-2">
            <span className="text-slate-500 text-xs">Video</span>
            <p className="text-slate-200 font-mono truncate">{result.video_id}</p>
          </div>
          <div className="bg-slate-800 rounded-lg px-3 py-2">
            <span className="text-slate-500 text-xs">Timestamp</span>
            <p className="text-slate-200 font-mono">{result.timestamp.toFixed(1)}s</p>
          </div>
          <div className="bg-slate-800 rounded-lg px-3 py-2">
            <span className="text-slate-500 text-xs">Score</span>
            <p className="text-slate-200 font-mono">{result.score.toFixed(4)}</p>
          </div>
        </div>

        {/* Keyboard hint */}
        <p className="text-xs text-slate-600 text-center mt-3">
          Nhấn <kbd className="bg-slate-800 px-1.5 py-0.5 rounded text-slate-400">Esc</kbd> để đóng
        </p>
      </div>
    </div>
  );
}
