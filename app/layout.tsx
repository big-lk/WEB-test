import '../styles/globals.css'
import type { Metadata } from 'next'
import SiteChrome from '../components/site-chrome'

const portfolioDescription = '孔维鹏的产品体验作品集：饮食记录小程序、AI 对话主导权界面、AI 预测图像烤箱、冰箱产品系统、MR 摄影与驾驶 HMI。'

export const metadata: Metadata = {
  title: {
    default: '孔维鹏｜人机交互与产品体验设计',
    template: '%s ｜ LKD',
  },
  description: portfolioDescription,
  openGraph: {
    title: '孔维鹏｜产品设计作品集',
    description: portfolioDescription,
    images: ['/og-kansei.jpg'],
    type: 'website',
    url: '/',
  },
  metadataBase: new URL('https://www.lkdesigner.top'),
  icons: {
    icon: '/favicon.png',
  },
  robots: {
    index: true,
    follow: true,
  },
  twitter: {
    card: 'summary_large_image',
    title: '孔维鹏｜产品设计作品集',
    description: portfolioDescription,
    images: ['/og-kansei.jpg'],
  },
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
  return (
    <html lang="zh-CN">
      <body className="min-h-screen antialiased text-[#14161B] dark:text-neutral-100">
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(personJsonLd) }} />
        <SiteChrome>{children}</SiteChrome>
      </body>
    </html>
  )
}
