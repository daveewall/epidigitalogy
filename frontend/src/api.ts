import axios from 'axios';

// Create an axios instance with base configuration
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || '',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const TOKEN_KEY = 'token';

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem(TOKEN_KEY);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Only force a redirect when we believed we were authenticated (expired/invalid
      // token). A 401 on the login form itself must NOT reload the page, or the
      // "Invalid username or password" error would be wiped before the user sees it.
      const hadToken = localStorage.getItem(TOKEN_KEY);
      localStorage.removeItem(TOKEN_KEY);
      const onLoginPage = window.location.pathname === '/login';
      if (hadToken && !onLoginPage) {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export default api;