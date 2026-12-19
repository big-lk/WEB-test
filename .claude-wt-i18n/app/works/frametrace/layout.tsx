import type { Metadata } from 'next'
import { caseMetadata } from '../../../lib/case-metadata'
import { getRequestLang } from '../../../lib/request-lang'

const images = ['/works/frametrace/v2/lens-native.zh.jpg']

export function generateMetadata(): Metadata {
  const base = caseMetadata('frametrace')
  const title = getRequestLang() === 'zh' ? 'FrameTrace｜手势取景 MR 摄影' : base.title
  return {
    ...base,
    title,
    openGraph: { ...base.openGraph, title: title as string, images },
    twitter: { ...base.twitter, title: title as string, images },
  }
}

export default function FrameTraceLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
