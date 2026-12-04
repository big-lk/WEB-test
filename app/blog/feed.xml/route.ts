import { getAllPosts, pickVersion } from '../../../lib/blog'

export const dynamic = 'force-static'

const SITE = 'https://lkdesigner.top'
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

export function GET() {
  const items = getAllPosts()
    .filter((p) => p.status === 'published')
    .map((p) => {
      const v = pickVersion(p, 'zh')
      const url = `${SITE}/blog/${p.slug}`
      const body = (v.point ? `<p><strong>${esc(v.point)}</strong></p>` : '') + v.html
      return `<item><title>${esc(v.title)}</title><link>${url}</link><guid>${url}</guid><pubDate>${new Date(p.date + 'T00:00:00+09:00').toUTCString()}</pubDate><description><![CDATA[${body.replace(/]]>/g, ']]]]><![CDATA[>')}]]></description></item>`
    })
    .join('')
  const xml = `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>孔维鹏 · 博客</title><link>${SITE}/blog</link><description>关于 AI 与设计、感性工学、交互与产品的见解与讨论</description><language>zh-CN</language>${items}</channel></rss>`
  return new Response(xml, { headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' } })
}
