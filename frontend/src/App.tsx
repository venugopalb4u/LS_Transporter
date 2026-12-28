import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { useLanguage } from './i18n/LanguageContext'
import Shell from './layout/Shell'
import Book from './pages/Book'
import Bookings from './pages/Bookings'
import Home from './pages/Home'
import LanguageGate from './pages/LanguageGate'
import Login from './pages/Login'
import Office from './pages/Office'
import Privacy from './pages/Privacy'
import Profile from './pages/Profile'
import Register from './pages/Register'
import Vehicles from './pages/Vehicles'
import Welcome from './pages/Welcome'
import { useSession } from './shared/session'

export default function App() {
  const { chosen, t } = useLanguage()
  const { me, loading, offline } = useSession()

  // public, and readable before a language is chosen or anyone signs in
  const { pathname } = useLocation()
  if (pathname === '/privacy' || pathname === '/delete-account') return <Privacy onlyDeleting={pathname === '/delete-account'} />
  if (!chosen) return <LanguageGate />
  if (loading) return <p className="center muted">{t('Loading…')}</p>
  if (offline && !me) return (
    <div className="center">
      <p>{t('No network. Please try again')}</p>
      <button onClick={() => location.reload()}>{t('Try again')}</button>
    </div>
  )

  if (!me) return (
    <Routes>
      <Route path="/" element={<Welcome />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )

  return (
    <Shell>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/book/:category" element={<Book />} />
        <Route path="/bookings" element={<Bookings />} />
        <Route path="/vehicles" element={<Vehicles />} />
        <Route path="/profile" element={<Profile />} />
        {me.is_admin && <Route path="/office" element={<Office />} />}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Shell>
  )
}
