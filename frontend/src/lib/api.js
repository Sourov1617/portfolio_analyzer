import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';
const ML_API_URL = import.meta.env.VITE_ML_API_URL || 'http://localhost:5001';

// Create axios instance
const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Auth API
export const authAPI = {
  register: (data) => api.post('/api/auth/register', data),
  login: (data) => api.post('/api/auth/login', data),
  getMe: () => api.get('/api/auth/me'),
  updateProfile: (data) => api.put('/api/auth/profile', data),
};

// Portfolio API
export const portfolioAPI = {
  getAll: () => api.get('/api/portfolios'),
  getById: (id) => api.get(`/api/portfolios/${id}`),
  create: (data) => api.post('/api/portfolios', data),
  update: (id, data) => api.put(`/api/portfolios/${id}`, data),
  delete: (id) => api.delete(`/api/portfolios/${id}`),
  getPerformance: (id) => api.get(`/api/portfolios/${id}/performance`),
};

// Holdings API
export const holdingsAPI = {
  getByPortfolio: (portfolioId) => api.get(`/api/holdings/portfolio/${portfolioId}`),
  create: (data) => api.post('/api/holdings', data),
  update: (id, data) => api.put(`/api/holdings/${id}`, data),
  delete: (id) => api.delete(`/api/holdings/${id}`),
  updatePrice: (id, price) => api.put(`/api/holdings/${id}/update-price`, { current_price: price }),
};

// Stock API
export const stockAPI = {
  search: (query) => api.post('/api/stocks/search', { query }),
  getQuote: (ticker) => api.get(`/api/stocks/quote/${ticker}`),
};

// Analysis API (ML Service)
export const analysisAPI = {
  predict: (ticker, horizon = 7) => api.post('/api/analysis/predict', { ticker, horizon }),
  optimize: (portfolio_id, risk_tolerance) => api.post('/api/analysis/optimize', { portfolio_id, risk_tolerance }),
  getRiskMetrics: (portfolio_id) => api.post('/api/analysis/risk-metrics', { portfolio_id }),
  batchPredict: (portfolio_id, horizon = 7) => api.post('/api/analysis/batch-predict', { portfolio_id, horizon }),
  getPredictionHistory: (ticker, limit = 30) => api.get(`/api/analysis/predictions/history/${ticker}`, { params: { limit } }),
};

// Transaction API
export const transactionAPI = {
  getByPortfolio: (portfolioId, params = {}) => api.get(`/api/transactions/portfolio/${portfolioId}`, { params }),
  getByUser: (params = {}) => api.get('/api/transactions/user', { params }),
  create: (data) => api.post('/api/transactions', data),
  bulkUpload: (portfolioId, transactions) => api.post('/api/transactions/bulk', { portfolio_id: portfolioId, transactions }),
  delete: (id) => api.delete(`/api/transactions/${id}`),
  getStats: () => api.get('/api/transactions/stats/summary'),
};

// Risk Analysis API
export const riskAPI = {
  analyze: (portfolioId, startDate, endDate) => api.post('/api/risk/analyze', {
    portfolio_id: portfolioId,
    start_date: startDate,
    end_date: endDate
  }),
  getPredictions: (userId = null) => api.get(`/api/risk/predictions${userId ? `/${userId}` : ''}`),
  getFeatures: (userId = null) => api.get(`/api/risk/features${userId ? `/${userId}` : ''}`),
  getProfile: () => api.get('/api/risk/profile'),
  updateProfile: (data) => api.put('/api/risk/profile', data),
  getDashboard: () => api.get('/api/risk/dashboard'),
  validate: (predictionId, actualRiskScore, actualRiskLabel) => api.post('/api/risk/validate', {
    prediction_id: predictionId,
    actual_risk_score: actualRiskScore,
    actual_risk_label: actualRiskLabel
  }),
};

export default api;
