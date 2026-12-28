import { Link } from 'react-router-dom'
import { business } from '../business'
import { useLanguage } from '../i18n/LanguageContext'
import LanguageSelect from '../i18n/LanguageSelect'
import { msg } from '../i18n/msg'

const UPDATED = '28-12-2026'

const DELETING = {
  title: msg('Deleting your account'),
  lines: [
    msg('Sign in, open Profile, press Delete my account and enter your PIN. If you cannot sign in, call the office and we will delete it after confirming it is you.'),
    msg('Open bookings must be finished or cancelled, and any pending service charge paid, before an account can be deleted.'),
    msg('Your name, mobile number, address, vehicle details, pickup places and messages are removed at once. Dates and amounts of past bookings are kept without your details, for accounts.'),
    msg('Copies in database backups disappear when those backups expire.'),
  ],
}

const SECTIONS = [
  {
    title: msg('What we collect'),
    lines: [
      msg('Your name, mobile number, village, address, landmark and language.'),
      msg('For owners: vehicle details, registration number, rate, and the driver name and number.'),
      msg('Bookings: date, time, pickup and destination, their points on the map, amount and how it was paid.'),
      msg('The location of the vehicle, only while the owner shares it for an accepted booking. It is removed when the work is completed or cancelled.'),
    ],
  },
  {
    title: msg('Why we use it'),
    lines: [
      msg('To find vehicles near you, make bookings, work out fares, send booking messages and collect the service charge from owners.'),
      msg('We do not sell your details and we do not show advertisements.'),
    ],
  },
  {
    title: msg('Who can see it'),
    lines: [
      msg('Before accepting, an owner sees your name, village, pickup and destination. Phone numbers are shown to each other only after a booking is accepted.'),
      msg('People searching for a vehicle see the owner name, village, vehicle and rate.'),
      msg('The LS Port office can see accounts, vehicles, bookings and messages, to run the service and help you.'),
    ],
  },
  {
    title: msg('Other services we use'),
    lines: [
      msg('Microsoft Azure hosts the website, and Neon hosts the database.'),
      msg('OpenStreetMap services show the map, search places and measure road distance. They receive the places you search or mark.'),
      msg('If you agree to WhatsApp messages, they are sent through WhatsApp (Meta). Pressing Show the route opens Google Maps.'),
      msg('Your phone keeps your sign in, language, theme and recent places. Signing out removes your recent places.'),
    ],
  },
]

export default function Privacy({ onlyDeleting }: { onlyDeleting?: boolean }) {
  const { t } = useLanguage()
  const sections = onlyDeleting ? [DELETING] : [...SECTIONS, DELETING]
  const contact = [business.address, business.email, business.phone].filter(Boolean)
  return (
    <article className="policy">
      <div className="between"><Link to="/">{t('Back')}</Link><LanguageSelect /></div>
      <h1>{t(onlyDeleting ? 'Deleting your account' : 'Privacy policy')}</h1>
      <p className="muted">{business.name} · {t('Last updated {date}', { date: UPDATED })}</p>
      {sections.map((section) => (
        <section key={section.title}>
          {!onlyDeleting && <h2>{t(section.title)}</h2>}
          <ul>{section.lines.map((line) => <li key={line}>{t(line)}</li>)}</ul>
        </section>
      ))}
      <section>
        <h2>{t('Questions and complaints')}</h2>
        <p>{t('You can ask to see, correct or delete your details. LS Port is for people aged 18 or above.')}</p>
        <p>{contact.length ? contact.join(' · ') : t('Contact details to be added')}</p>
      </section>
    </article>
  )
}
