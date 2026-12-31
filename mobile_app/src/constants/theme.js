/**
 * Shared Knowvia Dark Teal + Neon Turquoise Glassmorphism design tokens.
 * Matches the web portal CSS (knowvia.css) and dark dashboard reference aesthetic.
 */
export const COLORS = {
  // Primary Neon Turquoise & Dark Teal Palette
  teal: '#14E6C3',
  tealDark: '#061318',
  tealDeep: '#091E24',
  blue: '#2F6FED',
  orange: '#14E6C3', // Legacy alias mapped to Neon Turquoise for unified highlights
  emerald: '#10B981',
  plum: '#A78BFA',
  amber: '#F59E0B',

  // Glassmorphism Canvas & Surfaces
  background: '#061114',
  surface: 'rgba(12, 27, 33, 0.86)',
  surfaceStrong: '#0A1B20',
  surfaceSubtle: 'rgba(18, 40, 48, 0.72)',
  inputBg: 'rgba(6, 17, 21, 0.92)',
  overlay: 'rgba(3, 9, 12, 0.76)',

  // Luminous Borders
  border: 'rgba(148, 197, 200, 0.16)',
  borderGlow: 'rgba(45, 212, 191, 0.32)',

  // Crisp Dark-Mode Typography
  text: '#EFFAFA',
  textSoft: '#CBE0E2',
  muted: '#84A3A8',
  placeholder: '#5D7C82',
  darkInk: '#041315',
  white: '#F4FFFF',

  // Status Colors
  danger: '#F87171',
  dangerBg: 'rgba(239, 68, 68, 0.16)',
  dangerBorder: 'rgba(248, 113, 113, 0.42)',
  success: '#34D399',
  successBg: 'rgba(16, 185, 129, 0.16)',
  successBorder: 'rgba(52, 211, 153, 0.38)',
};

export const SPACING = {
  xs: 6,
  sm: 10,
  md: 16,
  lg: 22,
  xl: 30,
};

export const RADIUS = {
  sm: 10,
  md: 16,
  lg: 20,
  pill: 999,
};
