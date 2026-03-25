import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  ArrowLeft, CheckCircle2, XCircle, AlertTriangle,
  ClipboardList, Shield, Route
} from 'lucide-react'
import api from '../lib/api'
import AuditLog from '../components/AuditLog'
import clsx from 'clsx'

const ROUTING_COLORS: Record<string, string> = {
  AUTO_PROCESS:   'badge-green',
  ANALYST_REVIEW: 'badge-yellow',
  SENIOR_REVIEW:  'badge-purple',
  EXCEPTION:      'badge-red',
}

export default function DocumentDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [doc, setDoc] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [reviewNote, setReviewNote] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submitDone, setSubmitDone] = useState(false)

  useEffect(() => {
    if (!id) return
    api.get(`/documents/${id}/result`).then(({ data }) => {
      setDoc(data)
      setLoading(false)
    })
  }, [id])

  const submitReview = async (decision: string) => {
    setSubmitting(true)
    try {
      await api.patch(`/documents/${id}/review`, { decision, notes: reviewNote })
      setSubmitDone(true)
      setDoc((d: any) => ({ ...d, status: 'REVIEWED', reviewer_decision: decision }))
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) return <div className="text-slate-400 py-10 text-center text-sm">Loading document…</div>
  if (!doc) return <div className="text-red-400 py-10 text-center text-sm">Document not found</div>

  const validation = doc.validation_result || {}
  const fields = doc.extracted_fields || {}

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center gap-4">
        <button onClick={() => navigate(-1)} className="btn-secondary !px-3 !py-2">
          <ArrowLeft className="w-4 h-4" />
        </button>
        <div className="flex-1">
          <h1 className="text-xl font-bold text-slate-100 truncate">{doc.file_name}</h1>
          <p className="text-xs text-slate-500 font-mono mt-0.5">{doc.id}</p>
        </div>
        <div className="flex items-center gap-2 flex-wrap justify-end">
          {doc.doc_type && <span className="badge badge-blue">{doc.doc_type}</span>}
          {doc.priority && <span className="badge badge-yellow">{doc.priority}</span>}
          {doc.routing_decision && (
            <span className={clsx('badge', ROUTING_COLORS[doc.routing_decision] || 'badge-gray')}>
              {doc.routing_decision}
            </span>
          )}
          {doc.assigned_to_role ? (
            <span className="badge bg-indigo-900/60 text-indigo-300 border-indigo-500/30">
              Routed to: {doc.assigned_to_role.replace('_', ' ')}
            </span>
          ) : (doc.status === 'COMPLETE' || doc.routing_decision === 'AUTO_PROCESS') ? (
            <span className="badge bg-indigo-900/60 text-indigo-300 border-indigo-500/30">
              Routed to: System Automations
            </span>
          ) : null}
          <span className={clsx('badge', doc.status === 'COMPLETE' ? 'badge-green' : doc.status === 'FAILED' ? 'badge-red' : 'badge-gray')}>
            {doc.status}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Document Image Viewer */}
        <div className="glass-card p-5 h-fit">
          <div className="flex items-center gap-2 mb-4">
            <ClipboardList className="w-5 h-5 text-brand-400" />
            <h2 className="section-title">Document View</h2>
          </div>
          <div className="w-full bg-slate-900/50 rounded-xl border border-white/5 overflow-hidden flex items-center justify-center min-h-[400px]">
            {doc.file_path ? (
              doc.file_path.toLowerCase().endsWith('.pdf') ? (
                <iframe
                  src={`http://localhost:8000/api/${doc.file_path}`}
                  title="Document Preview"
                  className="w-full"
                  style={{ minHeight: '600px', border: 'none' }}
                />
              ) : (
                <img
                  src={`http://localhost:8000/api/${doc.file_path}`}
                  alt="Document"
                  className="max-w-full max-h-[800px] object-contain"
                  onError={(e) => {
                    (e.target as HTMLImageElement).style.display = 'none';
                    (e.target as HTMLImageElement).parentElement!.innerHTML = '<p class="text-sm text-slate-500">Preview not available for this file type.</p>';
                  }}
                />
              )
            ) : (
              <div className="flex flex-col items-center gap-3 text-slate-500">
                <ClipboardList className="w-10 h-10 opacity-30" />
                <p className="text-sm">No preview available.</p>
                <p className="text-xs text-slate-600">Upload a document to see it here.</p>
              </div>
            )}
          </div>
        </div>

        {/* Extracted fields */}
        <div className="glass-card p-5 h-fit">
          <div className="flex items-center gap-2 mb-4">
            <Shield className="w-5 h-5 text-brand-400" />
            <h2 className="section-title">Extracted Fields</h2>
            {doc.confidence_score != null && (
              <span className="ml-auto badge badge-blue">{(doc.confidence_score * 100).toFixed(0)}% confidence</span>
            )}
          </div>
          {Object.keys(fields).length === 0 ? (
            <p className="text-sm text-slate-500">No fields extracted yet.</p>
          ) : (
            <div className="space-y-2">
              {Object.entries(fields).map(([key, value]) => (
                <div key={key} className="flex items-start justify-between gap-4 py-2 border-b border-white/5 last:border-0">
                  <span className="text-xs text-slate-500 font-medium capitalize min-w-[120px] shrink-0">
                    {key.replace(/_/g, ' ')}
                  </span>
                  <span className={`text-sm text-right break-all ${key === 'invoice_subtype' ? 'text-brand-300 font-semibold' : 'text-slate-200'}`}>
                    {Array.isArray(value) ? value.join(', ') : String(value ?? '—')}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Department Routing Sector */}
        {(doc.department || doc.department_folder) && (
          <div className="glass-card p-5 border border-indigo-500/20">
            <div className="flex items-center gap-2 mb-4">
              <svg className="w-5 h-5 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
              </svg>
              <h2 className="section-title">Department Routing</h2>
            </div>
            <div className="space-y-3">
              {doc.department && (
                <div className="flex items-center gap-3 p-3 rounded-xl bg-indigo-900/20 border border-indigo-500/20">
                  <div className="w-2 h-2 rounded-full bg-indigo-400 shrink-0" />
                  <div>
                    <p className="text-xs text-slate-500 mb-0.5">Department</p>
                    <p className="text-sm font-semibold text-indigo-300">{doc.department}</p>
                  </div>
                </div>
              )}
              {doc.department_folder && (
                <div className="flex items-center gap-3 p-3 rounded-xl bg-slate-800/40 border border-white/5">
                  <div className="w-2 h-2 rounded-full bg-slate-400 shrink-0" />
                  <div>
                    <p className="text-xs text-slate-500 mb-0.5">Folder Path</p>
                    <p className="text-sm text-slate-300 font-mono">/{doc.department_folder}</p>
                  </div>
                </div>
              )}
              {doc.routing_decision && (
                <div className="flex items-center gap-3 p-3 rounded-xl bg-slate-800/40 border border-white/5">
                  <div className="w-2 h-2 rounded-full bg-emerald-400 shrink-0" />
                  <div>
                    <p className="text-xs text-slate-500 mb-0.5">Routing Decision</p>
                    <p className="text-sm text-emerald-300">{doc.routing_decision}</p>
                  </div>
                </div>
              )}
              {doc.sla_deadline && (
                <div className="flex items-center gap-3 p-3 rounded-xl bg-slate-800/40 border border-white/5">
                  <div className="w-2 h-2 rounded-full bg-yellow-400 shrink-0" />
                  <div>
                    <p className="text-xs text-slate-500 mb-0.5">SLA Deadline</p>
                    <p className="text-sm text-yellow-300">{new Date(doc.sla_deadline).toLocaleString()}</p>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Validation result */}
        <div className="space-y-4">
          <div className="glass-card p-5">
            <div className="flex items-center gap-2 mb-4">
              <Shield className="w-5 h-5 text-brand-400" />
              <h2 className="section-title">Validation Result</h2>
              {validation.status && (
                <span className={clsx('ml-auto badge',
                  validation.status === 'PASS' ? 'badge-green' :
                  validation.status === 'FAIL' ? 'badge-red' : 'badge-yellow'
                )}>{validation.status}</span>
              )}
            </div>

            {validation.failed_rules?.length > 0 && (
              <div className="mb-3">
                <p className="text-xs text-red-400 font-semibold mb-1.5">Failed Rules</p>
                <div className="space-y-1">
                  {validation.failed_rules.map((r: any, i: number) => (
                    <div key={i} className="flex items-start gap-2 text-xs">
                      <XCircle className="w-3.5 h-3.5 text-red-400 shrink-0 mt-0.5" />
                      <span className="text-red-300">{r.field}: {r.rule}</span>
                      {r.actual && <span className="text-slate-500 ml-auto">({r.actual})</span>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {validation.passed_rules?.length > 0 && (
              <div>
                <p className="text-xs text-emerald-400 font-semibold mb-1.5">Passed Rules ({validation.passed_rules.length})</p>
                <div className="flex flex-wrap gap-1">
                  {validation.passed_rules.slice(0, 8).map((r: any, i: number) => (
                    <span key={i} className="badge badge-green text-[10px]">{r.rule}</span>
                  ))}
                  {validation.passed_rules.length > 8 && (
                    <span className="badge badge-gray text-[10px]">+{validation.passed_rules.length - 8} more</span>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Review panel */}
          {doc.status === 'PENDING_REVIEW' && !submitDone && (
            <div className="glass-card p-5">
              <div className="flex items-center gap-2 mb-4">
                <Route className="w-5 h-5 text-brand-400" />
                <h2 className="section-title">Submit Review</h2>
              </div>
              <textarea
                className="input mb-3 resize-none"
                rows={3}
                placeholder="Review notes (optional)"
                value={reviewNote}
                onChange={e => setReviewNote(e.target.value)}
              />
              <div className="flex gap-2">
                <button
                  onClick={() => submitReview('APPROVED')}
                  disabled={submitting}
                  className="btn-primary flex-1"
                >
                  <CheckCircle2 className="w-4 h-4" /> Approve
                </button>
                <button
                  onClick={() => submitReview('REJECTED')}
                  disabled={submitting}
                  className="btn-danger"
                >
                  <XCircle className="w-4 h-4" /> Reject
                </button>
              </div>
            </div>
          )}
          {submitDone && (
            <div className="glass-card p-4 flex items-center gap-2 text-emerald-300">
              <CheckCircle2 className="w-5 h-5" />
              <span className="text-sm font-semibold">Review submitted: {doc.reviewer_decision}</span>
            </div>
          )}
        </div>
      </div>

      {/* Audit log */}
      <AuditLog docId={doc.id} />
    </div>
  )
}
