import type { Metadata } from 'next'
import { caseMetadata } from '../../../lib/case-metadata'

export const metadata: Metadata = caseMetadata('sapporo-tram')

export default function SapporoTramLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
