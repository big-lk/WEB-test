import type { Metadata } from 'next'
import { pageMetadata } from '../../lib/case-metadata'
import { getRequestLang } from '../../lib/request-lang'

export function generateMetadata(): Metadata {
  const base = pageMetadata('/works', {
    zh: { title: '作品', description: '孔维鹏的 11 个项目：已上线的小程序、硕士研究、驾驶 HMI、MR 摄影原型、家电与冰箱产品系统、实习与课程作业，每项注明本人职责和当前阶段。' },
    ja: { title: '作品', description: '孔維鵬の11プロジェクト：公開中のミニプログラム、修士研究、運転HMI、MR撮影プロトタイプ、家電・冷蔵庫システム、インターン・課題制作。各項目に担当範囲と進行段階を明記。' },
    en: { title: 'Works', description: 'Eleven projects by Kong Weipeng: live mini program, master’s research, driving HMI, MR prototype, appliance systems, and coursework—each with role and stage.' },
  })
  const lang = getRequestLang()
  const t = { zh: '作品', ja: '作品', en: 'Works' }[lang]
  return { ...base, title: { default: `${t} ｜ LKD`, template: '%s ｜ LKD' } }
}

export default function WorksLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
