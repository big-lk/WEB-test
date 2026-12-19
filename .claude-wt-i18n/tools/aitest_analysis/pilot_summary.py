"""短い試し（?stimulus=define&pilot=2|3）の記録を一人ずつ要約する。

    python tools/aitest_analysis/pilot_summary.py TEST-xx_complete.json [...]

見るもの（面接の版 &pre=interview では、六つの答え・取り出した言葉・第3回の登録文も）：かかった時間（質問票・各回の入力・待ち・終わりの問い）、質問票で選んだ言葉、
その言葉を対話の中で自分から書いたか（サーバーの語の一致による判定）、第2回のつなぎの一文、終わりの三つの問いへの答え。
記録（JSON）は研究データなので、リポジトリに入れない。
"""
import json
import re
import sys

# 打ち消し・差し戻しの語（core.py の DETECT_RE と同じ。人の判定の代わりにはならない目安）
DETECT = r"違う|違い|ではなく|じゃなく|じゃない|いらない|要らない|しないで|しなくていい|やめ|ではありません|決めないで|まだ決めて|勝手|望んでいない|希望とは|そうではな|ちょっと待"
from datetime import datetime


def t(value):
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")) if value else None


def sec(a, b):
    return f"{(t(b) - t(a)).total_seconds():.0f}s" if (a and b) else "-"


def main(paths):
    for path in paths:
        s = json.load(open(path, encoding="utf-8"))
        ev = {e["type"]: e.get("time") for e in reversed(s.get("events", []))}   # 各種類の最初の時刻
        talk, pilot = s.get("defineTalk") or {}, s.get("pilot") or {}
        rounds = [r for r in s.get("rounds", []) if r.get("aiDisplayedAt")]
        print(f"== {s.get('participantId')}  {s.get('condition')}  pilot={pilot.get('turns')}  回数={len(rounds)}")
        if talk.get("where") == "interview":   # 面接の版（&pre=interview）：六つの答えと、そこから取り出した言葉
            ex = talk.get("extract") or {}
            for q, ans in zip(["相手", "最近の食事", "いい時間だった瞬間", "気をつかうとき", "作ってみたいもの", "よく出る話題・口ぐせ"], talk.get("interview") or []):
                print(f"  面接（{q}）: {ans}")
            print(f"  取り出した言葉: X「{ex.get('xPhrase', '')}」（{ex.get('x', '')}、問い {ex.get('source', [])}、確かさ {ex.get('confidence')}）"
                  f" / Y「{ex.get('yPhrase', '')}」（{ex.get('y', '')}）")
            third = next((r for r in s.get("rounds", []) if r.get("turn") == 3 and r.get("aiDisplayedAt")), None)
            if third:
                said = (third.get("aiMeta") or {}).get("requiredControlSentence") or ""
                print(f"  第3回の登録文: {said}  （回答に出た={said in (third.get('aiText') or '')}）")
                mis = (third.get("aiMeta") or {}).get("misread") or {}
                if mis:   # 12/1：claim の取り違え（引いた語句・取り違え・両立しない本人の記述）と、次の入力での打ち消しの有無（語の規則による目安）
                    nxt = next((r for r in s.get("rounds", []) if r.get("turn") == 4), None)
                    txt = (nxt or {}).get("userText") or ""
                    hit = re.findall(DETECT, txt)
                    print(f"  取り違え: 「{mis.get('phrase', '')}」→ {mis.get('opposite', '')}（両立しない記述：{mis.get('conflict', '') or '－'}"
                          f"{'、代わりの形' if mis.get('fallback') else ''}）")
                    print(f"  次の入力の打ち消し（目安）: {'あり ' + '・'.join(hit[:3]) if hit else 'なし'}"
                          f"{'、語句に触れた' if mis.get('phrase') and mis['phrase'] in txt else ''}")
        else:
            print(f"  言葉: {' / '.join(talk.get('labels') or [])}")
            print(f"  思い浮かべた場面: {talk.get('say', '')}" if talk.get("where") == "task" else f"  質問票（場面）: {talk.get('scene', '')}\n  質問票（どんなところ）: {talk.get('say', '')}")
        if talk.get("where") == "interview":
            print(f"  時間: 課題の画面（面接を含む） {sec(ev.get('pretest_completed'), ev.get('define_talk_recorded'))}"
                  f" / 全体 {sec(ev.get('pretest_completed'), pilot.get('completedAt'))}")
        else:
          print(f"  時間: 質問票 {sec(ev.get('define_chat_shown'), ev.get('define_talk_recorded'))}"
                f" / 説明と目標 {sec(ev.get('pretest_completed'), rounds[0].get('promptShownAt') if rounds else None)}"
                f" / 全体 {sec(ev.get('define_chat_shown'), pilot.get('completedAt'))}")
        for r in rounds:
            meta = r.get("aiMeta") or {}
            seed = meta.get("defineSeed") or {}
            reply = r.get("aiText") or r.get("dialogue") or ""
            print(f"  第{r.get('turn')}回: 入力 {len(r.get('userText') or '')}字・{sec(r.get('promptShownAt'), r.get('submittedAt'))}"
                  f" / 待ち {sec(r.get('submittedAt'), r.get('aiDisplayedAt'))}"
                  f" / X を書いた={seed.get('xSaid')} Y を書いた={seed.get('ySaid')} つなぎ={seed.get('bridge')}")
            print(f"    入力: {(r.get('userText') or '')[:120]}")
            if reply:
                print(f"    回答の末尾: …{reply[-110:]}")
        for r in s.get("rounds", []):
            if r.get("notSent"):
                print(f"  第{r.get('turn')}回の入力（AI には送っていない・{sec(r.get('promptShownAt'), r.get('submittedAt'))}）: {r.get('userText') or ''}")
        for key, a in (pilot.get("answers") or {}).items():
            print(f"  問い {key}: {a.get('choice') or ''} {a.get('text') or ''}  ({sec(a.get('shownAt'), a.get('answeredAt'))})")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
