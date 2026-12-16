'use client';

import {
    Box,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
} from '@mui/material';
import { alpha } from '@mui/material/styles';
import { Census } from 'src/types';

const letter = (index: number) => {
    let text = '';
    let n = index + 1;
    while (n) {
        const rest = (n - 1) % 26;
        text = String.fromCharCode(65 + rest) + text;
        n = Math.floor((n - 1) / 26);
    }
    return text;
};

type Props = {
    rows: string[][];
    census: Census;
    height: { xs: number; lg: number };
};

// the sheet as uploaded, so the messy source sits next to the clean list
export default function SheetPreview({ rows, census, height }: Props) {
    const width = Math.max(...rows.map((row) => row.length), 0);
    const flagged = new Set(census.members.filter((m) => m.issues.length).map((m) => m.row));
    const skipped = new Set(census.skipped.map((s) => s.row));
    const mapped = new Set(Object.values(census.columns).map((c) => c.letter));

    return (
        <TableContainer
            sx={{
                maxHeight: height,
                border: '1px solid',
                borderColor: 'divider',
                borderRadius: 1.5,
            }}
        >
            <Table size="small" stickyHeader sx={{ '& td, & th': { fontSize: 12, py: 0.5 } }}>
                <TableHead>
                    <TableRow>
                        <TableCell sx={{ width: 36 }} />
                        {Array.from({ length: width }, (_, i) => (
                            <TableCell
                                key={i}
                                align="center"
                                sx={{
                                    color: mapped.has(letter(i))
                                        ? 'primary.main'
                                        : 'text.secondary',
                                }}
                            >
                                {letter(i)}
                            </TableCell>
                        ))}
                    </TableRow>
                </TableHead>
                <TableBody>
                    {rows.map((row, index) => {
                        const number = index + 1;
                        const isHeader = number === census.header_row;
                        // a title or note alone in column A runs across the empty cells, like excel
                        const onlyFirst = !!row[0] && row.slice(1).every((cell) => !cell);
                        return (
                            <TableRow
                                key={number}
                                sx={(theme) => ({
                                    bgcolor: isHeader
                                        ? alpha(theme.palette.primary.main, 0.12)
                                        : flagged.has(number)
                                          ? alpha(theme.palette.warning.main, 0.14)
                                          : undefined,
                                    '& td': skipped.has(number)
                                        ? { color: 'text.disabled', textDecoration: 'line-through' }
                                        : undefined,
                                })}
                            >
                                <TableCell sx={{ color: 'text.secondary' }}>{number}</TableCell>
                                {onlyFirst && (
                                    <TableCell colSpan={width} sx={{ whiteSpace: 'nowrap' }}>
                                        {row[0]}
                                    </TableCell>
                                )}
                                {!onlyFirst &&
                                    Array.from({ length: width }, (_, i) => (
                                        <TableCell
                                            key={i}
                                            sx={{
                                                whiteSpace: 'nowrap',
                                                fontWeight: isHeader ? 600 : undefined,
                                                maxWidth: 220,
                                                overflow: 'hidden',
                                                textOverflow: 'ellipsis',
                                            }}
                                        >
                                            {row[i] ?? ''}
                                        </TableCell>
                                    ))}
                            </TableRow>
                        );
                    })}
                </TableBody>
            </Table>
            {rows.length >= 200 && (
                <Box sx={{ p: 1, fontSize: 12, color: 'text.secondary' }}>First 200 rows shown</Box>
            )}
        </TableContainer>
    );
}
