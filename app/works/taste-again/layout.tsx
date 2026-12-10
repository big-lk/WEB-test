import type { Metadata } from 'next'
import { caseMetadata } from '../../../lib/case-metadata'

const base = caseMetadata('taste-again')
const images = ['/works/haojiu-meichi/ui/cover-v11.jpg']

export const metadata: Metadata = {
  ...base,
  openGraph: { ...base.openGraph, images },
  twitter: { ...base.twitter, images },
}

export default function TasteAgainCaseLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
