import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: '自我演说家｜以发言词频与停顿为核心的日语口语练习',
  description: '为在日本读研、工作的中国人设计的口语练习：练自己要说的话，卡住时按停顿时长逐级提示，会议里的卡点会后做成练习稿。',
  openGraph: {
    title: '自我演说家｜以发言词频与停顿为核心的日语口语练习',
    description: '练自己要说的话；卡住时按停顿时长逐级提示；会议里的卡点会后做成练习稿。',
    images: ['/works/iiyodomi/cover.jpg'],
  },
}

export default function IiyodomiCaseLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
