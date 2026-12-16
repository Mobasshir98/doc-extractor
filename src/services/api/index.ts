import { DocType, ExtractResult } from 'src/types';
import axiosInstance from './axios';

export const extractFile = async (file: File, type: DocType) => {
    const form = new FormData();
    form.append('file', file);
    form.append('type', type);
    const { data } = await axiosInstance.post<ExtractResult>('/extract', form);
    return data;
};

export const exportExcel = async (result: ExtractResult) => {
    // the raw sheet is only for the preview, the export builds its own tables
    const body = { ...result, source_rows: undefined };
    const { data } = await axiosInstance.post<Blob>('/export', body, { responseType: 'blob' });
    return data;
};

export const loadSavedResult = async (id: string) => {
    const response = await fetch(`/samples/${id}.json`);
    if (!response.ok) return null;
    return (await response.json()) as ExtractResult;
};

export const loadSampleFile = async (file: string) => {
    const response = await fetch(`/samples/${file}`);
    const blob = await response.blob();
    return new File([blob], file, { type: blob.type });
};
