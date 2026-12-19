import '../styles/globals.css'
import type { Metadata } from 'next'
import SiteChrome from '../components/site-chrome'
import { getRequestLang, langAlternates, langPath, ogLocale } from '../lib/request-lang'

const copy = {
  zh: {
    title: '孔维鹏｜人机交互与产品体验设计',
    ogTitle: '孔维鹏｜产品设计作品集',
    description: '孔维鹏的产品体验作品集：饮食记录小程序、AI 对话主导权界面、AI 预测图像烤箱、冰箱产品系统、MR 摄影与驾驶 HMI。',
  },
  ja: {
    title: '孔維鵬｜HCI・プロダクト体験デザイン',
    ogTitle: '孔維鵬｜プロダクトデザイン ポートフォリオ',
    description: '孔維鵬のプロダクト体験ポートフォリオ。食事記録ミニプログラム、AI対話の主導権を考えるUI、AI予測画像オーブン、冷蔵庫システム、MR撮影、運転HMIなどを掲載。',
  },
  en: {
    title: 'Kong Weipeng | HCI & Product Experience Design',
    ogTitle: 'Kong Weipeng | Product Design Portfolio',
    description: 'Kong Weipeng’s portfolio: food-logging mini program, interface guiding who leads an AI chat, AI prediction oven, fridge system, MR photography, driving HMI.',
  },
}

// 服务端按 ?lang= 生成对应语言的标题、描述和分享卡片（中间件把语言放进请求头）
export function generateMetadata(): Metadata {
  const lang = getRequestLang()
  const c = copy[lang]
  return {
    title: { default: c.title, template: '%s ｜ LKD' },
    description: c.description,
    openGraph: { title: c.ogTitle, description: c.description, images: ['/og-kansei.jpg'], type: 'website', url: langPath('/', lang), locale: ogLocale[lang] },
    metadataBase: new URL('https://www.lkdesigner.top'),
    alternates: langAlternates('/', lang),
    icons: { icon: '/favicon.png' },
    robots: { index: true, follow: true },
    twitter: { card: 'summary_large_image', title: c.ogTitle, description: c.description, images: ['/og-kansei.jpg'] },
  }
}

const personJsonLd = {
  '@context': 'https://schema.org',
  '@type': 'Person',
  name: '孔维鹏',
  alternateName: ['Kong Weipeng', '孔 維鵬'],
  url: 'https://www.lkdesigner.top',
  jobTitle: '人机交互与产品体验设计',
  knowsLanguage: ['zh', 'ja', 'en'],
  affiliation: { '@type': 'CollegeOrUniversity', name: '札幌市立大学' },
  alumniOf: { '@type': 'CollegeOrUniversity', name: '哈尔滨理工大学' },
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const lang = getRequestLang()
  return (
    <html lang={{ zh: 'zh-CN', ja: 'ja', en: 'en' }[lang]}>
      <body className="min-h-screen antialiased text-[#14161B] dark:text-neutral-100">
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(personJsonLd) }} />
        <SiteChrome>{children}</SiteChrome>
      </body>
    </html>
  )
}
