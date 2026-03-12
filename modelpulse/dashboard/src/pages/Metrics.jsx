import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import { Card, SectionTitle, EmptyState, Spinner, Stat } from '../components/UI'

function ConfusionMatrix({ data }) {
  if (!data?.length) return <EmptyState message="No labeled predictions yet" />

  const labels = [...new Set([...data.map(d => d.predicted), ...data.map(d => d.actual)])].sort()
  const matrix = {}
  labels.forEach(a => { matrix[a] = {}; labels.forEach(p => { matrix[a][p] = 0 }) })
  data.forEach(({ predicted, actual, count }) => {
    if (matrix[actual]) matrix[actual][predicted] = (matrix[actual][predicted] || 0) + Number(count)
  })

  const maxVal = Math.max(...data.map(d => Number(d.count)), 1)

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
        <span style={{ color: 'var(--text-secondary)', fontSize: 11 }}>Actual ↓ / Predicted →</span>
      </div>
      <div style={{ overflowX: 'auto' }}>
        <table style={{ borderCollapse: 'collapse', fontFamily: 'var(--font-mono)', fontSize: 11 }}>
          <thead>
            <tr>
              <th style={{ padding: '6px 12px', color: 'var(--text-dim)', textAlign: 'left', fontWeight: 400 }}></th>
              {labels.map(l => (
                <th key={l} style={{ padding: '6px 12px', color: 'var(--accent)', fontWeight: 500, textAlign: 'center' }}>{l}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {labels.map(actual => (
              <tr key={actual}>
                <td style={{ padding: '6px 12px', color: 'var(--accent)', fontWeight: 500, whiteSpace: 'nowrap' }}>{actual}</td>
                {labels.map(predicted => {
                  const val = matrix[actual]?.[predicted] ?? 0
                  const isCorrect = actual === predicted
                  const intensity = val / maxVal
                  const bg = isCorrect
                    ? `rgba(0,255,157,${0.05 + intensity * 0.35})`
                    : val > 0 ? `rgba(255,77,106,${0.05 + intensity * 0.4})` : 'transparent'
                  return (
                    <td key={predicted} style={{
                      padding: '10px 16px', textAlign: 'center',
                      background: bg,
                      border: '1px solid var(--border)',
                      color: val > 0 ? (isCorrect ? 'var(--success)' : 'var(--danger)') : 'var(--text-dim)',
                      fontWeight: isCorrect ? 700 : 400, minWidth: 64,
                      transition: 'background 0.2s',
                    }}>
                      {val}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default function Metrics({ selectedModel }) {
  const { data: metrics, isLoading: loadingMetrics } = useQuery({
    queryKey: ['metrics', selectedModel?.model_id, 'all'],
    queryFn: () => api.metrics(selectedModel.model_id, selectedModel.version, 1440),
    enabled: !!selectedModel,
  })

  const { data: confusion, isLoading: loadingConf } = useQuery({
    queryKey: ['confusion', selectedModel?.model_id],
    queryFn: () => api.confusion(selectedModel.model_id, selectedModel.version),
    enabled: !!selectedModel,
  })

  if (!selectedModel) return (
    <div style={{ padding: '32px 36px' }}>
      <EmptyState message="Select a model from the sidebar" />
    </div>
  )

  const totalEvents = metrics?.latency?.reduce((s, r) => s + (r.count || 0), 0) ?? 0
  const avgP50 = metrics?.latency?.length
    ? Math.round(metrics.latency.reduce((s, r) => s + r.p50, 0) / metrics.latency.length)
    : null

  return (
    <div style={{ padding: '32px 36px', flex: 1, overflowY: 'auto' }}>
      <div className="fade-in" style={{ marginBottom: 28 }}>
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 24, fontWeight: 800, letterSpacing: '-0.02em', marginBottom: 6 }}>
          Model Metrics
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 12 }}>
          {selectedModel.model_id} · {selectedModel.version} · last 24 hours
        </p>
      </div>

      <div className="fade-in-2" style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 24 }}>
        <Card><Stat label="Total Predictions" value={totalEvents.toLocaleString()} color="var(--text-primary)" /></Card>
        <Card><Stat label="Avg P50 Latency" value={avgP50 ?? '—'} unit="ms" /></Card>
        <Card><Stat label="Error Rate" value={`${metrics?.error_rate ?? 0}%`}
          color={metrics?.error_rate > 10 ? 'var(--danger)' : 'var(--success)'} /></Card>
      </div>

      <div className="fade-in-3">
        <Card>
          <SectionTitle sub="Rows = actual labels, Columns = predicted labels">Confusion Matrix</SectionTitle>
          {loadingConf ? <Spinner /> : <ConfusionMatrix data={confusion} />}
        </Card>
      </div>
    </div>
  )
}
