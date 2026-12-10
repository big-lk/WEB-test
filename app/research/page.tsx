'use client'

import Link from 'next/link'
import { useLanguage } from '../../components/language-context'

/** 中文大标题在第一个全角逗号处优先断行（日文交给 CSS 的 word-break: auto-phrase） */
function phraseTitle(title: string) {
  const i = title.search(/[，、]/)
  if (i < 0) return title
  return <><span className="inline-block">{title.slice(0, i + 1)}</span><span className="inline-block">{title.slice(i + 1)}</span></>
}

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
      { project: 'Long Time No Taste', href: '/works/taste-again', question: 'Why do foods we like get forgotten?', text: 'When deciding what to eat, people tend to recall only the last few things they ate. How often someone wants a food differs from person to person, so a long-term record builds a personal eating cycle that can also be searched at any time.', methods: ['57-person concept survey', 'Behavior-flow design', 'WeChat mini program'], stage: 'MVP live · task test with 5–8 people in progress · no usage data yet' },
      { project: 'Self Speaker', href: '/works/iiyodomi', question: 'The gap isn’t vocabulary; it’s the few seconds of “my turn”', text: 'People who read and write well still stall when speaking. Practice uses what you actually need to say, and hints step up with the length of the pause, giving only the help needed.', methods: ['Reflection on my own use', 'Competitor comparison', '200 simulated users'], stage: 'Web prototype (beta) · not yet tested with people' },
      { project: 'Who leads an AI conversation', href: '/works/ai-judgement', question: 'When a word like “premium” comes up, who decides what it means: me or the AI?', text: 'People read “premium” or “cozy” differently, yet AI quietly infers a common reading, so results turn ordinary and users cannot see how they were understood. The interface shows the AI’s reading item by item, has users compare it with their own judgment, and lets them decide for each item who leads: themselves, a discussion with the AI, or the AI.', methods: ['Scenario comparison survey (47 people)', 'Interface scenario study', 'Eye tracking (in progress)'], stage: 'Stage 1 survey done · interface study in progress · eye-tracking study in progress' },
      { project: 'AI Prediction Oven', href: '/works/oven-state-timing', question: 'People think in results; the machine asks for parameters', text: 'A predicted image of the finished dish replaces time and temperature, so users judge by eye while the oven gets the parameters it needs.', methods: ['Visualizing sensations (color / shape / firmness)', 'AI image generation', 'Interface prototype', '66-person concept survey'], stage: 'Concept + 66-person survey, presented at the Japan Society of Kansei Engineering, Hokkaido Branch (Kansei Forum Sapporo 2025, Feb 2025) · not tested on a real oven' },
      { project: 'FrameTrace', href: '/works/frametrace', question: 'At a good spot, where should I stand and which way should I shoot?', text: 'A two-hand frame becomes a focal length matched to the lenses of the phone in hand; after the shot, the spot and frame stay for the next person to line up.', methods: ['106-response concept survey (main analysis N=82)', 'Scenario design', 'Quest 3 prototype (simulator only) and web prototype'], stage: 'Web prototype runs in the browser · no device or user test yet' },
      { project: 'HMI That Values Attention to the Road', href: '/works/driving-attention', question: 'The more reliable driver assistance gets, the easier it is to stop watching the road', text: 'Most automated driving aims to let people stop watching the road; this topic goes the other way and asks whether an HMI can make people want to drive themselves. On top of the notices regulations already require, three schemes designed within the same rules are compared in VR (system explanation, attention guidance, a veteran co-driver) to see which one helps people learn to look for themselves.', methods: ['Value-level analysis', 'Three HMI schemes', 'VR test scenes + head-direction logging (gaze once the eye-tracking kit arrives)', 'Regulation review', 'Three-part study and questionnaires (planned)'], stage: 'Three schemes finalized · VR study program run end-to-end with simulated participants; no human participants yet' },
    ],
    boundaryTitle: 'What has and hasn’t been tested',
    boundary: 'Most topics are still at the prototype or concept stage. The pages only describe what has been done; interface comparisons and eye tracking are under way, and field tests are the next step.',
    earlyTitle: 'Earlier work',
    early: 'Fridge Light Finder, ALIVE, and the internship come from an industrial-design lens: product systems, structure, and spatial identity. They are the base these topics grew from.',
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
      { project: '好久没吃', href: '/works/taste-again', question: '好きな味はなぜ忘れられてしまうのか', text: '何を食べるか決めるとき、人は最近食べたものばかり思い浮かべがちだ。食べたくなる周期は人それぞれなので、長期の記録から個人の食の周期をつくり、いつでも探せるようにする。', methods: ['57名のコンセプト調査', '行動フロー設計', 'WeChat ミニプログラム開発'], stage: 'MVP 公開済み・5〜8名のタスクテストを実施中・利用データはまだない' },
      { project: '言い淀み', href: '/works/iiyodomi', question: '詰まる原因は語彙ではなく、自分の番が来たその数秒', text: '読み書きはできるのに、話すと詰まる。練習する文を自分が言いたいことにし、詰まったらポーズの長さに応じて段階的にヒントを出し、必要な分だけ助ける。', methods: ['自分で使ってみた振り返り', '競合比較', '模擬ユーザー200名での検証'], stage: 'Web プロトタイプ（テスト版）・実ユーザーによるテストは未実施' },
      { project: 'AI対話の主導権', href: '/works/ai-judgement', question: '「高級感」の意味を決めるのは自分か、AI か', text: '「高級感」「温かみ」の受け取り方は人それぞれだが、AI は一般的な解釈を黙って推測して生成し、結果はありきたりになる。画面で AI の解釈を項目ごとに見せ、自分の判断と比べたうえで、項目ごとに誰が主導するか（自分で決める・AI と相談・AI に任せる）を選べるようにする。', methods: ['場面比較調査（47名）', 'UI シナリオ比較', '視線計測（実施中）'], stage: '第1段階の調査完了・UI 比較を実施中・視線計測実験を実施中' },
      { project: 'AI 予測画像オーブン', href: '/works/oven-state-timing', question: '人は結果で考え、機械はパラメータを求める', text: '時間と温度の代わりに焼き上がりの予測画像を見せ、ユーザーは見た目で判断し、機械は必要な設定値を得る。', methods: ['感覚の可視化（色・形・硬さ）', 'AI 画像生成', '画面プロトタイプ', '66名のコンセプト調査'], stage: 'コンセプト＋66名調査、感性フォーラム札幌2025（日本感性工学会 北海道支部、2025年2月）で発表・実機では未検証' },
      { project: 'FrameTrace', href: '/works/frametrace', question: '良い場所に着いても、どこに立ちどちらを撮ればいいか分からない', text: '両手の枠を焦点距離にし、手元のスマホのレンズと照合する。撮影後は立ち位置と枠が残り、後から来た人が重ねて撮れる。', methods: ['106件のコンセプト調査（主分析 N=82）', 'シナリオ設計', 'Quest 3 プロトタイプ（シミュレーターのみ）と Web プロトタイプ'], stage: 'Web プロトタイプがブラウザで動作・実機とユーザーテストは未実施' },
      { project: '道路への注意に価値を置くHMI', href: '/works/driving-attention', question: '運転支援が頼もしくなるほど、人は道路を見なくなる', text: '一般的な自動運転は、人が道路に注意を払わなくて済むことを目指す。この課題は逆に、HMI で自分で運転したくなるよう支えられるかを問う。法規が求める知らせ方の上に、同じ法規の範囲で設計した 3案（システムの説明・注意の誘導・ベテラン同乗者）を VR で比べ、どれが自分で道路を見ることにつながるかを確かめる。', methods: ['価値の階層分析', '3案の HMI 設計', 'VRテスト場面＋頭部方向の記録（視線計測キット到着後は視線）', '法規の整理', '3区間の実験と質問紙（計画）'], stage: '3案を確定・VR 実験プログラムを模擬参加者で通し済み、実験参加者は未募集' },
    ],
    boundaryTitle: '検証できていること・いないこと',
    boundary: '多くのテーマはまだ試作やコンセプトの段階です。ページには実際に行ったことだけを書き、UI の比較と視線計測は進行中で、現地テストは次のステップとしています。',
    earlyTitle: '初期の作品',
    early: '冷蔵庫ライトナビ、ALIVE、企業インターンは工業デザインの視点（製品システム、構造、空間の識別）による作品で、これらのテーマの土台になっています。',
    timelineLink: '歩みを見る',
  },
  zh: {
    eyebrow: '研究课题',
    title: '从说不清的感受里，找到能设计、能比较的变量',
    intro: '对我来说，感性工学是从说不清的感受里找出能设计的差别：哪里没把握，哪里太打扰，哪里该提醒，哪里该让用户自己决定。下面六个课题都落在具体作品里，并写明做到了哪一步。',
    topicsTitle: '六个课题',
    methodLabel: '方法',
    stageLabel: '阶段',
    viewCase: '看案例',
    topics: [
      { project: '好久没吃', href: '/works/taste-again', question: '喜欢的味道为什么会被忘掉', text: '决定吃什么时，人往往只想得起最近吃过的几样。每种食物多久想吃一次因人而异，所以用长期记录形成个人的饮食周期，也方便随时查找。', methods: ['57 人概念问卷', '行为流程设计', '微信小程序开发'], stage: 'MVP 已上线 · 5–8 人任务测试进行中 · 还没有使用数据' },
      { project: '自我演说家', href: '/works/iiyodomi', question: '卡住人的不是词汇量，而是轮到自己开口的那几秒', text: '会读会写，开口却卡住。练习材料换成自己要说的话；卡住时按停顿时长逐级给提示，只给需要的那一点帮助。', methods: ['自身使用复盘', '竞品对比', '200 名模拟用户检验'], stage: '网页原型（测试版）· 未做真人测试' },
      { project: 'AI 对话主导权', href: '/works/ai-judgement', question: '“高级感”是什么意思，由我定还是由 AI 定', text: '每个人对“高级感”“温馨”的理解不同，AI 却默默按大众理解推断，结果趋于平庸，用户也看不到 AI 是怎么理解的。界面逐项摆出 AI 的理解，引导用户拿自己的判断去比较，再逐项决定由谁主导：自己判断、和 AI 商量，还是交给 AI。', methods: ['场景比较调查（47 人）', '界面剧本比较', '眼动追踪（进行中）'], stage: '第 1 阶段调查完成 · 界面比较进行中 · 眼动实验进行中' },
      { project: 'AI 预测图像烤箱', href: '/works/oven-state-timing', question: '人想的是结果，机器要的是参数', text: '用烤制成品的预测图代替时间和温度，用户凭眼睛判断，机器由此得到需要的参数。', methods: ['感觉的视觉化（颜色 / 形状 / 软硬）', 'AI 图像生成', '界面原型', '66 人概念调研'], stage: '概念 + 66 人调研，已在感性フォーラム札幌2025（日本感性工学会北海道支部，2025.02）发表 · 未用真实设备测试' },
      { project: 'FrameTrace', href: '/works/frametrace', question: '到了值得拍的地方，却不知道站哪、朝哪拍', text: '双手比出的框换算成焦距，对照手里那台手机的镜头；拍下后机位和取景框留在原地，后来的人对齐复拍。', methods: ['106 份概念问卷（主分析 N=82）', '场景设计', 'Quest 3 原型（仅模拟器）与 Web 原型'], stage: 'Web 原型可在浏览器运行 · 尚未真机与用户测试' },
      { project: '道路注意价值 HMI', href: '/works/driving-attention', question: '辅助驾驶越可靠，人越容易不看路', text: '一般的自动驾驶希望人可以不必注意路面；这个课题反过来，问 HMI 能不能让人更想自己开。在法规要求的告知之上，用 VR 比较三种按同一法规约束设计的方案（系统解释、注意引导、老司机陪练），看哪一种能让人自己学会看路。', methods: ['价值层级分析', '三种 HMI 方案', 'VR 测试场景 + 头部朝向记录（眼动套件到货后改用视线）', '法规梳理', '三段式实验与问卷（计划）'], stage: '三方案定稿 · VR 实验程序已用模拟被试跑通，尚未招募真人' },
    ],
    boundaryTitle: '验证到哪一步',
    boundary: '多数课题还在雏形或概念阶段。页面只写已经做到的部分；界面比较和眼动实验正在进行，实地测试是下一步。',
    earlyTitle: '前期作品',
    early: '冰箱灯寻、ALIVE 和企业实习来自工业设计视角：产品系统、结构与空间识别。它们是这些课题的出发点。',
    timelineLink: '看时间线',
  },
}

export default function ResearchPage() {
  const { language } = useLanguage()
  const t = copy[language]

  return (
    <main className="mx-auto max-w-6xl px-5 py-14 md:px-8 md:py-18">
      <p className="text-xs font-semibold uppercase tracking-[0.22em] font-mono text-[#886100] dark:text-[#EEAF1C]">{t.eyebrow}</p>
      <h1 className="mt-4 max-w-4xl text-4xl font-semibold tracking-[-0.015em] md:text-6xl">{language === 'zh' ? phraseTitle(t.title) : t.title}</h1>
      <p className="mt-5 max-w-3xl text-lg leading-8 text-neutral-600 dark:text-neutral-300">{t.intro}</p>

      <section className="mt-14">
        <h2 className="text-2xl font-semibold tracking-[-0.015em]">{t.topicsTitle}</h2>
        <div className="mt-6 grid gap-4">
          {t.topics.map((topic, index) => (
            <article key={topic.href} className="grid gap-5 rounded-2xl border border-[#EEAF1C]/32 bg-white/60 backdrop-blur-xl p-5 md:grid-cols-[0.9fr_1.1fr] md:p-6 dark:border-white/10 dark:bg-neutral-900">
              <div>
                <span className="text-sm font-semibold text-[#886100] dark:text-[#EEAF1C]">0{index + 1} · {topic.project}</span>
                <h3 className="mt-3 text-xl font-semibold leading-snug">{topic.question}</h3>
                <Link href={topic.href} className="mt-4 inline-block text-sm font-medium text-[#886100] no-underline hover:text-neutral-950 dark:text-[#EEAF1C] dark:hover:text-white">{t.viewCase} →</Link>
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
          <Link href="/timeline" className="mt-3 inline-block text-sm font-medium text-[#886100] no-underline hover:text-neutral-950 dark:text-[#EEAF1C] dark:hover:text-white">{t.timelineLink} →</Link>
        </div>
      </section>
    </main>
  )
}
