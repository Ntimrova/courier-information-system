import { createTheme } from '@mui/material/styles';
import { ukUA } from '@mui/material/locale';

export const theme = createTheme(
  {
    palette: {
      mode: 'light',
      primary: { main: '#1B5E9B', dark: '#124874', light: '#4F85B8' },
      secondary: { main: '#E07A2F', dark: '#B85F1D', light: '#F0A066' },
      background: { default: '#F2F5F9', paper: '#FFFFFF' },
      success: { main: '#2E7D32' },
      warning: { main: '#ED6C02' },
      error: { main: '#C62828' },
      info: { main: '#0277BD' },
      divider: 'rgba(27,94,155,0.12)',
    },
    typography: {
      fontFamily:
        '"Inter", "Segoe UI", "Roboto", "Helvetica Neue", system-ui, -apple-system, sans-serif',
      h4: { fontWeight: 600 },
      h5: { fontWeight: 600 },
      h6: { fontWeight: 600 },
      subtitle1: { fontWeight: 600 },
      button: { textTransform: 'none', fontWeight: 500 },
    },
    shape: { borderRadius: 12 },
    shadows: [
      'none',
      '0 1px 2px rgba(18,72,116,0.06)',
      '0 2px 6px rgba(18,72,116,0.07)',
      '0 3px 8px rgba(18,72,116,0.08)',
      '0 4px 10px rgba(18,72,116,0.08)',
      '0 6px 14px rgba(18,72,116,0.09)',
      '0 6px 14px rgba(18,72,116,0.09)',
      '0 6px 14px rgba(18,72,116,0.09)',
      '0 8px 18px rgba(18,72,116,0.1)',
      '0 8px 18px rgba(18,72,116,0.1)',
      '0 8px 18px rgba(18,72,116,0.1)',
      '0 8px 18px rgba(18,72,116,0.1)',
      '0 10px 24px rgba(18,72,116,0.11)',
      '0 10px 24px rgba(18,72,116,0.11)',
      '0 10px 24px rgba(18,72,116,0.11)',
      '0 10px 24px rgba(18,72,116,0.11)',
      '0 12px 28px rgba(18,72,116,0.12)',
      '0 12px 28px rgba(18,72,116,0.12)',
      '0 12px 28px rgba(18,72,116,0.12)',
      '0 12px 28px rgba(18,72,116,0.12)',
      '0 14px 32px rgba(18,72,116,0.13)',
      '0 14px 32px rgba(18,72,116,0.13)',
      '0 14px 32px rgba(18,72,116,0.13)',
      '0 14px 32px rgba(18,72,116,0.13)',
      '0 16px 36px rgba(18,72,116,0.14)',
    ],
    components: {
      MuiPaper: {
        styleOverrides: {
          root: { backgroundImage: 'none' },
        },
        defaultProps: { elevation: 0 },
      },
      MuiCard: {
        styleOverrides: {
          root: {
            backgroundImage: 'none',
            border: '1px solid rgba(27,94,155,0.12)',
            transition: 'box-shadow 0.15s ease, transform 0.15s ease',
          },
        },
      },
      MuiTableCell: {
        styleOverrides: {
          head: {
            fontWeight: 600,
            whiteSpace: 'nowrap',
            backgroundColor: '#F2F5F9',
          },
        },
      },
      MuiTextField: {
        defaultProps: { size: 'small', fullWidth: true },
      },
      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: {
          root: { borderRadius: 10 },
          containedPrimary: {
            backgroundImage: 'linear-gradient(135deg, #1B5E9B 0%, #124874 100%)',
          },
        },
      },
      MuiChip: {
        styleOverrides: {
          root: { fontWeight: 600 },
        },
      },
      MuiDrawer: {
        styleOverrides: {
          paper: { backgroundImage: 'none' },
        },
      },
    },
  },
  ukUA,
);
