import { MD3DarkTheme, MD3LightTheme } from 'react-native-paper';
import { colors } from './theme/tokens';
export const tokens = {
  space: { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 },
  radius: 14, control: 48, motion: { fast: 120, normal: 220, slow: 420 },
  brand: { navy: colors.navy, navySoft: '#1E293B', heroInk: '#FFFFFF', heroMuted: '#CBD5E1', peach: '#FFEDD5', line: '#334155' },
  type: { display: 'Manrope_700Bold', body: 'Manrope_400Regular', medium: 'Manrope_600SemiBold' },
};
export function createTheme(dark: boolean, reducedMotion: boolean) {
  const base = dark ? MD3DarkTheme : MD3LightTheme;
  const fonts = Object.fromEntries(Object.entries(base.fonts).map(([key, value]) => [key, { ...value, fontFamily: value.fontWeight === '500' ? tokens.type.medium : tokens.type.body }])) as typeof base.fonts;
  return { ...base, fonts, roundness: 4, animation: { scale: reducedMotion ? 0 : 1 }, colors: { ...base.colors,
    primary: dark ? '#F59E0B' : colors.primary, onPrimary: dark ? '#090D16' : '#FFFFFF',
    primaryContainer: dark ? '#292012' : colors.softBlue, onPrimaryContainer: dark ? '#FDE68A' : colors.navy,
    secondary: dark ? '#38BDF8' : '#334155',
    secondaryContainer: dark ? '#1E293B' : '#F1F5F9', onSecondaryContainer: dark ? '#E2E8F0' : '#0F172A',
    background: dark ? '#090D16' : colors.page, surface: dark ? '#111827' : colors.white,
    surfaceVariant: dark ? '#1E293B' : '#F1F5F9', onSurface: dark ? '#F8FAFC' : colors.text,
    onSurfaceVariant: dark ? '#94A3B8' : '#475569', outline: dark ? '#475569' : '#CBD5E1',
    outlineVariant: dark ? '#1F2937' : colors.border,
    elevation: { ...base.colors.elevation, level0: 'transparent', level1: dark ? '#111827' : '#FFFFFF', level2: dark ? '#1E293B' : '#FFF7ED' },
  } };
}
