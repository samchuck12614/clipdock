import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { CheckCircle2, Info, X } from 'lucide-react';
import {
  AboutModal,
  FileExplorerModal,
  FolderPickerModal,
  MediaPlayerModal,
  ShortcutsModal,
} from './components/DesktopModals';
import { DownloadScreen } from './components/DownloadScreen';
import { HistoryScreen } from './components/HistoryScreen';
import { PlaylistScreen } from './components/PlaylistScreen';
import { QueueScreen } from './components/QueueScreen';
import { SettingsScreen } from './components/SettingsScreen';
import { Sidebar } from './components/Sidebar';
import { TitleBar } from './components/TitleBar';
import {
  APP_ICON,
  DEFAULT_SETTINGS,
  INITIAL_HISTORY_ITEMS,
  INITIAL_PLAYLIST_TRACKS,
  INITIAL_PLAYLIST_URL,
  INITIAL_QUEUE_ITEMS,
  sanitizeFilename,
} from './data/mockCatalog';
import type {
  AppSettings,
  HistoryItem,
  MediaType,
  PlaylistTrack,
  QueueItem,
  ScreenId,
  ThemeMode,
  ToastItem,
  VideoCandidate,
  WindowState,
} from './types/clipdock';

const SETTINGS_STORAGE_KEY = 'clipdock_desktop_settings_v1';

function loadSavedSettings(): AppSettings {
  try {
    const raw = localStorage.getItem(SETTINGS_STORAGE_KEY);
    if (!raw) return DEFAULT_SETTINGS;
    return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_SETTINGS;
  }
}

export default function App() {
  const [activeScreen, setActiveScreen] = useState<ScreenId>('download');
  const [windowState, setWindowState] = useState<WindowState>('maximized');
  const [settings, setSettings] = useState<AppSettings>(loadSavedSettings);
  const [systemPrefersDark, setSystemPrefersDark] = useState<boolean>(() =>
    typeof window !== 'undefined'
      ? window.matchMedia('(prefers-color-scheme: dark)').matches
      : true
  );

  // Workspace state
  const [clipboardBannerVisible, setClipboardBannerVisible] = useState(true);
  const [detectedClipboardUrl] = useState('https://youtube.com/watch?v=dQw4w9WgXcQ');
  const [playlistUrl, setPlaylistUrl] = useState(INITIAL_PLAYLIST_URL);
  const [playlistTracks, setPlaylistTracks] = useState<PlaylistTrack[]>(INITIAL_PLAYLIST_TRACKS);
  const [queueItems, setQueueItems] = useState<QueueItem[]>(INITIAL_QUEUE_ITEMS);
  const [historyItems, setHistoryItems] = useState<HistoryItem[]>(INITIAL_HISTORY_ITEMS);
  const [freeDiskGB, setFreeDiskGB] = useState(482);
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  // Modals
  const [folderPickerOpen, setFolderPickerOpen] = useState(false);
  const [shortcutsOpen, setShortcutsOpen] = useState(false);
  const [aboutOpen, setAboutOpen] = useState(false);
  const [previewTarget, setPreviewTarget] = useState<{
    title: string;
    thumbnail: string;
    duration: string;
    specs: string;
    filePath: string;
  } | null>(null);
  const [explorerTarget, setExplorerTarget] = useState<{
    filePath: string;
    fileName: string;
    sizeMB: number;
    mediaType: MediaType;
  } | null>(null);

  const historySearchRef = useRef<HTMLInputElement>(null);
  const recordedCompletedIds = useRef<Set<string>>(new Set(['q-4']));

  // Resolve Dark vs Light mode
  const isDark =
    settings.themeMode === 'dark' ||
    (settings.themeMode === 'system' && systemPrefersDark);

  useEffect(() => {
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const listener = (e: MediaQueryListEvent) => setSystemPrefersDark(e.matches);
    mq.addEventListener('change', listener);
    return () => mq.removeEventListener('change', listener);
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) root.classList.add('dark');
    else root.classList.remove('dark');
  }, [isDark]);

  const notify = useCallback(
    (title: string, detail?: string, tone: ToastItem['tone'] = 'info') => {
      const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      setToasts((prev) => [...prev.slice(-2), { id, title, detail, tone }]);
      setTimeout(() => {
        setToasts((prev) => prev.filter((t) => t.id !== id));
      }, 3600);
    },
    []
  );

  // Live concurrent download engine simulation
  useEffect(() => {
    const timer = setInterval(() => {
      setQueueItems((prev) => {
        let activeCount = prev.filter((i) => i.status === 'downloading').length;
        const speedCeiling = settings.speedCapEnabled ? settings.speedCapMBps : 44;

        let changed = false;
        const next = prev.map((item) => {
          // Promote queued items if slots available
          if (item.status === 'queued' && activeCount < settings.maxConcurrent) {
            activeCount += 1;
            changed = true;
            const speed = Math.min(speedCeiling, 14.2);
            return {
              ...item,
              status: 'downloading' as const,
              speedMBps: speed,
              etaSeconds: Math.max(2, Math.round((item.totalMB - item.downloadedMB) / speed)),
            };
          }

          if (item.status === 'downloading') {
            changed = true;
            const perItemCap = settings.speedCapEnabled
              ? Math.max(1.5, speedCeiling / Math.max(1, activeCount))
              : 18 + Math.random() * 8;
            const stepMB = perItemCap * 0.75;
            const newDownloaded = Math.min(item.totalMB, item.downloadedMB + stepMB);
            const pct = Math.min(100, (newDownloaded / item.totalMB) * 100);

            if (newDownloaded >= item.totalMB) {
              return {
                ...item,
                status: 'completed' as const,
                progress: 100,
                downloadedMB: item.totalMB,
                speedMBps: 0,
                etaSeconds: 0,
                completedAt: 'Just now',
                avgSpeedMBps: Number(perItemCap.toFixed(1)),
              };
            }

            return {
              ...item,
              downloadedMB: newDownloaded,
              progress: pct,
              speedMBps: Number(perItemCap.toFixed(1)),
              etaSeconds: Math.max(1, Math.round((item.totalMB - newDownloaded) / perItemCap)),
            };
          }

          return item;
        });

        return changed ? next : prev;
      });
    }, 750);

    return () => clearInterval(timer);
  }, [settings.maxConcurrent, settings.speedCapEnabled, settings.speedCapMBps]);

  // Sync newly completed downloads into History + Disk Space
  useEffect(() => {
    const newlyCompleted = queueItems.filter(
      (item) => item.status === 'completed' && !recordedCompletedIds.current.has(item.id)
    );
    if (newlyCompleted.length === 0) return;

    newlyCompleted.forEach((item) => {
      recordedCompletedIds.current.add(item.id);
      const ext = item.formatLabel.split(' ')[0] || 'MP4';
      const newHistoryEntry: HistoryItem = {
        id: `hist-${item.id}-${Date.now()}`,
        title: item.title,
        url: item.url,
        platform: item.platform,
        mediaType: item.mediaType,
        format: ext,
        resolution: item.qualityBadge,
        codec: item.codecLabel,
        sizeMB: item.totalMB,
        duration: item.duration,
        downloadedAt: 'Just now',
        timestampMs: Date.now(),
        isThisWeek: true,
        filePath: item.filePath,
        thumbnail: item.thumbnail,
      };
      setHistoryItems((prev) => [newHistoryEntry, ...prev]);
      setFreeDiskGB((gb) => Math.max(10, gb - item.totalMB / 1024));
      notify('Download complete', `${item.title}`, 'success');
    });
  }, [queueItems, notify]);

  const activeDownloads = useMemo(
    () => queueItems.filter((i) => i.status === 'downloading'),
    [queueItems]
  );
  const pendingOrActiveCount = useMemo(
    () => queueItems.filter((i) => i.status !== 'completed').length,
    [queueItems]
  );
  const totalSpeedMBps = useMemo(
    () => activeDownloads.reduce((sum, i) => sum + i.speedMBps, 0),
    [activeDownloads]
  );

  // Desktop keyboard shortcuts
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setFolderPickerOpen(false);
        setShortcutsOpen(false);
        setAboutOpen(false);
        setPreviewTarget(null);
        setExplorerTarget(null);
        return;
      }

      if (!(e.ctrlKey || e.metaKey)) return;
      const key = e.key.toLowerCase();

      if (key === '1') {
        e.preventDefault();
        setActiveScreen('download');
      } else if (key === '2') {
        e.preventDefault();
        setActiveScreen('queue');
      } else if (key === '3') {
        e.preventDefault();
        setActiveScreen('history');
      } else if (key === '4') {
        e.preventDefault();
        setActiveScreen('settings');
      } else if (key === 'p') {
        e.preventDefault();
        setActiveScreen('playlist');
      } else if (key === 'f') {
        e.preventDefault();
        setActiveScreen('history');
        setTimeout(() => historySearchRef.current?.focus(), 60);
      } else if (key === 'l') {
        e.preventDefault();
        setSettings((prev) => ({
          ...prev,
          themeMode: isDark ? 'light' : 'dark',
        }));
      }
    };

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isDark]);

  // Actions
  const handleToggleTheme = () => {
    setSettings((prev) => {
      const nextMode: ThemeMode = isDark ? 'light' : 'dark';
      const updated: AppSettings = { ...prev, themeMode: nextMode };
      localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(updated));
      return updated;
    });
  };

  const handleUpdateSettings = (partial: Partial<AppSettings>) => {
    setSettings((prev) => ({ ...prev, ...partial }));
  };

  const handleSaveSettings = () => {
    localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(settings));
    notify('Preferences saved', 'Configuration written to local config.json', 'success');
  };

  const handleResetSettings = () => {
    setSettings(DEFAULT_SETTINGS);
    localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(DEFAULT_SETTINGS));
  };

  const handleStartSingleDownload = (
    video: VideoCandidate,
    qualityLabel: string,
    format: string,
    openQueue: boolean
  ) => {
    const ext = format.toLowerCase();
    const fileName = `${sanitizeFilename(video.title)}.${ext}`;
    const fullPath = `${settings.downloadPath.replace(/\\+$/, '')}\\${fileName}`;
    const isAudio = ext === 'mp3' || ext === 'flac';

    const newItem: QueueItem = {
      id: `q-${Date.now()}`,
      title: video.title,
      url: video.url,
      platform: video.platform,
      formatLabel: `${format} ${qualityLabel.split(' ')[0]}`,
      codecLabel: video.codec,
      qualityBadge: qualityLabel.split(' ')[0],
      duration: video.duration,
      thumbnail: video.thumbnail,
      status: activeDownloads.length < settings.maxConcurrent ? 'downloading' : 'queued',
      progress: 0,
      downloadedMB: 0,
      totalMB: video.sizeMB,
      speedMBps: activeDownloads.length < settings.maxConcurrent ? 18.4 : 0,
      etaSeconds: Math.round(video.sizeMB / 18.4),
      filePath: fullPath,
      mediaType: isAudio ? 'audio' : 'video',
    };

    setQueueItems((prev) => [newItem, ...prev]);
    notify('Added to download queue', `${fileName}`, 'success');
    if (openQueue) setActiveScreen('queue');
  };

  const handleDownloadPlaylistSelected = (tracks: PlaylistTrack[], format: string) => {
    const ext = format.toLowerCase();
    const isAudio = ext === 'mp3' || ext === 'flac';

    const newItems: QueueItem[] = tracks.map((t, idx) => {
      const fileName = `${sanitizeFilename(t.title)}.${ext}`;
      return {
        id: `q-pl-${Date.now()}-${idx}`,
        title: t.title,
        url: t.url,
        platform: t.platform,
        formatLabel: `${format} ${t.quality.split(' ')[0]}`,
        codecLabel: t.codec,
        qualityBadge: t.quality.split(' ')[0],
        duration: t.duration,
        thumbnail: t.thumbnail,
        status:
          activeDownloads.length + idx < settings.maxConcurrent ? 'downloading' : 'queued',
        progress: 0,
        downloadedMB: 0,
        totalMB: t.sizeMB,
        speedMBps: activeDownloads.length + idx < settings.maxConcurrent ? 15.2 : 0,
        etaSeconds: Math.round(t.sizeMB / 15.2),
        filePath: `${settings.downloadPath.replace(/\\+$/, '')}\\${fileName}`,
        mediaType: isAudio ? 'audio' : t.mediaType,
      };
    });

    setQueueItems((prev) => [...newItems, ...prev]);
    notify('Batch queued', `${tracks.length} playlist items added to queue`, 'success');
    setActiveScreen('queue');
  };

  const handleExportCsv = () => {
    const headers = ['Title', 'Platform', 'Type', 'Format', 'Resolution', 'Size (MB)', 'Date', 'Path'];
    const rows = historyItems.map((h) => [
      `"${h.title.replace(/"/g, '""')}"`,
      h.platform,
      h.mediaType,
      h.format,
      `"${h.resolution}"`,
      h.sizeMB,
      `"${h.downloadedAt}"`,
      `"${h.filePath}"`,
    ]);
    const csvContent = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'clipdock-download-history.csv';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    notify('Exported CSV log', `${historyItems.length} history entries saved.`);
  };

  const handlePasteFromClipboard = async () => {
    setActiveScreen('download');
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        notify('Clipboard ready', text);
        return;
      }
    } catch {
      // ignore permission fallback
    }
    notify('Switched to Download', 'Press Ctrl+V in the URL bar to paste a link.');
  };

  const openMediaPlayer = (item: {
    title: string;
    thumbnail: string;
    duration: string;
    specs: string;
    filePath: string;
  }) => {
    setPreviewTarget(item);
  };

  const openFileExplorer = (filePath: string, sizeMB = 1420, mediaType: MediaType = 'video') => {
    const fileName = filePath.split('\\').pop() || 'ClipDock_Media.mp4';
    setExplorerTarget({ filePath, fileName, sizeMB, mediaType });
  };

  // Minimized / Tray Desktop Dock View
  if (windowState === 'minimized' || windowState === 'tray') {
    return (
      <div className="h-screen w-screen bg-slate-200 dark:bg-[#060e20] flex flex-col items-center justify-center p-6 select-none relative">
        <div className="max-w-md w-full rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-700/80 shadow-2xl p-6 text-center flex flex-col items-center gap-4">
          <img
            src={APP_ICON}
            alt="ClipDock"
            className="w-14 h-14 rounded-2xl object-cover shadow-md"
            referrerPolicy="no-referrer"
          />
          <div className="flex flex-col gap-1">
            <h2 className="font-display text-lg font-bold text-slate-900 dark:text-white">
              {windowState === 'tray'
                ? 'ClipDock is running in the System Tray'
                : 'ClipDock Window Minimized'}
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {activeDownloads.length > 0
                ? `${activeDownloads.length} active transfer running at ${totalSpeedMBps.toFixed(1)} MB/s`
                : 'Ready in background for clipboard links and queued downloads.'}
            </p>
          </div>
          <button
            type="button"
            onClick={() => setWindowState('maximized')}
            className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 text-white text-xs font-semibold shadow-sm hover:brightness-110 transition-all"
          >
            Restore ClipDock Window
          </button>
        </div>

        {/* Simulated Windows Taskbar */}
        <div className="fixed bottom-0 inset-x-0 h-12 bg-slate-100/90 dark:bg-[#0b1326]/90 backdrop-blur-xl border-t border-slate-300 dark:border-slate-800 flex items-center justify-center px-4">
          <button
            type="button"
            onClick={() => setWindowState('maximized')}
            className="flex items-center gap-2.5 px-3.5 py-1.5 rounded-lg bg-white dark:bg-[#171f33] border border-slate-300 dark:border-slate-700 shadow-xs hover:bg-slate-50 dark:hover:bg-[#222a3d] transition-colors"
          >
            <img
              src={APP_ICON}
              alt="ClipDock Taskbar"
              className="w-4 h-4 rounded object-cover"
              referrerPolicy="no-referrer"
            />
            <span className="text-xs font-semibold text-slate-800 dark:text-slate-100">
              ClipDock
            </span>
            {activeDownloads.length > 0 && (
              <span className="font-mono text-[11px] text-violet-600 dark:text-violet-300 tabular-nums">
                {totalSpeedMBps.toFixed(1)} MB/s
              </span>
            )}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div
      className={`h-screen w-screen overflow-hidden flex items-center justify-center ${
        windowState === 'windowed'
          ? 'bg-slate-300/80 dark:bg-[#040914] p-4 sm:p-6'
          : 'bg-slate-50 dark:bg-[#0b1326]'
      }`}
    >
      {/* Bounded Desktop Application Window Frame */}
      <div
        className={`flex flex-col overflow-hidden bg-slate-50 dark:bg-[#0b1326] text-slate-900 dark:text-[#dae2fd] transition-all duration-200 ${
          windowState === 'windowed'
            ? 'w-full max-w-[1360px] h-[90vh] rounded-2xl border border-slate-300 dark:border-slate-700/90 shadow-2xl'
            : 'w-full h-full'
        }`}
      >
        {/* Native Desktop Title Bar */}
        <TitleBar
          activeScreen={activeScreen}
          windowState={windowState}
          isDark={isDark}
          totalSpeedMBps={totalSpeedMBps}
          activeCount={activeDownloads.length}
          onToggleMaximize={() =>
            setWindowState((s) => (s === 'maximized' ? 'windowed' : 'maximized'))
          }
          onMinimize={() => setWindowState('minimized')}
          onCloseWindow={() => {
            if (settings.closeToTray) {
              setWindowState('tray');
            } else {
              setWindowState('minimized');
            }
          }}
          onNavigate={setActiveScreen}
          onToggleTheme={handleToggleTheme}
          onPasteFromClipboard={handlePasteFromClipboard}
          onOpenFolderExplorer={() =>
            openFileExplorer(
              `${settings.downloadPath.replace(/\\+$/, '')}\\Aurora_Borealis_4K.mp4`,
              1420,
              'video'
            )
          }
          onExportCsv={handleExportCsv}
          onOpenShortcuts={() => setShortcutsOpen(true)}
          onOpenAbout={() => setAboutOpen(true)}
        />

        {/* Desktop Workspace Split: Sidebar + Internal Scrollable Content Viewport */}
        <div className="flex flex-1 min-h-0 overflow-hidden">
          <Sidebar
            activeScreen={activeScreen}
            queueBadgeCount={pendingOrActiveCount}
            isDark={isDark}
            accentPreset={settings.accentPreset}
            freeDiskGB={freeDiskGB}
            onNavigate={setActiveScreen}
            onToggleTheme={handleToggleTheme}
          />

          <main className="flex-1 min-w-0 overflow-y-auto desktop-scroll p-6 lg:p-8 bg-slate-50 dark:bg-[#0b1326]">
            {activeScreen === 'download' && (
              <DownloadScreen
                accentPreset={settings.accentPreset}
                downloadPath={settings.downloadPath}
                defaultQuality={settings.defaultQuality}
                clipboardBannerVisible={clipboardBannerVisible}
                detectedClipboardUrl={detectedClipboardUrl}
                onDismissBanner={() => setClipboardBannerVisible(false)}
                onPasteDetectedLink={() => {
                  setClipboardBannerVisible(false);
                  notify('Link pasted from clipboard', detectedClipboardUrl);
                }}
                onBrowseFolder={() => setFolderPickerOpen(true)}
                onFetchPlaylist={(url) => {
                  setPlaylistUrl(url);
                  setActiveScreen('playlist');
                  notify('Playlist loaded', `${playlistTracks.length} tracks ready for selection`);
                }}
                onStartDownload={handleStartSingleDownload}
                onOpenPreview={(video) =>
                  openMediaPlayer({
                    title: video.title,
                    thumbnail: video.thumbnail,
                    duration: video.duration,
                    specs: `${video.platform} · ${video.maxResolution} · ${video.codec}`,
                    filePath: `${settings.downloadPath}\\${sanitizeFilename(video.title)}.mp4`,
                  })
                }
                onNotify={(title, detail) => notify(title, detail)}
              />
            )}

            {activeScreen === 'playlist' && (
              <PlaylistScreen
                accentPreset={settings.accentPreset}
                playlistUrl={playlistUrl}
                tracks={playlistTracks}
                downloadPath={settings.downloadPath}
                onChangeUrl={setPlaylistUrl}
                onToggleTrack={(id) =>
                  setPlaylistTracks((prev) =>
                    prev.map((t) => (t.id === id ? { ...t, selected: !t.selected } : t))
                  )
                }
                onSetAllSelected={(selected) =>
                  setPlaylistTracks((prev) => prev.map((t) => ({ ...t, selected })))
                }
                onUpdateTrackQuality={(id, quality) =>
                  setPlaylistTracks((prev) =>
                    prev.map((t) => (t.id === id ? { ...t, quality } : t))
                  )
                }
                onApplyGlobalPreset={(quality, format) => {
                  setPlaylistTracks((prev) =>
                    prev.map((t) =>
                      t.selected
                        ? {
                            ...t,
                            quality,
                            mediaType: format === 'MP3' ? 'audio' : t.mediaType,
                          }
                        : t
                    )
                  );
                  notify('Preset applied', `Updated selected tracks to ${quality} (${format})`);
                }}
                onBrowseFolder={() => setFolderPickerOpen(true)}
                onBackToDownload={() => setActiveScreen('download')}
                onDownloadSelected={handleDownloadPlaylistSelected}
                onNotify={(title, detail) => notify(title, detail)}
              />
            )}

            {activeScreen === 'queue' && (
              <QueueScreen
                accentPreset={settings.accentPreset}
                items={queueItems}
                maxConcurrent={settings.maxConcurrent}
                speedCapEnabled={settings.speedCapEnabled}
                speedCapMBps={settings.speedCapMBps}
                freeDiskGB={freeDiskGB}
                onPauseItem={(id) =>
                  setQueueItems((prev) =>
                    prev.map((i) =>
                      i.id === id ? { ...i, status: 'paused', speedMBps: 0 } : i
                    )
                  )
                }
                onResumeItem={(id) =>
                  setQueueItems((prev) =>
                    prev.map((i) =>
                      i.id === id
                        ? {
                            ...i,
                            status:
                              activeDownloads.length < settings.maxConcurrent
                                ? 'downloading'
                                : 'queued',
                          }
                        : i
                    )
                  )
                }
                onStartNow={(id) =>
                  setQueueItems((prev) =>
                    prev.map((i) =>
                      i.id === id
                        ? {
                            ...i,
                            status: 'downloading',
                            speedMBps: 19.2,
                            etaSeconds: Math.max(2, Math.round((i.totalMB - i.downloadedMB) / 19.2)),
                          }
                        : i
                    )
                  )
                }
                onRemoveItem={(id) =>
                  setQueueItems((prev) => prev.filter((i) => i.id !== id))
                }
                onPauseAll={() =>
                  setQueueItems((prev) =>
                    prev.map((i) =>
                      i.status === 'downloading' || i.status === 'queued'
                        ? { ...i, status: 'paused', speedMBps: 0 }
                        : i
                    )
                  )
                }
                onResumeAll={() =>
                  setQueueItems((prev) =>
                    prev.map((i) =>
                      i.status === 'paused' ? { ...i, status: 'queued' } : i
                    )
                  )
                }
                onClearCompleted={() =>
                  setQueueItems((prev) => prev.filter((i) => i.status !== 'completed'))
                }
                onOpenFile={(item) =>
                  openMediaPlayer({
                    title: item.title,
                    thumbnail: item.thumbnail,
                    duration: item.duration,
                    specs: `${item.platform} · ${item.formatLabel} · ${item.codecLabel}`,
                    filePath: item.filePath,
                  })
                }
                onShowInFolder={(item) =>
                  openFileExplorer(item.filePath, item.totalMB, item.mediaType)
                }
                onGoToDownload={() => setActiveScreen('download')}
                onGoToSettings={() => setActiveScreen('settings')}
              />
            )}

            {activeScreen === 'history' && (
              <HistoryScreen
                accentPreset={settings.accentPreset}
                items={historyItems}
                freeDiskGB={freeDiskGB}
                downloadPath={settings.downloadPath}
                searchInputRef={historySearchRef}
                onOpenFile={(item) =>
                  openMediaPlayer({
                    title: item.title,
                    thumbnail: item.thumbnail,
                    duration: item.duration,
                    specs: `${item.platform} · ${item.format} · ${item.resolution}`,
                    filePath: item.filePath,
                  })
                }
                onShowInFolder={(item) =>
                  openFileExplorer(item.filePath, item.sizeMB, item.mediaType)
                }
                onRedownload={(item) => {
                  const requeued: QueueItem = {
                    id: `q-re-${Date.now()}`,
                    title: item.title,
                    url: item.url,
                    platform: item.platform,
                    formatLabel: `${item.format} ${item.resolution.split(' ')[0]}`,
                    codecLabel: item.codec,
                    qualityBadge: item.resolution.split(' ')[0],
                    duration: item.duration,
                    thumbnail: item.thumbnail,
                    status: 'downloading',
                    progress: 0,
                    downloadedMB: 0,
                    totalMB: item.sizeMB,
                    speedMBps: 16.5,
                    etaSeconds: Math.round(item.sizeMB / 16.5),
                    filePath: item.filePath,
                    mediaType: item.mediaType,
                  };
                  setQueueItems((prev) => [requeued, ...prev]);
                  notify('Re-queued download', item.title, 'success');
                  setActiveScreen('queue');
                }}
                onDeleteItem={(id) => {
                  setHistoryItems((prev) => prev.filter((i) => i.id !== id));
                  notify('Removed entry', 'Record cleared from local history');
                }}
                onClearHistory={() => {
                  setHistoryItems([]);
                  notify('History cleared', 'All local history records removed');
                }}
                onExportCsv={handleExportCsv}
                onGoToDownload={() => setActiveScreen('download')}
              />
            )}

            {activeScreen === 'settings' && (
              <SettingsScreen
                settings={settings}
                onUpdateSettings={handleUpdateSettings}
                onResetDefaults={handleResetSettings}
                onSaveSettings={handleSaveSettings}
                onBrowseFolder={() => setFolderPickerOpen(true)}
                onOpenFolderExplorer={() =>
                  openFileExplorer(
                    `${settings.downloadPath.replace(/\\+$/, '')}\\Aurora_Borealis_4K.mp4`,
                    1420,
                    'video'
                  )
                }
                onNotify={(title, detail) => notify(title, detail)}
              />
            )}
          </main>
        </div>

        {/* Desktop Toast Notifications inside App Frame */}
        {toasts.length > 0 && (
          <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm pointer-events-none">
            {toasts.map((toast) => (
              <div
                key={toast.id}
                className="pointer-events-auto rounded-xl bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 shadow-xl px-4 py-3 flex items-start gap-3"
              >
                {toast.tone === 'success' ? (
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                ) : (
                  <Info className="w-4 h-4 text-violet-500 shrink-0 mt-0.5" />
                )}
                <div className="flex flex-col gap-0.5 min-w-0 flex-1">
                  <span className="text-xs font-semibold text-slate-900 dark:text-white">
                    {toast.title}
                  </span>
                  {toast.detail && (
                    <span className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                      {toast.detail}
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => setToasts((prev) => prev.filter((t) => t.id !== toast.id))}
                  className="text-slate-400 hover:text-slate-700 dark:hover:text-white shrink-0"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Native-Style Modals */}
        {folderPickerOpen && (
          <FolderPickerModal
            currentPath={settings.downloadPath}
            accentPreset={settings.accentPreset}
            onSelect={(newPath) => {
              const updated = { ...settings, downloadPath: newPath };
              setSettings(updated);
              localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(updated));
              notify('Output folder updated', newPath, 'success');
            }}
            onClose={() => setFolderPickerOpen(false)}
          />
        )}

        {explorerTarget && (
          <FileExplorerModal
            filePath={explorerTarget.filePath}
            fileName={explorerTarget.fileName}
            sizeMB={explorerTarget.sizeMB}
            mediaType={explorerTarget.mediaType}
            accentPreset={settings.accentPreset}
            onOpenFile={() =>
              openMediaPlayer({
                title: explorerTarget.fileName,
                thumbnail:
                  historyItems[0]?.thumbnail || queueItems[0]?.thumbnail || APP_ICON,
                duration: '14:28',
                specs: `${explorerTarget.mediaType.toUpperCase()} · Saved locally`,
                filePath: explorerTarget.filePath,
              })
            }
            onClose={() => setExplorerTarget(null)}
          />
        )}

        {previewTarget && (
          <MediaPlayerModal
            title={previewTarget.title}
            thumbnail={previewTarget.thumbnail}
            duration={previewTarget.duration}
            specs={previewTarget.specs}
            filePath={previewTarget.filePath}
            accentPreset={settings.accentPreset}
            onClose={() => setPreviewTarget(null)}
          />
        )}

        {shortcutsOpen && <ShortcutsModal onClose={() => setShortcutsOpen(false)} />}
        {aboutOpen && <AboutModal onClose={() => setAboutOpen(false)} />}
      </div>
    </div>
  );
}
