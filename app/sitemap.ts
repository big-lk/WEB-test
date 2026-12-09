import type { MetadataRoute } from 'next'
import { portfolioWorks } from '../lib/portfolio-data'
import { getAllPosts } from '../lib/blog'

const BASE = 'https://www.lkdesigner.top'

export default function sitemap(): MetadataRoute.Sitemap {
  const pages = ['/', '/works', '/research', '/resume', '/timeline', '/blog']
  const works = portfolioWorks.zh.map((w) => w.href).filter((href) => href.startsWith('/works/'))
  const posts = getAllPosts().filter((p) => p.status === 'published').map((p) => `/blog/${p.slug}`)
  return [...pages, ...works, ...posts].map((path) => ({ url: `${BASE}${path}` }))
}
