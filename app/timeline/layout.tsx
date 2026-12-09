import type { Metadata } from 'next'
import { pageMetadata } from '../../lib/case-metadata'

export const metadata: Metadata = pageMetadata('/timeline', '时间线', '从工业设计本科到人机交互硕士：学过的专业课、做过的作品与关键节点。')

export default function TimelineLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
