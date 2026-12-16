export const downloadBlob = (fileName: string, blob: Blob) => {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = fileName;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
};

export const downloadText = (fileName: string, text: string, type = 'text/csv') =>
    downloadBlob(fileName, new Blob([text], { type }));

const csvCell = (value: unknown) => {
    if (value === null || value === undefined) return '';
    let text = String(value);
    // a cell starting with = or + would run as a formula in excel
    if (/^[=+@\t\r]/.test(text)) text = `'${text}`;
    return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
};

export const toCsv = (headers: string[], rows: unknown[][]) =>
    [headers, ...rows].map((row) => row.map(csvCell).join(',')).join('\n');
