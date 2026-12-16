import { ReactNode } from 'react';
import { Box, Typography } from '@mui/material';

export type Field = { label: string; value: ReactNode };

export default function FieldGrid({ fields, columns = 2 }: { fields: Field[]; columns?: number }) {
    return (
        <Box
            sx={{
                display: 'grid',
                gridTemplateColumns: { xs: 'repeat(2, 1fr)', sm: `repeat(${columns}, 1fr)` },
                columnGap: 3,
                rowGap: 1.5,
            }}
        >
            {fields.map((field) => (
                <Box key={field.label} sx={{ minWidth: 0 }}>
                    <Typography variant="caption" color="text.secondary">
                        {field.label}
                    </Typography>
                    <Typography variant="body2" sx={{ fontWeight: 500, overflowWrap: 'anywhere' }}>
                        {field.value ?? '—'}
                    </Typography>
                </Box>
            ))}
        </Box>
    );
}

export const SectionTitle = ({ children }: { children: ReactNode }) => (
    <Typography variant="subtitle2" sx={{ mt: 3, mb: 1 }}>
        {children}
    </Typography>
);
