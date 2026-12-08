import React, { useMemo, useState } from 'react';
import {
  ArrowLeft,
  Check,
  Download,
  Folder,
  ListVideo,
  Minus,
  RefreshCw,
  SlidersHorizontal,
  X,
} from 'lucide-react';
import { formatSize } from '../data/mockCatalog';
import type { AccentPreset, PlaylistTrack } from '../types/clipdock';
import { ACCENT_THEMES } from '../utils/accentStyles';

interface PlaylistScreenProps {
  accentPreset: AccentPreset;
  playlistUrl: string;
  tracks: PlaylistTrack[];
  downloadPath: string;
  onChangeUrl: (url: string) => void;
  onToggleTrack: (id: string) => void;
  onSetAllSelected: (selected: boolean) => void;
  onUpdateTrackQuality: (id: string, quality: string) => void;
  onApplyGlobalPreset: (quality: string, format: string) => void;
  onBrowseFolder: () => void;
  onBackToDownload: () => void;
  onDownloadSelected: (selectedTracks: PlaylistTrack[], format: string) => void;
  onNotify: (title: string, detail?: string) => void;
}

type SortOrder = 'order' | 'duration' | 'size';

export const PlaylistScreen: React.FC<PlaylistScreenProps> = ({
  accentPreset,
  playlistUrl,
  tracks,
  downloadPath,
  onChangeUrl,
  onToggleTrack,
  onSetAllSelected,
  onUpdateTrackQuality,
  onApplyGlobalPreset,
  onBrowseFolder,
  onBackToDownload,
  onDownloadSelected,
  onNotify,
}) => {
  const accent = ACCENT_THEMES[accentPreset];
  const [globalQuality, setGlobalQuality] = useState('1080p (FHD)');
  const [globalFormat, setGlobalFormat] = useState('MP4');
  const [sortOrder, setSortOrder] = useState<SortOrder>('order');
  const [isRefetching, setIsRefetching] = useState(false);

  const selectedTracks = useMemo(() => tracks.filter((t) => t.selected), [tracks]);
  const totalSelectedSizeMB = useMemo(
    () => selectedTracks.reduce((sum, t) => sum + t.sizeMB, 0),
    [selectedTracks]
  );

  const sortedTracks = useMemo(() => {
    const copy = [...tracks];
    if (sortOrder === 'duration') {
      return copy.sort((a, b) => b.durationSeconds - a.durationSeconds);
    }
    if (sortOrder === 'size') {
      return copy.sort((a, b) => b.sizeMB - a.sizeMB);
    }
    return copy.sort((a, b) => a.index - b.index);
  }, [tracks, sortOrder]);

  const allSelected = selectedTracks.length === tracks.length && tracks.length > 0;
  const someSelected = selectedTracks.length > 0 && selectedTracks.length < tracks.length;

  const handleRefetch = () => {
    setIsRefetching(true);
    setTimeout(() => {
      setIsRefetching(false);
      onNotify('Playlist refreshed', `${tracks.length} stream endpoints verified`);
    }, 450);
  };

  return (
    <div className="w-full max-w-6xl mx-auto flex flex-col gap-5 pb-24">
      {/* Top Playlist URL Input */}
      <div className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-3 flex flex-col md:flex-row items-stretch md:items-center gap-3 shadow-sm">
        <button
          type="button"
          onClick={onBackToDownload}
          className="h-10 px-3 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-700 dark:text-slate-200 text-xs font-medium flex items-center gap-1.5 shrink-0 whitespace-nowrap transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Single Video
        </button>

        <div className="flex-1 flex items-center gap-2.5 bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 rounded-xl px-3 h-10 min-w-0">
          <ListVideo className={`w-4 h-4 shrink-0 ${accent.text}`} />
          <input
            type="url"
            value={playlistUrl}
            onChange={(e) => onChangeUrl(e.target.value)}
            className="w-full bg-transparent font-mono text-xs text-slate-800 dark:text-slate-200 focus:outline-none truncate"
          />
          {playlistUrl && (
            <button
              type="button"
              onClick={() => onChangeUrl('')}
              aria-label="Clear URL"
              className="text-slate-400 hover:text-slate-700 dark:hover:text-white"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        <button
          type="button"
          onClick={handleRefetch}
          disabled={isRefetching}
          className={`h-10 px-4 rounded-xl text-xs font-semibold flex items-center justify-center gap-1.5 shrink-0 whitespace-nowrap transition-all ${accent.gradientBg}`}
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isRefetching ? 'animate-spin' : ''}`} />
          Re-fetch List
        </button>
      </div>

      {/* Playlist Overview Header */}
      <section className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-5 sm:p-6 shadow-sm flex flex-col xl:flex-row gap-6">
        {/* Stacked Cover Art */}
        <div className="relative shrink-0 w-64 h-36 mx-auto xl:mx-0 mt-2">
          <div className="absolute inset-x-4 -top-2.5 h-36 rounded-xl bg-slate-200 dark:bg-[#222a3d]/70" />
          <div className="absolute inset-x-2 -top-1 h-36 rounded-xl bg-slate-300 dark:bg-[#222a3d]" />
          <div className="relative w-64 h-36 rounded-xl overflow-hidden bg-slate-900 shadow-md">
            <img
              src={tracks[0]?.thumbnail}
              alt="Playlist Cover"
              className="w-full h-full object-cover"
              referrerPolicy="no-referrer"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-transparent" />
            <span className="absolute top-2.5 left-2.5 font-mono text-[11px] font-semibold text-white bg-black/70 px-2 py-0.5 rounded">
              PLAYLIST · {tracks.length} VIDEOS
            </span>
            <span className="absolute bottom-2.5 right-2.5 font-mono text-xs text-white bg-black/75 px-2 py-0.5 rounded tabular-nums">
              7h 30m total
            </span>
          </div>
        </div>

        {/* Metadata & Global Batch Presets */}
        <div className="flex-1 flex flex-col justify-between gap-4 min-w-0">
          <div className="flex flex-col gap-1.5">
            <span className={`text-xs font-medium ${accent.text}`}>
              Batch ingestion ready · {tracks.length} stream endpoints verified
            </span>
            <h1 className="font-display text-xl sm:text-2xl font-bold text-slate-900 dark:text-white tracking-tight">
              Lofi &amp; Ambient Nature — 4K Focus &amp; Study Collection
            </h1>
            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <span className="font-medium text-slate-800 dark:text-slate-200">
                EarthScape Media
              </span>
              <span aria-hidden="true">·</span>
              <span className="tabular-nums">{tracks.length} items</span>
              <span aria-hidden="true">·</span>
              <span>Updated yesterday</span>
              <span aria-hidden="true">·</span>
              <span className={`font-mono font-medium tabular-nums ${accent.text}`}>
                {formatSize(tracks.reduce((s, t) => s + t.sizeMB, 0))} total
              </span>
            </div>
          </div>

          <div className="pt-3 border-t border-slate-100 dark:border-slate-800/80 flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap">
                Quality preset:
              </span>
              <select
                value={globalQuality}
                onChange={(e) => {
                  setGlobalQuality(e.target.value);
                  onApplyGlobalPreset(e.target.value, globalFormat);
                }}
                className="h-9 px-3 rounded-lg bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-800 dark:text-slate-100 focus:outline-none cursor-pointer"
              >
                <option value="4K (2160p)">4K (2160p)</option>
                <option value="1080p (FHD)">1080p (FHD)</option>
                <option value="720p (HD)">720p (HD)</option>
                <option value="Audio 320kbps">Audio 320kbps</option>
              </select>
            </div>

            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap">
                Format:
              </span>
              <select
                value={globalFormat}
                onChange={(e) => {
                  setGlobalFormat(e.target.value);
                  onApplyGlobalPreset(globalQuality, e.target.value);
                }}
                className="h-9 px-3 rounded-lg bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-800 dark:text-slate-100 focus:outline-none cursor-pointer"
              >
                <option value="MP4">MP4 Video (.mp4)</option>
                <option value="MKV">MKV Container (.mkv)</option>
                <option value="MP3">MP3 Audio (.mp3)</option>
              </select>
            </div>

            <div className="flex items-center gap-2 flex-1 min-w-[240px]">
              <span className="text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap">
                Destination:
              </span>
              <div className="flex-1 h-9 px-3 rounded-lg bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 flex items-center justify-between gap-2 min-w-0">
                <span className="font-mono text-xs text-slate-600 dark:text-slate-300 truncate">
                  {downloadPath}
                </span>
                <button
                  type="button"
                  onClick={onBrowseFolder}
                  className={`text-xs font-semibold hover:underline shrink-0 ${accent.text}`}
                >
                  Browse
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Selection & Sort Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 px-1">
        <div className="flex items-center gap-4">
          <button
            type="button"
            onClick={() => onSetAllSelected(!allSelected)}
            className="flex items-center gap-2.5 text-xs font-medium text-slate-800 dark:text-slate-200 hover:text-violet-600 dark:hover:text-violet-300 transition-colors"
          >
            <div
              className={`w-4 h-4 rounded flex items-center justify-center border transition-colors ${
                allSelected || someSelected
                  ? `${accent.solidBg} border-transparent`
                  : 'border-slate-300 dark:border-slate-600 bg-white dark:bg-[#171f33]'
              }`}
            >
              {allSelected && <Check className="w-3 h-3" />}
              {someSelected && <Minus className="w-3 h-3" />}
            </div>
            <span className="tabular-nums">
              Select All ({selectedTracks.length} of {tracks.length} chosen)
            </span>
          </button>

          {selectedTracks.length > 0 && (
            <button
              type="button"
              onClick={() => onSetAllSelected(false)}
              className="text-xs text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white underline-offset-4 hover:underline"
            >
              Deselect All
            </button>
          )}
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500 dark:text-slate-400">Sort by:</span>
          <select
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value as SortOrder)}
            className="h-8 px-2.5 rounded-lg bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-800 dark:text-slate-200 focus:outline-none cursor-pointer"
          >
            <option value="order">Playlist Order</option>
            <option value="duration">Longest Duration</option>
            <option value="size">Largest File Size</option>
          </select>
        </div>
      </div>

      {/* Playlist Items */}
      <div className="flex flex-col gap-2">
        {sortedTracks.map((track) => (
          <article
            key={track.id}
            onClick={(e) => {
              if ((e.target as HTMLElement).closest('select, button')) return;
              onToggleTrack(track.id);
            }}
            className={`flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-3.5 rounded-xl border transition-all cursor-pointer ${
              track.selected
                ? 'bg-white dark:bg-[#131b2e] border-slate-200 dark:border-slate-700/90 shadow-xs'
                : 'bg-slate-50/70 dark:bg-[#131b2e]/45 border-slate-200/70 dark:border-slate-800/60 opacity-75 hover:opacity-100'
            }`}
          >
            <div className="flex items-center gap-3.5 min-w-0 flex-1">
              <button
                type="button"
                aria-label={`Select ${track.title}`}
                onClick={() => onToggleTrack(track.id)}
                className={`w-5 h-5 rounded flex items-center justify-center shrink-0 border transition-colors ${
                  track.selected
                    ? `${accent.solidBg} border-transparent`
                    : 'border-slate-300 dark:border-slate-600 bg-white dark:bg-[#0b1326]'
                }`}
              >
                {track.selected && <Check className="w-3.5 h-3.5" />}
              </button>

              <div className="relative w-28 h-16 rounded-lg overflow-hidden shrink-0 bg-slate-900">
                <img
                  src={track.thumbnail}
                  alt={track.title}
                  className="w-full h-full object-cover"
                  referrerPolicy="no-referrer"
                />
                <span className="absolute bottom-1 right-1 px-1.5 py-0.5 rounded bg-black/80 font-mono text-[11px] text-white tabular-nums">
                  {track.duration}
                </span>
              </div>

              <div className="flex flex-col gap-1 min-w-0">
                <h3 className="font-display text-sm font-semibold text-slate-900 dark:text-slate-100 truncate">
                  {String(track.index).padStart(2, '0')}. {track.title}
                </h3>
                <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                  <span className={`font-medium ${accent.text}`}>{track.quality}</span>
                  <span aria-hidden="true">·</span>
                  <span className="font-mono tabular-nums">{formatSize(track.sizeMB)}</span>
                  <span aria-hidden="true">·</span>
                  <span>{track.codec}</span>
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2 shrink-0 self-end sm:self-center">
              <select
                aria-label={`Quality for ${track.title}`}
                value={track.quality}
                onChange={(e) => onUpdateTrackQuality(track.id, e.target.value)}
                className="h-8 px-2.5 rounded-lg bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 text-xs text-slate-700 dark:text-slate-200 focus:outline-none cursor-pointer"
              >
                <option value="4K (2160p)">4K (2160p)</option>
                <option value="1080p (FHD)">1080p (FHD)</option>
                <option value="720p (HD)">720p (HD)</option>
                <option value="Audio 320kbps">Audio 320kbps</option>
              </select>
            </div>
          </article>
        ))}
      </div>

      {/* Docked Bottom Batch Action Bar */}
      <footer className="sticky bottom-0 z-30 pt-2">
        <div className="rounded-2xl bg-white/95 dark:bg-[#171f33]/95 backdrop-blur-xl border border-slate-200 dark:border-slate-700/80 shadow-lg p-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-10 rounded-xl bg-slate-100 dark:bg-[#222a3d] flex items-center justify-center shrink-0">
              <Folder className={`w-5 h-5 ${accent.text}`} />
            </div>
            <div className="flex flex-col min-w-0">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white tabular-nums">
                <span>
                  {selectedTracks.length} of {tracks.length} videos selected
                </span>
                <span aria-hidden="true" className="text-slate-400">
                  ·
                </span>
                <span className={`font-mono ${accent.text}`}>
                  ~{formatSize(totalSelectedSizeMB)}
                </span>
              </div>
              <span className="font-mono text-xs text-slate-500 dark:text-slate-400 truncate max-w-md">
                Save to: {downloadPath}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2 w-full sm:w-auto">
            <button
              type="button"
              onClick={onBrowseFolder}
              aria-label="Change output folder"
              className="h-11 w-11 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-600 dark:text-slate-300 flex items-center justify-center shrink-0 transition-colors"
            >
              <SlidersHorizontal className="w-4 h-4" />
            </button>
            <button
              type="button"
              disabled={selectedTracks.length === 0}
              onClick={() => onDownloadSelected(selectedTracks, globalFormat)}
              className={`flex-1 sm:flex-initial h-11 px-6 rounded-xl text-xs font-semibold flex items-center justify-center gap-2 whitespace-nowrap transition-all ${
                selectedTracks.length === 0
                  ? 'bg-slate-200 dark:bg-[#222a3d] text-slate-400 cursor-not-allowed'
                  : accent.gradientBg
              }`}
            >
              <Download className="w-4 h-4" />
              <span className="tabular-nums">
                Download Selected ({selectedTracks.length}) · {formatSize(totalSelectedSizeMB)}
              </span>
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
};
