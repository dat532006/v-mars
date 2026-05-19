import { useState, useRef, useEffect } from 'react';
import type { FormEvent } from 'react';
import { FiSearch, FiLoader } from 'react-icons/fi';

interface SearchBoxProps {
  onSearch: (query: string) => void;
  loading: boolean;
}

export default function SearchBox({ onSearch, loading }: SearchBoxProps) {
  const [query, setQuery] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (query.trim()) onSearch(query.trim());
  };

  return (
    <form onSubmit={handleSubmit} className="flex gap-3 w-full max-w-3xl mx-auto">
      <input
        ref={inputRef}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Nhập truy vấn tìm kiếm..."
        className="flex-1 px-4 py-3 rounded-lg bg-slate-800 border border-slate-600
                   text-white placeholder-slate-400 focus:outline-none focus:ring-2
                   focus:ring-blue-500 focus:border-transparent transition-all"
      />
      <button
        type="submit"
        disabled={loading || !query.trim()}
        className="px-6 py-3 rounded-lg bg-gradient-to-r from-blue-600 to-purple-600
                   text-white font-medium hover:from-blue-500 hover:to-purple-500
                   disabled:opacity-50 disabled:cursor-not-allowed
                   flex items-center gap-2 transition-all"
      >
        {loading ? (
          <FiLoader className="animate-spin" size={18} />
        ) : (
          <>
            <FiSearch size={18} />
            Tìm kiếm
          </>
        )}
      </button>
    </form>
  );
}
