import type { Metadata } from 'next'
import { caseMetadata } from '../../../lib/case-metadata'

export const metadata: Metadata = caseMetadata('iiyodomi')

export default function IiyodomiCaseLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
