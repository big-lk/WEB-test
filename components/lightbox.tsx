'use client'

import { useEffect, useRef, useState, type MouseEvent } from 'react'
import { useLanguage } from './language-context'

/* 页内看大图：案例页的插图点开后在当前页放大，不再新开标签页。
   按住 ⌘ / Ctrl / Shift 或用中键点击时，仍按浏览器默认行为打开原图。 */

type Shot = { src: string; alt: string }
const EVENT = 'lkd-lightbox'

export function openLightbox(event: MouseEvent<HTMLAnchorElement>, src: string, alt = '') {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return
  event.preventDefault()
  window.dispatchEvent(new CustomEvent<Shot>(EVENT, { detail: { src, alt } }))
}

const hints = {
  zh: ['点击图片放大 · 点空白或 Esc 关闭', '点击图片缩回 · Esc 关闭', '关闭', '放大图片', '缩回'],
  ja: ['画像をクリックで拡大 · 余白か Esc で閉じる', '画像をクリックで戻す · Esc で閉じる', '閉じる', '画像を拡大', '元のサイズに戻す'],
  en: ['Click image to zoom · click outside or Esc to close', 'Click image to fit · Esc to close', 'Close', 'Zoom image', 'Fit image'],
}

export function LightboxHost() {
  const { language } = useLanguage()
  const h = hints[language]
  const [shot, setShot] = useState<Shot | null>(null)
  const [zoom, setZoom] = useState(false)

  useEffect(() => {
    const onOpen = (e: Event) => { setZoom(false); setShot((e as CustomEvent<Shot>).detail) }
    window.addEventListener(EVENT, onOpen)
    return () => window.removeEventListener(EVENT, onOpen)
  }, [])

  const boxRef = useRef<HTMLDivElement>(null)
  const closeRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!shot) return
    // 打开时把焦点移进来，Tab 只在灯箱里的按钮之间循环，关闭后回到原来点开的链接
    const opener = document.activeElement as HTMLElement | null
    closeRef.current?.focus()
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { setShot(null); return }
      if (e.key !== 'Tab' || !boxRef.current) return
      const items = Array.from(boxRef.current.querySelectorAll<HTMLElement>('button'))
      if (!items.length) return
      const i = items.indexOf(document.activeElement as HTMLElement)
      const next = e.shiftKey ? (i <= 0 ? items.length - 1 : i - 1) : (i === -1 || i === items.length - 1 ? 0 : i + 1)
      e.preventDefault()
      items[next].focus()
    }
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    window.addEventListener('keydown', onKey)
    return () => {
      document.body.style.overflow = overflow
      window.removeEventListener('keydown', onKey)
      opener?.focus?.()
    }
  }, [shot])

  if (!shot) return null
  return (
    <div
      ref={boxRef}
      role="dialog"
      aria-modal="true"
      aria-label={shot.alt}
      className={`fixed inset-0 z-[200] bg-[rgba(15,16,19,0.9)] backdrop-blur-sm ${zoom ? 'overflow-auto' : 'flex items-center justify-center overflow-hidden p-4 md:p-10'}`}
      onClick={() => setShot(null)}
    >
      <img
        src={shot.src}
        alt={shot.alt}
        onClick={(e) => { e.stopPropagation(); setZoom((z) => !z) }}
        className={zoom ? 'mx-auto block max-w-none cursor-zoom-out bg-white' : 'max-h-full max-w-full cursor-zoom-in rounded-[10px] bg-white object-contain shadow-2xl'}
        style={zoom ? { width: 'max(100vw, 1600px)' } : undefined}
      />
      <div className="pointer-events-none fixed inset-x-0 bottom-4 flex justify-center">
        <span className="rounded-full bg-black/60 px-3 py-1.5 text-[12px] text-white/80">{zoom ? h[1] : h[0]}</span>
      </div>
      <button
        type="button"
        aria-pressed={zoom}
        onClick={(e) => { e.stopPropagation(); setZoom((z) => !z) }}
        className="fixed right-16 top-4 grid h-10 place-items-center rounded-full bg-white/10 px-3 text-[13px] text-white transition hover:bg-white/20"
      >{zoom ? h[4] : h[3]}</button>
      <button
        ref={closeRef}
        type="button"
        aria-label={h[2]}
        onClick={() => setShot(null)}
        className="fixed right-4 top-4 grid size-10 place-items-center rounded-full bg-white/10 text-xl text-white transition hover:bg-white/20"
      >×</button>
    </div>
  )
}
