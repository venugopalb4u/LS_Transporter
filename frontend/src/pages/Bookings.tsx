import { useLanguage } from '../i18n/LanguageContext'
import { msg } from '../i18n/msg'
import BookingList from './BookingList'

export default function Bookings() {
  const { t } = useLanguage()
  return (
    <>
      <h1>{t('My bookings')}</h1>
      <BookingList path="/bookings" empty={msg('You have not booked anything yet.')} />
    </>
  )
}
