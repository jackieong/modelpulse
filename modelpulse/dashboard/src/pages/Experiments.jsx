import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../api/client'
import { Card, SectionTitle, Badge, Button, EmptyState, Spinner, Stat } from '../components/UI'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { FlaskConical, Trophy } from 'lucide-react'

function ExperimentCard({ exp, onSelect, isSelected }) {
  const status = exp.winner_version ? 'complete' : 'running'
  return (
    <button onClick={() => onSelect(exp)}
      style={{
        width: '100%', textAlign: 'left', background: isSelected ? 'var(--accent-dim)' : 'var(--bg-card)',
        border: `1px solid ${isSelected ? 'var(--accent)' : 'var(--border)'}`,
        borderRadius: 4, padding: '16px 20px', cursor: 'pointer', marginBottom: 10,
        transition: 'all 0.15s',
      }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
        <span style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 14, color: 'var(--text-primary)' }}>
          {exp.name}
        </span>
        <Badge variant={status === 'complete' ? 'success' : 'default'}>
          {status === 'complete' ? 'COMPLETE' : 'RUNNING'}
        </Badge>
      </div>
      <div style={{ fontSize: 11, color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
        {exp.model_id} · {exp.version_a} vs {exp.version_b}
      </div>
      {exp.winner_version && (
        <div style={{ marginTop: 8, display: 'flex', alignItems: 'center', gap: 6, color: 'var(--success)', fontSize: 11 }}>
          <Trophy size={12} />
          Winner: {exp.winner_version}
        </div>
      )}
    </button>
  )
}

function CompareView({ expId }) {
  const qc = useQueryClient()
  const { data, isLoading } = useQuery({
    queryKey: ['compare', expId],
    queryFn: () => api.compareExperiment(expId),
    refetchInterval: 10000,
  })

  const winnerMutation = useMutation({
    mutationFn: (ver) => api.declareWinner(expId, ver),
    onSuccess: () => qc.invalidateQueries(['experiments']),
  })

  if (isLoading) return <Spinner />
  if (!data) return null

  const { version_a, version_b, p_value, significant, experiment } = data
  const isDone = !!experiment.winner_version

  const chartData = [
    { metric: 'Error Rate %', a: version_a.error_rate, b: version_b.error_rate },
    { metric: 'Avg Latency ms', a: version_a.avg_latency, b: version_b.avg_latency },
    { metric: 'P95 Latency ms', a: version_a.p95_latency, b: version_b.p95_latency },
  ]

  return (
    <div>
      {/* Stats comparison */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 24 }}>
        {[version_a, version_b].map((v, i) => (
          <Card key={v.version} glow={experiment.winner_version === v.version}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
              <span style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 16, color: i === 0 ? 'var(--accent)' : 'var(--warning)' }}>
                {v.version}
              </span>
              {experiment.winner_version === v.version && (
                <Badge variant="success"><Trophy size={10} style={{ marginRight: 4 }} />WINNER</Badge>
              )}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
              <Stat label="Error Rate" value={`${v.error_rate}%`} size="sm"
                color={v.error_rate > 10 ? 'var(--danger)' : 'var(--success)'} />
              <Stat label="Predictions" value={v.total?.toLocaleString()} size="sm" color="var(--text-primary)" />
              <Stat label="Avg Latency" value={v.avg_latency} unit="ms" size="sm" />
              <Stat label="P95 Latency" value={v.p95_latency} unit="ms" size="sm" color="var(--warning)" />
            </div>
            {!isDone && (
              <div style={{ marginTop: 16 }}>
                <Button small variant={i === 0 ? 'primary' : 'ghost'}
                  onClick={() => winnerMutation.mutate(v.version)}
                  disabled={winnerMutation.isPending}>
                  Declare Winner
                </Button>
              </div>
            )}
          </Card>
        ))}
      </div>

      {/* Significance */}
      <Card style={{ marginBottom: 24 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <Stat label="P-Value" value={p_value} size="md"
            color={significant ? 'var(--success)' : 'var(--text-secondary)'} />
          <div style={{ height: 40, width: 1, background: 'var(--border)' }} />
          <div>
            <Badge variant={significant ? 'success' : 'warning'}>
              {significant ? 'STATISTICALLY SIGNIFICANT' : 'NOT SIGNIFICANT (p > 0.05)'}
            </Badge>
            <p style={{ color: 'var(--text-secondary)', fontSize: 11, marginTop: 6 }}>
              {significant
                ? 'The difference in error rates is statistically significant.'
                : 'More data needed to reach significance.'}
            </p>
          </div>
        </div>
      </Card>

      {/* Bar chart */}
      <Card>
        <SectionTitle sub="Side-by-side metric comparison">Performance Comparison</SectionTitle>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={chartData} barGap={4}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis dataKey="metric" stroke="var(--text-dim)" tick={{ fill: 'var(--text-dim)', fontSize: 10 }} />
            <YAxis stroke="var(--text-dim)" tick={{ fill: 'var(--text-dim)', fontSize: 10 }} />
            <Tooltip
              contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', fontFamily: 'var(--font-mono)', fontSize: 11 }}
              labelStyle={{ color: 'var(--text-secondary)' }}
            />
            <Legend wrapperStyle={{ fontSize: 11, fontFamily: 'var(--font-mono)' }} />
            <Bar dataKey="a" name={version_a.version} fill="var(--accent)" fillOpacity={0.8} radius={[2, 2, 0, 0]} />
            <Bar dataKey="b" name={version_b.version} fill="var(--warning)" fillOpacity={0.8} radius={[2, 2, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>
    </div>
  )
}

export default function Experiments({ models }) {
  const [selected, setSelected] = useState(null)
  const [creating, setCreating] = useState(false)
  const [form, setForm] = useState({ name: '', model_id: '', version_a: '', version_b: '' })
  const qc = useQueryClient()

  const { data: experiments, isLoading } = useQuery({
    queryKey: ['experiments'],
    queryFn: api.experiments,
  })

  const createMutation = useMutation({
    mutationFn: api.createExperiment,
    onSuccess: (exp) => {
      qc.invalidateQueries(['experiments'])
      setCreating(false)
      setSelected(exp)
    },
  })

  return (
    <div style={{ padding: '32px 36px', flex: 1, overflowY: 'auto' }}>
      <div className="fade-in" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 28 }}>
        <div>
          <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 24, fontWeight: 800, letterSpacing: '-0.02em', marginBottom: 6 }}>
            A/B Experiments
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 12 }}>
            Compare model versions with statistical significance testing
          </p>
        </div>
        <Button onClick={() => setCreating(true)}>+ New Experiment</Button>
      </div>

      {creating && (
        <Card style={{ marginBottom: 24 }}>
          <SectionTitle>New Experiment</SectionTitle>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 16 }}>
            {[
              { field: 'name', placeholder: 'Experiment name' },
              { field: 'model_id', placeholder: 'Model ID (e.g. fraud-detector)' },
              { field: 'version_a', placeholder: 'Version A (control)' },
              { field: 'version_b', placeholder: 'Version B (challenger)' },
            ].map(({ field, placeholder }) => (
              <input key={field} placeholder={placeholder} value={form[field]}
                onChange={e => setForm(f => ({ ...f, [field]: e.target.value }))}
                style={{
                  background: 'var(--bg-secondary)', border: '1px solid var(--border-bright)',
                  borderRadius: 3, padding: '8px 12px', color: 'var(--text-primary)',
                  fontFamily: 'var(--font-mono)', fontSize: 12, outline: 'none',
                }}
              />
            ))}
          </div>
          <div style={{ display: 'flex', gap: 10 }}>
            <Button onClick={() => createMutation.mutate(form)} disabled={createMutation.isPending}>
              {createMutation.isPending ? 'Creating...' : 'Create'}
            </Button>
            <Button variant="ghost" onClick={() => setCreating(false)}>Cancel</Button>
          </div>
        </Card>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr', gap: 24 }}>
        <div className="fade-in-2">
          <div style={{ fontSize: 10, color: 'var(--text-dim)', letterSpacing: '0.12em', textTransform: 'uppercase', marginBottom: 12 }}>
            {experiments?.length ?? 0} experiments
          </div>
          {isLoading ? <Spinner /> :
            !experiments?.length ? <EmptyState message="No experiments yet" /> :
              experiments.map(exp => (
                <ExperimentCard key={exp.id} exp={exp}
                  isSelected={selected?.id === exp.id}
                  onSelect={setSelected} />
              ))
          }
        </div>

        <div className="fade-in-3">
          {selected ? (
            <>
              <div style={{ marginBottom: 20 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 4 }}>
                  <FlaskConical size={18} color="var(--accent)" />
                  <h2 style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 18 }}>
                    {selected.name}
                  </h2>
                </div>
                <p style={{ color: 'var(--text-secondary)', fontSize: 11, fontFamily: 'var(--font-mono)' }}>
                  Started {new Date(selected.start_time).toLocaleDateString()}
                </p>
              </div>
              <CompareView expId={selected.id} />
            </>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: 300 }}>
              <EmptyState message="Select an experiment to view results" />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
