'use client'

import type { ReactNode } from 'react'

/* 场景与同类做法：产品岗关心的“用户现在怎么凑合、别人怎么做、空在哪”。
   作品页（ConceptCasePage）和好久没吃长页共用。第一列是做法，ours 那一行是本作，用金色底标出。 */

export type Market = {
  title: string
  /** 主场景：谁、什么时候、现在怎么凑合、卡在哪 */
  scene: string
  /** 不做的场景 */
  notDo?: string
  /** 用户要完成的事 */
  task: string
  columns: string[]
  rows: string[][]
  /** 本作那一行的第一列文字 */
  ours: string
  /** 空在哪、别人为什么没做 */
  gap: string
  /** 对方也做了怎么办，或本作的代价 */
  risk?: string
  sources: [string, string][]
  /** 例：查阅日期 2026-12-07 */
  checked?: string
  /** 问题有多大 / 外部依据：开头到第一个冒号是小标题（第 10 轮） */
  background?: string
  /** 场景图（放在主场景文字上方）。AI 生成的示意图在 note 里注明 */
  sceneImage?: { src: string; alt: string; note?: string }
}

const label = {
  zh: { task: '用户要完成的事', notDo: '不做的场景', gap: '空白在哪', risk: '代价与风险', sources: '来源', colon: '：' },
  ja: { task: 'ユーザーが済ませたいこと', notDo: '扱わない場面', gap: 'どこが空いているか', risk: '代償とリスク', sources: '出典', colon: '：' },
  en: { task: 'The job to be done', notDo: 'Out of scope', gap: 'The gap', risk: 'Cost and risk', sources: 'Sources', colon: ': ' },
} as const

const para = 'max-w-[680px] text-[16px] leading-[1.95] text-[#3B3E46] dark:text-neutral-300'
const strong = 'font-semibold text-[#14161B] dark:text-white'

export function MarketBlock({ m, lang, children }: { m: Market; lang: 'zh' | 'ja' | 'en'; children?: ReactNode }) {
  const l = label[lang]
  const [head, ...rest] = m.columns
  /* 列宽按各列文字总量分配（开方压平差距，每列 12%–34%）：自动列宽会把“代表”列挤得很窄，
     而所有表共用一组固定比例又会让文字最多的那列变成最窄（第 11 轮 V2-02）。 */
  const widths = (() => {
    const n = m.columns.length
    if (n < 3) return [] as string[]
    const len = m.columns.map((c, i) => c.length + m.rows.reduce((s, r) => s + (r[i]?.length ?? 0), 0))
    let w = len.map((x) => Math.sqrt(Math.max(x, 1)))
    for (let k = 0; k < 3; k++) {
      const sum = w.reduce((a, b) => a + b, 0)
      w = w.map((x) => Math.min(34, Math.max(12, (x / sum) * 100)))
    }
    const sum = w.reduce((a, b) => a + b, 0)
    return w.map((x) => `${((x / sum) * 100).toFixed(1)}%`)
  })()
  return (
    <div>
      {m.sceneImage ? (
        <figure className="mb-8">
          <img src={m.sceneImage.src} alt={m.sceneImage.alt} loading="lazy" className="w-full rounded-[14px] object-cover" />
          {m.sceneImage.note ? <figcaption className="mt-2 text-[13px] text-[#656870] dark:text-[#9A9CA3]">{m.sceneImage.note}</figcaption> : null}
        </figure>
      ) : null}
      <p className="max-w-[680px] text-[19px] leading-[1.85] text-[#14161B] dark:text-neutral-100">{m.scene}</p>
      {m.background ? (() => {
        const cut = m.background.search(/：|: /)
        const head = cut > 0 ? m.background.slice(0, cut) : ''
        const body = cut > 0 ? m.background.slice(cut + (m.background[cut] === '：' ? 1 : 2)) : m.background
        return (
          <div className="mt-6 max-w-[680px] rounded-[12px] border-l-2 border-[#EEAF1C] bg-white/55 px-5 py-4 text-[14px] leading-[1.75] text-[#3B3E46] md:text-[15px] md:leading-[1.9] dark:bg-white/[0.04] dark:text-neutral-300">
            {head ? <b className={`mb-1 block text-[13px] tracking-[0.04em] ${strong}`}>{head}</b> : null}
            {body}
          </div>
        )
      })() : null}
      {m.notDo ? <p className={`mt-4 ${para}`}><b className={strong}>{l.notDo}{l.colon}</b>{m.notDo}</p> : null}
      {children}
      <p className={`mt-8 ${para}`}><b className={strong}>{l.task}{l.colon}</b>{m.task}</p>

      {/* 手机：每种做法一张卡 */}
      <div className="mt-6 grid gap-3 md:hidden">
        {m.rows.map((row) => {
          const ours = row[0] === m.ours
          return (
            <div key={row[0]} className={`rounded-[12px] p-4 ring-1 ${ours ? 'bg-[#FBEFD0] ring-[#EEAF1C]/60 dark:bg-[#EEAF1C]/10' : 'bg-white/55 ring-black/[0.06] dark:bg-white/[0.04] dark:ring-white/10'}`}>
              <h3 className="text-[15px] font-semibold">{row[0]}</h3>
              {row.slice(1).map((cell, i) => (
                <p key={i} className="mt-1.5 text-[14px] leading-6"><span className="text-[#886100] dark:text-[#A87A07]">{rest[i]}{l.colon}</span>{cell}</p>
              ))}
            </div>
          )
        })}
      </div>

      <table className="mt-6 hidden w-full table-fixed border-collapse text-left text-[14px] md:table">
        <thead>
          <tr className="border-b border-[#14161B] dark:border-white/40">
            <th style={{ width: widths[0] }} className="py-3 pr-4 font-semibold">{head}</th>
            {rest.map((c, i) => <th key={c} style={{ width: widths[i + 1] }} className="py-3 pr-4 font-semibold text-[#656870] dark:text-[#9A9CA3]">{c}</th>)}
          </tr>
        </thead>
        <tbody>
          {m.rows.map((row) => {
            const ours = row[0] === m.ours
            return (
              <tr key={row[0]} className={`border-b border-black/[0.08] align-top dark:border-white/10 ${ours ? 'bg-[#FBEFD0]/70 dark:bg-[#EEAF1C]/10' : ''}`}>
                <th className={`py-3.5 pl-2 pr-4 font-semibold [text-wrap:pretty] ${ours ? 'text-[#886100] dark:text-[#EEAF1C]' : ''}`}>{row[0]}</th>
                {row.slice(1).map((cell, i) => <td key={i} className={`py-3.5 pr-4 leading-6 [text-wrap:pretty] ${ours ? 'text-[#14161B] dark:text-neutral-100' : 'text-[#3B3E46] dark:text-neutral-300'}`}>{cell}</td>)}
              </tr>
            )
          })}
        </tbody>
      </table>

      <p className={`mt-8 ${para}`}><b className={strong}>{l.gap}{l.colon}</b>{m.gap}</p>
      {m.risk ? <p className={`mt-4 ${para}`}><b className={strong}>{l.risk}{l.colon}</b>{m.risk}</p> : null}
      {m.sources.length ? (() => {
        const list = <>{m.sources.map(([name, url], i) => (
          <span key={url}>{i ? ' · ' : ''}<a href={url} target="_blank" rel="noreferrer" className="text-[#656870] dark:text-[#9A9CA3]">{name}</a></span>
        ))}{m.checked ? (lang === 'en' ? ` (${m.checked})` : `（${m.checked}）`) : ''}</>
        return (
          <>
            {/* 手机上来源行很长（十几行小字），默认收起 */}
            <details className="mt-5 text-[12px] leading-6 text-[#656870] dark:text-[#9A9CA3] md:hidden">
              <summary className="cursor-pointer">{l.sources}{lang === 'en' ? ` (${m.sources.length})` : `（${m.sources.length}）`}</summary>
              <p className="mt-1">{list}</p>
            </details>
            <p className="mt-5 hidden text-[12px] leading-6 text-[#656870] dark:text-[#9A9CA3] md:block">{l.sources}{l.colon}{list}</p>
          </>
        )
      })() : null}
    </div>
  )
}
