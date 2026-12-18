const API_BASE = import.meta.env.VITE_BACKEND_API_URL;

export const endpoints = {
  allTSNE: `${API_BASE}/all_TSNE/`,
  randomTSNE: `${API_BASE}/random_TSNE/`,
};