import type { Metadata } from 'next'
import { pageMetadata } from '../../lib/case-metadata'

export function generateMetadata(): Metadata {
  return pageMetadata('/resume', {
    zh: { title: '简历', description: '孔维鹏：札幌市立大学人机交互硕士在读，预计 2027.03 毕业，日语 N1。求职方向为产品经理与交互设计，可下载 PDF 简历。' },
    ja: { title: '履歴書', description: '孔維鵬｜札幌市立大学 修士課程（HCI）在学、2027年3月修了予定、JLPT N1。プロダクトマネージャー・インタラクションデザイナー志望。PDF版あり。' },
    en: { title: 'Résumé', description: 'Kong Weipeng — HCI master’s student at Sapporo City University (expected Mar 2027), JLPT N1. Seeking PM & interaction design roles. PDF résumé available.' },
  })
}

export default function ResumeLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
