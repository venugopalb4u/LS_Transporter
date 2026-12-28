import { useState, type ReactNode } from 'react'
import { localName, useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api, ApiError, type Vehicle, type VehicleType } from '../shared/api'
import { checks, Field, FormError, Loading, mobileInput, useData, useSubmit, type Errors } from '../shared/form'
import { money, PER, showDay, today } from '../shared/labels'
import { useSession } from '../shared/session'
import BookingList from './BookingList'
import { VillageField } from './PersonFields'

const STATE = { pending: msg('Waiting for office approval'), approved: msg('Approved'), blocked: msg('Stopped by the office') }

export default function Vehicles() {
  const { t } = useLanguage()
  const types = useData<VehicleType[]>('/vehicle-types')
  const mine = useData<Vehicle[]>('/my/vehicles')
  const ledger = useData<{ balance: number }>('/my/ledger')
  const [tab, setTab] = useState<'jobs' | 'vehicles'>('jobs')
  const [adding, setAdding] = useState(false)
  if (!types.data || !mine.data) return <Loading error={types.error || mine.error} />

  const showForm = adding || !mine.data.length
  return (
    <>
      <h1>{t('My vehicles')}</h1>
      {!!ledger.data?.balance && <p className="card warn">{t('Service charge pending')}: <strong>{money(ledger.data.balance)}</strong></p>}
      {!!mine.data.length && (
        <div className="chips">
          <button className={tab === 'jobs' ? 'chip on' : 'chip'} onClick={() => setTab('jobs')}>{t('Jobs')}</button>
          <button className={tab === 'vehicles' ? 'chip on' : 'chip'} onClick={() => setTab('vehicles')}>{t('Vehicles')}</button>
        </div>
      )}
      {!!mine.data.length && tab === 'jobs' ? <BookingList path="/jobs" empty={msg('No bookings for your vehicles yet.')} /> : (
        <>
          {mine.data.map((v) => <VehicleCard key={v.id} vehicle={v} type={types.data!.find((x) => x.id === v.type_id)!} onChange={mine.reload} />)}
          {showForm ? <VehicleForm types={types.data} onDone={() => (setAdding(false), setTab('vehicles'), mine.reload())} />
            : <button onClick={() => setAdding(true)}>{t('Add a vehicle')}</button>}
        </>
      )}
    </>
  )
}

interface CardProps {
  vehicle: Vehicle
  type: VehicleType
  onChange: () => void
  base?: string // the office uses its own address for another person's vehicle
  bare?: boolean // inside a card that already shows the vehicle
}

export function VehicleCard({ vehicle: v, type, onChange, base = '/my/vehicles', bare }: CardProps) {
  const { t, lang } = useLanguage()
  const [editing, setEditing] = useState(false)
  const [day, setDay] = useState('')
  const [error, setError] = useState('')
  const [booked, setBooked] = useState(0)
  const send = async (path: string, method: string, body: unknown) => {
    setError('')
    try {
      const changed = await api<{ booked?: number }>(path, method, body)
      setBooked(changed.booked ?? 0)
      onChange()
    } catch (e) {
      if (!(e instanceof ApiError)) throw e
      setError(e.message)
    }
  }
  const { busy_days, id, status, reg_no, type_id, ...details } = v

  return (
    <section className={bare ? 'card bare' : 'card'}>
      {!bare && (
        <div className="between">
          <strong>{localName(type, lang)} · {reg_no}</strong>
          <span className={`badge ${status === 'approved' ? 'accepted' : status === 'blocked' ? 'rejected' : ''}`}>{t(STATE[status])}</span>
        </div>
      )}
      <div>{money(v.rate)} {t(PER[type.unit])}{v.title && ` · ${v.title}`}</div>
      <label className="check">
        <input type="checkbox" checked={v.is_available} onChange={(e) => send(`${base}/${id}`, 'PATCH', { ...details, driver_mobile: details.driver_mobile || null, is_available: e.target.checked })} />
        {t('Taking bookings')}
      </label>
      <div className="row">
        <input type="date" aria-label={t('Close a date')} min={today()} value={day} onChange={(e) => setDay(e.target.value)} />
        <button className="quiet" disabled={!day} onClick={() => send(`${base}/${id}/busy`, 'POST', { day, busy: true })}>{t('Close this date')}</button>
      </div>
      {!!busy_days.length && (
        <div className="chips">
          {busy_days.map((d) => <button key={d} className="chip" title={t('Open again')} onClick={() => send(`${base}/${id}/busy`, 'POST', { day: d, busy: false })}>{showDay(d)} ✕</button>)}
        </div>
      )}
      {booked > 0 && <p className="error">{t('{count} accepted booking(s) on that date are not cancelled. Phone the customer.', { count: booked })}</p>}
      <FormError message={error} />
      {editing ? <VehicleForm types={[type]} vehicle={v} base={base} onDone={() => (setEditing(false), onChange())} />
        : <button className="link" onClick={() => setEditing(true)}>{t('Change details')}</button>}
    </section>
  )
}

interface FormProps {
  types: VehicleType[]
  vehicle?: Vehicle
  onDone: () => void
  // used by the office, which adds the owner's details to the same form
  village?: number | null
  children?: (errors: Errors) => ReactNode
  check?: () => Errors
  save?: (body: Record<string, unknown>) => Promise<unknown>
  base?: string
}

export function VehicleForm({ types, vehicle, onDone, village, children, check, save, base = '/my/vehicles' }: FormProps) {
  const { t, lang } = useLanguage()
  const { me } = useSession()
  const [f, setF] = useState({
    type_id: String(vehicle?.type_id ?? ''), reg_no: vehicle?.reg_no ?? '', village_id: String(vehicle?.village_id ?? (save ? village : me!.village_id) ?? ''),
    title: vehicle?.title ?? '', rate: String(vehicle?.rate ?? ''), min_fare: String(vehicle?.min_fare ?? '0'), capacity: String(vehicle?.capacity ?? '1'),
    driver_name: vehicle?.driver_name ?? '', driver_mobile: vehicle?.driver_mobile ?? '',
  })
  const set = (key: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [key]: e.target.value })
  const type = types.find((x) => x.id === Number(f.type_id))
  const form = useSubmit()
  const whole = (v: string, max: number) => (Number.isInteger(Number(v)) && Number(v) >= 1 && Number(v) <= max ? '' : msg('Enter a valid number'))

  return (
    <form noValidate className={vehicle ? '' : 'card'} onSubmit={(e) => form.submit(e, {
      ...check?.(),
      type_id: checks.required(f.type_id), reg_no: /^[A-Za-z0-9]{6,15}$/.test(f.reg_no.replace(/[\s-]/g, '')) ? '' : msg('Enter the vehicle registration number'),
      village_id: checks.required(f.village_id), rate: whole(f.rate, 100000), capacity: whole(f.capacity, 20),
      min_fare: Number.isInteger(Number(f.min_fare)) && Number(f.min_fare) >= 0 ? '' : msg('Enter a valid number'),
      driver_mobile: f.driver_mobile ? checks.mobile(f.driver_mobile) : '',
    }, async () => {
      const body = { village_id: Number(f.village_id), title: f.title, rate: Number(f.rate), min_fare: type?.unit === 'km' ? Number(f.min_fare) : 0, capacity: Number(f.capacity), driver_name: f.driver_name, driver_mobile: f.driver_mobile || null, is_available: vehicle?.is_available ?? true }
      const added = { ...body, type_id: Number(f.type_id), reg_no: f.reg_no }
      if (save) await save(added)
      else await api(vehicle ? `${base}/${vehicle.id}` : base, vehicle ? 'PATCH' : 'POST', vehicle ? body : added)
      onDone()
    })}>
      {children?.(form.errors)}
      {!vehicle && (
        <>
          <h2>{t('Add a vehicle')}</h2>
          <Field label="Type of vehicle" error={form.errors.type_id}>
            <select value={f.type_id} onChange={set('type_id')}>
              <option value="">{t('Choose')}</option>
              {types.map((x) => <option key={x.id} value={x.id}>{localName(x, lang)}</option>)}
            </select>
          </Field>
          <Field label="Registration number" error={form.errors.reg_no} value={f.reg_no} onChange={set('reg_no')} maxLength={20} autoCapitalize="characters" />
        </>
      )}
      <Field label="Company and model" error={form.errors.title} value={f.title} onChange={set('title')} maxLength={80} />
      <VillageField value={f.village_id} onChange={(village_id) => setF({ ...f, village_id })} error={form.errors.village_id} />
      <Field label="Your rate in rupees" error={form.errors.rate} inputMode="numeric" value={f.rate} onChange={set('rate')} />
      {type && <small className="muted">{t(PER[type.unit])}</small>}
      {type?.unit === 'km' && <Field label="Minimum fare in rupees" error={form.errors.min_fare} inputMode="numeric" value={f.min_fare} onChange={set('min_fare')} />}
      {type?.category === 'ride' && <Field label="Passenger seats" error={form.errors.capacity} inputMode="numeric" value={f.capacity} onChange={set('capacity')} />}
      <Field label="Driver name, if not you" error={form.errors.driver_name} value={f.driver_name} onChange={set('driver_name')} maxLength={80} />
      <Field label="Driver mobile number" error={form.errors.driver_mobile} value={f.driver_mobile} onChange={set('driver_mobile')} {...mobileInput} />
      <FormError message={form.message} />
      <button disabled={form.busy}>{t('Save')}</button>
    </form>
  )
}
