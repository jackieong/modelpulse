import { clsx } from 'clsx'

export function Card({ children, className, glow }) {
  return (
    <div className={clsx('card', glow && 'card--glow', className)}
      style={{
        background: 'var(--bg-card)',
        border: '1px solid var(--border)',
        borderRadius: 4,
        padding: '20px 24px',
        ...(glow ? { animation: 'glow-pulse 3s ease-in-out infinite' } : {}),
      }}>
      {children}
    </div>
  )
}

export function Stat({ label, value, unit, color = 'var(--accent)', size = 'lg' }) {
  const fontSize = size === 'lg' ? 32 : size === 'md' ? 22 : 16
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
      <span style={{ color: 'var(--text-secondary)', fontSize: 11, letterSpacing: '0.12em', textTransform: 'uppercase' }}>
        {label}
      </span>
      <span style={{ color, fontFamily: 'var(--font-mono)', fontSize, fontWeight: 700, lineHeight: 1 }}>
        {value ?? '—'}{unit && <span style={{ fontSize: fontSize * 0.5, color: 'var(--text-secondary)', marginLeft: 4 }}>{unit}</span>}
      </span>
    </div>
  )
}

export function Badge({ children, variant = 'default' }) {
  const colors = {
    default: { bg: 'var(--accent-dim)', color: 'var(--accent)' },
    danger: { bg: 'var(--danger-dim)', color: 'var(--danger)' },
    warning: { bg: 'var(--warning-dim)', color: 'var(--warning)' },
    success: { bg: 'var(--success-dim)', color: 'var(--success)' },
  }
  const { bg, color } = colors[variant] || colors.default
  return (
    <span style={{
      background: bg, color, border: `1px solid ${color}22`,
      padding: '2px 8px', borderRadius: 2, fontSize: 10,
      fontFamily: 'var(--font-mono)', letterSpacing: '0.08em',
      textTransform: 'uppercase', fontWeight: 500,
    }}>
      {children}
    </span>
  )
}

export function LiveDot({ color = 'var(--success)' }) {
  return (
    <span style={{
      display: 'inline-block', width: 7, height: 7, borderRadius: '50%',
      background: color, animation: 'pulse-dot 1.5s ease-in-out infinite',
      boxShadow: `0 0 6px ${color}`,
    }} />
  )
}

export function SectionTitle({ children, sub }) {
  return (
    <div style={{ marginBottom: 20 }}>
      <h2 style={{
        fontFamily: 'var(--font-display)', fontSize: 18, fontWeight: 800,
        color: 'var(--text-primary)', letterSpacing: '-0.01em',
      }}>
        {children}
      </h2>
      {sub && <p style={{ color: 'var(--text-secondary)', fontSize: 12, marginTop: 4 }}>{sub}</p>}
    </div>
  )
}

export function Button({ children, onClick, variant = 'primary', small, disabled }) {
  const styles = {
    primary: { background: 'var(--accent)', color: '#000', border: 'none' },
    ghost: { background: 'transparent', color: 'var(--accent)', border: '1px solid var(--border-bright)' },
    danger: { background: 'var(--danger)', color: '#fff', border: 'none' },
  }
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      style={{
        ...styles[variant],
        padding: small ? '5px 12px' : '8px 18px',
        borderRadius: 3, fontFamily: 'var(--font-mono)',
        fontSize: small ? 11 : 12, fontWeight: 500, cursor: disabled ? 'not-allowed' : 'pointer',
        opacity: disabled ? 0.5 : 1, letterSpacing: '0.05em', textTransform: 'uppercase',
        transition: 'opacity 0.15s',
      }}
    >
      {children}
    </button>
  )
}

export function Spinner() {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: 'var(--text-secondary)', fontSize: 12 }}>
      <div style={{
        width: 16, height: 16, border: '2px solid var(--border)',
        borderTopColor: 'var(--accent)', borderRadius: '50%',
        animation: 'spin 0.8s linear infinite',
      }} />
      Loading...
      <style>{`@keyframes spin { to { transform: rotate(360deg) } }`}</style>
    </div>
  )
}

export function EmptyState({ message = 'No data yet' }) {
  return (
    <div style={{
      padding: '48px 24px', textAlign: 'center',
      color: 'var(--text-dim)', fontFamily: 'var(--font-mono)', fontSize: 12,
      border: '1px dashed var(--border)', borderRadius: 4,
    }}>
      {message}
    </div>
  )
}
