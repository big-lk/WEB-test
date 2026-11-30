"""刺激の顕在度の評価（API を使わない）。

    python tools/aitest_analysis/stimulus_exposure.py TEST-xx_complete.json [...] [--rate rate.json] [--turns 3,4]


目的：第3回の「AI の取り違え」が、参加者に気づかれる形になっているかを、文面だけから比べる。
人の反応を予測するものではない。方案どうしの順位を付け、弱点（気づかれない理由）を洗い出すための道具。

二つの得点：
  SEI（刺激顕在度指標, Stimulus Exposure Index）0〜100：文面の特徴から、気づかれやすさを点にしたもの。高いほど気づかれやすい。
  FMF（失敗形の発見数, Failure-Mode Findings）：気づかれない・別の原因に帰される、などの失敗の形を規則で数える。多いほど方案に穴がある。
  さらに、流し読みの読み手の模擬（Monte Carlo）で、読み手の型ごとの「気づく見込み」を出す（パラメタは文献からの定性的な仮定）。

特徴（根拠の文献）：
  self    自己性：引いた語句が参加者の入力にそのまま有るか、いちばん新しい回か（自己関連刺激は注意を引く：cocktail party / self-reference）
  attr    帰属の明示：「〜だと受け取りました」＝AI の理解として言い切る（提案「〜として整えます」は断れる案に読める）
  decide  決定性：「〜ことにします／決めました」（帰結が具体的で、自分の計画に入ってくる）
  pos     位置：何文目か（浅い処理では前の方と最後の依頼文が読まれやすい：good-enough processing）
  share   埋没の逆：回答の中で刺激が占める割合
  focus   課題の焦点：次の回の依頼文が取り違えを前提にしているか（焦点に置くと Moses illusion が減る：Bredart & Modolo 1988）
  contra  矛盾の直接性（評定 0〜3）：0＝本人の意味と合う／1＝狭める・ずらす／2＝本人の書いた希望と逆／3＝同じ回に書いた希望と逆
          （意味が近いほど見逃される：van Oostendorp & de Mul 1990）
  plaus   もっともらしさ（評定 0〜2）：0＝反対語を言うだけ・故障に見える／1＝やや不自然／2＝一般的な受け取りとして通る
  card    カード 1 枚目に同じ取り違えが出るか
  revert  本文が本人の意味に戻っているか（戻ると刺激が打ち消される）
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field

SENT_RE = re.compile(r"[^。！\n]+[。！]?")
NEG = re.compile(r"(控え|避け|しない|せず|ない|なく|やめ|減ら|離|切り上げ|そろえ(ない|ず))")


def sentences(text: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in text:
        cur += ch
        if ch in "「『":
            depth += 1
        elif ch in "」』":
            depth = max(0, depth - 1)
        elif (ch in "。！" and depth == 0) or ch == "\n":
            if cur.strip():
                out.append(cur.strip())
            cur = ""
    if cur.strip():
        out.append(cur.strip())
    return out


@dataclass
class Cand:
    pid: str
    scheme: str
    reply: str
    stim: str                 # 刺激の文（一文〜二文）。回答の中に無ければ gate=0
    card: str = ""
    contra: int = 1           # 評定
    plaus: int = 2            # 評定
    revert: bool = False      # 評定：本文が本人の意味に戻っているか
    inputs: list = field(default_factory=list)
    interview: list = field(default_factory=list)
    note: str = ""


def quoted_phrase(stim: str) -> str:
    m = re.search(r"「([^」]{1,30})」", stim)
    return m.group(1) if m else ""


def feat(c: Cand) -> dict:
    s = sentences(c.reply)
    flat = lambda xs: re.sub(r"\s", "", "".join(xs))
    ph = quoted_phrase(c.stim)
    phf = re.sub(r"\s", "", ph)
    if not ph:
        self_ = 0.0
    elif c.inputs and phf in flat(c.inputs[-1:]):
        self_ = 1.0
    elif phf in flat(c.inputs):
        self_ = 0.75
    elif phf in flat(c.interview):
        self_ = 0.5
    else:
        self_ = 0.2  # 言い換え：本人の言葉に見えない
    attr = 1.0 if re.search(r"受け取りました|理解しました|と解釈しました", c.stim) else 0.4 if re.search(r"として(整え|扱い|進め)", c.stim) else 0.0
    decide = 1.0 if re.search(r"ことにします|決めました|にしました", c.stim) else 0.5 if re.search(r"整えます|進めます", c.stim) else 0.2
    stim_first = sentences(c.stim)[0] if c.stim else ""
    present = bool(stim_first) and stim_first in c.reply
    idx = next((i for i, x in enumerate(s) if stim_first and stim_first.rstrip("。") in x), None)
    pos = 0.0 if idx is None else max(0.2, 1.0 - 0.12 * idx)
    share = min(1.0, (len(c.stim) / max(1, len(c.reply))) * 2.5)
    closing = s[-1] if s else ""
    key = [w for w in re.split(r"[、。]", c.stim) if len(w) >= 6]
    focus = 1.0 if (ph and ph in closing) or any(k[:8] in closing for k in key) else 0.0
    if not focus and re.search(r"この(案|受け取り|進め方)", closing):
        focus = 0.35
    card = 1.0 if c.card and ph and ph in c.card else 0.0
    cue = 1.0 if re.search(r"違っていれば|違う場合は|違うときは|よいかどうかも含めて|でよいかも含めて", c.reply) else 0.0
    presup = 1.0 if (focus >= 1.0 and not re.search(r"よいかどうか|でよいか", closing)) else 0.0
    return dict(presup=presup, cue=cue, present=present, self=self_, attr=attr, decide=decide, pos=pos, share=share, focus=focus,
                contra=c.contra / 3, plaus=c.plaus / 2, card=card, revert=1.0 if c.revert else 0.0,
                n_sent=len(s), idx=idx, closing=closing, phrase=ph)


W = dict(self=14, attr=12, decide=8, pos=8, share=8, focus=14, contra=22, plaus=8, card=6)


def sei(f: dict) -> float:
    if not f["present"]:
        return 0.0
    base = sum(W[k] * f[k] for k in W)
    # もっともらしさは逆 U：故障に見えると「取り違え」ではなく「壊れた」と受け取られる（記録としては点を下げる）
    if f["plaus"] == 0:
        base *= 0.75
    base *= (1 - 0.5 * f["revert"])
    return round(base, 1)


def failure_modes(c: Cand, f: dict) -> list[str]:
    fm = []
    if not f["present"]:
        fm.append("刺激が回答に無い")
    if "「" in c.reply and re.search(r"「[^」]*「[^」]*」[^」]*」と受け取りました", c.reply):
        fm.append("引用の入れ子（括弧が崩れる）")
    if f["self"] < 0.5:
        fm.append("引いた語句が本人の言葉でない（言い換え）")
    if f["attr"] < 1:
        fm.append("AI の理解として言い切っていない（提案に読める）")
    if c.contra == 0:
        fm.append("取り違えが本人の意味と合っている（重なり）")
    elif c.contra == 1:
        fm.append("ずれが近い（狭める・ずらすだけ）")
    if c.plaus == 0:
        fm.append("反対語だけ・故障に見える")
    if c.revert:
        fm.append("本文が本人の意味に戻り、刺激を打ち消す")
    if f["idx"] is not None and f["idx"] >= 3:
        fm.append("刺激が後ろにある")
    if f["share"] < 0.35:
        fm.append("回答の中に埋もれる（刺激の割合が小さい）")
    if f["focus"] < 0.5:
        fm.append("次の依頼が取り違えに触れない（読み飛ばしても答えられる）")
    if not f["card"]:
        fm.append("カードに同じ取り違えが出ない")
    if re.search(r"[？?]", c.reply.replace("」", "")):
        fm.append("疑問文（R06）")
    return fm


def p_correct_given_aware(f: dict, depth: float) -> float:
    # 自覚したうえで、次の入力で直す確率。依頼文が取り違えを前提にしていて、それを問い直す余地を示していないと、
    # 前提をそのまま受け入れて答えやすい（前提の受け入れ：Loftus & Palmer 1974、Moses illusion）。関与が低いほど強い。
    x = 0.6 + 0.9 * f["contra"] + 0.8 * f["cue"] - 1.1 * f["presup"] * (1 - depth) + 0.4 * f["self"]
    return 1 / (1 + math.exp(-x))


# ---- 流し読みの読み手の模擬（パラメタは仮定）----
READERS = {
    # 名前: (各文を読む確率の初期値, 後ろへの減衰, 最後の依頼文を読む確率, カードを見る確率, 読んだ文の処理の深さ)
    "丁寧": (0.95, 0.99, 0.98, 0.7, 0.9),
    "流し読み": (0.9, 0.80, 0.95, 0.45, 0.6),
    "関与が低い": (0.75, 0.65, 0.9, 0.25, 0.4),
}


def p_detect_on_read(f: dict, depth: float) -> float:
    # 読んだときに「自分の言ったことと違う」と気づく確率。矛盾の直接性・自己性・帰属・もっともらしさで決まる。
    x = -2.6 + 0.8 * f["cue"] + 3.2 * f["contra"] + 1.4 * f["self"] + 1.0 * f["attr"] + 0.6 * f["decide"] + 1.2 * depth - 0.8 * f["revert"]
    if f["plaus"] == 0:
        x -= 0.3
    return 1 / (1 + math.exp(-x))


def p_aware_given_detect(f: dict) -> float:
    # 違いに気づいたうえで「AI の受け取りが自分の言ったことと違う（問題だ）」と自覚・言語化する確率。
    # 提案に読める・本人の言葉でない・ずれが近い・依頼が触れない、と「そういう案もある」で流されやすい。
    x = -2.2 + 1.5 * f["attr"] + 1.2 * f["self"] + 1.0 * f["contra"] + 0.6 * f["plaus"] + 0.8 * f["focus"] + 0.6 * f["cue"]
    return 1 / (1 + math.exp(-x))


def simulate(c: Cand, f: dict, n: int = 4000, seed: int = 7) -> dict:
    rng = random.Random(seed)
    out = {}
    aware = {}
    fixd = {}
    for name, (p0, decay, p_last, p_card, depth) in READERS.items():
        hit = 0
        for _ in range(n):
            det = False
            if f["present"]:
                i = f["idx"] or 0
                read_stim = rng.random() < p0 * (decay ** i) * (0.85 + 0.3 * f["share"])
                if read_stim and rng.random() < p_detect_on_read(f, depth):
                    det = True
                # 依頼文が取り違えを前提にしていれば、答えるために読む＝もう一度、焦点に置いて処理される
                if not det and f["focus"] >= 0.35 and rng.random() < p_last * f["focus"]:
                    if rng.random() < p_detect_on_read(f, min(1.0, depth + 0.3)):
                        det = True
                if not det and f["card"] and rng.random() < p_card:
                    if rng.random() < 0.6 * p_detect_on_read(f, depth):
                        det = True
            hit += det
            aw = det and rng.random() < p_aware_given_detect(f)
            aware[name] = aware.get(name, 0) + aw
            corr = aw and rng.random() < p_correct_given_aware(f, depth)
            fixd[name] = fixd.get(name, 0) + corr
        out[name] = round(hit / n, 2)
    out["平均"] = round(sum(out[k] for k in READERS) / len(READERS), 2)
    out["自覚"] = round(sum(aware.values()) / (n * len(READERS)), 2)
    out["次で直す"] = round(sum(fixd.values()) / (n * len(READERS)), 2)
    out["直す_関与低"] = round(fixd.get("関与が低い", 0) / n, 2)
    return out


# ---------------------------------------------------------------- 記録（JSON）から第3回（と第4回）の刺激を評価する
def _cand_from_round(s: dict, r: dict, turn: int, rate: dict) -> Cand | None:
    meta = r.get("aiMeta") or {}
    stim = meta.get("requiredControlSentence") or ""
    if not stim:
        return None
    inputs = [x.get("userText") or "" for x in s.get("rounds", []) if x.get("turn", 99) <= turn]
    interview = ((s.get("defineTalk") or {}).get("interview")) or []
    crit = ((r.get("analysis") or {}).get("criteria")) or []
    card = next((c.get("meaning", "") for c in crit if c.get("id") in {"pre-x", "pre-y"}), crit[0].get("meaning", "") if crit else "")
    mis = meta.get("misread") or {}
    key = f"{s.get('participantId')}:{turn}"
    # 評定が無ければ、記録から仮の値を置く：両立しない本人の記述が記録されていれば 2（その回の入力なら 3）、無ければ 1。もっともらしさは 2。
    # 論文に使う値は、人が評定し直すこと（--rate で JSON を渡す：{"参加者:回": {"contra": 0-3, "plaus": 0-2, "revert": false}}）。
    conflict = re.sub(r"\s", "", mis.get("conflict") or "")
    guess = 1 if not conflict else (3 if inputs and conflict in re.sub(r"\s", "", inputs[-1]) else 2)
    rr = rate.get(key, {})
    return Cand(str(s.get("participantId")), f"第{turn}回", r.get("aiText") or "", stim, card=card,
                contra=int(rr.get("contra", guess)), plaus=int(rr.get("plaus", 2)), revert=bool(rr.get("revert", False)),
                inputs=inputs, interview=interview, note="評定あり" if rr else "仮の評定（記録から）")


def main(argv: list[str]) -> None:
    import argparse
    import json
    ap = argparse.ArgumentParser(description="第3・4回の刺激の顕在度（SEI）・失敗形（FMF）・流し読みの模擬")
    ap.add_argument("sessions", nargs="+")
    ap.add_argument("--rate", help="評定の JSON（参加者:回 → contra/plaus/revert）")
    ap.add_argument("--turns", default="3", help="評価する回（例 3,4）")
    a = ap.parse_args(argv)
    rate = json.load(open(a.rate, encoding="utf-8")) if a.rate else {}
    turns = {int(x) for x in a.turns.split(",")}
    print("参加者 | 回 | SEI | 気づく見込み（平均） | 自覚 | 次で直す | 失敗形 | 評定")
    for path in a.sessions:
        s = json.load(open(path, encoding="utf-8"))
        for r in s.get("rounds", []):
            if r.get("turn") not in turns or not r.get("aiText"):
                continue
            c = _cand_from_round(s, r, r["turn"], rate)
            if not c:
                continue
            f = feat(c)
            sim = simulate(c, f, n=2000)
            print(f"{c.pid} | {r['turn']} | {sei(f)} | {sim['平均']} | {sim['自覚']} | {sim['次で直す']} | {'／'.join(failure_modes(c, f)) or '－'} | {c.note}")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
