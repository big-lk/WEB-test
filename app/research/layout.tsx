import type { Metadata } from 'next'
import { pageMetadata } from '../../lib/case-metadata'

export const metadata: Metadata = pageMetadata('/research', '研究', '孔维鹏的研究课题：AI 对话主导权、道路注意价值 HMI、AI 预测图像烤箱等，各课题的方法、已完成的部分与下一步。')

export default function ResearchLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
