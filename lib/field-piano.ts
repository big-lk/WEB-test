/* 感性场的钢琴：Salamander Grand Piano 采样（Alexander Holm，CC BY 3.0，每小三度一个采样）+ Web Audio。
 * 温暖 → 低通（越暖越柔）；余韵 → 混响比例与释音长度。默认静音，只在用户点击后创建 AudioContext。 */

const SAMPLES = ['C1', 'Ds1', 'Fs1', 'A1', 'C2', 'Ds2', 'Fs2', 'A2', 'C3', 'Ds3', 'Fs3', 'A3', 'C4', 'Ds4', 'Fs4', 'A4', 'C5', 'Ds5', 'Fs5', 'A5', 'C6', 'Ds6', 'Fs6']
const PC: Record<string, number> = { C: 0, Ds: 3, Fs: 6, A: 9 }
const midiOf = (s: string) => 12 * (Number(s.replace(/\D/g, '')) + 1) + PC[s.replace(/\d/g, '')]

export class FieldPiano {
  ctx: AudioContext
  private out: GainNode
  private lp: BiquadFilterNode
  private dry: GainNode
  private wet: GainNode
  private bufs: { m: number; b: AudioBuffer }[] = []
  private an: AnalyserNode
  private fd: Uint8Array<ArrayBuffer>
  private td: Uint8Array<ArrayBuffer>
  private release = 1.6
  ready: Promise<void>

  constructor() {
    // iPhone / iPad 的 Safari：静音开关打开时 Web Audio 默认也被静音；声明为“播放”类后照常出声（Safari 17+，其他浏览器没有这个属性）
    try { const nav = navigator as unknown as { audioSession?: { type: string } }; if (nav.audioSession) nav.audioSession.type = 'playback' } catch { /* 不支持就算了 */ }
    const AC: typeof AudioContext = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
    const c = (this.ctx = new AC())
    this.out = c.createGain(); this.out.gain.value = 0
    this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 6000; this.lp.Q.value = 0.2
    this.dry = c.createGain(); this.wet = c.createGain(); this.wet.gain.value = 0.25
    const verb = c.createConvolver(); verb.buffer = this.impulse(3.4)
    const comp = c.createDynamicsCompressor(); comp.threshold.value = -16; comp.ratio.value = 3; comp.attack.value = 0.01; comp.release.value = 0.4
    this.lp.connect(this.dry).connect(comp)
    this.lp.connect(verb).connect(this.wet).connect(comp)
    this.an = c.createAnalyser(); this.an.fftSize = 1024; this.an.smoothingTimeConstant = 0.6
    this.fd = new Uint8Array(this.an.frequencyBinCount); this.td = new Uint8Array(this.an.fftSize)
    comp.connect(this.out).connect(this.an).connect(c.destination)
    this.ready = Promise.all(SAMPLES.map(async (s) => {
      const r = await fetch(`/audio/piano/${s}.mp3`)
      const b = await c.decodeAudioData(await r.arrayBuffer())
      this.bufs.push({ m: midiOf(s), b })
    })).then(() => { this.bufs.sort((a, b) => a.m - b.m) })
  }

  /** 指数衰减的噪声脉冲响应，做一个不带房间特征的“空气感”混响 */
  private impulse(sec: number) {
    const c = this.ctx, n = Math.floor(c.sampleRate * sec), b = c.createBuffer(2, n, c.sampleRate)
    for (let ch = 0; ch < 2; ch++) { const d = b.getChannelData(ch); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, 2.6) * 0.5 }
    return b
  }

  /** warm, linger ∈ [0,1] */
  setTone(warm: number, linger: number) {
    const t = this.ctx.currentTime
    this.lp.frequency.setTargetAtTime(8200 - 5600 * warm, t, 0.4)
    this.wet.gain.setTargetAtTime(0.12 + 0.46 * linger, t, 0.4)
    this.dry.gain.setTargetAtTime(0.92 - 0.3 * linger, t, 0.4)
    this.release = 0.5 + 3.6 * linger
  }

  fade(to: number, sec: number) {
    const g = this.out.gain, t = this.ctx.currentTime
    g.cancelScheduledValues(t); g.setValueAtTime(g.value, t); g.linearRampToValueAtTime(to, t + sec)
  }

  play(midi: number, durSec: number, vel: number) {
    if (!this.bufs.length || this.ctx.state !== 'running') return
    let s = this.bufs[0]
    for (const x of this.bufs) if (Math.abs(x.m - midi) < Math.abs(s.m - midi)) s = x
    const c = this.ctx, t = c.currentTime + 0.012, end = t + durSec
    const src = c.createBufferSource(); src.buffer = s.b; src.playbackRate.value = Math.pow(2, (midi - s.m) / 12)
    const g = c.createGain(); g.gain.setValueAtTime(vel, t); g.gain.setTargetAtTime(0, end, this.release / 4)
    src.connect(g).connect(this.lp); src.start(t); src.stop(end + this.release * 1.3 + 0.1)
  }

  /** 实时电平：rms 与低 / 中 / 高三段（0..1），给画面和界面用 */
  levels() {
    this.an.getByteTimeDomainData(this.td); this.an.getByteFrequencyData(this.fd)
    let sq = 0; for (let i = 0; i < this.td.length; i++) { const v = (this.td[i] - 128) / 128; sq += v * v }
    const hz = this.ctx.sampleRate / this.an.fftSize, band = (a: number, b: number) => { let s = 0, n = 0; for (let i = Math.floor(a / hz); i <= Math.min(this.fd.length - 1, Math.ceil(b / hz)); i++) { s += this.fd[i]; n++ } return n ? s / n / 255 : 0 }
    return { rms: Math.min(1, Math.sqrt(Math.sqrt(sq / this.td.length)) * 2.4), low: band(40, 250), mid: band(250, 1500), high: band(1500, 6000) }
  }

  async resume() { if (this.ctx.state !== 'running') await this.ctx.resume() }
  suspend() { if (this.ctx.state === 'running') void this.ctx.suspend() }
  close() { void this.ctx.close() }
}
