import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileText, Image, File, CheckCircle2, Loader2, AlertCircle } from 'lucide-react'
import api from '../lib/api'
import clsx from 'clsx'

interface UploadState {
  status: 'idle' | 'uploading' | 'success' | 'error'
  doc_id?: string
  message?: string
  progress: number
}

interface Props {
  onUploadComplete?: (docId: string) => void
}

const ACCEPTED = {
  'application/pdf': ['.pdf'],
  'image/jpeg': ['.jpg', '.jpeg'],
  'image/png': ['.png'],
  'image/tiff': ['.tiff'],
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
  'text/plain': ['.txt'],
}

function FileIcon({ name }: { name: string }) {
  const ext = name.split('.').pop()?.toLowerCase()
  if (ext === 'pdf') return <FileText className="w-8 h-8 text-red-400" />
  if (['jpg', 'jpeg', 'png', 'tiff'].includes(ext || '')) return <Image className="w-8 h-8 text-blue-400" />
  return <File className="w-8 h-8 text-slate-400" />
}

export default function DocumentUploader({ onUploadComplete }: Props) {
  const [uploadState, setUploadState] = useState<UploadState>({ status: 'idle', progress: 0 })
  const [selectedFile, setSelectedFile] = useState<File | null>(null)

  const onDrop = useCallback((accepted: File[]) => {
    if (accepted.length > 0) setSelectedFile(accepted[0])
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED,
    maxFiles: 1,
    maxSize: 50 * 1024 * 1024, // 50 MB
  })

  const handleUpload = async () => {
    if (!selectedFile) return
    setUploadState({ status: 'uploading', progress: 10 })

    const formData = new FormData()
    formData.append('file', selectedFile)

    try {
      setUploadState({ status: 'uploading', progress: 40 })
      const { data } = await api.post('/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (e) => {
          const pct = Math.round((e.loaded / (e.total || 1)) * 60) + 20
          setUploadState((s) => ({ ...s, progress: pct }))
        },
      })
      setUploadState({ status: 'success', doc_id: data.doc_id, progress: 100, message: 'Document queued for processing!' })
      setSelectedFile(null)
      onUploadComplete?.(data.doc_id)
    } catch (err: any) {
      setUploadState({
        status: 'error',
        progress: 0,
        message: err.response?.data?.detail || 'Upload failed. Please try again.',
      })
    }
  }

  const reset = () => {
    setUploadState({ status: 'idle', progress: 0 })
    setSelectedFile(null)
  }

  return (
    <div className="glass-card p-6 animate-fade-in">
      <h2 className="section-title mb-1">Upload Document</h2>
      <p className="text-sm text-slate-400 mb-5">Supported formats: PDF, JPG, PNG, TIFF, DOCX, TXT • Max 50 MB</p>

      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={clsx(
          'relative border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-all duration-200',
          isDragActive
            ? 'border-brand-500 bg-brand-900/20 scale-[1.01]'
            : selectedFile
            ? 'border-brand-600/60 bg-brand-900/10'
            : 'border-white/10 hover:border-brand-600/50 hover:bg-white/[0.02]'
        )}
      >
        <input {...getInputProps()} />
        <div className="flex flex-col items-center gap-3">
          {selectedFile ? (
            <>
              <FileIcon name={selectedFile.name} />
              <p className="font-semibold text-slate-200">{selectedFile.name}</p>
              <p className="text-xs text-slate-400">{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</p>
            </>
          ) : (
            <>
              <div className="w-14 h-14 rounded-2xl bg-brand-900/60 flex items-center justify-center glow-brand">
                <Upload className="w-7 h-7 text-brand-400" />
              </div>
              <div>
                <p className="font-semibold text-slate-200">
                  {isDragActive ? 'Drop it here…' : 'Drag & drop or click to upload'}
                </p>
                <p className="text-xs text-slate-500 mt-1">KYC, Invoice, Contract, Claim, Loan Application…</p>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Progress bar */}
      {uploadState.status === 'uploading' && (
        <div className="mt-4">
          <div className="h-1.5 bg-white/5 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-brand-600 to-brand-400 rounded-full transition-all duration-300"
              style={{ width: `${uploadState.progress}%` }}
            />
          </div>
          <p className="text-xs text-slate-400 mt-1.5 text-center">Uploading… {uploadState.progress}%</p>
        </div>
      )}

      {/* Success / Error feedback */}
      {uploadState.status === 'success' && (
        <div className="mt-4 flex items-center gap-3 px-4 py-3 rounded-xl bg-emerald-900/30 border border-emerald-700/40 animate-slide-up">
          <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
          <div>
            <p className="text-sm font-semibold text-emerald-300">{uploadState.message}</p>
            <p className="text-xs text-slate-400">Document ID: {uploadState.doc_id}</p>
          </div>
          <button onClick={reset} className="ml-auto text-xs text-slate-400 hover:text-white">Upload another</button>
        </div>
      )}

      {uploadState.status === 'error' && (
        <div className="mt-4 flex items-center gap-3 px-4 py-3 rounded-xl bg-red-900/30 border border-red-700/40 animate-slide-up">
          <AlertCircle className="w-5 h-5 text-red-400 shrink-0" />
          <p className="text-sm text-red-300">{uploadState.message}</p>
          <button onClick={reset} className="ml-auto text-xs text-slate-400 hover:text-white">Retry</button>
        </div>
      )}

      {/* Upload button */}
      {selectedFile && uploadState.status === 'idle' && (
        <div className="mt-4 flex gap-3 animate-slide-up">
          <button onClick={handleUpload} className="btn-primary flex-1">
            <Upload className="w-4 h-4" />
            Start Processing
          </button>
          <button onClick={reset} className="btn-secondary">Cancel</button>
        </div>
      )}

      {uploadState.status === 'uploading' && (
        <div className="mt-4 flex items-center justify-center gap-2 text-sm text-slate-400">
          <Loader2 className="w-4 h-4 animate-spin" />
          Processing upload…
        </div>
      )}
    </div>
  )
}
