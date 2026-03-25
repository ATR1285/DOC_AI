import { useState } from 'react'
import { BrowserRouter, Routes, Route, NavLink, Navigate, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, ClipboardList, Settings,
  LogOut, Bot, Menu, X, Shield
} from 'lucide-react'
import { useAppStore } from './store/appStore'
import api from './lib/api'
import clsx from 'clsx'

// Pages
import Dashboard from './pages/Dashboard'
import DocumentDetail from './pages/DocumentDetail'
import AdminPanel from './pages/AdminPanel'
import ReviewQueuePage from './pages/ReviewQueuePage'

// ── Login page ────────────────────────────────────────────────────────────────
function LoginPage() {
  const setAuth = useAppStore(s => s.setAuth)
  const [email, setEmail] = useState('admin@docai.local')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true); setError('')
    try {
      const params = new URLSearchParams()
      params.append('username', email)
      params.append('password', password)
      const { data } = await api.post('/auth/login', params, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      })
      setAuth(data.access_token, {
        user_id: data.user_id,
        email,
        full_name: data.full_name,
        role: data.role,
      })
      navigate('/')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-grid flex items-center justify-center p-4">
      {/* Ambient glow */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[600px] h-[300px] bg-brand-700/10 rounded-full blur-[120px]" />
      </div>

      <div className="w-full max-w-md relative z-10 animate-fade-in">
        {/* Logo */}
        <div className="flex flex-col items-center mb-8">
          <div className="w-14 h-14 rounded-2xl bg-brand-600 flex items-center justify-center mb-3 glow-brand">
            <Bot className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-2xl font-bold text-slate-100">DOC AIS</h1>
          <p className="text-sm text-slate-400 mt-1">Agentic Document Intelligence</p>
        </div>

        <div className="glass-card p-8">
          <h2 className="text-lg font-bold text-slate-100 mb-1">Sign in</h2>
          <p className="text-sm text-slate-400 mb-6">Use a demo account or your credentials</p>

          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Email</label>
              <input
                type="email"
                className="input"
                value={email}
                onChange={e => setEmail(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Password</label>
              <input
                type="password"
                className="input"
                value={password}
                onChange={e => setPassword(e.target.value)}
                required
              />
            </div>

            {error && (
              <p className="text-sm text-red-400 bg-red-900/20 border border-red-700/30 rounded-xl px-4 py-2.5">{error}</p>
            )}

            <button type="submit" disabled={loading} className="btn-primary w-full justify-center mt-2">
              {loading ? 'Signing in…' : 'Sign In'}
            </button>
          </form>

          <div className="mt-5 pt-4 border-t border-white/5">
            <p className="text-xs text-slate-500 mb-2">Demo accounts:</p>
            <div className="grid grid-cols-2 gap-1.5">
              {[
                ['admin@docai.local', 'admin123'],
                ['analyst@docai.local', 'analyst123'],
              ].map(([e, p]) => (
                <button
                  key={e}
                  type="button"
                  onClick={() => { setEmail(e); setPassword(p) }}
                  className="text-left px-3 py-2 rounded-lg bg-white/[0.03] hover:bg-white/[0.06] border border-white/5 transition-colors"
                >
                  <p className="text-xs text-slate-300 truncate">{e}</p>
                  <p className="text-[10px] text-slate-600">{p}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

// ── Sidebar layout ────────────────────────────────────────────────────────────
const NAV_ITEMS = [
  { to: '/',        label: 'Dashboard',    icon: LayoutDashboard },
  { to: '/queue',   label: 'Review Queue', icon: ClipboardList   },
  { to: '/admin',   label: 'Admin Panel',  icon: Shield          },
]

function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout, sidebarOpen, setSidebarOpen } = useAppStore()
  const navigate = useNavigate()

  const handleLogout = () => { logout(); navigate('/login') }

  return (
    <div className="flex h-screen overflow-hidden bg-grid">
      {/* Sidebar */}
      <aside className={clsx(
        'flex flex-col shrink-0 bg-surface-card border-r border-white/5 transition-all duration-300 overflow-hidden',
        sidebarOpen ? 'w-56' : 'w-16'
      )}>
        {/* Logo */}
        <div className="flex items-center gap-3 px-4 h-16 border-b border-white/5 shrink-0">
          <div className="w-8 h-8 rounded-xl bg-brand-600 flex items-center justify-center shrink-0">
            <Bot className="w-5 h-5 text-white" />
          </div>
          {sidebarOpen && <span className="font-bold text-slate-100 text-sm">DOC AIS</span>}
        </div>

        {/* Nav */}
        <nav className="flex-1 py-4 space-y-1 px-2">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) => clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150',
                isActive
                  ? 'bg-brand-900/60 text-brand-300 border border-brand-700/40'
                  : 'text-slate-400 hover:bg-white/[0.04] hover:text-slate-200'
              )}
            >
              <Icon className="w-4.5 h-4.5 shrink-0" />
              {sidebarOpen && label}
            </NavLink>
          ))}
        </nav>

        {/* User */}
        <div className="border-t border-white/5 p-3 shrink-0">
          {sidebarOpen ? (
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-full bg-brand-700 flex items-center justify-center text-xs font-bold text-white shrink-0">
                {user?.full_name?.[0] ?? 'U'}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-xs font-semibold text-slate-200 truncate">{user?.full_name}</p>
                <p className="text-[10px] text-slate-500">{user?.role}</p>
              </div>
              <button onClick={handleLogout} className="text-slate-500 hover:text-red-400 transition-colors">
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button onClick={handleLogout} className="w-full flex justify-center text-slate-500 hover:text-red-400 transition-colors">
              <LogOut className="w-4 h-4" />
            </button>
          )}
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Topbar */}
        <header className="h-16 flex items-center gap-4 px-6 border-b border-white/5 bg-surface-card/60 backdrop-blur-md shrink-0">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="text-slate-400 hover:text-slate-200 transition-colors"
          >
            {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
          <div className="flex-1" />
          <div className="text-xs text-slate-500">
            Agentic Document Intelligence · Groq llama3-70b
          </div>
        </header>

        {/* Content */}
        <main className="flex-1 overflow-y-auto p-6">
          {children}
        </main>
      </div>
    </div>
  )
}

// ── Auth guard ────────────────────────────────────────────────────────────────
function RequireAuth({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAppStore(s => s.isAuthenticated)
  return isAuthenticated ? <>{children}</> : <Navigate to="/login" replace />
}

// ── App root ──────────────────────────────────────────────────────────────────
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/*"
          element={
            <RequireAuth>
              <Layout>
                <Routes>
                  <Route path="/"              element={<Dashboard />} />
                  <Route path="/queue"         element={<ReviewQueuePage />} />
                  <Route path="/admin"         element={<AdminPanel />} />
                  <Route path="/document/:id"  element={<DocumentDetail />} />
                  <Route path="*"              element={<Navigate to="/" />} />
                </Routes>
              </Layout>
            </RequireAuth>
          }
        />
      </Routes>
    </BrowserRouter>
  )
}
