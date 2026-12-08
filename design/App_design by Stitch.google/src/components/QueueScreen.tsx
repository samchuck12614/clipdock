import React from 'react';
import {
  ArrowDown,
  CheckCircle2,
  Clock,
  FolderOpen,
  HardDrive,
  Link2,
  ListX,
  Pause,
  PauseCircle,
  Play,
  PlayCircle,
  SlidersHorizontal,
  Trash2,
  Wifi,
  X,
} from 'lucide-react';
import { formatDuration, formatSize } from '../data/mockCatalog';
import type { AccentPreset, QueueItem } from '../types/clipdock';
import { ACCENT_THEMES } from '../utils/accentStyles';

interface QueueScreenProps {
  accentPreset: AccentPreset;
  items: QueueItem[];
  maxConcurrent: number;
  speedCapEnabled: boolean;
  speedCapMBps: number;
  freeDiskGB: number;
  onPauseItem: (id: string) => void;
  onResumeItem: (id: string) => void;
  onStartNow: (id: string) => void;
  onRemoveItem: (id: string) => void;
  onPauseAll: () => void;
  onResumeAll: () => void;
  onClearCompleted: () => void;
  onOpenFile: (item: QueueItem) => void;
  onShowInFolder: (item: QueueItem) => void;
  onGoToDownload: () => void;
  onGoToSettings: () => void;
}

export const QueueScreen: React.FC<QueueScreenProps> = ({
  accentPreset,
  items,
  maxConcurrent,
  speedCapEnabled,
  speedCapMBps,
  freeDiskGB,
  onPauseItem,
  onResumeItem,
  onStartNow,
  onRemoveItem,
  onPauseAll,
  onResumeAll,
  onClearCompleted,
  onOpenFile,
  onShowInFolder,
  onGoToDownload,
  onGoToSettings,
}) => {
  const accent = ACCENT_THEMES[accentPreset];

  const activeItems = items.filter((i) => i.status === 'downloading');
  const pausedItems = items.filter((i) => i.status === 'paused');
  const queuedItems = items.filter((i) => i.status === 'queued');
  const completedItems = items.filter((i) => i.status === 'completed');
  const totalSpeed = activeItems.reduce((sum, i) => sum + i.speedMBps, 0);

  return (
    <div className="w-full max-w-6xl mx-auto flex flex-col gap-5">
      {/* Header & Queue Controls */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="flex flex-col gap-1">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-[#dae2fd]">
              Download Queue
            </h1>
            <span className="text-xs font-mono tabular-nums text-slate-500 dark:text-slate-400">
              {activeItems.length} active · {queuedItems.length} queued · {completedItems.length}{' '}
              completed ·{' '}
              <strong className="text-slate-900 dark:text-slate-100">
                {totalSpeed.toFixed(1)} MB/s
              </strong>
            </span>
          </div>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Manage active transfers, priority order, and local disk output.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 self-start lg:self-auto">
          <button
            type="button"
            onClick={onPauseAll}
            disabled={activeItems.length === 0 && queuedItems.length === 0}
            className="px-3.5 py-2 rounded-xl bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 hover:bg-slate-50 dark:hover:bg-[#222a3d] disabled:opacity-40 text-xs font-medium text-slate-700 dark:text-slate-200 flex items-center gap-1.5 whitespace-nowrap transition-colors"
          >
            <PauseCircle className="w-4 h-4 text-amber-500" />
            Pause All
          </button>
          <button
            type="button"
            onClick={onResumeAll}
            disabled={pausedItems.length === 0}
            className="px-3.5 py-2 rounded-xl bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 hover:bg-slate-50 dark:hover:bg-[#222a3d] disabled:opacity-40 text-xs font-medium text-slate-700 dark:text-slate-200 flex items-center gap-1.5 whitespace-nowrap transition-colors"
          >
            <PlayCircle className={`w-4 h-4 ${accent.text}`} />
            Resume All
          </button>
          <button
            type="button"
            onClick={onClearCompleted}
            disabled={completedItems.length === 0}
            className="px-3.5 py-2 rounded-xl bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 hover:bg-slate-50 dark:hover:bg-[#222a3d] disabled:opacity-40 text-xs font-medium text-slate-600 dark:text-slate-300 flex items-center gap-1.5 whitespace-nowrap transition-colors"
          >
            <ListX className="w-4 h-4 text-slate-400" />
            Clear Completed
          </button>
        </div>
      </div>

      {/* Queue List or Empty State */}
      {items.length === 0 ? (
        <div className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-12 flex flex-col items-center text-center gap-3">
          <div className="w-14 h-14 rounded-2xl bg-slate-100 dark:bg-[#222a3d] flex items-center justify-center text-slate-400">
            <Link2 className="w-6 h-6" />
          </div>
          <h2 className="font-display text-lg font-semibold text-slate-900 dark:text-white">
            Your download queue is empty
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md">
            Paste a single video link or batch playlist URL to begin downloading directly to your local folder.
          </p>
          <button
            type="button"
            onClick={onGoToDownload}
            className={`mt-2 px-5 py-2.5 rounded-xl text-xs font-semibold flex items-center gap-2 ${accent.gradientBg}`}
          >
            <Link2 className="w-4 h-4" />
            Paste a Link to Download
          </button>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {items.map((item) => {
            const isDownloading = item.status === 'downloading';
            const isPaused = item.status === 'paused';
            const isQueued = item.status === 'queued';
            const isCompleted = item.status === 'completed';

            return (
              <article
                key={item.id}
                className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-4 shadow-xs hover:border-slate-300 dark:hover:border-slate-700 transition-colors"
              >
                <div className="flex flex-col md:flex-row items-start md:items-center gap-4">
                  {/* Thumbnail */}
                  <div className="relative w-full md:w-52 aspect-video rounded-xl overflow-hidden bg-slate-900 shrink-0">
                    <img
                      src={item.thumbnail}
                      alt={item.title}
                      className={`w-full h-full object-cover ${
                        isPaused || isQueued ? 'opacity-75' : ''
                      }`}
                      referrerPolicy="no-referrer"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-transparent to-transparent" />
                    <span className="absolute top-2 left-2 px-1.5 py-0.5 rounded bg-black/70 font-mono text-[11px] font-medium text-white">
                      {item.qualityBadge}
                    </span>
                    <span className="absolute bottom-2 right-2 px-1.5 py-0.5 rounded bg-black/75 font-mono text-[11px] text-white tabular-nums">
                      {item.duration}
                    </span>
                    {isCompleted && (
                      <span className="absolute bottom-2 left-2 px-2 py-0.5 rounded bg-emerald-600/90 text-white font-mono text-[11px] font-semibold flex items-center gap-1">
                        <CheckCircle2 className="w-3 h-3" />
                        Done
                      </span>
                    )}
                  </div>

                  {/* Body */}
                  <div className="flex-1 min-w-0 w-full flex flex-col gap-2">
                    <div className="flex flex-col gap-1">
                      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                        <span className="font-semibold text-slate-800 dark:text-slate-200">
                          {item.platform}
                        </span>
                        <span aria-hidden="true">·</span>
                        <span>{item.formatLabel}</span>
                        <span aria-hidden="true">·</span>
                        <span className="font-mono">{item.codecLabel}</span>
                        <span aria-hidden="true">·</span>
                        {isDownloading && (
                          <span className={`font-medium flex items-center gap-1 ${accent.text}`}>
                            <ArrowDown className="w-3.5 h-3.5" />
                            Downloading
                          </span>
                        )}
                        {isPaused && (
                          <span className="font-medium text-amber-600 dark:text-amber-400 flex items-center gap-1">
                            <PauseCircle className="w-3.5 h-3.5" />
                            Paused
                          </span>
                        )}
                        {isQueued && (
                          <span className="font-medium text-slate-500 dark:text-slate-400 flex items-center gap-1">
                            <Clock className="w-3.5 h-3.5" />
                            Waiting in queue
                          </span>
                        )}
                        {isCompleted && (
                          <span className="font-medium text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            Completed {item.completedAt}
                          </span>
                        )}
                      </div>

                      <h2
                        title={item.title}
                        className="font-display text-base font-semibold text-slate-900 dark:text-white truncate"
                      >
                        {item.title}
                      </h2>
                    </div>

                    {/* Progress Bar */}
                    <div className="flex flex-col gap-1.5 pt-0.5">
                      <div className="w-full h-2 rounded-full bg-slate-100 dark:bg-[#060e20] overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all duration-300 ${
                            isCompleted
                              ? 'bg-emerald-500'
                              : isPaused
                              ? 'bg-amber-500'
                              : isQueued
                              ? 'bg-slate-400/40'
                              : accent.progressFill
                          }`}
                          style={{ width: `${item.progress}%` }}
                        />
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-xs tabular-nums text-slate-500 dark:text-slate-400">
                        <div className="flex items-center gap-3">
                          <span
                            className={`font-semibold ${
                              isCompleted
                                ? 'text-emerald-600 dark:text-emerald-400'
                                : isPaused
                                ? 'text-amber-600 dark:text-amber-400'
                                : accent.text
                            }`}
                          >
                            {Math.round(item.progress)}%
                          </span>
                          <span>
                            {formatSize(item.downloadedMB)} / {formatSize(item.totalMB)}
                          </span>
                          {isDownloading && (
                            <span className="text-slate-700 dark:text-slate-200 font-medium">
                              {item.speedMBps.toFixed(1)} MB/s
                            </span>
                          )}
                        </div>

                        <div className="flex items-center gap-2 truncate max-w-xs">
                          {isDownloading && (
                            <span>{formatDuration(item.etaSeconds)} remaining</span>
                          )}
                          {isPaused && <span>Transfer suspended</span>}
                          {isQueued && <span>Waiting for open slot</span>}
                          {isCompleted && (
                            <span className="truncate" title={item.filePath}>
                              {item.filePath}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Action Controls */}
                  <div className="flex md:flex-col items-center justify-end gap-1.5 w-full md:w-auto shrink-0">
                    {isDownloading && (
                      <>
                        <button
                          type="button"
                          onClick={() => onPauseItem(item.id)}
                          title="Pause download"
                          aria-label="Pause download"
                          className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-700 dark:text-slate-200 flex items-center justify-center transition-colors"
                        >
                          <Pause className="w-4 h-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => onRemoveItem(item.id)}
                          title="Cancel download"
                          aria-label="Cancel download"
                          className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-rose-100 dark:hover:bg-rose-950/60 hover:text-rose-600 dark:hover:text-rose-400 text-slate-500 flex items-center justify-center transition-colors"
                        >
                          <X className="w-4 h-4" />
                        </button>
                      </>
                    )}

                    {isPaused && (
                      <>
                        <button
                          type="button"
                          onClick={() => onResumeItem(item.id)}
                          className={`h-9 px-3 rounded-xl text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap ${accent.gradientBg}`}
                        >
                          <Play className="w-3.5 h-3.5" />
                          Resume
                        </button>
                        <button
                          type="button"
                          onClick={() => onRemoveItem(item.id)}
                          title="Cancel download"
                          aria-label="Cancel download"
                          className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-rose-100 dark:hover:bg-rose-950/60 hover:text-rose-600 text-slate-500 flex items-center justify-center transition-colors"
                        >
                          <X className="w-4 h-4" />
                        </button>
                      </>
                    )}

                    {isQueued && (
                      <>
                        <button
                          type="button"
                          onClick={() => onStartNow(item.id)}
                          className="h-9 px-3 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-800 dark:text-slate-100 text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap transition-colors"
                        >
                          <Play className={`w-3.5 h-3.5 ${accent.text}`} />
                          Start Now
                        </button>
                        <button
                          type="button"
                          onClick={() => onRemoveItem(item.id)}
                          title="Remove from queue"
                          aria-label="Remove from queue"
                          className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-rose-100 dark:hover:bg-rose-950/60 hover:text-rose-600 text-slate-500 flex items-center justify-center transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </>
                    )}

                    {isCompleted && (
                      <>
                        <button
                          type="button"
                          onClick={() => onOpenFile(item)}
                          className={`h-9 px-3 rounded-xl text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap ${accent.gradientBg}`}
                        >
                          <PlayCircle className="w-3.5 h-3.5" />
                          Open File
                        </button>
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => onShowInFolder(item)}
                            title="Reveal in File Explorer"
                            aria-label="Reveal in File Explorer"
                            className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-600 dark:text-slate-300 flex items-center justify-center transition-colors"
                          >
                            <FolderOpen className="w-4 h-4" />
                          </button>
                          <button
                            type="button"
                            onClick={() => onRemoveItem(item.id)}
                            title="Remove from queue"
                            aria-label="Remove from queue"
                            className="h-9 w-9 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-500 flex items-center justify-center transition-colors"
                          >
                            <X className="w-4 h-4" />
                          </button>
                        </div>
                      </>
                    )}
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Desktop System Resource Summary Strip */}
      <div className="pt-3 border-t border-slate-200 dark:border-slate-800/80 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-500 dark:text-slate-400">
        <div className="flex flex-wrap items-center gap-5">
          <span className="flex items-center gap-1.5">
            <HardDrive className={`w-4 h-4 ${accent.text}`} />
            <span>
              Disk space:{' '}
              <strong className="font-mono tabular-nums text-slate-800 dark:text-slate-200">
                {freeDiskGB.toFixed(0)} GB free
              </strong>{' '}
              of 1 TB
            </span>
          </span>
          <span className="flex items-center gap-1.5">
            <Wifi className="w-4 h-4 text-sky-500" />
            <span>
              Speed cap:{' '}
              <strong className="font-mono tabular-nums text-slate-800 dark:text-slate-200">
                {speedCapEnabled ? `${speedCapMBps} MB/s` : 'Unlimited'}
              </strong>
            </span>
          </span>
          <button
            type="button"
            onClick={onGoToSettings}
            className="flex items-center gap-1.5 hover:text-slate-900 dark:hover:text-white transition-colors"
          >
            <SlidersHorizontal className="w-4 h-4 text-amber-500" />
            <span>
              Max concurrent:{' '}
              <strong className="font-mono tabular-nums text-slate-800 dark:text-slate-200">
                {maxConcurrent} downloads
              </strong>
            </span>
          </button>
        </div>
        <span className="font-mono text-[11px]">ClipDock Local Transfer Queue</span>
      </div>
    </div>
  );
};
