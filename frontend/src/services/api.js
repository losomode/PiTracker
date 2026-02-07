/**
 * API client for PiTracker backend
 */

import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Error handler
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

// ============================================================================
// Locations API
// ============================================================================

export const locationsApi = {
  getAll: () => api.get('/api/locations'),
  getById: (id) => api.get(`/api/locations/${id}`),
  create: (data) => api.post('/api/locations', data),
  update: (id, data) => api.put(`/api/locations/${id}`, data),
  delete: (id) => api.delete(`/api/locations/${id}`),
};

// ============================================================================
// Pis API
// ============================================================================

export const pisApi = {
  getAll: (params) => api.get('/api/pis', { params }),
  getById: (id) => api.get(`/api/pis/${id}`),
  create: (data) => api.post('/api/pis', data),
  update: (id, data) => api.put(`/api/pis/${id}`, data),
  delete: (id) => api.delete(`/api/pis/${id}`),
  inspect: (id) => api.post(`/api/pis/${id}/inspect`),
};

// ============================================================================
// Services API
// ============================================================================

export const servicesApi = {
  getByPiId: (piId) => api.get(`/api/services/pi/${piId}`),
  getById: (id) => api.get(`/api/services/${id}`),
  update: (id, data) => api.put(`/api/services/${id}`, data),
  delete: (id) => api.delete(`/api/services/${id}`),
};

// ============================================================================
// Discovery API (placeholder for Phase 3)
// ============================================================================

export const discoveryApi = {
  scan: () => api.post('/api/discover'),
  getStatus: () => api.get('/api/discover/status'),
};

// ============================================================================
// Export/Import API (placeholder for Phase 5)
// ============================================================================

export const exportApi = {
  exportData: (format = 'json') => api.get(`/api/export?format=${format}`),
  importData: (data) => api.post('/api/import', data),
};

export default api;
