import type { MetadataRoute } from 'next'
import { portfolioWorks } from '../lib/portfolio-data'
import { getAllPosts } from '../lib/blog'

const BASE = 'https://www.lkdesigner.top'

export default function sitemap(): MetadataRoute.Sitemap {
  const pages = ['/', '/works', '/research', '/resume', '/timeline', '/blog']
  const works = portfolioWorks.zh.map((w) => w.href).filter((href) => href.startsWith('/works/'))
  const posts = getAllPosts().filter((p) => p.status === 'published').map((p) => `/blog/${p.slug}`)
  // 每个页面列出中、日、英三个地址，并互相标注 hreflang
  const at = (path: string, lang: 'zh' | 'ja' | 'en') => `${BASE}${path}${lang === 'zh' ? '' : `?lang=${lang}`}`
  return [...pages, ...works, ...posts].flatMap((path) => {
    const languages = { 'zh-CN': at(path, 'zh'), ja: at(path, 'ja'), en: at(path, 'en') }
    return (['zh', 'ja', 'en'] as const).map((lang) => ({ url: at(path, lang), alternates: { languages } }))
  })
}
