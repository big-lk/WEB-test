"""用离线语音合成生成方案 C 的 10 句语音（台词取自 config.js 的 voice.lines 和 voice.ack，语速取 voice.rate）。
改了台词之后重新运行。需要：pip install sherpa-onnx soundfile numpy，ffmpeg，
以及模型 vits-melo-tts-zh_en（https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-melo-tts-zh_en.tar.bz2，解压后把路径传给第三个参数）。
用法：python3 make_voice.py public/hmi-vr/audio public/hmi-vr/config.js <模型文件夹>
"""
import sys, re, json, subprocess, os
import sherpa_onnx, soundfile as sf, numpy as np
M=sys.argv[3]; OUT=sys.argv[1]; cfgjs=open(sys.argv[2],encoding='utf-8').read()
blk=cfgjs[cfgjs.index('voice: {'):]; blk=blk[:blk.index('ack:')+60]
lines=dict(re.findall(r"'([a-z_]+\|[a-z-]+)': '([^']+)'",blk)); ack=re.search(r"ack: '([^']*)'",blk).group(1)
rate=float(re.search(r"rate: ([\d.]+)",blk).group(1))
cfg=sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=f'{M}/model.onnx',lexicon=f'{M}/lexicon.txt',tokens=f'{M}/tokens.txt',dict_dir=f'{M}/dict' if os.path.isdir(f'{M}/dict') else ''),num_threads=2),rule_fsts=','.join(f'{M}/{f}' for f in ['date.fst','number.fst','phone.fst'] if os.path.exists(f'{M}/{f}')))
tts=sherpa_onnx.OfflineTts(cfg); os.makedirs(OUT,exist_ok=True)
items=[(k.replace('|','_'),t) for k,t in lines.items()]+[('ack',ack)]
for name,text in items:
    a=tts.generate(text,sid=0,speed=rate); x=np.array(a.samples,dtype=np.float32)
    nz=np.where(np.abs(x)>0.01)[0]; x=x[max(0,nz[0]-int(0.03*a.sample_rate)):nz[-1]+int(0.12*a.sample_rate)]
    x=x/max(1e-6,np.abs(x).max())*0.89
    sf.write(f'{OUT}/{name}.wav',x,a.sample_rate)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{OUT}/{name}.wav','-ac','1','-b:a','96k',f'{OUT}/{name}.mp3'],check=True)
    os.remove(f'{OUT}/{name}.wav')
    print(f'{name}.mp3  {len(x)/a.sample_rate:.2f}s  {text}')
