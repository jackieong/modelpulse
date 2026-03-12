import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import { Card, Stat, Badge, LiveDot, SectionTitle, EmptyState, Spinner } from '../components/UI'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts'

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{
      background: 'var(--bg-card)', border: '1px solid var(--border-bright)',
      padding: '10px 14px', borderRadius: 4, fontFamily: 'var(--font-mono)', fontSize: 11,
    }}>
      <div style={{ color: 'var(--text-secondary)', marginBottom: 6 }}>{label}</div>
      {payload.map(p => (
        <div key={p.name} style={{ color: p.color, marginBottom: 2 }}>
          {p.name}: <strong>{p.value}</strong>
        </div>
      ))}
    </div>
  )
}

export default function Overview({ selectedModel }) {
  const { data: metrics, isLoading } = useQuery({
    queryKey: ['metrics', selectedModel?.model_id, selectedModel?.version],
    queryFn: () => selectedModel ? api.metrics(selectedModel.model_id, selectedModel.version) : null,
    enabled: !!selectedModel,
  })

  const { data: models } = useQuery({ queryKey: ['models'], queryFn: api.models })

  const latestPsi = metrics?.drift?.[0]?.psi ?? null
  const hasDrift = latestPsi !== null && latestPsi > 0.2
  const latestP99 = metrics?.latency?.slice(-1)[0]?.p99 ?? null
  const totalEvents = metrics?.latency?.reduce((s, r) => s + (r.count || 0), 0) ?? 0

  return (
    <div style={{ padding: '32px 36px', flex: 1, overflowY: 'auto' }}>
      <div className="fade-in" style={{ marginBottom: 32 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
          <LiveDot color={hasDrift ? 'var(--danger)' : 'var(--success)'} />
          <h1 style={{
            fontFamily: 'var(--font-display)', fontSize: 28, fontWeight: 800,
            letterSpacing: '-0.02em',
          }}>
            {selectedModel ? selectedModel.model_id : 'Select a Model'}
          </h1>
          {selectedModel && (
            <Badge variant={hasDrift ? 'danger' : 'success'}>
              {hasDrift ? 'DRIFT DETECTED' : 'STABLE'}
            </Badge>
          )}
        </div>
        {selectedModel && (
          <span style={{ color: 'var(--text-secondary)', fontSize: 12, fontFamily: 'var(--font-mono)' }}>
            version {selectedModel.version} · {models?.length ?? 0} models monitored
          </span>
        )}
      </div>

      {!selectedModel ? (
        <EmptyState message="Select a model from the sidebar to view metrics" />
      ) : isLoading ? (
        <Spinner />
      ) : (
        <>
          {/* KPI row */}
          <div className="fade-in-2" style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 24 }}>
            <Card>
              <Stat label="Error Rate" value={`${metrics?.error_rate ?? 0}%`}
                color={metrics?.error_rate > 10 ? 'var(--danger)' : 'var(--success)'} />
            </Card>
            <Card>
              <Stat label="P99 Latency" value={latestP99 ?? '—'} unit="ms"
                color={latestP99 > 200 ? 'var(--warning)' : 'var(--accent)'} />
            </Card>
            <Card>
              <Stat label="PSI Score" value={latestPsi?.toFixed(4) ?? '—'}
                color={hasDrift ? 'var(--danger)' : 'var(--success)'} />
            </Card>
            <Card>
              <Stat label="Events (window)" value={totalEvents.toLocaleString()} color="var(--text-primary)" />
            </Card>
          </div>

          {/* Latency chart */}
          <div className="fade-in-3" style={{ marginBottom: 24 }}>
            <Card>
              <SectionTitle sub="5-minute buckets">Latency Percentiles</SectionTitle>
              {metrics?.latency?.length ? (
                <ResponsiveContainer width="100%" height={220}>
                  <LineChart data={metrics.latency}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="time" tickFormatter={t => t.slice(11, 16)}
                      stroke="var(--text-dim)" tick={{ fill: 'var(--text-dim)', fontSize: 10 }} />
                    <YAxis stroke="var(--text-dim)" tick={{ fill: 'var(--text-dim)', fontSize: 10 }}
                      unit="ms" />
                    <Tooltip content={<CustomTooltip />} />
                    <Line type="monotone" dataKey="p50" stroke="var(--accent)" strokeWidth={1.5} dot={false} name="p50" />
                    <Line type="monotone" dataKey="p95" stroke="var(--warning)" strokeWidth={1.5} dot={false} name="p95" />
                    <Line type="monotone" dataKey="p99" stroke="var(--danger)" strokeWidth={1.5} dot={false} name="p99" />
                  </LineChart>
                </ResponsiveContainer>
              ) : <EmptyState message="No latency data in this window" />}
            </Card>
          </div>

          {/* Drift chart */}
          <div className="fade-in-4">
            <Card glow={hasDrift}>
              <SectionTitle sub="Population Stability Index — threshold 0.2">
                Drift Score History
                {hasDrift && <Badge variant="danger" style={{ marginLeft: 12 }}>ALERT</Badge>}
              </SectionTitle>
              {metrics?.drift?.length ? (
                <ResponsiveContainer width="100%" height={200}>
                  <LineChart data={[...metrics.drift].reverse()}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="time" tickFormatter={t => t.slice(5, 16)}
                      stroke="var(--text-dim)" tick={{ fill: 'var(--text-dim)', fontSize: 10 }} />
                    <YAxis stroke="var(--text-dim)" tick={{ fill: 'var(--text-dim)', fontSize: 10 }} domain={[0, 'auto']} />
                    <Tooltip content={<CustomTooltip />} />
                    <ReferenceLine y={0.2} stroke="var(--danger)" strokeDasharray="4 2"
                      label={{ value: 'threshold', fill: 'var(--danger)', fontSize: 10 }} />
                    <Line type="monotone" dataKey="psi"
                      stroke={hasDrift ? 'var(--danger)' : 'var(--success)'}
                      strokeWidth={2} dot={false} name="PSI" />
                  </LineChart>
                </ResponsiveContainer>
              ) : <EmptyState message="Drift scores computed every 50 events" />}
            </Card>
          </div>
        </>
      )}
    </div>
  )
}
