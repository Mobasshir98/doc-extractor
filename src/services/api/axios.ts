import axios from 'axios';

const axiosInstance = axios.create({
    // same origin, next rewrites /api to the flask app
    baseURL: '/api',
    // two retries on a slow scan still fit in here
    timeout: 150_000,
});

export const getErrorMessage = (error: unknown) => {
    if (axios.isAxiosError(error)) {
        if (error.response?.data?.message) return error.response.data.message as string;
        if (error.response?.status === 413) return 'The file is larger than 4 MB.';
        if (error.code === 'ECONNABORTED') return 'The server took too long, please try again';
        return 'Could not reach the server, check your connection';
    }
    return 'Something went wrong';
};

export default axiosInstance;
