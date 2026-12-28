import { LANGUAGES, useLanguage, type Lang } from './LanguageContext'

export default function LanguageSelect() {
  const { lang, setLang, t } = useLanguage()
  return (
    <select className="language" aria-label={t('Language')} value={lang} onChange={(e) => setLang(e.target.value as Lang)}>
      {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
    </select>
  )
}
