import type { Metadata } from 'next'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata(): Metadata {
  return caseMetadata('iiyodomi')
}

export default function IiyodomiCaseLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
