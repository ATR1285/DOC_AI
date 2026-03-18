import { useEffect, useState } from 'react'
import { Clock, Bot, AlertTriangle, CheckCircle2, Info } from 'lucide-react'
import api from '../lib/api'
import clsx from 'clsx'

const EVENT_ICONS: Record<string, any> = {
  INGESTED:      <CheckCircle2 className="w-4 h-4 text-emerald-400" />,
  CLASSIFIED:    <Bot className="w-4 h-4 text-brand-400" />,
  EXTRACTED:     <Bot className="w-4 h-4 text-brand-400" />,
  VALIDATED:     <CheckCircle2 className="w-4 h-4 text-yellow-400" />,
  ROUTED:        <Info className="w-4 h-4 text-blue-400" />,
  ASSIGNED:      <Info className="w-4 h-4 text-purple-400" />,
  AUTO_PROCESSED:<CheckCircle2 className="w-4 h-4 text-emerald-400" />,
  EXCEPTION:     <AlertTriangle className="w-4 h-4 text-red-400" />,
  ESCALATED:     <AlertTriangle className="w-4 h-4 text-red-400" />,
  RETRY_1:       <AlertTriangle className="w-4 h-4 text-orange-400" />,
  RETRY_2:       <AlertTriangle className="w-4 h-4 text-orange-400" />,
  RETRY_3:       <AlertTriangle className="w-4 h-4 text-orange-400" />,
}

interface Props {
  docId: string
}

export default function AuditLog({ docId }: Props) {
  const [events, setEvents] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!docId) return
    const load = async () => {
      try {
        const { data } = await api.get(`/audit/${docId}`)
        setEvents(data.events || [])
      } catch {
        setEvents([])
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [docId])

  const fmt = (iso: string) =>
    new Date(iso).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })

  return (
    <div className="glass-card p-6 animate-fade-in">
      <h2 className="section-title mb-5">Audit Trail</h2>

      {loading ? (
        <p className="text-sm text-slate-500">Loading audit log…</p>
      ) : events.length === 0 ? (
        <p className="text-sm text-slate-500">No audit events yet.</p>
      ) : (
        <div className="relative">
          {/* Timeline line */}
          <div className="absolute left-[1.1rem] top-2 bottom-2 w-px bg-white/5" />

          <div className="space-y-4">
            {events.map((evt, i) => (
              <div key={evt.id || i} className="flex gap-4 relative animate-slide-up" style={{ animationDelay: `${i * 30}ms` }}>
                {/* Icon */}
                <div className="w-9 h-9 rounded-full bg-surface-card border border-white/10 flex items-center justify-center shrink-0 z-10">
                  {EVENT_ICONS[evt.event_type] || <Info className="w-4 h-4 text-slate-500" />}
                </div>

                {/* Content */}
                <div className="flex-1 pb-4">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm font-semibold text-slate-200">{evt.event_type}</span>
                    {evt.agent && <span className="badge badge-gray">{evt.agent}</span>}
                    <span className="flex items-center gap-1 text-xs text-slate-500 ml-auto">
                      <Clock className="w-3 h-3" /> {fmt(evt.timestamp)}
                    </span>
                  </div>

                  {/* Payload details */}
                  {evt.payload && (
                    <div className="mt-1.5 grid grid-cols-2 gap-x-4 gap-y-0.5">
                      {Object.entries(evt.payload)
                        .filter(([k]) => !['agent', 'event', 'timestamp', 'audit_trail', 'error_log'].includes(k))
                        .slice(0, 6)
                        .map(([k, v]) => (
                          <div key={k} className="flex items-center gap-1 text-xs text-slate-500">
                            <span className="text-slate-600">{k}:</span>
                            <span className="text-slate-400 truncate">{String(v)}</span>
                          </div>
                        ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
