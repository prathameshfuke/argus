const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/+$/, '');

async function apiFetch(path, params = {}) {
  const isAbsolute = /^https?:\/\//i.test(API_BASE);
  const url = isAbsolute
    ? new URL(API_BASE + path)
    : new URL(API_BASE + path, typeof window !== 'undefined' ? window.location.origin : 'http://localhost:8000');

  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null) url.searchParams.set(k, v);
  });
  const res = await fetch(url.toString());
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Network error' }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  clusters: (params) => apiFetch('/clusters', params),
  clusterDetail: (id) => apiFetch(`/clusters/${id}`),
  clusterGraph: (id) => apiFetch(`/clusters/${id}/graph`),
  metrics: () => apiFetch('/metrics'),
  fpCost: () => apiFetch('/fp-cost'),
  datasetStats: () => apiFetch('/dataset-stats'),
  config: () => apiFetch('/config'),
}
