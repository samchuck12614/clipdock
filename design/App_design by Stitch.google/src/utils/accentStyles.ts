import type { AccentPreset } from '../types/clipdock';

export interface AccentTokens {
  label: string;
  gradientBg: string;
  gradientText: string;
  solidBg: string;
  text: string;
  ring: string;
  progressFill: string;
  swatchClass: string;
}

export const ACCENT_THEMES: Record<AccentPreset, AccentTokens> = {
  violet: {
    label: 'ClipDock Violet',
    gradientBg:
      'bg-gradient-to-r from-violet-600 to-blue-600 text-white shadow-sm hover:brightness-110',
    gradientText: 'text-violet-600 dark:text-violet-300',
    solidBg: 'bg-violet-600 text-white',
    text: 'text-violet-600 dark:text-violet-300',
    ring: 'focus:ring-violet-500/40 focus:border-violet-500',
    progressFill: 'bg-gradient-to-r from-violet-500 to-blue-500',
    swatchClass: 'bg-gradient-to-tr from-violet-500 to-blue-600',
  },
  cobalt: {
    label: 'Windows Cobalt',
    gradientBg:
      'bg-gradient-to-r from-blue-600 to-cyan-600 text-white shadow-sm hover:brightness-110',
    gradientText: 'text-blue-600 dark:text-blue-300',
    solidBg: 'bg-blue-600 text-white',
    text: 'text-blue-600 dark:text-blue-300',
    ring: 'focus:ring-blue-500/40 focus:border-blue-500',
    progressFill: 'bg-gradient-to-r from-blue-500 to-cyan-500',
    swatchClass: 'bg-gradient-to-tr from-blue-600 to-cyan-500',
  },
  emerald: {
    label: 'Emerald Teal',
    gradientBg:
      'bg-gradient-to-r from-emerald-600 to-teal-600 text-white shadow-sm hover:brightness-110',
    gradientText: 'text-emerald-600 dark:text-emerald-300',
    solidBg: 'bg-emerald-600 text-white',
    text: 'text-emerald-600 dark:text-emerald-300',
    ring: 'focus:ring-emerald-500/40 focus:border-emerald-500',
    progressFill: 'bg-gradient-to-r from-emerald-500 to-teal-500',
    swatchClass: 'bg-gradient-to-tr from-emerald-600 to-teal-500',
  },
  amber: {
    label: 'Sunset Amber',
    gradientBg:
      'bg-gradient-to-r from-amber-600 to-orange-600 text-white shadow-sm hover:brightness-110',
    gradientText: 'text-amber-600 dark:text-amber-300',
    solidBg: 'bg-amber-600 text-white',
    text: 'text-amber-600 dark:text-amber-300',
    ring: 'focus:ring-amber-500/40 focus:border-amber-500',
    progressFill: 'bg-gradient-to-r from-amber-500 to-orange-500',
    swatchClass: 'bg-gradient-to-tr from-amber-500 to-orange-600',
  },
};
