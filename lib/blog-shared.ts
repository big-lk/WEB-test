/* 博客的界面文字和设置（客户端、服务端都能用，不读文件） */

import type { BlogLang, BlogTopic } from './blog'

export const blogTopics: Record<BlogTopic, { zh: string; ja: string; en: string; signature: [number, number, number] }> = {
  // signature = 感性签名的 [温度, 自主度, 余韵]，每个话题一种形态
  ai: { zh: 'AI 与设计', ja: 'AI とデザイン', en: 'AI & Design', signature: [0.1, 0.9, -0.3] },
  kansei: { zh: '感性工学', ja: '感性工学', en: 'Kansei Engineering', signature: [0.75, 0.1, 0.85] },
  product: { zh: '交互与产品', ja: 'インタラクションとプロダクト', en: 'Interaction & Product', signature: [-0.3, 0.45, 0.1] },
  daily: { zh: '日常观察', ja: '日常の観察', en: 'Everyday Notes', signature: [0.95, -0.5, 0.45] },
}

export const defaultSignature: [number, number, number] = [0.45, 0.9, 0.2]

/** 讨论区（Giscus，评论存在 GitHub Discussions）。四项都填好才会出现“加载讨论”；
 *  没填时文末只显示邮件联系。获取方法见 content/blog/README.md。 */
export const giscusConfig = {
  repo: '', // 例：'big-lk/WEB-test'
  repoId: '',
  category: '',
  categoryId: '',
}

export const contactEmail = 'littlekeen@outlook.com'

export const blogCopy: Record<BlogLang, {
  eyebrow: string
  title: string
  intro: string
  all: string
  essay: string
  note: string
  writingTitle: string
  writingIntro: string
  writingBadge: string
  minutes: (n: number) => string
  empty: string
  back: string
  pointLabel: string
  onlyIn: (lang: string) => string
  relatedWorks: string
  discussTitle: string
  discussIntro: string
  discussLoad: string
  discussNote: string
  discussFallback: string
  writingBody: string
  updated: string
  prev: string
  next: string
  rss: string
  langName: Record<BlogLang, string>
}> = {
  zh: {
    eyebrow: '博客',
    title: '想法、判断，和还没想完的事',
    intro: '做设计和研究时冒出来的见解：关于 AI 与设计、感性工学、交互与产品，也有日常里看到的东西。每篇开头先写结论，欢迎来讨论或反驳。',
    all: '全部',
    essay: '长文',
    note: '短想法',
    writingTitle: '正在写',
    writingIntro: '想清楚了核心观点，正文还在写。',
    writingBadge: '在写',
    minutes: (n) => `${n} 分钟`,
    empty: '这个话题下还没有文章。',
    back: '博客',
    pointLabel: '核心观点',
    onlyIn: (lang) => `这篇暂时只有${lang}版。`,
    relatedWorks: '相关作品',
    discussTitle: '讨论',
    discussIntro: '同意、不同意，或者有补充，都欢迎留言。',
    discussLoad: '加载讨论区',
    discussNote: '评论区托管在 GitHub，需要能访问 GitHub，并用 GitHub 账号登录后发言。',
    discussFallback: '也可以直接写邮件给我：',
    writingBody: '这篇还在写。核心观点先放在上面，正文写好后会更新在这里。',
    updated: '更新于',
    prev: '上一篇',
    next: '下一篇',
    rss: 'RSS 订阅',
    langName: { zh: '中文', ja: '日文', en: '英文' },
  },
  ja: {
    eyebrow: 'ブログ',
    title: '考えたこと、判断、まだ考え中のこと',
    intro: 'デザインと研究の中で出てきた見解を書いています。AI とデザイン、感性工学、インタラクションとプロダクト、そして日常で気づいたこと。各記事の冒頭に結論を置いています。ご意見や反論も歓迎です。',
    all: 'すべて',
    essay: '長文',
    note: '短い考え',
    writingTitle: '執筆中',
    writingIntro: '主張は決まっていて、本文を書いているところです。',
    writingBadge: '執筆中',
    minutes: (n) => `${n} 分`,
    empty: 'このテーマの記事はまだありません。',
    back: 'ブログ',
    pointLabel: '主張',
    onlyIn: (lang) => `この記事は現在${lang}版のみです。`,
    relatedWorks: '関連する作品',
    discussTitle: 'ディスカッション',
    discussIntro: '賛成でも反対でも、補足でも、コメントをお待ちしています。',
    discussLoad: 'コメント欄を読み込む',
    discussNote: 'コメント欄は GitHub 上にあります。投稿には GitHub アカウントでのログインが必要です。',
    discussFallback: 'メールでもどうぞ：',
    writingBody: 'この記事は執筆中です。主張だけ先に載せています。本文ができたらここに掲載します。',
    updated: '更新',
    prev: '前の記事',
    next: '次の記事',
    rss: 'RSS',
    langName: { zh: '中国語', ja: '日本語', en: '英語' },
  },
  en: {
    eyebrow: 'Blog',
    title: 'Thoughts, judgments, and things still being worked out',
    intro: 'Views that come up while designing and researching: on AI and design, kansei engineering, interaction and products, and things noticed day to day. Each post opens with its claim. Agreement and disagreement are both welcome.',
    all: 'All',
    essay: 'Essay',
    note: 'Short note',
    writingTitle: 'In progress',
    writingIntro: 'The claim is settled; the text is being written.',
    writingBadge: 'Writing',
    minutes: (n) => `${n} min`,
    empty: 'No posts on this topic yet.',
    back: 'Blog',
    pointLabel: 'The claim',
    onlyIn: (lang) => `This post is currently only available in ${lang}.`,
    relatedWorks: 'Related work',
    discussTitle: 'Discussion',
    discussIntro: 'Agree, disagree, or have something to add? Leave a comment.',
    discussLoad: 'Load comments',
    discussNote: 'Comments are hosted on GitHub; posting requires a GitHub account.',
    discussFallback: 'Or email me: ',
    writingBody: 'This post is still being written. The claim is up first; the full text will appear here.',
    updated: 'Updated',
    prev: 'Previous',
    next: 'Next',
    rss: 'RSS',
    langName: { zh: 'Chinese', ja: 'Japanese', en: 'English' },
  },
}

export function formatDate(date: string, lang: BlogLang) {
  const [y, m, d] = date.split('-').map(Number)
  if (!y || !m || !d) return date
  if (lang === 'en') return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' })
  return `${y}.${String(m).padStart(2, '0')}.${String(d).padStart(2, '0')}`
}
