'use client'

import { useLanguage } from '../../components/language-context'
import { getOrderedPortfolioWorks } from '../../lib/portfolio-data'

/** 中文标题在第一个全角冒号处优先断行（日文交给 CSS 的 word-break: auto-phrase） */
function phraseTitle(title: string) {
  const i = title.indexOf('：')
  if (i < 0) return title
  return <><span className="inline-block">{title.slice(0, i + 1)}</span><span className="inline-block">{title.slice(i + 1)}</span></>
}

const resumeProjectIds = ['taste-again', 'fridge-timeline', 'alive-energy-link', 'smart-oven-timing', 'co-creative-ai-training', 'transparent-driving-hud']


const resumeCopy = {
  en: {
    eyebrow: 'Résumé',
    name: 'KONG WEIPENG',
    headline: 'Seeking: Product manager / interaction design (experience-focused products, AI apps, smart hardware, automotive HMI)',
    graduation: 'Master’s student in Japan | Expected graduation: Mar 2027',
    download: 'Download PDF résumé (Japanese or Chinese)',
    downloadVariants: [['Japanese', '/resume/kong-weipeng-resume-ja.pdf'], ['Chinese · General', '/resume/kong-weipeng-resume-cn.pdf'], ['Chinese · Smart hardware', '/resume/kong-weipeng-resume-shenzhen-smart-hardware-cn.pdf'], ['Chinese · Automotive HMI', '/resume/kong-weipeng-resume-shenzhen-automotive-hmi-cn.pdf']],
    collaborationTitle: 'Awards, Conference Presentation, and Collaboration',
    collaboration: ['Excellence Award and Honorable Mention, Sapporo streetcar Sirius Monochrome Wrapping Contest, general category (Dec 2025).', 'Presentation at the Japan Society of Kansei Engineering, Hokkaido Branch, Kansei Forum Sapporo 2025 (February 2025): a user evaluation of cooking with AI-predicted food images (with Koichiro Kakiyama).', 'Sapporo streetcar advertising (university–city collaboration): the old car tells where a company began, the new car its next step; I drew a proposal for each of 50 companies. Background and support from Sapporo-shi Kotsu Jigyo Shinko Kosha, the foundation that runs Sapporo’s streetcars.'],
    summary: [
      'Industrial design degree, now researching kansei engineering in an HCI master’s program. I start from a concrete scenario, define the need and make trade-offs, then build a prototype people can try and compare.',
      'Built and released the WeChat mini program “Long Time No Taste” on my own, from user research to launch. My master’s research designs a UI that shows how the AI read the user’s words and lets the user decide who leads, with an eye-tracking study in progress. Other work includes an AI Prediction Oven (presented at Kansei Forum Sapporo 2025, Japan Society of Kansei Engineering, Hokkaido Branch), a driving HMI, and an MR photography prototype.',
      'I can explain technical principles and research results to engineering, product and design colleagues, and turn research findings and user feedback into interaction flows and design notes.',
    ],
    contact: ['Sapporo, Japan', 'Japanese JLPT N1', 'littlekeen@outlook.com', 'lkdesigner.top'],
    languagesTitle: "Languages",
    languages: [["Japanese", "JLPT N1 (passed, Sep 2024)"], ["English", "TOEIC Listening & Reading IP Test (online): 785 (May 2024)"], ["Chinese", "Native"]],
    sections: {
      profile: 'Profile',
      education: 'Education',
      skills: 'Core Skills',
      methods: 'Research Methods',
      projects: 'Selected Projects',
      focus: 'What I care about',
    },
    education: [
      { school: 'Sapporo City University', detail: 'Human Information Design (HCI research focus) / Master’s student', meta: 'Apr 2025 – Mar 2027 (expected)' },
      { school: 'Research Student (Japan)', detail: 'Non-degree research student before entering the master’s program', meta: 'Until Mar 2025' },
      { school: 'Harbin University of Science and Technology', detail: 'Industrial Design / Bachelor of Engineering', meta: 'Graduated Jul 2023' },
    ],
    skills: ['User scenario analysis', 'Competitor analysis', 'Survey design and analysis', 'Requirement definition and trade-offs', 'Regulations and standards review', 'Interaction flow and UI design', 'AI-assisted development and release of a WeChat mini program', 'VR / MR prototyping (Quest 3)', 'Product form and CMF', 'C4D modeling and rendering', 'Figma / Adobe / Blender / After Effects'],
    methods: ['Questionnaire surveys and statistical analysis', 'Scenario-based comparative survey', 'Task-flow analysis', 'Comparative prototype evaluation', 'Cognitive walkthrough', 'Eye-tracking experiment (in progress)', 'VR driving-simulation experiment (program built, recruiting next)'],
    focus: [
      'Breaking vague impressions like “premium” or “reassuring” into variables I can design and compare.',
      'When working with AI, sorting out first which judgments the system can take and which the user has to add.',
      'In reminders and assistive interfaces: when help appears, how far it goes, and how to turn it off.',
      'Looking at one record, one photo, or one trip to the fridge, and turning it into a flow that can repeat.',
    ],
    labels: { role: 'Role', methods: 'Methods', value: 'Design solution' },
  },
  ja: {
    eyebrow: '履歴書',
    name: '孔 維鵬',
    headline: '希望職種：プロダクトマネージャー / インタラクションデザイン（体験重視のプロダクト・AIアプリ・スマートハードウェア・車載HMI）',
    graduation: '日本の大学院 修士課程在学中｜2027年3月修了見込み',
    download: '履歴書 PDF をダウンロード',
    downloadVariants: [['日本語版', '/resume/kong-weipeng-resume-ja.pdf'], ['中国語・総合版', '/resume/kong-weipeng-resume-cn.pdf'], ['中国語・スマートハードウェア', '/resume/kong-weipeng-resume-shenzhen-smart-hardware-cn.pdf'], ['中国語・自動車HMI', '/resume/kong-weipeng-resume-shenzhen-automotive-hmi-cn.pdf']],
    collaborationTitle: '受賞・学会発表・地域連携',
    collaboration: ['札幌市電 低床車両シリウス モノクロラッピングコンテスト（一般部門）優秀賞・佳作（2025年12月）。', '感性フォーラム札幌2025（日本感性工学会 北海道支部、2025年2月）で発表：「AIによる料理予測画像を活用した操作体験に関するユーザー評価調査」（柿山浩一郎と共著）。', '札幌市電の車体広告デザイン（地域連携）：旧型車に企業の歩み、新型車に次の一歩を描き、50社それぞれに提案を制作（背景情報の提供・協力：一般財団法人 札幌市交通事業振興公社）。'],
    summary: [
      '工業デザインの学部を経て、HCIの修士課程で感性工学を研究しています。具体的な場面から要件を定め、取捨選択し、体験・比較できるプロトタイプにするのが得意です。',
      'WeChatミニプログラム「好久没吃」を、ユーザー調査から公開まで一人で手がけました。修士研究では、AIの解釈を見せ、誰が主導するかをユーザーが決めるAI対話インターフェースを扱い、視線計測実験を進めています。ほかにAI予測画像オーブン（日本感性工学会 北海道支部「感性フォーラム札幌2025」で発表）、運転HMI、MR撮影のプロトタイプがあります。',
      '技術の原理や研究結果をエンジニア、プロダクト企画、デザインの担当者に説明でき、調査結果やユーザーの声をインタラクションフローと設計メモにまとめられます。',
    ],
    contact: ['北海道札幌市在住', '日本語能力試験 N1', 'littlekeen@outlook.com', 'lkdesigner.top'],
    languagesTitle: "語学",
    languages: [["日本語", "日本語能力試験（JLPT）N1 合格（2024年9月）"], ["英語", "TOEIC Listening & Reading IPテスト（オンライン）785点（2024年5月）"], ["中国語", "母語"]],
    sections: {
      profile: 'プロフィール',
      education: '学歴',
      skills: 'スキル',
      methods: '研究方法',
      projects: '代表プロジェクト',
      focus: '関心のあること',
    },
    education: [
      { school: '札幌市立大学', detail: '人間情報デザイン（HCI研究）/ 修士課程在学中', meta: '2025年4月 入学 ― 2027年3月 修了見込み' },
      { school: '研究生（日本）', detail: '修士課程入学前の研究生', meta: '2025年3月まで' },
      { school: 'ハルビン理工大学', detail: '工業デザイン（工学）/ 学士', meta: '2023年7月 卒業' },
    ],
    skills: ['利用シーン分析', '競合分析', 'アンケート設計と分析', '要件定義と取捨選択', '法規・規格の整理', 'インタラクションフローとUI設計', 'AIを活用したWeChatミニプログラムの開発・公開', 'VR / MRプロトタイプ（Quest 3）', '製品造形とCMF', 'C4Dモデリング・レンダリング', 'Figma / Adobe / Blender / After Effects'],
    methods: ['アンケート調査と統計分析', 'シナリオ比較調査', 'タスクフロー分析', 'プロトタイプ比較評価', '認知的ウォークスルー', '視線計測実験（実施中）', 'VR運転シミュレーション実験（プログラム完成、参加者募集前）'],
    focus: [
      '「高級感」「安心感」のような曖昧な印象を、デザインして比べられる変数に分ける。',
      'AIと一緒に作業するとき、どの判断をシステムに任せ、どこをユーザーが補うかを先に切り分ける。',
      '通知や支援のUIでは、助けがいつ現れ、どこまで踏み込み、どうやって消せるかを最も重視する。',
      '一回の記録、一枚の撮影、一回の取り出しを分解し、繰り返せる行動の流れにする。',
    ],
    labels: { role: '担当', methods: '方法', value: '設計案' },
  },
  zh: {
    eyebrow: '简历',
    name: '孔维鹏',
    headline: '求职方向：产品经理 / 交互设计（体验型、AI 应用、智能硬件、汽车 HMI）',
    graduation: '硕士研究生在读（日本）｜预计 2027.03 毕业',
    download: '下载 PDF 简历',
    downloadVariants: [['日文版', '/resume/kong-weipeng-resume-ja.pdf'], ['通用版', '/resume/kong-weipeng-resume-cn.pdf'], ['智能硬件版', '/resume/kong-weipeng-resume-shenzhen-smart-hardware-cn.pdf'], ['智能汽车 HMI 版', '/resume/kong-weipeng-resume-shenzhen-automotive-hmi-cn.pdf']],
    collaborationTitle: '奖项、学会发表与校地合作',
    collaboration: ['札幌市电低地板车 Sirius 单色涂装比赛（一般部门）优秀奖、佳作（2025.12）。', '感性フォーラム札幌2025（日本感性工学会北海道支部，2025 年 2 月）发表：「AIによる料理予測画像を活用した操作体験に関するユーザー評価調査」（与柿山浩一郎合著）。', '札幌市电车身广告设计（校地合作）：让旧车讲企业的过去、新车讲下一步，为 50 家企业逐一绘制提案。一般财团法人札幌市交通事业振兴公社（札幌市交通事業振興公社）提供背景与协助。'],
    summary: [
      '工业设计本科，现读人机交互（HCI）硕士，研究感性工学。习惯从具体场景定义需求、做取舍，再做出能体验、能比较的原型。',
      '独立完成微信小程序「好久没吃」，从用户调研到上线。硕士研究做让用户看见 AI 的理解、再决定由谁主导的 AI 对话界面，眼动实验进行中。另有 AI 预测图像烤箱（在日本感性工学会北海道支部“感性フォーラム札幌2025”发表）、驾驶 HMI 和 MR 摄影原型。',
      '能把技术原理和研究结果讲给工程、产品、设计同事听，也能把调研发现和用户反馈整理成交互流程和设计说明。',
    ],
    contact: ['日本札幌', '日语 JLPT N1', 'littlekeen@outlook.com', 'lkdesigner.top'],
    languagesTitle: "语言",
    languages: [["日语", "日本语能力测试（JLPT）N1 合格（2024 年 9 月）"], ["英语", "TOEIC Listening & Reading IP 考试（线上）785 分（2024 年 5 月）"], ["中文", "母语"]],
    sections: {
      profile: '个人简介',
      education: '教育经历',
      skills: '专业能力与工具',
      methods: '研究方法',
      projects: '代表项目',
      focus: '我关心的事',
    },
    education: [
      { school: '札幌市立大学（日本）', detail: '人间情报设计（人机交互 HCI 方向）/ 硕士研究生在读', meta: '2025.04 入学 - 预计 2027.03 毕业' },
      { school: '研究生（日本）', detail: '硕士入学前的研究生（日本制度，非学位）', meta: '至 2025.03' },
      { school: '哈尔滨理工大学', detail: '工业设计（工科）/ 本科', meta: '2023.07 毕业' },
    ],
    skills: ['用户场景分析', '竞品分析', '问卷设计与分析', '需求定义与取舍', '法规与标准梳理', '交互流程与界面设计', 'AI 辅助开发并上线微信小程序', 'VR / MR 原型（Quest 3）', '产品造型与 CMF', 'C4D 建模渲染', 'Figma / Adobe / Blender / After Effects'],
    methods: ['问卷调查与统计分析', '情境比较调查', '任务流程分析', '原型对比评估', '认知走查', '眼动追踪实验（进行中）', 'VR 驾驶模拟实验（程序已完成，待招募被试）'],
    focus: [
      '把“高级感”“安心感”这类说不清的印象，拆成能设计、能比较的变量。',
      '和 AI 一起做事时，先分清哪些判断可以交给系统，哪些要用户自己补上。',
      '做提醒和辅助界面，最在意帮助什么时候出现、出现到什么程度、怎么关掉。',
      '看日常产品，习惯把一次记录、一次拍摄或一次取物拆开来看，整理成能反复发生的行为流程。',
    ],
    labels: { role: '个人工作', methods: '研究方法', value: '设计方案' },
  },
}

export default function ResumePage() {
  const { language } = useLanguage()
  const t = resumeCopy[language]
  const works = getOrderedPortfolioWorks(language)
  const selectedWorks = works.filter((work) => resumeProjectIds.includes(work.id))

  return (
    <main className="bg-transparent dark:bg-[#0F1013]">
      <section className="mx-auto max-w-5xl px-5 py-12 md:px-8 md:py-16">
        <div className="rounded-2xl border border-black/[0.08] bg-white/60 backdrop-blur-xl p-6 shadow-sm shadow-black/[0.06] dark:border-white/10 dark:bg-neutral-900 md:p-10">
          <header className="grid gap-8 border-b border-black/[0.08] pb-8 md:grid-cols-[1fr_auto] md:items-start">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.22em] font-mono text-[#886100] dark:text-[#EEAF1C]">{t.eyebrow}</p>
              <h1 className="mt-4 text-4xl font-semibold tracking-[-0.015em] text-neutral-950 dark:text-white md:text-6xl">{t.name}</h1>
              <p className="mt-3 text-balance text-base font-semibold text-neutral-950 dark:text-white">{t.graduation}</p>
              <p className="mt-4 text-lg font-medium text-neutral-800 dark:text-neutral-200">{t.headline}</p>
              <p className="mt-5 text-xs font-semibold uppercase tracking-[0.16em] font-mono text-[#886100] dark:text-[#EEAF1C]">{t.download}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {t.downloadVariants.map(([label, href]) => (
                  <a key={href} href={href} download className="rounded-2xl border border-[#EEAF1C]/45 bg-[#F6ECD2]/55 px-3 py-2 text-sm font-semibold text-neutral-900 no-underline transition hover:border-[#A87A07] hover:bg-[#F6ECD2] dark:border-white/10 dark:bg-[#0F1013] dark:text-neutral-100">
                    <span aria-hidden="true" className="mr-1.5 text-[#886100] dark:text-[#A87A07]">↓</span>{label}<span className="ml-1.5 text-xs font-normal text-neutral-600 dark:text-neutral-400">PDF</span>
                  </a>
                ))}
              </div>
              <div className="mt-5 max-w-3xl space-y-3 leading-8 text-neutral-600 dark:text-neutral-300">
                {t.summary.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}
              </div>
            </div>
            <ul className="grid gap-2 text-sm text-neutral-600 dark:text-neutral-300">
              {t.contact.map((item) => (
                <li key={item} className="rounded-2xl border border-black/[0.08] bg-[#F6ECD2]/45 px-3 py-2 dark:border-white/10 dark:bg-[#0F1013]">
                  {item.includes('@') ? <a href={`mailto:${item}`} className="underline-offset-4 hover:underline">{item}</a> : item}
                </li>
              ))}
            </ul>
          </header>

          <div className="mt-8 grid gap-10 lg:grid-cols-[0.72fr_1.28fr]">
            <aside className="grid content-start gap-8">
              <section>
                <h2 className="text-lg font-semibold">{t.sections.education}</h2>
                <div className="mt-4 grid gap-5">
                  {t.education.map((item) => (
                    <div key={item.school} className="border-t border-black/[0.08] pt-4">
                      <h3 className="font-semibold text-neutral-950 dark:text-white">{item.school}</h3>
                      <p className="mt-1 text-sm text-neutral-600 dark:text-neutral-300">{item.detail}</p>
                      <p className="mt-1 text-xs uppercase tracking-[0.12em] text-neutral-600 dark:text-neutral-400">{item.meta}</p>
                    </div>
                  ))}
                </div>
              </section>

              <section>
                <h2 className="text-lg font-semibold">{t.languagesTitle}</h2>
                <dl className="mt-4 grid gap-2 text-sm leading-6 text-neutral-600 dark:text-neutral-300">
                  {t.languages.map(([k, v]) => (
                    <div key={k} className="grid grid-cols-[4.5rem_1fr] gap-3 border-t border-black/[0.08] pt-2">
                      <dt className="font-semibold text-neutral-900 dark:text-neutral-100">{k}</dt>
                      <dd>{v}</dd>
                    </div>
                  ))}
                </dl>
              </section>

              <section>
                <h2 className="text-lg font-semibold">{t.sections.skills}</h2>
                <div className="mt-4 flex flex-wrap gap-2">
                  {t.skills.map((skill) => (
                    <span key={skill} className="rounded-2xl border border-black/[0.08] bg-[#F6ECD2]/60 px-3 py-2 text-sm text-neutral-800 dark:border-white/10 dark:bg-[#0F1013] dark:text-neutral-300">
                      {skill}
                    </span>
                  ))}
                </div>
              </section>

            </aside>

            <div className="grid content-start gap-10">
              <section>
                <h2 className="text-xl font-semibold">{t.sections.focus}</h2>
                <ul className="mt-4 grid gap-3">
                  {t.focus.map((item) => (
                    <li key={item} className="rounded-2xl border border-black/[0.08] bg-white/40 backdrop-blur-xl px-4 py-3 leading-7 text-neutral-700 dark:border-white/10 dark:bg-[#0F1013] dark:text-neutral-300">
                      {item}
                    </li>
                  ))}
                </ul>
              </section>

              <section>
                <h2 className="text-lg font-semibold">{t.sections.methods}</h2>
                <ul className="mt-4 grid gap-2 text-sm leading-6 text-neutral-600 dark:text-neutral-300">
                  {t.methods.map((method) => (
                    <li key={method} className="border-t border-black/[0.08] pt-2">{method}</li>
                  ))}
                </ul>
              </section>
              <section>
                <h2 className="text-lg font-semibold">{t.collaborationTitle}</h2>
                <ul className="mt-4 grid gap-3 text-sm leading-6 text-neutral-600 dark:text-neutral-300">
                  {t.collaboration.map((item) => <li key={item} className="border-t border-black/[0.08] pt-3">{item}</li>)}
                </ul>
              </section>
            </div>
          </div>

          <section className="mt-10 border-t border-black/[0.08] pt-8 dark:border-white/10">
            <h2 className="text-xl font-semibold">{t.sections.projects}</h2>
            <div className="mt-5 grid gap-8">
              {selectedWorks.map((work) => (
                <article key={work.id} className="grid gap-5 border-t border-black/[0.08] pt-5 md:grid-cols-[minmax(0,0.7fr)_minmax(0,1.3fr)] md:items-start md:gap-8">
                  <a
                    href={work.href}
                    className="block overflow-hidden rounded-2xl border border-black/[0.08] bg-[#F3F0EA] no-underline transition hover:border-[#A87A07] dark:border-white/10"
                    aria-label={work.title}
                  >
                    <img
                      src={work.cover ?? work.image}
                      alt={work.title}
                      className="aspect-[16/10] h-full w-full object-cover transition duration-500 hover:scale-[1.02]"
                      loading="lazy"
                    />
                  </a>
                  <div>
                  <div className={`flex items-baseline justify-between gap-3 text-xs tracking-[0.16em] font-mono text-neutral-600 dark:text-neutral-400 ${/[\u3040-\u9fff\uff00-\uffef]/.test(work.category) ? '' : 'uppercase'}`}>
                    <span>{work.category}</span>
                    {work.period?.startsWith(work.year) ? null : <span className="shrink-0">{work.year}</span>}
                  </div>
                  <p className="mt-2 text-xs text-neutral-600 dark:text-neutral-400">{work.period}</p>
                  <h3 className="mt-2 text-2xl font-semibold tracking-[-0.015em]">
                    <a href={work.href} className="text-inherit no-underline transition hover:text-[#A87A07]">{language === 'zh' ? phraseTitle(work.title) : work.title}</a>
                  </h3>
                  <p className="mt-2 leading-7 text-neutral-600 dark:text-neutral-300">{work.description}</p>
                  <dl className="mt-4 grid gap-3 text-sm lg:grid-cols-3 lg:gap-5">
                    <div>
                      <dt className="font-semibold text-neutral-950 dark:text-white">{t.labels.role}</dt>
                      <dd className="mt-1 text-neutral-600 dark:text-neutral-300">{work.role}</dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-neutral-950 dark:text-white">{t.labels.methods}</dt>
                      <dd className="mt-1 text-neutral-600 dark:text-neutral-300">{work.methods}</dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-neutral-950 dark:text-white">{t.labels.value}</dt>
                      <dd className="mt-1 text-neutral-600 dark:text-neutral-300">{work.outcomes[0]}</dd>
                    </div>
                  </dl>
                  </div>
                </article>
              ))}
            </div>
          </section>
        </div>
      </section>
    </main>
  )
}
