import { Link } from 'react-router-dom'
import { useLanguage } from '../i18n/LanguageContext'
import { CATEGORIES } from '../shared/labels'
import { useSession } from '../shared/session'
import { ICONS } from './Welcome'

export default function Home() {
  const { t } = useLanguage()
  const { me } = useSession()
  return (
    <>
      <h1>{t('Namaste, {name}', { name: me!.full_name })}</h1>
      <p className="muted">{t('What do you need today?')}</p>
      <div className="tiles">
        {Object.entries(CATEGORIES).map(([key, c]) => {
          const Icon = ICONS[key as keyof typeof ICONS]
          return (
            <Link className="tile big" key={key} to={`/book/${key}`}>
              <Icon size={40} />
              <strong>{t(c.label)}</strong>
              <small>{t(c.hint)}</small>
            </Link>
          )
        })}
      </div>
      <Link className="card" to="/vehicles">
        <strong>{t('Do you own a vehicle?')}</strong>
        <span className="muted">{t('Add it here and get bookings from nearby villages.')}</span>
      </Link>
    </>
  )
}
