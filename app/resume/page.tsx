'use client'

import { useLanguage } from '../../components/language-context'
import { getOrderedPortfolioWorks } from '../../lib/portfolio-data'

const resumeProjectIds = ['taste-again', 'fridge-timeline', 'alive-energy-link', 'smart-oven-timing', 'co-creative-ai-training', 'transparent-driving-hud']


const resumeCopy = {
  en: {
    eyebrow: 'Resume',
    name: 'KONG WEIPENG',
    headline: 'Seeking: Product manager / interaction design (experience, AI apps, smart hardware)',
    graduation: 'Master’s student in Japan | Expected graduation: Apr 2027',
    download: 'Download PDF resume',
    downloadVariants: [['General', '/resume/kong-weipeng-resume-cn.pdf'], ['Smart hardware', '/resume/kong-weipeng-resume-shenzhen-smart-hardware-cn.pdf'], ['Automotive HMI', '/resume/kong-weipeng-resume-shenzhen-automotive-hmi-cn.pdf']],
    collaborationTitle: 'Awards, Conference Presentation, and Collaboration',
    collaboration: ['Second Prize, Sapporo streetcar new-vehicle design proposal competition (2025.12).', 'Presentation at the Japan Society of Kansei Engineering: a user evaluation of cooking with AI-predicted food images (with Koichiro Kakiyama).', 'Advertising value project with the Sapporo City Transportation Promotion Bureau (university–city collaboration): compared the old and new streetcars and proposed a promotion plan for each.'],
    summary: [
      'Industrial design degree, now researching kansei engineering in an HCI master’s program. I start from a concrete scenario, define the need and make trade-offs, then build a prototype people can try and compare.',
      'Built and released the WeChat mini program “Taste Again” on my own: a 57-person survey set the direction, and two simulated first-time-user walkthroughs led to v1.1. My master’s research is an AI co-creation interface that draws out the user’s own judgment, with an eye-tracking study in progress. Other work: an AI image-prediction oven (66-person survey, presented at the Japan Society of Kansei Engineering), a driving HMI, and an MR photography prototype.',
      'I can explain technical principles and research results to engineering, product, design, and content colleagues, and turn research findings and user feedback into interaction flows and design notes.',
    ],
    contact: ['Sapporo, Japan', 'Mobile / WeChat: +86 18475264028', 'Japanese JLPT N1', 'littlekeen@outlook.com', 'lkdesigner.top'],
    sections: {
      profile: 'Profile',
      education: 'Education',
      skills: 'Core Skills',
      methods: 'Research Methods',
      projects: 'Selected Projects',
      focus: 'Research Focus',
    },
    education: [
      { school: 'Sapporo City University', detail: 'Human Information Design (HCI research focus) / Master’s student', meta: 'Apr 2025 - Expected Apr 2027' },
      { school: 'Harbin University of Science and Technology', detail: 'Industrial Design / Bachelor of Engineering', meta: 'Graduated Jul 2023' },
    ],
    skills: ['User scenario analysis', 'Competitor analysis', 'Survey design and analysis', 'Requirement definition and trade-offs', 'Regulations and standards review', 'Interaction flow and UI design', 'Built and released a WeChat mini program with AI', 'VR / MR prototyping (Quest 3)', 'Product form and CMF', 'C4D modeling and rendering', 'Figma / Adobe / Blender / After Effects'],
    methods: ['Surveys and group comparison (47 / 57 / 66 / 106 people)', 'Scenario comparison study', 'Behavior-flow breakdown', 'Prototype comparison', 'Simulated walkthroughs', 'Eye-tracking study and gaze-metric design (in progress)', 'Head-direction logging in VR scenes (study program runs; not yet tested with people)'],
    focus: [
      'Breaking vague impressions like “premium” or “reassuring” into variables I can design and compare.',
      'With AI, sorting out which judgments the system can take and which the user should add.',
      'Looking at one record, one photo, or one trip to the fridge, and turning it into a flow that can repeat.',
    ],
    labels: { role: 'Role', methods: 'Methods', value: 'Value' },
  },
  ja: {
    eyebrow: '履歴書',
    name: '孔 維鵬',
    headline: '志望：プロダクトマネージャー / インタラクションデザイン（体験・AIアプリ・スマートハードウェア）',
    graduation: '日本の修士前期課程在学中 | 2027年4月修了予定',
    download: '履歴書 PDF をダウンロード',
    downloadVariants: [['総合版', '/resume/kong-weipeng-resume-cn.pdf'], ['スマートハードウェア', '/resume/kong-weipeng-resume-shenzhen-smart-hardware-cn.pdf'], ['自動車HMI', '/resume/kong-weipeng-resume-shenzhen-automotive-hmi-cn.pdf']],
    collaborationTitle: '受賞・学会発表・地域連携',
    collaboration: ['札幌市の路面電車新車両デザイン提案募集で二等賞（2025.12）。', '日本感性工学会で発表：「AIによる料理予測画像を活用した操作体験に関するユーザー評価調査」（柿山浩一郎と共著）。', '札幌市交通振興局との広告価値向上プロジェクト（地域連携）：新旧の路面電車の特徴を比べ、プロモーション案を作成。'],
    summary: [
      '工業デザインの学部を経て、HCIの修士課程で感性工学を研究しています。具体的な場面から要件を定め、取捨選択し、体験・比較できるプロトタイプにするのが得意です。',
      'WeChatミニプログラム「好久没吃」を一人で開発・公開しました（57人のアンケートで方向を決め、新規ユーザーを想定した2回のシミュレーションでv1.1に改善）。修士研究では、ユーザー自身の判断を引き出すAI共創インターフェースを扱い、視線計測実験を進めています。ほかにAI予測画像オーブン（66人調査、日本感性工学会で発表）、運転HMI、MR撮影のプロトタイプがあります。',
      '技術の原理や研究結果をエンジニア、企画、デザイン、コンテンツの担当者に説明でき、調査結果やユーザーの声をインタラクションフローと設計メモにまとめられます。',
    ],
    contact: ['札幌、日本', '携帯 / WeChat：+86 18475264028', '日本語能力試験 N1', 'littlekeen@outlook.com', 'lkdesigner.top'],
    sections: {
      profile: 'プロフィール',
      education: '学歴',
      skills: 'スキル',
      methods: '研究方法',
      projects: '代表プロジェクト',
      focus: '研究関心',
    },
    education: [
      { school: '札幌市立大学', detail: '人間情報デザイン（HCI研究）/ 修士課程在学中', meta: '2025.04 入学 - 2027.04 修了予定' },
      { school: 'ハルビン理工大学', detail: '工業デザイン（工学）/ 学士', meta: '2023.07 卒業' },
    ],
    skills: ['利用シーン分析', '競合分析', 'アンケート設計と分析', '要件定義と取捨選択', '法規・規格の整理', 'インタラクションフローとUI設計', 'AIを活用したWeChatミニプログラムの開発・公開', 'VR / MRプロトタイプ（Quest 3）', '製品造形とCMF', 'C4Dモデリング・レンダリング', 'Figma / Adobe / Blender / After Effects'],
    methods: ['アンケートとグループ比較（47 / 57 / 66 / 106人）', 'シナリオ比較調査', '行動フローの分解', '比較プロトタイプ', 'シミュレーションによるウォークスルー', '視線計測実験と指標設計（進行中）', 'VR場面での頭部方向の記録（実験プログラムは動作確認済み、人での実験はこれから）'],
    focus: [
      '「高級感」「安心感」のような曖昧な印象を、デザインして比べられる変数に分ける。',
      'AIと一緒に作るとき、どの判断をシステムに任せ、どこをユーザーが補うかを整理する。',
      '一回の記録、一枚の撮影、一回の取り出しを分解し、繰り返せる行動の流れにする。',
    ],
    labels: { role: '担当', methods: '方法', value: '価値' },
  },
  zh: {
    eyebrow: '简历',
    name: '孔维鹏',
    headline: '求职方向：产品经理 / 交互设计（体验型、AI 应用、智能硬件）',
    graduation: '硕士研究生在读（日本）｜预计 2027.04 毕业',
    download: '下载 PDF 简历',
    downloadVariants: [['通用版', '/resume/kong-weipeng-resume-cn.pdf'], ['智能硬件版', '/resume/kong-weipeng-resume-shenzhen-smart-hardware-cn.pdf'], ['智能汽车 HMI 版', '/resume/kong-weipeng-resume-shenzhen-automotive-hmi-cn.pdf']],
    collaborationTitle: '奖项、学会发表与校地合作',
    collaboration: ['日本札幌市路面电车新车设计方案征集二等奖（2025.12）。', '日本感性工学会发表：「AIによる料理予測画像を活用した操作体験に関するユーザー評価調査」（与柿山浩一郎合著）。', '日本札幌市交通振兴局广告价值提升项目（校地合作）：对比新旧两款电车的特点，做推广方案。'],
    summary: [
      '工业设计本科，现读人机交互（HCI）硕士，研究感性工学。习惯从具体场景定义需求、做取舍，再做出能体验、能比较的原型。',
      '独立完成并上线微信小程序「好久没吃」：57 人问卷定方向，两轮模拟新人走查迭代到 1.1 版。硕士研究做引导用户补充自己判断的 AI 共创界面，眼动实验进行中。另有 AI 预测图像烤箱（66 人问卷、日本感性工学会发表）、驾驶 HMI 和 MR 摄影原型。',
      '能把技术原理和研究结果讲给工程、产品、设计同事听，也能把调研发现和用户反馈整理成交互流程和设计说明。',
    ],
    contact: ['日本札幌', '手机 / 微信（同号）：+86 18475264028', '日语 JLPT N1', 'littlekeen@outlook.com', 'lkdesigner.top'],
    sections: {
      profile: '个人简介',
      education: '教育经历',
      skills: '专业能力与工具',
      methods: '研究方法',
      projects: '代表项目',
      focus: '我关心的事',
    },
    education: [
      { school: '札幌市立大学（日本）', detail: '人间情报设计（人机交互 HCI 方向）/ 硕士研究生在读', meta: '2025.04 入学 - 预计 2027.04 毕业' },
      { school: '哈尔滨理工大学', detail: '工业设计（工科）/ 本科', meta: '2023.07 毕业' },
    ],
    skills: ['用户场景分析', '竞品分析', '问卷设计与分析', '需求定义与取舍', '法规与标准梳理', '交互流程与界面设计', 'AI 辅助开发并上线微信小程序', 'VR / MR 原型（Quest 3）', '产品造型与 CMF', 'C4D 建模渲染', 'Figma / Adobe / Blender / After Effects'],
    methods: ['问卷与分组比较（47 / 57 / 66 / 106 人）', '场景比较调查', '行为流程拆解', '比较原型', '模拟走查', '眼动实验与视线指标设计（进行中）', 'VR 场景中的头部朝向记录（实验程序已跑通，待真人测试）'],
    focus: [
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
              <p className="text-xs font-semibold uppercase tracking-[0.22em] font-mono text-[#A87A07] dark:text-[#EEAF1C]">{t.eyebrow}</p>
              <h1 className="mt-4 text-4xl font-semibold tracking-[-0.015em] text-neutral-950 dark:text-white md:text-6xl">{t.name}</h1>
              <p className="mt-3 text-balance text-base font-semibold text-neutral-950 dark:text-white">{t.graduation}</p>
              <p className="mt-4 text-lg font-medium text-neutral-800 dark:text-neutral-200">{t.headline}</p>
              <p className="mt-5 text-xs font-semibold uppercase tracking-[0.16em] font-mono text-[#A87A07] dark:text-[#EEAF1C]">{t.download}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {t.downloadVariants.map(([label, href]) => (
                  <a key={href} href={href} download className="rounded-2xl border border-[#EEAF1C]/45 bg-[#F6ECD2]/55 px-3 py-2 text-sm font-semibold text-neutral-900 no-underline transition hover:border-[#A87A07] hover:bg-[#F6ECD2] dark:border-white/10 dark:bg-[#0F1013] dark:text-neutral-100">
                    <span aria-hidden="true" className="mr-1.5 text-[#A87A07]">↓</span>{label}<span className="ml-1.5 text-xs font-normal text-neutral-500">PDF</span>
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
                  {item}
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
                      <p className="mt-1 text-xs uppercase tracking-[0.12em] text-neutral-500">{item.meta}</p>
                    </div>
                  ))}
                </div>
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
            </aside>

            <div className="grid gap-10">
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
                <h2 className="text-xl font-semibold">{t.sections.projects}</h2>
                <div className="mt-5 grid gap-8">
                  {selectedWorks.map((work) => (
                    <article key={work.id} className="grid gap-5 border-t border-black/[0.08] pt-5 md:grid-cols-[minmax(0,0.88fr)_minmax(0,1.12fr)] md:items-start">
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
                      <div className="flex flex-wrap items-center gap-3 text-xs uppercase tracking-[0.16em] font-mono text-neutral-500">
                        <span>{work.category}</span>
                        <span>{work.year}</span>
                      </div>
                      <p className="mt-2 text-xs text-neutral-500 dark:text-neutral-400">{work.period}</p>
                      <h3 className="mt-2 text-2xl font-semibold tracking-[-0.015em]">
                        <a href={work.href} className="text-inherit no-underline transition hover:text-[#A87A07]">{work.title}</a>
                      </h3>
                      <p className="mt-2 leading-7 text-neutral-600 dark:text-neutral-300">{work.description}</p>
                      <dl className="mt-4 grid gap-3 text-sm">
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
          </div>
        </div>
      </section>
    </main>
  )
}
