// 三语文字。语言和要显示的部分都由地址决定：?lang=zh|ja|en&view=map|sim|buzz|route|inside|app
const q = new URLSearchParams(location.search), l = q.get('lang');
export const LANG = l === 'ja' || l === 'en' ? l : 'zh', VIEW = q.get('view') || 'sim';
export const T = (zh, ja, en) => LANG === 'ja' ? ja : LANG === 'en' ? en : zh;
document.documentElement.lang = T('zh-CN', 'ja', 'en');
export const list = a => a.join(T('、', '、', '; '));
for (const e of document.querySelectorAll('[data-t]')) e.textContent = T(...e.dataset.t.split('|'));
for (const e of document.querySelectorAll('[data-al]')) e.setAttribute('aria-label', T(...e.dataset.al.split('|')));
for (const s of document.querySelectorAll('[data-view]')) s.hidden = s.dataset.view !== VIEW;
// 嵌在案例页里时，把实际高度告诉外层
const size = () => parent !== window && parent.postMessage({ h: Math.ceil(document.body.getBoundingClientRect().height), ready: document.body.classList.contains('ready') }, location.origin);
new ResizeObserver(size).observe(document.body); addEventListener('load', size);
new MutationObserver(size).observe(document.body, { attributeFilter: ['class'] });
