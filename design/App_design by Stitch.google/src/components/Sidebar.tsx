import React from 'react';
import {
  Download,
  HardDrive,
  History,
  ListVideo,
  Moon,
  Settings,
  Sun,
} from 'lucide-react';
import { APP_ICON } from '../data/mockCatalog';
import type { AccentPreset, ScreenId } from '../types/clipdock';
import { ACCENT_THEMES } from '../utils/accentStyles';

interface SidebarProps {
  activeScreen: ScreenId;
  queueBadgeCount: number;
  isDark: boolean;
  accentPreset: AccentPreset;
  freeDiskGB: number;
  onNavigate: (screen: ScreenId) => void;
  onToggleTheme: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeScreen,
  queueBadgeCount,
  isDark,
  accentPreset,
  freeDiskGB,
  onNavigate,
  onToggleTheme,
}) => {
  const accent = ACCENT_THEMES[accentPreset];

  const navItems: {
    id: ScreenId;
    label: string;
    icon: React.ReactNode;
    badge?: number;
    dataPath: string;
  }[] = [
    {
      id: 'download',
      label: 'Download',
      icon: <Download className="w-[18px] h-[18px] shrink-0" />,
      dataPath: 'download',
    },
    {
      id: 'playlist',
      label: 'Playlist',
      icon: <ListVideo className="w-[18px] h-[18px] shrink-0" />,
      dataPath: 'playlist',
    },
    {
      id: 'queue',
      label: 'Queue',
      icon: <span className="inline-flex items-center justify-center w-[18px] h-[18px] shrink-0"><svg viewBox="0 0 24 24" className="w-[18px] h-[18px]" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M5 22h14"/><path d="M5 2h14"/><path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.828V22"/><path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2"/></svg></span>,
      badge: queueBadgeCount,
      dataPath: 'queue',
    },
    {
      id: 'history',
      label: 'History',
      icon: <History className="w-[18px] h-[18px] shrink-0" />,
      dataPath: 'history',
    },
    {
      id: 'settings',
      label: 'Settings',
      icon: <Settings className="w-[18px] h-[18px] shrink-0" />,
      dataPath: 'settings',
    },
  ];

  const usedPct = Math.min(92, Math.max(10, Math.round(((1000 - freeDiskGB) / 1000) * 100)));

  return (
    <aside className="w-60 shrink-0 flex flex-col justify-between p-4 bg-white/95 dark:bg-[#131b2e]/95 border-r border-slate-200 dark:border-slate-800/80 select-none">
      {/* Top Brand & Primary Navigation */}
      <div className="flex flex-col gap-6">
        <div className="flex items-center gap-3 px-1">
          <img
            src={APP_ICON}
            alt="ClipDock Icon"
            className="w-9 h-9 rounded-xl object-cover shadow-sm"
            referrerPolicy="no-referrer"
          />
          <div className="flex flex-col">
            <span className="font-display text-base font-bold tracking-tight text-slate-900 dark:text-[#dae2fd] whitespace-nowrap">
              ClipDock
            </span>
            <span className="text-[11px] text-slate-500 dark:text-slate-400 whitespace-nowrap">
              Desktop Studio
            </span>
          </div>
        </div>

        <nav className="flex flex-col gap-1" aria-label="Workspace views">
          {navItems.map((item) => {
            const isActive = activeScreen === item.id;
            return (
              <a
                key={item.id}
                href={`#${item.id}`}
                data-path={item.dataPath}
                aria-current={isActive ? 'page' : undefined}
                onClick={(e) => {
                  e.preventDefault();
                  onNavigate(item.id);
                }}
                className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm transition-all whitespace-nowrap shrink-0 ${
                  isActive
                    ? `${accent.gradientBg} font-semibold`
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-[#222a3d] hover:text-slate-900 dark:hover:text-slate-100 font-medium'
                }`}
              >
                <span className="flex items-center gap-3 min-w-0">
                  {item.icon}
                  <span className="truncate">{item.label}</span>
                </span>
                {typeof item.badge === 'number' && item.badge > 0 && (
                  <span
                    className={`font-mono text-xs tabular-nums px-1.5 py-0.5 rounded-md ${
                      isActive
                        ? 'bg-white/20 text-white'
                        : 'bg-slate-100 dark:bg-[#222a3d] text-slate-700 dark:text-slate-300'
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </a>
            );
          })}
        </nav>
      </div>

      {/* Bottom Desktop Utility Dock */}
      <div className="flex flex-col gap-3 pt-4 border-t border-slate-200 dark:border-slate-800/80">
        {/* Local Disk Space Indicator */}
        <div className="px-2.5 py-2 rounded-xl bg-slate-50 dark:bg-[#171f33] border border-slate-200/80 dark:border-slate-800/80 flex flex-col gap-1.5">
          <div className="flex items-center justify-between text-xs">
            <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300 font-medium">
              <HardDrive className="w-3.5 h-3.5 text-slate-400" />
              Local Disk (C:)
            </span>
            <span className="font-mono text-[11px] tabular-nums text-slate-500 dark:text-slate-400">
              {freeDiskGB.toFixed(0)} GB free
            </span>
          </div>
          <div className="w-full h-1.5 rounded-full bg-slate-200 dark:bg-[#060e20] overflow-hidden">
            <div
              className={`h-full rounded-full ${accent.progressFill}`}
              style={{ width: `${usedPct}%` }}
            />
          </div>
        </div>

        {/* Light / Dark Mode Switch */}
        <button
          type="button"
          onClick={onToggleTheme}
          aria-label={`Switch to ${isDark ? 'Light' : 'Dark'} Mode`}
          className="flex items-center justify-between px-3 py-2 rounded-xl bg-slate-50 dark:bg-[#171f33] border border-slate-200/80 dark:border-slate-800/80 hover:bg-slate-100 dark:hover:bg-[#222a3d] transition-colors cursor-pointer"
        >
          <span className="text-xs font-medium text-slate-700 dark:text-slate-300 flex items-center gap-2 whitespace-nowrap">
            {isDark ? (
              <Moon className="w-3.5 h-3.5 text-violet-400" />
            ) : (
              <Sun className="w-3.5 h-3.5 text-amber-500" />
            )}
            {isDark ? 'Dark Mode' : 'Light Mode'}
          </span>
          <div
            className={`w-8 h-4 rounded-full p-0.5 flex items-center transition-colors ${
              isDark ? 'bg-violet-600 justify-end' : 'bg-slate-300 justify-start'
            }`}
          >
            <div className="w-3 h-3 rounded-full bg-white shadow-sm" />
          </div>
        </button>

        {/* Version / Author */}
        <div className="flex items-center justify-between px-1 text-[11px] text-slate-500 dark:text-slate-500">
          <span className="font-mono tabular-nums">v1.0.0</span>
          <span>Desktop Build</span>
        </div>
      </div>
    </aside>
  );
};
