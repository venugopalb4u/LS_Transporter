import { Car, Tractor, Truck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useLanguage } from '../i18n/LanguageContext'
import LanguageSelect from '../i18n/LanguageSelect'
import { CATEGORIES } from '../shared/labels'

export const ICONS = { ride: Car, goods: Truck, farm: Tractor }

export default function Welcome() {
  const { t } = useLanguage()
  return (
    <div className="center wide">
      <LanguageSelect />
      <div className="hero">
        <img className="big-logo" src="/logo.svg" alt="" />
        <h1>LS Port</h1>
        <p>{t('Vehicles for your village, from your phone')}</p>
      </div>
      <div className="tiles three">
        {Object.entries(CATEGORIES).map(([key, c]) => {
          const Icon = ICONS[key as keyof typeof ICONS]
          return (
            <div className="tile" key={key}>
              <Icon size={32} />
              <strong>{t(c.label)}</strong>
              <small>{t(c.hint)}</small>
            </div>
          )
        })}
      </div>
      <ol className="steps">
        <li>{t('Choose the vehicle and the date')}</li>
        <li>{t('The owner accepts and you get the phone number')}</li>
        <li>{t('Follow the vehicle and pay the owner')}</li>
      </ol>
      <Link className="button huge" to="/register">{t('New here? Register')}</Link>
      <Link className="button quiet" to="/login">{t('Sign in')}</Link>
      <Link to="/privacy">{t('Privacy policy')}</Link>
    </div>
  )
}
