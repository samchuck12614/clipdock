import React, { useEffect, useRef, useState } from 'react';
import {
  ArrowDownToLine,
  Check,
  Copy,
  Download,
  FolderOpen,
  HelpCircle,
  Keyboard,
  Maximize2,
  Minimize2,
  Minus,
  Moon,
  RefreshCw,
  Settings,
  Sun,
  X,
} from 'lucide-react';
import { APP_ICON } from '../data/mockCatalog';
import type { ScreenId, WindowState } from '../types/clipdock';

interface TitleBarProps {
  activeScreen: ScreenId;
  windowState: WindowState;
  isDark: boolean;
  totalSpeedMBps: number;
  activeCount: number;
  onToggleMaximize: () => void;
  onMinimize: () => void;
  onCloseWindow: () => void;
  onNavigate: (screen: ScreenId) => void;
  onToggleTheme: () => void;
  onPasteFromClipboard: () => void;
  onOpenFolderExplorer: () => void;
  onExportCsv: () => void;
  onOpenShortcuts: () => void;
  onOpenAbout: () => void;
}

const SCREEN_TITLES: Record<ScreenId, string> = {
  download: 'Download Video',
  playlist: 'Batch Playlist',
  queue: 'Download Queue',
  history: 'Download History',
  settings: 'Preferences',
};

type MenuKey = 'file' | 'edit' | 'view' | 'help' | null;

export const TitleBar: React.FC<TitleBarProps> = ({
  activeScreen,
  windowState,
  isDark,
  totalSpeedMBps,
  activeCount,
  onToggleMaximize,
  onMinimize,
  onCloseWindow,
  onNavigate,
  onToggleTheme,
  onPasteFromClipboard,
  onOpenFolderExplorer,
  onExportCsv,
  onOpenShortcuts,
  onOpenAbout,
}) => {
  const [openMenu, setOpenMenu] = useState<MenuKey>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setOpenMenu(null);
      }
    };
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpenMenu(null);
    };
    window.addEventListener('mousedown', handleClickOutside);
    window.addEventListener('keydown', handleKey);
    return () => {
      window.removeEventListener('mousedown', handleClickOutside);
      window.removeEventListener('keydown', handleKey);
    };
  }, []);

  const closeAndRun = (fn: () => void) => {
    setOpenMenu(null);
    fn();
  };

  return (
    <header
      onDoubleClick={onToggleMaximize}
      className="h-10 shrink-0 flex items-center justify-between pl-3 pr-0 bg-slate-100/95 dark:bg-[#060e20]/95 border-b border-slate-200 dark:border-slate-800/80 select-none z-50"
    >
      {/* Left: App Icon, Title, and Native Desktop Menu Bar */}
      <div className="flex items-center gap-3 min-w-0" ref={menuRef}>
        <div className="flex items-center gap-2 shrink-0">
          <img
            src={APP_ICON}
            alt="ClipDock"
            className="w-5 h-5 rounded object-cover"
            referrerPolicy="no-referrer"
          />
          <span className="text-xs font-semibold tracking-tight text-slate-800 dark:text-[#dae2fd] whitespace-nowrap">
            ClipDock
          </span>
          <span className="text-xs text-slate-400 dark:text-slate-500 hidden sm:inline">
            —
          </span>
          <span className="text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap hidden sm:inline">
            {SCREEN_TITLES[activeScreen]}
          </span>
        </div>

        {/* Native Desktop Menu Triggers */}
        <nav
          aria-label="Application menu"
          className="hidden md:flex items-center gap-0.5 ml-2 relative"
        >
          {/* File Menu */}
          <div className="relative">
            <button
              type="button"
              onClick={() => setOpenMenu(openMenu === 'file' ? null : 'file')}
              className={`px-2.5 py-1 rounded text-xs font-medium transition-colors whitespace-nowrap ${
                openMenu === 'file'
                  ? 'bg-slate-200/80 dark:bg-[#222a3d] text-slate-900 dark:text-white'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-200/60 dark:hover:bg-[#171f33] hover:text-slate-900 dark:hover:text-slate-200'
              }`}
            >
              File
            </button>
            {openMenu === 'file' && (
              <div className="absolute left-0 top-full mt-1 w-56 rounded-lg bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 shadow-xl py-1 z-50">
                <button
                  type="button"
                  onClick={() => closeAndRun(() => onNavigate('download'))}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center justify-between"
                >
                  <span className="flex items-center gap-2">
                    <Download className="w-3.5 h-3.5 text-slate-400" />
                    New Video Download
                  </span>
                  <kbd className="text-[10px] font-mono text-slate-400">Ctrl+1</kbd>
                </button>
                <button
                  type="button"
                  onClick={() => closeAndRun(onOpenFolderExplorer)}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center gap-2"
                >
                  <FolderOpen className="w-3.5 h-3.5 text-slate-400" />
                  Open Downloads Folder
                </button>
                <button
                  type="button"
                  onClick={() => closeAndRun(onExportCsv)}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center gap-2"
                >
                  <ArrowDownToLine className="w-3.5 h-3.5 text-slate-400" />
                  Export History Log (CSV)
                </button>
                <div className="my-1 border-t border-slate-200 dark:border-slate-700/70" />
                <button
                  type="button"
                  onClick={() => closeAndRun(onCloseWindow)}
                  className="w-full px-3 py-1.5 text-left text-xs text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/40 flex items-center justify-between"
                >
                  <span>Minimize to System Tray</span>
                  <kbd className="text-[10px] font-mono opacity-75">Alt+F4</kbd>
                </button>
              </div>
            )}
          </div>

          {/* Edit Menu */}
          <div className="relative">
            <button
              type="button"
              onClick={() => setOpenMenu(openMenu === 'edit' ? null : 'edit')}
              className={`px-2.5 py-1 rounded text-xs font-medium transition-colors whitespace-nowrap ${
                openMenu === 'edit'
                  ? 'bg-slate-200/80 dark:bg-[#222a3d] text-slate-900 dark:text-white'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-200/60 dark:hover:bg-[#171f33] hover:text-slate-900 dark:hover:text-slate-200'
              }`}
            >
              Edit
            </button>
            {openMenu === 'edit' && (
              <div className="absolute left-0 top-full mt-1 w-56 rounded-lg bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 shadow-xl py-1 z-50">
                <button
                  type="button"
                  onClick={() => closeAndRun(onPasteFromClipboard)}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center justify-between"
                >
                  <span className="flex items-center gap-2">
                    <Copy className="w-3.5 h-3.5 text-slate-400" />
                    Paste URL from Clipboard
                  </span>
                  <kbd className="text-[10px] font-mono text-slate-400">Ctrl+V</kbd>
                </button>
                <button
                  type="button"
                  onClick={() => closeAndRun(() => onNavigate('settings'))}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center justify-between"
                >
                  <span className="flex items-center gap-2">
                    <Settings className="w-3.5 h-3.5 text-slate-400" />
                    Preferences
                  </span>
                  <kbd className="text-[10px] font-mono text-slate-400">Ctrl+4</kbd>
                </button>
              </div>
            )}
          </div>

          {/* View Menu */}
          <div className="relative">
            <button
              type="button"
              onClick={() => setOpenMenu(openMenu === 'view' ? null : 'view')}
              className={`px-2.5 py-1 rounded text-xs font-medium transition-colors whitespace-nowrap ${
                openMenu === 'view'
                  ? 'bg-slate-200/80 dark:bg-[#222a3d] text-slate-900 dark:text-white'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-200/60 dark:hover:bg-[#171f33] hover:text-slate-900 dark:hover:text-slate-200'
              }`}
            >
              View
            </button>
            {openMenu === 'view' && (
              <div className="absolute left-0 top-full mt-1 w-56 rounded-lg bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 shadow-xl py-1 z-50">
                <button
                  type="button"
                  onClick={() => closeAndRun(onToggleTheme)}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center justify-between"
                >
                  <span className="flex items-center gap-2">
                    {isDark ? (
                      <Sun className="w-3.5 h-3.5 text-amber-400" />
                    ) : (
                      <Moon className="w-3.5 h-3.5 text-slate-500" />
                    )}
                    Switch to {isDark ? 'Light' : 'Dark'} Mode
                  </span>
                  <kbd className="text-[10px] font-mono text-slate-400">Ctrl+L</kbd>
                </button>
                <button
                  type="button"
                  onClick={() => closeAndRun(onToggleMaximize)}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center justify-between"
                >
                  <span className="flex items-center gap-2">
                    {windowState === 'maximized' ? (
                      <Minimize2 className="w-3.5 h-3.5 text-slate-400" />
                    ) : (
                      <Maximize2 className="w-3.5 h-3.5 text-slate-400" />
                    )}
                    {windowState === 'maximized' ? 'Restore Window Size' : 'Maximize Window'}
                  </span>
                  <span className="text-[10px] text-slate-400">
                    {windowState === 'maximized' ? <Check className="w-3 h-3" /> : ''}
                  </span>
                </button>
                <div className="my-1 border-t border-slate-200 dark:border-slate-700/70" />
                {(['download', 'playlist', 'queue', 'history', 'settings'] as ScreenId[]).map(
                  (id, idx) => (
                    <button
                      key={id}
                      type="button"
                      onClick={() => closeAndRun(() => onNavigate(id))}
                      className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center justify-between"
                    >
                      <span>{SCREEN_TITLES[id]}</span>
                      {idx < 4 && (
                        <kbd className="text-[10px] font-mono text-slate-400">
                          Ctrl+{idx === 1 ? 'P' : idx === 0 ? '1' : idx}
                        </kbd>
                      )}
                    </button>
                  )
                )}
              </div>
            )}
          </div>

          {/* Help Menu */}
          <div className="relative">
            <button
              type="button"
              onClick={() => setOpenMenu(openMenu === 'help' ? null : 'help')}
              className={`px-2.5 py-1 rounded text-xs font-medium transition-colors whitespace-nowrap ${
                openMenu === 'help'
                  ? 'bg-slate-200/80 dark:bg-[#222a3d] text-slate-900 dark:text-white'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-200/60 dark:hover:bg-[#171f33] hover:text-slate-900 dark:hover:text-slate-200'
              }`}
            >
              Help
            </button>
            {openMenu === 'help' && (
              <div className="absolute left-0 top-full mt-1 w-56 rounded-lg bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 shadow-xl py-1 z-50">
                <button
                  type="button"
                  onClick={() => closeAndRun(onOpenShortcuts)}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center gap-2"
                >
                  <Keyboard className="w-3.5 h-3.5 text-slate-400" />
                  Keyboard Shortcuts
                </button>
                <button
                  type="button"
                  onClick={() => closeAndRun(() => onNavigate('settings'))}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center gap-2"
                >
                  <RefreshCw className="w-3.5 h-3.5 text-slate-400" />
                  Check Extraction Engine
                </button>
                <div className="my-1 border-t border-slate-200 dark:border-slate-700/70" />
                <button
                  type="button"
                  onClick={() => closeAndRun(onOpenAbout)}
                  className="w-full px-3 py-1.5 text-left text-xs text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-[#222a3d] flex items-center gap-2"
                >
                  <HelpCircle className="w-3.5 h-3.5 text-slate-400" />
                  About ClipDock Desktop
                </button>
              </div>
            )}
          </div>
        </nav>
      </div>

      {/* Right: Active Transfer Summary + Native Window Controls */}
      <div className="flex items-center gap-2 shrink-0">
        {activeCount > 0 && (
          <button
            type="button"
            onClick={() => onNavigate('queue')}
            className="hidden sm:flex items-center gap-2 px-2.5 py-1 rounded text-xs font-mono tabular-nums text-slate-600 dark:text-slate-300 hover:bg-slate-200/70 dark:hover:bg-[#171f33] transition-colors whitespace-nowrap"
            title="Jump to active download queue"
          >
            <ArrowDownToLine className="w-3.5 h-3.5 text-violet-500 dark:text-violet-400" />
            <span>
              {activeCount} active · {totalSpeedMBps.toFixed(1)} MB/s
            </span>
          </button>
        )}

        {/* Windows-style Window Control Buttons */}
        <div className="flex items-center h-10">
          <button
            type="button"
            aria-label="Minimize window"
            title="Minimize to taskbar"
            onClick={onMinimize}
            className="h-10 w-11 flex items-center justify-center text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-[#222a3d] hover:text-slate-900 dark:hover:text-white transition-colors"
          >
            <Minus className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            aria-label={windowState === 'maximized' ? 'Restore window' : 'Maximize window'}
            title={windowState === 'maximized' ? 'Restore Down' : 'Maximize'}
            onClick={onToggleMaximize}
            className="h-10 w-11 flex items-center justify-center text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-[#222a3d] hover:text-slate-900 dark:hover:text-white transition-colors"
          >
            {windowState === 'maximized' ? (
              <Minimize2 className="w-3.5 h-3.5" />
            ) : (
              <Maximize2 className="w-3.5 h-3.5" />
            )}
          </button>
          <button
            type="button"
            aria-label="Close window"
            title="Minimize to System Tray"
            onClick={onCloseWindow}
            className="h-10 w-11 flex items-center justify-center text-slate-600 dark:text-slate-400 hover:bg-rose-600 hover:text-white transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
