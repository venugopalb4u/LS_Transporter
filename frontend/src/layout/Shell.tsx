import { CalendarCheck, Home, ShieldCheck, Tractor, User } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import LanguageSelect from '../i18n/LanguageSelect'
import { useSession } from '../shared/session'

export default function Shell({ children }: { children: ReactNode }) {
  const { t } = useLanguage()
  const { me } = useSession()
  const tabs = [
    { to: '/', label: msg('Home'), icon: Home, show: true },
    { to: '/bookings', label: msg('My bookings'), icon: CalendarCheck, show: true },
    { to: '/vehicles', label: msg('My vehicles'), icon: Tractor, show: true },
    { to: '/office', label: msg('Office'), icon: ShieldCheck, show: me!.is_admin },
    { to: '/profile', label: msg('Profile'), icon: User, show: true },
  ]
  return (
    <>
      <header>
        <Link to="/" className="brand"><img src="/logo.svg" alt="" /><strong>LS Port</strong></Link>
        <LanguageSelect />
      </header>
      <main>{children}</main>
      <nav>
        {tabs.filter((tab) => tab.show).map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} end={to === '/'}>
            <Icon size={22} />
            <span>{t(label)}</span>
          </NavLink>
        ))}
      </nav>
    </>
  )
}
