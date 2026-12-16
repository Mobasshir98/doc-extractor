import {
    Box,
    Stack,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    Tooltip,
    Typography,
} from '@mui/material';
import { alpha } from '@mui/material/styles';
import WarningAmberIcon from '@mui/icons-material/WarningAmber';
import { Check, Invoice, Party } from 'src/types';
import { formatAmount, formatDate, formatMoney, show } from 'src/utils/format';
import FieldGrid, { SectionTitle } from './field-grid';

type Props = { invoice: Invoice; checks: Check[] };

export default function InvoiceResult({ invoice, checks }: Props) {
    const warningFor = (field: string) =>
        checks.find((check) => check.level === 'warning' && check.field.startsWith(field))?.message;
    const money = (value: number | null) => formatMoney(value, invoice.currency);

    return (
        <>
            <FieldGrid
                columns={3}
                fields={[
                    { label: 'Invoice number', value: show(invoice.invoice_number) },
                    { label: 'Invoice date', value: formatDate(invoice.invoice_date) },
                    { label: 'Due date', value: formatDate(invoice.due_date) },
                    { label: 'Currency', value: show(invoice.currency) },
                    { label: 'Place of supply', value: show(invoice.place_of_supply) },
                    { label: 'Total', value: money(invoice.total) },
                ]}
            />
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mt: 2.5 }}>
                <PartyBox
                    title="Supplier"
                    party={invoice.supplier}
                    warning={warningFor('supplier')}
                />
                <PartyBox title="Buyer" party={invoice.buyer} warning={warningFor('buyer')} />
            </Stack>

            <SectionTitle>Line items</SectionTitle>
            <TableContainer sx={{ border: '1px solid', borderColor: 'divider', borderRadius: 1.5 }}>
                <Table size="small">
                    <TableHead>
                        <TableRow>
                            <TableCell>#</TableCell>
                            <TableCell>Description</TableCell>
                            <TableCell>HSN/SAC</TableCell>
                            <TableCell align="right">Qty</TableCell>
                            <TableCell align="right">Rate</TableCell>
                            <TableCell align="right">Amount</TableCell>
                        </TableRow>
                    </TableHead>
                    <TableBody>
                        {invoice.line_items.map((line, index) => {
                            const warning = warningFor(`line_items.${index}.`);
                            return (
                                <TableRow
                                    key={index}
                                    sx={(theme) => ({
                                        bgcolor: warning
                                            ? alpha(theme.palette.warning.main, 0.14)
                                            : undefined,
                                    })}
                                >
                                    <TableCell>{index + 1}</TableCell>
                                    <TableCell>{line.description}</TableCell>
                                    <TableCell>{show(line.hsn_sac)}</TableCell>
                                    <TableCell align="right">
                                        {formatAmount(line.quantity)}
                                    </TableCell>
                                    <TableCell align="right">
                                        {formatAmount(line.unit_price)}
                                    </TableCell>
                                    <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>
                                        {warning && (
                                            <Tooltip title={warning}>
                                                <WarningAmberIcon
                                                    color="warning"
                                                    sx={{
                                                        fontSize: 16,
                                                        mr: 0.5,
                                                        verticalAlign: 'text-bottom',
                                                    }}
                                                />
                                            </Tooltip>
                                        )}
                                        {formatAmount(line.amount)}
                                    </TableCell>
                                </TableRow>
                            );
                        })}
                    </TableBody>
                </Table>
            </TableContainer>

            <Stack spacing={0.75} sx={{ mt: 2, ml: 'auto', maxWidth: 320 }}>
                <TotalRow
                    label="Taxable value"
                    value={money(invoice.subtotal)}
                    warning={warningFor('subtotal')}
                />
                {invoice.taxes.map((tax, index) => (
                    <TotalRow
                        key={index}
                        label={
                            tax.rate_percent !== null
                                ? `${tax.name} @ ${tax.rate_percent}%`
                                : tax.name
                        }
                        value={money(tax.amount)}
                    />
                ))}
                <TotalRow
                    label="Total"
                    value={money(invoice.total)}
                    warning={warningFor('total')}
                    bold
                />
            </Stack>
            {invoice.amount_in_words && (
                <Typography
                    variant="caption"
                    color="text.secondary"
                    sx={{ display: 'block', mt: 1, textAlign: 'right' }}
                >
                    {invoice.amount_in_words}
                </Typography>
            )}
        </>
    );
}

const PartyBox = ({ title, party, warning }: { title: string; party: Party; warning?: string }) => (
    <Box
        sx={{
            flex: 1,
            p: 1.5,
            border: '1px solid',
            borderColor: 'divider',
            borderRadius: 1.5,
            minWidth: 0,
        }}
    >
        <Typography variant="caption" color="text.secondary">
            {title}
        </Typography>
        <Typography variant="body2" sx={{ fontWeight: 600 }}>
            {show(party.name)}
        </Typography>
        {party.address && (
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                {party.address}
            </Typography>
        )}
        <Typography variant="caption" sx={{ display: 'block', mt: 0.5 }}>
            GSTIN {show(party.gstin)}
            {warning && (
                <Tooltip title={warning}>
                    <WarningAmberIcon
                        color="warning"
                        sx={{ fontSize: 14, ml: 0.5, verticalAlign: 'text-bottom' }}
                    />
                </Tooltip>
            )}
        </Typography>
    </Box>
);

const TotalRow = ({
    label,
    value,
    warning,
    bold,
}: {
    label: string;
    value: string;
    warning?: string;
    bold?: boolean;
}) => (
    <Stack direction="row" sx={{ justifyContent: 'space-between', gap: 2 }}>
        <Typography
            variant="body2"
            color={bold ? 'text.primary' : 'text.secondary'}
            sx={{ fontWeight: bold ? 600 : 400 }}
        >
            {label}
        </Typography>
        <Typography variant="body2" sx={{ fontWeight: bold ? 700 : 500 }}>
            {warning && (
                <Tooltip title={warning}>
                    <WarningAmberIcon
                        color="warning"
                        sx={{ fontSize: 16, mr: 0.5, verticalAlign: 'text-bottom' }}
                    />
                </Tooltip>
            )}
            {value}
        </Typography>
    </Stack>
);
