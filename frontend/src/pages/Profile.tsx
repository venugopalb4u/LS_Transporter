import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api, type Me, type Session } from '../shared/api'
import { checks, Field, FormError, pinInput, useSubmit } from '../shared/form'
import { useSession } from '../shared/session'
import { theme, type Theme } from '../shared/theme'
import PersonFields, { personOf, personProblems } from './PersonFields'

const THEMES: Record<Theme, string> = { system: msg('Same as phone'), light: msg('Day mode'), dark: msg('Night mode') }

export default function Profile() {
  const { t, lang } = useLanguage()
  const { me, setMe, signIn, signOut } = useSession()
  const [person, setPerson] = useState(() => personOf(me!))
  const [saved, setSaved] = useState(false)
  const [look, setLook] = useState<Theme>(theme.get)
  const [oldPin, setOldPin] = useState('')
  const [newPin, setNewPin] = useState('')
  const details = useSubmit()
  const pin = useSubmit()

  return (
    <>
      <h1>{t('Profile')}</h1>
      <form noValidate className="card" onSubmit={(e) => (setSaved(false), details.submit(e, personProblems(person), async () => {
        setMe(await api<Me>('/auth/me', 'PATCH', { ...person, village_id: Number(person.village_id), language: lang }))
        setSaved(true)
      }))}>
        <p className="muted">{me!.mobile}</p>
        <PersonFields value={person} onChange={setPerson} errors={details.errors} />
        <FormError message={details.message} />
        {saved && <p className="ok">{t('Saved')}</p>}
        <button disabled={details.busy}>{t('Save')}</button>
      </form>
      <div className="card">
        <Field label="Theme">
          <select value={look} onChange={(e) => (theme.set(e.target.value as Theme), setLook(e.target.value as Theme))}>
            {Object.entries(THEMES).map(([key, label]) => <option key={key} value={key}>{t(label)}</option>)}
          </select>
        </Field>
      </div>
      {!me!.is_admin && (
        <form noValidate className="card" onSubmit={(e) => pin.submit(e, { old_pin: checks.required(oldPin), new_pin: checks.pin(newPin) }, async () => {
          signIn(await api<Session>('/auth/pin', 'POST', { old_pin: oldPin, new_pin: newPin }))
          setOldPin('')
          setNewPin('')
        })}>
          <h2>{t('Change PIN')}</h2>
          <Field label="Old PIN" error={pin.errors.old_pin} value={oldPin} onChange={(e) => setOldPin(e.target.value)} {...pinInput} />
          <Field label="New PIN" error={pin.errors.new_pin} value={newPin} onChange={(e) => setNewPin(e.target.value)} {...pinInput} />
          <FormError message={pin.message} />
          <button disabled={pin.busy}>{t('Change PIN')}</button>
        </form>
      )}
      <button className="quiet" onClick={signOut}>{t('Sign out')}</button>
      <Link to="/privacy">{t('Privacy policy')}</Link>
      {!me!.is_admin && <DeleteAccount />}
    </>
  )
}

function DeleteAccount() {
  const { t } = useLanguage()
  const { signOut } = useSession()
  const [open, setOpen] = useState(false)
  const [pin, setPin] = useState('')
  const form = useSubmit()
  if (!open) return <button className="link danger" onClick={() => setOpen(true)}>{t('Delete my account')}</button>
  return (
    <form noValidate className="card warn" onSubmit={(e) => form.submit(e, { pin: checks.required(pin) }, async () => {
      await api('/auth/delete', 'POST', { pin })
      signOut()
    })}>
      <h2>{t('Delete my account')}</h2>
      <p>{t('This cannot be undone. Your details are removed and you are signed out.')}</p>
      <Field label="Enter your PIN" error={form.errors.pin} value={pin} onChange={(e) => setPin(e.target.value)} {...pinInput} />
      <FormError message={form.message} />
      <button className="delete" disabled={form.busy}>{t('Delete for ever')}</button>
      <button type="button" className="quiet" onClick={() => (setOpen(false), setPin(''))}>{t('Keep my account')}</button>
    </form>
  )
}
