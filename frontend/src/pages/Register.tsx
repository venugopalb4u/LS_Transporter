import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useLanguage } from '../i18n/LanguageContext'
import LanguageSelect from '../i18n/LanguageSelect'
import { api, type Session } from '../shared/api'
import { checks, Field, FormError, mobileInput, pinInput, useSubmit } from '../shared/form'
import { useSession } from '../shared/session'
import PersonFields, { personOf, personProblems } from './PersonFields'

export default function Register() {
  const { t, lang } = useLanguage()
  const { signIn } = useSession()
  const navigate = useNavigate()
  const [person, setPerson] = useState(() => personOf())
  const [mobile, setMobile] = useState('')
  const [pin, setPin] = useState('')
  const form = useSubmit()
  return (
    <div className="center">
      <LanguageSelect />
      <h1>{t('Register')}</h1>
      <form noValidate onSubmit={(e) => form.submit(e, { ...personProblems(person), mobile: checks.mobile(mobile), pin: checks.pin(pin) }, async () => {
        signIn(await api<Session>('/auth/register', 'POST', { ...person, village_id: Number(person.village_id), mobile, pin, language: lang }))
        navigate('/')
      })}>
        <PersonFields value={person} onChange={setPerson} errors={form.errors} />
        <Field label="Mobile number" error={form.errors.mobile} value={mobile} onChange={(e) => setMobile(e.target.value)} {...mobileInput} />
        <Field label="Choose a PIN (4 to 6 digits)" error={form.errors.pin} value={pin} onChange={(e) => setPin(e.target.value)} {...pinInput} />
        <p className="muted">{t('Your number is shown to the other person only after a booking is accepted.')}</p>
        <p className="muted">{t('By registering you agree to our')} <Link to="/privacy">{t('Privacy policy')}</Link></p>
        <FormError message={form.message} />
        <button disabled={form.busy}>{t('Register')}</button>
      </form>
      <Link to="/login">{t('Already registered? Sign in')}</Link>
      <Link to="/">{t('Back')}</Link>
    </div>
  )
}
