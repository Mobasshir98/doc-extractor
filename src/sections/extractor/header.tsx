'use client';

import { IconButton, Stack, Tooltip, Typography } from '@mui/material';
import { useColorScheme } from '@mui/material/styles';
import DarkModeOutlinedIcon from '@mui/icons-material/DarkModeOutlined';
import DocumentScannerOutlinedIcon from '@mui/icons-material/DocumentScannerOutlined';
import GitHubIcon from '@mui/icons-material/GitHub';
import LightModeOutlinedIcon from '@mui/icons-material/LightModeOutlined';

export const REPO_URL = 'https://github.com/Mobasshir98/doc-extractor';

export default function Header() {
    const { mode, systemMode, setMode } = useColorScheme();
    const resolved = (mode === 'system' ? systemMode : mode) ?? 'light';

    return (
        <Stack direction="row" spacing={2} sx={{ alignItems: 'flex-start', mb: { xs: 2, md: 3 } }}>
            <DocumentScannerOutlinedIcon color="primary" sx={{ fontSize: 36, mt: 0.25 }} />
            <Stack sx={{ flex: 1, minWidth: 0 }}>
                <Typography variant="h5" component="h1">
                    Document Extractor
                </Typography>
                <Typography variant="body2" color="text.secondary">
                    Invoices, insurance policies, scans and messy Excel lists turned into clean
                    data, with checks that flag what doesn&apos;t add up.
                </Typography>
            </Stack>
            <Stack direction="row">
                <Tooltip title="Code on GitHub">
                    <IconButton href={REPO_URL} target="_blank" rel="noopener">
                        <GitHubIcon />
                    </IconButton>
                </Tooltip>
                <Tooltip title={resolved === 'dark' ? 'Light mode' : 'Dark mode'}>
                    <IconButton onClick={() => setMode(resolved === 'dark' ? 'light' : 'dark')}>
                        {resolved === 'dark' ? <LightModeOutlinedIcon /> : <DarkModeOutlinedIcon />}
                    </IconButton>
                </Tooltip>
            </Stack>
        </Stack>
    );
}
