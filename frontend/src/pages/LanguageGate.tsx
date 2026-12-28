import { LANGUAGES, useLanguage } from '../i18n/LanguageContext'

export default function LanguageGate() {
  const { setLang } = useLanguage()
  return (
    <div className="center">
      <img className="big-logo" src="/logo.svg" alt="LS Port" />
      <h1>భాష · भाषा · Language</h1>
      {LANGUAGES.map((l) => <button key={l.code} className="huge" onClick={() => setLang(l.code)}>{l.label}</button>)}
    </div>
  )
}
