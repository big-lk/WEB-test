'use client'

import Link from 'next/link'
import { useLanguage } from '../../../components/language-context'
import { tramCopy, tramCover } from '../../../lib/tram-case'

import { tramDecisions } from '../../../lib/tram-decisions'

export default function TramCasePage() {
  const { language } = useLanguage()
  const t = tramCopy[language]
  const decisions = tramDecisions[language]
  return (
    <main className="mx-auto max-w-6xl px-5 py-12 md:px-8 md:py-20">
      <Link href="/works" className="text-sm text-[#74777F] no-underline hover:text-[#14161B] dark:hover:text-white">← {t.back}</Link>
      <header className="my-8 max-w-4xl">
        <p className="font-mono text-sm text-[#886100] dark:text-[#EEAF1C]">{t.category} · 2026</p>
        <h1 className="mt-3 text-4xl font-semibold tracking-tight md:text-6xl">{t.title}</h1>
        <h2 className="mt-8 text-xl font-semibold">{t.problemTitle}</h2>
        <p className="mt-2 max-w-3xl leading-8">{t.intro}</p>
        <p className="mt-5 max-w-3xl border-l-2 border-[#b58319] pl-4 text-lg font-medium leading-8">{t.designQuestion}</p>
      </header>
      <figure>
        <iframe title={t.title} src={`/exhibits/sapporo-tram/index.html?lang=${language}`} className="block aspect-[2048/645] w-full rounded-xl border-0 bg-neutral-900" />
        <figcaption className="mt-3 text-sm leading-6 text-neutral-600 dark:text-neutral-300">{t.caption}</figcaption>
      </figure>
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
              <div className="aspect-[2/1] overflow-hidden rounded-lg bg-neutral-900">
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
    </main>
  )
}
