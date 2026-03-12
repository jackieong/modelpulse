import { NavLink } from 'react-router-dom'
import { Activity, FlaskConical, LayoutDashboard, Zap } from 'lucide-react'
import { LiveDot } from './UI'

const NAV = [
  { to: '/', icon: LayoutDashboard, label: 'Overview' },
  { to: '/metrics', icon: Activity, label: 'Metrics' },
  { to: '/experiments', icon: FlaskConical, label: 'Experiments' },
]

export default function Sidebar({ models, selectedModel, onSelectModel }) {
  return (
    <aside style={{
      width: 220, minHeight: '100vh', background: 'var(--bg-secondary)',
      borderRight: '1px solid var(--border)', display: 'flex',
      flexDirection: 'column', flexShrink: 0,
    }}>
      {/* Logo */}
      <div style={{
        padding: '24px 20px 20px', borderBottom: '1px solid var(--border)',
        display: 'flex', alignItems: 'center', gap: 10,
      }}>
        <div style={{
          width: 28, height: 28, background: 'var(--accent)',
          borderRadius: 4, display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <Zap size={16} color="#000" fill="#000" />
        </div>
        <div>
          <div style={{ fontFamily: 'var(--font-display)', fontWeight: 800, fontSize: 15, letterSpacing: '-0.02em' }}>
            ModelPulse
          </div>
          <div style={{ fontSize: 9, color: 'var(--text-secondary)', letterSpacing: '0.12em', textTransform: 'uppercase' }}>
            ML Observability
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ padding: '16px 12px', display: 'flex', flexDirection: 'column', gap: 2 }}>
        {NAV.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to} to={to} end={to === '/'}
            style={({ isActive }) => ({
              display: 'flex', alignItems: 'center', gap: 10,
              padding: '8px 10px', borderRadius: 3, textDecoration: 'none',
              color: isActive ? 'var(--accent)' : 'var(--text-secondary)',
              background: isActive ? 'var(--accent-dim)' : 'transparent',
              fontFamily: 'var(--font-mono)', fontSize: 12, fontWeight: isActive ? 500 : 400,
              transition: 'all 0.15s',
              letterSpacing: '0.03em',
            })}
          >
            <Icon size={14} />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Model selector */}
      {models?.length > 0 && (
        <div style={{ padding: '16px 12px', borderTop: '1px solid var(--border)', marginTop: 'auto' }}>
          <div style={{
            fontSize: 10, color: 'var(--text-dim)', letterSpacing: '0.12em',
            textTransform: 'uppercase', marginBottom: 10, paddingLeft: 2,
          }}>
            Active Model
          </div>
          {models.map(m => {
            const key = `${m.model_id}:${m.version}`
            const isSelected = selectedModel?.model_id === m.model_id && selectedModel?.version === m.version
            return (
              <button key={key} onClick={() => onSelectModel(m)}
                style={{
                  width: '100%', textAlign: 'left', padding: '7px 10px',
                  background: isSelected ? 'var(--accent-dim)' : 'transparent',
                  border: isSelected ? '1px solid var(--border-bright)' : '1px solid transparent',
                  borderRadius: 3, cursor: 'pointer', marginBottom: 2,
                  display: 'flex', flexDirection: 'column', gap: 2,
                }}>
                <span style={{ color: isSelected ? 'var(--accent)' : 'var(--text-primary)', fontSize: 11, fontFamily: 'var(--font-mono)' }}>
                  {m.model_id}
                </span>
                <span style={{ color: 'var(--text-dim)', fontSize: 10 }}>{m.version}</span>
              </button>
            )
          })}
        </div>
      )}

      {/* Status */}
      <div style={{ padding: '12px 20px', borderTop: '1px solid var(--border)', display: 'flex', alignItems: 'center', gap: 8 }}>
        <LiveDot />
        <span style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em' }}>SYSTEM LIVE</span>
      </div>
    </aside>
  )
}
