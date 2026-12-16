'use client';

import { useState } from 'react';
import {
    Box,
    Chip,
    FormControlLabel,
    Stack,
    Switch,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    Typography,
} from '@mui/material';
import { alpha } from '@mui/material/styles';
import { Census, CensusMember } from 'src/types';
import { formatAmount, formatDate, show } from 'src/utils/format';
import { SectionTitle } from './field-grid';

const FIELD_LABELS: Record<string, string> = {
    employee_id: 'Employee code',
    employee_name: 'Employee name',
    member_name: 'Member name',
    relationship: 'Relationship',
    date_of_birth: 'Date of birth',
    gender: 'Gender',
    sum_insured: 'Sum insured',
};

export default function CensusResult({ census }: { census: Census }) {
    const [onlyIssues, setOnlyIssues] = useState(false);
    const members = census.members;
    const flagged = members.filter((m) => m.issues.length);
    const employees = new Set(members.map((m) => m.employee_id).filter(Boolean)).size;
    const shown = onlyIssues ? flagged : members;

    return (
        <>
            <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1.5 }}>
                <Stat label="Members" value={members.length} />
                <Stat label="Employees" value={employees} />
                <Stat
                    label="Dependents"
                    value={members.filter((m) => m.relationship !== 'Self').length}
                />
                <Stat label="Need a look" value={flagged.length} warn={flagged.length > 0} />
                <Stat label="Rows skipped" value={census.skipped.length} />
            </Stack>

            <SectionTitle>Columns the model found</SectionTitle>
            <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1 }}>
                {Object.entries(census.columns).map(([field, column]) => (
                    <Chip
                        key={field}
                        size="small"
                        variant="outlined"
                        label={`${FIELD_LABELS[field] ?? field} ← ${column.letter} “${column.header}”`}
                    />
                ))}
            </Stack>
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
                Headers on row {census.header_row} of sheet “{census.sheet}”. Every row below was
                read and cleaned in code.
            </Typography>

            <Stack direction="row" sx={{ alignItems: 'center', mt: 2, mb: 1 }}>
                <Typography variant="subtitle2" sx={{ flex: 1 }}>
                    Members
                </Typography>
                <FormControlLabel
                    control={
                        <Switch
                            size="small"
                            checked={onlyIssues}
                            onChange={(_, value) => setOnlyIssues(value)}
                        />
                    }
                    label={<Typography variant="body2">Only rows that need a look</Typography>}
                />
            </Stack>
            <TableContainer
                sx={{
                    maxHeight: 560,
                    border: '1px solid',
                    borderColor: 'divider',
                    borderRadius: 1.5,
                }}
            >
                <Table size="small" stickyHeader sx={{ '& td': { verticalAlign: 'top' } }}>
                    <TableHead>
                        <TableRow>
                            <TableCell>Row</TableCell>
                            <TableCell>Employee</TableCell>
                            <TableCell>Member</TableCell>
                            <TableCell>Relationship</TableCell>
                            <TableCell>Date of birth</TableCell>
                            <TableCell>Gender</TableCell>
                            <TableCell align="right">Sum insured</TableCell>
                        </TableRow>
                    </TableHead>
                    <TableBody>
                        {shown.map((member) => (
                            <MemberRow key={member.row} member={member} />
                        ))}
                    </TableBody>
                </Table>
            </TableContainer>
        </>
    );
}

const MemberRow = ({ member }: { member: CensusMember }) => {
    const hasIssues = member.issues.length > 0;
    return (
        <>
            <TableRow
                sx={(theme) => ({
                    bgcolor: hasIssues ? alpha(theme.palette.warning.main, 0.14) : undefined,
                    '& td': hasIssues ? { borderBottom: 'none' } : undefined,
                })}
            >
                <TableCell sx={{ color: 'text.secondary' }}>{member.row}</TableCell>
                <TableCell>
                    <Typography variant="body2">{show(member.employee_name)}</Typography>
                    <Typography variant="caption" color="text.secondary">
                        {show(member.employee_id)}
                    </Typography>
                </TableCell>
                <TableCell>{member.member_name}</TableCell>
                <TableCell>
                    <Cleaned
                        value={member.relationship}
                        raw={member.raw.relationship}
                        changed={differs(member.raw.relationship, member.relationship)}
                    />
                </TableCell>
                <TableCell sx={{ whiteSpace: 'nowrap' }}>
                    <Cleaned
                        value={formatDate(member.date_of_birth)}
                        raw={member.raw.date_of_birth}
                        changed={differs(member.raw.date_of_birth, member.date_of_birth)}
                    />
                    {member.age !== null && (
                        <Typography variant="caption" color="text.secondary">
                            {member.age} years
                        </Typography>
                    )}
                </TableCell>
                <TableCell>
                    <Cleaned
                        value={member.gender}
                        raw={member.raw.gender}
                        changed={differs(member.raw.gender, member.gender)}
                    />
                </TableCell>
                <TableCell align="right">
                    <Cleaned
                        value={formatAmount(member.sum_insured)}
                        raw={member.raw.sum_insured}
                        changed={differs(member.raw.sum_insured, member.sum_insured)}
                    />
                </TableCell>
            </TableRow>
            {hasIssues && (
                <TableRow sx={(theme) => ({ bgcolor: alpha(theme.palette.warning.main, 0.14) })}>
                    <TableCell />
                    <TableCell colSpan={6} sx={{ pt: 0 }}>
                        <Typography
                            variant="caption"
                            sx={{ color: 'warning.dark', fontWeight: 600 }}
                        >
                            {member.issues.join(' · ')}
                        </Typography>
                    </TableCell>
                </TableRow>
            )}
        </>
    );
};

// "SELF" -> "Self" or "3,00,000" -> 300000 is the same value, only "M" -> "Male" or
// "3L" -> 300000 is worth showing
const differs = (raw: string | null, clean: string | number | null) =>
    !!raw && raw.replace(/,/g, '').toLowerCase() !== String(clean ?? '').toLowerCase();

// the clean value, and what the sheet said when that was different
const Cleaned = ({
    value,
    raw,
    changed,
}: {
    value: string | null;
    raw: string | null;
    changed: boolean;
}) => (
    <Box>
        <Typography variant="body2" component="span">
            {show(value)}
        </Typography>
        {changed && (
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                was “{raw}”
            </Typography>
        )}
    </Box>
);

const Stat = ({ label, value, warn }: { label: string; value: number; warn?: boolean }) => (
    <Box
        sx={{
            px: 1.75,
            py: 1,
            border: '1px solid',
            borderColor: warn ? 'warning.main' : 'divider',
            borderRadius: 1.5,
        }}
    >
        <Typography
            variant="h6"
            sx={{ lineHeight: 1.2, color: warn ? 'warning.main' : 'text.primary' }}
        >
            {value}
        </Typography>
        <Typography variant="caption" color="text.secondary">
            {label}
        </Typography>
    </Box>
);
