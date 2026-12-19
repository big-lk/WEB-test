import type { Metadata } from 'next'
import BlogIndex from '../../components/blog-index'
import { getAllPosts } from '../../lib/blog'
import { getRequestLang, langAlternates, langPath, ogLocale } from '../../lib/request-lang'

const copy = {
  zh: { title: '博客', description: '孔维鹏关于 AI 与设计、感性工学、交互与产品的见解与讨论。' },
  ja: { title: 'ブログ', description: 'AIとデザイン、感性工学、インタラクション、プロダクトづくりに関する孔維鵬の考察とメモ。' },
  en: { title: 'Blog', description: 'Kong Weipeng’s notes and essays on AI and design, Kansei engineering, interaction, and product craft.' },
}

export function generateMetadata(): Metadata {
  const lang = getRequestLang()
  const { title, description } = copy[lang]
  return {
    title,
    description,
    alternates: { ...langAlternates('/blog', lang), types: { 'application/rss+xml': '/blog/feed.xml' } },
    openGraph: { title, description, type: 'website', url: langPath('/blog', lang), locale: ogLocale[lang], images: ['/og-kansei.jpg'] },
  }
}

export default function BlogPage() {
  return <BlogIndex posts={getAllPosts()} />
}
