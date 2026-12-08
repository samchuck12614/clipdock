import React from 'react';

interface AppLogoProps {
  size?: 'sm' | 'lg';
}

export const AppLogo: React.FC<AppLogoProps> = ({ size = 'lg' }) => {
  if (size === 'sm') {
    return (
      <div
        className="w-5 h-5 rounded-md bg-gradient-to-br from-primary-container to-secondary-container flex items-center justify-center text-white shadow-xs shrink-0"
        aria-hidden="true"
      >
        <svg className="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 4v12" />
          <path d="m7 11 5 5 5-5" />
          <path d="M5 20h14" />
        </svg>
      </div>
    );
  }

  return (
    <div
      className="w-9 h-9 rounded-xl bg-gradient-to-br from-primary-container to-secondary-container flex items-center justify-center text-white font-bold shadow-[0_4px_14px_var(--cd-accent-glow)] relative shrink-0"
      aria-hidden="true"
    >
      <span className="font-headline text-lg tracking-tighter leading-none">C</span>
      <svg
        className="w-3 h-3 absolute bottom-1 right-1"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M12 4v14" />
        <path d="m6 13 6 6 6-6" />
      </svg>
    </div>
  );
};
