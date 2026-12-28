// Where from and where to: search a name, tap the map, use the phone's location, or a saved place
import { LocateFixed } from 'lucide-react'
import { lazy, Suspense, useEffect, useState } from 'react'
import { localName, useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import { api, ApiError, type Point, type Route, type Village } from '../shared/api'
import { FormError, useData } from '../shared/form'

const MapView = lazy(() => import('./MapView'))

export interface Place extends Point { name: string }
export interface Trip { from: Place | null; to: Place | null }
type End = keyof Trip

const RECENT = 'lsport_places'
export function recentPlaces(): Place[] {
  try {
    return JSON.parse(localStorage.getItem(RECENT) ?? '[]')
  } catch {
    return []
  }
}
export function remember(...places: Place[]) {
  const all = [...places, ...recentPlaces()].filter((p, i, list) => list.findIndex((q) => q.name === p.name) === i)
  localStorage.setItem(RECENT, JSON.stringify(all.slice(0, 5)))
}

// The distance of the chosen trip, or null until both ends are known
export function useRoute({ from, to }: Trip) {
  const [route, setRoute] = useState<Route | null>(null)
  const [error, setError] = useState('')
  const key = from && to ? `${from.lat},${from.lng},${to.lat},${to.lng}` : ''
  useEffect(() => {
    setRoute(null)
    setError('')
    if (!from || !to) return
    let current = true
    api<Route>('/places/route', 'POST', { from_point: { lat: from.lat, lng: from.lng }, to_point: { lat: to.lat, lng: to.lng } })
      .then((r) => current && setRoute(r))
      .catch((e) => current && setError(e.message))
    return () => { current = false }
    // only a changed point needs a new distance, not a changed name
  }, [key])
  return { route, error }
}

export default function RoutePicker({ value, onChange, route, errors = {} }: { value: Trip; onChange: (value: Trip) => void; route: Route | null; errors?: { from?: string; to?: string } }) {
  const { t, lang } = useLanguage()
  const villages = useData<Village[]>('/villages')
  const [active, setActive] = useState<End>('from')
  const saved: Place[] = [
    ...(villages.data ?? []).filter((v) => v.lat !== null).map((v) => ({ name: localName(v, lang), lat: v.lat!, lng: v.lng! })),
    ...recentPlaces(),
  ]

  const choose = (end: End, place: Place) => {
    const next = { ...value, [end]: place }
    onChange(next)
    if (end === 'from' && !next.to) setActive('to')
  }
  const tapped = async (end: End, point: Point) => {
    const found = await api<{ name: string }>(`/places/name?lat=${point.lat}&lng=${point.lng}`).catch(() => ({ name: '' }))
    choose(end, { ...point, name: found.name || t('Place marked on the map') })
  }

  return (
    <div className="card">
      {(['from', 'to'] as const).map((end) => (
        <PlaceField key={end} end={end} place={value[end]} active={active === end} error={errors[end]} onFocus={() => setActive(end)}
          onPick={(place) => choose(end, place)} onClear={() => (onChange({ ...value, [end]: null }), setActive(end))} onHere={(point) => tapped(end, point)} />
      ))}
      {!!saved.length && (
        <div className="chips">
          {saved.slice(0, 8).map((p, i) => <button type="button" key={i} className="chip" onClick={() => choose(active, p)}>{p.name.split(',')[0]}</button>)}
        </div>
      )}
      <small className="muted">{t(active === 'from' ? 'Tap the map to mark where you start' : 'Tap the map to mark where you go')}</small>
      <Suspense fallback={<p className="muted">{t('Loading…')}</p>}>
        <MapView from={value.from} to={value.to} line={route?.line} centre={saved[0]} onTap={(point) => tapped(active, point)} />
      </Suspense>
      {route && (
        <p className="distance">
          <strong>{route.km} km</strong>
          {route.minutes !== null && <span> · {t('about {count} minutes', { count: route.minutes })}</span>}
          {route.approximate && <small className="muted">{t('Approximate distance')}</small>}
        </p>
      )}
    </div>
  )
}

function PlaceField({ end, place, active, error, onFocus, onPick, onClear, onHere }: { end: End; place: Place | null; active: boolean; error?: string; onFocus: () => void; onPick: (p: Place) => void; onClear: () => void; onHere: (p: Point) => void }) {
  const { t } = useLanguage()
  const [text, setText] = useState('')
  const [results, setResults] = useState<Place[] | null>(null)
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)
  const label = end === 'from' ? msg('From') : msg('To')

  const search = async () => {
    setProblem('')
    setResults(null)
    if (text.trim().length < 3) return setProblem(msg('Type at least 3 letters'))
    setBusy(true)
    try {
      setResults(await api<Place[]>(`/places/search?q=${encodeURIComponent(text.trim())}`))
    } catch (e) {
      if (!(e instanceof ApiError)) throw e
      setProblem(e.message)
    }
    setBusy(false)
  }
  const here = () => {
    setProblem('')
    const failed = () => setProblem(msg('Location could not be read. Allow location for this site.'))
    if (!navigator.geolocation || !window.isSecureContext) return failed()
    navigator.geolocation.getCurrentPosition((p) => onHere({ lat: p.coords.latitude, lng: p.coords.longitude }), failed, { enableHighAccuracy: true, timeout: 15000 })
  }

  return (
    <div className={`field place${error ? ' bad' : ''}${active ? ' active' : ''}`}>
      <span>{end === 'from' ? 'A' : 'B'} · {t(label)}</span>
      {place ? (
        <div className="row">
          <input aria-label={t(label)} value={place.name} maxLength={200} onFocus={onFocus} onChange={(e) => onPick({ ...place, name: e.target.value })} />
          <button type="button" className="quiet narrow" aria-label={t('Change')} onClick={() => (onClear(), setText(''), setResults(null))}>✕</button>
        </div>
      ) : (
        <div className="row">
          <input aria-label={t(label)} placeholder={t('Village, market or landmark')} value={text} onFocus={onFocus} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), search())} />
          <button type="button" className="narrow" disabled={busy} onClick={search}>{t('Search')}</button>
          <button type="button" className="quiet narrow" aria-label={t('My location')} title={t('My location')} onClick={here}><LocateFixed size={20} /></button>
        </div>
      )}
      {!place && results && (results.length
        ? <div className="results">{results.map((r, i) => <button type="button" key={i} className="result" onClick={() => (onPick(r), setResults(null))}>{r.name}</button>)}</div>
        : <span className="muted">{t('Not found. Tap the place on the map.')}</span>)}
      {error && <small>{t(error)}</small>}
      <FormError message={problem} />
    </div>
  )
}
