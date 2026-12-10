'use client'

import Link from 'next/link'
import { useEffect, useRef, useState } from 'react'
import { useLanguage } from '../../../components/language-context'
import { OtherWorks, ReadGuide } from '../../../components/long-read'
import { tramCopy, tramCover } from '../../../lib/tram-case'

import { tramDecisions } from '../../../lib/tram-decisions'
import { tramMarket } from '../../../lib/case-markets'
import { MarketBlock } from '../../../components/market-table'

// Same ids as the exhibit's scene-data.js (No07 was not included in the web set).
const caseIds = Array.from({ length: 50 }, (_, i) => `No${String(i + 1).padStart(2, '0')}`).filter((id) => id !== 'No07')
const previewCount = 8

const endCopy = {
  zh: { title: '现状与下一步', next: '下一步按上面的两套调查推进：先请企业负责人对照自家的单车和双车提案，回答哪种更能传达想要的印象、是否考虑投放；再在校内做模拟路人调查，比较单车和双车在注意、记忆和拍照意愿上的差别。两项都还在计划阶段，结果出来后会补到这一页。', other: '查看其他作品' },
  ja: { title: '現状と次の段階', next: '次は上の二つの調査を進める。まず企業の担当者に自社の一両案と二両案を見比べてもらい、伝えたい印象に合うか、出稿を考えるかを尋ねる。続いて学内の模擬調査で、一両と二両で注目・記憶・撮影意向に差が出るかを比べる。どちらもまだ計画段階で、結果が出たらこのページに加える。', other: '他の作品を見る' },
  en: { title: 'Where it stands and what comes next', next: 'Next come the two studies above. Company representatives compare the single-car and paired proposals for their own business and say which conveys the impression they want and whether they would consider buying. Then an on-campus simulated passer-by study compares attention, recall and the wish to take a photo between one car and two. Both are still at the planning stage; results will be added here.', other: 'View other works' },
}

export default function TramCasePage() {
  const { language } = useLanguage()
  const t = tramCopy[language]
  const decisions = tramDecisions[language]
  const end = endCopy[language]
  const frameRef = useRef<HTMLIFrameElement>(null)
  const [currentId, setCurrentId] = useState<string | null>(null)
  const [expanded, setExpanded] = useState(false)
  useEffect(() => {
    const onMessage = (e: MessageEvent) => {
      if (e.origin !== window.location.origin || e.source !== frameRef.current?.contentWindow) return
      if (e.data?.type === 'tram:case') setCurrentId(e.data.id)
    }
    window.addEventListener('message', onMessage)
    return () => window.removeEventListener('message', onMessage)
  }, [])
  const showCase = (id: string) => {
    frameRef.current?.contentWindow?.postMessage({ type: 'tram:show', id }, window.location.origin)
    setCurrentId(id)
    frameRef.current?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'center' })
  }
  const shown = expanded ? caseIds : caseIds.slice(0, previewCount)
  return (
    <div className="overflow-x-clip">
    <main className="mx-auto max-w-6xl px-5 py-12 md:px-8 md:py-20">
      <Link href="/works" className="text-sm text-[#656870] dark:text-[#9A9CA3] no-underline hover:text-[#14161B] dark:hover:text-white">← {t.back}</Link>
      <header className="my-8 max-w-4xl">
        <p className="font-mono text-sm text-[#886100] dark:text-[#EEAF1C]">{t.category} · 2025–2026</p>
        <h1 className={`mt-3 text-4xl font-semibold tracking-tight md:text-6xl ${language === 'ja' ? '[word-break:keep-all]' : ''}`}>{t.title}</h1>
        <ReadGuide className="mt-4" lang={language} scope="main" links={[['design-highlights', decisions.highlights], ['market', tramMarket[language].title], ['company-survey', decisions.surveyTitle]]} />
      </header>
      {/* Full-bleed stage: the street scene spans the whole window (up to its 2048px source width). */}
      <figure className="relative left-1/2 w-screen -translate-x-1/2">
        <div className="mx-auto max-w-[2048px] bg-[#111718]">
          <iframe ref={frameRef} title={t.title} src={`/exhibits/sapporo-tram/index.html?lang=${language}`} className="block aspect-[2048/760] w-full border-0 bg-[#111718] sm:aspect-[2048/645]" />
        </div>
        <figcaption className="mx-auto mt-3 max-w-6xl px-5 text-sm leading-6 text-neutral-600 dark:text-neutral-300 md:px-8">{t.caption}</figcaption>
      </figure>
      <section className="mt-12 max-w-4xl">
        <h2 className="text-xl font-semibold">{t.problemTitle}</h2>
        <p className="mt-2 max-w-3xl leading-8">{t.intro}</p>
        <p className="mt-5 max-w-3xl border-l-2 border-[#b58319] pl-4 text-lg font-medium leading-8">{t.designQuestion}</p>
        <dl className="mt-8 grid max-w-3xl gap-x-6 gap-y-2 text-sm leading-6 text-neutral-600 dark:text-neutral-300 sm:grid-cols-[6rem_1fr]">
          <dt className="font-semibold text-[#805a00] dark:text-[#EEAF1C]">{t.roleLabel}</dt>
          <dd>{t.role}</dd>
          <dt className="font-semibold text-[#805a00] dark:text-[#EEAF1C]">{t.supportLabel}</dt>
          <dd>{t.support}</dd>
          <dt className="font-semibold text-[#805a00] dark:text-[#EEAF1C]">{t.statusLabel}</dt>
          <dd>{t.status}</dd>
        </dl>
      </section>
      <section id="all-proposals" aria-labelledby="overview-title" className="mt-10 scroll-mt-24">
        <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
          <h2 id="overview-title" className="text-xl font-semibold">{t.overviewTitle}</h2>
          <p className="text-sm text-neutral-600 dark:text-neutral-300">{t.overviewNote}</p>
        </div>
        <ul className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
          {shown.map((id) => {
            const n = caseIds.indexOf(id) + 1
            const label = t.overviewItem.replace('{n}', String(n))
            const active = id === currentId
            return (
              <li key={id}>
                <button
                  type="button"
                  onClick={() => showCase(id)}
                  aria-pressed={active}
                  aria-label={label}
                  className={`group block w-full overflow-hidden rounded-lg bg-neutral-900 text-left ring-offset-2 ring-offset-[#F1EFEA] transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#b58319] dark:ring-offset-[#0F1013] ${active ? 'ring-2 ring-[#b58319]' : ''}`}
                >
                  <img src={`/exhibits/sapporo-tram/thumbs/${id.toLowerCase()}.webp`} alt={label} width={800} height={172} loading="lazy" className="block h-auto w-full transition duration-300 group-hover:scale-[1.03]" />
                </button>
                <p className={`mt-1 font-mono text-xs ${active ? 'text-[#886100] dark:text-[#EEAF1C]' : 'text-neutral-600 dark:text-neutral-400'}`}>{String(n).padStart(2, '0')}</p>
              </li>
            )
          })}
        </ul>
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          aria-expanded={expanded}
          className="mt-4 rounded-full border border-current px-4 py-1.5 text-sm text-[#805a00] hover:bg-[#b58319]/10 dark:text-[#EEAF1C]"
        >
          {expanded ? t.overviewLess : t.overviewMore}
        </button>
      </section>
      <section id="design-highlights" aria-labelledby="highlights-title" className="my-12 scroll-mt-24 border-y py-8 md:py-10">
        <h2 id="highlights-title" className="mb-7 text-3xl font-semibold tracking-tight md:text-4xl">{decisions.highlights}</h2>
        <div className="grid gap-8 md:grid-cols-3">
          <div className="md:col-span-2">
            <h3 className="mb-4 border-b border-current pb-2 text-sm font-semibold text-[#805a00] dark:text-[#EEAF1C]">{decisions.street}</h3>
            <ul className="grid gap-5 sm:grid-cols-2">
              {[[decisions.photograph, decisions.photographText], [decisions.compare, decisions.compareText]].map(([title, body]) => (
                <li key={title}>
                  <h4 className="text-xl font-semibold leading-snug">{title}</h4>
                  <p className="mt-2 leading-7">{body}</p>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="mb-4 border-b border-current pb-2 text-sm font-semibold text-[#805a00] dark:text-[#EEAF1C]">{decisions.survey}</h3>
            <h4 className="text-xl font-semibold leading-snug">{decisions.respond}</h4>
            <p className="mt-2 leading-7">{decisions.respondText}</p>
          </div>
        </div>
      </section>
      <section id="design-decisions" className="my-12 max-w-3xl space-y-4 scroll-mt-24">
        <h2 className="text-2xl font-semibold md:text-3xl">{decisions.question}</h2>
        <p className="leading-8">{decisions.origin}</p>
        <p className="leading-8">{decisions.choice}</p>
      </section>
      <section id="market" className="my-12 scroll-mt-24 border-t pt-8">
        <h2 className="mb-5 text-2xl font-semibold md:text-3xl">{tramMarket[language].title}</h2>
        <MarketBlock m={tramMarket[language]} lang={language} />
      </section>
      <section id="paired-photography" className="my-12 scroll-mt-24 border-t pt-8">
        <h2 className="text-2xl font-semibold md:text-3xl">{decisions.pairTitle}</h2>
        <p className="my-4 max-w-3xl leading-8">{decisions.scene}</p>
        <figure>
          <img src="/exhibits/sapporo-tram/paired-photography.webp" alt={decisions.alt} width={1672} height={941} className="h-auto w-full rounded-lg" loading="lazy" />
          <figcaption className="mt-2 text-sm leading-6">{decisions.caption}</figcaption>
        </figure>
        <p className="mt-5 max-w-3xl leading-8">{decisions.reflection}</p>
      </section>
      <section className="my-12 border-t pt-8">
        <h2 className="mb-6 text-2xl font-semibold md:text-3xl">{t.heading}</h2>
        <div className="grid gap-8 md:grid-cols-2">
          {[[t.old,t.oldText,'left'],[t.modern,t.modernText,'right']].map(([heading,body,side]) => (
            <article key={side}>
              <div className="aspect-[679/431] overflow-hidden rounded-lg bg-neutral-900">
                <img src={tramCover} alt="" loading="lazy" className="h-full w-full object-cover" style={{objectPosition:side}} />
              </div>
              <h3 className="mt-4 text-xl font-semibold">{heading}</h3>
              <p className="mt-2 leading-7">{body}</p>
            </article>
          ))}
        </div>
      </section>
      <section id="survey-audience" className="my-12 scroll-mt-24 space-y-4 border-t pt-8">
        <h2 className="text-2xl font-semibold md:text-3xl">{decisions.respondentTitle}</h2>
        <div className="grid gap-6 md:grid-cols-2">
          {[[decisions.viewerTitle, decisions.viewerTest], [decisions.advertiserTitle, decisions.advertiserTest]].map(([title, body]) => (
            <div key={title}>
              <h3 className="mb-2 text-xl font-semibold">{title}</h3>
              <p className="leading-8">{body}</p>
            </div>
          ))}
        </div>
              <figure className="pt-4">
          <img src={`/works/sapporo-tram/survey-sim-${language}.webp`} alt={decisions.simCaption} width={2400} height={1260} className="h-auto w-full rounded-xl" loading="lazy" />
          <figcaption className="mt-2 text-sm leading-6 text-neutral-600 dark:text-neutral-300">{decisions.simCaption}</figcaption>
        </figure>
      </section>
      <section id="company-survey" className="my-12 max-w-3xl space-y-4">
        <h2 className="text-2xl font-semibold md:text-3xl">{decisions.surveyTitle}</h2>
        <p className="leading-8">{decisions.surveyReason}</p>
        <ol className="list-decimal space-y-4 pl-6 marker:font-semibold">
          {[[decisions.pairReviewTitle, decisions.pairReview], [decisions.placementTitle, decisions.placementReview]].map(([title, body]) => (
            <li key={title} className="pl-1">
              <h3 className="text-lg font-semibold">{title}</h3>
              <p className="mt-1 leading-8">{body}</p>
            </li>
          ))}
        </ol>
      </section>
      <section id="status" className="my-12 max-w-3xl space-y-3 border-t pt-8">
        <h2 className="text-2xl font-semibold md:text-3xl">{end.title}</h2>
        <p className="leading-8">{t.status}</p>
        <p className="leading-8 text-neutral-700 dark:text-neutral-300">{end.next}</p>
        <OtherWorks label={end.other} />
      </section>
    </main>
    </div>
  )
}
