export type DocType = 'auto' | 'invoice' | 'insurance_policy' | 'census';

export type CheckLevel = 'ok' | 'warning' | 'info';

export type Check = { level: CheckLevel; field: string; message: string };

export type Party = { name: string | null; address: string | null; gstin: string | null };

export type LineItem = {
    description: string;
    hsn_sac: string | null;
    quantity: number | null;
    unit_price: number | null;
    amount: number | null;
};

export type TaxLine = { name: string; rate_percent: number | null; amount: number | null };

export type Invoice = {
    invoice_number: string | null;
    invoice_date: string | null;
    due_date: string | null;
    currency: string | null;
    place_of_supply: string | null;
    supplier: Party;
    buyer: Party;
    line_items: LineItem[];
    subtotal: number | null;
    taxes: TaxLine[];
    total: number | null;
    amount_in_words: string | null;
};

export type InsuredMember = {
    name: string;
    relationship: string | null;
    gender: string | null;
    date_of_birth: string | null;
    age: number | null;
};

export type Policy = {
    insurer: string | null;
    policy_number: string | null;
    product: string | null;
    policy_type: string | null;
    policy_holder: string | null;
    start_date: string | null;
    end_date: string | null;
    sum_insured: number | null;
    net_premium: number | null;
    tax_amount: number | null;
    total_premium: number | null;
    nominee: string | null;
    members: InsuredMember[];
    benefits: { name: string; limit: string | null }[];
};

export type CensusMember = {
    row: number;
    employee_id: string | null;
    employee_name: string | null;
    member_name: string;
    relationship: string | null;
    date_of_birth: string | null;
    age: number | null;
    gender: string | null;
    sum_insured: number | null;
    raw: {
        relationship: string | null;
        date_of_birth: string | null;
        gender: string | null;
        sum_insured: string | null;
    };
    issues: string[];
    notes: string[];
};

export type Census = {
    sheet: string;
    header_row: number;
    columns: Record<string, { letter: string; header: string }>;
    members: CensusMember[];
    skipped: { row: number; reason: string; text: string }[];
};

type ResultBase = {
    summary: string;
    method: 'text' | 'vision' | 'sheet';
    pages: { total: number; read: number };
    usage: { input_tokens: number; output_tokens: number };
    checks: Check[];
    model: string;
    time_ms: number;
    file: { name: string; kind: string; mime: string; bytes: number };
    // set on the saved sample results
    saved_at?: string;
};

export type ExtractResult =
    | (ResultBase & { document_type: 'invoice'; data: Invoice })
    | (ResultBase & { document_type: 'insurance_policy'; data: Policy })
    | (ResultBase & { document_type: 'census'; data: Census; source_rows: string[][] })
    | (ResultBase & { document_type: 'other'; data: null });
