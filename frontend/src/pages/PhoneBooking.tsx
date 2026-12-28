import { useState } from 'react'
import { localName, useLanguage } from '../i18n/LanguageContext'
import { LANGUAGES, type Lang } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api, type Found, type Slot, type Village, type VehicleType } from '../shared/api'
import { checks, Field, FormError, Loading, useData, useSubmit } from '../shared/form'
import { fare, HOW_MANY, money, PER, SLOTS, today } from '../shared/labels'
import FindPerson, { type Caller } from './FindPerson'
import { VillageField } from './PersonFields'
import RoutePicker, { useRoute, type Trip } from './RoutePicker'

export default function PhoneBooking({ onDone }: { onDone: () => void }) {
  const [caller, setCaller] = useState<Caller | null>(null)
  return (
    <>
      <FindPerson label={msg("Caller's mobile number")} onFound={setCaller} />
      {caller && <Details key={caller.mobile} caller={caller} onDone={onDone} />}
    </>
  )
}

function Details({ caller, onDone }: { caller: Caller; onDone: () => void }) {
  const { t, lang } = useLanguage()
  const types = useData<VehicleType[]>('/vehicle-types')
  const known = caller.person
  const [person, setPerson] = useState({ full_name: '', village_id: String(known?.village_id ?? ''), language: 'te' as Lang, address: '', whatsapp_ok: false })
  const [f, setF] = useState({ type_id: '', day: today(), slot: 'morning' as Slot, vehicle_id: '', quantity: '1', pickup: '' })
  const form = useSubmit()
  const [trip, setTrip] = useState<Trip>({ from: null, to: null })
  const { route, error: routeError } = useRoute(trip)
  if (!types.data) return <Loading error={types.error} />
  const type = types.data.find((x) => x.id === Number(f.type_id))
  const set = (key: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [key]: e.target.value, ...(key === 'type_id' || key === 'day' || key === 'slot' ? { vehicle_id: '' } : {}) })
  const byKm = type?.unit === 'km'
  const ready = type && f.day && person.village_id && (!byKm || route)

  return (
    <form noValidate className="card" onSubmit={(e) => form.submit(e, {
      full_name: known ? '' : checks.name(person.full_name), village_id: checks.required(person.village_id),
      type_id: checks.required(f.type_id), vehicle_id: checks.required(f.vehicle_id),
      quantity: byKm || Number(f.quantity) > 0 ? '' : msg('Enter a valid number'),
      pickup: byKm || f.pickup.trim().length >= 3 ? '' : msg('Tell the driver where to come'),
      from: byKm && !trip.from ? msg('This is needed') : '', to: byKm && !trip.to ? msg('This is needed') : '',
    }, async () => {
      await api('/admin/bookings', 'POST', {
        mobile: caller.mobile, vehicle_id: Number(f.vehicle_id), day: f.day, slot: f.slot,
        ...(byKm
          ? { pickup: trip.from!.name, drop_place: trip.to!.name, from_point: { lat: trip.from!.lat, lng: trip.from!.lng }, to_point: { lat: trip.to!.lat, lng: trip.to!.lng } }
          : { pickup: f.pickup, quantity: Number(f.quantity) }),
        ...(known ? {} : { ...person, village_id: Number(person.village_id) }),
      })
      onDone()
    })}>
      {known ? <p><strong>{known.full_name}</strong>{known.village && <span className="muted"> · {localName(known.village, lang)}</span>}</p> : (
        <>
          <p className="muted">{t('New caller. Take these details.')}</p>
          <Field label="Name" error={form.errors.full_name} value={person.full_name} onChange={(e) => setPerson({ ...person, full_name: e.target.value })} maxLength={80} />
          <Field label="House and street" value={person.address} onChange={(e) => setPerson({ ...person, address: e.target.value })} maxLength={200} />
          <Field label="Caller's language">
            <select value={person.language} onChange={(e) => setPerson({ ...person, language: e.target.value as Lang })}>
              {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
            </select>
          </Field>
          <label className="check">
            <input type="checkbox" checked={person.whatsapp_ok} onChange={(e) => setPerson({ ...person, whatsapp_ok: e.target.checked })} />
            {t('The caller agrees to get WhatsApp messages')}
          </label>
        </>
      )}
      {!known?.village_id && <VillageField value={person.village_id} onChange={(village_id) => setPerson({ ...person, village_id })} error={form.errors.village_id} />}
      <Field label="Type of vehicle" error={form.errors.type_id}>
        <select value={f.type_id} onChange={set('type_id')}>
          <option value="">{t('Choose')}</option>
          {types.data.map((x) => <option key={x.id} value={x.id}>{localName(x, lang)}</option>)}
        </select>
      </Field>
      <div className="row">
        <Field label="Date" type="date" min={today()} value={f.day} onChange={set('day')} />
        <Field label="Time">
          <select value={f.slot} onChange={set('slot')}>
            {Object.entries(SLOTS).map(([key, label]) => <option key={key} value={key}>{t(label)}</option>)}
          </select>
        </Field>
      </div>
      {byKm && <RoutePicker value={trip} onChange={setTrip} route={route} errors={form.errors} />}
      {byKm && <FormError message={routeError} />}
      {ready && <VehicleChoice key={`${type.id}-${f.day}-${f.slot}-${person.village_id}`} type={type} day={f.day} slot={f.slot} village={person.village_id} mobile={caller.mobile} km={route?.km} value={f.vehicle_id} onChange={(vehicle_id) => setF({ ...f, vehicle_id })} error={form.errors.vehicle_id} />}
      {type && !byKm && (
        <>
          <Field label={HOW_MANY[type.unit]} error={form.errors.quantity} type="number" inputMode="decimal" value={f.quantity} onChange={set('quantity')} />
          <Field label="Pickup place or field" error={form.errors.pickup} value={f.pickup} onChange={set('pickup')} maxLength={200} />
        </>
      )}
      <FormError message={form.message} />
      <button disabled={form.busy}>{t('Send booking request')}</button>
    </form>
  )
}

function VehicleChoice({ type, day, slot, village, mobile, km, value, onChange, error }: { type: VehicleType; day: string; slot: Slot; village: string; mobile: string; km?: number; value: string; onChange: (id: string) => void; error?: string }) {
  const { t, lang } = useLanguage()
  const found = useData<Found[]>(`/admin/free-vehicles?type_id=${type.id}&day=${day}&slot=${slot}&village_id=${village}&mobile=${mobile}`)
  if (!found.data) return <Loading error={found.error} />
  if (!found.data.length) return <p className="error">{t('No vehicle is free then. Try another date or time.')}</p>
  return (
    <Field label="Vehicle" error={error}>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">{t('Choose')}</option>
        {found.data.map((v) => <option key={v.id} value={v.id}>{v.owner} · {localName(v.village, lang)} · {type.unit === 'km' && km ? money(fare(km, v.rate, v.min_fare)) : `${money(v.rate)} ${t(PER[type.unit])}`}</option>)}
      </select>
    </Field>
  )
}
