import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Handle 401 — auto logout
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/auth';
    }
    return Promise.reject(err);
  }
);

// ── Auth ─────────────────────────────────────────────────────────────────────
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  me: () => api.get('/auth/me'),
};

// ── Scans ─────────────────────────────────────────────────────────────────────
export const scansAPI = {
  predict: (formData) =>
    api.post('/scans/predict', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  getHistory: (page = 1, perPage = 10, tumorClass = null) => {
    const params = { page, per_page: perPage };
    if (tumorClass) params.tumor_class = tumorClass;
    return api.get('/scans/', { params });
  },
  getDashboard: () => api.get('/scans/dashboard'),
  getScan: (id) => api.get(`/scans/${id}`),
  deleteScan: (id) => api.delete(`/scans/${id}`),
  getHeatmapUrl: (id) => `${API_BASE}/scans/${id}/heatmap`,
  getOriginalUrl: (id) => `${API_BASE}/scans/${id}/original`,
  getReportUrl: (id) => `${API_BASE}/scans/${id}/report`,
};

export default api;
