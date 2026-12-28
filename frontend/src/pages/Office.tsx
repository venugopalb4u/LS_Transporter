import { lazy, Suspense, useState } from 'react'
import { localName, useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api, ApiError, type Vehicle, type Village, type VehicleType } from '../shared/api'
import { checks, Field, FormError, Loading, pinInput, useData, useSubmit } from '../shared/form'
import { money, PER } from '../shared/labels'
import AddOwner from './AddOwner'
import BookingList from './BookingList'
const MapView = lazy(() => import('./MapView'))
import Messages from './Messages'
import PhoneBooking from './PhoneBooking'
import { VehicleCard } from './Vehicles'

const TABS = { overview: msg('Overview'), phone: msg('Phone booking'), messages: msg('Messages'), owner: msg('Add owner'), vehicles: msg('Vehicles'), dues: msg('Dues'), contacts: msg('Contacts'), bookings: msg('Bookings'), setup: msg('Setup') }
type Tab = keyof typeof TABS

export default function Office() {
  const { t } = useLanguage()
  const [tab, setTab] = useState<Tab>('overview')
  return (
    <>
      <h1>{t('Office')}</h1>
      <div className="chips">
        {Object.entries(TABS).map(([key, label]) => <button key={key} className={tab === key ? 'chip on' : 'chip'} onClick={() => setTab(key as Tab)}>{t(label)}</button>)}
      </div>
      {tab === 'overview' && <Overview />}
      {tab === 'phone' && <PhoneBooking onDone={() => setTab('bookings')} />}
      {tab === 'messages' && <Messages />}
      {tab === 'owner' && <AddOwner onDone={() => setTab('vehicles')} />}
      {tab === 'vehicles' && <Approvals />}
      {tab === 'dues' && <Dues />}
      {tab === 'contacts' && <Contacts />}
      {tab === 'bookings' && <BookingList office path="/admin/bookings" empty={msg('No bookings yet.')} />}
      {tab === 'setup' && <Setup />}
    </>
  )
}

function Overview() {
  const { t } = useLanguage()
  const { data, error } = useData<Record<string, number>>('/admin/summary')
  if (!data) return <Loading error={error} />
  const rows: Array<[string, string | number]> = [
    [msg('People'), data.users], [msg('Approved vehicles'), data.vehicles], [msg('Waiting for approval'), data.pending],
    [msg('Bookings'), data.bookings], [msg('Completed'), data.completed], [msg('Service charge earned'), money(data.charges)], [msg('Service charge pending'), money(data.dues)],
  ]
  return <div className="tiles">{rows.map(([label, value]) => <div className="tile" key={label}><strong className="figure">{value}</strong><small>{t(label)}</small></div>)}</div>
}

interface Pending { id: number; reg_no: string; title: string; rate: number; status: string; owner: string; mobile: string; village: Village; type: VehicleType }

function Approvals() {
  const { t, lang } = useLanguage()
  const { data, error, reload } = useData<Pending[]>('/admin/vehicles')
  const [find, setFind] = useState('')
  const [open, setOpen] = useState<number | null>(null)
  if (!data) return <Loading error={error} />
  const set = async (id: number, status: string) => (await api(`/admin/vehicles/${id}/status`, 'POST', { status }), reload())
  if (!data.length) return <p className="muted">{t('No vehicles yet.')}</p>
  const wanted = find.trim().toLowerCase()
  const shown = data.filter((v) => `${v.owner} ${v.mobile} ${v.reg_no}`.toLowerCase().includes(wanted))
  return (
    <>
      <p className="muted">{t('Check the RC, insurance, permit and driving licence before approving.')}</p>
      <input type="search" aria-label={t('Owner, mobile or registration number')} placeholder={t('Owner, mobile or registration number')} value={find} onChange={(e) => setFind(e.target.value)} />
      {shown.map((v) => (
        <section className="card" key={v.id}>
          <div className="between"><strong>{localName(v.type, lang)} · {v.reg_no}</strong><span className={`badge ${v.status === 'approved' ? 'accepted' : v.status === 'blocked' ? 'rejected' : ''}`}>{t(v.status === 'approved' ? 'Approved' : v.status === 'blocked' ? 'Stopped by the office' : 'Waiting for office approval')}</span></div>
          <div>{v.owner} · <a href={`tel:${v.mobile}`}>{v.mobile}</a> · {localName(v.village, lang)}</div>
          <div className="muted">{v.title} {money(v.rate)} {t(PER[v.type.unit])}</div>
          <div className="row">
            {v.status !== 'approved' && <button onClick={() => set(v.id, 'approved')}>{t('Approve')}</button>}
            {v.status !== 'blocked' && <button className="quiet" onClick={() => set(v.id, 'blocked')}>{t('Stop')}</button>}
          </div>
          <button className="link" aria-expanded={open === v.id} onClick={() => setOpen(open === v.id ? null : v.id)}>{t(open === v.id ? 'Close' : 'Rate and dates')}</button>
          {open === v.id && <OwnerVehicle id={v.id} type={v.type} onChange={reload} />}
        </section>
      ))}
    </>
  )
}

// What the owner would change in My vehicles, done for them by the office
function OwnerVehicle({ id, type, onChange }: { id: number; type: VehicleType; onChange: () => void }) {
  const { data, error, reload } = useData<Vehicle>(`/admin/vehicles/${id}`)
  if (!data) return <Loading error={error} />
  return <VehicleCard bare base="/admin/vehicles" vehicle={data} type={type} onChange={() => (reload(), onChange())} />
}

interface Due { owner_id: number; name: string; mobile: string; balance: number }

function Dues() {
  const { t } = useLanguage()
  const { data, error, reload } = useData<Due[]>('/admin/dues')
  if (!data) return <Loading error={error} />
  return data.length ? <>{data.map((d) => <DueCard key={d.owner_id} due={d} onChange={reload} />)}</> : <p className="muted">{t('Nothing is pending.')}</p>
}

function DueCard({ due, onChange }: { due: Due; onChange: () => void }) {
  const { t } = useLanguage()
  const [amount, setAmount] = useState(String(due.balance))
  const [note, setNote] = useState('')
  const form = useSubmit()
  const valid = Number.isInteger(Number(amount)) && Number(amount) >= 1 && Number(amount) <= due.balance
  return (
    <form noValidate className="card" onSubmit={(e) => form.submit(e, { amount: valid ? '' : msg('Enter a valid number') }, async () => {
      await api(`/admin/dues/${due.owner_id}/payment`, 'POST', { amount: Number(amount), note })
      onChange()
    })}>
      <div className="between"><strong>{due.name}</strong><strong>{money(due.balance)}</strong></div>
      <a href={`tel:${due.mobile}`}>{due.mobile}</a>
      <Field label="Amount received" error={form.errors.amount} inputMode="numeric" value={amount} onChange={(e) => setAmount(e.target.value)} />
      <Field label="Note or UPI reference" value={note} onChange={(e) => setNote(e.target.value)} maxLength={100} />
      <FormError message={form.message} />
      <button disabled={form.busy}>{t('Record payment')}</button>
    </form>
  )
}

interface Contact { id: number; full_name: string; mobile: string; address: string; landmark: string; is_active: boolean; is_admin: boolean; village: Village | null }

function Contacts() {
  const { t } = useLanguage()
  const [typed, setTyped] = useState('')
  const [q, setQ] = useState('')
  return (
    <>
      <form className="row" onSubmit={(e) => (e.preventDefault(), setQ(typed))}>
        <input type="search" aria-label={t('Name, mobile or village')} placeholder={t('Name, mobile or village')} value={typed} onChange={(e) => setTyped(e.target.value)} />
        <button>{t('Search')}</button>
      </form>
      <ContactList key={q} q={q} />
    </>
  )
}

function ContactList({ q }: { q: string }) {
  const { data, error, reload } = useData<Contact[]>(`/admin/users?q=${encodeURIComponent(q)}`)
  if (!data) return <Loading error={error} />
  return <>{data.map((c) => <ContactCard key={c.id} contact={c} onChange={reload} />)}</>
}

function ContactCard({ contact: c, onChange }: { contact: Contact; onChange: () => void }) {
  const { t, lang } = useLanguage()
  const [resetting, setResetting] = useState(false)
  const [pin, setPin] = useState('')
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)
  const [sure, setSure] = useState(false)
  const form = useSubmit()
  const remove = async () => {
    if (!sure) return setSure(true)
    try {
      await api(`/admin/users/${c.id}/delete`, 'POST')
      onChange()
    } catch (e) {
      if (!(e instanceof ApiError)) throw e
      setError(e.message)
      setSure(false)
    }
  }
  const toggle = async () => {
    try {
      await api(`/admin/users/${c.id}/active`, 'POST', { is_active: !c.is_active })
      onChange()
    } catch (e) {
      if (!(e instanceof ApiError)) throw e
      setError(e.message)
    }
  }
  return (
    <section className="card">
      <div className="between"><strong>{c.full_name}</strong><a href={`tel:${c.mobile}`}>{c.mobile}</a></div>
      <div className="muted">{[c.village && localName(c.village, lang), c.address, c.landmark].filter(Boolean).join(' · ')}</div>
      {!c.is_admin && (
        <div className="row">
          <button className="quiet" onClick={() => (setResetting(!resetting), setSaved(false))}>{t('New PIN')}</button>
          <button className="quiet" onClick={toggle}>{t(c.is_active ? 'Stop account' : 'Open account')}</button>
        </div>
      )}
      {!c.is_admin && <button className="link danger" onClick={remove}>{t(sure ? 'Tap again to delete for ever' : 'Delete account')}</button>}
      {sure && <small className="muted">{t('Do this only when the person has asked and you have confirmed who they are.')}</small>}
      {resetting && (
        <form noValidate onSubmit={(e) => form.submit(e, { pin: checks.pin(pin) }, async () => {
          await api(`/admin/users/${c.id}/pin`, 'POST', { pin })
          setResetting(false)
          setPin('')
          setSaved(true)
        })}>
          <Field label="New PIN" error={form.errors.pin} value={pin} onChange={(e) => setPin(e.target.value)} {...pinInput} type="text" />
          <FormError message={form.message} />
          <button disabled={form.busy}>{t('Save')}</button>
        </form>
      )}
      {saved && <p className="ok">{t('Saved')}</p>}
      <FormError message={error} />
    </section>
  )
}

function Setup() {
  const { t, lang } = useLanguage()
  const types = useData<VehicleType[]>('/vehicle-types')
  const villages = useData<Village[]>('/villages')
  const [v, setV] = useState({ name_en: '', name_te: '', name_hi: '', mandal: '', district: '' })
  const form = useSubmit()
  const set = (key: keyof typeof v) => (e: { target: { value: string } }) => setV({ ...v, [key]: e.target.value })
  if (!types.data || !villages.data) return <Loading error={types.error || villages.error} />
  return (
    <>
      <section className="card">
        <h2>{t('Service charge (percent)')}</h2>
        {types.data.map((type) => (
          <label className="between" key={type.id}>
            <span>{localName(type, lang)}</span>
            <input className="small" type="number" min={0} max={30} step={0.5} defaultValue={type.service_pct}
              onBlur={(e) => { const pct = Number(e.target.value); if (e.target.value && pct >= 0 && pct <= 30 && pct !== type.service_pct) api(`/admin/vehicle-types/${type.id}`, 'PATCH', { service_pct: pct }).then(types.reload) }} />
          </label>
        ))}
      </section>
      <form noValidate className="card" onSubmit={(e) => form.submit(e, { name_en: checks.name(v.name_en) }, async () => {
        await api('/admin/villages', 'POST', v)
        setV({ name_en: '', name_te: '', name_hi: '', mandal: '', district: '' })
        villages.reload()
      })}>
        <h2>{t('Villages')}</h2>
        {villages.data.map((x) => <VillageRow key={x.id} village={x} onChange={villages.reload} />)}
        <Field label="Village name in English" error={form.errors.name_en} value={v.name_en} onChange={set('name_en')} />
        <Field label="Village name in Telugu" value={v.name_te} onChange={set('name_te')} />
        <Field label="Village name in Hindi" value={v.name_hi} onChange={set('name_hi')} />
        <Field label="Mandal" value={v.mandal} onChange={set('mandal')} />
        <Field label="District" value={v.district} onChange={set('district')} />
        <FormError message={form.message} />
        <button disabled={form.busy}>{t('Add')}</button>
      </form>
    </>
  )
}

// Marking a village on the map makes it a place people can pick for From and To
function VillageRow({ village, onChange }: { village: Village; onChange: () => void }) {
  const { t, lang } = useLanguage()
  const [open, setOpen] = useState(false)
  const here = village.lat === null ? null : { lat: village.lat, lng: village.lng! }
  return (
    <div>
      <div className="between">
        <span>{localName(village, lang)}</span>
        <button type="button" className="link" onClick={() => setOpen(!open)}>{t(here ? 'Change on map' : 'Set on map')}</button>
      </div>
      {open && (
        <Suspense fallback={<p className="muted">{t('Loading…')}</p>}>
          <small className="muted">{t('Tap the centre of the village')}</small>
          <MapView from={here} centre={here} onTap={(point) => api(`/admin/villages/${village.id}/location`, 'POST', point).then(onChange)} />
        </Suspense>
      )}
    </div>
  )
}
