import type { Metadata } from 'next'
import { pageMetadata } from '../../lib/case-metadata'

export function generateMetadata(): Metadata {
  return pageMetadata('/timeline', {
    zh: { title: '时间线', description: '从工业设计本科到人机交互硕士：学过的专业课、做过的作品与关键节点。' },
    ja: { title: '年表', description: '学部での工業デザイン専攻からHCI修士課程まで。履修した専門科目、制作した作品、主な節目を時系列で紹介。' },
    en: { title: 'Timeline', description: 'From undergraduate industrial design to an HCI master’s: key coursework, projects, and milestones.' },
  })
}

export default function TimelineLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
