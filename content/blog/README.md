# 博客怎么写

网址：/blog 。每篇文章是 `content/blog/` 下的一个文件夹，文件夹名就是网址（`/blog/文件夹名`），只用小写英文、数字和连字符。

```
content/blog/
  why-hesitation/
    zh.md   ← 原文（必须有一种语言）
    ja.md   ← 可选，日文版
    en.md   ← 可选，英文版
```

没有翻译也没关系：读者切到日文/英文时，会显示原文，并提示“这篇暂时只有中文版”。

## 开头的信息（frontmatter）

```
---
title: 标题
point: 一句话核心观点（列表和文章开头都会显示）
date: 2026-12-05
topic: ai          # ai=AI 与设计 · kansei=感性工学 · product=交互与产品 · daily=日常观察（可不写）
kind: essay        # essay=长文 · note=短想法（一两段，列表里直接显示全文）
status: writing    # writing=在写（只显示标题和观点）· 删掉这一行或写 published = 正式发布
works: [frametrace, taste-again]   # 相关作品，可不写
updated: 2026-12-20                 # 改过内容时可写
---
```

`date`、`topic`、`kind`、`status`、`works` 只需要写在一个语言文件里；翻译文件只写 `title` 和 `point`。

作品 id：co-creative-ai-training（AI 共创）· transparent-driving-hud（驾驶 HMI）· frametrace · taste-again（好久没吃）· smart-oven-timing（AI 烤箱）· alive-energy-link · fridge-timeline · factory-planning · corporate-vi

## 正文

普通 Markdown：`## 小标题`、`**加粗**`、`- 列表`、`> 引用`、`[链接](/works/frametrace)`。
图片放到 `public/blog/文件夹名/` 里，正文写 `![说明](/blog/文件夹名/图.jpg)`；紧跟一行 `*图注*` 会显示成小字图注。

## 发布

写好后把 `status: writing` 删掉，提交并推送到 main，Vercel 会自动部署。RSS 地址：/blog/feed.xml

## 打开讨论区（可选，一次性设置）

讨论区用 Giscus，评论存在这个 GitHub 仓库的 Discussions 里。没设置时，文末只显示邮件联系。

1. GitHub 仓库 Settings → General → Features，勾选 **Discussions**。
2. 安装 giscus 应用：https://github.com/apps/giscus ，只授权这个仓库。
3. 在 Discussions 里新建一个分类（比如 “Blog comments”，类型选 Announcement，这样只有你和 giscus 能新建讨论）。
4. 打开 https://giscus.app ，填仓库名、选这个分类，页面下方会给出 `data-repo-id` 和 `data-category-id`。
5. 把四个值填进 `lib/blog-shared.ts` 的 `giscusConfig`。

注意：国内网络访问 GitHub 不稳定，国内读者可能加载不出评论区，所以邮件联系会一直保留。
