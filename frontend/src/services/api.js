import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const TOKEN_KEY = "resolveai_access_token";

export const getStoredToken = () => sessionStorage.getItem(TOKEN_KEY);
export const setStoredToken = (token) => sessionStorage.setItem(TOKEN_KEY, token);
export const clearStoredToken = () => sessionStorage.removeItem(TOKEN_KEY);

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let onUnauthorizedCallback = null;
export const setOnUnauthorized = (cb) => {
  onUnauthorizedCallback = cb;
};

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      clearStoredToken();
      if (onUnauthorizedCallback) {
        onUnauthorizedCallback();
      }
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  register: (data) => api.post("/api/v1/auth/register", data),
  login: (data) => api.post("/api/v1/auth/login", data),
  me: () => api.get("/api/v1/auth/me"),
};

export const issuesAPI = {
  list: (params) => api.get("/api/v1/issues", { params }),
  get: (id) => api.get(`/api/v1/issues/${id}`),
  create: (data) => api.post("/api/v1/issues", data),
  update: (id, data) => api.patch(`/api/v1/issues/${id}`, data),
  remove: (id) => api.delete(`/api/v1/issues/${id}`),
};

export const conversationsAPI = {
  list: () => api.get("/api/v1/conversations"),
  create: (data) => api.post("/api/v1/conversations", data),
  get: (id) => api.get(`/api/v1/conversations/${id}`),
  getMessages: (id) => api.get(`/api/v1/conversations/${id}/messages`),
  sendMessage: (id, content) =>
    api.post(`/api/v1/conversations/${id}/messages`, { content }),
  getWorkflow: (id) => api.get(`/api/v1/conversations/${id}/workflow`),
  getClassificationHistory: (id) =>
    api.get(`/api/v1/conversations/${id}/classification-history`),
};

export default api;
