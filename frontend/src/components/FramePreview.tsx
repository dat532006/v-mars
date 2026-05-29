import { useEffect, useCallback, useRef } from 'react';
import { FiX } from 'react-icons/fi';
import type { SearchResult } from '../types';
import { getImageUrl } from '../utils/api';
import ImageWithFallback from './ImageWithFallback';
import OcrEvidencePanel from './OcrEvidencePanel';

interface FramePreviewProps {
  result: SearchResult;
  warnings?: string[];
  onClose: () => void;
}

export default function FramePreview({ result, warnings, onClose }: FramePreviewProps) {
  const frameSrc = getImageUrl(result.frame_url ?? result.thumbnail_url);
  const dialogRef = useRef<HTMLDivElement>(null);

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    },
    [onClose]
  );

  useEffect(() => {
    document.addEventListener('keydown', handleKeyDown);
    // Tự động focus vào hộp thoại khi mount để phím tắt hoạt động ngay lập tức
    dialogRef.current?.focus();
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 text-left"
      style={{ background: 'rgba(0, 0, 0, 0.5)', backdropFilter: 'blur(8px)' }}
      onClick={onClose}
      role="presentation"
    >
      <div
        ref={dialogRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
        className="p-6 max-w-xl w-full relative focus:outline-none transition-all duration-300 text-left max-h-[90vh] overflow-y-auto"
        style={{
          background: 'var(--color-surface)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--rounded-lg)',
          boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.5)',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header Modal */}
        <div
          className="flex items-center justify-between mb-4 pb-3"
          style={{ borderBottom: '1px solid var(--border-subtle)' }}
        >
          <h3
            id="modal-title"
            className="text-base font-bold flex items-center gap-2"
            style={{ color: 'var(--color-primary)' }}
          >
            <span
              className="w-2.5 h-2.5 rounded-full animate-ping"
              style={{ background: 'var(--color-tertiary)' }}
            ></span>
            Chi tiết Khung hình #{result.rank}
          </h3>
          <button
            onClick={onClose}
            aria-label="Đóng hộp thoại"
            className="p-1.5 transition-colors cursor-pointer
                       focus-visible:ring-2 focus-visible:outline-none"
            style={{
              color: 'var(--color-secondary)',
              borderRadius: 'var(--rounded-md)',
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.color = 'var(--color-primary)';
              (e.currentTarget as HTMLElement).style.background = 'var(--color-neutral)';
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.color = 'var(--color-secondary)';
              (e.currentTarget as HTMLElement).style.background = 'transparent';
            }}
          >
            <FiX size={20} />
          </button>
        </div>

        {/* Frame image */}
        <div
          className="relative overflow-hidden flex items-center justify-center p-1"
          style={{
            background: 'var(--color-neutral)',
            border: '1px solid var(--border-subtle)',
            borderRadius: 'var(--rounded-md)',
          }}
        >
          <ImageWithFallback
            key={frameSrc}
            src={frameSrc}
            alt={`Khung hình phóng to số ${result.frame_id}`}
            className="w-full max-h-[380px] object-contain"
            style={{ borderRadius: 'var(--rounded-md)' }}
          />
        </div>

        {/* Frame metadata grid */}
        <div className="mt-5 space-y-3">
          <div className="grid grid-cols-2 gap-3 text-sm">
            {[
              { label: 'Mã Frame', value: result.frame_id, isAccent: false },
              { label: 'Mã Video', value: result.video_id, isAccent: false },
              { label: 'Thời điểm', value: `${result.timestamp.toFixed(2)}s`, isAccent: true },
              { label: 'Độ tương đồng', value: result.score.toFixed(5), isAccent: true },
            ].map((item) => (
              <div
                key={item.label}
                className="p-3"
                style={{
                  background: 'var(--color-neutral)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: 'var(--rounded-md)',
                }}
              >
                <span
                  className="text-[10px] font-semibold uppercase tracking-wider font-label block text-left"
                  style={{ color: 'var(--text-muted)', letterSpacing: '0.06em' }}
                >
                  {item.label}
                </span>
                <p
                  className={`font-label text-xs truncate mt-0.5 text-left ${item.isAccent ? 'text-sm font-bold' : ''}`}
                  title={typeof item.value === 'string' ? item.value : undefined}
                  style={{ color: item.isAccent ? 'var(--color-tertiary)' : 'var(--color-primary)' }}
                >
                  {item.value}
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* OCR Evidence Panel (W2 Scope) */}
        <OcrEvidencePanel ocrMatches={result.evidence?.ocr_matches} warnings={warnings} />

        {/* Keyboard hint */}
        <p className="text-[10px] text-center mt-4" style={{ color: 'var(--text-muted)' }}>
          Nhấn{' '}
          <kbd
            className="px-1.5 py-0.5 font-label"
            style={{
              background: 'var(--color-neutral)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--rounded-sm)',
              color: 'var(--color-secondary)',
            }}
          >
            Esc
          </kbd>{' '}
          hoặc click ngoài vùng để đóng hộp thoại
        </p>
      </div>
    </div>
  );
}
