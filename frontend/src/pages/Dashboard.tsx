import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  FileText, CheckCircle2, Clock, AlertTriangle,
} from 'lucide-react'
import api from '../lib/api'
import DocumentUploader from '../components/DocumentUploader'
import PipelineStatus from '../components/PipelineStatus'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend
} from 'recharts'

const PIE_COLORS = ['#6370f5', '#34d399', '#fbbf24', '#f87171', '#a78bfa', '#60a5fa', '#fb923c']

function StatCard({ icon: Icon, label, value, color }: any) {
  return (
    <div className="stat-card">
      <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${color}`}>
        <Icon className="w-5 h-5" />
      </div>
      <p className="text-2xl font-bold text-slate-100">{value}</p>
      <p className="text-xs text-slate-400">{label}</p>
    </div>
  )
}

export default function Dashboard() {
  const [stats, setStats] = useState<any>(null)
  const [recentDocs, setRecentDocs] = useState<any[]>([])
  const [activeDocId, setActiveDocId] = useState<string | null>(null)
  const navigate = useNavigate()

  const loadStats = async () => {
    try {
      const [s, d] = await Promise.all([
        api.get('/dashboard/stats'),
        api.get('/documents/?limit=6'),
      ])
      setStats(s.data)
      setRecentDocs(d.data.documents || [])
    } catch { /* silent */ }
  }

  useEffect(() => {
    loadStats()
    const i = setInterval(loadStats, 20000)
    return () => clearInterval(i)
  }, [])

  const byType = stats
    ? Object.entries(stats.by_doc_type || {}).map(([name, value]) => ({ name, value }))
    : []

  const byStatus = stats
    ? Object.entries(stats.by_status || {}).map(([name, value]) => ({ name, value: value as number }))
    : []

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Stat cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard icon={FileText}    label="Total Documents"  value={stats?.total_documents ?? '—'}          color="bg-brand-900/60 text-brand-400" />
        <StatCard icon={CheckCircle2} label="Auto-Processed"  value={stats?.by_status?.complete ?? '—'}      color="bg-emerald-900/60 text-emerald-400" />
        <StatCard icon={Clock}       label="Pending Review"   value={stats?.by_status?.pending_review ?? '—'} color="bg-yellow-900/60 text-yellow-400" />
        <StatCard icon={AlertTriangle} label="Failed / Escalated" value={(stats?.by_status?.failed ?? 0)}   color="bg-red-900/60 text-red-400" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Upload widget */}
        <div className="space-y-4">
          <DocumentUploader onUploadComplete={id => { setActiveDocId(id); loadStats() }} />
          {activeDocId && (
            <PipelineStatus docId={activeDocId} onComplete={loadStats} />
          )}
        </div>

        {/* Charts */}
        <div className="space-y-4">
          {byType.length > 0 && (
            <div className="glass-card p-5">
              <h3 className="section-title mb-4">Document Types</h3>
              <ResponsiveContainer width="100%" height={180}>
                <PieChart>
                  <Pie data={byType} cx="50%" cy="50%" outerRadius={70} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine={false} fontSize={11}>
                    {byType.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#1a1d27', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}

          {byStatus.length > 0 && (
            <div className="glass-card p-5">
              <h3 className="section-title mb-4">Processing Status</h3>
              <ResponsiveContainer width="100%" height={160}>
                <BarChart data={byStatus} margin={{ left: -10 }}>
                  <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#64748b' }} />
                  <YAxis tick={{ fontSize: 10, fill: '#64748b' }} />
                  <Tooltip contentStyle={{ background: '#1a1d27', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 12 }} />
                  <Bar dataKey="value" fill="#6370f5" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Recent documents */}
      {recentDocs.length > 0 && (
        <div className="glass-card p-5">
          <h3 className="section-title mb-4">Recent Documents</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-slate-500 border-b border-white/5">
                  <th className="pb-2 pr-4 font-medium">File</th>
                  <th className="pb-2 pr-4 font-medium">Type</th>
                  <th className="pb-2 pr-4 font-medium">Priority</th>
                  <th className="pb-2 pr-4 font-medium">Status</th>
                  <th className="pb-2 pr-4 font-medium">Routed To</th>
                  <th className="pb-2 font-medium">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.03]">
                {recentDocs.map(doc => (
                  <tr 
                    key={doc.id} 
                    onClick={() => navigate(`/document/${doc.id}`)}
                    className="hover:bg-white/[0.05] transition-colors cursor-pointer group"
                  >
                    <td className="py-2.5 pr-4 text-brand-300 font-medium group-hover:text-brand-400 transition-colors truncate max-w-[160px]">{doc.file_name || doc.id}</td>
                    <td className="py-2.5 pr-4 text-slate-400">{doc.doc_type || '—'}</td>
                    <td className="py-2.5 pr-4">{(() => {
                        const p = (doc.priority || '').toLowerCase()
                        const cls = p === 'urgent' || p === 'critical' ? 'badge-red'
                                  : p === 'high' || p === 'standard' ? 'badge-yellow'
                                  : p === 'low' ? 'badge-blue'
                                  : 'badge-gray'
                        return <span className={`badge ${cls}`}>{doc.priority || '—'}</span>
                      })()}</td>
                    <td className="py-2.5 pr-4"><span className={`badge ${doc.status === 'COMPLETE' ? 'badge-green' : doc.status === 'PENDING_REVIEW' ? 'badge-yellow' : doc.status === 'FAILED' ? 'badge-red' : 'badge-blue'}`}>{doc.status}</span></td>
                    <td className="py-2.5 pr-4">
                      {doc.department ? (
                        <span className="text-indigo-300 text-xs font-semibold">{doc.department}</span>
                      ) : (
                        <span className="text-slate-400 text-xs font-medium">
                          {doc.assigned_to_role === 'analyst' ? 'Analyst Desk' 
                            : doc.assigned_to_role === 'senior_reviewer' ? 'Senior Review Team' 
                            : doc.assigned_to_role === 'legal_compliance' ? 'Legal & Compliance'
                            : doc.assigned_to_role ? doc.assigned_to_role.replace('_', ' ') 
                            : (doc.status === 'COMPLETE' || doc.routing_decision === 'AUTO_PROCESS' ? 'System Automations' : '—')}
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 text-slate-400">{doc.confidence_score != null ? `${(doc.confidence_score * 100).toFixed(0)}%` : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
