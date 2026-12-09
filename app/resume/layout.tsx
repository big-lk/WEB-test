import type { Metadata } from 'next'
import { pageMetadata } from '../../lib/case-metadata'

export const metadata: Metadata = pageMetadata('/resume', '简历', '孔维鹏：札幌市立大学人机交互硕士在读，预计 2027.04 毕业，日语 N1。求职方向为产品经理与交互设计，可下载 PDF 简历。')

export default function ResumeLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
