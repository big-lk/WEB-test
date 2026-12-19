import type { Metadata } from 'next'
import { portfolioWorks } from './portfolio-data'
import { getRequestLang, langAlternates, langPath, ogLocale, type SiteLang } from './request-lang'

// 超长时退回到最近的句读（日、中）或空格（英），不在词中间截断
const clip = (text: string, max: number) => {
  if (text.length <= max) return text
  const cut = text.slice(0, max - 1)
  const at = Math.max(cut.lastIndexOf('。'), cut.lastIndexOf('、'), cut.lastIndexOf('，'), cut.lastIndexOf('；'), cut.lastIndexOf(' '))
  const body = at > max * 0.6 ? cut.slice(0, at) : cut
  return `${body.replace(/[\s,，、;；:：]+$/, '')}…`
}

// 案例页的标题、描述、分享卡片与 canonical：按请求语言取对应语言的数据。
export function caseMetadata(id: string): Metadata {
  const lang = getRequestLang()
  const work = portfolioWorks[lang].find((w) => w.id === id) ?? portfolioWorks.zh.find((w) => w.id === id)
  if (!work) return {}
  const zh = portfolioWorks.zh.find((w) => w.id === id) ?? work
  const description = clip(work.description, lang === 'en' ? 160 : 120)
  const image = zh.cover ?? zh.image
  const images = image && !image.endsWith('.svg') ? [image] : ['/og-kansei.jpg']
  const url = langPath(zh.href, lang)
  return {
    title: work.title,
    description,
    alternates: langAlternates(zh.href, lang),
    openGraph: { title: work.title, description, images, type: 'article', url, locale: ogLocale[lang] },
    twitter: { card: 'summary_large_image', title: work.title, description, images },
  }
}

export type PageCopy = Record<SiteLang, { title: string; description: string }>

export function pageMetadata(path: string, copy: PageCopy): Metadata {
  const lang = getRequestLang()
  const { title, description } = copy[lang]
  return {
    title,
    description,
    alternates: langAlternates(path, lang),
    openGraph: { title, description, images: ['/og-kansei.jpg'], type: 'website', url: langPath(path, lang), locale: ogLocale[lang] },
    twitter: { card: 'summary_large_image', title, description, images: ['/og-kansei.jpg'] },
  }
}
