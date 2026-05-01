import axios from 'axios';

const API_BASE = 'http://127.0.0.1:8420/api';

const api = axios.create({ baseURL: API_BASE, timeout: 120000 });

// ─── Health ──────────────────────────
export const getHealth = () => api.get('/health').then(r => r.data);

// ─── Folders ─────────────────────────
export const getFolders = () => api.get('/folders').then(r => r.data);
export const addFolder = (path, recursive = true) => api.post('/folders', { path, recursive }).then(r => r.data);
export const removeFolder = (id) => api.delete(`/folders/${id}`).then(r => r.data);

// ─── Indexing ────────────────────────
export const startIndexing = (folderId) => api.post('/indexing/start', null, { params: folderId ? { folder_id: folderId } : {} }).then(r => r.data);
export const getIndexingStatus = () => api.get('/indexing/status').then(r => r.data);
export const stopIndexing = () => api.post('/indexing/stop').then(r => r.data);

// ─── Documents ───────────────────────
export const getDocuments = (params = {}) => api.get('/documents', { params }).then(r => r.data);
export const getDocumentStats = () => api.get('/documents/stats').then(r => r.data);
export const getDocumentContent = (id) => `${API_BASE}/documents/${id}/content`;

// ─── Query ───────────────────────────
export const queryDocuments = (data) => api.post('/query', data).then(r => r.data);
export const searchDocuments = (data) => api.post('/query/search', data).then(r => r.data);

export default api;
