'use client'

import Link from 'next/link'
import { useMemo } from 'react'
import { useLanguage } from '../components/language-context'
import { getOrderedPortfolioWorks, workGroups } from '../lib/portfolio-data'
import KanseiField from '../components/kansei-field'

const copy = {
  en: {
    eyebrow: 'Product Manager / Interaction Design · HCI',
    title: 'KONG WEIPENG',
    role: 'I start from a concrete scenario, define the need, make the trade-offs, and build something people can try and test.',
    intro: 'Industrial design graduate, now an HCI master’s student at Sapporo City University. I shipped a WeChat mini program on my own; my master’s research designs and tests a UI that guides who leads an AI conversation.',
    motto: 'Let the machine handle the data; people only need to choose by feel.',
    mottoNote: '2024 · from the last page of my first portfolio',
    sign: 'This is not the end, only the beginning.',
    primary: 'View Works',
    secondary: 'Research Focus',
    status: 'HCI master’s student, Sapporo City University · graduating Mar 2027 · Japanese JLPT N1',
    resume: 'Résumé',
    heroNote: 'Earlier, I built product systems; later, I turned to studying human judgment and feeling.',
    exploreTitle: 'Career Information',
    exploreText: 'Industrial Design B.Eng. and Human Information Design master’s student, seeking product manager / interaction design roles.',
    valueTitle: 'How I Work',
    valueText: 'I first find the moment where people get stuck in a concrete situation, then define the need to solve, and finally build a prototype people can try and compare.',
    selectedWorks: 'Selected Work',
    selectedWorksText: 'Ordered by relevance to the roles I am applying for: five main cases first; explorations, an internship and coursework are folded below.',
    researchLink: 'See six research topics',
    about: 'Background and Skills',
    aboutText: 'Work includes a WeChat mini program taken from survey to release, research on who leads an AI conversation (eye-tracking study under way), and concepts and prototypes for a fridge, home appliances, and a driving HMI. Tools: Figma, Adobe, C4D, Blender, After Effects.',
    contact: 'Contact',
    previousWork: 'Previous work',
    nextWork: 'Next work',
    contactText: 'Open to product manager and interaction design roles in experience-focused products, AI apps, smart hardware and automotive HMI.',
    email: 'littlekeen@outlook.com',
    explore: [
      ['Education', 'Industrial Design B.Eng. / Human Information Design master’s student', '/resume'],
      ['Seeking', 'Product manager / interaction design', '/works'],
      ['Contact', 'Email: littlekeen@outlook.com', '#contact'],
    ],
    process: [
      ['Ask people first', 'in this situation, why did the user stop?'],
      ['Then build the interface', 'put prompts, records, review and the final say where they belong.'],
      ['Finally, watch behavior', 'use comparative prototypes, choice tasks or eye tracking to see whether attention and judgment change.'],
    ],
  },
  ja: {
    eyebrow: 'プロダクトマネージャー / インタラクションデザイン · HCI',
    title: '孔 維鵬',
    role: '具体的な場面から要件を定め、取捨選択し、体験して確かめられるプロダクトにします。',
    intro: '工業デザインの学部を経て、札幌市立大学で HCI を研究中。WeChat ミニプログラムを一人で公開し、修士研究では AI 対話の主導権を導くインターフェースを扱っています。',
    motto: 'データは機械が考えるもの、人は感覚だけで選べばいい。',
    mottoNote: '2024 · 最初のポートフォリオの最終ページより',
    sign: 'これは終わりではない。始まりにすぎない。',
    primary: '作品を見る',
    secondary: '研究を見る',
    status: '札幌市立大学 人間情報デザイン 修士課程 · 2027年3月修了見込み · 日本語能力試験 N1',
    resume: '履歴書',
    heroNote: '前半はプロダクトの仕組みづくり、後半は人の判断と感じ方の研究。',
    exploreTitle: '応募情報',
    exploreText: '工業デザイン学士、人間情報デザイン修士課程在学中。志望はプロダクトマネージャー / インタラクションデザイン。',
    valueTitle: '仕事の進め方',
    valueText: 'まず具体的な場面でユーザーの手が止まる瞬間を見つけ、解くべきニーズを定め、体験して比べられるプロトタイプにします。',
    selectedWorks: '作品',
    selectedWorksText: '志望との関連順に、主な事例 5 つを先に並べました。探索的なコンセプト、インターン、授業課題は下にまとめています。',
    researchLink: '六つの研究テーマを見る',
    about: '背景とスキル',
    aboutText: 'アンケートから公開まで行った WeChat ミニプログラム、視線計測実験を進めている AI 対話の主導権の研究、冷蔵庫・家電・運転 HMI のコンセプトとプロトタイプがあります。Figma、Adobe、C4D、Blender、After Effects を使います。',
    contact: '連絡先',
    previousWork: '前の作品',
    nextWork: '次の作品',
    contactText: 'プロダクトマネージャー、インタラクションデザイン職（体験・AI アプリ・スマートハードウェア・車載 HMI）のご連絡をお待ちしています。',
    email: 'littlekeen@outlook.com',
    explore: [
      ['学歴', '工業デザイン（工学）/ 人間情報デザイン 修士課程在学中', '/resume'],
      ['志望', 'プロダクトマネージャー / インタラクションデザイン', '/works'],
      ['連絡先', 'メール：littlekeen@outlook.com', '#contact'],
    ],
    process: [
      ['まず人に聞く', 'この場面で、ユーザーはなぜ次の行動に進まなかったのか。'],
      ['次に画面をつくる', 'ヒント、記録、振り返り、決定権をそれぞれふさわしい場所に置く。'],
      ['最後に行動を見る', '比較用プロトタイプ、選択課題、視線計測で、注意と判断が変わったかを確かめる。'],
    ],
  },
  zh: {
    eyebrow: '产品经理 / 交互设计 · HCI',
    title: '孔维鹏',
    role: '从具体场景定义需求、做取舍，再做出能体验、能验证的产品。',
    intro: '工业设计本科，札幌市立大学人机交互硕士在读。独立上线了微信小程序，硕士研究做 AI 对话主导权引导界面。',
    motto: '数据交给机器去想，人只凭感觉去选。',
    mottoNote: '2024 · 写在第一本作品集的最后一页',
    sign: '这不是终点，只是开始。',
    primary: '看作品',
    secondary: '看研究课题',
    status: '札幌市立大学 人间情报设计（HCI）硕士 · 预计 2027.03 毕业 · 日语 N1',
    resume: '简历',
    heroNote: '前期做产品系统，后期研究人的判断与感受。',
    exploreTitle: '求职信息',
    exploreText: '工业设计（工科）本科，人间情报设计（人机交互 HCI 方向）硕士在读。求职方向：产品经理 / 交互设计。',
    valueTitle: '我的工作方法',
    valueText: '先在具体场景里找到用户卡住的那一刻，再定义要解决的需求，最后做成能被体验和比较的原型。',
    selectedWorks: '代表项目',
    selectedWorksText: '按求职相关度排序，先列 5 个主案例；探索性概念、实习与课程收在下面。',
    researchLink: '看六个研究课题',
    about: '背景与能力',
    aboutText: '做过从问卷到上线的微信小程序、正在做眼动实验的 AI 对话主导权研究，也有冰箱、家电和驾驶 HMI 的概念与原型。用 Figma、Adobe、C4D、Blender 和 After Effects 做界面、模型与动画。',
    contact: '聊一聊',
    previousWork: '上一个作品',
    nextWork: '下一个作品',
    contactText: '产品经理、交互设计相关岗位（体验型、AI 应用、智能硬件、汽车 HMI）均可联系。',
    email: 'littlekeen@outlook.com',
    explore: [
      ['教育', '工业设计（工科）本科 / 人间情报设计硕士在读', '/resume'],
      ['求职方向', '产品经理 / 交互设计', '/works'],
      ['联系', '邮箱：littlekeen@outlook.com', '#contact'],
    ],
    process: [
      ['先问人', '这个场景里，用户为什么没有继续行动。'],
      ['再做界面', '把提示、记录、回看和决定权放到合适的位置。'],
      ['最后看行为', '用比较原型、选择任务或眼动追踪，看注意和判断有没有变化。'],
    ],
  },
}

/** 首页“代表项目”列表用的一句话简介（完整简介在作品页，这里避免两行截断） */
const homeTeasers: Record<string, Record<string, string>> = {
  zh: {
    'taste-again': '记下每种食物上次吃的日期和自己的周期，找回好久没吃的味道。',
    iiyodomi: '为在日华人设计：卡住时按停顿逐级提示，会议卡点会后转成练习稿。',
    'co-creative-ai-training': '先摆出 AI 对感性词的理解，用户逐项修正或决定由谁判断。',
    'smart-oven-timing': '烤箱界面概念：看预想图双向调节时间与温度；实际预测与控制尚未验证。',
    'fridge-timeline': '在桌面整理时顺手扫码登记，冰箱再用灯光指引放在哪、去哪拿。',
    frametrace: '双手比框换算焦距并对照手机镜头，机位留给后来的人复拍。',
    'transparent-driving-hud': '按法规约束设计三种告知方案并在 VR 中实现，比较哪种让人学会自己看路；真人比较尚未开展。',
    'alive-energy-link': '一圈灯环连起插排、热水壶和微波炉，颜色同步显示功耗与状态。',
    'twin-ring-toothbrush': '刷着的时候就看得到：正在刷的那处牙，对应的一段灯在嘴边闪，刷够变绿。概念与仿真，未做样机。',
    'factory-planning': '用 C4D 效果图和工程师对齐厂区规划，并设计 Logo 与精简 VI。',
    'sapporo-tram': '旧车讲企业的过去、新车讲下一步，为 50 家企业各画一对车身广告。',
    'corporate-vi': '本科企业形象课程作业：图形标志与 43 页 VI 手册。',
  },
  ja: {
    'taste-again': '食べ物ごとに前回の日付と自分の周期を記録し、久しぶりの味を思い出す。',
    iiyodomi: '在日中国人向け。詰まるとポーズの長さに応じて段階的にヒント、会議の詰まりは練習原稿に。',
    'co-creative-ai-training': '感性語を AI がどう解釈したかを先に見せ、項目ごとに修正するか、誰が判断するかを決める。',
    'smart-oven-timing': 'オーブンの画面コンセプト。予測画像と時間・温度を双方向に調整する提案で、予測と制御は未検証。',
    'fridge-timeline': '調理台で整理するついでにスキャン登録。冷蔵庫が光で置き場所と取り出し先を示す。',
    frametrace: '両手の枠を換算焦点距離にしてスマホのレンズと照合。撮影位置は残り、次の人が撮り直せる。',
    'transparent-driving-hud': '法規上の制約を踏まえた 3 つの通知方式を VR に実装し、自分で道路を見る力が育つかを比べる。参加者による比較は未実施。',
    'alive-energy-link': '光のリングで電源タップ・電気ケトル・電子レンジをつなぎ、色で消費電力と状態を示す。',
    'twin-ring-toothbrush': '磨いている最中に見える。いまの歯に対応する光が口もとの柄で点滅し、足りたら緑に。概念とシミュレーションまで。',
    'factory-planning': 'C4D の完成予想図で工場の計画をエンジニアとすり合わせ、ロゴと簡潔な VI も設計。',
    'sapporo-tram': '旧型車に企業の歩み、新型車に次の一歩。50社それぞれに二両の車体広告を提案。',
    'corporate-vi': '学部の CI 課題：シンボルマークと 43 ページの VI マニュアル。',
  },
  en: {
    'taste-again': 'Log when you last ate each food and your own interval; find flavors you have missed.',
    iiyodomi: 'For Chinese speakers in Japan: hints by pause length, and meeting stalls turned into practice scripts.',
    'co-creative-ai-training': 'Show how the AI reads a vague word first; users correct it item by item or decide who judges.',
    'smart-oven-timing': 'An oven interface concept linking a result preview with time and temperature; prediction and control are untested.',
    'fridge-timeline': 'Scan items while sorting at the counter; the fridge then lights up where to put and find them.',
    frametrace: 'Hand-frame to equivalent focal length, checked against your phone; the spot stays for the next person.',
    'transparent-driving-hud': 'Three cue schemes designed around regulatory constraints and built in VR, to compare which helps people learn to watch the road; participant testing has not started.',
    'alive-energy-link': 'One light ring links power strip, kettle and microwave; color shows power use and state.',
    'twin-ring-toothbrush': 'See it while you brush: the light for the place you are on blinks by your mouth, then turns green. Concept and simulation only.',
    'factory-planning': 'C4D renderings to align factory planning with engineers, plus a company logo and compact VI.',
    'sapporo-tram': 'The old car shows a company’s past, the new car its next step: paired wraps for 50 companies.',
    'corporate-vi': 'Undergraduate CI coursework: a symbol mark and a 43-page VI manual.',
  },
}

/** 首屏下方“从哪里看起”：按读者来意给 2–3 个入口（第 10 轮，读者 30 秒走查） */
const RESUME_PDF = '/resume/kong-weipeng-resume-cn.pdf'
const RESUME_PDF_JA = '/resume/kong-weipeng-resume-ja.pdf'
const HMI_PDF = '/resume/kong-weipeng-resume-shenzhen-automotive-hmi-cn.pdf'
const readerPaths: Record<string, { title: string; note: string; more: string; moreNote: string; paths: { who: string; want: string; links: [string, string][] }[] }> = {
  zh: {
    title: '从哪里看起',
    note: '按你的来意，30 秒内找到想看的。',
    more: '另外 7 个项目',
    moreNote: '探索性概念、校地合作、企业实习与课程',
    paths: [
      { who: '招聘 / HR', want: '学历、毕业时间、语言和求职方向，一页看完。', links: [['网页简历', '/resume'], ['下载 PDF 简历（中文）', RESUME_PDF]] },
      { who: '产品经理 / 交互面试官', want: '需求从哪来、怎么取舍、怎么验证：', links: [['好久没吃 · 已上线的小程序', '/works/taste-again'], ['AI 对话主导权 · 硕士研究', '/works/ai-judgement'], ['自我演说家 · Web 原型', '/works/iiyodomi']] },
      { who: '汽车 HMI', want: '法规边界、分心控制与 VR 实验：', links: [['道路注意价值 HMI', '/works/driving-attention'], ['HMI 版 PDF 简历', HMI_PDF]] },
      { who: '设计同行', want: '推导过程、放弃过的方向和界面细节：', links: [['冰箱灯寻', '/works/fridge-timeline'], ['AI 预测图像烤箱', '/works/oven-state-timing'], ['FrameTrace', '/works/frametrace']] },
    ],
  },
  ja: {
    title: 'どこから見るか',
    note: '目的別に、30 秒で目当ての情報へ。',
    more: 'ほか 7 作品',
    moreNote: '探索的なコンセプト、地域連携、企業インターン、授業課題',
    paths: [
      { who: '採用ご担当の方', want: '学歴、修了予定、語学、志望職種を 1 ページで。', links: [['履歴書（Web）', '/resume'], ['履歴書 PDF（日本語版）をダウンロード', RESUME_PDF_JA]] },
      { who: 'PM・UX の面接官の方', want: 'ニーズの根拠、取捨選択、検証の方法：', links: [['好久没吃 · 公開中のミニプログラム', '/works/taste-again'], ['AI 対話の主導権 · 修士研究', '/works/ai-judgement'], ['言い淀み · Web プロトタイプ', '/works/iiyodomi']] },
      { who: '車載 HMI', want: '法規の範囲、注意散漫の抑え方、VR 実験：', links: [['道路への注意に価値を置く HMI', '/works/driving-attention'], ['HMI 版 PDF（中国語）', HMI_PDF]] },
      { who: 'デザイナーの方', want: '検討の過程、捨てた案、画面の細部：', links: [['冷蔵庫ライトナビ', '/works/fridge-timeline'], ['AI 予測画像オーブン', '/works/oven-state-timing'], ['FrameTrace', '/works/frametrace']] },
    ],
  },
  en: {
    title: 'Where to start',
    note: 'Pick what you came for and find a starting point in about 30 seconds.',
    more: 'Seven more projects',
    moreNote: 'Explorations, a university–city project, an internship and coursework',
    paths: [
      { who: 'Recruiters', want: 'Education, graduation date, languages and target roles on one page.', links: [['Web résumé', '/resume'], ['Download PDF (Chinese)', RESUME_PDF]] },
      { who: 'PM / UX interviewers', want: 'Where the need came from, the trade-offs, how it was tested:', links: [['Long Time No Taste · live mini program', '/works/taste-again'], ['Who leads an AI conversation · master’s research', '/works/ai-judgement'], ['Self Speaker · web prototype', '/works/iiyodomi']] },
      { who: 'Automotive HMI', want: 'Regulatory limits, distraction control and the VR study:', links: [['HMI that values attention to the road', '/works/driving-attention'], ['HMI résumé PDF (Chinese)', HMI_PDF]] },
      { who: 'Fellow designers', want: 'How it was worked out, the directions dropped, the interface detail:', links: [['Fridge Light Finder', '/works/fridge-timeline'], ['AI Prediction Oven', '/works/oven-state-timing'], ['FrameTrace', '/works/frametrace']] },
    ],
  },
}

export default function Home() {
  const { language } = useLanguage()
  const t = copy[language]
  const works = useMemo(() => getOrderedPortfolioWorks(language), [language])
  const r = readerPaths[language]
  const mainIds: readonly string[] = workGroups[0].ids
  const mainWorks = works.filter((w) => mainIds.includes(w.id))
  const moreWorks = works.filter((w) => !mainIds.includes(w.id))

  const renderRow = (work: (typeof works)[number], i: number) => (
    <li key={work.title} className="border-b border-black/[0.08] dark:border-white/10">
      <Link href={work.href} className="group grid grid-cols-[28px_minmax(0,1fr)_72px] items-center gap-x-4 gap-y-1 py-5 no-underline md:grid-cols-[36px_minmax(0,1fr)_160px_150px] md:gap-x-6">
        <span className="font-mono text-[12px] tabular-nums text-[#656870] dark:text-[#A4A6AD]">{String(i + 1).padStart(2, '0')}</span>
        <span className="min-w-0">
          <span className="block text-[18px] font-semibold leading-snug text-[#14161B] transition group-hover:text-[#A87A07] dark:text-white">{work.title}</span>
          <span className="mt-1 block text-[14px] leading-6 text-[#656870] dark:text-[#9A9CA3] md:line-clamp-2">{homeTeasers[language]?.[work.id] ?? work.description}</span>
        </span>
        <span className={`col-start-2 font-mono text-[11px] tracking-[0.12em] text-[#656870] dark:text-[#9A9CA3] md:col-start-auto ${/[\u3040-\u9fff\uff00-\uffef]/.test(work.status) ? '' : 'uppercase'}`}>{work.year} · {work.status}</span>
        <span className="col-start-3 row-span-2 row-start-1 self-start overflow-hidden rounded-[8px] bg-[#F7F4EE] ring-1 ring-black/[0.06] md:col-start-auto md:row-span-1 md:row-start-auto md:self-auto md:rounded-[10px] dark:bg-neutral-900">
          {work.image ? <img src={work.cover ?? work.image} alt={work.title} loading="lazy" className="aspect-[16/10] w-full object-cover transition duration-500 group-hover:scale-[1.04]" /> : null}
        </span>
      </Link>
    </li>
  )

  return (
    <main>
      <KanseiField hero={t} />

      <div className="mx-auto max-w-6xl px-5 pb-24 pt-20 md:px-8 md:pt-28">
        {/* 从哪里看起：按读者来意分流 */}
        <section id="start" aria-label={r.title} className="mb-24 grid scroll-mt-24 gap-6 md:grid-cols-[200px_minmax(0,1fr)] md:gap-12">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#886100] dark:text-[#EEAF1C]">{r.title}</p>
            <p className="mt-2 text-[13px] leading-6 text-[#656870] dark:text-[#9A9CA3]">{r.note}</p>
          </div>
          <div className="grid gap-px overflow-hidden rounded-[14px] bg-black/[0.08] ring-1 ring-black/[0.08] dark:bg-white/10 dark:ring-white/10 sm:grid-cols-2">
            {r.paths.map((p) => (
              <div key={p.who} className="bg-[#F6F4EF] p-5 dark:bg-[#141519]">
                <p className="text-[15px] font-semibold text-[#14161B] dark:text-white">{p.who}</p>
                <p className="mt-1 text-[13px] leading-6 text-[#656870] dark:text-[#9A9CA3]">{p.want}</p>
                <ul className="mt-3 grid gap-1.5">
                  {p.links.map(([label, href]) => (
                    <li key={href}>
                      {href.endsWith('.pdf')
                        ? <a href={href} target="_blank" rel="noreferrer" className="text-[14px] font-medium text-[#14161B] no-underline hover:text-[#A87A07] dark:text-white">{label} ↓</a>
                        : <Link href={href} className="text-[14px] font-medium text-[#14161B] no-underline hover:text-[#A87A07] dark:text-white">{label} →</Link>}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>

        {/* 关于 */}
        <section className="grid gap-6 md:grid-cols-[200px_minmax(0,1fr)] md:gap-12">
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#886100] dark:text-[#EEAF1C]">01 · {t.about}</p>
          <div>
            <p className="max-w-[720px] text-[22px] font-medium leading-[1.7] tracking-[-0.01em] md:text-[24px]">{t.aboutText}</p>
            <dl className="mt-10 grid max-w-[880px] gap-6 border-t border-black/[0.1] pt-5 text-[14px] leading-6 dark:border-white/10 sm:grid-cols-3">
              {t.explore.map(([label, description]) => (
                <div key={label}>
                  <dt className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#656870] dark:text-[#A4A6AD]">{label}</dt>
                  <dd className="mt-1.5 text-[#3B3E46] dark:text-neutral-300">{description}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        {/* 方法 */}
        <section className="mt-24 grid gap-6 border-t border-black/[0.08] pt-10 dark:border-white/10 md:grid-cols-[200px_minmax(0,1fr)] md:gap-12">
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#886100] dark:text-[#EEAF1C]">02 · {t.valueTitle}</p>
          <div className="max-w-[720px]">
            <p className="text-[17px] leading-[1.95] text-[#3B3E46] dark:text-neutral-300">{t.valueText}</p>
            <ol className="mt-6 grid gap-3">
              {t.process.map(([title, description], i) => (
                <li key={title} className="grid grid-cols-[28px_1fr] text-[16px] leading-[1.9] text-[#3B3E46] dark:text-neutral-300">
                  <span className="font-mono text-[13px] leading-[1.9rem] text-[#886100] dark:text-[#A87A07]">{i + 1}.</span>
                  <span><b className="font-semibold text-[#14161B] dark:text-white">{title}</b>{language === 'en' ? ' — ' : language === 'ja' ? '：' : '——'}{description}</span>
                </li>
              ))}
            </ol>
            <Link href="/research" className="mt-6 inline-block text-[14px] font-semibold text-[#14161B] dark:text-white">{t.researchLink} →</Link>
          </div>
        </section>

        {/* 作品索引 */}
        <section className="mt-24 grid gap-6 border-t border-black/[0.08] pt-10 dark:border-white/10 md:grid-cols-[200px_minmax(0,1fr)] md:gap-12">
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#886100] dark:text-[#EEAF1C]">03 · {t.selectedWorks}</p>
          <div>
            <p className="max-w-[720px] text-[17px] leading-[1.95] text-[#3B3E46] dark:text-neutral-300">{t.selectedWorksText}</p>
            <ol className="mt-8 border-t border-black/[0.12] dark:border-white/15">
              {mainWorks.map((work, i) => renderRow(work, i))}
            </ol>
            <details className="group/more border-b border-black/[0.08] dark:border-white/10">
              <summary className="flex cursor-pointer list-none items-baseline gap-3 py-5 text-[15px] font-semibold text-[#14161B] dark:text-white [&::-webkit-details-marker]:hidden">
                <span className="font-mono text-[12px] text-[#886100] dark:text-[#A87A07] transition group-open/more:rotate-90">▸</span>
                {r.more}<span className="text-[13px] font-normal text-[#656870] dark:text-[#9A9CA3]">{r.moreNote}</span>
              </summary>
              <ol className="border-t border-black/[0.08] dark:border-white/10">
                {moreWorks.map((work, i) => renderRow(work, mainWorks.length + i))}
              </ol>
            </details>
            <Link href="/works" className="mt-6 inline-block text-[14px] font-semibold text-[#14161B] dark:text-white">{t.primary} →</Link>
          </div>
        </section>

        {/* 联系 */}
        <section id="contact" className="mt-24 grid scroll-mt-28 gap-6 border-t border-black/[0.08] pt-10 dark:border-white/10 md:grid-cols-[200px_minmax(0,1fr)] md:gap-12">
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#886100] dark:text-[#EEAF1C]">04 · {t.contact}</p>
          <div className="max-w-[720px]">
            <p className="text-[17px] leading-[1.95] text-[#3B3E46] dark:text-neutral-300">{t.contactText}</p>
            <a href={`mailto:${t.email}`} className="mt-6 inline-block text-[28px] font-semibold tracking-[-0.01em] text-[#14161B] dark:text-white md:text-[34px]">{t.email}</a>
            <p className="mt-3 text-[14px] text-[#656870] dark:text-[#9A9CA3]">lkdesigner.top</p>
            <div className="mt-12">
              <p className="text-[16px] text-[#3B3E46] dark:text-neutral-300">{t.sign}</p>
              <p className="mt-1.5 font-mono text-[11px] tracking-[0.18em] text-[#656870] dark:text-[#9A9CA3]">MAKE PRODUCTS ALIVE</p>
            </div>
          </div>
        </section>
      </div>
    </main>
  )
}
