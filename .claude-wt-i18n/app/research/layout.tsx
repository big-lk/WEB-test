import type { Metadata } from 'next'
import { pageMetadata } from '../../lib/case-metadata'

export function generateMetadata(): Metadata {
  return pageMetadata('/research', {
    zh: { title: '研究', description: '孔维鹏的研究课题：AI 对话主导权、道路注意价值 HMI、AI 预测图像烤箱等，各课题的方法、已完成的部分与下一步。' },
    ja: { title: '研究', description: '孔維鵬の研究テーマ：AI対話の主導権、道路への注意の価値を伝える運転HMI、AI予測画像オーブンなど。各テーマの手法、完了範囲、今後の計画を掲載。' },
    en: { title: 'Research', description: 'Kong Weipeng’s research: agency in AI conversations, attention-guiding driving HMI, and an AI prediction oven—covering methods, completed work, and next steps.' },
  })
}

export default function ResearchLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
