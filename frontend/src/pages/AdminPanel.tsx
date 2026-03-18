import { useEffect, useState } from 'react'
import { Users, Activity, Database, Cpu, RefreshCw } from 'lucide-react'
import api from '../lib/api'
import { useAppStore } from '../store/appStore'

function InfoRow({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
      <span className="text-sm text-slate-400">{label}</span>
      <span className="text-sm font-semibold text-slate-200">{value}</span>
    </div>
  )
}

export default function AdminPanel() {
  const user = useAppStore(s => s.user)
  const [stats, setStats] = useState<any>(null)
  const [health, setHealth] = useState<'ok' | 'error' | 'loading'>('loading')

  const load = async () => {
    try {
      const [s, h] = await Promise.all([
        api.get('/dashboard/stats'),
        api.get('/health').catch(() => null),
      ])
      setStats(s.data)
      setHealth(h ? 'ok' : 'error')
    } catch {
      setHealth('error')
    }
  }

  useEffect(() => { load() }, [])

  if (user?.role !== 'admin') {
    return (
      <div className="glass-card p-10 text-center text-slate-500 text-sm">
        You do not have permission to access the Admin Panel.
      </div>
    )
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-100">Admin Panel</h1>
        <button onClick={load} className="btn-secondary !py-2 !px-3">
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* System Health */}
        <div className="glass-card p-5">
          <div className="flex items-center gap-2 mb-4">
            <Activity className="w-5 h-5 text-brand-400" />
            <h2 className="section-title">System Health</h2>
            <span className={`ml-auto badge ${health === 'ok' ? 'badge-green' : health === 'error' ? 'badge-red' : 'badge-gray'}`}>
              {health === 'ok' ? 'ONLINE' : health === 'error' ? 'DEGRADED' : 'CHECKING'}
            </span>
          </div>
          <div>
            <InfoRow label="FastAPI Backend"  value={health === 'ok' ? '✓ Running' : '✗ Unreachable'} />
            <InfoRow label="LLM Provider"     value={stats ? 'Groq (llama3-70b-8192)' : '—'} />
            <InfoRow label="Pipeline Agents"  value="8 agents active" />
            <InfoRow label="Celery Workers"   value="Async queue" />
            <InfoRow label="Object Storage"   value="MinIO" />
          </div>
        </div>

        {/* Document stats */}
        <div className="glass-card p-5">
          <div className="flex items-center gap-2 mb-4">
            <Database className="w-5 h-5 text-brand-400" />
            <h2 className="section-title">Document Statistics</h2>
          </div>
          {stats ? (
            <div>
              <InfoRow label="Total Documents"   value={stats.total_documents} />
              <InfoRow label="Auto-Processed"    value={stats.by_status?.complete ?? 0} />
              <InfoRow label="Pending Review"    value={stats.by_status?.pending_review ?? 0} />
              <InfoRow label="Failed / Escalated" value={stats.by_status?.failed ?? 0} />
              <InfoRow label="Avg Confidence"   value={`${(stats.avg_confidence_score * 100).toFixed(1)}%`} />
              <InfoRow label="Auto-Process Rate" value={`${(stats.auto_processed_rate * 100).toFixed(1)}%`} />
            </div>
          ) : <p className="text-sm text-slate-500">Loading…</p>}
        </div>

        {/* Current user */}
        <div className="glass-card p-5">
          <div className="flex items-center gap-2 mb-4">
            <Users className="w-5 h-5 text-brand-400" />
            <h2 className="section-title">Current Session</h2>
          </div>
          <div>
            <InfoRow label="Name"    value={user?.full_name || '—'} />
            <InfoRow label="Email"   value={user?.email || '—'} />
            <InfoRow label="Role"    value={user?.role || '—'} />
          </div>
        </div>

        {/* Seeded accounts */}
        <div className="glass-card p-5">
          <div className="flex items-center gap-2 mb-4">
            <Cpu className="w-5 h-5 text-brand-400" />
            <h2 className="section-title">Demo Accounts</h2>
          </div>
          <div className="text-xs space-y-2">
            {[
              { email: 'admin@docai.local',     pw: 'admin123',      role: 'admin' },
              { email: 'senior@docai.local',    pw: 'senior123',     role: 'senior_reviewer' },
              { email: 'analyst@docai.local',   pw: 'analyst123',    role: 'analyst' },
              { email: 'compliance@docai.local',pw: 'compliance123', role: 'compliance' },
              { email: 'viewer@docai.local',    pw: 'viewer123',     role: 'viewer' },
            ].map(u => (
              <div key={u.email} className="flex gap-2 items-center py-1.5 border-b border-white/5 last:border-0">
                <span className="text-slate-400 flex-1">{u.email}</span>
                <span className="badge badge-gray">{u.role}</span>
                <code className="text-slate-500">{u.pw}</code>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
