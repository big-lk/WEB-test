// 声音：方案 A 的提示音（两声短音），方案 C 的「老司机」语音。
// 语音优先播放录好的文件（CONFIG.voice.files 文件夹里的 <类型>_<方位>.mp3，确认用的是 ack.mp3）；
// 没有文件时用浏览器自带的语音合成（中文）。头显里第一次出声需要先有一次点击，begin() 时调用 unlock()。
export function initAudio(CONFIG) {
  const V = CONFIG.voice;
  let ac = null;
  const actx = () => {
    try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume(); } catch (e) { ac = null; }
    return ac;
  };
  function chime() {                                  // 两声短音：880 Hz → 660 Hz，各约 0.14 秒
    const a = actx(); if (!a) return;
    const t = a.currentTime;
    for (const [f, d] of [[880, 0], [660, 0.17]]) {
      const o = a.createOscillator(), g = a.createGain();
      o.frequency.value = f; g.gain.setValueAtTime(0.0001, t + d); g.gain.linearRampToValueAtTime(0.2, t + d + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + d + 0.14);
      o.connect(g).connect(a.destination); o.start(t + d); o.stop(t + d + 0.16);
    }
  }
  function tts(text) {
    try {
      const s = window.speechSynthesis; if (!s) return false;
      s.cancel();
      const u = new SpeechSynthesisUtterance(text); u.lang = 'zh-CN'; u.rate = V.rate;
      const v = s.getVoices().find(x => /^zh/i.test(x.lang)); if (v) u.voice = v;
      s.speak(u); return true;
    } catch (e) { return false; }
  }
  const have = new Set();                             // 确认存在的录音文件
  async function probe(keys) {                        // 开始时检查哪些录音文件存在；不存在的一律用语音合成
    if (!V.files) return;
    await Promise.all(keys.map(k => fetch(`${V.files}${k}.mp3`, { method: 'HEAD' }).then(r => { if (r.ok) have.add(k); }).catch(() => {})));
  }
  function say(key, text) {                           // 返回实际用的来源：file / tts / none
    if (have.has(key)) {
      const el = new Audio(`${V.files}${key}.mp3`);
      el.onerror = () => { have.delete(key); tts(text); };
      el.play().catch(() => {});
      return 'file';
    }
    return tts(text) ? 'tts' : 'none';
  }
  return { chime, say, probe, unlock: actx, files: () => [...have] };
}
