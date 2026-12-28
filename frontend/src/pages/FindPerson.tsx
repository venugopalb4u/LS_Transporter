import { useState } from 'react'
import { useLanguage } from '../i18n/LanguageContext'
import { api, type Village } from '../shared/api'
import { checks, Field, FormError, mobileInput, useSubmit } from '../shared/form'

export interface Caller { mobile: string; person: { full_name: string; village_id: number | null; village: Village | null; whatsapp_ok: boolean } | null }

export default function FindPerson({ label, onFound }: { label: string; onFound: (caller: Caller | null) => void }) {
  const { t } = useLanguage()
  const [mobile, setMobile] = useState('')
  const form = useSubmit()
  return (
    <form noValidate className="card" onSubmit={(e) => form.submit(e, { mobile: checks.mobile(mobile) }, async () => {
      onFound(await api<Caller>(`/admin/caller?mobile=${encodeURIComponent(mobile)}`))
    })}>
      <Field label={label} error={form.errors.mobile} value={mobile} onChange={(e) => (setMobile(e.target.value), onFound(null))} {...mobileInput} />
      <FormError message={form.message} />
      <button disabled={form.busy}>{t('Find')}</button>
    </form>
  )
}
