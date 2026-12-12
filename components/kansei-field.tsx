'use client'

import Link from 'next/link'
import { useEffect, useMemo, useRef, useState } from 'react'
import { FieldPiano } from '../lib/field-piano'
import { PIECES, DEFAULT_PIECE, nearestPiece, loadScores, type PieceId, type Scores } from '../lib/field-music'
import { useLanguage, type Language } from './language-context'
import LogoMark from './logo-mark'
import { getOrderedPortfolioWorks } from '../lib/portfolio-data'
import { FIELD_IDS, FIELD_SHORT, kansei } from '../lib/kansei'
import { LOGO_SVG } from '../lib/logo-paths'
import { VERT, FRAG } from '../lib/field-shaders'

type HeroCopy = { eyebrow: string; title: string; role: string; intro: string; motto?: string; mottoNote?: string; primary: string; secondary: string; status: string; resume?: string }

const FC: Record<Language, {
  stir: string; tags: string[]; rail: [string, string]; scroll: string; skip: string
  s1: [string, string, string, string, string]; s2: [string, string, string, string, string]
  panelEyebrow: string; panelTitle: string; panelSub: string; poles: [string, string][]; enc: [string, string, string]; youIdle: string; youDone: string; go: string
  legendTitle: string; legend: string; legend2: string; warm: string; agency: string; linger: string; click: string; nogl: string
  snd: { listen: string; off: string; loading: string; prep: string; now: string; cancel: string; credit: string }
}> = {
  zh: {
    stir: '试着搅动它', tags: ['产品经理', '交互设计', '感性工学'], rail: ['介绍', '感性场'], scroll: '滚动', skip: '跳到正文',
    s1: ['01 / 映射', '感性工学，是把感受', '翻译', '成形状。', '同一团粒子散成 7 件作品，每件的形态都由它的感性向量算出来——不是画出来的。'],
    s2: ['02 / 潜在关系', '作品之间，有看不见的', '流', '。', '共享同一个感性词的作品之间有粒子流动：2022 年的冰箱和 2025 年的驾驶 HMI，在回应同一种「安心」。'],
    panelEyebrow: 'SD · 心印', panelTitle: '三尺量心', panelSub: '浮尘万点，循一法而聚，自成其形。',
    poles: [['冷静', '温暖'], ['被引导', '自己做主'], ['高效', '有余韵']], enc: ['金之几分', '环之几起', '尘之几散'],
    youIdle: '轻移一尺，心印自生。', youDone: '心印已成。与之相契者——', go: '往而观之 →',
    legendTitle: '印之法', legend: '环起几重，见其自主；尘散几许，见其余韵；金色几分，见其温度。', legend2: '诸作之间暗流往来，皆因同感。',
    warm: '温暖', agency: '自主', linger: '余韵', click: '点击进入案例 →', nogl: '当前浏览器不支持 WebGL，已显示静态版本。',
    snd: { listen: '以声感之', off: '归于寂静', loading: '琴声渐醒…', prep: '{n} 秒后，琴音将起', now: '即刻聆之', cancel: '且慢', credit: '谱出 Mutopia（公有领域）· 琴音采自 Salamander Grand Piano / Alexander Holm, CC BY 3.0' },
  },
  ja: {
    stir: 'かき混ぜてみて', tags: ['プロダクトマネージャー', 'インタラクションデザイン', '感性工学'], rail: ['紹介', '感性場'], scroll: 'スクロール', skip: '本文へ',
    s1: ['01 / 写像', '感性工学とは、感じたことを', '形', 'に訳すこと。', '同じ粒子が 7 つの作品に分かれ、それぞれの形は感性ベクトルから計算されます。'],
    s2: ['02 / 潜在的な関係', '作品のあいだには、見えない', '流れ', 'がある。', '同じ感性語を共有する作品のあいだを粒子が流れます。'],
    panelEyebrow: 'SD · 心のしるし', panelTitle: '三つの尺で、心を測る', panelSub: '散る塵は一つの理に従い、やがてあなたの形を結ぶ。',
    poles: [['冷静', '温かい'], ['導かれる', '自分で決める'], ['効率的', '余韻がある']], enc: ['金のひかり', '環のうねり', '塵のひろがり'],
    youIdle: 'ひとつ動かせば、しるしが生まれる。', youDone: 'しるしは結ばれた。いちばん近いもの——', go: '訪ねる →',
    legendTitle: 'しるしの理', legend: '環のうねりは自律を、塵のひろがりは余韻を、金のひかりは温かさを映す。', legend2: '作品のあいだを流れるのは、同じひとつの感じ方。',
    warm: '温かさ', agency: '自律', linger: '余韻', click: 'クリックで事例へ →', nogl: 'このブラウザは WebGL に対応していないため、静的版を表示しています。',
    snd: { listen: '音で感じる', off: '静けさへ', loading: 'ピアノが目覚めてゆく…', prep: '{n} 秒ののち、ピアノの音が立ちのぼる', now: 'いま聴く', cancel: 'しばし待つ', credit: '譜 Mutopia（パブリックドメイン）· 音 Salamander Grand Piano / Alexander Holm, CC BY 3.0' },
  },
  en: {
    stir: 'Try stirring it', tags: ['Product Manager', 'Interaction Design', 'Kansei Engineering'], rail: ['Intro', 'Kansei field'], scroll: 'Scroll', skip: 'Skip to content',
    s1: ['01 / Mapping', 'Kansei engineering ', 'translates', ' feeling into form.', 'One cloud of particles becomes 7 works — each shape computed from its kansei vector, not drawn.'],
    s2: ['02 / Latent links', 'Between the works runs an unseen ', 'flow', '.', 'Works that share a kansei word exchange particles: a 2022 fridge and a 2025 driving HMI answer the same need for reassurance.'],
    panelEyebrow: 'SD · The mark of a feeling', panelTitle: 'Three measures of the heart', panelSub: 'Scattered dust, bound by one grammar, gathers into a shape that is yours.',
    poles: [['Calm', 'Warm'], ['Guided', 'Self-directed'], ['Efficient', 'Lingering']], enc: ['measure of gold', 'folds of the ring', 'drift of the dust'],
    youIdle: 'Move a single measure, and your mark appears.', youDone: 'Your mark has formed. Nearest in spirit —', go: 'Go and see →',
    legendTitle: 'The grammar of a mark', legend: 'The folds of the ring speak of agency; the drift of the dust, of lingering; the measure of gold, of warmth.', legend2: 'What flows between the works is a feeling they share.',
    warm: 'Warm', agency: 'Agency', linger: 'Linger', click: 'Click to open the case →', nogl: 'WebGL is not available; showing the static version.',
    snd: { listen: 'Feel it in sound', off: 'Return to stillness', loading: 'The piano is waking…', prep: 'In {n} seconds, the piano will rise', now: 'Listen now', cancel: 'Not yet', credit: 'Score Mutopia (public domain) · Piano Salamander Grand Piano / Alexander Holm, CC BY 3.0' },
  },
}

const SOUND_DEFAULT = [0.1, -0.35, 0.35]
const VEL = [0.6, 0.26, 0.4]
/** 音名 → 五度圈位置（C G D A E B F# C# G# D# A# F），相邻的段和声上也相近 */
const FIFTHS = [0, 7, 2, 9, 4, 11, 6, 1, 8, 3, 10, 5]

const COVER_FALLBACK: Record<string, string> = {
  'co-creative-ai-training': '/works/portfolio/generated/ai-cocreation-chat-v2.png',
}

export default function KanseiField({ hero }: { hero: HeroCopy }) {
  const { language } = useLanguage()
  const c = FC[language]
  const wrapRef = useRef<HTMLElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const labelRefs = useRef<(HTMLDivElement | null)[]>([])
  const stirRef = useRef<HTMLDivElement>(null)
  const [stage, setStage] = useState(0)
  const [morph, setMorph] = useState(0)
  const [hovered, setHovered] = useState(-1)
  const [noGL, setNoGL] = useState(false)
  const [you, setYou] = useState<[number, number, number] | null>(null)
  const [panelOpen, setPanelOpen] = useState(false)
  const youRef = useRef<[number, number, number]>([0, 0, 0])
  const youOnRef = useRef(false)
  const [sound, setSound] = useState<'off' | 'arming' | 'loading' | 'on'>('off')
  const [count, setCount] = useState(10)
  const armRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const [pieceId, setPieceId] = useState<PieceId>(DEFAULT_PIECE)
  const barRefs = useRef<(HTMLElement | null)[]>([])
  const panelRef = useRef<HTMLElement>(null)
  const audioRef = useRef<{ piano: FieldPiano | null; scores: Scores | null; on: boolean; active: boolean; cur: PieceId; want: PieceId; wantT: number
    pos: Partial<Record<PieceId, { beat: number; idx: number }>>; moved: number; toneT: number; ripT: number; p: number[] }>({
    piano: null, scores: null, on: false, active: false, cur: DEFAULT_PIECE, want: DEFAULT_PIECE, wantT: 0, pos: {}, moved: 0, toneT: 0, ripT: 0, p: [...SOUND_DEFAULT] })

  const works = useMemo(() => {
    const all = getOrderedPortfolioWorks(language)
    return FIELD_IDS.map((id) => {
      const w = all.find((x) => x.id === id)!
      const k = kansei[id]
      return { id, title: FIELD_SHORT[id]?.[language] ?? id, full: w?.title ?? id, year: w?.year ?? '', href: w?.href ?? '/works', desc: w?.description ?? '', v: k.v, words: k.words[language], cover: k.cover?.replace('-zh.', `-${language}.`) ?? COVER_FALLBACK[id] ?? w?.image ?? '' }
    })
  }, [language])
  const worksRef = useRef(works); worksRef.current = works

  const nearest = useMemo(() => {
    if (!you) return null
    const sc = works.map((w, i) => ({ i, d: Math.hypot(w.v[0] - you[0], w.v[1] - you[1], w.v[2] - you[2]) })).sort((a, b) => a.d - b.d)[0]
    return { i: sc.i, pct: Math.round(Math.max(0, 1 - sc.d / 3.4) * 100) }
  }, [you, works])
  const nearestRef = useRef<number>(-1); nearestRef.current = nearest?.i ?? -1

  useEffect(() => {
    let disposed = false, raf = 0
    let cleanup = () => {}
    ;(async () => {
      const THREE = await import('three')
      const canvas = canvasRef.current
      if (!canvas || disposed) return
      let renderer: InstanceType<typeof THREE.WebGLRenderer>
      try { renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: true, powerPreference: 'high-performance' }) } catch { setNoGL(true); return }
      const mobile = window.matchMedia('(max-width: 900px)').matches
      const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
      const PR = Math.min(window.devicePixelRatio, 2); renderer.setPixelRatio(PR)
      const scene = new THREE.Scene(); const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100)
      const COUNT = mobile ? 26000 : 56000
      const NW = FIELD_IDS.length
      const ws = worksRef.current

      // —— logo 采样 ——
      const img = new Image(); img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(LOGO_SVG); await img.decode()
      const SS = 320, cv = document.createElement('canvas'); cv.width = cv.height = SS; const cx = cv.getContext('2d')!; cx.drawImage(img, 0, 0, SS, SS)
      const d = cx.getImageData(0, 0, SS, SS).data, ink: number[][] = [], gold: number[][] = []
      for (let j = 0; j < SS; j++) for (let i = 0; i < SS; i++) { const k = (j * SS + i) * 4; if (d[k + 3] < 128) continue; const r = d[k], g = d[k + 1], b = d[k + 2]
        if (r < 60 && g < 60 && b < 60) ink.push([i, j]); else if (r > 200 && g > 140 && g < 200 && b < 90) gold.push([i, j]) }
      const pos = new Float32Array(COUNT * 3), type = new Float32Array(COUNT), rnd = new Float32Array(COUNT * 4), grp = new Float32Array(COUNT), tt = new Float32Array(COUNT), pr = new Float32Array(COUNT * 2), uv = new Float32Array(COUNT * 2)
      const pairs: { a: number; b: number }[] = []
      for (let a = 0; a < NW; a++) for (let b = a + 1; b < NW; b++) if (kansei[FIELD_IDS[a]].words.zh.some((x) => kansei[FIELD_IDS[b]].words.zh.includes(x))) pairs.push({ a, b })
      const nStream = Math.floor(COUNT * 0.13), nYou = Math.floor(COUNT * 0.1), nSig = COUNT - nStream - nYou
      for (let p = 0; p < COUNT; p++) {
        const isG = Math.random() < 0.36, src = isG ? gold : ink, q = src[(Math.random() * src.length) | 0]
        pos[p * 3] = (q[0] + Math.random() - SS / 2) / SS * 3.2; pos[p * 3 + 1] = -(q[1] + Math.random() - SS / 2) / SS * 3.2; pos[p * 3 + 2] = (Math.random() - 0.5) * (isG ? 0.42 : 0.32) + (isG ? 0.1 : 0); type[p] = isG ? 1 : 0
        for (let k = 0; k < 4; k++) rnd[p * 4 + k] = Math.random(); tt[p] = Math.random()
        if (p < nSig) grp[p] = p % NW; else if (p < nSig + nYou) grp[p] = 7; else { grp[p] = 8; const pp = pairs[p % pairs.length]; pr[p * 2] = pp.a; pr[p * 2 + 1] = pp.b }
      }
      const gs = Math.ceil(Math.sqrt(COUNT * 1.6)), gh = Math.ceil(COUNT / gs)
      const order = Array.from({ length: COUNT }, (_, i) => i).sort(() => Math.random() - 0.5)
      order.forEach((p, n) => { uv[p * 2] = ((n % gs) + 0.5) / gs; uv[p * 2 + 1] = 1 - (((n / gs) | 0) + 0.5) / gh })
      const geo = new THREE.BufferGeometry()
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('aLogo', new THREE.BufferAttribute(pos, 3))
      geo.setAttribute('aType', new THREE.BufferAttribute(type, 1)); geo.setAttribute('aRand', new THREE.BufferAttribute(rnd, 4))
      geo.setAttribute('aGroup', new THREE.BufferAttribute(grp, 1)); geo.setAttribute('aT', new THREE.BufferAttribute(tt, 1))
      geo.setAttribute('aPair', new THREE.BufferAttribute(pr, 2)); geo.setAttribute('aUV', new THREE.BufferAttribute(uv, 2))
      const uK = [...ws.map((w) => new THREE.Vector3(...w.v)), new THREE.Vector3()], uC = Array.from({ length: 8 }, () => new THREE.Vector3())
      const U: Record<string, { value: any }> = { uTime: { value: 0 }, uMorph: { value: 0 }, uSize: { value: mobile ? 2.4 : 2.1 }, uPR: { value: PR }, uYou: { value: 0 }, uFocus: { value: -1 }, uFocusAmt: { value: 0 },
        uTurb: { value: 0.03 }, uLinger: { value: 0 }, uWarmAll: { value: 0.5 }, uMouse: { value: new THREE.Vector3(99, 99, 0) }, uMouseAmt: { value: 0 }, uK: { value: uK }, uC: { value: uC },
        uImg: { value: 0 }, uImgG: { value: -1 }, uImgAsp: { value: 1.6 }, uImgW: { value: 3.9 }, uCover: { value: null }, uImgC: { value: new THREE.Vector3() }, uLogoOff: { value: new THREE.Vector3() }, uLogoS: { value: 1 }, uPort: { value: 0 }, uDark: { value: 0 },
        uRip: { value: Array.from({ length: 4 }, () => new THREE.Vector4(0, 0, -99, 0)) }, uClock: { value: 0 },
        uPC: { value: new Float32Array(12) }, uLevel: { value: 0 }, uGs: { value: gs }, uGh: { value: gh }, uVH: { value: 800 } }
      const pcE = U.uPC.value as Float32Array
      let rr = 0
      const mat = new THREE.ShaderMaterial({ uniforms: U, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false })
      const points = new THREE.Points(geo, mat); points.frustumCulled = false; scene.add(points)
      // 封面贴图
      const tl = new THREE.TextureLoader(); const covers: any[] = []
      ws.forEach((w, i) => { if (!w.cover) return; tl.load(w.cover, (t) => {
        const im = t.image as HTMLImageElement, cw = gs * 2, ch = gh * 2, cc = document.createElement('canvas'); cc.width = cw; cc.height = ch
        const x2 = cc.getContext('2d')!; x2.imageSmoothingEnabled = true; x2.imageSmoothingQuality = 'high'; x2.drawImage(im, 0, 0, cw, ch)
        const ct = new THREE.CanvasTexture(cc); ct.colorSpace = THREE.NoColorSpace; ct.minFilter = THREE.LinearFilter; ct.generateMipmaps = false
        ;(ct as any).asp = im.width / im.height; covers[i] = ct; t.dispose() }) })

      // —— 交互 ——
      const mouse = new THREE.Vector2(9, 9); let lastMove = 0, mouseAct = 0, dragging = false, lx = 0, yaw = 0, yawV = 0, hovIdx = -1, hoverT = 0, focusAmt = 0, youOn = 0
      let px = -1, py = -1
      const onMove = (e: PointerEvent) => { const r = canvas.getBoundingClientRect(); if (px >= 0) audioRef.current.moved += Math.min(80, Math.hypot(e.clientX - px, e.clientY - py)); px = e.clientX; py = e.clientY; mouse.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); lastMove = performance.now()
        if (dragging) { const dx = e.clientX - lx; lx = e.clientX; if (U.uMorph.value > 0.5) { yawV = dx * 0.0035; yaw += yawV } } }
      const onDown = (e: PointerEvent) => { dragging = true; lx = e.clientX; downAt = [e.clientX, e.clientY] }
      let downAt = [0, 0]
      const onUp = (e: PointerEvent) => { dragging = false; if (Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) < 5 && hovIdx >= 0 && U.uMorph.value > 0.7) window.location.href = worksRef.current[hovIdx].href }
      canvas.addEventListener('pointermove', onMove); canvas.addEventListener('pointerdown', onDown); window.addEventListener('pointerup', onUp)
      const onLeave = () => mouse.set(9, 9); canvas.addEventListener('pointerleave', onLeave)

      let fitD = 10, port = false
      const resize = () => { const r = canvas.getBoundingClientRect(); renderer.setSize(r.width, r.height, false); U.uVH.value = r.height * PR; camera.aspect = r.width / r.height; camera.updateProjectionMatrix(); port = camera.aspect < 1
        const t = Math.tan(THREE.MathUtils.degToRad(16)); fitD = Math.max(3.2 / t, (port ? 3.4 : 6.0) / (t * camera.aspect)) }
      resize(); const ro = new ResizeObserver(resize); ro.observe(canvas)

      const clock = new THREE.Clock(), v = new THREE.Vector3(), ray = new THREE.Raycaster(), plane = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0), hit = new THREE.Vector3(), plane1 = new THREE.Plane(new THREE.Vector3(0, 0, 1), -1), imgC = new THREE.Vector3(0, 0.1, 1), ndc = new THREE.Vector2()
      let m = 0, cmx = 0, cmy = 0, t0 = 0, lastStage = -1, lastHov = -2, lastMorphReport = -1, k0 = 0
      const loop = () => {
        raf = requestAnimationFrame(loop)
        const t = clock.getElapsedTime(), dt = Math.min(t - t0, 0.05); t0 = t
        // 滚动进度
        const wrap = wrapRef.current; if (!wrap) return
        const rect = wrap.getBoundingClientRect(); const prog = Math.min(1, Math.max(0, -rect.top / Math.max(1, rect.height - window.innerHeight)))
        const A = audioRef.current
        if (rect.bottom < 0 || rect.top > window.innerHeight) { if (A.on && A.active) { A.active = false; A.piano?.fade(0, 1.2) } return }
        const mT = Math.min(1, prog / 0.38)
        m += (mT - m) * Math.min(1, dt * 2.6)
        const st = m < 0.35 ? 0 : prog < 0.7 ? 1 : 2
        if (st !== lastStage) { setStage(st); lastStage = st }
        if (Math.abs(m - lastMorphReport) > 0.02) { setMorph(m); lastMorphReport = m }
        U.uDark.value = document.documentElement.classList.contains('dark') ? 1 : 0
        if (!dragging && !reduce) { yaw += yawV; yawV *= 0.95; if (m > 0.6 && hovIdx < 0 && U.uImg.value < 0.05) yaw += dt * 0.04 }
        const y3 = youRef.current, yt = youOnRef.current
        U.uLinger.value = yt ? y3[2] : 0; U.uTurb.value = reduce ? 0 : 0.03 + (yt ? (y3[1] + 1) / 2 * 0.05 : 0.02)
        youOn += ((yt && m > 0.5 ? 1 : 0) - youOn) * Math.min(1, dt * 1.6); U.uYou.value = youOn; uK[7].set(y3[0], y3[1], y3[2])
        // 首屏：logo 在右
        k0 = Math.min(1, m * 3); const ke = k0 * k0 * (3 - 2 * k0)
        U.uLogoOff.value.set(port ? 0 : (1 - ke) * 2.35, port ? (1 - ke) * -1.75 : 0, 0); U.uLogoS.value = port ? 0.85 + 0.15 * ke : 1
        const ringR = port ? 1.9 : 2.35
        for (let i = 0; i < NW; i++) { const a = yaw + i / NW * Math.PI * 2 - Math.PI / 2; uC[i].set(Math.cos(a) * ringR * (port ? 1 : 0.68) + (port ? 0 : 0.1), Math.sin(a) * ringR * 0.66 + (port ? 0.2 : 0), Math.sin(a) * 1.6) }
        uC[7].set(port ? 0 : 0.1, port ? 0.2 : 0, 0)
        cmx += ((mouse.x > 5 ? 0 : mouse.x) - cmx) * 0.04; cmy += ((mouse.y > 5 ? 0 : mouse.y) - cmy) * 0.04
        camera.position.set(cmx * 0.9, cmy * 0.5 + 0.2, fitD); camera.lookAt(0, 0, 0)
        ray.setFromCamera(mouse, camera); if (ray.ray.intersectPlane(plane, hit)) U.uMouse.value.lerp(hit, 0.25)
        const moving = performance.now() - lastMove < 180 ? 1 : 0; mouseAct += (moving - mouseAct) * 0.08; U.uMouseAmt.value = mouseAct * (reduce ? 0 : 1) * (m > 0.6 ? 0.45 : 1)
        if (stirRef.current) { v.set(port ? 0 : 2.35, port ? -1.25 : 0, 0).project(camera); stirRef.current.style.transform = `translate(${(v.x * 0.5 + 0.5) * canvas.clientWidth - 40}px,${(-v.y * 0.5 + 0.5) * canvas.clientHeight + canvas.clientHeight * 0.25}px)`; stirRef.current.style.opacity = m < 0.05 && mouseAct < 0.3 ? '1' : '0' }
        // 悬停签名
        let best = -1, bd = 1e9
        if (hovIdx >= 0 && m > 0.7 && mouse.x < 5 && U.uImg.value > 0.05) { v.copy(uC[hovIdx]).project(camera); if (Math.hypot((v.x - mouse.x) * canvas.clientWidth / 2, (v.y - mouse.y) * canvas.clientHeight / 2) < Math.min(150, canvas.clientWidth * 0.13)) { best = hovIdx; bd = -1 } }
        if (bd >= 0 && m > 0.7 && mouse.x < 5) for (let i = 0; i < NW; i++) { v.copy(uC[i]).project(camera); const dd = Math.hypot((v.x - mouse.x) * canvas.clientWidth / 2, (v.y - mouse.y) * canvas.clientHeight / 2); if (dd < Math.min(90, canvas.clientWidth * 0.08) && dd < bd) { bd = dd; best = i } }
        hovIdx = best; if (best !== lastHov) { setHovered(best); lastHov = best; canvas.style.cursor = best >= 0 ? 'pointer' : 'grab' }
        hoverT = best >= 0 ? hoverT + dt : 0
        const imgOn = best >= 0 && hoverT > 0.25 && m > 0.8 && !!covers[best]
        if (U.uImg.value < 0.02 && best >= 0 && covers[best] && U.uImgG.value !== best) { U.uImgG.value = best; const tx = covers[best]; U.uCover.value = tx }
        U.uImg.value += ((imgOn && U.uImgG.value === best ? 1 : 0) - U.uImg.value) * Math.min(1, dt * (imgOn ? 1.8 : 3.2))
        U.uPort.value = port ? 1 : 0
        if (U.uImg.value > 0.001 || best >= 0) {   // 图所在平面 z=1；按屏幕像素算出空着的区域，换成场景单位
          const W = canvas.clientWidth, Hh = canvas.clientHeight, upp = 2 * Math.tan(THREE.MathUtils.degToRad(16)) * (camera.position.z - 1) / Hh
          const tx = U.uCover.value as { asp?: number } | null, asp = tx?.asp ?? 1.6
          // 桌面：左侧作品卡片与内容右边缘之间；手机：屏幕全宽，卡片下方、面板上方
          const side = Math.max(20, W / 2 - 576), L = port ? 14 : side + 300 + 32, R = port ? W - 14 : W - side - 8, T = port ? 290 : 104, B = port ? Hh - 190 : Hh - 96
          ndc.set(((L + R) / 2) / W * 2 - 1, -((T + B) / 2) / Hh * 2 + 1); ray.setFromCamera(ndc, camera); ray.ray.intersectPlane(plane1, imgC)   // 屏幕上的中心点反投到 z=1 的平面
          const maxW = (R - L) * upp, maxH = (B - T) * upp
          U.uImgW.value = Math.min(maxW, maxH * asp); U.uImgAsp.value = asp; U.uImgC.value.copy(imgC)
        }
        if (panelRef.current) { const hide = U.uImg.value > 0.01 && !port; panelRef.current.style.opacity = hide ? String(Math.max(0, 1 - U.uImg.value * 1.6)) : ''; panelRef.current.style.pointerEvents = hide && U.uImg.value > 0.3 ? 'none' : '' }
        const fi = best >= 0 ? best : youOn > 0.5 && nearestRef.current >= 0 ? nearestRef.current : -1
        if (fi >= 0) U.uFocus.value = fi; focusAmt += ((fi >= 0 ? (best >= 0 ? 1 : 0.35) : 0) - focusAmt) * 0.1; U.uFocusAmt.value = focusAmt
        labelRefs.current.forEach((el, i) => { if (!el) return; v.copy(uC[i]); v.y -= 0.62; v.project(camera)
          el.style.transform = `translate(-50%,0) translate(${((v.x * 0.5 + 0.5) * canvas.clientWidth).toFixed(1)}px,${((-v.y * 0.5 + 0.5) * canvas.clientHeight).toFixed(1)}px)`
          el.style.opacity = String(Math.max(0, (m - 0.75) / 0.25) * (best >= 0 && best !== i ? 0.3 : 1) * Math.max(0, 1 - U.uImg.value * 1.4)) })
        U.uTime.value = t * (reduce ? 0 : 1) * (1 - (yt ? y3[2] : 0) * 0.35); U.uMorph.value = m
        // —— 声音：感性向量决定演奏方式 ——
        U.uClock.value = t
        { // 和声能量衰减（余韵越长，花瓣留得越久）+ 实时电平 → 画面与界面
          const lin = (A.p[2] + 1) / 2, k = Math.exp(-dt / (0.35 + 1.5 * lin))
          for (let i = 0; i < 12; i++) pcE[i] *= k
          const lv = A.on && A.active && A.piano ? A.piano.levels() : null
          U.uLevel.value += ((lv ? lv.rms : 0) - U.uLevel.value) * Math.min(1, dt * 10)
          const bars = barRefs.current, L = U.uLevel.value
          if (lv) [lv.low, lv.mid, lv.high].forEach((b, i) => { if (bars[i]) bars[i].style.height = `${Math.round(25 + Math.min(1, b * 1.6) * 75)}%` })
          if (panelRef.current) panelRef.current.style.boxShadow = L > 0.01 ? `0 0 0 1px rgba(238,175,28,${(0.08 + L * 0.5).toFixed(3)}), 0 0 ${Math.round(18 + L * 70)}px rgba(238,175,28,${(L * 0.32).toFixed(3)})` : ''
        }
        if (A.on && A.piano) {
          const act = m > 0.6
          if (act !== A.active) { A.active = act; A.piano.fade(act ? 0.62 : 0, act ? 2.5 : 1.2); A.moved = 0 }
          if (act && A.scores) {
            // 1) 选曲：只由三根感受量表决定（未拖动时为默认曲）；停 0.35 秒才换，拖动途中不乱切
            const target = yt ? nearestPiece(y3) : DEFAULT_PIECE
            if (target !== A.want) { A.want = target; A.wantT = t }
            if (A.want !== A.cur && t - A.wantT > 0.35) { A.cur = A.want; setPieceId(A.cur) }
            // 2) 演奏方式：感性向量
            const P = yt ? y3 : SOUND_DEFAULT
            for (let i = 0; i < 3; i++) A.p[i] += (P[i] - A.p[i]) * Math.min(1, dt * 2)
            const g = (A.p[1] + 1) / 2
            if (t - A.toneT > 0.25) { A.toneT = t; A.piano.setTone((A.p[0] + 1) / 2, (A.p[2] + 1) / 2) }
            // 3) 推进：自主低时按原速自己走，自主高时靠访客移动；每首曲子各自记住进度
            const sc = A.scores[A.cur], st = (A.pos[A.cur] ??= { beat: 0, idx: 0 }), bps = sc.bpm / 60
            const adv = Math.min(dt * bps * 1.8, dt * bps * Math.max(0.45, Math.pow(1 - g, 0.7)) + A.moved / 110 * g * 1.3 * sc.gb); A.moved = 0   // 自主越高越靠访客推动，但不会停住
            st.beat += adv
            let amp = 0
            for (let guard = 0; guard < 64; guard++) {
              if (st.idx >= sc.ev.length) { if (st.beat >= sc.len) { st.beat -= sc.len; st.idx = 0; continue } break }
              const [tb, notes] = sc.ev[st.idx]
              if (tb > st.beat) break
              st.idx++
              for (const [mi, du, ro, ve] of notes) { A.piano.play(mi, Math.max(0.15, du / bps * 0.95), VEL[ro] * ve / 90); const k = FIFTHS.indexOf(mi % 12); pcE[k] = Math.min(1.4, pcE[k] + (ro === 0 ? 0.9 : ro === 2 ? 0.6 : 0.45) * ve / 90); amp = Math.max(amp, ro === 0 ? 1 : ro === 2 ? 0.6 : 0.4) }
            }
            if (amp > 0 && !reduce && t - A.ripT > 0.14) { A.ripT = t; const o = uC[7]; U.uRip.value[rr].set(o.x, o.y, t, amp); rr = (rr + 1) % 4 }
          } else A.moved = 0
        }
        renderer.render(scene, camera)
      }
      raf = requestAnimationFrame(loop)
      const onVis = () => { const A = audioRef.current; if (!A.on || !A.piano) return; if (document.hidden) A.piano.suspend(); else void A.piano.resume() }
      document.addEventListener('visibilitychange', onVis)
      cleanup = () => { document.removeEventListener('visibilitychange', onVis); cancelAnimationFrame(raf); ro.disconnect(); canvas.removeEventListener('pointermove', onMove); canvas.removeEventListener('pointerdown', onDown); window.removeEventListener('pointerup', onUp); canvas.removeEventListener('pointerleave', onLeave); geo.dispose(); mat.dispose(); renderer.dispose() }
    })()
    return () => { disposed = true; cancelAnimationFrame(raf); cleanup(); const A = audioRef.current; A.piano?.close(); A.piano = null; A.on = false }
  }, [])

  // 声音：从不自动播放。点击后先给 10 秒预备（期间加载钢琴），可取消或立即开始
  const stopArm = () => { if (armRef.current) { clearInterval(armRef.current); armRef.current = null } }
  const startSound = async () => {
    stopArm()
    const A = audioRef.current
    try {
      if (!A.piano) A.piano = new FieldPiano()
      setSound('loading')
      await A.piano.resume()
      const [scores] = await Promise.all([loadScores(), A.piano.ready]); A.scores = scores
      if (!armedRef.current) return
      A.on = true; A.active = false; setSound('on')
    } catch { setSound('off') }
  }
  const armedRef = useRef(false)
  const cancelSound = () => {
    stopArm(); armedRef.current = false
    const A = audioRef.current; A.on = false; A.active = false; A.piano?.fade(0, 0.8); setSound('off')
  }
  const toggleSound = () => {
    if (sound !== 'off') { cancelSound(); return }
    const A = audioRef.current
    try { if (!A.piano) A.piano = new FieldPiano(); void A.piano.resume() } catch { return }   // 在点击里创建音频，预备期间就开始加载
    armedRef.current = true; setCount(10); setSound('arming')
    let n = 10
    armRef.current = setInterval(() => { n -= 1; setCount(n); if (n <= 0) void startSound() }, 1000)
  }
  useEffect(() => () => stopArm(), [])

  const onSlide = (i: number, val: number) => {
    const next: [number, number, number] = [...youRef.current] as [number, number, number]; next[i] = val
    audioRef.current.moved += Math.min(80, Math.abs(val - youRef.current[i]) * 400)
    youRef.current = next; youOnRef.current = true; setYou(next)
    const wrap = wrapRef.current
    if (wrap && morph < 0.6) window.scrollTo({ top: wrap.offsetTop + (wrap.offsetHeight - window.innerHeight) * 0.45, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
  }
  const yv = you ?? [0, 0, 0]
  const encs = [`${Math.round(((yv[0] + 1) / 2 * 0.85 + 0.06) * 100)}%`, `${2 + Math.floor((yv[1] + 1) * 1.5 + 0.5)}×`, (0.018 + 0.152 * (yv[2] + 1) / 2).toFixed(3)]
  const hw = hovered >= 0 ? works[hovered] : null
  const piece = PIECES.find((p) => p.id === pieceId) ?? PIECES[0]
  const cap = stage === 2 ? c.s2 : c.s1

  return (
    <section ref={wrapRef} className="relative" style={{ height: noGL ? '100svh' : '290vh' }} aria-label="Kansei field">
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        <canvas ref={canvasRef} className="absolute inset-0 size-full touch-pan-y" style={{ cursor: 'grab' }} aria-label={c.legend} />
        {noGL ? <LogoMark className="absolute right-[12%] top-1/2 size-[30vmin] -translate-y-1/2 text-[#14161B] dark:text-white" /> : null}

        {/* 第一屏：定位 */}
        <div className={`pointer-events-none absolute inset-0 transition-all duration-700 ${morph > 0.12 ? '-translate-y-6 opacity-0' : 'opacity-100'}`}>
          <div className="mx-auto flex h-full max-w-6xl items-center px-5 md:px-8">
            <div className={`${morph > 0.12 ? 'pointer-events-none' : 'pointer-events-auto'} mt-[-30vh] max-w-[540px] md:mt-0`}>
              <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-[#656870] dark:text-[#9A9CA3]">{hero.eyebrow}</p>
              <h1 className="mt-4 text-5xl font-semibold leading-none tracking-[-0.02em] md:mt-5 md:text-7xl">{hero.title}</h1>
              {hero.title !== 'KONG WEIPENG' ? <p className="mt-2 font-mono text-[12px] tracking-[0.32em] text-[#656870] dark:text-[#A4A6AD]">KONG WEIPENG</p> : null}
              <p className="mt-6 text-lg font-medium leading-relaxed md:text-xl">{hero.role}</p>
              <p className="mt-3 hidden max-w-md text-[14px] leading-7 text-[#50535C] dark:text-neutral-400 md:block">{hero.intro}</p>
              {hero.motto ? (
                <div className="mt-5 hidden border-l-2 border-[#EEAF1C] pl-3.5 md:block">
                  <p className="text-[16px] leading-7 text-[#14161B] dark:text-white">{language === 'ja' ? `「${hero.motto}」` : `“${hero.motto}”`}</p>
                  <p className="mt-1 text-[11.5px] tracking-[0.04em] text-[#656870] dark:text-[#9A9CA3]">{hero.mottoNote}</p>
                </div>
              ) : null}
              <div className="mt-5 hidden flex-wrap gap-2 md:flex">
                {c.tags.map((tag, i) => (
                  <span key={tag} className={`rounded-full border px-3 py-1.5 text-[11.5px] ${i < 2 ? 'border-[#EEAF1C]/60 bg-[#EEAF1C]/12 text-[#7A5806] dark:text-[#EEAF1C]' : 'border-black/15 text-[#3B3E46] dark:border-white/15 dark:text-neutral-300'}`}>{tag}</span>
                ))}
              </div>
              <div className="mt-7 flex flex-wrap items-center gap-2.5">
                <Link href="/works" className="whitespace-nowrap rounded-[13px] bg-[#14161B] px-4 py-3 md:px-5 text-[13px] font-semibold text-white no-underline shadow-[0_6px_18px_rgba(20,22,27,0.18)] transition hover:bg-[#262931] dark:bg-white dark:text-[#14161B]">{hero.primary} →</Link>
                <Link href="/research" className="glass whitespace-nowrap rounded-[13px] px-4 py-3 md:px-5 text-[13px] font-semibold text-[#14161B] no-underline dark:text-white">{hero.secondary}</Link>
                {hero.resume ? <Link href="/resume" className="self-center px-2 text-[13px] font-semibold text-[#14161B] underline decoration-[#EEAF1C] decoration-2 underline-offset-4 dark:text-white">{hero.resume}</Link> : null}
              </div>
              <p className="relative z-10 mt-6 flex w-fit items-start gap-2 rounded-[10px] bg-[#F1EFEA]/85 px-2.5 py-1.5 text-[12px] leading-5 text-[#4a4d55] backdrop-blur-sm dark:bg-[#0d0e11]/70 dark:text-[#A4A6AD] md:mt-7 md:items-center md:bg-transparent md:p-0 md:text-[11.5px] md:text-[#656870] md:backdrop-blur-none md:dark:bg-transparent md:dark:text-[#9A9CA3]"><i className="mt-1.5 size-[7px] shrink-0 rounded-full bg-[#5DBB7A] md:mt-0 shadow-[0_0_0_3px_rgba(93,187,122,0.18)]" />{hero.status}</p>
              <a href="#start" className="mt-4 hidden text-[12px] font-medium text-[#50535C] underline decoration-[#EEAF1C] decoration-2 underline-offset-4 dark:text-neutral-300 md:inline-block">{c.skip} ↓</a>
            </div>
          </div>
        </div>
        <div ref={stirRef} className="pointer-events-none absolute left-0 top-0 hidden items-center gap-2 font-mono text-[11px] text-[#656870] dark:text-[#9A9CA3] transition-opacity duration-500 md:flex"><span className="h-px w-5 bg-[#A4A6AD]" />{c.stir}</div>

        {/* 第二屏：叙事字幕 / 悬停卡片 */}
        <div className={`pointer-events-none absolute left-[max(20px,calc(50%-36rem))] top-24 w-[min(300px,80vw)] transition-all duration-500 md:top-1/2 md:-translate-y-1/2 ${morph > 0.6 && !hw ? 'opacity-100' : 'opacity-0'}`}>
          <p className="font-mono text-[11px] text-[#656870] dark:text-[#A4A6AD]">{cap[0]}</p>
          <p className="mt-3 text-2xl font-light leading-snug tracking-[-0.02em] md:text-[34px] md:leading-[1.2]">{cap[1]}<b className="font-semibold text-[#886100] dark:text-[#EEAF1C]">{cap[2]}</b>{cap[3]}</p>
          <p className="mt-3 hidden text-[13px] leading-7 text-[#50535C] dark:text-neutral-400 md:block">{cap[4]}</p>
        </div>
        {hw ? (
          <div className="glass pointer-events-none absolute left-4 right-4 top-24 rounded-[20px] p-5 md:left-[max(20px,calc(50%-36rem))] md:right-auto md:top-1/2 md:w-[290px] md:-translate-y-1/2">
            <div className="flex justify-between font-mono text-[10px] tracking-[0.12em] text-[#656870] dark:text-[#9A9CA3]"><span>No.{String(hovered + 1).padStart(2, '0')}</span><em className="not-italic font-semibold text-[#886100] dark:text-[#A87A07]">{hw.year}</em></div>
            <h3 className="mt-2 text-base font-semibold leading-snug">{hw.full}</h3>
            <p className="mt-2 hidden text-[12.5px] leading-6 text-[#4A4D57] dark:text-neutral-300 md:block">{hw.desc}</p>
            <div className="mt-3 grid grid-cols-3 gap-1.5 font-mono">
              {[c.warm, c.agency, c.linger].map((lab, i) => (
                <div key={lab} className="rounded-[9px] bg-black/[0.04] px-2 py-1.5 text-[10px] text-[#656870] dark:text-[#A4A6AD] dark:bg-white/[0.06]">{lab}<b className="block text-[12px] text-[#14161B] dark:text-white">{hw.v[i] > 0 ? '+' : ''}{hw.v[i].toFixed(2)}</b></div>
              ))}
            </div>
            <p className="mt-3 text-[11.5px] font-semibold">{c.click} <span className="font-normal text-[#656870] dark:text-[#A4A6AD]">{hw.words.join(' / ')}</span></p>
          </div>
        ) : null}

        {/* 签名标签 */}
        {works.map((w, i) => (
          <div key={w.id} ref={(el) => { labelRefs.current[i] = el }} className="pointer-events-none absolute left-0 top-0 whitespace-nowrap text-center opacity-0">
            <span className="font-mono text-[9.5px] text-[#656870] dark:text-[#A4A6AD]">{String(i + 1).padStart(2, '0')} · {w.year}</span>
            <b className="block text-[11px] font-semibold md:text-[12px]">{w.title}</b>
            <small className="block text-[10px] tracking-[0.06em] text-[#886100] dark:text-[#EEAF1C]">{w.words.slice(0, 2).join(' · ')}</small>
          </div>
        ))}

        {/* SD 面板 */}
        <aside ref={panelRef} className={`glass absolute bottom-16 left-3 right-3 rounded-[22px] p-4 transition-opacity duration-500 md:bottom-auto md:left-auto md:right-[max(20px,calc(50%-36rem))] md:top-1/2 md:w-[280px] md:-translate-y-1/2 md:p-5 ${morph > 0.45 ? 'opacity-100' : 'pointer-events-none opacity-0'}`}>
          <p className="font-mono text-[10px] tracking-[0.2em] text-[#656870] dark:text-[#9A9CA3]">{c.panelEyebrow}</p>
          <h3 className="mt-1.5 hidden text-[15px] font-semibold md:block">{c.panelTitle}</h3>
          <p className="mt-1 hidden text-[11.5px] leading-5 text-[#656870] dark:text-[#9A9CA3] md:block">{c.panelSub}</p>
          <button type="button" onClick={toggleSound} aria-pressed={sound !== 'off'} aria-label={sound === 'off' ? c.snd.listen : sound === 'arming' ? c.snd.cancel : c.snd.off}
            title={sound === 'off' ? c.snd.listen : sound === 'arming' ? c.snd.cancel : c.snd.off} className={`absolute right-16 top-3 flex items-center gap-2 rounded-full px-3 py-2 text-[11px] font-semibold transition-colors md:static md:mt-3 md:px-3 md:py-1.5 ${sound === 'on' ? 'bg-[#EEAF1C]/15 text-[#8A6405] dark:text-[#EEAF1C]' : 'bg-black/[0.05] dark:bg-white/10'}`}>
            <span className="flex h-3 items-end gap-[2px]" aria-hidden>
              {[0.55, 1, 0.75].map((h, i) => (
                <i key={i} ref={(el) => { barRefs.current[i] = el }} className={`w-[2px] rounded-full transition-[height] duration-75 ${sound === 'on' ? 'bg-[#EEAF1C]' : 'bg-[#14161B] dark:bg-white'}`} style={{ height: `${h * 100}%` }} />
              ))}
            </span>
            <span className="hidden md:inline">{sound === 'on' ? c.snd.off : sound === 'loading' ? c.snd.loading : sound === 'arming' ? c.snd.cancel : c.snd.listen}</span>
          </button>
          {sound === 'on' && (
            <p className={`mt-2 text-[11px] leading-5 text-[#656870] dark:text-[#9A9CA3] ${panelOpen ? 'block' : 'hidden md:block'}`}>
              <b className="font-semibold text-[#14161B] dark:text-white">{piece.name[language]}</b> <span className="text-[#886100] dark:text-[#EEAF1C]">{piece.mood[language]}</span><br />
              <span className="text-[9.5px] leading-4 opacity-80">{c.snd.credit}</span>
            </p>
          )}
          <button type="button" aria-expanded={panelOpen} aria-label={{ zh: panelOpen ? '收起感性设置' : '展开感性设置', ja: panelOpen ? '感性設定を閉じる' : '感性設定を開く', en: panelOpen ? 'Collapse Kansei settings' : 'Expand Kansei settings' }[language]} onClick={() => setPanelOpen((o) => !o)} className="absolute right-4 top-3.5 rounded-full bg-black/[0.05] px-3 py-1 text-[11px] font-medium dark:bg-white/10 md:hidden">{panelOpen ? '−' : '+'}</button>
          {c.poles.map(([l, r], i) => (
            <label key={l} className={`mt-3 md:mt-4 ${panelOpen ? 'block' : 'hidden md:block'}`}>
              <span className="flex justify-between text-[11.5px] font-semibold"><span>{l}</span><span className="text-[#886100] dark:text-[#EEAF1C]">{r}</span></span>
              <input type="range" min={-100} max={100} defaultValue={0} onInput={(e) => onSlide(i, Number((e.target as HTMLInputElement).value) / 100)}
                className="mt-1 h-5 w-full cursor-ew-resize appearance-none bg-transparent [&::-webkit-slider-runnable-track]:h-px [&::-webkit-slider-runnable-track]:bg-black/20 dark:[&::-webkit-slider-runnable-track]:bg-white/25 [&::-webkit-slider-thumb]:-mt-[7px] [&::-webkit-slider-thumb]:size-[15px] [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:rounded-full [&::-webkit-slider-thumb]:border-[4px] [&::-webkit-slider-thumb]:border-white [&::-webkit-slider-thumb]:bg-[#EEAF1C] [&::-webkit-slider-thumb]:shadow-[0_0_0_0.5px_rgba(20,22,27,0.3),0_2px_6px_rgba(20,22,27,0.15)]" />
              <span className="hidden justify-between font-mono text-[10px] text-[#656870] dark:text-[#A4A6AD] md:flex"><span>{c.enc[i]}</span><span>{encs[i]}</span></span>
            </label>
          ))}
          <div className="mt-3 border-t border-black/[0.08] pt-3 text-[12px] leading-6 dark:border-white/10 md:mt-4 md:pt-4">
            {nearest ? (
              <>
                <span className="hidden md:inline">{c.youDone}</span>
                <span className="flex items-baseline justify-between"><strong className="text-[15px]">{works[nearest.i].title}</strong><span className="text-[22px] font-light tabular-nums">{nearest.pct}%</span></span>
                <Link href={works[nearest.i].href} className="mt-1 inline-block text-[12px] font-semibold text-[#14161B] no-underline decoration-[#EEAF1C] dark:text-white" style={{ textDecorationLine: 'underline' }}>{c.go}</Link>
              </>
            ) : <span className="text-[#656870] dark:text-[#9A9CA3]">{c.youIdle}</span>}
          </div>
        </aside>

        <div className={`pointer-events-none absolute bottom-7 right-[max(20px,calc(50%-36rem))] hidden text-right text-[10.5px] leading-5 text-[#656870] dark:text-[#9A9CA3] transition-opacity duration-500 md:block ${morph > 0.6 ? 'opacity-100' : 'opacity-0'}`}>
          <b className="font-semibold text-[#14161B] dark:text-white">{c.legendTitle}</b><br />{c.legend}<br />{c.legend2}
        </div>

        {/* 声音预备提示：10 秒倒数 */}
        {(sound === 'arming' || sound === 'loading') && (
          <div role="status" aria-live="polite" className="glass absolute left-1/2 top-[8.5rem] z-20 flex w-[min(360px,calc(100vw-24px))] -translate-x-1/2 items-center gap-4 rounded-[20px] p-4 md:bottom-16 md:top-auto">
            <div className="relative grid size-12 shrink-0 place-items-center">
              <svg viewBox="0 0 48 48" className="absolute inset-0 -rotate-90" aria-hidden>
                <circle cx="24" cy="24" r="21" fill="none" stroke="currentColor" strokeOpacity=".12" strokeWidth="2.5" />
                <circle cx="24" cy="24" r="21" fill="none" stroke="#EEAF1C" strokeWidth="2.5" strokeLinecap="round" strokeDasharray={131.9} strokeDashoffset={131.9 * (1 - (sound === 'loading' ? 0 : count) / 10)} style={{ transition: 'stroke-dashoffset 1s linear' }} />
              </svg>
              <span className="text-[17px] font-semibold tabular-nums">{sound === 'loading' ? '…' : count}</span>
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-[14px] font-medium tracking-[0.01em]">{sound === 'loading' ? c.snd.loading : c.snd.prep.replace('{n}', String(count))}</p>
              <div className="mt-2.5 flex gap-2">
                <button type="button" onClick={() => void startSound()} disabled={sound === 'loading'} className="rounded-full bg-[#14161B] px-3 py-1 text-[11px] font-semibold text-white disabled:opacity-40 dark:bg-white dark:text-[#14161B]">{c.snd.now}</button>
                <button type="button" onClick={cancelSound} className="rounded-full bg-black/[0.06] px-3 py-1 text-[11px] font-semibold dark:bg-white/10">{c.snd.cancel}</button>
              </div>
            </div>
          </div>
        )}

        {/* 进度 */}
        <div className="absolute bottom-6 left-1/2 flex -translate-x-1/2 items-center gap-3 text-[11px] text-[#656870] dark:text-[#9A9CA3]">
          <span className={stage === 0 ? 'font-semibold text-[#14161B] dark:text-white' : ''}>{c.rail[0]}</span>
          <span className="relative h-0.5 w-28 rounded bg-black/10 dark:bg-white/15 md:w-40">
            <i className="absolute inset-y-0 left-0 rounded bg-[#14161B] dark:bg-white" style={{ width: `${morph * 100}%` }} />
            <b className="absolute top-1/2 -ml-[5px] -mt-[5px] size-2.5 rounded-full bg-[#EEAF1C] shadow-[0_0_10px_#EEAF1C]" style={{ left: `${morph * 100}%` }} />
          </span>
          <span className={stage > 0 ? 'font-semibold text-[#14161B] dark:text-white' : ''}>{c.rail[1]}</span>
          <a href="#start" className="whitespace-nowrap font-medium text-[#14161B] underline decoration-[#EEAF1C] decoration-2 underline-offset-4 dark:text-white">{c.skip} ↓</a>
        </div>
        {noGL ? <p className="absolute bottom-16 left-1/2 -translate-x-1/2 text-[11px] text-[#656870] dark:text-[#9A9CA3]">{c.nogl}</p> : null}
      </div>
    </section>
  )
}
