'use client';

import { Box, Button, Card, CardHeader, Stack, Typography } from '@mui/material';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import { ExtractResult } from 'src/types';
import { formatBytes } from 'src/utils/format';
import SheetPreview from './sheet-preview';
import type { Source } from './view';

const VIEW_HEIGHT = { xs: 460, lg: 760 };

export default function DocumentPanel({
    source,
    result,
}: {
    source: Source | null;
    result: ExtractResult | null;
}) {
    return (
        <Card sx={{ height: '100%' }}>
            <CardHeader
                title="Document"
                subheader={
                    source
                        ? `${source.name}${source.bytes ? ` · ${formatBytes(source.bytes)}` : ''}`
                        : 'Nothing picked yet'
                }
                slotProps={{
                    title: { variant: 'subtitle1', fontWeight: 600 },
                    subheader: { variant: 'body2', noWrap: true },
                }}
                sx={{ '& .MuiCardHeader-content': { minWidth: 0 } }}
                action={
                    source && source.kind !== 'sheet' ? (
                        <Button
                            size="small"
                            href={source.url}
                            target="_blank"
                            rel="noopener"
                            endIcon={<OpenInNewIcon fontSize="small" />}
                        >
                            Open
                        </Button>
                    ) : null
                }
            />
            <Box sx={{ px: 2, pb: 2 }}>
                {!source && <Empty text="Pick a sample or upload a file" />}
                {source?.kind === 'pdf' && (
                    <Box
                        component="iframe"
                        title={source.name}
                        src={`${source.url}#toolbar=0&navpanes=0&view=FitH`}
                        sx={{
                            display: { xs: 'none', md: 'block' },
                            width: '100%',
                            height: VIEW_HEIGHT,
                            border: '1px solid',
                            borderColor: 'divider',
                            borderRadius: 1.5,
                            bgcolor: '#fff',
                        }}
                    />
                )}
                {/* phone browsers don't draw a pdf inside the page */}
                {source?.kind === 'pdf' && (
                    <Box sx={{ display: { xs: 'block', md: 'none' } }}>
                        {source.sample ? (
                            <Box
                                component="img"
                                src={`/samples/${source.sample.id}.jpg`}
                                alt={`First page of ${source.name}`}
                                sx={{
                                    display: 'block',
                                    width: '100%',
                                    border: '1px solid',
                                    borderColor: 'divider',
                                    borderRadius: 1.5,
                                }}
                            />
                        ) : (
                            <Empty text="Tap Open to see the PDF" />
                        )}
                    </Box>
                )}
                {source?.kind === 'image' && (
                    <Box
                        component="img"
                        src={source.url}
                        alt={source.name}
                        sx={{
                            width: '100%',
                            maxHeight: VIEW_HEIGHT,
                            objectFit: 'contain',
                            borderRadius: 1.5,
                            border: '1px solid',
                            borderColor: 'divider',
                        }}
                    />
                )}
                {source?.kind === 'sheet' &&
                    (result?.document_type === 'census' ? (
                        <SheetPreview
                            rows={result.source_rows}
                            census={result.data}
                            height={VIEW_HEIGHT}
                        />
                    ) : (
                        <Empty text="The sheet shows here once it has been read" />
                    ))}
            </Box>
        </Card>
    );
}

const Empty = ({ text }: { text: string }) => (
    <Stack
        sx={{
            height: 240,
            alignItems: 'center',
            justifyContent: 'center',
            border: '1px dashed',
            borderColor: 'divider',
            borderRadius: 1.5,
        }}
    >
        <Typography variant="body2" color="text.secondary">
            {text}
        </Typography>
    </Stack>
);
