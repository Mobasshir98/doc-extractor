'use client';

import { ReactNode } from 'react';
import { CssBaseline } from '@mui/material';
import { createTheme, ThemeProvider as MuiThemeProvider } from '@mui/material/styles';

const theme = createTheme({
    cssVariables: { colorSchemeSelector: 'class' },
    colorSchemes: {
        light: {
            palette: {
                primary: { main: '#257de0' },
                background: { default: '#f6f7f9', paper: '#ffffff' },
                text: { primary: '#191919', secondary: '#666666' },
                divider: 'rgba(11,11,11,0.10)',
            },
        },
        dark: {
            palette: {
                primary: { main: '#338ced' },
                background: { default: '#0b0b0b', paper: '#191919' },
                text: { primary: '#efefef', secondary: '#9c9c9c' },
                divider: 'rgba(255,255,255,0.10)',
            },
        },
    },
    shape: { borderRadius: 10 },
    typography: {
        fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
        button: { textTransform: 'none', fontWeight: 600 },
        h4: { fontWeight: 600 },
        h5: { fontWeight: 600 },
        h6: { fontWeight: 600 },
    },
    components: {
        MuiCard: {
            defaultProps: { elevation: 0 },
            styleOverrides: {
                root: ({ theme }) => ({
                    border: `1px solid ${(theme.vars || theme).palette.divider}`,
                }),
            },
        },
        MuiButton: { defaultProps: { disableElevation: true } },
        MuiTableCell: {
            styleOverrides: { head: { fontWeight: 600, whiteSpace: 'nowrap' } },
        },
        MuiTab: { styleOverrides: { root: { textTransform: 'none', fontWeight: 600 } } },
    },
});

export default function ThemeProvider({ children }: { children: ReactNode }) {
    return (
        <MuiThemeProvider theme={theme} defaultMode="system">
            <CssBaseline />
            {children}
        </MuiThemeProvider>
    );
}
