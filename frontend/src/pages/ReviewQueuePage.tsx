import ReviewQueue from '../components/ReviewQueue'

export default function ReviewQueuePage() {
  return (
    <div className="space-y-6 animate-fade-in">
      <h1 className="text-2xl font-bold text-slate-100">Review Queue</h1>
      <ReviewQueue />
    </div>
  )
}
