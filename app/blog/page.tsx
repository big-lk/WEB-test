import type { Metadata } from 'next'
import BlogIndex from '../../components/blog-index'
import { getAllPosts } from '../../lib/blog'

export const metadata: Metadata = {
  title: '博客',
  description: '孔维鹏关于 AI 与设计、感性工学、交互与产品的见解与讨论。',
  alternates: { canonical: '/blog', types: { 'application/rss+xml': '/blog/feed.xml' } },
}

export default function BlogPage() {
  return <BlogIndex posts={getAllPosts()} />
}
