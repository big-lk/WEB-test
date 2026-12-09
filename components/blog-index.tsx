'use client'

import Link from 'next/link'
import { useState } from 'react'
import { useLanguage } from './language-context'
import KanseiSignature from './kansei-signature'
import type { BlogPost, BlogTopic } from '../lib/blog'
import { blogCopy, blogTopics, defaultSignature, formatDate } from '../lib/blog-shared'

const pick = (post: BlogPost, lang: 'zh' | 'ja' | 'en') => post.versions[lang] ?? post.versions[post.original]!

function TopicLabel({ topic, lang }: { topic?: BlogTopic; lang: 'zh' | 'ja' | 'en' }) {
  if (!topic) return null
  return <span>{blogTopics[topic][lang]}</span>
}

export default function BlogIndex({ posts }: { posts: BlogPost[] }) {
  const { language } = useLanguage()
  const t = blogCopy[language]
  const [topic, setTopic] = useState<BlogTopic | 'all'>('all')

  const published = posts.filter((p) => p.status === 'published')
  const writing = posts.filter((p) => p.status === 'writing')
  const shown = published.filter((p) => topic === 'all' || p.topic === topic)
  const shownWriting = writing.filter((p) => topic === 'all' || p.topic === topic)
  const usedTopics = (Object.keys(blogTopics) as BlogTopic[]).filter((k) => posts.some((p) => p.topic === k))
  const signature = topic === 'all' ? defaultSignature : blogTopics[topic].signature

  const chip = (on: boolean) =>
    `rounded-full px-3.5 py-1.5 text-[13px] transition ${on ? 'bg-[#14161B] text-white dark:bg-white dark:text-[#14161B]' : 'text-[#3A3D45] ring-1 ring-black/[0.1] hover:ring-black/30 dark:text-neutral-300 dark:ring-white/15 dark:hover:ring-white/40'}`

  return (
    <main className="mx-auto max-w-6xl px-5 pb-20 pt-12 md:px-8 md:pt-16">
      <header className="grid items-center gap-8 md:grid-cols-[minmax(0,1fr)_260px]">
        <div>
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.22em] text-[#886100] dark:text-[#EEAF1C]">{t.eyebrow}</p>
          <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-[1.15] tracking-[-0.02em] md:text-[52px]">{t.title}</h1>
          <p className="mt-6 max-w-[640px] text-[17px] leading-[1.85] text-[#3B3E46] dark:text-neutral-300">{t.intro}</p>
        </div>
        <KanseiSignature v={signature} count={2200} className="hidden aspect-square w-full md:block" />
      </header>

      {usedTopics.length > 1 ? (
        <div className="mt-12 flex flex-wrap gap-2" role="group" aria-label={t.eyebrow}>
          <button type="button" aria-pressed={topic === 'all'} className={chip(topic === 'all')} onClick={() => setTopic('all')}>{t.all}</button>
          {usedTopics.map((k) => (
            <button key={k} type="button" aria-pressed={topic === k} className={chip(topic === k)} onClick={() => setTopic(k)}>{blogTopics[k][language]}</button>
          ))}
        </div>
      ) : null}

      <section className="mt-8 border-t border-black/[0.1] dark:border-white/10">
        {shown.length === 0 && shownWriting.length === 0 ? <p className="py-10 text-[15px] text-[#656870] dark:text-[#74777F]">{t.empty}</p> : null}
        {shown.map((post) => {
          const v = pick(post, language)
          const meta = (
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[11.5px] tracking-[0.06em] text-[#656870] dark:text-[#74777F]">
              <time dateTime={post.date} className="md:hidden">{formatDate(post.date, language)}</time>
              {post.topic ? <><TopicLabel topic={post.topic} lang={language} /><span aria-hidden="true">·</span></> : null}
              <span>{post.kind === 'note' ? t.note : t.minutes(v.minutes)}</span>
              {!post.versions[language] ? <span className="rounded border border-black/[0.12] px-1.5 dark:border-white/15">{t.langName[post.original]}</span> : null}
            </div>
          )
          return (
            <article key={post.slug} className="grid gap-x-10 border-b border-black/[0.08] py-9 dark:border-white/10 md:grid-cols-[140px_minmax(0,1fr)]">
              <time dateTime={post.date} className="hidden pt-1 font-mono text-[12.5px] tabular-nums text-[#656870] dark:text-[#74777F] md:block">{formatDate(post.date, language)}</time>
              {post.kind === 'note' ? (
                <div className="min-w-0">
                  {meta}
                  <Link href={`/blog/${post.slug}`} className="mt-3 block text-[19px] font-semibold leading-snug text-[#14161B] no-underline hover:text-[#A87A07] dark:text-white dark:hover:text-[#EEAF1C]">{v.title}</Link>
                  <div className="blog-prose blog-prose-note mt-3" dangerouslySetInnerHTML={{ __html: v.html }} />
                </div>
              ) : (
                <div className="min-w-0">
                  {meta}
                  <h2 className="mt-3 text-[26px] font-semibold leading-[1.3] tracking-[-0.015em]">
                    <Link href={`/blog/${post.slug}`} className="text-[#14161B] no-underline hover:text-[#A87A07] dark:text-white dark:hover:text-[#EEAF1C]">{v.title}</Link>
                  </h2>
                  {v.point ? <p className="mt-3 max-w-[680px] text-[16px] leading-[1.85] text-[#3B3E46] dark:text-neutral-300">{v.point}</p> : null}
                </div>
              )}
            </article>
          )
        })}
      </section>

      {shownWriting.length ? (
        <section className="mt-16">
          <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <h2 className="text-[20px] font-semibold">{t.writingTitle}</h2>
            <p className="text-[14px] text-[#656870] dark:text-[#74777F]">{t.writingIntro}</p>
          </div>
          <ul className="mt-5 grid gap-3 md:grid-cols-2">
            {shownWriting.map((post) => {
              const v = pick(post, language)
              return (
                <li key={post.slug}>
                  <Link href={`/blog/${post.slug}`} className="block h-full rounded-[16px] border border-dashed border-black/[0.16] p-5 no-underline transition hover:border-[#A87A07] dark:border-white/20 dark:hover:border-[#EEAF1C]">
                    <div className="flex items-center gap-3 font-mono text-[11px] tracking-[0.08em] text-[#656870] dark:text-[#74777F]">
                      <span className="rounded-full bg-[#F6ECD2] px-2 py-0.5 text-[#886100] dark:bg-[#EEAF1C]/15 dark:text-[#EEAF1C]">{t.writingBadge}</span>
                      <TopicLabel topic={post.topic} lang={language} />
                    </div>
                    <p className="mt-3 text-[17px] font-semibold leading-snug text-[#14161B] dark:text-white">{v.title}</p>
                    {v.point ? <p className="mt-2 text-[14px] leading-[1.8] text-[#5A5D65] dark:text-neutral-400">{v.point}</p> : null}
                  </Link>
                </li>
              )
            })}
          </ul>
        </section>
      ) : null}

      <a href="/blog/feed.xml" className="mt-14 inline-block font-mono text-[12px] tracking-[0.1em] text-[#656870] dark:text-[#74777F] no-underline hover:text-[#14161B] dark:hover:text-white">{t.rss} ↗</a>
    </main>
  )
}
