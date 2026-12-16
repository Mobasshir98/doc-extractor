import { DocType } from 'src/types';

export type Sample = {
    id: string;
    file: string;
    title: string;
    description: string;
    tag: string;
    type: DocType;
};

// made up documents, see scripts/make_samples.py
export const SAMPLES: Sample[] = [
    {
        id: 'gst-invoice',
        file: 'gst-invoice.pdf',
        title: 'GST invoice',
        description: 'Digital PDF, read from its text layer',
        tag: 'PDF',
        type: 'auto',
    },
    {
        id: 'scanned-invoice',
        file: 'scanned-invoice.pdf',
        title: 'Scanned invoice',
        description: 'No text layer, read from the page image. Has one wrong line.',
        tag: 'Scan',
        type: 'auto',
    },
    {
        id: 'health-policy',
        file: 'health-policy.pdf',
        title: 'Health policy',
        description: 'Two page policy schedule with members and benefits',
        tag: 'PDF',
        type: 'auto',
    },
    {
        id: 'member-census',
        file: 'member-census.xlsx',
        title: 'Messy member list',
        description: 'Excel census with mixed dates, typos and a duplicate',
        tag: 'Excel',
        type: 'census',
    },
];
