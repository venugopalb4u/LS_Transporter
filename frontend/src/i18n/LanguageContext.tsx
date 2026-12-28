// Same method as LS Nursery: the English text is the key, the choice is remembered on the device.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { translations, type Lang } from './translations'

export type { Lang }

export const LANGUAGES: Array<{ code: Lang; label: string }> = [
  { code: 'te', label: 'తెలుగు' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'en', label: 'English' },
]

const STORAGE_KEY = 'lsport_lang'

function readStoredLang(): Lang | null {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === 'en' || saved === 'te' || saved === 'hi') return saved
  } catch {
    // storage blocked: ask again
  }
  return null
}

interface LanguageValue {
  lang: Lang
  chosen: boolean // false on the first visit, until a language is picked
  setLang: (lang: Lang) => void
  t: (text: string, values?: Record<string, string | number>) => string
}

const LanguageContext = createContext<LanguageValue>(null!)

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [stored, setStored] = useState<Lang | null>(readStoredLang)
  const lang = stored ?? 'en'

  useEffect(() => {
    document.documentElement.lang = lang
  }, [lang])

  const setLang = useCallback((next: Lang) => {
    setStored(next)
    try {
      localStorage.setItem(STORAGE_KEY, next)
    } catch {
      // storage blocked: the choice lasts for this visit only
    }
  }, [])

  const t = useCallback(
    (text: string, values?: Record<string, string | number>) => {
      let out = lang !== 'en' && Object.prototype.hasOwnProperty.call(translations[lang], text) ? translations[lang][text] : text
      for (const [key, value] of Object.entries(values ?? {})) out = out.replace(`{${key}}`, String(value))
      return out
    },
    [lang],
  )

  const value = useMemo(() => ({ lang, chosen: stored !== null, setLang, t }), [lang, stored, setLang, t])
  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>
}

export const useLanguage = () => useContext(LanguageContext)

// A village or vehicle type name in the chosen language
export const localName = (item: { name_en: string; name_te: string; name_hi: string }, lang: Lang) =>
  item[`name_${lang}`] || item.name_en
