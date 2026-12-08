export type ScreenId = 'download' | 'playlist' | 'queue' | 'history' | 'settings';

export type ThemeMode = 'dark' | 'light' | 'system';

export type AccentPreset = 'violet' | 'cobalt' | 'emerald' | 'amber';

export type WindowState = 'maximized' | 'windowed' | 'minimized' | 'tray';

export type MediaType = 'video' | 'audio';

export type QueueStatus = 'downloading' | 'paused' | 'queued' | 'completed';

export interface VideoCandidate {
  id: string;
  url: string;
  title: string;
  creator: string;
  verified: boolean;
  platform: 'YouTube' | 'Vimeo' | 'TikTok' | 'Instagram' | 'X' | 'Reddit';
  duration: string;
  views: string;
  uploadedAt: string;
  rating: string;
  thumbnail: string;
  resolutionBadge: string;
  fpsBadge: string;
  codec: string;
  maxResolution: string;
  colorSpace: string;
  sizeMB: number;
  mediaType: MediaType;
}

export interface PlaylistTrack {
  id: string;
  index: number;
  title: string;
  creator: string;
  duration: string;
  durationSeconds: number;
  thumbnail: string;
  quality: string;
  sizeMB: number;
  codec: string;
  selected: boolean;
  mediaType: MediaType;
  platform: 'YouTube' | 'Vimeo';
  url: string;
}

export interface QueueItem {
  id: string;
  title: string;
  url: string;
  platform: string;
  formatLabel: string;
  codecLabel: string;
  qualityBadge: string;
  duration: string;
  thumbnail: string;
  status: QueueStatus;
  progress: number; // 0 - 100
  downloadedMB: number;
  totalMB: number;
  speedMBps: number;
  etaSeconds: number;
  filePath: string;
  completedAt?: string;
  completedDuration?: string;
  avgSpeedMBps?: number;
  mediaType: MediaType;
}

export interface HistoryItem {
  id: string;
  title: string;
  url: string;
  platform: string;
  mediaType: MediaType;
  format: string;
  resolution: string;
  codec: string;
  fps?: string;
  sizeMB: number;
  duration: string;
  downloadedAt: string;
  timestampMs: number;
  isThisWeek: boolean;
  filePath: string;
  thumbnail: string;
}

export interface AppSettings {
  downloadPath: string;
  defaultQuality: string;
  filenameTemplate: string;
  themeMode: ThemeMode;
  accentPreset: AccentPreset;
  micaEffect: boolean;
  maxConcurrent: number;
  browserCookies: string;
  speedCapEnabled: boolean;
  speedCapMBps: number;
  autoUpdateEngine: boolean;
  closeToTray: boolean;
}

export interface ToastItem {
  id: string;
  title: string;
  detail?: string;
  tone: 'info' | 'success' | 'warning' | 'error';
}
