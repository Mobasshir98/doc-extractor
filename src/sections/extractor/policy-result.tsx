import { Table, TableBody, TableCell, TableContainer, TableHead, TableRow } from '@mui/material';
import { Policy } from 'src/types';
import { formatDate, formatMoney, show } from 'src/utils/format';
import FieldGrid, { SectionTitle } from './field-grid';

export default function PolicyResult({ policy }: { policy: Policy }) {
    return (
        <>
            <FieldGrid
                columns={3}
                fields={[
                    { label: 'Insurer', value: show(policy.insurer) },
                    { label: 'Policy number', value: show(policy.policy_number) },
                    { label: 'Product', value: show(policy.product) },
                    { label: 'Policy type', value: show(policy.policy_type) },
                    { label: 'Policy holder', value: show(policy.policy_holder) },
                    { label: 'Nominee', value: show(policy.nominee) },
                    {
                        label: 'Period',
                        value: `${formatDate(policy.start_date)} to ${formatDate(policy.end_date)}`,
                    },
                    { label: 'Sum insured', value: formatMoney(policy.sum_insured) },
                ]}
            />
            <SectionTitle>Premium</SectionTitle>
            <FieldGrid
                columns={3}
                fields={[
                    { label: 'Net premium', value: formatMoney(policy.net_premium) },
                    { label: 'Tax', value: formatMoney(policy.tax_amount) },
                    { label: 'Total premium', value: formatMoney(policy.total_premium) },
                ]}
            />

            <SectionTitle>Insured members</SectionTitle>
            <TableContainer sx={{ border: '1px solid', borderColor: 'divider', borderRadius: 1.5 }}>
                <Table size="small">
                    <TableHead>
                        <TableRow>
                            <TableCell>Name</TableCell>
                            <TableCell>Relationship</TableCell>
                            <TableCell>Gender</TableCell>
                            <TableCell>Date of birth</TableCell>
                            <TableCell align="right">Age</TableCell>
                        </TableRow>
                    </TableHead>
                    <TableBody>
                        {policy.members.map((member, index) => (
                            <TableRow key={index}>
                                <TableCell>{member.name}</TableCell>
                                <TableCell>{show(member.relationship)}</TableCell>
                                <TableCell>{show(member.gender)}</TableCell>
                                <TableCell>{formatDate(member.date_of_birth)}</TableCell>
                                <TableCell align="right">{show(member.age)}</TableCell>
                            </TableRow>
                        ))}
                    </TableBody>
                </Table>
            </TableContainer>

            {policy.benefits.length > 0 && (
                <>
                    <SectionTitle>Benefits</SectionTitle>
                    <TableContainer
                        sx={{ border: '1px solid', borderColor: 'divider', borderRadius: 1.5 }}
                    >
                        <Table size="small">
                            <TableHead>
                                <TableRow>
                                    <TableCell>Benefit</TableCell>
                                    <TableCell>Limit</TableCell>
                                </TableRow>
                            </TableHead>
                            <TableBody>
                                {policy.benefits.map((benefit, index) => (
                                    <TableRow key={index}>
                                        <TableCell>{benefit.name}</TableCell>
                                        <TableCell>{show(benefit.limit)}</TableCell>
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>
                    </TableContainer>
                </>
            )}
        </>
    );
}
