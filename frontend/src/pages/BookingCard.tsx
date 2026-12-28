import { MapPin, Phone } from 'lucide-react'
import { lazy, Suspense, useEffect, useState } from 'react'
import { localName, useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api, ApiError, type Booking, type Person } from '../shared/api'
import { checks, Field, FormError, useSubmit } from '../shared/form'
import { HOW_MANY, money, SLOTS, showDay, STATUSES, today } from '../shared/labels'

const TripMap = lazy(() => import('./TripMap'))

// Sends the driver's position while this card is on the screen
function ShareLocation({ id }: { id: number }) {
  const { t } = useLanguage()
  const [on, setOn] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!on) return
    let sent = 0
    const fail = () => (setError(msg('Location could not be read. Allow location for this site.')), setOn(false))
    if (!navigator.geolocation || !window.isSecureContext) return void fail()
    const watch = navigator.geolocation.watchPosition(({ coords }) => {
      if (Date.now() - sent < 10000) return
      sent = Date.now()
      api(`/bookings/${id}/location`, 'POST', { lat: coords.latitude, lng: coords.longitude }).catch((e) => setError(e.message))
    }, fail, { enableHighAccuracy: true })
    return () => navigator.geolocation.clearWatch(watch)
  }, [on, id])

  return (
    <>
      <button className={on ? '' : 'quiet'} onClick={() => (setError(''), setOn(!on))}><MapPin size={18} />{t(on ? 'Stop sharing location' : 'Share my location')}</button>
      {on && <small className="muted">{t('Keep this screen open while you travel.')}</small>}
      <FormError message={error} />
    </>
  )
}

function Contact({ label, person }: { label: string; person: Person }) {
  const { t } = useLanguage()
  return (
    <div className="between">
      <span><span className="muted">{t(label)}: </span>{person.name}</span>
      {person.mobile && <a className="call" href={`tel:${person.mobile}`}><Phone size={16} />{person.mobile}</a>}
    </div>
  )
}

export default function BookingCard({ booking: b, onChange, office }: { booking: Booking; onChange: () => void; office?: boolean }) {
  const { t, lang } = useLanguage()
  const [error, setError] = useState('')
  const [sure, setSure] = useState(false)
  const [code, setCode] = useState('')
  const [done, setDone] = useState(String(b.quantity))
  const start = useSubmit()
  const complete = useSubmit()
  // The office acts for an owner it has phoned; opened on purpose, so nothing is pressed by mistake
  const [forOwner, setForOwner] = useState(false)
  const office_can = office && !b.is_owner && (b.status === 'requested' || b.status === 'accepted' || b.status === 'started' || (b.status === 'completed' && !b.pay_method))
  const answers = b.is_owner || (office_can && forOwner)
  const open = b.status === 'accepted' || b.status === 'started'
  const finishes = (b.is_owner && b.status === 'started') || (office_can && forOwner && open && b.day <= today())

  const act = async (action: string, body?: unknown) => {
    setError('')
    try {
      await api(`/bookings/${b.id}/${action}`, 'POST', body)
    } catch (e) {
      if (!(e instanceof ApiError)) throw e
      setError(e.message)
    }
    onChange()
  }

  return (
    <section className="card">
      <div className="between">
        <strong>{localName(b.type, lang)} · {b.reg_no}</strong>
        <span className={`badge ${b.status}`}>{t(STATUSES[b.status])}</span>
      </div>
      <div>{showDay(b.day)} · {t(SLOTS[b.slot])}{b.by_office && <span className="muted"> · {t('Booked by phone')}</span>}</div>
      <div className="muted">{t(HOW_MANY[b.unit])}: {b.quantity} × {money(b.rate)}
        {b.min_fare > 0 && ` · ${t('minimum {amount}', { amount: money(b.min_fare) })}`}{b.approximate && ` · ${t('Approximate distance')}`}</div>
      <div>{b.pickup}{b.drop_place && ` → ${b.drop_place}`}{b.village && <span className="muted"> · {localName(b.village, lang)}</span>}</div>
      <div>{b.amount === null ? <>{t('Estimated amount')}: <strong>{money(b.estimate)}</strong></> : <>{t('Amount')}: <strong>{money(b.amount)}</strong></>}
        {b.pay_method && <span className="ok"> · {t(b.pay_method === 'cash' ? 'Paid by cash' : 'Paid by UPI')}</span>}</div>
      {b.service_charge ? <div className="muted">{t('Service charge')}: {money(b.service_charge)}</div> : null}
      {b.from_point && b.to_point && (b.status === 'accepted' || b.status === 'started' || b.status === 'requested') && (
        <a target="_blank" rel="noreferrer" href={`https://www.google.com/maps/dir/?api=1&origin=${b.from_point.lat},${b.from_point.lng}&destination=${b.to_point.lat},${b.to_point.lng}`}>{t('Show the route')}</a>
      )}
      {!b.is_customer && <Contact label="Customer" person={b.customer} />}
      {!b.is_owner && <Contact label="Owner" person={b.owner} />}
      {!b.is_owner && b.driver && <Contact label="Driver" person={b.driver} />}

      {b.start_code && <p className="code-box">{t('Start code')}: <strong>{b.start_code}</strong><small>{t(b.is_customer ? 'Tell this to the driver only when the vehicle arrives.' : 'Read this to the caller. It is for the driver on arrival.')}</small></p>}
      {b.location && (
        <>
          <Suspense fallback={<p className="muted">{t('Loading…')}</p>}><TripMap lat={b.location.lat} lng={b.location.lng} /></Suspense>
          <small className="muted">{t('Last seen at {time}', { time: new Date(b.location.at).toLocaleTimeString('en-IN') })}</small>
        </>
      )}

      {office_can && <button className="quiet" aria-expanded={forOwner} onClick={() => setForOwner(!forOwner)}>{t(forOwner ? 'Close' : 'Act for the owner')}</button>}
      {office_can && forOwner && <small className="muted">{t('Phone the owner first. This is recorded in your name.')}</small>}
      {office_can && forOwner && open && b.day > today() && <small className="muted">{t('The job can be completed on or after the work date.')}</small>}

      {answers && b.status === 'requested' && (
        <div className="row">
          <button onClick={() => act('accept')}>{t('Accept')}</button>
          <button className="quiet" onClick={() => act('reject')}>{t('Reject')}</button>
        </div>
      )}
      {b.is_owner && (b.status === 'accepted' || b.status === 'started') && <ShareLocation id={b.id} />}
      {b.is_owner && b.status === 'accepted' && (
        <form noValidate onSubmit={(e) => start.submit(e, { code: checks.required(code) }, async () => {
          await api(`/bookings/${b.id}/start`, 'POST', { code })
          onChange()
        })}>
          <Field label="Start code from the customer" error={start.errors.code} inputMode="numeric" maxLength={4} value={code} onChange={(e) => setCode(e.target.value)} />
          <FormError message={start.message} />
          <button disabled={start.busy}>{t('Start work')}</button>
        </form>
      )}
      {finishes && (
        <form noValidate onSubmit={(e) => complete.submit(e, { quantity: Number(done) > 0 ? '' : msg('Enter a valid number') }, async () => {
          await api(`/bookings/${b.id}/complete`, 'POST', { quantity: Number(done) })
          onChange()
        })}>
          {b.unit !== 'seat' && b.unit !== 'km' && <Field label={HOW_MANY[b.unit]} error={complete.errors.quantity} type="number" inputMode="decimal" step={0.5} value={done} onChange={(e) => setDone(e.target.value)} />}
          <FormError message={complete.message} />
          <button disabled={complete.busy}>{t('Work completed')}: {money(b.unit === 'km' || b.unit === 'seat' ? b.estimate : Math.round(b.rate * (Number(done) || 0)))}</button>
        </form>
      )}
      {answers && b.status === 'completed' && !b.pay_method && (
        <div className="row">
          <button onClick={() => act('paid', { method: 'cash' })}>{t('Got cash')}</button>
          <button className="quiet" onClick={() => act('paid', { method: 'upi' })}>{t('Got UPI')}</button>
        </div>
      )}
      {(b.status === 'accepted' && (b.is_customer || b.is_owner || office)) || (b.status === 'requested' && (b.is_customer || office)) ? (
        <button className="link danger" onClick={() => (sure ? act('cancel') : setSure(true))}>{t(sure ? 'Tap again to cancel' : 'Cancel booking')}</button>
      ) : null}
      <FormError message={error} />
    </section>
  )
}
