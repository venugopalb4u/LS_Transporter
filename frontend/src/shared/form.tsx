// Forms show what is wrong under each field, with a red border, and never with alert()
import { useCallback, useEffect, useState, type FormEvent, type InputHTMLAttributes, type ReactNode } from 'react'
import { useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api, ApiError } from './api'

export type Errors = Record<string, string>

export const checks = {
  mobile: (v: string) => (/^[6-9]\d{9}$/.test(v.replace(/[\s-]/g, '').replace(/^\+91/, '')) ? '' : msg('Enter a 10 digit mobile number')),
  pin: (v: string) => (/^\d{4,6}$/.test(v) ? '' : msg('PIN must be 4 to 6 digits')),
  name: (v: string) => (v.trim().length >= 2 ? '' : msg('Enter a name')),
  required: (v: string) => (v.trim() ? '' : msg('This is needed')),
}

export function useSubmit() {
  const [errors, setErrors] = useState<Errors>({})
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  // problems: field name to message, empty when the field is fine
  const submit = async (event: FormEvent, problems: Errors, action: () => Promise<void>) => {
    event.preventDefault()
    const found = Object.fromEntries(Object.entries(problems).filter(([, text]) => text))
    setErrors(found)
    setMessage('')
    if (Object.keys(found).length || busy) return
    setBusy(true)
    try {
      await action()
    } catch (error) {
      if (!(error instanceof ApiError)) throw error
      setErrors(error.fields)
      setMessage(error.message)
    } finally {
      setBusy(false)
    }
  }
  return { errors, message, busy, submit }
}

export function Field({ label, error, children, ...input }: InputHTMLAttributes<HTMLInputElement> & { label: string; error?: string; children?: ReactNode }) {
  const { t } = useLanguage()
  return (
    <label className={error ? 'field bad' : 'field'}>
      <span>{t(label)}</span>
      {children ?? <input aria-invalid={!!error} {...input} />}
      {error && <small>{t(error)}</small>}
    </label>
  )
}

export function FormError({ message }: { message: string }) {
  const { t } = useLanguage()
  return message ? <p className="error" role="alert">{t(message)}</p> : null
}

export const mobileInput = { type: 'tel', inputMode: 'numeric', autoComplete: 'tel', maxLength: 14 } as const
export const pinInput = { type: 'password', inputMode: 'numeric', maxLength: 6 } as const

// Read something from the server; reload() reads it again
export function useData<T>(path: string) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  const reload = useCallback(() => {
    api<T>(path)
      .then((value) => (setData(value), setError('')))
      .catch((e) => setError(e.message))
  }, [path])
  useEffect(() => {
    setData(null)
    reload()
  }, [reload])
  return { data, error, reload }
}

export function Loading({ error }: { error: string }) {
  const { t } = useLanguage()
  return error ? <p className="error">{t(error)}</p> : <p className="muted">{t('Loading…')}</p>
}
