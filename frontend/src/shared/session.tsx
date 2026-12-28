import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { useLanguage } from '../i18n/LanguageContext'
import { api, ApiError, token, type Me, type Session } from './api'

interface SessionValue {
  me: Me | null
  loading: boolean
  offline: boolean
  signIn: (session: Session) => void
  signOut: () => void
  setMe: (me: Me) => void
}

const Context = createContext<SessionValue>(null!)
export const useSession = () => useContext(Context)

export function SessionProvider({ children }: { children: ReactNode }) {
  const { setLang, chosen } = useLanguage()
  const [me, setMe] = useState<Me | null>(null)
  const [loading, setLoading] = useState(() => !!token.get())
  const [offline, setOffline] = useState(false)

  const signOut = useCallback(() => {
    token.set(null)
    localStorage.removeItem('lsport_places') // the next person on this phone must not see them
    setMe(null)
  }, [])

  const signIn = useCallback((session: Session) => {
    token.set(session.token)
    setMe(session.user)
    if (!chosen) setLang(session.user.language)
  }, [chosen, setLang])

  useEffect(() => {
    window.addEventListener('lsport:signed-out', signOut)
    return () => window.removeEventListener('lsport:signed-out', signOut)
  }, [signOut])

  useEffect(() => {
    if (!token.get()) return
    api<Me>('/auth/me')
      .then(setMe)
      .catch((error) => setOffline(error instanceof ApiError && error.status !== 401))
      .finally(() => setLoading(false))
  }, [])

  return <Context.Provider value={{ me, loading, offline, signIn, signOut, setMe }}>{children}</Context.Provider>
}
