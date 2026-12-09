import type { Metadata } from 'next'
import { portfolioWorks } from './portfolio-data'

const clip = (text: string, max: number) => (text.length <= max ? text : `${text.slice(0, max - 1)}…`)

// 案例页的标题、描述、分享卡片与 canonical，取自中文数据（站点默认语言）。
export function caseMetadata(id: string): Metadata {
  const work = portfolioWorks.zh.find((w) => w.id === id)
  if (!work) return {}
  const description = clip(work.description, 120)
  const image = work.cover ?? work.image
  const images = image && !image.endsWith('.svg') ? [image] : ['/og-kansei.jpg']
  return {
    title: work.title,
    description,
    alternates: { canonical: work.href },
    openGraph: { title: work.title, description, images, type: 'article', url: work.href },
    twitter: { card: 'summary_large_image', title: work.title, description, images },
  }
}

export function pageMetadata(path: string, title: string, description: string): Metadata {
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: { title, description, images: ['/og-kansei.jpg'], type: 'website', url: path },
    twitter: { card: 'summary_large_image', title, description, images: ['/og-kansei.jpg'] },
  }
}
