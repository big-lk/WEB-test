'use client'

import Link from 'next/link'
import { useLanguage } from '../../components/language-context'

type Topic = { project: string; href: string; question: string; text: string; methods: string[]; stage: string }

const copy: Record<'en' | 'ja' | 'zh', {
  eyebrow: string
  title: string
  intro: string
  topicsTitle: string
  methodLabel: string
  stageLabel: string
  viewCase: string
  topics: Topic[]
  boundaryTitle: string
  boundary: string
  earlyTitle: string
  early: string
  timelineLink: string
}> = {
  en: {
    eyebrow: 'Research topics',
    title: 'Turning feelings people can’t quite explain into variables I can design and compare',
    intro: 'For me, kansei engineering means finding the designable difference inside a vague feeling: where people feel unsure, where a cue is too intrusive, where a reminder helps, and where the decision should stay with the user. Each topic below sits inside a real project and states how far it has gone.',
    topicsTitle: 'Six topics',
    methodLabel: 'Methods',
    stageLabel: 'Stage',
    viewCase: 'View case',
    topics: [
      { project: 'Long Time No Taste', href: '/works/taste-again', question: 'Why do foods we like get forgotten?', text: 'When deciding what to eat, people only recall the last few meals. How often someone wants a food differs from person to person, so a long-term record builds a personal eating cycle that can also be searched at any time.', methods: ['57-person concept survey', 'Behavior-loop design', 'WeChat mini program'], stage: 'MVP live · no usage data yet' },
      { project: 'Self Speaker', href: '/works/iiyodomi', question: 'The gap isn’t vocabulary; it’s the few seconds of “my turn”', text: 'People who read and write well still stall when speaking. Practice uses what you actually need to say, and hints step up with the length of the pause, giving only the help needed.', methods: ['Self-use review', 'Competitor comparison', '200 simulated users'], stage: 'Web prototype (test build) · not yet tested with people' },
      { project: 'AI co-creation', href: '/works/ai-judgement', question: 'How to narrow the gap between a person’s own reading and the AI’s common one', text: 'People read “premium” or “cozy” differently, yet AI generates from the common reading, so results turn ordinary and users cannot see how they were understood. The interface shows the AI’s reading first and prompts users to enter their own judgment for the AI to adjust to.', methods: ['Scenario comparison survey (47 people)', 'Interface scenario study', 'Eye tracking (planned)'], stage: 'Stage 1 survey done · interface study in progress · eye-tracking study planned' },
      { project: 'AI predictive-image oven', href: '/works/oven-state-timing', question: 'People think in results; the machine asks for parameters', text: 'A predicted image of the finished dish replaces time and temperature, so users judge by eye while the oven gets the parameters it needs.', methods: ['Visualizing sensations (color / shape / firmness)', 'AI image generation', 'Interface prototype', '66-person concept survey'], stage: 'Concept + 66-person survey, presented at the Japan Society of Kansei Engineering · not tested on a real oven' },
      { project: 'FrameTrace', href: '/works/frametrace', question: 'At a good spot, where should I stand and which way should I shoot?', text: 'A two-hand frame becomes a focal length matched to the lenses of the phone in hand; after the shot, the spot and frame stay for the next person to line up.', methods: ['106-response concept survey (main analysis N=82)', 'Scenario design', 'Quest 3 and web prototypes'], stage: 'Web prototype runs in the browser · no device or field test yet' },
      { project: 'Driving HMI', href: '/works/driving-attention', question: 'The steadier driver assistance gets, the less drivers watch the road', text: 'The car slows and moves aside early, but drivers do not know why and do not look for themselves. The topic is whether a cue that gives the reason before each precaution leads drivers to look toward such places even without cues, within Chinese display rules.', methods: ['Driving-scenario breakdown', 'Concept images', 'VR test scenes + head-direction logging', 'Regulation review', 'Three-part study and questionnaires (planned)'], stage: 'Three schemes finalized · VR study program run end-to-end with simulated participants; no human participants yet' },
    ],
    boundaryTitle: 'What has and hasn’t been tested',
    boundary: 'Most topics are still at the prototype or concept stage. The pages only describe what has been done; interface comparisons, eye tracking, and field tests are the next steps.',
    earlyTitle: 'Earlier work',
    early: 'The fridge system, ALIVE, and the internship come from an industrial-design lens: product systems, structure, and spatial identity. They are the base these topics grew from.',
    timelineLink: 'See the timeline',
  },
  ja: {
    eyebrow: '研究テーマ',
    title: 'うまく言えない感覚を、デザインし比較できる変数に分ける',
    intro: '私にとって感性工学とは、言葉にしにくい感覚の中からデザインできる違いを見つけることです。どこで自信をなくすか、どこが邪魔になるか、どこで知らせるべきか、どこを本人の判断に残すか。以下の六つのテーマはすべて実際の作品の中にあり、どこまで進んだかを明記しています。',
    topicsTitle: '六つのテーマ',
    methodLabel: '方法',
    stageLabel: '段階',
    viewCase: '事例を見る',
    topics: [
      { project: '好久没吃', href: '/works/taste-again', question: '好きな味はなぜ忘れられてしまうのか', text: '何を食べるか決める時、人は最近食べたものしか思い出せない。食べたくなる周期は人それぞれなので、長期の記録から個人の食の周期をつくり、いつでも探せるようにする。', methods: ['57名のコンセプト調査', '行動ループ設計', 'WeChat ミニプログラム開発'], stage: 'MVP 公開済み・利用データはまだない' },
      { project: '言い淀み', href: '/works/iiyodomi', question: '詰まるのは語彙ではなく、自分の番が来た数秒', text: '読み書きはできるのに、話すと詰まる。練習する文を自分が言いたいことにし、詰まったら間の長さに応じて段階的にヒントを出す。', methods: ['自分の使用の振り返り', '競合比較', '模擬ユーザー200名での検証'], stage: 'Web 試作（テスト版）・実ユーザー未検証' },
      { project: 'AI 共創', href: '/works/ai-judgement', question: '個人の理解と AI の一般的な理解のずれをどう縮めるか', text: '「高級感」「温かみ」の受け取り方は人それぞれだが、AI は一般的な解釈で生成し、結果はありきたりになる。画面でまず AI の解釈を見せ、ユーザー独自の判断を入力するよう促し、AI がそれに合わせて調整する。', methods: ['場面比較調査（47名）', 'UI シナリオ比較', '視線計測（計画）'], stage: '第1段階の調査完了・UI 比較を実施中・視線計測実験を計画中' },
      { project: 'AI 予測画像オーブン', href: '/works/oven-state-timing', question: '人は結果で考え、機械はパラメータを求める', text: '時間と温度の代わりに焼き上がりの予測画像を見せ、ユーザーは見た目で判断し、機械は必要な設定値を得る。', methods: ['感覚の可視化（色・形・硬さ）', 'AI 画像生成', '画面プロトタイプ', '66名のコンセプト調査'], stage: 'コンセプト＋66名調査、日本感性工学会で発表・実機では未検証' },
      { project: 'FrameTrace', href: '/works/frametrace', question: '良い場所に着いても、どこに立ちどちらを撮ればいいか分からない', text: '両手の枠を焦点距離にし、手元のスマホのレンズと照合する。撮影後は立ち位置と枠が残り、後から来た人が重ねて撮れる。', methods: ['106件のコンセプト調査（主分析 N=82）', 'シナリオ設計', 'Quest 3 と Web のプロトタイプ'], stage: 'Web プロトタイプがブラウザで動作・実機と現地テストは未実施' },
      { project: '運転 HMI', href: '/works/driving-attention', question: '運転支援が安定するほど、人は道路を見なくなる', text: '車は早めに減速したり避けたりするが、運転者は理由が分からず、自分から見ることもない。予防動作の前に理由を示す提示によって、提示がなくても手がかりの方向を自分から見るようになるかを、中国の表示規則の範囲で確かめる。', methods: ['運転場面の分解', 'コンセプト図', 'VRテスト場面＋頭部方向の記録', '法規の整理', '3区間の実験と質問紙（計画）'], stage: '3 方式を確定・VR 実験プログラムを模擬参加者で通し済み、実験参加者は未募集' },
    ],
    boundaryTitle: '検証できていること・いないこと',
    boundary: '多くのテーマはまだ試作やコンセプトの段階です。ページには実際に行ったことだけを書き、比較 UI、アイトラッキング、現地テストは次のステップとしています。',
    earlyTitle: '初期の作品',
    early: '冷蔵庫システム、ALIVE、企業インターンは工業デザインの視点（製品システム、構造、空間の識別）による作品で、これらのテーマの土台になっています。',
    timelineLink: '歩みを見る',
  },
  zh: {
    eyebrow: '研究课题',
    title: '从说不清的感受里，找到能设计、能比较的变量',
    intro: '在感性工学里，我关注的是：哪里没把握，哪里太打扰，哪里该提醒，哪里该让用户自己决定。下面六个课题都落在具体作品里，并写明做到了哪一步。',
    topicsTitle: '六个课题',
    methodLabel: '方法',
    stageLabel: '阶段',
    viewCase: '看案例',
    topics: [
      { project: '好久没吃', href: '/works/taste-again', question: '喜欢的味道为什么会被忘掉', text: '决定吃什么时，人往往只想得起最近吃过的几样。每种食物多久想吃一次因人而异，所以用长期记录形成个人的饮食周期，也方便随时查找。', methods: ['57 人概念问卷', '行为流程设计', '微信小程序开发'], stage: 'MVP 已上线 · 还没有使用数据' },
      { project: '自我演说家', href: '/works/iiyodomi', question: '卡住的不是词汇，而是轮到自己说的那几秒', text: '会读会写，开口却卡住。练习材料换成自己要说的话；卡住时按停顿时长逐级给提示，只给需要的那一点帮助。', methods: ['自身使用复盘', '竞品对比', '200 位模拟用户检验'], stage: '网页原型（测试版）· 未做真人测试' },
      { project: 'AI 共创', href: '/works/ai-judgement', question: '个人的理解和 AI 的通用理解，隔阂怎么缩小', text: '每个人对“高级感”“温馨”的理解不同，AI 却按大众理解生成，结果趋于平庸，用户也看不到 AI 是怎么理解的。界面先显示 AI 的理解，引导用户输入自己独特的判断，AI 再据此调整。', methods: ['场景比较调查（47 人）', '界面剧本比较', '眼动追踪（计划）'], stage: '第 1 阶段调查完成 · 界面比较进行中 · 眼动实验计划中' },
      { project: 'AI 预测图像烤箱', href: '/works/oven-state-timing', question: '人想的是结果，机器要的是参数', text: '用烤制成品的预测图代替时间和温度，用户凭眼睛判断，机器由此得到需要的参数。', methods: ['感觉的视觉化（颜色 / 形状 / 软硬）', 'AI 图像生成', '界面原型', '66 人概念调研'], stage: '概念 + 66 人调研，已在日本感性工学会发表 · 未用真实设备测试' },
      { project: 'FrameTrace', href: '/works/frametrace', question: '到了值得拍的地方，却不知道站哪、朝哪拍', text: '双手比出的框换算成焦距，对照手里那台手机的镜头；拍下后机位和取景框留在原地，后来的人对齐复拍。', methods: ['106 份概念问卷（主分析 N=82）', '场景设计', 'Quest 3 与 Web 原型'], stage: 'Web 原型可在浏览器运行 · 尚未真机与实地测试' },
      { project: '驾驶 HMI', href: '/works/driving-attention', question: '辅助驾驶越稳定，人越容易放松观察', text: '车会提前减速、让开，人却不知道为什么，也不会自己去看。研究在预防动作前说明原因的提示，能否让驾驶者在没有提示时也主动看线索位置，同时符合国内显示法规。', methods: ['驾驶场景拆解', '概念图', 'VR 测试场景 + 头部朝向记录', '法规梳理', '三段式实验与问卷（计划）'], stage: '三方案定稿 · VR 实验程序已用模拟被试跑通，尚未招募真人' },
    ],
    boundaryTitle: '验证到哪一步',
    boundary: '多数课题还在雏形或概念阶段。页面只写已经做到的部分；界面比较、眼动和实地测试是下一步。',
    earlyTitle: '前期作品',
    early: '冰箱系统、ALIVE 和企业实习来自工业设计视角：产品系统、结构与空间识别。它们是这些课题的出发点。',
    timelineLink: '看时间线',
  },
}

export default function ResearchPage() {
  const { language } = useLanguage()
  const t = copy[language]

  return (
    <main className="mx-auto max-w-6xl px-5 py-14 md:px-8 md:py-18">
      <p className="text-xs font-semibold uppercase tracking-[0.22em] font-mono text-[#A87A07] dark:text-[#EEAF1C]">{t.eyebrow}</p>
      <h1 className="mt-4 max-w-4xl text-4xl font-semibold tracking-[-0.015em] md:text-6xl">{t.title}</h1>
      <p className="mt-5 max-w-3xl text-lg leading-8 text-neutral-600 dark:text-neutral-300">{t.intro}</p>

      <section className="mt-14">
        <h2 className="text-2xl font-semibold tracking-[-0.015em]">{t.topicsTitle}</h2>
        <div className="mt-6 grid gap-4">
          {t.topics.map((topic, index) => (
            <article key={topic.href} className="grid gap-5 rounded-2xl border border-[#EEAF1C]/32 bg-white/60 backdrop-blur-xl p-5 md:grid-cols-[0.9fr_1.1fr] md:p-6 dark:border-white/10 dark:bg-neutral-900">
              <div>
                <span className="text-sm font-semibold text-[#A87A07] dark:text-[#EEAF1C]">0{index + 1} · {topic.project}</span>
                <h3 className="mt-3 text-xl font-semibold leading-snug">{topic.question}</h3>
                <Link href={topic.href} className="mt-4 inline-block text-sm font-medium text-[#A87A07] no-underline hover:text-neutral-950 dark:text-[#EEAF1C] dark:hover:text-white">{t.viewCase} →</Link>
              </div>
              <div>
                <p className="leading-7 text-neutral-600 dark:text-neutral-300">{topic.text}</p>
                <dl className="mt-4 grid gap-3 text-sm">
                  <div className="grid gap-2 border-t border-black/[0.08] pt-3 md:grid-cols-[4rem_1fr]">
                    <dt className="font-semibold">{t.methodLabel}</dt>
                    <dd className="flex flex-wrap gap-1.5">
                      {topic.methods.map((method) => (
                        <span key={method} className="rounded border border-[#EEAF1C]/40 bg-[#F6ECD2]/55 px-2 py-0.5 text-neutral-700 dark:border-white/10 dark:bg-[#0F1013] dark:text-neutral-300">{method}</span>
                      ))}
                    </dd>
                  </div>
                  <div className="grid gap-2 border-t border-black/[0.08] pt-3 md:grid-cols-[4rem_1fr]">
                    <dt className="font-semibold">{t.stageLabel}</dt>
                    <dd className="text-neutral-600 dark:text-neutral-400">{topic.stage}</dd>
                  </div>
                </dl>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="mt-14 grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-[#EEAF1C]/40 bg-[#F6ECD2]/45 p-5 dark:border-white/10 dark:bg-neutral-900">
          <h2 className="text-lg font-semibold">{t.boundaryTitle}</h2>
          <p className="mt-2 leading-7 text-neutral-600 dark:text-neutral-300">{t.boundary}</p>
        </div>
        <div className="rounded-2xl border border-[#EEAF1C]/32 bg-white/60 backdrop-blur-xl p-5 dark:border-white/10 dark:bg-neutral-900">
          <h2 className="text-lg font-semibold">{t.earlyTitle}</h2>
          <p className="mt-2 leading-7 text-neutral-600 dark:text-neutral-300">{t.early}</p>
          <Link href="/timeline" className="mt-3 inline-block text-sm font-medium text-[#A87A07] no-underline hover:text-neutral-950 dark:text-[#EEAF1C] dark:hover:text-white">{t.timelineLink} →</Link>
        </div>
      </section>
    </main>
  )
}
