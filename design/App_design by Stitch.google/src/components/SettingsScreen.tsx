import React, { useState } from 'react';
import {
  CheckCircle2,
  Folder,
  FolderOpen,
  Monitor,
  Moon,
  Palette,
  RefreshCw,
  RotateCcw,
  Sliders,
  Sun,
  Terminal,
  Zap,
} from 'lucide-react';
import { DEFAULT_SETTINGS } from '../data/mockCatalog';
import type { AccentPreset, AppSettings, ThemeMode } from '../types/clipdock';
import { ACCENT_THEMES } from '../utils/accentStyles';

interface SettingsScreenProps {
  settings: AppSettings;
  onUpdateSettings: (partial: Partial<AppSettings>) => void;
  onResetDefaults: () => void;
  onSaveSettings: () => void;
  onBrowseFolder: () => void;
  onOpenFolderExplorer: () => void;
  onNotify: (title: string, detail?: string) => void;
}

const TEMPLATE_TAGS = ['%(title)s', '%(uploader)s', '%(upload_date)s', '%(resolution)s', '%(id)s'];

export const SettingsScreen: React.FC<SettingsScreenProps> = ({
  settings,
  onUpdateSettings,
  onResetDefaults,
  onSaveSettings,
  onBrowseFolder,
  onOpenFolderExplorer,
  onNotify,
}) => {
  const accent = ACCENT_THEMES[settings.accentPreset];
  const [checkingUpdate, setCheckingUpdate] = useState(false);
  const [lastCheckedLabel, setLastCheckedLabel] = useState('Today at 2:15 PM');

  const previewFilename = settings.filenameTemplate
    .replace('%(title)s', 'Aurora Borealis & Alpine Lakes')
    .replace('%(uploader)s', 'EarthScape')
    .replace('%(upload_date)s', '2026-12-01')
    .replace('%(resolution)s', '2160p')
    .replace('%(id)s', '4k-aurora')
    .replace('%(ext)s', 'mp4');

  const handleCheckUpdates = () => {
    setCheckingUpdate(true);
    setTimeout(() => {
      setCheckingUpdate(false);
      setLastCheckedLabel('Just now');
      onNotify('Extraction engine up to date', 'yt-dlp v2026.11.08 · FFmpeg 7.0 verified');
    }, 850);
  };

  const concurrentLabels: Record<number, string> = {
    1: '1 Active Download (Low Bandwidth)',
    2: '2 Active Downloads (Recommended)',
    3: '3 Active Downloads (High Throughput)',
    4: '4 Active Downloads (Aggressive)',
    5: '5 Active Downloads (Gigabit Max)',
  };

  return (
    <div className="w-full max-w-5xl mx-auto flex flex-col gap-5 pb-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex flex-col gap-1">
          <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-[#dae2fd]">
            Preferences
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Configure local storage paths, window appearance, download concurrency, and engine updates.
          </p>
        </div>

        <div className="flex items-center gap-2 self-start sm:self-auto">
          <button
            type="button"
            onClick={() => {
              onResetDefaults();
              onNotify('Preferences reset', 'Restored ClipDock default configuration.');
            }}
            className="px-3.5 py-2 rounded-xl bg-white dark:bg-[#171f33] border border-slate-200 dark:border-slate-700/80 hover:bg-slate-50 dark:hover:bg-[#222a3d] text-xs font-medium text-slate-700 dark:text-slate-200 flex items-center gap-1.5 whitespace-nowrap transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Reset to Defaults
          </button>
          <button
            type="button"
            onClick={onSaveSettings}
            className={`px-4 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 whitespace-nowrap transition-all ${accent.gradientBg}`}
          >
            <CheckCircle2 className="w-4 h-4" />
            Save Changes
          </button>
        </div>
      </div>

      {/* Section 1: General & Storage */}
      <section className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-5 sm:p-6 flex flex-col gap-5">
        <div className="flex items-center gap-2.5">
          <Sliders className={`w-4 h-4 ${accent.text}`} />
          <div>
            <h2 className="font-display text-base font-semibold text-slate-900 dark:text-white">
              General &amp; Local Storage
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Default output folder, preferred quality, and filename mask template.
            </p>
          </div>
        </div>

        {/* Default Storage Path */}
        <div className="flex flex-col gap-2 pt-2 border-t border-slate-100 dark:border-slate-800/80">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <span className="text-xs font-semibold text-slate-800 dark:text-slate-200 block">
                Default Download Directory
              </span>
              <span className="text-xs text-slate-500 dark:text-slate-400">
                Subfolders are created automatically for batch playlists.
              </span>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <button
                type="button"
                onClick={onBrowseFolder}
                className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-xs font-medium text-slate-800 dark:text-slate-100 flex items-center gap-1.5 transition-colors"
              >
                <FolderOpen className="w-3.5 h-3.5" />
                Browse...
              </button>
              <button
                type="button"
                onClick={onOpenFolderExplorer}
                title="Open in File Explorer"
                className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-xs font-medium text-slate-700 dark:text-slate-200 transition-colors"
              >
                Open Folder
              </button>
            </div>
          </div>

          <div className="flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 font-mono text-xs text-slate-700 dark:text-slate-200">
            <Folder className="w-4 h-4 text-slate-400 shrink-0" />
            <span className="truncate select-all">{settings.downloadPath}</span>
          </div>
        </div>

        {/* Quality & Filename Mask */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-slate-100 dark:border-slate-800/80">
          <div className="flex flex-col gap-2">
            <label
              htmlFor="default-quality-setting"
              className="text-xs font-semibold text-slate-800 dark:text-slate-200"
            >
              Default Stream Quality
            </label>
            <select
              id="default-quality-setting"
              value={settings.defaultQuality}
              onChange={(e) => onUpdateSettings({ defaultQuality: e.target.value })}
              className="w-full h-10 px-3 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-900 dark:text-slate-100 focus:outline-none cursor-pointer"
            >
              <option value="4k">Best Available (Up to 4K 60fps)</option>
              <option value="1440p">1440p (Quad HD)</option>
              <option value="1080p">1080p (Full HD 60fps)</option>
              <option value="720p">720p (Standard HD)</option>
              <option value="mp3_320">Audio Only · MP3 320 kbps</option>
              <option value="flac">Audio Only · FLAC Lossless</option>
            </select>
            <span className="text-[11px] text-slate-500 dark:text-slate-400">
              Prefers native stream muxing without quality loss.
            </span>
          </div>

          <div className="flex flex-col gap-2">
            <label
              htmlFor="filename-template"
              className="text-xs font-semibold text-slate-800 dark:text-slate-200"
            >
              Filename Mask Template
            </label>
            <input
              id="filename-template"
              type="text"
              value={settings.filenameTemplate}
              onChange={(e) => onUpdateSettings({ filenameTemplate: e.target.value })}
              className="w-full h-10 px-3 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 font-mono text-xs text-slate-900 dark:text-slate-100 focus:outline-none focus:border-violet-500"
            />
            <div className="flex flex-wrap items-center gap-1.5">
              {TEMPLATE_TAGS.map((tag) => (
                <button
                  key={tag}
                  type="button"
                  onClick={() =>
                    onUpdateSettings({
                      filenameTemplate: `${settings.filenameTemplate} ${tag}`.trim(),
                    })
                  }
                  className="px-2 py-0.5 rounded bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] font-mono text-[11px] text-slate-700 dark:text-slate-300 transition-colors"
                >
                  {tag}
                </button>
              ))}
            </div>
            <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
              Preview: <span className="font-mono text-amber-600 dark:text-amber-400">{previewFilename}</span>
            </div>
          </div>
        </div>
      </section>

      {/* Section 2: Appearance & Desktop Window Behavior */}
      <section className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-5 sm:p-6 flex flex-col gap-5">
        <div className="flex items-center gap-2.5">
          <Palette className={`w-4 h-4 ${accent.text}`} />
          <div>
            <h2 className="font-display text-base font-semibold text-slate-900 dark:text-white">
              Appearance &amp; Desktop Window
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Theme mode, accent palette, translucent materials, and system tray behavior.
            </p>
          </div>
        </div>

        {/* Theme Mode */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 border-t border-slate-100 dark:border-slate-800/80">
          {(
            [
              {
                id: 'system',
                label: 'System Default',
                desc: 'Match OS preference',
                icon: <Monitor className="w-4 h-4" />,
              },
              {
                id: 'dark',
                label: 'Dark Mode',
                desc: 'Low-glare obsidian',
                icon: <Moon className="w-4 h-4" />,
              },
              {
                id: 'light',
                label: 'Light Mode',
                desc: 'Crisp daylight surface',
                icon: <Sun className="w-4 h-4" />,
              },
            ] as { id: ThemeMode; label: string; desc: string; icon: React.ReactNode }[]
          ).map((mode) => {
            const active = settings.themeMode === mode.id;
            return (
              <label
                key={mode.id}
                className={`cursor-pointer flex items-center justify-between p-3.5 rounded-xl border transition-all ${
                  active
                    ? 'bg-slate-50 dark:bg-[#222a3d] border-violet-500 dark:border-violet-400'
                    : 'bg-white dark:bg-[#0b1326] border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
                }`}
              >
                <div className="flex items-center gap-3">
                  <span className={active ? accent.text : 'text-slate-400'}>{mode.icon}</span>
                  <div className="flex flex-col">
                    <span className="text-xs font-semibold text-slate-900 dark:text-white">
                      {mode.label}
                    </span>
                    <span className="text-[11px] text-slate-500 dark:text-slate-400">
                      {mode.desc}
                    </span>
                  </div>
                </div>
                <input
                  type="radio"
                  name="theme-mode"
                  value={mode.id}
                  checked={active}
                  onChange={() => onUpdateSettings({ themeMode: mode.id })}
                  className="accent-violet-600 w-4 h-4 cursor-pointer"
                />
              </label>
            );
          })}
        </div>

        {/* Accent Swatches & Tray Behavior */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-slate-100 dark:border-slate-800/80">
          <div className="flex flex-col gap-2.5">
            <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">
              Accent Palette
            </span>
            <div className="flex items-center gap-3">
              {(['violet', 'cobalt', 'emerald', 'amber'] as AccentPreset[]).map((preset) => {
                const info = ACCENT_THEMES[preset];
                const selected = settings.accentPreset === preset;
                return (
                  <button
                    key={preset}
                    type="button"
                    title={info.label}
                    aria-label={info.label}
                    onClick={() => onUpdateSettings({ accentPreset: preset })}
                    className={`w-8 h-8 rounded-full ${info.swatchClass} transition-transform ${
                      selected
                        ? 'scale-110 ring-2 ring-offset-2 ring-slate-900 dark:ring-white dark:ring-offset-[#131b2e]'
                        : 'hover:scale-105 opacity-80 hover:opacity-100'
                    }`}
                  />
                );
              })}
              <span className="text-xs text-slate-500 dark:text-slate-400 ml-1">
                {accent.label}
              </span>
            </div>
          </div>

          <div className="flex items-center justify-between gap-4">
            <div>
              <span className="text-xs font-semibold text-slate-800 dark:text-slate-200 block">
                Minimize to System Tray on Close
              </span>
              <span className="text-[11px] text-slate-500 dark:text-slate-400">
                Keep active downloads running in background when window closes.
              </span>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={settings.closeToTray}
              onClick={() => onUpdateSettings({ closeToTray: !settings.closeToTray })}
              className={`w-11 h-6 rounded-full p-0.5 flex items-center transition-colors shrink-0 ${
                settings.closeToTray ? `${accent.solidBg} justify-end` : 'bg-slate-300 dark:bg-[#222a3d] justify-start'
              }`}
            >
              <span className="w-5 h-5 rounded-full bg-white shadow-sm" />
            </button>
          </div>
        </div>
      </section>

      {/* Section 3: Downloads & Network Pipeline */}
      <section className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-5 sm:p-6 flex flex-col gap-5">
        <div className="flex items-center gap-2.5">
          <Zap className={`w-4 h-4 ${accent.text}`} />
          <div>
            <h2 className="font-display text-base font-semibold text-slate-900 dark:text-white">
              Downloads &amp; Network Pipeline
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Concurrent transfer slots, browser cookie authentication, and bandwidth throttling.
            </p>
          </div>
        </div>

        {/* Concurrent Slider */}
        <div className="flex flex-col gap-2 pt-2 border-t border-slate-100 dark:border-slate-800/80">
          <div className="flex items-center justify-between">
            <label
              htmlFor="concurrent-slider"
              className="text-xs font-semibold text-slate-800 dark:text-slate-200"
            >
              Concurrent Active Downloads
            </label>
            <span className={`font-mono text-xs font-medium ${accent.text}`}>
              {concurrentLabels[settings.maxConcurrent]}
            </span>
          </div>
          <input
            id="concurrent-slider"
            type="range"
            min={1}
            max={5}
            step={1}
            value={settings.maxConcurrent}
            onChange={(e) => onUpdateSettings({ maxConcurrent: Number(e.target.value) })}
            className="w-full accent-violet-600 cursor-pointer"
          />
          <div className="flex justify-between font-mono text-[11px] text-slate-400">
            <span>1</span>
            <span>2</span>
            <span>3</span>
            <span>4</span>
            <span>5</span>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-slate-100 dark:border-slate-800/80">
          <div className="flex flex-col gap-2">
            <label
              htmlFor="browser-cookies"
              className="text-xs font-semibold text-slate-800 dark:text-slate-200"
            >
              Import Cookies from Browser
            </label>
            <select
              id="browser-cookies"
              value={settings.browserCookies}
              onChange={(e) => onUpdateSettings({ browserCookies: e.target.value })}
              className="w-full h-10 px-3 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-900 dark:text-slate-100 focus:outline-none cursor-pointer"
            >
              <option>None (Anonymous Ingestion)</option>
              <option>Chrome (Default Profile)</option>
              <option>Mozilla Firefox</option>
              <option>Brave Browser</option>
              <option>Microsoft Edge</option>
            </select>
            <span className="text-[11px] text-slate-500 dark:text-slate-400">
              Authenticates member-only or age-restricted streams locally.
            </span>
          </div>

          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <label
                htmlFor="speed-cap-input"
                className="text-xs font-semibold text-slate-800 dark:text-slate-200"
              >
                Bandwidth Speed Cap
              </label>
              <button
                type="button"
                role="switch"
                aria-checked={settings.speedCapEnabled}
                onClick={() =>
                  onUpdateSettings({ speedCapEnabled: !settings.speedCapEnabled })
                }
                className={`w-10 h-5 rounded-full p-0.5 flex items-center transition-colors ${
                  settings.speedCapEnabled
                    ? `${accent.solidBg} justify-end`
                    : 'bg-slate-300 dark:bg-[#222a3d] justify-start'
                }`}
              >
                <span className="w-4 h-4 rounded-full bg-white shadow-sm" />
              </button>
            </div>
            <div className="flex items-center gap-2">
              <input
                id="speed-cap-input"
                type="number"
                min={1}
                max={250}
                disabled={!settings.speedCapEnabled}
                value={settings.speedCapEnabled ? settings.speedCapMBps : ''}
                placeholder="Unlimited"
                onChange={(e) =>
                  onUpdateSettings({
                    speedCapMBps: Math.max(1, Number(e.target.value) || DEFAULT_SETTINGS.speedCapMBps),
                  })
                }
                className="w-full h-10 px-3 rounded-xl bg-slate-50 dark:bg-[#0b1326] border border-slate-200 dark:border-slate-700 font-mono text-xs text-slate-900 dark:text-slate-100 disabled:opacity-50 focus:outline-none"
              />
              <span className="font-mono text-xs text-slate-500 shrink-0">MB/s</span>
            </div>
          </div>
        </div>
      </section>

      {/* Section 4: Extraction Engine & Updates */}
      <section className="rounded-2xl bg-white dark:bg-[#131b2e] border border-slate-200 dark:border-slate-800 p-5 sm:p-6 flex flex-col gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Terminal className={`w-5 h-5 ${accent.text} shrink-0`} />
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-semibold text-slate-900 dark:text-white">
                  yt-dlp Core v2026.11.08 · FFmpeg 7.0
                </span>
                <span className="text-xs font-medium text-emerald-600 dark:text-emerald-400">
                  Up to date
                </span>
              </div>
              <span className="text-xs text-slate-500 dark:text-slate-400">
                Last checked: {lastCheckedLabel}
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={handleCheckUpdates}
            disabled={checkingUpdate}
            className="px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-[#222a3d] hover:bg-slate-200 dark:hover:bg-[#2d3449] text-xs font-medium text-slate-800 dark:text-slate-100 flex items-center gap-1.5 self-start sm:self-auto whitespace-nowrap transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${checkingUpdate ? 'animate-spin' : ''}`} />
            {checkingUpdate ? 'Checking...' : 'Check for Updates'}
          </button>
        </div>

        <div className="pt-3 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between gap-4">
          <div>
            <span className="text-xs font-semibold text-slate-800 dark:text-slate-200 block">
              Auto-update extraction binary on startup
            </span>
            <span className="text-[11px] text-slate-500 dark:text-slate-400">
              Keeps platform stream parsers compatible automatically.
            </span>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={settings.autoUpdateEngine}
            onClick={() => onUpdateSettings({ autoUpdateEngine: !settings.autoUpdateEngine })}
            className={`w-11 h-6 rounded-full p-0.5 flex items-center transition-colors shrink-0 ${
              settings.autoUpdateEngine
                ? `${accent.solidBg} justify-end`
                : 'bg-slate-300 dark:bg-[#222a3d] justify-start'
            }`}
          >
            <span className="w-5 h-5 rounded-full bg-white shadow-sm" />
          </button>
        </div>
      </section>
    </div>
  );
};
