/* 博客（见解与讨论）：文章放在 content/blog/<slug>/ 下，每种语言一个 Markdown 文件（zh.md / ja.md / en.md）。
   只在构建时读取（服务端），页面拿到的是已经转成 HTML 的数据。写法见 content/blog/README.md。 */

import fs from 'node:fs'
import path from 'node:path'
import { marked } from 'marked'

export type BlogLang = 'zh' | 'ja' | 'en'
export type BlogTopic = 'ai' | 'kansei' | 'product' | 'daily'
export type BlogKind = 'essay' | 'note'
export type BlogStatus = 'published' | 'writing'

export type BlogVersion = {
  title: string
  /** 一句话核心观点，列表和文章开头都会显示 */
  point: string
  html: string
  /** 阅读时间（分钟） */
  minutes: number
}

export type BlogPost = {
  slug: string
  date: string
  updated?: string
  topic?: BlogTopic
  kind: BlogKind
  status: BlogStatus
  /** 相关作品的 id（lib/portfolio-data.ts 里的 id） */
  works: string[]
  /** 写这篇文章时用的语言；没有当前语言版本时退回到它 */
  original: BlogLang
  versions: Partial<Record<BlogLang, BlogVersion>>
}

const ROOT = path.join(process.cwd(), 'content', 'blog')
const LANGS: BlogLang[] = ['zh', 'ja', 'en']
const TOPICS: BlogTopic[] = ['ai', 'kansei', 'product', 'daily']

/** 极简 frontmatter：key: value，数组写成 [a, b] */
function parseFrontmatter(src: string): { data: Record<string, string | string[]>; body: string } {
  const m = src.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/)
  if (!m) return { data: {}, body: src }
  const data: Record<string, string | string[]> = {}
  for (const line of m[1].split(/\r?\n/)) {
    const kv = line.match(/^([A-Za-z_]+)\s*:\s*(.*)$/)
    if (!kv) continue
    let value = kv[2].trim()
    if (value.startsWith('[') && value.endsWith(']')) {
      data[kv[1]] = value.slice(1, -1).split(',').map((s) => s.trim().replace(/^['"]|['"]$/g, '')).filter(Boolean)
      continue
    }
    value = value.replace(/^['"]|['"]$/g, '')
    data[kv[1]] = value
  }
  return { data, body: m[2] }
}

function readingMinutes(text: string, lang: BlogLang) {
  const plain = text.replace(/[#>*_`\-\[\]()!]/g, ' ')
  if (lang === 'en') return Math.max(1, Math.round(plain.split(/\s+/).filter(Boolean).length / 220))
  const chars = plain.replace(/\s+/g, '').length
  return Math.max(1, Math.round(chars / (lang === 'ja' ? 500 : 420)))
}

const str = (v: string | string[] | undefined) => (typeof v === 'string' ? v : undefined)

function loadPost(slug: string): BlogPost | null {
  const dir = path.join(ROOT, slug)
  const versions: BlogPost['versions'] = {}
  const shared: Record<string, string | string[]> = {}
  let firstLang: BlogLang | undefined

  // 在写（status: writing）的文章不把正文草稿发到页面上
  const isDraft = LANGS.some((l) => {
    const f = path.join(dir, `${l}.md`)
    return fs.existsSync(f) && str(parseFrontmatter(fs.readFileSync(f, 'utf8')).data.status) === 'writing'
  })
  for (const lang of LANGS) {
    const file = path.join(dir, `${lang}.md`)
    if (!fs.existsSync(file)) continue
    const parsed = parseFrontmatter(fs.readFileSync(file, 'utf8'))
    const data = parsed.data
    const body = isDraft ? '' : parsed.body
    for (const [k, v] of Object.entries(data)) if (!(k in shared)) shared[k] = v
    firstLang ??= lang
    const title = str(data.title)
    if (!title) continue
    versions[lang] = {
      title,
      point: str(data.point) ?? '',
      html: body.trim() ? (marked.parse(body, { async: false, gfm: true, breaks: false }) as string) : '',
      minutes: readingMinutes(body, lang),
    }
  }
  if (!firstLang || !Object.keys(versions).length) return null

  const original = (str(shared.original) as BlogLang) ?? firstLang
  const topic = str(shared.topic) as BlogTopic | undefined
  const works = shared.works
  return {
    slug,
    date: str(shared.date) ?? '1970-01-01',
    updated: str(shared.updated),
    topic: topic && TOPICS.includes(topic) ? topic : undefined,
    kind: str(shared.kind) === 'note' ? 'note' : 'essay',
    status: str(shared.status) === 'writing' ? 'writing' : 'published',
    works: Array.isArray(works) ? works : typeof works === 'string' && works ? [works] : [],
    original: versions[original] ? original : (Object.keys(versions)[0] as BlogLang),
    versions,
  }
}

/** 所有文章，新的在前。文件夹名以 _ 开头的（如模板）不读取。 */
export function getAllPosts(): BlogPost[] {
  if (!fs.existsSync(ROOT)) return []
  return fs
    .readdirSync(ROOT, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !d.name.startsWith('_') && !d.name.startsWith('.'))
    .map((d) => loadPost(d.name))
    .filter((p): p is BlogPost => !!p)
    .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : a.slug.localeCompare(b.slug)))
}

export function getPost(slug: string) {
  return getAllPosts().find((p) => p.slug === slug) ?? null
}

/** 优先给定语言，其次原文 */
export function pickVersion(post: BlogPost, lang: BlogLang) {
  return post.versions[lang] ?? post.versions[post.original]!
}
