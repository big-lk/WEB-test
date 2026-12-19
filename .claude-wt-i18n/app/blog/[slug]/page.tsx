import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import BlogArticle from '../../../components/blog-article'
import { getAllPosts, pickVersion } from '../../../lib/blog'
import { getRequestLang, langAlternates, langPath, ogLocale } from '../../../lib/request-lang'
import { portfolioWorks } from '../../../lib/portfolio-data'

export const dynamicParams = false

export function generateStaticParams() {
  return getAllPosts().map((p) => ({ slug: p.slug }))
}

export function generateMetadata({ params }: { params: { slug: string } }): Metadata {
  const post = getAllPosts().find((p) => p.slug === params.slug)
  if (!post) return {}
  const lang = getRequestLang()
  const v = pickVersion(post, lang)
  return {
    title: v.title,
    description: v.point || undefined,
    alternates: langAlternates(`/blog/${post.slug}`, lang),
    openGraph: { title: v.title, description: v.point || undefined, type: 'article', url: langPath(`/blog/${post.slug}`, lang), locale: ogLocale[lang], images: ['/og-kansei.jpg'] },
    robots: post.status === 'writing' ? { index: false, follow: true } : undefined,
  }
}

export default function BlogPostPage({ params }: { params: { slug: string } }) {
  const posts = getAllPosts()
  const i = posts.findIndex((p) => p.slug === params.slug)
  if (i < 0) notFound()
  // 上一篇 / 下一篇只在已发布的文章之间跳
  const published = posts.filter((p) => p.status === 'published')
  const j = published.findIndex((p) => p.slug === params.slug)
  const slim = (p?: (typeof posts)[number]) => (p ? { slug: p.slug, versions: Object.fromEntries(Object.entries(p.versions).map(([k, v]) => [k, { ...v, html: '' }])), original: p.original } : null)
  const related = posts[i].works.flatMap((id) => {
    const zh = portfolioWorks.zh.find((w) => w.id === id)
    if (!zh) return []
    const title = (lang: 'zh' | 'ja' | 'en') => portfolioWorks[lang].find((w) => w.id === id)?.title ?? zh.title
    return [{ href: zh.href, titles: { zh: title('zh'), ja: title('ja'), en: title('en') } }]
  })
  return <BlogArticle related={related} post={posts[i]} prev={j >= 0 ? slim(published[j + 1]) : null} next={j > 0 ? slim(published[j - 1]) : null} />
}
