import { NextResponse, type NextRequest } from 'next/server'

// 把 ?lang=ja|en 带进请求头，服务端据此生成对应语言的标题、描述、分享卡片和 html lang。
export function middleware(request: NextRequest) {
  const lang = request.nextUrl.searchParams.get('lang')
  const headers = new Headers(request.headers)
  headers.delete('x-lang')
  if (lang === 'ja' || lang === 'en') headers.set('x-lang', lang)
  return NextResponse.next({ request: { headers } })
}

export const config = {
  matcher: ['/((?!api|_next|aitest|test|hmi-vr|.*\\..*).*)'],
}
