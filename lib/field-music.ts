import type { Language } from '../components/language-context'

/* 感性场的曲库：9 首公有领域钢琴曲，每首有自己的感性向量 [温暖, 自主, 余韵] 和性格；
 * 只由封面第二屏的三根感受量表选曲（最接近的一首），与作品无关。
 * 乐谱来自 Mutopia Project 中标注 Public Domain 的 LilyPond 录入版，经 LilyPond 导出 MIDI 后提取，
 * 数据在 /public/audio/scores.json（点开声音后才加载）。 */

export type PieceId = 'gymno' | 'bach846' | 'arabesque1' | 'chop7' | 'inv8' | 'chop20' | 'clair' | 'waltz' | 'chop4'

export type Piece = { id: PieceId; v: [number, number, number]; name: Record<Language, string>; mood: Record<Language, string> }

export const PIECES: Piece[] = [
  { id: 'gymno', v: [0.1, -0.5, 0.8],
    name: { zh: '萨蒂《裸体歌舞》第 1 号', ja: 'サティ《ジムノペディ第1番》', en: 'Satie, Gymnopédie No.1' },
    mood: { zh: '静谧 · 留白', ja: '静けさ · 余白', en: 'Still · Spacious' } },
  { id: 'bach846', v: [-0.2, -0.8, -0.7],
    name: { zh: '巴赫《平均律》C 大调前奏曲 BWV 846', ja: 'バッハ《平均律》前奏曲 ハ長調 BWV 846', en: 'Bach, Prelude in C major, BWV 846' },
    mood: { zh: '秩序 · 流动', ja: '秩序 · 流れ', en: 'Order · Flow' } },
  { id: 'arabesque1', v: [0.85, -0.3, 0.5],
    name: { zh: '德彪西《阿拉伯风格曲》第 1 号', ja: 'ドビュッシー《アラベスク第1番》', en: 'Debussy, Arabesque No.1' },
    mood: { zh: '生机 · 舒展', ja: '生気 · のびやか', en: 'Alive · Unfolding' } },
  { id: 'chop7', v: [0.45, 0.45, -0.2],
    name: { zh: '肖邦《前奏曲》作品 28 第 7 号', ja: 'ショパン《前奏曲》作品28-7', en: 'Chopin, Prelude Op.28 No.7' },
    mood: { zh: '轻盈 · 期待', ja: '軽やか · 期待', en: 'Light · Expectant' } },
  { id: 'inv8', v: [0.1, 0.9, 0.3],
    name: { zh: '巴赫《二部创意曲》第 8 号 BWV 779', ja: 'バッハ《インヴェンション》第8番 BWV 779', en: 'Bach, Invention No.8, BWV 779' },
    mood: { zh: '对话 · 呼应', ja: '対話 · 呼応', en: 'Dialogue · Call and answer' } },
  { id: 'chop20', v: [-0.8, -0.45, -0.6],
    name: { zh: '肖邦《前奏曲》作品 28 第 20 号', ja: 'ショパン《前奏曲》作品28-20', en: 'Chopin, Prelude Op.28 No.20' },
    mood: { zh: '沉稳 · 庄重', ja: '落ち着き · 荘重', en: 'Steady · Solemn' } },
  { id: 'clair', v: [0.5, 0.6, 0.9],
    name: { zh: '德彪西《月光》', ja: 'ドビュッシー《月の光》', en: 'Debussy, Clair de lune' },
    mood: { zh: '梦 · 回忆', ja: '夢 · 追憶', en: 'Dream · Memory' } },
  { id: 'waltz', v: [0.75, 0.85, 0.6],
    name: { zh: '肖邦《圆舞曲》作品 69 第 2 号', ja: 'ショパン《ワルツ》作品69-2', en: 'Chopin, Waltz Op.69 No.2' },
    mood: { zh: '怀念 · 节奏', ja: '懐かしさ · リズム', en: 'Nostalgia · Rhythm' } },
  { id: 'chop4', v: [-0.6, 0.1, 0.9],
    name: { zh: '肖邦《前奏曲》作品 28 第 4 号', ja: 'ショパン《前奏曲》作品28-4', en: 'Chopin, Prelude Op.28 No.4' },
    mood: { zh: '忧郁 · 内省', ja: '憂い · 内省', en: 'Melancholy · Inward' } },
]

export const DEFAULT_PIECE: PieceId = 'gymno'

/** 你的签名 → 曲库里感性向量最接近的一首 */
export function nearestPiece(v: number[]): PieceId {
  let best = PIECES[0], bd = Infinity
  for (const p of PIECES) { const d = (p.v[0] - v[0]) ** 2 + (p.v[1] - v[1]) ** 2 + (p.v[2] - v[2]) ** 2; if (d < bd) { bd = d; best = p } }
  return best.id
}

export type Score = { bpm: number; len: number; gb: number; ev: [number, [number, number, number, number][]][] }
export type Scores = Record<PieceId, Score>

let cache: Promise<Scores> | null = null
export const loadScores = () => (cache ??= fetch('/audio/scores.json').then((r) => r.json() as Promise<Scores>))
