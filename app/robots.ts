import type { MetadataRoute } from 'next'

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [{ userAgent: '*', allow: '/', disallow: ['/aitest/', '/api/', '/test/', '/hmi-vr/'] }],
    sitemap: 'https://www.lkdesigner.top/sitemap.xml',
  }
}
