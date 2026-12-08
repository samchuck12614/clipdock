---
name: Translucent Desktop Glass
colors:
  surface: '#0b1326'
  surface-dim: '#0b1326'
  surface-bright: '#31394d'
  surface-container-lowest: '#060e20'
  surface-container-low: '#131b2e'
  surface-container: '#171f33'
  surface-container-high: '#222a3d'
  surface-container-highest: '#2d3449'
  on-surface: '#dae2fd'
  on-surface-variant: '#cbc3d7'
  inverse-surface: '#dae2fd'
  inverse-on-surface: '#283044'
  outline: '#958ea0'
  outline-variant: '#494454'
  surface-tint: '#d0bcff'
  primary: '#d0bcff'
  on-primary: '#3c0091'
  primary-container: '#a078ff'
  on-primary-container: '#340080'
  inverse-primary: '#6d3bd7'
  secondary: '#b4c5ff'
  on-secondary: '#002a78'
  secondary-container: '#0053db'
  on-secondary-container: '#cdd7ff'
  tertiary: '#ffb869'
  on-tertiary: '#482900'
  tertiary-container: '#ca801e'
  on-tertiary-container: '#3f2300'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#e9ddff'
  primary-fixed-dim: '#d0bcff'
  on-primary-fixed: '#23005c'
  on-primary-fixed-variant: '#5516be'
  secondary-fixed: '#dbe1ff'
  secondary-fixed-dim: '#b4c5ff'
  on-secondary-fixed: '#00174b'
  on-secondary-fixed-variant: '#003ea8'
  tertiary-fixed: '#ffdcbb'
  tertiary-fixed-dim: '#ffb869'
  on-tertiary-fixed: '#2c1700'
  on-tertiary-fixed-variant: '#673d00'
  background: '#0b1326'
  on-background: '#dae2fd'
  surface-variant: '#2d3449'
typography:
  headline-xl:
    fontFamily: Outfit
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Outfit
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: Outfit
    fontSize: 20px
    fontWeight: '500'
    lineHeight: 28px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Outfit
    fontSize: 16px
    fontWeight: '500'
    lineHeight: 24px
  body-lg:
    fontFamily: Geist
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Geist
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Geist
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  label-md:
    fontFamily: Geist
    fontSize: 13px
    fontWeight: '500'
    lineHeight: 18px
    letterSpacing: 0.01em
  label-sm:
    fontFamily: Geist
    fontSize: 11px
    fontWeight: '500'
    lineHeight: 14px
    letterSpacing: 0.02em
  code-sm:
    fontFamily: Geist
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1rem
  gutter-lg: 1.5rem
  margin: 1.5rem
  margin-sm: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2rem
---

## Brand & Style
This design system defines an elevated, precision-engineered desktop video ingestion and media utility interface. It translates modern desktop paradigms—specifically the layered depth of Mica and Acrylic materials—into a high-focus dark environment. 

The aesthetic blends geometric clarity with technical rigor. It targets creators, power users, and engineers who demand immediate utility wrapped in a refined, distraction-free environment. Translucent paneling, balanced purple-to-blue illumination, and crisp typographic contrast evoke confidence, high throughput, and tactile responsiveness.

## Colors
The palette is rooted in a deep slate foundation (`#0F172A`) paired with elevated charcoal containers (`#1E293B`). Visual energy is channeled through a spectral gradient spanning primary electric violet (`#8B5CF6`) into secondary cobalt blue (`#2563EB`). 

### Role Mapping
- **Canvas Base**: `#0F172A` provides the absolute backdrop, grounding all visual hierarchy.
- **Card/Window Surfaces**: `#1E293B` structured at varying opacities to simulate hardware-accelerated materials.
- **Structural Outlines**: Sub-perceptual hairline strokes (`rgba(255, 255, 255, 0.06)`) define boundaries without visual noise.
- **Interactive Accents**: Gradients transitioning from `#8B5CF6` at 135° to `#2563EB` indicate active download states, primary execution paths, and interactive highlights.
- **Text & Glyphs**: High-contrast pure white (`#F8FAFC`) for primary headers, stepping down to muted slate (`#94A3B8`) for metadata, technical readouts, and secondary indicators.

## Typography
Typographic discipline pairs the geometric poise of **Outfit** for structural headers with the technical, dense legibility of **Geist** for tabular readouts, system telemetry, and contextual controls.

- **Display & Section Titles (Outfit)**: Maintain subtle negative tracking to preserve structural density on wide desktop viewports.
- **Interface & Metrics (Geist)**: Designed for numerical clarity, monospace numerical consistency, and instant scanning of download speeds, video resolutions, and file sizes.

## Layout & Spacing
The layout follows a persistent multi-pane desktop architecture: a fixed navigation sidebar, an interactive main queue, and an optional collapsible telemetry/inspector rail.

- **Grid & Alignment**: Structured around an 8-point baseline grid. High-density components (queue rows, toolbar chips) use 4px sub-increments for tighter vertical rhythm.
- **Window Padding & Safety**: Standard desktop margins remain fixed at `1.5rem` (`margin`), dropping to `1rem` (`margin-sm`) in compact window mode or split-screen snapping.
- **Responsive Adaptations**:
  - **Compact (<768px)**: Collapses the navigation pane into a bottom or slim toolbar; inspector folds into a contextual sheet.
  - **Standard (768px–1280px)**: Fixed 240px sidebar with dynamic queue columns.
  - **Expanded (>1280px)**: Full three-pane workspace with extended technical readouts and concurrent media previews.

## Elevation & Depth
Depth mimics optical physical layering with glassmorphic Mica-inspired acrylics rather than harsh drop shadows.

- **Level 0 (Canvas)**: Solid `#0F172A`. Serves as the backdrop for window controls and ambient glows.
- **Level 1 (Panels & Toolbars)**: `#1E293B` at 70% opacity with `backdrop-filter: blur(24px) saturate(140%)` and a continuous hairline stroke of `rgba(255, 255, 255, 0.06)`.
- **Level 2 (Cards & Queue Items)**: `#1E293B` at 85% opacity with an inner top specular reflection (`inset 0 1px 0 0 rgba(255, 255, 255, 0.08)`) and ambient diffusion `0 8px 24px rgba(0, 0, 0, 0.28)`.
- **Level 3 (Modals & Flyouts)**: `#1E293B` at 95% opacity with a soft outer atmospheric glow tinted with primary purple: `0 16px 36px -8px rgba(0, 0, 0, 0.4), 0 0 24px -4px rgba(139, 92, 246, 0.15)`.
- **Interactive Focus**: Elevated elements project a diffuse radial gradient underlay during drag-and-drop or active processing states.

## Shapes
Shapes express modern desktop fluid engineering through controlled curvature:

- **Base Radius (`0.5rem` / `8px`)**: Input fields, tooltips, list row selections, and badges.
- **Button Radius (`0.75rem` / `12px`)**: Standard buttons, segment switchers, and icon-container blocks.
- **Container Radius (`1rem` / `16px`)**: Media cards, progress containers, modals, and primary application viewports.
- **Pill (`9999px`)**: Reserved exclusively for dynamic status chips, playback counters, and active protocol indicators.

## Components

### Buttons
- **Primary Action**: Gradient background (`linear-gradient(135deg, #8B5CF6 0%, #2563EB 100%)`), solid white text, subtle specular top edge, and an interactive glow on hover (`box-shadow: 0 0 16px rgba(139, 92, 246, 0.35)`). Corner radius: `12px`.
- **Secondary / Acrylic**: Background `rgba(255, 255, 255, 0.04)`, border `1px solid rgba(255, 255, 255, 0.06)`, text `#F8FAFC`. On hover: `rgba(255, 255, 255, 0.08)`.
- **Icon Buttons**: Strict 36x36px or 32x32px hit target, centering 16px or 18px line-based glyphs with `0.5rem` corner radius.

### Input Fields & URL Bar
- **Surface**: `rgba(15, 23, 42, 0.6)` inset against panel surfaces, `border: 1px solid rgba(255, 255, 255, 0.08)`, corner radius `8px`.
- **Focus State**: Hairline border transitions to `#8B5CF6` with a soft outer diffuse ring `0 0 0 3px rgba(139, 92, 246, 0.2)`. Placeholder text set to `Geist` `#64748B`.

### Cards & Media Queue Items
- **Structure**: Translucent card (`#1E293B` at 80% opacity, 16px border radius) hosting thumbnail, title, media format flags, progress indicator, and inline controls.
- **Progress Track**: Submerged track background `rgba(255, 255, 255, 0.05)`, fill via the active accent gradient with a trailing soft luminous glow (`box-shadow: 0 0 8px rgba(139, 92, 246, 0.5)`). Height: `4px` or `6px` with pill-shaped caps.

### Chips & Format Badges
- **Display**: Compact height (22px), `Geist` `label-sm`, padding `0 8px`.
- **Styling**: `rgba(255, 255, 255, 0.05)` backdrop, hairline border `rgba(255, 255, 255, 0.08)`, text `#94A3B8`. Active selected states adopt a subtle tint: `rgba(139, 92, 246, 0.15)` background with `#A78BFA` text.

### Selection Controls (Checkbox & Radio)
- **Checkbox**: 18x18px box, radius `4px`, border `1px solid rgba(255, 255, 255, 0.2)`. Active state triggers linear gradient fill with crisp white internal checkmark.
- **Radio**: 18x18px circular container with an inner concentric dot (6px) glowing with the accent primary on selection.

### Window Title Bar & System Controls
- Unified seamless layout integrated into the base canvas, containing custom minimize/maximize/close hit regions, app identity mark, and quick-setting triggers.