import { useEffect, useState } from 'react'
import { Clock, User, FileText, Search, ChevronRight } from 'lucide-react'
import api from '../lib/api'
import { useNavigate } from 'react-router-dom'
import clsx from 'clsx'

const PRIORITY_BADGE: Record<string, string> = {
  Critical: 'badge-red',
  High:     'badge-yellow',
  Standard: 'badge-blue',
  Low:      'badge-gray',
}

const ROUTING_BADGE: Record<string, string> = {
  ANALYST_REVIEW: 'badge-yellow',
  SENIOR_REVIEW:  'badge-purple',
  EXCEPTION:      'badge-red',
}

export default function ReviewQueue() {
  const [docs, setDocs] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    const load = async () => {
      try {
        const { data } = await api.get('/documents/queue')
        setDocs(data)
      } catch {
        setDocs([])
      } finally {
        setLoading(false)
      }
    }
    load()
    const i = setInterval(load, 15000)
    return () => clearInterval(i)
  }, [])

  const filtered = docs.filter(d =>
    !search ||
    d.doc_type?.toLowerCase().includes(search.toLowerCase()) ||
    d.id?.includes(search)
  )

  const formatSLA = (iso: string | null) => {
    if (!iso) return '—'
    const diff = new Date(iso).getTime() - Date.now()
    if (diff < 0) return <span className="text-red-400 font-semibold">OVERDUE</span>
    const h = Math.floor(diff / 3600000)
    const m = Math.floor((diff % 3600000) / 60000)
    return `${h}h ${m}m`
  }

  return (
    <div className="glass-card p-6 animate-fade-in">
      <div className="flex items-center justify-between mb-5">
        <h2 className="section-title">Review Queue</h2>
        <span className="badge badge-yellow">{docs.length} pending</span>
      </div>

      {/* Search */}
      <div className="relative mb-4">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
        <input
          className="input pl-9"
          placeholder="Filter by type or ID…"
          value={search}
          onChange={e => setSearch(e.target.value)}
        />
      </div>

      {loading ? (
        <div className="text-center text-slate-500 py-10 text-sm">Loading queue…</div>
      ) : filtered.length === 0 ? (
        <div className="text-center text-slate-500 py-10 text-sm">
          {docs.length === 0 ? '✓ Queue is empty' : 'No matches found'}
        </div>
      ) : (
        <div className="space-y-2">
          {filtered.map(doc => (
            <button
              key={doc.id}
              onClick={() => navigate(`/document/${doc.id}`)}
              className="w-full text-left flex items-center gap-4 p-3.5 rounded-xl bg-white/[0.03] hover:bg-white/[0.06] border border-white/5 hover:border-brand-600/30 transition-all duration-150 group"
            >
              <FileText className="w-5 h-5 text-slate-500 shrink-0" />

              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-sm font-semibold text-slate-200 truncate">
                    {doc.file_name || doc.id}
                  </span>
                  {doc.doc_type && (
                    <span className="badge badge-gray">{doc.doc_type}</span>
                  )}
                  {doc.priority && (
                    <span className={clsx(PRIORITY_BADGE[doc.priority] || 'badge-gray')}>
                      {doc.priority}
                    </span>
                  )}
                  {doc.routing_decision && (
                    <span className={clsx(ROUTING_BADGE[doc.routing_decision] || 'badge-gray')}>
                      {doc.routing_decision}
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-4 mt-1">
                  <span className="flex items-center gap-1 text-xs text-slate-500">
                    <User className="w-3 h-3" /> {doc.assigned_to_role || 'unassigned'}
                  </span>
                  <span className="flex items-center gap-1 text-xs text-slate-500">
                    <Clock className="w-3 h-3" /> SLA: {formatSLA(doc.sla_deadline)}
                  </span>
                  {doc.confidence_score != null && (
                    <span className="text-xs text-slate-500">
                      Confidence: {(doc.confidence_score * 100).toFixed(0)}%
                    </span>
                  )}
                </div>
              </div>

              <ChevronRight className="w-4 h-4 text-slate-600 group-hover:text-brand-400 transition-colors shrink-0" />
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
