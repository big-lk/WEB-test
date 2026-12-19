import type { Metadata } from 'next'
import { caseMetadata } from '../../../lib/case-metadata'

const images = ['/works/haojiu-meichi/ui/cover-v11.jpg']

export function generateMetadata(): Metadata {
  const base = caseMetadata('taste-again')
  return {
    ...base,
    openGraph: { ...base.openGraph, images },
    twitter: { ...base.twitter, images },
  }
}

export default function TasteAgainCaseLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
