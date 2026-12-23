'use client'

import { useEffect, useRef, useState } from 'react'
import type { Embed } from '../lib/portfolio-data'

/** 可操作的演示：先放一张海报图，点一下才载入 iframe；载入后按演示页报来的高度调整 */
export function DemoEmbed({ e }: { e: Embed }) {
  const [on, setOn] = useState(false)
  const [ready, setReady] = useState(false)
  const [height, setHeight] = useState<number>()
  const box = useRef<HTMLDivElement>(null)
  const frame = useRef<HTMLIFrameElement>(null)

  useEffect(() => { setOn(false); setReady(false); setHeight(undefined) }, [e.src])
  useEffect(() => {
    if (!on) return
    const onMessage = (ev: MessageEvent) => {
      if (ev.origin !== location.origin || ev.source !== frame.current?.contentWindow || typeof ev.data?.h !== 'number') return
      setHeight(ev.data.h)
      if (ev.data.ready) setReady(true)
    }
    addEventListener('message', onMessage)
    return () => removeEventListener('message', onMessage)
  }, [on])

  return (
    <figure className="mt-8 min-w-0">
      <div ref={box} style={height ? { height } : undefined} className="relative overflow-hidden rounded-[14px] bg-[#F7F4EE] ring-1 ring-black/[0.06] dark:ring-white/10">
        {ready ? null : (
          <picture>
            <source media="(max-width: 767px)" srcSet={e.posterSmall} width={e.sizeSmall[0]} height={e.sizeSmall[1]} />
            <img src={e.poster} alt={e.title} width={e.size[0]} height={e.size[1]} loading="lazy" decoding="async" className="block h-auto w-full" />
          </picture>
        )}
        {on ? <iframe ref={frame} src={e.src} title={e.title} className={`${ready ? '' : 'absolute inset-0 opacity-0'} block h-full w-full border-0`} /> : null}
      </div>
      <figcaption className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-[13px] leading-6 text-[#656870] dark:text-[#9A9CA3]">
        {ready ? <span>{e.title}</span> : (
          <button type="button" disabled={on} onClick={() => { setHeight(box.current?.clientHeight); setOn(true) }} className="inline-flex min-h-[44px] items-center gap-2 rounded-[12px] bg-[#EEAF1C] px-4 text-[14px] font-semibold text-black transition hover:bg-[#D99A12] disabled:opacity-60">
            <svg aria-hidden="true" viewBox="0 0 24 24" className="size-4" fill="currentColor"><path d="M7 4l13 8-13 8z" /></svg>{on ? '…' : e.action}
          </button>
        )}
      </figcaption>
    </figure>
  )
}
