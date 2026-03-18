import { useEffect, useState } from 'react'
import { CheckCircle2, Circle, Loader2, AlertTriangle, RefreshCw } from 'lucide-react'
import api from '../lib/api'
import clsx from 'clsx'

const STAGES = [
  { key: 'ingest',      label: 'Ingestion',    desc: 'Extracting text via OCR / PDF parser' },
  { key: 'classify',    label: 'Classifier',   desc: 'Detecting document type with LLM' },
  { key: 'extract',     label: 'Extractor',    desc: 'Slot-filling + regex field extraction' },
  { key: 'validate',    label: 'Validator',    desc: 'Running business rules engine' },
  { key: 'route',       label: 'Router',       desc: 'Determining workflow routing' },
  { key: 'collaborate', label: 'Collaboration',desc: 'Assigning reviewer & SLA' },
]

const ROUTING_COLORS: Record<string, string> = {
  AUTO_PROCESS:   'text-emerald-400',
  ANALYST_REVIEW: 'text-yellow-400',
  SENIOR_REVIEW:  'text-purple-400',
  EXCEPTION:      'text-red-400',
}

interface Props {
  docId: string
  onComplete?: (status: any) => void
}

export default function PipelineStatus({ docId, onComplete }: Props) {
  const [status, setStatus] = useState<any>(null)
  const [polling, setPolling] = useState(true)

  useEffect(() => {
    if (!docId || !polling) return

    const fetchStatus = async () => {
      try {
        const { data } = await api.get(`/documents/${docId}/status`)
        setStatus(data)
        if (['COMPLETE', 'FAILED', 'ESCALATED', 'PENDING_REVIEW', 'REVIEWED'].includes(data.status)) {
          setPolling(false)
          onComplete?.(data)
        }
      } catch {
        // silent
      }
    }

    fetchStatus()
    const interval = setInterval(fetchStatus, 2500)
    return () => clearInterval(interval)
  }, [docId, polling])

  if (!status) {
    return (
      <div className="glass-card p-6 flex items-center gap-3 text-slate-400">
        <Loader2 className="w-5 h-5 animate-spin text-brand-400" />
        <span className="text-sm">Waiting for pipeline to start…</span>
      </div>
    )
  }

  const currentStageIdx = STAGES.findIndex(s => s.key === status.pipeline_stage)
  const isDone = !polling
  const isFailed = ['FAILED', 'ESCALATED'].includes(status.status)

  return (
    <div className="glass-card p-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between mb-5">
        <div>
          <h3 className="section-title">Pipeline Status</h3>
          <p className="text-xs text-slate-400 mt-0.5 font-mono">{docId}</p>
        </div>
        <div className="flex items-center gap-2">
          {polling && <Loader2 className="w-4 h-4 animate-spin text-brand-400" />}
          <span className={clsx(
            'badge',
            status.status === 'COMPLETE' ? 'badge-green' :
            status.status === 'PENDING_REVIEW' ? 'badge-yellow' :
            status.status === 'PROCESSING' ? 'badge-blue' :
            isFailed ? 'badge-red' : 'badge-gray'
          )}>{status.status}</span>
        </div>
      </div>

      {/* Stage steps */}
      <div className="space-y-3">
        {STAGES.map((stage, idx) => {
          const done = isDone || idx < currentStageIdx
          const active = !isDone && idx === currentStageIdx
          const failed = isFailed && idx === currentStageIdx
          const pending = !done && !active

          return (
            <div key={stage.key} className="flex items-start gap-3">
              {/* Icon */}
              <div className="mt-0.5 shrink-0">
                {failed ? (
                  <AlertTriangle className="w-5 h-5 text-red-400" />
                ) : done ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                ) : active ? (
                  <Loader2 className="w-5 h-5 text-brand-400 animate-spin" />
                ) : (
                  <Circle className="w-5 h-5 text-slate-700" />
                )}
              </div>

              {/* Label */}
              <div className="flex-1 min-w-0">
                <p className={clsx(
                  'text-sm font-semibold',
                  failed ? 'text-red-300' : done ? 'text-slate-200' : active ? 'text-brand-300' : 'text-slate-600'
                )}>{stage.label}</p>
                {(done || active) && (
                  <p className="text-xs text-slate-500 mt-0.5">{stage.desc}</p>
                )}
              </div>

              {/* Active glow dot */}
              {active && <div className="w-2 h-2 rounded-full bg-brand-400 animate-pulse-slow mt-1.5" />}
            </div>
          )
        })}
      </div>

      {/* Results summary */}
      {isDone && (
        <div className="mt-5 pt-4 border-t border-white/5 grid grid-cols-2 gap-3">
          {status.doc_type && (
            <div>
              <p className="text-xs text-slate-500">Document Type</p>
              <p className="text-sm font-semibold text-slate-200">{status.doc_type}</p>
            </div>
          )}
          {status.priority && (
            <div>
              <p className="text-xs text-slate-500">Priority</p>
              <p className="text-sm font-semibold text-slate-200">{status.priority}</p>
            </div>
          )}
          {status.confidence_score != null && (
            <div>
              <p className="text-xs text-slate-500">Confidence</p>
              <p className="text-sm font-semibold text-slate-200">
                {(status.confidence_score * 100).toFixed(1)}%
              </p>
            </div>
          )}
          {status.routing_decision && (
            <div>
              <p className="text-xs text-slate-500">Routing</p>
              <p className={clsx('text-sm font-semibold', ROUTING_COLORS[status.routing_decision] || 'text-slate-200')}>
                {status.routing_decision}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Retry link */}
      {isFailed && (
        <button
          onClick={() => setPolling(true)}
          className="mt-4 flex items-center gap-2 text-xs text-slate-400 hover:text-brand-400 transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh status
        </button>
      )}
    </div>
  )
}
