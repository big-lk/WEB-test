import { headers } from 'next/headers'

export type SiteLang = 'zh' | 'ja' | 'en'

// 当前请求的语言：只有地址带 ?lang=ja|en 时才是日、英，否则是默认的中文。
export function getRequestLang(): SiteLang {
  const v = headers().get('x-lang')
  return v === 'ja' || v === 'en' ? v : 'zh'
}

// 语言地址：中文是原地址，日英加 ?lang=
export function langPath(path: string, lang: SiteLang) {
  if (lang === 'zh') return path
  return `${path}${path.includes('?') ? '&' : '?'}lang=${lang}`
}

// canonical 指向当前语言的地址，并列出三语互指（hreflang）
export function langAlternates(path: string, lang: SiteLang) {
  return {
    canonical: langPath(path, lang),
    languages: {
      'zh-CN': langPath(path, 'zh'),
      ja: langPath(path, 'ja'),
      en: langPath(path, 'en'),
      'x-default': langPath(path, 'zh'),
    },
  }
}

export const ogLocale: Record<SiteLang, string> = { zh: 'zh_CN', ja: 'ja_JP', en: 'en_US' }
