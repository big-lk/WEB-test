import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: '言い淀み｜从卡住的那一刻开始练口语',
  description: '为在日本读研、工作的中国人设计的口语练习：练自己要说的话，卡住时按停顿时长逐级提示，会议里的卡点会后做成练习稿。',
  openGraph: {
    title: '言い淀み｜从卡住的那一刻开始练口语',
    description: '练自己要说的话；卡住时按停顿时长逐级提示；会议里的卡点会后做成练习稿。',
    images: ['/works/iiyodomi/cover.jpg'],
  },
}

export default function IiyodomiCaseLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
