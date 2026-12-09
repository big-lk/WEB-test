import type { Metadata } from 'next'
import { caseMetadata } from '../../../lib/case-metadata'

const base = caseMetadata('frametrace')
const title = 'FrameTrace｜手势取景 MR 摄影'
const images = ['/works/frametrace/v2/lens-native.zh.jpg']

export const metadata: Metadata = {
  ...base,
  title,
  openGraph: { ...base.openGraph, title, images },
  twitter: { ...base.twitter, title, images },
}

export default function FrameTraceLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
