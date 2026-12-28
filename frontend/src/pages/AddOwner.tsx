import { useState } from 'react'
import { localName, LANGUAGES, useLanguage, type Lang } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api, type VehicleType } from '../shared/api'
import { checks, Field, Loading, useData } from '../shared/form'
import FindPerson, { type Caller } from './FindPerson'
import { VehicleForm } from './Vehicles'

// The office registers an owner who has no smartphone, together with a vehicle
export default function AddOwner({ onDone }: { onDone: () => void }) {
  const [caller, setCaller] = useState<Caller | null>(null)
  return (
    <>
      <FindPerson label={msg("Owner's mobile number")} onFound={setCaller} />
      {caller && <Details key={caller.mobile} caller={caller} onDone={onDone} />}
    </>
  )
}

function Details({ caller, onDone }: { caller: Caller; onDone: () => void }) {
  const { t, lang } = useLanguage()
  const types = useData<VehicleType[]>('/vehicle-types')
  const known = caller.person
  const [person, setPerson] = useState({ full_name: '', language: 'te' as Lang, address: '', whatsapp_ok: false })
  const [approve, setApprove] = useState(false)
  if (!types.data) return <Loading error={types.error} />

  return (
    <VehicleForm types={types.data} village={known?.village_id} onDone={onDone}
      check={() => ({ full_name: known ? '' : checks.name(person.full_name) })}
      save={(vehicle) => api('/admin/owners', 'POST', { mobile: caller.mobile, ...(known ? {} : person), vehicle, approve })}>
      {(errors) => (
        <>
          {known ? <p><strong>{known.full_name}</strong>{known.village && <span className="muted"> · {localName(known.village, lang)}</span>}</p> : (
            <>
              <p className="muted">{t('New owner. Take these details.')}</p>
              <Field label="Name" error={errors.full_name} value={person.full_name} onChange={(e) => setPerson({ ...person, full_name: e.target.value })} maxLength={80} />
              <Field label="House and street" value={person.address} onChange={(e) => setPerson({ ...person, address: e.target.value })} maxLength={200} />
              <Field label="Owner's language">
                <select value={person.language} onChange={(e) => setPerson({ ...person, language: e.target.value as Lang })}>
                  {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
                </select>
              </Field>
              <label className="check">
                <input type="checkbox" checked={person.whatsapp_ok} onChange={(e) => setPerson({ ...person, whatsapp_ok: e.target.checked })} />
                {t('The owner agrees to get WhatsApp messages')}
              </label>
            </>
          )}
          <label className="check">
            <input type="checkbox" checked={approve} onChange={(e) => setApprove(e.target.checked)} />
            {t('I have checked the RC, insurance, permit and licence. Approve now.')}
          </label>
        </>
      )}
    </VehicleForm>
  )
}
