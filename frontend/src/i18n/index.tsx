import { createContext, useContext, useMemo, useState, type ReactNode } from "react"

import { en } from "./en"
import { ru } from "./ru"

type Dict = typeof en
type Lang = "en" | "ru"

const DICTS: Record<Lang, Dict> = { en, ru }

interface I18nCtx {
  lang: Lang
  t: Dict
  setLang: (l: Lang) => void
}

const Ctx = createContext<I18nCtx>({ lang: "en", t: en, setLang: () => {} })

export function I18nProvider({
  initialLang,
  children,
}: {
  initialLang: Lang
  children: ReactNode
}) {
  const [lang, setLang] = useState<Lang>(initialLang)
  const value = useMemo(() => ({ lang, t: DICTS[lang], setLang }), [lang])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export function useI18n() {
  return useContext(Ctx)
}
