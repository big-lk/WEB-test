# 方案 C 的语音文件

把录好的语音放在这个文件夹，文件名必须和下表一致（mp3）。缺哪个文件，程序就用浏览器的语音合成读那一句。
台词在 config.js 的 voice.lines 里，改完要重新录。每句约 2–2.5 秒，语气像坐在副驾驶的老司机：平静、不催促，只说「哪里、可能出什么事」，不说车要怎么做。

| 文件名 | 台词 |
|---|---|
| blind_junction_left.mp3 | 左边路口看不见，可能来车 |
| blind_junction_right.mp3 | 右边路口看不见，可能来车 |
| bus_stop_front-right.mp3 | 右前公交车前，可能有人穿出 |
| bus_stop_left.mp3 | 左边车站的人，可能跑过马路 |
| cyclist_front-right.mp3 | 右前骑车的，可能往外拐 |
| door_zone_front-right.mp3 | 右前刚停的车，可能开车门 |
| lead_brake_front-left.mp3 | 左前那车急刹，后车可能并线 |
| parked_front_front-left.mp3 | 左前停的车，挡着斑马线 |
| parked_front_front-right.mp3 | 右前车头前，可能钻出人 |
| ack.mp3 | 嗯，看到了（人先看到时） |

现在文件夹里的 10 个 mp3 是语音合成的（scripts/hmi-vr/make_voice.py，模型 vits-melo-tts-zh_en，语速 1.1）。改了台词要重新生成；换成真人录音时直接覆盖同名文件。
