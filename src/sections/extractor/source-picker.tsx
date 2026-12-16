'use client';

import { DragEvent, useRef, useState } from 'react';
import {
    Box,
    ButtonBase,
    Card,
    CardContent,
    Chip,
    Divider,
    Grid,
    MenuItem,
    Stack,
    TextField,
    Typography,
} from '@mui/material';
import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined';
import { DocType } from 'src/types';
import { Sample, SAMPLES } from './samples';

const MAX_BYTES = 4 * 1024 * 1024;
const ACCEPT = '.pdf,.png,.jpg,.jpeg,.webp,.xlsx,.csv';

const TYPES: { value: DocType; label: string }[] = [
    { value: 'auto', label: 'Work it out' },
    { value: 'invoice', label: 'Invoice' },
    { value: 'insurance_policy', label: 'Insurance policy' },
    { value: 'census', label: 'Member list (Excel / CSV)' },
];

type Props = {
    activeSample?: string;
    docType: DocType;
    disabled: boolean;
    onDocTypeChange: (type: DocType) => void;
    onPickSample: (sample: Sample) => void;
    onUpload: (file: File) => void;
    onReject: (message: string) => void;
};

export default function SourcePicker({
    activeSample,
    docType,
    disabled,
    onDocTypeChange,
    onPickSample,
    onUpload,
    onReject,
}: Props) {
    const input = useRef<HTMLInputElement>(null);
    const [dragging, setDragging] = useState(false);

    const accept = (file?: File) => {
        if (!file) return;
        const extension = file.name.toLowerCase().split('.').pop() ?? '';
        if (!ACCEPT.split(',').includes(`.${extension}`)) {
            onReject('Upload a PDF, a photo or scan (PNG, JPG, WebP), or an Excel or CSV file.');
            return;
        }
        if (file.size > MAX_BYTES) {
            onReject('The file is larger than 4 MB.');
            return;
        }
        onUpload(file);
    };

    const onDrop = (event: DragEvent) => {
        event.preventDefault();
        setDragging(false);
        if (!disabled) accept(event.dataTransfer.files[0]);
    };

    return (
        <Card>
            <CardContent>
                <Stack direction={{ xs: 'column', md: 'row' }} spacing={2.5}>
                    <Box sx={{ flex: 3, minWidth: 0 }}>
                        <Typography variant="subtitle2" sx={{ mb: 1.5 }}>
                            Try a sample
                        </Typography>
                        <Grid container spacing={1.5}>
                            {SAMPLES.map((sample) => (
                                <Grid key={sample.id} size={{ xs: 6, sm: 3, md: 6, lg: 3 }}>
                                    <SampleCard
                                        sample={sample}
                                        active={sample.id === activeSample}
                                        disabled={disabled}
                                        onClick={() => onPickSample(sample)}
                                    />
                                </Grid>
                            ))}
                        </Grid>
                    </Box>
                    <Divider orientation="vertical" flexItem />
                    <Stack spacing={1.5} sx={{ flex: 1.4, minWidth: 0 }}>
                        <Typography variant="subtitle2">Or upload your own</Typography>
                        <TextField
                            select
                            size="small"
                            label="Document type"
                            value={docType}
                            onChange={(event) => onDocTypeChange(event.target.value as DocType)}
                        >
                            {TYPES.map((type) => (
                                <MenuItem key={type.value} value={type.value}>
                                    {type.label}
                                </MenuItem>
                            ))}
                        </TextField>
                        <ButtonBase
                            disabled={disabled}
                            onClick={() => input.current?.click()}
                            onDragOver={(event) => {
                                event.preventDefault();
                                setDragging(true);
                            }}
                            onDragLeave={() => setDragging(false)}
                            onDrop={onDrop}
                            sx={{
                                flex: 1,
                                minHeight: 112,
                                borderRadius: 2,
                                border: '1.5px dashed',
                                borderColor: dragging ? 'primary.main' : 'divider',
                                bgcolor: dragging ? 'action.hover' : 'transparent',
                                flexDirection: 'column',
                                gap: 0.5,
                                px: 2,
                                opacity: disabled ? 0.6 : 1,
                            }}
                        >
                            <UploadFileOutlinedIcon color="primary" />
                            <Typography variant="body2" sx={{ fontWeight: 600 }}>
                                Drop a file or click to choose
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                                PDF, scan or photo, Excel or CSV. Up to 4 MB.
                            </Typography>
                        </ButtonBase>
                        <input
                            ref={input}
                            hidden
                            type="file"
                            accept={ACCEPT}
                            onChange={(event) => {
                                accept(event.target.files?.[0]);
                                event.target.value = '';
                            }}
                        />
                        <Typography variant="caption" color="text.secondary">
                            This demo runs on Google Gemini&apos;s free tier, where Google may keep
                            and review what is sent. Upload sample documents only, nothing real or
                            personal.
                        </Typography>
                    </Stack>
                </Stack>
            </CardContent>
        </Card>
    );
}

type SampleCardProps = { sample: Sample; active: boolean; disabled: boolean; onClick: () => void };

const SampleCard = ({ sample, active, disabled, onClick }: SampleCardProps) => (
    <ButtonBase
        onClick={onClick}
        disabled={disabled}
        sx={{
            width: '100%',
            height: '100%',
            display: 'block',
            textAlign: 'left',
            borderRadius: 2,
            border: '1.5px solid',
            borderColor: active ? 'primary.main' : 'divider',
            overflow: 'hidden',
            bgcolor: 'background.paper',
        }}
    >
        <Box sx={{ position: 'relative' }}>
            <Box
                component="img"
                src={`/samples/${sample.id}.jpg`}
                alt=""
                sx={{
                    display: 'block',
                    width: '100%',
                    height: 96,
                    objectFit: 'cover',
                    objectPosition: 'top',
                    borderBottom: '1px solid',
                    borderColor: 'divider',
                    bgcolor: '#fff',
                }}
            />
            <Chip
                label={sample.tag}
                size="small"
                color={active ? 'primary' : 'default'}
                sx={{
                    position: 'absolute',
                    top: 6,
                    right: 6,
                    height: 20,
                    bgcolor: active ? undefined : 'grey.800',
                    color: active ? undefined : 'common.white',
                }}
            />
        </Box>
        <Box sx={{ p: 1.25 }}>
            <Typography variant="body2" sx={{ fontWeight: 600, mb: 0.25 }}>
                {sample.title}
            </Typography>
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                {sample.description}
            </Typography>
        </Box>
    </ButtonBase>
);
