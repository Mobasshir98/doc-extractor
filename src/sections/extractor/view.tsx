'use client';

import { useRef, useState } from 'react';
import { Box, Container, Grid } from '@mui/material';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useToast } from 'src/components/toast';
import { extractFile, loadSampleFile, loadSavedResult } from 'src/services/api';
import { getErrorMessage } from 'src/services/api/axios';
import { DocType } from 'src/types';
import DocumentPanel from './document-panel';
import Header from './header';
import HowItWorks from './how-it-works';
import ResultPanel from './result-panel';
import { Sample, SAMPLES } from './samples';
import SourcePicker from './source-picker';

export type Source = {
    name: string;
    url: string;
    kind: 'pdf' | 'image' | 'sheet';
    bytes?: number;
    sample?: Sample;
    file?: File;
};

const kindOf = (name: string): Source['kind'] => {
    const lower = name.toLowerCase();
    if (lower.endsWith('.pdf')) return 'pdf';
    if (/\.(png|jpe?g|webp)$/.test(lower)) return 'image';
    return 'sheet';
};

const sampleSource = (sample: Sample): Source => ({
    name: sample.file,
    url: `/samples/${sample.file}`,
    kind: kindOf(sample.file),
    sample,
});

// the first thing a visitor sees: a scan, read by the model, with the wrong line caught
const FIRST_SAMPLE = SAMPLES[1];

export default function ExtractorView() {
    const showToast = useToast();
    const [docType, setDocType] = useState<DocType>('auto');
    const [source, setSource] = useState<Source>(() => sampleSource(FIRST_SAMPLE));
    const objectUrl = useRef<string | null>(null);

    const sampleId = source.sample?.id;
    const saved = useQuery({
        queryKey: ['saved-result', sampleId],
        queryFn: () => loadSavedResult(sampleId!),
        enabled: !!sampleId,
        staleTime: Infinity,
    });

    // errors show in the result panel, no toast
    const extract = useMutation({
        mutationFn: ({ file, type }: { file: File; type: DocType }) => extractFile(file, type),
    });

    // a live run wins over the saved one, picking another document clears it
    const result = extract.data ?? (sampleId ? saved.data : null) ?? null;

    const pickSample = (sample: Sample) => {
        extract.reset();
        setSource(sampleSource(sample));
    };

    const upload = (file: File) => {
        if (objectUrl.current) URL.revokeObjectURL(objectUrl.current);
        objectUrl.current = URL.createObjectURL(file);
        setSource({
            name: file.name,
            url: objectUrl.current,
            kind: kindOf(file.name),
            bytes: file.size,
            file,
        });
        extract.mutate({ file, type: docType });
    };

    const runLive = async () => {
        if (source.file) {
            extract.mutate({ file: source.file, type: docType });
        } else if (source.sample) {
            const file = await loadSampleFile(source.sample.file);
            extract.mutate({ file, type: source.sample.type });
        }
    };

    return (
        <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
            <Container maxWidth="xl" sx={{ py: { xs: 2, md: 3 } }}>
                <Header />
                <SourcePicker
                    activeSample={sampleId}
                    docType={docType}
                    disabled={extract.isPending}
                    onDocTypeChange={setDocType}
                    onPickSample={pickSample}
                    onUpload={upload}
                    onReject={(message) => showToast(message, 'error')}
                />
                {/* on a phone the extracted data comes first, the document under it */}
                <Grid container spacing={2} sx={{ mt: 2 }}>
                    <Grid size={{ xs: 12, lg: 5 }} sx={{ order: { xs: 2, lg: 1 } }}>
                        <DocumentPanel source={source} result={result} />
                    </Grid>
                    <Grid size={{ xs: 12, lg: 7 }} sx={{ order: { xs: 1, lg: 2 } }}>
                        <ResultPanel
                            result={result}
                            error={extract.error ? getErrorMessage(extract.error) : ''}
                            isPending={extract.isPending}
                            isLoading={saved.isLoading}
                            isScan={source.kind === 'image' || sampleId === 'scanned-invoice'}
                            onRunLive={runLive}
                        />
                    </Grid>
                </Grid>
                <HowItWorks />
            </Container>
        </Box>
    );
}
