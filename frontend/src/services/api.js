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
  forgotPassword: (email) =>
    api.post("/api/v1/auth/forgot-password", { email }),
  resetPassword: (token, new_password) =>
    api.post("/api/v1/auth/reset-password", { token, new_password }),
};

export const usersAPI = {
  list: () => api.get("/api/v1/users"),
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

export const investigationsAPI = {
  start: (issueId) => api.post(`/api/v1/issues/${issueId}/investigations`),
  listForIssue: (issueId) => api.get(`/api/v1/issues/${issueId}/investigations`),
  getDetail: (invId) => api.get(`/api/v1/investigations/${invId}`),
  proposeFix: (invId, targetFile = "app/services/metrics_service.py") =>
    api.post(`/api/v1/investigations/${invId}/propose-fix`, {
      target_file: targetFile,
    }),
  approveFix: (invId, fixProposalId, decision = "approved") =>
    api.post(`/api/v1/investigations/${invId}/approve-fix`, {
      fix_proposal_id: fixProposalId,
      decision,
    }),
  runTests: (invId, fixProposalId = null) =>
    api.post(`/api/v1/investigations/${invId}/run-tests`, {
      fix_proposal_id: fixProposalId,
    }),
  retry: (invId) => api.post(`/api/v1/investigations/${invId}/retry`),
  escalate: (invId, reason, recommendedAction) =>
    api.post(`/api/v1/investigations/${invId}/escalate`, {
      reason,
      recommended_action: recommendedAction,
    }),
};

export const prdAPI = {
  list: () => api.get("/api/v1/product-requirements"),
  create: (data) => api.post("/api/v1/product-requirements", data),
  get: (prdId) => api.get(`/api/v1/product-requirements/${prdId}`),
  analyze: (prdId) => api.post(`/api/v1/product-requirements/${prdId}/analyze`),
  challengeSolution: (prdId, proposedSolution) =>
    api.post(`/api/v1/product-requirements/${prdId}/challenge-solution`, {
      proposed_solution: proposedSolution,
    }),
  generatePrd: (prdId, extraContext = "") =>
    api.post(`/api/v1/product-requirements/${prdId}/generate-prd`, {
      extra_context: extraContext,
    }),
  submitReview: (prdId, approvalStatus, feedback = "") =>
    api.post(`/api/v1/product-requirements/${prdId}/reviews`, {
      approval_status: approvalStatus,
      feedback,
    }),
  createConflict: (prdId, data) =>
    api.post(`/api/v1/product-requirements/${prdId}/conflicts`, data),
  resolveConflict: (conflictId, data) =>
    api.post(`/api/v1/conflicts/${conflictId}/resolve`, data),
  generateTickets: (prdId) =>
    api.post(`/api/v1/product-requirements/${prdId}/generate-tickets`),
};

export const knowledgeAPI = {
  listSources: () => api.get("/api/v1/knowledge/sources"),
  createSource: (data) => api.post("/api/v1/knowledge/sources", data),
  ingestSource: (sourceId) =>
    api.post(`/api/v1/knowledge/sources/${sourceId}/ingest`),
  ask: (query, includeOutdated = true) =>
    api.post("/api/v1/knowledge/ask", {
      query,
      include_outdated: includeOutdated,
    }),
  submitFeedback: (data) => api.post("/api/v1/knowledge/feedback", data),
  listConflicts: () => api.get("/api/v1/knowledge/conflicts"),
};

export const ownershipAPI = {
  getIssueOwnership: (issueId) =>
    api.get(`/api/v1/issues/${issueId}/ownership`),
  listBlockers: (issueId) => api.get(`/api/v1/issues/${issueId}/blockers`),
  createBlocker: (issueId, data) =>
    api.post(`/api/v1/issues/${issueId}/blockers`, data),
  listFollowUps: () => api.get("/api/v1/follow-ups"),
  runDueFollowUps: () => api.post("/api/v1/follow-ups/run-due"),
  acknowledgeFollowUp: (id) =>
    api.post(`/api/v1/follow-ups/${id}/acknowledge`),
  completeFollowUp: (id) => api.post(`/api/v1/follow-ups/${id}/complete`),
  listNotifications: () => api.get("/api/v1/notifications"),
  markNotificationRead: (id) =>
    api.post(`/api/v1/notifications/${id}/read`),
  verifyIssue: (issueId, data) =>
    api.post(`/api/v1/issues/${issueId}/verification`, data),
  reopenIssue: (issueId, feedback) =>
    api.post(`/api/v1/issues/${issueId}/reopen`, { feedback }),
};

export default api;
