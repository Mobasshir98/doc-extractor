import { Box, Card, CardContent, Chip, Grid, Link, Stack, Typography } from '@mui/material';
import { REPO_URL } from './header';

const STEPS = [
    {
        title: '1. Read the file',
        text: 'Digital PDFs are read from their text layer. Scans and photos go to the model as page images. Excel and CSV files are read sheet by sheet.',
    },
    {
        title: '2. AI fills a fixed schema',
        text: 'Gemini answers with structured outputs: every field in one fixed shape, or null when the document does not say. For spreadsheets the model only maps the columns, and every row is read in code, so 5,000 rows cost the same as 15.',
    },
    {
        title: '3. Code checks the result',
        text: 'Line totals, tax, GSTIN checksums, dates, duplicates and family rules are checked in plain Python. Mistakes in the document get flagged instead of quietly copied.',
    },
];

const STACK = [
    'Python',
    'Flask',
    'Gemini',
    'Pydantic',
    'PyMuPDF',
    'openpyxl',
    'Next.js',
    'TypeScript',
    'Material UI',
];

export default function HowItWorks() {
    return (
        <Box sx={{ mt: 4 }}>
            <Typography variant="h6" sx={{ mb: 1.5 }}>
                How it works
            </Typography>
            <Grid container spacing={2}>
                {STEPS.map((step) => (
                    <Grid key={step.title} size={{ xs: 12, md: 4 }}>
                        <Card sx={{ height: '100%' }}>
                            <CardContent>
                                <Typography variant="subtitle2" sx={{ mb: 0.75 }}>
                                    {step.title}
                                </Typography>
                                <Typography variant="body2" color="text.secondary">
                                    {step.text}
                                </Typography>
                            </CardContent>
                        </Card>
                    </Grid>
                ))}
            </Grid>
            <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1, mt: 2 }}>
                {STACK.map((name) => (
                    <Chip key={name} label={name} size="small" variant="outlined" />
                ))}
            </Stack>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 3, pb: 2 }}>
                Built by Mobasshir Hasan.{' '}
                <Link href={REPO_URL} target="_blank" rel="noopener">
                    Code on GitHub
                </Link>
            </Typography>
        </Box>
    );
}
