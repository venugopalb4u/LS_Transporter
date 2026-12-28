import { localName, useLanguage } from '../i18n/LanguageContext'
import type { Me, Village } from '../shared/api'
import { checks, Field, useData, type Errors } from '../shared/form'

export interface Person { full_name: string; village_id: string; address: string; landmark: string; whatsapp_ok: boolean }

export const personOf = (me?: Me): Person => ({ full_name: me?.full_name ?? '', village_id: String(me?.village_id ?? ''), address: me?.address ?? '', landmark: me?.landmark ?? '', whatsapp_ok: me?.whatsapp_ok ?? false })
export const personProblems = (p: Person) => ({ full_name: checks.name(p.full_name), village_id: checks.required(p.village_id) })

export function VillageField({ value, onChange, error }: { value: string; onChange: (value: string) => void; error?: string }) {
  const { t, lang } = useLanguage()
  const { data } = useData<Village[]>('/villages')
  return (
    <Field label="Village" error={error}>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">{t('Choose your village')}</option>
        {data?.map((v) => <option key={v.id} value={v.id}>{localName(v, lang)}</option>)}
      </select>
    </Field>
  )
}

export default function PersonFields({ value, onChange, errors }: { value: Person; onChange: (value: Person) => void; errors: Errors }) {
  const { t } = useLanguage()
  const set = (key: keyof Person) => (text: string) => onChange({ ...value, [key]: text })
  return (
    <>
      <Field label="Your name" error={errors.full_name} value={value.full_name} onChange={(e) => set('full_name')(e.target.value)} maxLength={80} autoComplete="name" />
      <VillageField value={value.village_id} onChange={set('village_id')} error={errors.village_id} />
      <Field label="House and street" error={errors.address} value={value.address} onChange={(e) => set('address')(e.target.value)} maxLength={200} />
      <Field label="Landmark" error={errors.landmark} value={value.landmark} onChange={(e) => set('landmark')(e.target.value)} maxLength={200} />
      <label className="check">
        <input type="checkbox" checked={value.whatsapp_ok} onChange={(e) => onChange({ ...value, whatsapp_ok: e.target.checked })} />
        {t('Send me booking messages on WhatsApp')}
      </label>
    </>
  )
}
