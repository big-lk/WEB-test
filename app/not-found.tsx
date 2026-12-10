export default function NotFound() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-24 text-center">
      <h1 className="text-3xl font-bold">404</h1>
      <p className="mt-3 text-neutral-600 dark:text-neutral-300">没有找到这个页面。</p>
      <p className="mt-1 text-neutral-600 dark:text-neutral-300">ページが見つかりませんでした。</p>
      <p className="mt-1 text-neutral-600 dark:text-neutral-400">The page you are looking for does not exist.</p>
      <div className="mt-6 flex flex-wrap justify-center gap-3">
        <a className="inline-block rounded-2xl border px-4 py-2 no-underline" href="/">首页 · ホーム · Home</a>
        <a className="inline-block rounded-2xl border px-4 py-2 no-underline" href="/works">作品 · Works</a>
      </div>
    </main>
  )
}
