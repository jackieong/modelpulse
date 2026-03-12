const BASE = '/api'

async function get(path) {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

async function post(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export const api = {
  health: () => get('/health'),
  models: () => get('/models'),
  metrics: (modelId, version, windowMinutes = 60) =>
    get(`/metrics/${modelId}?${version ? `version=${version}&` : ''}window_minutes=${windowMinutes}`),
  confusion: (modelId, version) =>
    get(`/confusion/${modelId}${version ? `?version=${version}` : ''}`),
  experiments: () => get('/experiments'),
  createExperiment: (body) => post('/experiments', body),
  compareExperiment: (id) => get(`/experiments/${id}/compare`),
  declareWinner: (id, winner_version) => post(`/experiments/${id}/winner`, { winner_version }),
}
