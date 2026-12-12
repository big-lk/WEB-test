'use client'

import Link from 'next/link'
import { useEffect, useRef, useState } from 'react'
import { useLanguage } from './language-context'
import KanseiSignature from './kansei-signature'
import type { BlogLang, BlogPost } from '../lib/blog'
import { blogCopy, blogTopics, contactEmail, defaultSignature, formatDate, giscusConfig } from '../lib/blog-shared'

export type RelatedWork = { href: string; titles: Record<BlogLang, string> }
type Neighbor = { slug: string; versions: BlogPost['versions']; original: BlogLang } | null

const giscusReady = () => !!(giscusConfig.repo && giscusConfig.repoId && giscusConfig.category && giscusConfig.categoryId)

/** 讨论区：点击后才加载 Giscus（不在打开页面时连接 GitHub）；没配置时只显示邮件 */
function Discussion({ slug, lang }: { slug: string; lang: BlogLang }) {
  const t = blogCopy[lang]
  const [open, setOpen] = useState(false)
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open || !box.current) return
    const dark = document.documentElement.classList.contains('dark')
    const s = document.createElement('script')
    s.src = 'https://giscus.app/client.js'
    s.async = true
    s.crossOrigin = 'anonymous'
    const attrs: Record<string, string> = {
      'data-repo': giscusConfig.repo,
      'data-repo-id': giscusConfig.repoId,
      'data-category': giscusConfig.category,
      'data-category-id': giscusConfig.categoryId,
      'data-mapping': 'specific',
      'data-term': `blog/${slug}`,
      'data-strict': '1',
      'data-reactions-enabled': '1',
      'data-emit-metadata': '0',
      'data-input-position': 'top',
      'data-theme': dark ? 'dark_dimmed' : 'light',
      'data-lang': lang === 'zh' ? 'zh-CN' : lang,
      'data-loading': 'lazy',
    }
    Object.entries(attrs).forEach(([k, v]) => s.setAttribute(k, v))
    box.current.innerHTML = ''
    box.current.appendChild(s)
  }, [open, slug, lang])

  return (
    <section id="discussion" className="mt-20 max-w-[680px] border-t border-black/[0.1] pt-10 dark:border-white/10">
      <h2 className="text-[22px] font-semibold">{t.discussTitle}</h2>
      <p className="mt-3 text-[15px] leading-[1.8] text-[#3B3E46] dark:text-neutral-300">{t.discussIntro}</p>
      {giscusReady() ? (
        open ? (
          <div ref={box} className="mt-6 min-h-[200px]" />
        ) : (
          <div className="mt-6">
            <button type="button" onClick={() => setOpen(true)} className="rounded-[12px] border border-black/[0.14] px-4 py-2.5 text-[13px] font-semibold text-[#14161B] transition hover:border-[#14161B] dark:border-white/20 dark:text-white dark:hover:border-white">
              {t.discussLoad}
            </button>
            <p className="mt-3 text-[12.5px] leading-6 text-[#656870] dark:text-[#9A9CA3]">{t.discussNote}</p>
          </div>
        )
      ) : null}
      <p className="mt-5 text-[14px] text-[#656870] dark:text-[#9A9CA3]">
        {t.discussFallback}
        <a href={`mailto:${contactEmail}?subject=${encodeURIComponent('Re: ' + slug)}`} className="text-[#14161B] dark:text-white">{contactEmail}</a>
      </p>
    </section>
  )
}

export default function BlogArticle({ post, prev, next, related }: { post: BlogPost; prev: Neighbor; next: Neighbor; related: RelatedWork[] }) {
  const { language } = useLanguage()
  const t = blogCopy[language]
  const v = post.versions[language] ?? post.versions[post.original]!
  const shownLang: BlogLang = post.versions[language] ? language : post.original
  const fallback = shownLang !== language
  const topic = post.topic ? blogTopics[post.topic] : null
  const writing = post.status === 'writing'
  const titleOf = (n: NonNullable<Neighbor>) => (n.versions[language] ?? n.versions[n.original]!).title

  return (
    <main lang={shownLang === 'zh' ? 'zh-CN' : shownLang} className="mx-auto max-w-6xl px-5 pb-20 pt-10 md:px-8 md:pt-14">
      <Link href="/blog" className="text-sm text-[#656870] dark:text-[#9A9CA3] no-underline hover:text-[#14161B] dark:hover:text-white">← {t.back}</Link>

      <header className="mt-10 grid items-end gap-8 md:grid-cols-[minmax(0,1fr)_180px]">
        <div>
          <p className="flex flex-wrap gap-x-3 font-mono text-[11px] font-medium uppercase tracking-[0.2em] text-[#886100] dark:text-[#EEAF1C]">
            {topic ? <span>{topic[language]}</span> : null}
            <span className="text-[#656870] dark:text-[#A4A6AD]">{writing ? t.writingBadge : post.kind === 'note' ? t.note : t.essay}</span>
          </p>
          <h1 className={`mt-4 max-w-[820px] font-semibold leading-[1.2] tracking-[-0.02em] ${post.kind === 'note' ? 'text-3xl md:text-[38px]' : 'text-4xl md:text-[48px]'}`}>{v.title}</h1>
          <p className="mt-5 flex flex-wrap gap-x-3 font-mono text-[12px] tabular-nums text-[#656870] dark:text-[#9A9CA3]">
            <time dateTime={post.date}>{formatDate(post.date, language)}</time>
            {!writing ? <><span aria-hidden="true">·</span><span>{t.minutes(v.minutes)}</span></> : null}
            {post.updated ? <><span aria-hidden="true">·</span><span>{t.updated} {formatDate(post.updated, language)}</span></> : null}
          </p>
        </div>
        <KanseiSignature v={topic?.signature ?? defaultSignature} count={1400} className="hidden aspect-square w-full md:block" />
      </header>

      <div className="mt-10 max-w-[680px]">
        {v.point ? (
          <div className="glass rounded-[18px] px-6 py-5">
            <p className="font-mono text-[10.5px] uppercase tracking-[0.2em] text-[#886100] dark:text-[#EEAF1C]">{t.pointLabel}</p>
            <p className="mt-2 text-[19px] font-semibold leading-[1.65] text-[#14161B] dark:text-white">{v.point}</p>
          </div>
        ) : null}
        {fallback ? <p className="mt-5 text-[13px] text-[#656870] dark:text-[#9A9CA3]">{t.onlyIn(t.langName[shownLang])}</p> : null}
      </div>

      {writing || !v.html ? (
        <p className="mt-10 max-w-[680px] rounded-[16px] border border-dashed border-black/[0.16] p-6 text-[15px] leading-[1.85] text-[#5A5D65] dark:border-white/20 dark:text-neutral-400">{t.writingBody}</p>
      ) : (
        <div className="blog-prose mt-10" dangerouslySetInnerHTML={{ __html: v.html }} />
      )}

      {related.length ? (
        <div className="mt-14 max-w-[680px]">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#656870] dark:text-[#A4A6AD]">{t.relatedWorks}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {related.map((w) => (
              <Link key={w.href} href={w.href} className="rounded-[10px] border border-[#EEAF1C]/40 bg-[#F6ECD2]/55 px-3 py-1.5 text-[13px] text-[#3A3D45] no-underline transition hover:border-[#A87A07] dark:border-white/10 dark:bg-white/[0.05] dark:text-neutral-300">
                {w.titles[language]} →
              </Link>
            ))}
          </div>
        </div>
      ) : null}

      {!writing ? <Discussion slug={post.slug} lang={language} /> : null}

      {prev || next ? (
        <nav className="mt-16 grid max-w-[680px] gap-4 border-t border-black/[0.1] pt-8 text-[14px] dark:border-white/10 sm:grid-cols-2">
          {prev ? (
            <Link href={`/blog/${prev.slug}`} className="no-underline">
              <span className="block font-mono text-[11px] uppercase tracking-[0.16em] text-[#656870] dark:text-[#A4A6AD]">← {t.prev}</span>
              <span className="mt-1.5 block font-semibold leading-snug text-[#14161B] dark:text-white">{titleOf(prev)}</span>
            </Link>
          ) : <span />}
          {next ? (
            <Link href={`/blog/${next.slug}`} className="no-underline sm:text-right">
              <span className="block font-mono text-[11px] uppercase tracking-[0.16em] text-[#656870] dark:text-[#A4A6AD]">{t.next} →</span>
              <span className="mt-1.5 block font-semibold leading-snug text-[#14161B] dark:text-white">{titleOf(next)}</span>
            </Link>
          ) : null}
        </nav>
      ) : null}
    </main>
  )
}
