import type { Metadata } from 'next'
import { pageMetadata } from '../../lib/case-metadata'

const base = pageMetadata('/works', '作品', '孔维鹏的 12 个项目：已上线的小程序、硕士研究、驾驶 HMI、MR 摄影原型、智能牙刷概念、家电与冰箱产品系统、实习与课程作业，每项注明本人职责和当前阶段。')

export const metadata: Metadata = { ...base, title: { default: '作品 ｜ LKD', template: '%s ｜ LKD' } }

export default function WorksLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children
}
