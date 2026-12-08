import React, { useState } from 'react';
import {
  CheckCircle2,
  ClipboardPaste,
  Download,
  Folder,
  Link2,
  ListVideo,
  Play,
  SlidersHorizontal,
  Sparkles,
  X,
} from 'lucide-react';
import { VIDEO_CATALOG, formatSize } from '../data/mockCatalog';
import type { AccentPreset, VideoCandidate } from '../types/clipdock';
import { ACCENT_THEMES } from '../utils/accentStyles';

interface DownloadScreenProps {
  accentPreset: AccentPreset;
  downloadPath: string;
  defaultQuality: string;
  clipboardBannerVisible: boolean;
  detectedClipboardUrl: string;
  onDismissBanner: () => void;
  onPasteDetectedLink: () => void;
  onBrowseFolder: () => void;
  onFetchPlaylist: (url: string) => void;
  onStartDownload: (
    video: VideoCandidate,
    quality: string,
    format: string,
    openQueue: boolean
  ) => void;
  onOpenPreview: (video: VideoCandidate) => void;
  onNotify: (title: string, detail?: string) => void;
}

const QUALITY_OPTIONS = [
  { value: '4k', label: '4K 2160p 60fps (Ultra HD)', multiplier: 1 },
  { value: '1440p', label: '1440p 2K 60fps (QHD)', multiplier: 0.58 },
  { value: '1080p', label: '1080p 60fps (Full HD)', multiplier: 0.34 },
  { value: '720p', label: '720p 60fps (HD)', multiplier: 0.17 },
  { value: '480p', label: '480p Standard', multiplier: 0.09 },
  { value: 'mp3_320', label: 'Audio Only · MP3 320kbps', multiplier: 0.025 },
  { value: 'flac', label: 'Audio Only · FLAC Lossless', multiplier: 0.085 },
];

const FORMAT_OPTIONS = [
  { value: 'mp4', label: 'MP4 (Video + AAC Audio)' },
  { value: 'mkv', label: 'MKV (Lossless Matroska)' },
  { value: 'webm', label: 'WebM (VP9 + Opus)' },
  { value: 'mp3', label: 'MP3 (Universal Audio)' },
  { value: 'flac', label: 'FLAC (Lossless Audio)' },
];

export const DownloadScreen: React.FC<DownloadScreenProps> = ({
  accentPreset,
  downloadPath,
  defaultQuality,
  clipboardBannerVisible,
  detectedClipboardUrl,
  onDismissBanner,
  onPasteDetectedLink,
  onBrowseFolder,
  onFetchPlaylist,
  onStartDownload,
  onOpenPreview,
  onNotify,
}) => {
  const accent = ACCENT_THEMES[accentPreset];
  const [urlInput, setUrlInput] = useState(VIDEO_CATALOG[0].url);
  const [activeVideo, setActiveVideo] = useState<VideoCandidate>(VIDEO_CATALOG[0]);
  const [selectedQuality, setSelectedQuality] = useState(defaultQuality || '4k');
  const [selectedFormat, setSelectedFormat] = useState('mp4');
  const [isFetching, setIsFetching] = useState(false);
  const [showAdvancedDrawer, setShowAdvancedDrawer] = useState(false);
  const [embedSubtitles, setEmbedSubtitles] = useState(true);
  const [embedThumbnail, setEmbedThumbnail] = useState(true);

  const selectedQualityMeta =
    QUALITY_OPTIONS.find((q) => q.value === selectedQuality) || QUALITY_OPTIONS[0];
  const computedSizeMB = Math.max(12, Math.round(activeVideo.sizeMB * selectedQualityMeta.multiplier));

  const handleFetch = () => {
    const trimmed = urlInput.trim();
    if (!trimmed) {
      onNotify('Enter a media URL', 'Paste a video or playlist link to analyze streams.');
      return;
    }

    if (trimmed.toLowerCase().includes('playlist') || trimmed.toLowerCase().includes('list=')) {
      onFetchPlaylist(trimmed);
      return;
    }

    setIsFetching(true);
    setTimeout(() => {
      const matched =
        VIDEO_CATALOG.find((v) => v.url === trimmed) ||
        VIDEO_CATALOG[
          Math.abs(trimmed.split('').reduce((acc, ch) => acc + ch.charCodeAt(0), 0)) %
            VIDEO_CATALOG.length
        ];
      setActiveVideo({ ...matched, url: trimmed });
      setIsFetching(false);
      onNotify('Streams analyzed', `${matched.title}`);
    }, 320);
  };

  const handleManualPaste = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text && text.trim()) {
        setUrlInput(text.trim());
        onNotify('Pasted from clipboard', text.trim());
        return;
      }
    } catch {
      // Clipboard API permission fallback inside restricted environments
    }
    setUrlInput(detectedClipboardUrl);
    onNotify('Pasted detected URL', detectedClipboardUrl);
  };

  const handlePlatformSample = (platform: string) => {
    const match = VIDEO_CATALOG.find((v) => v.platform.toLowerCase() === platform.toLowerCase());
    if (match) {
      setUrlInput(match.url);
      setActiveVideo(match);
    } else {
      setUrlInput(`https://www.${platform.toLowerCase()}.com/watch?v=sample-hd-stream`);
    }
  };

  return (
    <div className="w-full max-w-6xl mx-auto flex flex-col gap-5">
      {/* 1. Clipboard Auto-Detection Strip */}
      {clipboardBannerVisible && (
        <div
          id="clipboard-banner"
          className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 px-4 py-2.5 rounded-xl bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 shadow-sm"
        >
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-slate-100 dark:bg-[#222a3d] flex items-center justify-center shrink-0">
              <ClipboardPaste className={`w-4 h-4 ${accent.text}`} />
            </div>
            <div className="flex items-center gap-2 min-w-0 flex-wrap">
              <span className="text-xs font-medium text-slate-700 dark:text-slate-200 whitespace-nowrap">
                Clipboard link detected:
              </span>
              <code className={`font-mono text-xs truncate max-w-xs sm:max-w-md ${accent.text}`}>
                {detectedClipboardUrl}
              </code>
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0 self-end sm:self-auto">
            <button
              type="button"
              onClick={() => {
                setUrlInput(detectedClipboardUrl);
                onPasteDetectedLink();
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap transition-all ${accent.gradientBg}`}
            >
              <ClipboardPaste className="w-3.5 h-3.5" />
              Paste Link
            </button>
            <button
              type="button"
              onClick={onDismissBanner}
              aria-label="Dismiss clipboard notification"
              className="w-7 h-7 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-[#222a3d] transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* 2. Workspace Header & Mode Switcher */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div className="flex flex-col gap-1">
          <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-[#dae2fd]">
            Download Video
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Paste a video or playlist link to inspect streams and save directly to disk.
          </p>
        </div>

        <div className="flex items-center gap-1 p-1 rounded-xl bg-slate-200/70 dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 self-start sm:self-auto">
          <button
            type="button"
            className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-white dark:bg-[#222a3d] text-slate-900 dark:text-white shadow-xs whitespace-nowrap"
          >
            Single Video
          </button>
          <button
            type="button"
            onClick={() =>
              onFetchPlaylist('https://www.youtube.com/playlist?list=PLrAXtmErZgOdP_8GztsuKi9ngqnhykfcW')
            }
            className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white flex items-center gap-1.5 whitespace-nowrap transition-colors"
          >
            <ListVideo className="w-3.5 h-3.5" />
            Playlist Batch
          </button>
        </div>
      </div>

      {/* 3. Desktop URL Input Bar */}
      <div className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-700/80 shadow-sm focus-within:border-violet-500 transition-colors">
        <div className="flex items-center h-14 px-4 gap-3">
          <Link2 className={`w-5 h-5 shrink-0 ${accent.text}`} />
          <input
            id="video-url-input"
            type="url"
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') handleFetch();
            }}
            placeholder="Paste a video or playlist URL from YouTube, Vimeo, TikTok, Instagram..."
            className="w-full bg-transparent text-sm text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none truncate font-mono"
          />
          <div className="flex items-center gap-1.5 shrink-0">
            {urlInput && (
              <button
                type="button"
                onClick={() => setUrlInput('')}
                title="Clear URL"
                className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-[#222a3d] transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            )}
            <button
              type="button"
              onClick={handleManualPaste}
              className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-700 dark:text-slate-200 text-xs font-medium transition-colors whitespace-nowrap"
            >
              <ClipboardPaste className="w-3.5 h-3.5" />
              Paste
            </button>
            <button
              id="fetch-btn"
              type="button"
              onClick={handleFetch}
              disabled={isFetching}
              className={`px-4 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap transition-all ${accent.gradientBg} ${
                isFetching ? 'opacity-75 cursor-wait' : ''
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              {isFetching ? 'Fetching...' : 'Fetch'}
            </button>
          </div>
        </div>
      </div>

      {/* 4. Supported Source Presets (Clean unboxed interactive buttons) */}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-slate-500 dark:text-slate-400 px-1">
        <span className="font-medium text-slate-400 dark:text-slate-500">Quick sources:</span>
        {['YouTube', 'Vimeo', 'TikTok', 'Instagram', 'X', 'Reddit'].map((platform) => (
          <button
            key={platform}
            type="button"
            onClick={() => handlePlatformSample(platform)}
            className="hover:text-slate-900 dark:hover:text-white transition-colors font-medium whitespace-nowrap cursor-pointer"
          >
            {platform}
          </button>
        ))}
        <span aria-hidden="true">·</span>
        <button
          type="button"
          onClick={() =>
            onFetchPlaylist('https://www.youtube.com/playlist?list=PLrAXtmErZgOdP_8GztsuKi9ngqnhykfcW')
          }
          className={`font-medium hover:underline whitespace-nowrap ${accent.text}`}
        >
          Load sample 8-video playlist
        </button>
      </div>

      {/* 5. Stream Preview & Download Configuration Panel */}
      <section className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 shadow-sm p-5 sm:p-6 flex flex-col gap-6">
        {isFetching ? (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 animate-pulse">
            <div className="lg:col-span-5 aspect-video rounded-xl bg-slate-200 dark:bg-[#222a3d]" />
            <div className="lg:col-span-7 flex flex-col justify-between gap-4">
              <div className="space-y-3">
                <div className="h-4 w-40 rounded bg-slate-200 dark:bg-[#222a3d]" />
                <div className="h-7 w-full rounded bg-slate-200 dark:bg-[#222a3d]" />
                <div className="h-4 w-56 rounded bg-slate-200 dark:bg-[#222a3d]" />
              </div>
              <div className="grid grid-cols-4 gap-3">
                {[1, 2, 3, 4].map((n) => (
                  <div key={n} className="h-14 rounded-xl bg-slate-200 dark:bg-[#222a3d]" />
                ))}
              </div>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
            {/* Thumbnail Preview */}
            <div className="lg:col-span-5 relative group rounded-xl overflow-hidden bg-slate-900 aspect-video">
              <img
                src={activeVideo.thumbnail}
                alt={activeVideo.title}
                className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
                referrerPolicy="no-referrer"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/15 to-transparent" />
              <div className="absolute top-3 left-3 font-mono text-[11px] font-semibold text-white bg-black/65 px-2 py-0.5 rounded">
                {activeVideo.resolutionBadge} · {activeVideo.fpsBadge}
              </div>
              <div className="absolute bottom-3 right-3 font-mono text-xs font-semibold text-white bg-black/75 px-2 py-0.5 rounded tabular-nums">
                {activeVideo.duration}
              </div>
              <button
                type="button"
                onClick={() => onOpenPreview(activeVideo)}
                aria-label="Preview media"
                className="absolute inset-0 m-auto w-12 h-12 rounded-full bg-white/90 text-slate-900 flex items-center justify-center shadow-lg opacity-85 group-hover:opacity-100 group-hover:scale-110 transition-all"
              >
                <Play className="w-5 h-5 ml-0.5 fill-current" />
              </button>
            </div>

            {/* Metadata & Stream Specs */}
            <div className="lg:col-span-7 flex flex-col justify-between gap-4 min-w-0">
              <div className="flex flex-col gap-2">
                <div className="flex items-center gap-2 text-xs text-emerald-600 dark:text-emerald-400 font-medium">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>Stream ready · 12 tracks available</span>
                </div>

                <h2 className="font-display text-xl font-semibold text-slate-900 dark:text-white tracking-tight leading-snug line-clamp-2">
                  {activeVideo.title}
                </h2>

                <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
                  <span className="font-semibold text-slate-800 dark:text-slate-200">
                    {activeVideo.creator}
                  </span>
                  <span aria-hidden="true">·</span>
                  <span>{activeVideo.platform}</span>
                  <span aria-hidden="true">·</span>
                  <span className="tabular-nums">{activeVideo.views}</span>
                  <span aria-hidden="true">·</span>
                  <span>Uploaded {activeVideo.uploadedAt}</span>
                </div>
              </div>

              {/* Clean 4-column Technical Specs Strip (no nested border-on-border clutter) */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t border-slate-100 dark:border-slate-800/80">
                <div className="flex flex-col">
                  <span className="text-[11px] text-slate-400 dark:text-slate-500">Codec</span>
                  <span className="font-mono text-xs font-semibold text-slate-800 dark:text-slate-200 mt-0.5">
                    {activeVideo.codec}
                  </span>
                </div>
                <div className="flex flex-col">
                  <span className="text-[11px] text-slate-400 dark:text-slate-500">
                    Max Resolution
                  </span>
                  <span className={`font-mono text-xs font-semibold mt-0.5 tabular-nums ${accent.text}`}>
                    {activeVideo.maxResolution}
                  </span>
                </div>
                <div className="flex flex-col">
                  <span className="text-[11px] text-slate-400 dark:text-slate-500">Est. Size</span>
                  <span className="font-mono text-xs font-semibold text-slate-800 dark:text-slate-200 mt-0.5 tabular-nums">
                    {formatSize(computedSizeMB)}
                  </span>
                </div>
                <div className="flex flex-col">
                  <span className="text-[11px] text-slate-400 dark:text-slate-500">
                    Color Space
                  </span>
                  <span className="font-mono text-xs font-semibold text-slate-800 dark:text-slate-200 mt-0.5">
                    {activeVideo.colorSpace}
                  </span>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* 6. Output Configuration Row */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2 border-t border-slate-100 dark:border-slate-800/80">
          <div className="flex flex-col gap-1.5">
            <label
              htmlFor="quality-select"
              className="text-xs font-medium text-slate-600 dark:text-slate-300 flex items-center justify-between"
            >
              <span>Quality / Stream</span>
              <span className={`text-[11px] font-medium ${accent.text}`}>Best Available</span>
            </label>
            <select
              id="quality-select"
              value={selectedQuality}
              onChange={(e) => {
                const val = e.target.value;
                setSelectedQuality(val);
                if (val === 'mp3_320') setSelectedFormat('mp3');
                else if (val === 'flac') setSelectedFormat('flac');
              }}
              className="w-full h-10 px-3 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-900 dark:text-slate-100 focus:outline-none focus:border-violet-500 cursor-pointer"
            >
              {QUALITY_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col gap-1.5">
            <label
              htmlFor="format-select"
              className="text-xs font-medium text-slate-600 dark:text-slate-300"
            >
              Container / Format
            </label>
            <select
              id="format-select"
              value={selectedFormat}
              onChange={(e) => setSelectedFormat(e.target.value)}
              className="w-full h-10 px-3 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-900 dark:text-slate-100 focus:outline-none focus:border-violet-500 cursor-pointer"
            >
              {FORMAT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-slate-600 dark:text-slate-300">
              Save to folder
            </label>
            <div className="flex items-center gap-2">
              <div
                title={downloadPath}
                className="flex-1 h-10 px-3 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 flex items-center gap-2 min-w-0"
              >
                <Folder className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                <span className="font-mono text-xs text-slate-700 dark:text-slate-300 truncate">
                  {downloadPath}
                </span>
              </div>
              <button
                type="button"
                onClick={onBrowseFolder}
                className="h-10 px-3.5 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-800 dark:text-slate-100 text-xs font-semibold whitespace-nowrap shrink-0 transition-colors"
              >
                Browse...
              </button>
            </div>
          </div>
        </div>

        {/* Optional Post-Processing Options Drawer */}
        {showAdvancedDrawer && (
          <div className="flex flex-wrap items-center gap-6 px-4 py-3 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-800 text-xs">
            <label className="flex items-center gap-2 cursor-pointer text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={embedSubtitles}
                onChange={(e) => setEmbedSubtitles(e.target.checked)}
                className="rounded accent-violet-600"
              />
              Embed English subtitles (.srt)
            </label>
            <label className="flex items-center gap-2 cursor-pointer text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={embedThumbnail}
                onChange={(e) => setEmbedThumbnail(e.target.checked)}
                className="rounded accent-violet-600"
              />
              Embed cover artwork metadata
            </label>
          </div>
        )}

        {/* 7. Primary Download Action Row */}
        <div className="flex flex-col gap-2">
          <div className="flex items-center gap-2.5">
            <button
              id="start-download-btn"
              type="button"
              onClick={() =>
                onStartDownload(
                  { ...activeVideo, sizeMB: computedSizeMB },
                  selectedQualityMeta.label,
                  selectedFormat.toUpperCase(),
                  true
                )
              }
              className={`flex-1 h-12 rounded-xl font-display text-sm font-semibold flex items-center justify-center gap-2 transition-all whitespace-nowrap ${accent.gradientBg}`}
            >
              <Download className="w-4 h-4" />
              <span>
                Download {selectedFormat === 'mp3' || selectedFormat === 'flac' ? 'Audio' : 'Video'} (
                {formatSize(computedSizeMB)})
              </span>
            </button>
            <button
              type="button"
              onClick={() =>
                onStartDownload(
                  { ...activeVideo, sizeMB: computedSizeMB },
                  selectedQualityMeta.label,
                  selectedFormat.toUpperCase(),
                  false
                )
              }
              title="Add to queue without switching views"
              className="h-12 px-4 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-slate-700 dark:text-slate-200 text-xs font-semibold whitespace-nowrap transition-colors"
            >
              Add to Queue
            </button>
            <button
              type="button"
              onClick={() => setShowAdvancedDrawer((v) => !v)}
              title="Post-processing options"
              aria-label="Post-processing options"
              className={`h-12 w-12 rounded-xl border flex items-center justify-center shrink-0 transition-colors ${
                showAdvancedDrawer
                  ? 'bg-violet-50 dark:bg-[#222a3d] border-violet-400 text-violet-600 dark:text-violet-300'
                  : 'bg-slate-50 dark:bg-[#171f33] border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-[#222a3d]'
              }`}
            >
              <SlidersHorizontal className="w-4 h-4" />
            </button>
          </div>
          <div className="flex flex-wrap items-center justify-between text-[11px] font-mono text-slate-500 dark:text-slate-400 px-1">
            <span>Multi-threaded yt-dlp + FFmpeg muxing ready</span>
            <span>Output: {selectedFormat.toUpperCase()} · Hardware acceleration enabled</span>
          </div>
        </div>
      </section>
    </div>
  );
};
