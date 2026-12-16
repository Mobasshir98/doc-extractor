'use client';

import { useEffect, useState } from 'react';
import {
    Alert,
    Badge,
    Box,
    Button,
    Card,
    CardHeader,
    Chip,
    LinearProgress,
    Stack,
    Tab,
    Tabs,
    Typography,
} from '@mui/material';
import BoltOutlinedIcon from '@mui/icons-material/BoltOutlined';
import { useToast } from 'src/components/toast';
import { exportExcel } from 'src/services/api';
import { ExtractResult } from 'src/types';
import { downloadBlob, downloadText, toCsv } from 'src/utils/download';
import { formatAmount, formatDate, formatSeconds } from 'src/utils/format';
import CensusResult from './census-result';
import ChecksList from './checks-list';
import InvoiceResult from './invoice-result';
import PolicyResult from './policy-result';

const TYPE_LABEL = {
    invoice: 'Invoice',
    insurance_policy: 'Insurance policy',
    census: 'Member list',
    other: 'Not supported',
};

const METHOD_LABEL = {
    text: 'Read from the text layer',
    vision: 'Read from page images',
    sheet: 'Columns mapped by AI, rows read in code',
};

type Props = {
    result: ExtractResult | null;
    error: string;
    isPending: boolean;
    isLoading: boolean;
    isScan: boolean;
    onRunLive: () => void;
};

export default function ResultPanel({
    result,
    error,
    isPending,
    isLoading,
    isScan,
    onRunLive,
}: Props) {
    // the tab belongs to one result, so a new result opens on Data again
    const [picked, setPicked] = useState({ result, tab: 0 });
    const tab = picked.result === result ? picked.tab : 0;
    const warnings = result?.checks.filter((check) => check.level === 'warning').length ?? 0;
    const empty = !isPending && !isLoading && !result && !error;

    return (
        <Card sx={{ height: '100%' }}>
            <CardHeader
                title="Extracted data"
                subheader={result?.summary ?? (isPending ? 'Reading…' : 'Nothing read yet')}
                slotProps={{
                    title: { variant: 'subtitle1', fontWeight: 600 },
                    subheader: { variant: 'body2' },
                }}
                action={result && !isPending ? <Downloads result={result} /> : null}
                // the download buttons drop under the title on a narrow screen
                sx={{
                    flexWrap: 'wrap',
                    rowGap: 1,
                    '& .MuiCardHeader-content': { minWidth: 220 },
                    '& .MuiCardHeader-action': { alignSelf: 'center', m: 0 },
                }}
            />
            <Box sx={{ px: 2, pb: 2 }}>
                {isPending && <Pending isScan={isScan} />}
                {!isPending && error && (
                    <Alert severity="error" sx={{ mb: 2 }}>
                        {error}
                    </Alert>
                )}
                {empty && (
                    <Stack spacing={1.5} sx={{ py: 6, alignItems: 'center' }}>
                        <Typography variant="body2" color="text.secondary">
                            No saved result for this document yet
                        </Typography>
                        <Button
                            variant="contained"
                            startIcon={<BoltOutlinedIcon />}
                            onClick={onRunLive}
                        >
                            Read it now
                        </Button>
                    </Stack>
                )}
                {!isPending && result && (
                    <>
                        <Meta result={result} onRunLive={onRunLive} />
                        <Tabs
                            value={tab}
                            onChange={(_, value) => setPicked({ result, tab: value })}
                            sx={{ borderBottom: 1, borderColor: 'divider', mb: 2 }}
                        >
                            <Tab label="Data" />
                            <Tab
                                label={
                                    <Badge
                                        badgeContent={warnings}
                                        color="warning"
                                        sx={{ '& .MuiBadge-badge': { right: -12 } }}
                                    >
                                        Checks
                                    </Badge>
                                }
                            />
                            <Tab label="JSON" />
                        </Tabs>
                        {tab === 0 && <DataView result={result} />}
                        {tab === 1 && <ChecksList checks={result.checks} />}
                        {tab === 2 && <JsonView value={result.data} />}
                    </>
                )}
            </Box>
        </Card>
    );
}

const Pending = ({ isScan }: { isScan: boolean }) => {
    const [seconds, setSeconds] = useState(0);
    useEffect(() => {
        const timer = setInterval(() => setSeconds((value) => value + 1), 1000);
        return () => clearInterval(timer);
    }, []);

    return (
        <Stack spacing={1.5} sx={{ py: 6, alignItems: 'center', textAlign: 'center' }}>
            <LinearProgress sx={{ width: '60%', borderRadius: 1 }} />
            <Typography variant="body2">Reading the document… {seconds} s</Typography>
            <Typography variant="caption" color="text.secondary" sx={{ maxWidth: 420 }}>
                {isScan
                    ? 'Scans take longer: each page goes to the model as an image.'
                    : 'Most documents take 5 to 20 seconds.'}
            </Typography>
        </Stack>
    );
};

const Meta = ({ result, onRunLive }: { result: ExtractResult; onRunLive: () => void }) => {
    const tokens = result.usage.input_tokens + result.usage.output_tokens;
    const pages =
        result.method === 'sheet'
            ? null
            : result.pages.read < result.pages.total
              ? `${result.pages.read} of ${result.pages.total} pages`
              : `${result.pages.total} page${result.pages.total === 1 ? '' : 's'}`;

    return (
        <Stack spacing={1.5} sx={{ mb: 1.5 }}>
            {result.saved_at && (
                <Alert
                    severity="info"
                    icon={false}
                    action={
                        <Button
                            size="small"
                            startIcon={<BoltOutlinedIcon />}
                            onClick={onRunLive}
                            sx={{ whiteSpace: 'nowrap' }}
                        >
                            Run it live
                        </Button>
                    }
                    sx={{ alignItems: 'center', py: 0 }}
                >
                    Saved result from a real run on {formatDate(result.saved_at)}, so it shows
                    instantly.
                </Alert>
            )}
            <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1 }}>
                <Chip
                    label={TYPE_LABEL[result.document_type]}
                    color={result.document_type === 'other' ? 'default' : 'primary'}
                    size="small"
                />
                <Chip label={METHOD_LABEL[result.method]} size="small" variant="outlined" />
                {pages && <Chip label={pages} size="small" variant="outlined" />}
                <Chip label={formatSeconds(result.time_ms)} size="small" variant="outlined" />
                <Chip label={`${formatAmount(tokens)} tokens`} size="small" variant="outlined" />
                <Chip label={result.model} size="small" variant="outlined" />
            </Stack>
        </Stack>
    );
};

const DataView = ({ result }: { result: ExtractResult }) => {
    switch (result.document_type) {
        case 'invoice':
            return <InvoiceResult invoice={result.data} checks={result.checks} />;
        case 'insurance_policy':
            return <PolicyResult policy={result.data} />;
        case 'census':
            return <CensusResult census={result.data} />;
        default:
            return (
                <Alert severity="warning">
                    This demo reads invoices, insurance policies and member lists. This document
                    looks like something else.
                </Alert>
            );
    }
};

const JsonView = ({ value }: { value: unknown }) => (
    <Box
        component="pre"
        sx={{
            m: 0,
            p: 2,
            maxHeight: 640,
            overflow: 'auto',
            fontSize: 12,
            fontFamily: 'ui-monospace, Consolas, monospace',
            bgcolor: 'action.hover',
            borderRadius: 1.5,
        }}
    >
        {JSON.stringify(value, null, 2)}
    </Box>
);

// the main table of each document type, for the csv download
const csvFor = (result: ExtractResult) => {
    switch (result.document_type) {
        case 'invoice':
            return toCsv(
                ['Description', 'HSN/SAC', 'Quantity', 'Unit price', 'Amount'],
                result.data.line_items.map((l) => [
                    l.description,
                    l.hsn_sac,
                    l.quantity,
                    l.unit_price,
                    l.amount,
                ])
            );
        case 'insurance_policy':
            return toCsv(
                ['Name', 'Relationship', 'Gender', 'Date of birth', 'Age'],
                result.data.members.map((m) => [
                    m.name,
                    m.relationship,
                    m.gender,
                    m.date_of_birth,
                    m.age,
                ])
            );
        case 'census':
            return toCsv(
                [
                    'Row',
                    'Employee code',
                    'Employee name',
                    'Member name',
                    'Relationship',
                    'Date of birth',
                    'Age',
                    'Gender',
                    'Sum insured',
                    'Issues',
                ],
                result.data.members.map((m) => [
                    m.row,
                    m.employee_id,
                    m.employee_name,
                    m.member_name,
                    m.relationship,
                    m.date_of_birth,
                    m.age,
                    m.gender,
                    m.sum_insured,
                    m.issues.join('; '),
                ])
            );
        default:
            return null;
    }
};

const Downloads = ({ result }: { result: ExtractResult }) => {
    const showToast = useToast();
    const [busy, setBusy] = useState(false);
    const base = result.document_type === 'insurance_policy' ? 'policy' : result.document_type;
    const csv = csvFor(result);

    const excel = async () => {
        setBusy(true);
        try {
            downloadBlob(`${base}.xlsx`, await exportExcel(result));
        } catch {
            showToast('Could not build the Excel file', 'error');
        } finally {
            setBusy(false);
        }
    };

    if (!result.data) return null;
    return (
        <Stack direction="row" spacing={0.5}>
            <Button
                size="small"
                onClick={() =>
                    downloadText(
                        `${base}.json`,
                        JSON.stringify(result.data, null, 2),
                        'application/json'
                    )
                }
            >
                JSON
            </Button>
            {csv && (
                <Button size="small" onClick={() => downloadText(`${base}.csv`, csv)}>
                    CSV
                </Button>
            )}
            <Button size="small" variant="outlined" disabled={busy} onClick={excel}>
                Excel
            </Button>
        </Stack>
    );
};
