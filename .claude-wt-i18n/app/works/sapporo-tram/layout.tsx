import type { Metadata } from 'next'
import { caseMetadata } from '../../../lib/case-metadata'

export function generateMetadata(): Metadata {
  return caseMetadata('sapporo-tram')
}

export default function SapporoTramLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
