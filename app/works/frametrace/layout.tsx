import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'FrameTrace｜手势取景 MR 摄影',
  description: '双手比出取景框，对照手机镜头给出焦距与绿灯；拍下后机位留在原地，后来的人对齐复拍。',
  openGraph: {
    title: 'FrameTrace｜手势取景 MR 摄影',
    description: '双手比框，框对上手机的镜头就亮绿灯。',
    images: ['/works/frametrace/v2/lens-native.zh.jpg'],
  },
  twitter: {
    card: 'summary_large_image',
    images: ['/works/frametrace/v2/lens-native.zh.jpg'],
  },
}

export default function FrameTraceLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
