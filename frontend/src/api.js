const API = 'http://localhost:8000'

async function apiFetch(path, params = {}) {
  const url = new URL(API + path)
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null) url.searchParams.set(k, v)
  })
  const res = await fetch(url.toString())
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Network error' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export const api = {
  clusters: (params) => apiFetch('/clusters', params),
  clusterDetail: (id) => apiFetch(`/clusters/${id}`),
  clusterGraph: (id) => apiFetch(`/clusters/${id}/graph`),
  metrics: () => apiFetch('/metrics'),
  fpCost: () => apiFetch('/fp-cost'),
  datasetStats: () => apiFetch('/dataset-stats'),
}
