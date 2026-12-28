import { useState } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router-dom'
import { localName, useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api, type Category, type Found, type Route, type Slot, type VehicleType } from '../shared/api'
import { Field, FormError, Loading, useData, useSubmit } from '../shared/form'
import { CATEGORIES, fare, HOW_MANY, money, PER, SLOTS, today } from '../shared/labels'
import RoutePicker, { remember, useRoute, type Trip } from './RoutePicker'

export default function Book() {
  const category = useParams().category as Category
  const types = useData<VehicleType[]>('/vehicle-types')
  if (!CATEGORIES[category]) return <Navigate to="/" replace />
  if (!types.data) return <Loading error={types.error} />
  return category === 'farm'
    ? <FarmWork types={types.data.filter((v) => v.category === category)} />
    : <Travel key={category} category={category} types={types.data} />
}

function When({ day, slot, setDay, setSlot }: { day: string; slot: Slot; setDay: (d: string) => void; setSlot: (s: Slot) => void }) {
  const { t } = useLanguage()
  return (
    <div className="row">
      <Field label="Date" type="date" min={today()} value={day} onChange={(e) => setDay(e.target.value)} />
      <Field label="Time">
        <select value={slot} onChange={(e) => setSlot(e.target.value as Slot)}>
          {Object.entries(SLOTS).map(([key, label]) => <option key={key} value={key}>{t(label)}</option>)}
        </select>
      </Field>
    </div>
  )
}

// Travel and transport: the places first, then every free vehicle with its fare for that distance
function Travel({ category, types }: { category: Category; types: VehicleType[] }) {
  const { t } = useLanguage()
  const [trip, setTrip] = useState<Trip>({ from: null, to: null })
  const [day, setDay] = useState(today)
  const [slot, setSlot] = useState<Slot>('morning')
  const { route, error } = useRoute(trip)
  return (
    <>
      <h1>{t(CATEGORIES[category].label)}</h1>
      <RoutePicker value={trip} onChange={setTrip} route={route} />
      <FormError message={error} />
      <When day={day} slot={slot} setDay={setDay} setSlot={setSlot} />
      {route && day ? <Fares key={`${day}-${slot}`} category={category} types={types} trip={trip} route={route} day={day} slot={slot} />
        : <p className="muted">{t('Choose where from and where to, to see the fare')}</p>}
    </>
  )
}

function Fares({ category, types, trip, route, day, slot }: { category: Category; types: VehicleType[]; trip: Trip; route: Route; day: string; slot: Slot }) {
  const { t, lang } = useLanguage()
  const navigate = useNavigate()
  const found = useData<Found[]>(`/vehicles/search?category=${category}&day=${day}&slot=${slot}`)
  const [picked, setPicked] = useState<number | null>(null)
  const form = useSubmit()
  if (!found.data) return <Loading error={found.error} />
  if (!found.data.length) return <p className="card">{t('No vehicle is free then. Try another date or time.')}</p>

  const book = (e: React.FormEvent, vehicle: Found) => form.submit(e, {}, async () => {
    const { from, to } = trip
    await api('/bookings', 'POST', {
      vehicle_id: vehicle.id, day, slot, pickup: from!.name, drop_place: to!.name,
      from_point: { lat: from!.lat, lng: from!.lng }, to_point: { lat: to!.lat, lng: to!.lng },
    })
    remember(from!, to!)
    navigate('/bookings')
  })

  return (
    <>
      {found.data.map((v) => {
        const type = types.find((x) => x.id === v.type_id)!
        const total = fare(route.km, v.rate, v.min_fare)
        return (
          <section className="card" key={v.id}>
            <div className="between">
              <div>
                <strong>{localName(type, lang)}</strong>
                <div className="muted">{[v.title, v.owner, localName(v.village, lang)].filter(Boolean).join(' · ')}</div>
                <div className="muted">{money(v.rate)} {t(PER.km)}{v.min_fare > 0 && ` · ${t('minimum {amount}', { amount: money(v.min_fare) })}`}</div>
              </div>
              <div className="price"><strong>{money(total)}</strong><small>{route.km} km</small></div>
            </div>
            {picked === v.id ? (
              <form noValidate onSubmit={(e) => book(e, v)}>
                <p className="muted">{t('You pay the owner after the work, by cash or UPI.')}</p>
                <FormError message={form.message} />
                <button disabled={form.busy}>{t('Send booking request')}: {money(total)}</button>
              </form>
            ) : <button onClick={() => setPicked(v.id)}>{t('Book')}</button>}
          </section>
        )
      })}
    </>
  )
}

// Farm machines are charged by the hour or the acre
function FarmWork({ types }: { types: VehicleType[] }) {
  const { t, lang } = useLanguage()
  const [typeId, setTypeId] = useState<number | null>(null)
  const [day, setDay] = useState(today)
  const [slot, setSlot] = useState<Slot>('morning')
  const type = types.find((v) => v.id === typeId)
  return (
    <>
      <h1>{t(CATEGORIES.farm.label)}</h1>
      <div className="chips">
        {types.map((v) => (
          <button key={v.id} className={v.id === typeId ? 'chip on' : 'chip'} aria-pressed={v.id === typeId} onClick={() => setTypeId(v.id)}>{localName(v, lang)}</button>
        ))}
      </div>
      <When day={day} slot={slot} setDay={setDay} setSlot={setSlot} />
      {type && day ? <Results key={`${type.id}-${day}-${slot}`} type={type} day={day} slot={slot} />
        : <p className="muted">{t('Choose the vehicle and the date')}</p>}
    </>
  )
}

function Results({ type, day, slot }: { type: VehicleType; day: string; slot: Slot }) {
  const { t, lang } = useLanguage()
  const found = useData<Found[]>(`/vehicles/search?type_id=${type.id}&day=${day}&slot=${slot}`)
  const [picked, setPicked] = useState<number | null>(null)
  if (!found.data) return <Loading error={found.error} />
  if (!found.data.length) return <p className="card">{t('No vehicle is free then. Try another date or time.')}</p>
  return (
    <>
      {found.data.map((v) => (
        <section className="card" key={v.id}>
          <div className="between">
            <div>
              <strong>{v.title || localName(type, lang)}</strong>
              <div className="muted">{v.owner} · {localName(v.village, lang)}</div>
            </div>
            <div className="price"><strong>{money(v.rate)}</strong><small>{t(PER[type.unit])}</small></div>
          </div>
          {picked === v.id ? <FarmForm vehicle={v} type={type} day={day} slot={slot} />
            : <button onClick={() => setPicked(v.id)}>{t('Book')}</button>}
        </section>
      ))}
    </>
  )
}

function FarmForm({ vehicle, type, day, slot }: { vehicle: Found; type: VehicleType; day: string; slot: Slot }) {
  const { t } = useLanguage()
  const navigate = useNavigate()
  const [quantity, setQuantity] = useState('1')
  const [pickup, setPickup] = useState('')
  const form = useSubmit()
  const count = Number(quantity)
  return (
    <form noValidate onSubmit={(e) => form.submit(e, { quantity: count > 0 ? '' : msg('Enter a valid number'), pickup: pickup.trim().length >= 3 ? '' : msg('Tell the driver where to come') }, async () => {
      await api('/bookings', 'POST', { vehicle_id: vehicle.id, day, slot, quantity: count, pickup })
      navigate('/bookings')
    })}>
      <Field label={HOW_MANY[type.unit]} error={form.errors.quantity} type="number" inputMode="decimal" min={0.5} step={0.5} value={quantity} onChange={(e) => setQuantity(e.target.value)} />
      <Field label="Pickup place or field" error={form.errors.pickup} value={pickup} onChange={(e) => setPickup(e.target.value)} maxLength={200} />
      <p>{t('Estimated amount')}: <strong>{money(Math.round(vehicle.rate * (count > 0 ? count : 0)))}</strong></p>
      <p className="muted">{t('You pay the owner after the work, by cash or UPI.')}</p>
      <FormError message={form.message} />
      <button disabled={form.busy}>{t('Send booking request')}</button>
    </form>
  )
}
