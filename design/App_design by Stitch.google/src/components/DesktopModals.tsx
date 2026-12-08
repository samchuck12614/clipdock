import React, { useState } from 'react';
import {
  Check,
  FileAudio,
  FileVideo,
  Folder,
  FolderPlus,
  HardDrive,
  Info,
  Keyboard,
  Pause,
  Play,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import { APP_ICON, LOCAL_DIRECTORIES, formatSize } from '../data/mockCatalog';
import type { AccentPreset, MediaType } from '../types/clipdock';
import { ACCENT_THEMES } from '../utils/accentStyles';

/* -------------------------------------------------------------------------- */
/* 1. Native-Style Folder Picker Modal                                        */
/* -------------------------------------------------------------------------- */
interface FolderPickerModalProps {
  currentPath: string;
  accentPreset: AccentPreset;
  onSelect: (newPath: string) => void;
  onClose: () => void;
}

export const FolderPickerModal: React.FC<FolderPickerModalProps> = ({
  currentPath,
  accentPreset,
  onSelect,
  onClose,
}) => {
  const [selectedPath, setSelectedPath] = useState(currentPath);
  const [customSubfolder, setCustomSubfolder] = useState('');
  const accent = ACCENT_THEMES[accentPreset];

  const handleConfirm = () => {
    const trimmed = customSubfolder.trim();
    const finalPath = trimmed
      ? `${selectedPath.replace(/\\+$/, '')}\\${trimmed.replace(/[<>:"/\\|?*]/g, '')}`
      : selectedPath;
    onSelect(finalPath);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
      <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-700/80 shadow-2xl overflow-hidden flex flex-col">
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-[#0b1326]">
          <div className="flex items-center gap-2">
            <Folder className="w-4 h-4 text-violet-500" />
            <h3 className="font-display text-sm font-semibold text-slate-900 dark:text-slate-100">
              Select Destination Folder
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-7 h-7 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-200 dark:hover:bg-[#222a3d] transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
              Quick Access Local Folders
            </span>
            <div className="flex flex-col divide-y divide-slate-200/70 dark:divide-slate-800/80 rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden">
              {LOCAL_DIRECTORIES.map((dir) => {
                const isSelected = selectedPath === dir.path;
                return (
                  <button
                    key={dir.path}
                    type="button"
                    onClick={() => setSelectedPath(dir.path)}
                    className={`flex items-center justify-between px-3.5 py-2.5 text-left transition-colors ${
                      isSelected
                        ? 'bg-violet-50 dark:bg-[#222a3d]'
                        : 'bg-white dark:bg-[#171f33] hover:bg-slate-50 dark:hover:bg-[#1c253b]'
                    }`}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <HardDrive
                        className={`w-4 h-4 shrink-0 ${
                          isSelected ? accent.text : 'text-slate-400'
                        }`}
                      />
                      <div className="flex flex-col min-w-0">
                        <span className="text-xs font-semibold text-slate-900 dark:text-slate-100 truncate">
                          {dir.name}
                        </span>
                        <span className="font-mono text-[11px] text-slate-500 dark:text-slate-400 truncate">
                          {dir.path}
                        </span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0 ml-2">
                      <span className="font-mono text-[11px] text-slate-400">
                        {dir.freeSpace}
                      </span>
                      {isSelected && <Check className={`w-4 h-4 ${accent.text}`} />}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-medium text-slate-600 dark:text-slate-300 flex items-center gap-1.5">
              <FolderPlus className="w-3.5 h-3.5 text-slate-400" />
              Optional New Subfolder Name
            </label>
            <input
              type="text"
              value={customSubfolder}
              onChange={(e) => setCustomSubfolder(e.target.value)}
              placeholder="e.g. Nature_4K_Collection"
              className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-[#060e20] border border-slate-200 dark:border-slate-700 text-xs font-mono text-slate-900 dark:text-slate-100 focus:outline-none focus:border-violet-500"
            />
          </div>
        </div>

        <div className="flex items-center justify-end gap-2 px-5 py-3.5 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-[#0b1326]">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-lg text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-[#222a3d] transition-colors"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleConfirm}
            className={`px-4 py-2 rounded-lg text-xs font-semibold transition-all ${accent.gradientBg}`}
          >
            Select Folder
          </button>
        </div>
      </div>
    </div>
  );
};

/* -------------------------------------------------------------------------- */
/* 2. Local File Explorer Modal                                               */
/* -------------------------------------------------------------------------- */
interface FileExplorerModalProps {
  filePath: string;
  fileName: string;
  sizeMB: number;
  mediaType: MediaType;
  accentPreset: AccentPreset;
  onOpenFile: () => void;
  onClose: () => void;
}

export const FileExplorerModal: React.FC<FileExplorerModalProps> = ({
  filePath,
  fileName,
  sizeMB,
  mediaType,
  accentPreset,
  onOpenFile,
  onClose,
}) => {
  const accent = ACCENT_THEMES[accentPreset];
  const folderOnly = filePath.substring(0, filePath.lastIndexOf('\\')) || filePath;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
      <div className="w-full max-w-xl rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-700/80 shadow-2xl overflow-hidden flex flex-col">
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-[#0b1326]">
          <div className="flex items-center gap-2 min-w-0">
            <Folder className="w-4 h-4 text-amber-500 shrink-0" />
            <span className="font-mono text-xs text-slate-700 dark:text-slate-200 truncate">
              {folderOnly}
            </span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-7 h-7 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-200 dark:hover:bg-[#222a3d]"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 flex flex-col gap-3">
          <div className="grid grid-cols-12 text-[11px] font-medium text-slate-400 px-3 pb-1 border-b border-slate-200 dark:border-slate-800">
            <span className="col-span-7">Name</span>
            <span className="col-span-3">Type</span>
            <span className="col-span-2 text-right">Size</span>
          </div>
          <div className="grid grid-cols-12 items-center px-3 py-2.5 rounded-xl bg-violet-50 dark:bg-[#222a3d] border border-violet-200 dark:border-violet-500/30">
            <div className="col-span-7 flex items-center gap-2.5 min-w-0">
              {mediaType === 'audio' ? (
                <FileAudio className="w-4 h-4 text-sky-500 shrink-0" />
              ) : (
                <FileVideo className="w-4 h-4 text-violet-500 shrink-0" />
              )}
              <span className="text-xs font-semibold text-slate-900 dark:text-white truncate">
                {fileName}
              </span>
            </div>
            <span className="col-span-3 text-xs text-slate-500 dark:text-slate-300">
              {mediaType === 'audio' ? 'MP3 Audio' : 'MP4 Video'}
            </span>
            <span className="col-span-2 text-right font-mono text-xs tabular-nums text-slate-700 dark:text-slate-200">
              {formatSize(sizeMB)}
            </span>
          </div>
          <p className="font-mono text-[11px] text-slate-500 dark:text-slate-400 px-1">
            Full path: {filePath}
          </p>
        </div>

        <div className="flex items-center justify-end gap-2 px-5 py-3.5 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-[#0b1326]">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-lg text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-[#222a3d]"
          >
            Close
          </button>
          <button
            type="button"
            onClick={() => {
              onClose();
              onOpenFile();
            }}
            className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 ${accent.gradientBg}`}
          >
            <Play className="w-3.5 h-3.5" />
            Play Media
          </button>
        </div>
      </div>
    </div>
  );
};

/* -------------------------------------------------------------------------- */
/* 3. Built-In Media Preview Player Modal                                     */
/* -------------------------------------------------------------------------- */
interface MediaPlayerModalProps {
  title: string;
  thumbnail: string;
  duration: string;
  specs: string;
  filePath: string;
  accentPreset: AccentPreset;
  onClose: () => void;
}

export const MediaPlayerModal: React.FC<MediaPlayerModalProps> = ({
  title,
  thumbnail,
  duration,
  specs,
  filePath,
  accentPreset,
  onClose,
}) => {
  const [playing, setPlaying] = useState(true);
  const [muted, setMuted] = useState(false);
  const [scrub, setScrub] = useState(24);
  const accent = ACCENT_THEMES[accentPreset];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-md p-4">
      <div className="w-full max-w-2xl rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-700/80 shadow-2xl overflow-hidden flex flex-col">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-[#0b1326]">
          <div className="flex items-center gap-2 min-w-0">
            <img
              src={APP_ICON}
              alt="Player"
              className="w-4 h-4 rounded object-cover shrink-0"
              referrerPolicy="no-referrer"
            />
            <span className="text-xs font-semibold text-slate-900 dark:text-slate-100 truncate">
              ClipDock Media Player — {title}
            </span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-7 h-7 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-200 dark:hover:bg-[#222a3d]"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="relative aspect-video bg-black overflow-hidden">
          <img
            src={thumbnail}
            alt={title}
            className={`w-full h-full object-cover transition-transform duration-700 ${
              playing ? 'scale-[1.03]' : 'scale-100 opacity-85'
            }`}
            referrerPolicy="no-referrer"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-black/20" />
          <button
            type="button"
            onClick={() => setPlaying((p) => !p)}
            aria-label={playing ? 'Pause preview' : 'Play preview'}
            className="absolute inset-0 m-auto w-14 h-14 rounded-full bg-white/15 backdrop-blur-md border border-white/25 flex items-center justify-center text-white hover:bg-white/25 transition-all"
          >
            {playing ? <Pause className="w-6 h-6" /> : <Play className="w-6 h-6 ml-0.5" />}
          </button>
          <div className="absolute bottom-3 left-4 right-4 flex flex-col gap-2">
            <input
              type="range"
              min={0}
              max={100}
              value={scrub}
              onChange={(e) => setScrub(Number(e.target.value))}
              className="w-full accent-violet-500 h-1.5 cursor-pointer"
            />
            <div className="flex items-center justify-between text-xs text-white/90 font-mono tabular-nums">
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => setPlaying((p) => !p)}
                  className="hover:text-violet-300"
                >
                  {playing ? 'Pause' : 'Play'}
                </button>
                <button
                  type="button"
                  onClick={() => setMuted((m) => !m)}
                  className="flex items-center gap-1 hover:text-violet-300"
                >
                  {muted ? (
                    <VolumeX className="w-3.5 h-3.5" />
                  ) : (
                    <Volume2 className="w-3.5 h-3.5" />
                  )}
                  <span>{muted ? 'Muted' : '85%'}</span>
                </button>
              </div>
              <span>
                {scrub}% · {duration}
              </span>
            </div>
          </div>
        </div>

        <div className="px-5 py-3.5 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600 dark:text-slate-400">
          <div className="flex flex-col gap-0.5 min-w-0">
            <span className="font-mono text-[11px] truncate text-slate-500 dark:text-slate-400">
              {filePath}
            </span>
            <span className="text-xs text-slate-700 dark:text-slate-200 font-medium">
              {specs}
            </span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className={`px-4 py-1.5 rounded-lg text-xs font-semibold ${accent.gradientBg}`}
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
};

/* -------------------------------------------------------------------------- */
/* 4. Keyboard Shortcuts & About Dialogs                                      */
/* -------------------------------------------------------------------------- */
export const ShortcutsModal: React.FC<{ onClose: () => void }> = ({ onClose }) => {
  const shortcuts = [
    { keys: 'Ctrl + 1', desc: 'Switch to Download Video' },
    { keys: 'Ctrl + 2', desc: 'Switch to Download Queue' },
    { keys: 'Ctrl + 3', desc: 'Switch to Download History' },
    { keys: 'Ctrl + 4', desc: 'Switch to Preferences / Settings' },
    { keys: 'Ctrl + P', desc: 'Open Batch Playlist View' },
    { keys: 'Ctrl + F', desc: 'Search Download History' },
    { keys: 'Ctrl + L', desc: 'Toggle Dark / Light Mode' },
    { keys: 'Esc', desc: 'Dismiss active dialog or menu' },
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
      <div className="w-full max-w-md rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-700/80 shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-[#0b1326]">
          <div className="flex items-center gap-2">
            <Keyboard className="w-4 h-4 text-violet-500" />
            <h3 className="font-display text-sm font-semibold text-slate-900 dark:text-slate-100">
              Desktop Keyboard Shortcuts
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-7 h-7 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-700 dark:hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-4 divide-y divide-slate-200/70 dark:divide-slate-800/80">
          {shortcuts.map((s) => (
            <div key={s.keys} className="py-2.5 flex items-center justify-between text-xs">
              <span className="text-slate-700 dark:text-slate-300">{s.desc}</span>
              <kbd className="font-mono text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-[#222a3d] border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200">
                {s.keys}
              </kbd>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export const AboutModal: React.FC<{ onClose: () => void }> = ({ onClose }) => (
  <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4">
    <div className="w-full max-w-sm rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-700/80 shadow-2xl p-6 text-center flex flex-col items-center gap-4">
      <img
        src={APP_ICON}
        alt="ClipDock"
        className="w-16 h-16 rounded-2xl object-cover shadow-lg"
        referrerPolicy="no-referrer"
      />
      <div className="flex flex-col gap-1">
        <h3 className="font-display text-lg font-bold text-slate-900 dark:text-white">
          ClipDock Desktop
        </h3>
        <p className="font-mono text-xs text-slate-500 dark:text-slate-400">
          Version 1.0.0 · yt-dlp / FFmpeg 7.0
        </p>
      </div>
      <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
        Local-first desktop video and audio downloader designed for personal archiving, offline playback, and batch playlist ingestion.
      </p>
      <div className="flex items-center gap-2 text-[11px] text-slate-400">
        <Info className="w-3.5 h-3.5" />
        <span>Use only with content you own or have permission to save.</span>
      </div>
      <button
        type="button"
        onClick={onClose}
        className="w-full py-2 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-xs font-semibold text-slate-800 dark:text-white transition-colors"
      >
        Close
      </button>
    </div>
  </div>
);
