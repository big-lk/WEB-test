'use client'

import Link from 'next/link'
import { useLanguage } from '../../components/language-context'
import { getOrderedPortfolioWorks, workGroups } from '../../lib/portfolio-data'

/** 中文标题在第一个全角冒号处优先断行（日文交给 CSS 的 word-break: auto-phrase） */
function phraseTitle(title: string) {
  const i = title.indexOf('：')
  if (i < 0) return title
  return <><span className="inline-block">{title.slice(0, i + 1)}</span><span className="inline-block">{title.slice(i + 1)}</span></>
}

const copy = {
  en: {
    eyebrow: 'Portfolio',
    title: 'Selected Works',
    intro: 'Twelve projects, ordered by relevance to product-experience roles: main cases in product experience and AI first, then explorations and early industrial design, then collaboration, internship and coursework. Each one states how far it has gone. Some screenshots show the Chinese-language interface.',
    groups: [['Main cases', 'Product experience and AI: from defining the need to a prototype people can try.'], ['Explorations and early concepts', 'MR photography, driving HMI, a smart toothbrush, and an early appliance system.'], ['University–city collaboration, internship and coursework', 'Vehicle advertising, B2B communication, brand and identity.']],
    timelineLink: 'View everything by date',
    detailLabels: { role: 'My contribution', method: 'Methods', next: 'Current stage' },
    processTitle: 'Process',
    valueTitle: 'Value',
    researchTitle: 'Research evidence',
    researchNote: 'Sample and data relationship',
    decisionsTitle: 'How evidence changed the product',
    limitsTitle: 'Research boundary',
    deliveryTitle: 'What is real now',
    viewCase: 'Open full case study',
  },
  ja: {
    eyebrow: 'ポートフォリオ',
    title: '作品',
    intro: '12作品を志望職種との関連順に並べています。プロダクト体験と AI の主な事例、探索的なコンセプトと初期の工業デザイン、地域連携・インターン・授業課題の順です。各作品でどこまで進んだかを明記しています。一部の画像は中国語版の画面です。',
    groups: [['主な事例', 'プロダクト体験と AI：ニーズの判断から体験できる試作まで。'], ['探索と初期コンセプト', 'MR 撮影、運転 HMI、スマート歯ブラシ、初期の家電システム。'], ['地域連携・企業インターン・授業課題', '車体広告、BtoB のコミュニケーション、ブランドと VI。']],
    timelineLink: '時系列で見る',
    detailLabels: { role: '担当', method: '方法', next: '現在の段階' },
    processTitle: 'プロセス',
    valueTitle: '価値',
    researchTitle: '調査エビデンス',
    researchNote: 'サンプルとデータの関係',
    decisionsTitle: '調査から変えた設計',
    limitsTitle: '調査の限界',
    deliveryTitle: '現在の実装範囲',
    viewCase: '詳しいケーススタディを見る',
  },
  zh: {
    eyebrow: '作品集',
    title: '作品',
    intro: '十二个项目按求职方向排序：先是产品体验与 AI 的主案例，再是探索性概念和早期工业设计，最后是校地合作、实习与课程。每个项目都写明做到了哪一步。',
    groups: [['主案例', '产品体验与 AI：从需求判断到可体验的原型。'], ['探索与早期概念', 'MR 摄影、驾驶 HMI、智能牙刷，以及早期的家电系统。'], ['校地合作、企业实习与课程', '车身广告、B 端沟通、品牌与 VI。']],
    timelineLink: '按时间看全部作品',
    detailLabels: { role: '我的角色', method: '方法', next: '当前阶段' },
    processTitle: '我怎么推进',
    valueTitle: '核心发现',
    researchTitle: '先听人怎么想',
    researchNote: '这些数据能说明什么',
    decisionsTitle: '所以设计改了哪里',
    limitsTitle: '验证边界',
    deliveryTitle: '已经能被使用的部分',
    viewCase: '看完整案例',
  },
}

export default function WorksPage() {
  const { language } = useLanguage()
  const t = copy[language]
  const works = getOrderedPortfolioWorks(language)

  return (
    <main className="mx-auto max-w-6xl px-5 py-14 md:px-8 md:py-18">
      <p className="text-xs font-semibold uppercase tracking-[0.22em] font-mono text-[#886100] dark:text-[#EEAF1C]">{t.eyebrow}</p>
      <h1 className="mt-4 text-4xl font-semibold tracking-[-0.015em] md:text-6xl">{t.title}</h1>
      <p className="mt-5 max-w-3xl text-lg leading-8 text-neutral-600 dark:text-neutral-300">{t.intro}</p>
      <Link href="/timeline" className="mt-5 inline-block text-sm font-medium text-[#886100] no-underline hover:text-neutral-950 dark:text-[#EEAF1C] dark:hover:text-white">{t.timelineLink} →</Link>

      {workGroups.map((group, groupIndex) => {
        const groupWorks = works.filter((work) => (group.ids as readonly string[]).includes(work.id))
        return (
        <section key={group.key} className="mt-14">
          <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1 border-b border-black/[0.08] pb-3">
            <h2 className="text-2xl font-semibold tracking-[-0.015em]">{t.groups[groupIndex][0]}</h2>
            <p className="text-sm text-neutral-600 dark:text-neutral-400">{t.groups[groupIndex][1]}</p>
          </div>

      <div className="mt-8 grid gap-6 md:grid-cols-2">
        {groupWorks.map((work, wi) => {
          const wide = wi === 0 && groupWorks.length % 2 === 1
          return (
          <div key={work.id} className={`flex ${wide ? 'md:col-span-2' : ''}`}>
            <article id={work.id} className="scroll-mt-24 flex w-full flex-col overflow-hidden rounded-2xl border border-[#EEAF1C]/32 bg-white/60 backdrop-blur-xl dark:border-white/10 dark:bg-neutral-900">
            <div className={`flex flex-1 flex-col ${wide ? 'md:flex-row' : ''}`}>
              {'image' in work && work.image ? (
                <Link href={work.href} className={`block overflow-hidden border-b border-black/[0.08] bg-[#F3F0EA] dark:border-white/10 dark:bg-[#0F1013] ${wide ? 'md:w-1/2 md:shrink-0 md:self-center md:border-b-0' : ''}`}>
                  <img src={work.cover ?? work.image} alt={work.title} loading="lazy" decoding="async" className="aspect-[16/10] w-full object-cover transition duration-500 hover:scale-[1.02]" />
                </Link>
              ) : (
                <div className="grid min-h-[320px] place-items-center bg-[#F6ECD2] px-8 text-center dark:bg-[#0F1013]">
                  <div>
                    <div className="mx-auto mb-5 grid size-20 place-items-center rounded-full border border-[#EEAF1C]/55 bg-white/60 backdrop-blur-xl text-4xl font-semibold text-[#886100] dark:text-black">
                      +
                    </div>
                    <p className={`text-sm font-semibold tracking-[0.16em] font-mono text-[#886100] dark:text-[#EEAF1C] ${/[\u3040-\u9fff\uff00-\uffef]/.test(work.status) ? '' : 'uppercase'}`}>{work.status}</p>
                  </div>
                </div>
              )}
              <div className="flex flex-1 flex-col p-6 md:p-7">
                <div className={`mb-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs tracking-[0.14em] font-mono text-neutral-600 dark:text-neutral-400 ${/[\u3040-\u9fff\uff00-\uffef]/.test(work.category) ? '' : 'uppercase'}`}>
                  <span className="rounded-full border border-[#EEAF1C]/45 px-2 py-0.5 text-[#886100] dark:text-[#EEAF1C]">{work.year}</span>
                  <span>{work.category}</span>
                </div>
                <h3 className="text-2xl font-semibold leading-snug tracking-[-0.015em]">{language === 'zh' ? phraseTitle(work.title) : work.title}</h3>
                <p className="mt-2 text-sm font-medium text-[#886100] dark:text-[#EEAF1C]">{work.status}</p>
                <p className="mt-3 leading-7 text-neutral-600 dark:text-neutral-300">{work.description}</p>
                <dl className="mb-auto mt-6 grid gap-4 text-sm">
                  <div className="grid gap-1 border-t border-black/[0.08] pt-4 dark:border-white/10"><dt className="font-semibold text-neutral-950 dark:text-white">{t.detailLabels.role}</dt><dd className="text-neutral-600 dark:text-neutral-400">{work.role}</dd></div>
                  <div className="grid gap-1 border-t border-black/[0.08] pt-4 dark:border-white/10"><dt className="font-semibold text-neutral-950 dark:text-white">{t.detailLabels.next}</dt><dd className="text-neutral-600 dark:text-neutral-400">{work.next}</dd></div>
                </dl>
                {work.href.startsWith('/works/') ? (
                  <Link href={work.href} className="mt-6 self-start inline-flex rounded-2xl bg-[#EEAF1C] px-5 py-3 text-sm font-semibold text-black no-underline transition hover:bg-[#D99A12]">
                    {t.viewCase} <span aria-hidden="true" className="ml-2">→</span>
                  </Link>
                ) : null}
              </div>
            </div>

            {!work.href.startsWith('/works/') && work.detailImage ? (
              <div className="border-t border-black/[0.08] bg-transparent p-4 dark:border-white/10 dark:bg-[#0F1013]">
                <img src={work.detailImage} alt={`${work.title} presentation board`} className="w-full rounded-2xl border border-black/[0.08] bg-white/60 backdrop-blur-xl object-cover dark:border-white/10" />
              </div>
            ) : null}

            {!work.href.startsWith('/works/') && work.research ? (
              <section className="border-t border-black/[0.08] bg-[#14161B] px-6 py-8 text-white md:px-8 md:py-10">
                <div className="grid gap-5 md:grid-cols-[0.72fr_1.28fr] md:items-end">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-[0.2em] font-mono text-[#EEAF1C]">{t.researchTitle}</p>
                    <h3 className="mt-3 text-2xl font-semibold">{t.researchNote}</h3>
                  </div>
                  <p className="max-w-3xl text-sm leading-7 text-neutral-300">{work.research.sample}</p>
                </div>

                <div className="mt-8 grid gap-px overflow-hidden rounded-2xl border border-white/[0.12] bg-white/[0.12] sm:grid-cols-2 lg:grid-cols-4">
                  {work.research.metrics.map(([value, label, detail]) => (
                    <div key={label} className="bg-[#14161B] p-5">
                      <p className="text-3xl font-semibold text-[#EEAF1C]">{value}</p>
                      <p className="mt-3 text-sm font-semibold leading-6 text-white">{label}</p>
                      <p className="mt-2 text-xs leading-5 text-neutral-400">{detail}</p>
                    </div>
                  ))}
                </div>

                <div className="mt-10">
                  <h3 className="text-xl font-semibold">{t.decisionsTitle}</h3>
                  <div className="mt-5 grid gap-4 md:grid-cols-3">
                    {work.research.decisions.map(([title, description], index) => (
                      <div key={title} className="rounded-2xl border border-black/[0.08] bg-white/[0.04] p-5">
                        <p className="text-xs font-semibold text-[#EEAF1C]">0{index + 1}</p>
                        <h4 className="mt-3 font-semibold">{title}</h4>
                        <p className="mt-3 text-sm leading-7 text-neutral-300">{description}</p>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="mt-6 grid gap-3 rounded-2xl border border-white/[0.12] bg-white/[0.04] p-5 md:grid-cols-[9rem_1fr]">
                  <p className="text-sm font-semibold text-[#EEAF1C]">{t.limitsTitle}</p>
                  <p className="text-sm leading-7 text-neutral-300">{work.research.limitation}</p>
                </div>
              </section>
            ) : null}

            {!work.href.startsWith('/works/') && work.delivery ? (
              <section className="border-t border-black/[0.08] bg-transparent px-6 py-8 md:px-8 md:py-10 dark:bg-[#0F1013]">
                <div className="grid gap-8 md:grid-cols-[0.36fr_1fr]">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-[0.2em] font-mono text-[#886100] dark:text-[#EEAF1C]">MVP 0.2.0</p>
                    <h3 className="mt-3 text-2xl font-semibold">{t.deliveryTitle}</h3>
                  </div>
                  <div className="grid gap-0">
                    {work.delivery.map(([title, description], index) => (
                      <div key={title} className="grid gap-3 border-t border-black/[0.08] py-5 first:pt-4 md:grid-cols-[4rem_10rem_1fr]">
                        <span className="text-sm font-semibold text-[#886100] dark:text-[#EEAF1C]">0{index + 1}</span>
                        <h4 className="font-semibold">{title}</h4>
                        <p className="text-sm leading-7 text-neutral-600 dark:text-neutral-300">{description}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </section>
            ) : null}

            {!work.href.startsWith('/works/') ? (
            <div className="grid gap-8 border-t border-black/[0.08] p-6 md:grid-cols-[1fr_1fr] md:p-8 dark:border-white/10">
              <div>
                <h3 className="text-xl font-semibold">{t.processTitle}</h3>
                <div className="mt-5 grid gap-4">
                  {work.process.map(([title, description], index) => (
                    <div key={title} className="grid gap-2 border-t border-black/[0.08] pt-4">
                      <span className="text-sm font-semibold text-[#886100] dark:text-[#EEAF1C]">0{index + 1} · {title}</span>
                      <p className="leading-7 text-neutral-600 dark:text-neutral-300">{description}</p>
                    </div>
                  ))}
                </div>
              </div>
              <div>
                <h3 className="text-xl font-semibold">{t.valueTitle}</h3>
                <ul className="mt-5 grid gap-3">
                  {work.outcomes.map((outcome) => (
                    <li key={outcome} className="rounded-2xl border border-black/[0.08] bg-[#F6ECD2]/55 px-4 py-3 leading-7 text-neutral-700 dark:border-white/10 dark:bg-[#0F1013] dark:text-neutral-300">{outcome}</li>
                  ))}
                </ul>
              </div>
            </div>
            ) : null}
            </article>
          </div>
          )
        })}
      </div>
        </section>
        )
      })}
    </main>
  )
}
