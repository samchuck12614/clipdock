import React, { useMemo, useRef, useState } from 'react';
import {
  CheckCircle2,
  Download,
  Folder,
  FolderOpen,
  HardDrive,
  Link2,
  PlayCircle,
  RefreshCw,
  Search,
  Trash2,
  Video,
  X,
} from 'lucide-react';
import { formatSize } from '../data/mockCatalog';
import type { AccentPreset, HistoryItem } from '../types/clipdock';
import { ACCENT_THEMES } from '../utils/accentStyles';

interface HistoryScreenProps {
  accentPreset: AccentPreset;
  items: HistoryItem[];
  freeDiskGB: number;
  downloadPath: string;
  searchInputRef?: React.RefObject<HTMLInputElement | null>;
  onOpenFile: (item: HistoryItem) => void;
  onShowInFolder: (item: HistoryItem) => void;
  onRedownload: (item: HistoryItem) => void;
  onDeleteItem: (id: string) => void;
  onClearHistory: () => void;
  onExportCsv: () => void;
  onGoToDownload: () => void;
}

type FilterTab = 'all' | 'video' | 'audio' | 'recent';
type SortOption = 'newest' | 'oldest' | 'size' | 'name';

export const HistoryScreen: React.FC<HistoryScreenProps> = ({
  accentPreset,
  items,
  freeDiskGB,
  downloadPath,
  searchInputRef,
  onOpenFile,
  onShowInFolder,
  onRedownload,
  onDeleteItem,
  onClearHistory,
  onExportCsv,
  onGoToDownload,
}) => {
  const accent = ACCENT_THEMES[accentPreset];
  const localSearchRef = useRef<HTMLInputElement>(null);
  const inputRef = searchInputRef || localSearchRef;

  const [query, setQuery] = useState('');
  const [filterTab, setFilterTab] = useState<FilterTab>('all');
  const [sortOption, setSortOption] = useState<SortOption>('newest');
  const [confirmClear, setConfirmClear] = useState(false);

  const totalSizeMB = useMemo(() => items.reduce((s, i) => s + i.sizeMB, 0), [items]);
  const videoCount = useMemo(() => items.filter((i) => i.mediaType === 'video').length, [items]);
  const audioCount = useMemo(() => items.filter((i) => i.mediaType === 'audio').length, [items]);
  const recentCount = useMemo(() => items.filter((i) => i.isThisWeek).length, [items]);

  const filteredItems = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = items.filter((item) => {
      if (filterTab === 'video' && item.mediaType !== 'video') return false;
      if (filterTab === 'audio' && item.mediaType !== 'audio') return false;
      if (filterTab === 'recent' && !item.isThisWeek) return false;
      if (q) {
        const hay = `${item.title} ${item.platform} ${item.format} ${item.resolution}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    return list.sort((a, b) => {
      if (sortOption === 'oldest') return a.timestampMs - b.timestampMs;
      if (sortOption === 'size') return b.sizeMB - a.sizeMB;
      if (sortOption === 'name') return a.title.localeCompare(b.title);
      return b.timestampMs - a.timestampMs;
    });
  }, [items, query, filterTab, sortOption]);

  const resetFilters = () => {
    setQuery('');
    setFilterTab('all');
  };

  return (
    <div className="w-full max-w-6xl mx-auto flex flex-col gap-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex flex-col gap-1">
          <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-[#dae2fd]">
            Download History
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Browse saved media files, reveal local folders, or re-queue downloads.
          </p>
        </div>

        <div className="flex items-center gap-2 self-start sm:self-auto">
          <button
            type="button"
            onClick={onExportCsv}
            disabled={items.length === 0}
            className="px-3.5 py-2 rounded-xl bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 hover:bg-slate-50 dark:hover:bg-[#222a3d] disabled:opacity-40 text-xs font-medium text-slate-700 dark:text-slate-200 flex items-center gap-2 whitespace-nowrap transition-colors"
          >
            <Download className="w-3.5 h-3.5 text-slate-400" />
            <span>Export CSV</span>
          </button>

          {!confirmClear ? (
            <button
              type="button"
              onClick={() => setConfirmClear(true)}
              disabled={items.length === 0}
              className="px-3.5 py-2 rounded-xl bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 hover:bg-rose-50 dark:hover:bg-rose-950/40 hover:text-rose-600 dark:hover:text-rose-400 disabled:opacity-40 text-xs font-medium text-slate-600 dark:text-slate-300 flex items-center gap-2 whitespace-nowrap transition-colors"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Clear History
            </button>
          ) : (
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => {
                  onClearHistory();
                  setConfirmClear(false);
                }}
                className="px-3 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold whitespace-nowrap transition-colors"
              >
                Confirm Clear
              </button>
              <button
                type="button"
                onClick={() => setConfirmClear(false)}
                className="px-3 py-2 rounded-xl bg-slate-100 dark:bg-[#222a3d] text-slate-600 dark:text-slate-300 text-xs font-medium whitespace-nowrap"
              >
                Cancel
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-slate-100 dark:bg-[#222a3d] flex items-center justify-center">
              <Video className={`w-4 h-4 ${accent.text}`} />
            </div>
            <div className="flex flex-col">
              <span className="font-display text-lg font-bold text-slate-900 dark:text-white tabular-nums">
                {items.length}
              </span>
              <span className="text-xs text-slate-500 dark:text-slate-400">Files Saved</span>
            </div>
          </div>
          <span className="font-mono text-xs text-slate-400">Local Index</span>
        </div>

        <div className="rounded-xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-slate-100 dark:bg-[#222a3d] flex items-center justify-center">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
            </div>
            <div className="flex flex-col">
              <span className="font-display text-lg font-bold text-slate-900 dark:text-white tabular-nums">
                {formatSize(totalSizeMB)}
              </span>
              <span className="text-xs text-slate-500 dark:text-slate-400">Archive Volume</span>
            </div>
          </div>
          <span className="font-mono text-xs text-slate-400">Verified</span>
        </div>

        <div className="rounded-xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-slate-100 dark:bg-[#222a3d] flex items-center justify-center">
              <HardDrive className="w-4 h-4 text-amber-500" />
            </div>
            <div className="flex flex-col">
              <span className="font-display text-lg font-bold text-slate-900 dark:text-white tabular-nums">
                {freeDiskGB.toFixed(0)} GB
              </span>
              <span className="text-xs text-slate-500 dark:text-slate-400">Free Disk Space</span>
            </div>
          </div>
          <span className="font-mono text-xs text-slate-400">NVMe C:</span>
        </div>
      </div>

      {/* Search, Sort & Filter Toolbar */}
      <div className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-3.5 flex flex-col gap-3">
        <div className="flex flex-col md:flex-row items-stretch md:items-center gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              ref={inputRef}
              id="searchInput"
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search downloads by title, platform, or format..."
              className="w-full h-10 pl-10 pr-24 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 text-xs text-slate-900 dark:text-slate-100 placeholder:text-slate-400 focus:outline-none focus:border-violet-500"
            />
            <div className="absolute right-2.5 top-1/2 -translate-y-1/2 flex items-center gap-1.5">
              {query && (
                <button
                  type="button"
                  onClick={() => setQuery('')}
                  aria-label="Clear search"
                  className="p-1 text-slate-400 hover:text-slate-700 dark:hover:text-white"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              )}
              <kbd className="hidden sm:inline-flex px-1.5 py-0.5 rounded bg-slate-200/80 dark:bg-[#222a3d] font-mono text-[10px] text-slate-500 dark:text-slate-400">
                Ctrl+F
              </kbd>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <span className="text-xs text-slate-500 dark:text-slate-400">Sort:</span>
            <select
              value={sortOption}
              onChange={(e) => setSortOption(e.target.value as SortOption)}
              className="h-10 px-3 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-800 dark:text-slate-200 focus:outline-none cursor-pointer"
            >
              <option value="newest">Date Added (Newest)</option>
              <option value="oldest">Date Added (Oldest)</option>
              <option value="size">File Size (Largest)</option>
              <option value="name">Title (A to Z)</option>
            </select>
          </div>
        </div>

        {/* Filter Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-1 p-1 rounded-xl bg-slate-100 dark:bg-[#0b1326]">
            {(
              [
                { id: 'all', label: `All (${items.length})` },
                { id: 'video', label: `Videos (${videoCount})` },
                { id: 'audio', label: `Audio (${audioCount})` },
                { id: 'recent', label: `This Week (${recentCount})` },
              ] as { id: FilterTab; label: string }[]
            ).map((tab) => {
              const active = filterTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setFilterTab(tab.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-colors tabular-nums ${
                    active
                      ? 'bg-white dark:bg-[#222a3d] text-slate-900 dark:text-white shadow-xs font-semibold'
                      : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                  }`}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>

          <span className="text-xs text-slate-500 dark:text-slate-400 tabular-nums">
            Showing <strong className="text-slate-800 dark:text-slate-200">{filteredItems.length}</strong> of{' '}
            {items.length} items
          </span>
        </div>
      </div>

      {/* History List or Empty State */}
      {filteredItems.length === 0 ? (
        <div
          id="emptyStateContainer"
          className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-12 flex flex-col items-center text-center gap-3"
        >
          <div className="w-14 h-14 rounded-2xl bg-slate-100 dark:bg-[#222a3d] flex items-center justify-center text-slate-400">
            <Download className="w-6 h-6" />
          </div>
          <h2 className="font-display text-lg font-semibold text-slate-900 dark:text-white">
            No Downloads Found
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md">
            Your downloaded videos and audio tracks appear here once saved to disk.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-2 pt-2">
            <a
              href="#download"
              onClick={(e) => {
                e.preventDefault();
                onGoToDownload();
              }}
              className={`px-5 py-2.5 rounded-xl text-xs font-semibold flex items-center gap-2 ${accent.gradientBg}`}
            >
              <Link2 className="w-4 h-4" />
              Paste a Link to Download
            </a>
            {(query || filterTab !== 'all') && (
              <button
                type="button"
                onClick={resetFilters}
                className="px-4 py-2.5 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-xs font-medium text-slate-700 dark:text-slate-200"
              >
                Reset Filters
              </button>
            )}
          </div>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {filteredItems.map((item) => (
            <article
              key={item.id}
              className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-4 hover:border-slate-300 dark:hover:border-slate-700 transition-colors"
            >
              <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div className="flex items-start gap-4 min-w-0 flex-1">
                  <div className="relative w-36 sm:w-44 aspect-video rounded-xl overflow-hidden bg-slate-900 shrink-0">
                    <img
                      src={item.thumbnail}
                      alt={item.title}
                      className="w-full h-full object-cover"
                      referrerPolicy="no-referrer"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-transparent to-transparent" />
                    <span className="absolute top-2 left-2 px-1.5 py-0.5 rounded bg-black/70 font-mono text-[10px] font-semibold text-white">
                      {item.mediaType === 'audio' ? 'AUDIO' : item.format}
                    </span>
                    <span className="absolute bottom-2 right-2 px-1.5 py-0.5 rounded bg-black/75 font-mono text-[11px] text-white tabular-nums">
                      {item.duration}
                    </span>
                  </div>

                  <div className="flex flex-col justify-between gap-1.5 min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                      <span className="font-semibold text-slate-800 dark:text-slate-200">
                        {item.platform}
                      </span>
                      <span aria-hidden="true">·</span>
                      <span className="text-emerald-600 dark:text-emerald-400 font-medium">
                        Downloaded {item.downloadedAt}
                      </span>
                    </div>

                    <h2
                      title={item.title}
                      className="font-display text-base font-semibold text-slate-900 dark:text-white truncate"
                    >
                      {item.title}
                    </h2>

                    <div className="flex flex-wrap items-center gap-2 text-xs font-mono text-slate-500 dark:text-slate-400 tabular-nums">
                      <span className={`font-semibold ${accent.text}`}>{item.format}</span>
                      <span aria-hidden="true">·</span>
                      <span>{item.resolution}</span>
                      {item.fps && (
                        <>
                          <span aria-hidden="true">·</span>
                          <span>{item.fps}</span>
                        </>
                      )}
                      <span aria-hidden="true">·</span>
                      <span className="text-slate-700 dark:text-slate-300 font-medium">
                        {formatSize(item.sizeMB)}
                      </span>
                      <span aria-hidden="true">·</span>
                      <span>{item.codec}</span>
                    </div>

                    <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400 truncate">
                      <Folder className="w-3.5 h-3.5 shrink-0" />
                      <span className="truncate select-all">{item.filePath}</span>
                    </div>
                  </div>
                </div>

                {/* Desktop Row Actions */}
                <div className="flex items-center justify-end gap-1.5 shrink-0">
                  <button
                    type="button"
                    onClick={() => onOpenFile(item)}
                    className={`h-9 px-3.5 rounded-xl text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap ${accent.gradientBg}`}
                  >
                    <PlayCircle className="w-4 h-4" />
                    Open File
                  </button>
                  <button
                    type="button"
                    onClick={() => onShowInFolder(item)}
                    title="Open containing folder"
                    aria-label="Open containing folder"
                    className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-600 dark:text-slate-300 flex items-center justify-center transition-colors"
                  >
                    <FolderOpen className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onRedownload(item)}
                    title="Re-download to queue"
                    aria-label="Re-download to queue"
                    className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-600 dark:text-slate-300 flex items-center justify-center transition-colors"
                  >
                    <RefreshCw className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onDeleteItem(item.id)}
                    title="Remove from history"
                    aria-label="Remove from history"
                    className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-rose-100 dark:hover:bg-rose-950/60 hover:text-rose-600 text-slate-500 flex items-center justify-center transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {/* Default Output Folder Note */}
      <div className="rounded-xl bg-slate-50 dark:bg-[#131b2e]/60 border border-slate-200/80 dark:border-slate-800/80 px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
        <span>
          ClipDock indexes saved files locally without moving or modifying media on disk.
        </span>
        <span className="font-mono text-[11px] text-slate-600 dark:text-slate-300 truncate">
          Default folder: {downloadPath}
        </span>
      </div>
    </div>
  );
};
