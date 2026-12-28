import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useLanguage } from '../i18n/LanguageContext'
import LanguageSelect from '../i18n/LanguageSelect'
import { api, type Session } from '../shared/api'
import { checks, Field, FormError, mobileInput, useSubmit } from '../shared/form'
import { useSession } from '../shared/session'

export default function Login() {
  const { t } = useLanguage()
  const { signIn } = useSession()
  const navigate = useNavigate()
  const [mobile, setMobile] = useState('')
  const [pin, setPin] = useState('')
  const form = useSubmit()
  return (
    <div className="center">
      <LanguageSelect />
      <img className="big-logo" src="/logo.svg" alt="" />
      <h1>{t('Sign in')}</h1>
      <form noValidate onSubmit={(e) => form.submit(e, { mobile: checks.mobile(mobile), pin: checks.required(pin) }, async () => {
        signIn(await api<Session>('/auth/login', 'POST', { mobile, pin }))
        navigate('/')
      })}>
        <Field label="Mobile number" error={form.errors.mobile} value={mobile} onChange={(e) => setMobile(e.target.value)} {...mobileInput} />
        <Field label="PIN or password" error={form.errors.pin} value={pin} onChange={(e) => setPin(e.target.value)} type="password" autoComplete="current-password" />
        <FormError message={form.message} />
        <button disabled={form.busy}>{t('Sign in')}</button>
        <p className="muted">{t('Forgot your PIN? Call the LS Port office.')}</p>
      </form>
      <Link to="/register">{t('New here? Register')}</Link>
      <Link to="/">{t('Back')}</Link>
    </div>
  )
}
