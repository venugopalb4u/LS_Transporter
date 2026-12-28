import { useEffect } from 'react'
import { useLanguage } from '../i18n/LanguageContext'
import type { Booking } from '../shared/api'
import { Loading, useData } from '../shared/form'
import BookingCard from './BookingCard'

// Read again every 10 seconds, so the status and the vehicle on the map stay current
export default function BookingList({ path, empty, office }: { path: string; empty: string; office?: boolean }) {
  const { t } = useLanguage()
  const { data, error, reload } = useData<Booking[]>(path)
  useEffect(() => {
    const timer = setInterval(reload, 10000)
    return () => clearInterval(timer)
  }, [reload])
  if (!data) return <Loading error={error} />
  return data.length ? <>{data.map((b) => <BookingCard key={b.id} booking={b} onChange={reload} office={office} />)}</> : <p className="muted">{t(empty)}</p>
}
