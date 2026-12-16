'use client';

import { createContext, ReactNode, useCallback, useContext, useState } from 'react';
import { Alert, AlertColor, Snackbar } from '@mui/material';

type ShowToast = (message: string, severity?: AlertColor) => void;

const ToastContext = createContext<ShowToast>(() => {});

export const useToast = () => useContext(ToastContext);

export default function ToastProvider({ children }: { children: ReactNode }) {
    const [toast, setToast] = useState<{ message: string; severity: AlertColor; key: number }>();
    const [open, setOpen] = useState(false);

    const showToast = useCallback<ShowToast>((message, severity = 'success') => {
        setToast({ message, severity, key: Date.now() });
        setOpen(true);
    }, []);

    return (
        <ToastContext value={showToast}>
            {children}
            <Snackbar
                key={toast?.key}
                open={open}
                autoHideDuration={4500}
                onClose={(_, reason) => reason !== 'clickaway' && setOpen(false)}
                anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
            >
                <Alert
                    severity={toast?.severity}
                    variant="filled"
                    onClose={() => setOpen(false)}
                    sx={{ width: '100%' }}
                >
                    {toast?.message}
                </Alert>
            </Snackbar>
        </ToastContext>
    );
}
