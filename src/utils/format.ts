const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

// en-IN groups as 1,58,700, which is how the documents print it
const amountFormat = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 });

export const formatAmount = (value: number | null | undefined) =>
    value === null || value === undefined ? '—' : amountFormat.format(value);

export const formatMoney = (value: number | null | undefined, currency?: string | null) => {
    if (value === null || value === undefined) return '—';
    const symbol = !currency || currency === 'INR' ? '₹' : `${currency} `;
    return `${symbol}${amountFormat.format(value)}`;
};

// 2026-12-04 -> 04 Dec 2026, without timezones moving the day
export const formatDate = (value: string | null | undefined) => {
    if (!value) return '—';
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
    if (!match) return value;
    return `${match[3]} ${MONTHS[Number(match[2]) - 1]} ${match[1]}`;
};

export const formatBytes = (bytes: number) =>
    bytes < 1024 * 1024
        ? `${Math.round(bytes / 1024)} KB`
        : `${(bytes / 1024 / 1024).toFixed(1)} MB`;

export const formatSeconds = (ms: number) => `${(ms / 1000).toFixed(1)} s`;

export const show = (value: string | number | null | undefined) =>
    value === null || value === undefined || value === '' ? '—' : String(value);
