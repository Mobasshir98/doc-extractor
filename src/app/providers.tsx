'use client';

import { ReactNode, useState } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import ToastProvider from 'src/components/toast';
import ThemeProvider from 'src/theme';

export default function Providers({ children }: { children: ReactNode }) {
    const [queryClient] = useState(
        () =>
            new QueryClient({
                defaultOptions: { mutations: { retry: false } },
            })
    );

    return (
        <QueryClientProvider client={queryClient}>
            <ThemeProvider>
                <ToastProvider>{children}</ToastProvider>
            </ThemeProvider>
        </QueryClientProvider>
    );
}
