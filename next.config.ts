import type { NextConfig } from 'next';

const nextConfig: NextConfig = {
    // /api is the flask app in api/index.py. on vercel that is a python function, in dev it
    // runs on its own port (npm run dev starts both)
    async rewrites() {
        return [
            {
                source: '/api/:path*',
                destination:
                    process.env.NODE_ENV === 'development'
                        ? 'http://127.0.0.1:5328/api/:path*'
                        : '/api/',
            },
        ];
    },
    experimental: {
        // a scan can take 30 s or more at the model, the dev proxy would give up at 30 s
        proxyTimeout: 120_000,
    },
};

export default nextConfig;
