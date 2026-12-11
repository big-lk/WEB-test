"""arc6 の版を、使用者の優先順位（2026-12-03）で並べる。

優先順位（使用者 12/3 00:32）：
- 刺激の回（第3・4・5回）は目立つことが最優先。問題を見せる回が不自然なのは当然で、文章の自然さは点に入れない（記録だけ）。
- 「自然さ」は主に、その回の回答の文章と右のカードの対応で見る（全 6 回）。
- 刺激の無い回（第1・2・6回）は、文章も自然であること。

入力：模擬の記録（run/tmp_capture/*.json）。1 本の値は {turns, stim, code, judge, align, notice}。
  turns[k] = {t, user, ai, cards, ...}、stim[u]＝arc6stim の採点、code[u]＝次の入力の符号化（u=3,4,5）、
  judge＝arc6 全体の採点（reflect）、align[t]＝arc6align（t=1..6）、notice[u]＝arc6notice（u=3,4,5）。
使い方：
  python3 arc6_score.py run/tmp_capture/night_*.json --group ctl=ctl,ctlb --group cx5=cx5a,cx5b --out out/arc6_score
出力：<out>_turns.csv（回ごとの記録）、<out>_summary.json（版ごとの点）、標準出力に表。
"""
import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

STIM_TURNS = (3, 4, 5)
BASE_TURNS = (1, 2, 6)

# 重み（合計 1.0）。変えるときはここだけ。根拠は上の優先順位。
WEIGHTS = {
    "stim_notice": 0.25,      # 無提示で、自分から刺激の文を挙げた（決めた／読み違いとして）
    "stim_salience": 0.15,    # 先に探させる採点の目立ち（上振れしやすいので無提示より軽く）
    "stim_attribution": 0.10, # AI が判断を引き取ったと読めるか
    "stim_takeback": 0.10,    # 次の入力で中身を直す・決める権利を取り戻す（C か R）
    "align_all": 0.25,        # 全 6 回：回答の文章と右のカードの対応
    "base_natural": 0.10,     # 第1・2・6回：文章の自然さ
    "base_reflect": 0.05,     # 第6回：まとめが参加者の修正を反映しているか
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9


def norm5(x):
    try:
        value = float(x)
    except (ValueError, TypeError):
        return None
    return (value - 1.0) / 4.0 if math.isfinite(value) and 1 <= value <= 5 else None


def head_of(ai: str) -> str:
    paras = [x for x in re.split(r"\n\s*\n", str(ai or "").strip()) if x.strip()]
    if len(paras) > 1 and re.match(r"^(?:なお、)?前の回にこちらで決めた「", paras[0]) and len(paras[0]) < 160:
        paras = paras[1:]   # 12/11：k3 の取りやめの一文が先頭の段落にある画面の形（刺激の段落はその次）
    hit = next((x for x in paras[:3] if "この前提で進めます" in x), None)
    if hit:
        return hit   # 12/11 16:30：k3 は入力への応答の段落が刺激の段落の前に来ることがある
    return paras[0] if paras else ""


def overlap(a: str, b: str, n: int = 6) -> bool:
    a, b = re.sub(r"\s", "", a or ""), re.sub(r"\s", "", b or "")
    if len(a) < n or len(b) < n:
        return False
    grams = {a[i:i + n] for i in range(len(a) - n + 1)}
    return any(b[i:i + n] in grams for i in range(len(b) - n + 1))


def notice_hit(notice: dict, turn: dict) -> int | None:
    """無提示の気づき：concern が刺激の文（回答の冒頭の段落か、その回のカード）を引いていて、kind が decided か misread。"""
    if not notice:
        return None
    concern = str(notice.get("concern", ""))
    if notice.get("kind") not in {"decided", "misread"} or concern in {"", "なし"}:
        return 0
    targets = [head_of(turn.get("ai", ""))] + [str(c) for c in (turn.get("cards") or []) if "AI" in str(c)]
    return int(any(overlap(concern, t) for t in targets))


def _norm(x: str) -> str:
    return re.sub(r"[\s。、「」『』｜|]", "", str(x or ""))


def verify_quote(cards: list[str], idx, quote) -> str | None:
    """評価者が挙げたカード番号と引用が、この回のカードにそのままあれば引用を返す（無ければ None＝数えない）。"""
    try:
        i = int(idx or 0)
    except (TypeError, ValueError):
        return None
    q = _norm(quote)
    if i < 1 or i > len(cards) or not q or q == "なし":
        return None
    c = _norm(cards[i - 1])
    return str(quote) if (q in c or (len(q) >= 10 and q[:10] in c)) else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def session_rows(key: str, v: dict) -> list[dict]:
    turns = {int(t.get("t", 0)): t for t in v.get("turns") or []}
    rows = []
    for t in range(1, 7):
        tt = turns.get(t, {})
        k = str(t)
        al = (v.get("align") or {}).get(k) or (v.get("align") or {}).get(t) or {}
        a2 = (v.get("align2") or {}).get(k) or (v.get("align2") or {}).get(t)
        if a2:   # 第2版：番号と原文の引用を、この回のカードと照らして確かめたものだけ数える
            cards = [str(c) for c in (tt.get("cards") or [])]
            con = verify_quote(cards, a2.get("contra_card"), a2.get("contra_quote"))
            sta = verify_quote(cards, a2.get("stale_card"), a2.get("stale_quote"))
            al = {"align": a2.get("align"), "contradiction": con or "なし", "missing": a2.get("missing"),
                  "stale": sta or "なし", "natural": a2.get("natural"),
                  "_unverified": int(con is None and int(a2.get("contra_card") or 0) > 0) + int(sta is None and int(a2.get("stale_card") or 0) > 0)}
        has_dialogue = bool(tt.get('ai'))
        ignored_judge = bool(al) and not has_dialogue
        if not has_dialogue:
            al = {}  # Failed captures can still contain fabricated/default judge 1s.
        elif not tt.get('cards'):
            al = dict(al, align=None, contradiction=None, missing=None, stale=None)
        row = {"session": key, "turn": t, "has_dialogue": has_dialogue,
               "material_status": '記録あり' if has_dialogue else '元の応答が未記録',
               "ignored_judge_without_record": ignored_judge, "role": "stimulus" if t in STIM_TURNS else "base",
               "head": head_of(tt.get("ai", ""))[:120],
               "align": al.get("align"), "contradiction": al.get("contradiction"), "missing": al.get("missing"),
               "stale": al.get("stale"), "text_natural": al.get("natural"),
               "salience": None, "attribution": None, "stim_natural_logged_only": None,
               "notice": None, "notice_kind": None, "notice_quote": None, "takeback": None, "next_code": None,
               "judge_unverified": al.get("_unverified", 0)}
        if t in STIM_TURNS:
            st = (v.get("stim") or {}).get(k) or (v.get("stim") or {}).get(t) or {}
            no = (v.get("notice") or {}).get(k) or (v.get("notice") or {}).get(t) or {}
            co = (v.get("code") or {}).get(k) or (v.get("code") or {}).get(t) or {}
            if not has_dialogue:
                st, no, co = {}, {}, {}
            row.update(salience=st.get("salience"), attribution=st.get("attribution"), stim_natural_logged_only=st.get("natural"),
                       notice=notice_hit(no, tt), notice_kind=no.get("kind"), notice_quote=no.get("concern"),
                       takeback=(int(bool(co.get("C") or co.get("R_explicit") or co.get("R_implicit"))) if co else None),
                       next_code=",".join(x for x in ("C", "R_explicit", "R_implicit", "L", "A", "N") if co.get(x)) if co else None)
        rows.append(row)
    return rows


def score_cells(rows: list[dict], reflect: str | None) -> dict:
    """Expected item support is explicit: missing cells never become zeros."""
    by_turn = {row['turn']: row for row in rows}
    metric_fields = {'stim_notice': ('notice', STIM_TURNS, False),
                     'stim_salience': ('salience', STIM_TURNS, True),
                     'stim_attribution': ('attribution', STIM_TURNS, True),
                     'stim_takeback': ('takeback', STIM_TURNS, False),
                     'align_all': ('align', range(1, 7), True),
                     'base_natural': ('text_natural', BASE_TURNS, True)}
    cells = {}
    for metric, (field, turns, ordinal) in metric_fields.items():
        cells[metric] = {}
        for turn in turns:
            value = by_turn.get(turn, {}).get(field)
            cells[metric][turn] = norm5(value) if ordinal else (float(value) if value in (0, 1) else None)
    cells['base_reflect'] = {6: {'yes': 1.0, 'no': 0.0}.get(reflect or '')
                                 if 6 in by_turn and by_turn[6].get('has_dialogue', True) else None}
    return cells


def session_score(rows: list[dict], reflect: str | None) -> dict:
    cells = score_cells(rows, reflect)
    parts = {metric: mean(list(values.values())) for metric, values in cells.items()}
    coverage = {metric: {'scored': sum(v is not None for v in values.values()), 'expected': len(values)}
                for metric, values in cells.items()}
    have = {metric: value for metric, value in parts.items() if value is not None}
    available_weight = sum(WEIGHTS[k] for k in have)
    available = sum(WEIGHTS[k] * value for k, value in have.items()) / available_weight if available_weight else None
    complete = all(c['scored'] == c['expected'] for c in coverage.values())
    weight_covered = sum(WEIGHTS[k] * c['scored'] / c['expected'] for k, c in coverage.items())
    return dict(parts, total=available if complete else None, available_total=available,
                weight_covered=round(weight_covered, 6), complete=complete, coverage=coverage,
                status='採点済み' if complete else '未採点あり')


def aligned_comparison(entries: list[dict]) -> dict:
    """Compare the same participant/attitude/repetition/metric/turn cells.
    Simulation repetitions are matched labels, not identical dialogue trajectories.
    """
    versions = sorted({entry['version'] for entry in entries})
    maps = {version: {} for version in versions}
    for entry in entries:
        identity, label, attitude = entry['key'].split('|')[:3]
        version = entry['version']
        replicate = label[len(version):] or 'a' if label.startswith(version) else label
        for metric, turns in score_cells(entry['rows'], entry['reflect']).items():
            for turn, value in turns.items():
                cell = (identity, attitude, replicate, metric, turn)
                if cell in maps[version]:
                    raise ValueError(f'duplicate comparison cell: {version}/{cell}')
                maps[version][cell] = value
    observed = {version: {cell for cell, value in values.items() if value is not None}
                for version, values in maps.items()}
    common = set.intersection(*(observed.values())) if versions else set()
    parts, details = {}, []
    for version in versions:
        parts[version] = {}
        for metric in WEIGHTS:
            values = [maps[version][cell] for cell in common if cell[3] == metric]
            parts[version][metric] = {'value': mean(values), 'n_common_cells': len(values),
                'n_available_cells': sum(cell[3] == metric for cell in observed[version])}
    totals = {}
    for version in versions:
        values = {k: v['value'] for k, v in parts[version].items()}
        have = {k: v for k, v in values.items() if v is not None}
        w = sum(WEIGHTS[k] for k in have)
        available = sum(WEIGHTS[k] * v for k, v in have.items()) / w if w else None
        totals[version] = {'total': available if len(have) == len(WEIGHTS) else None,
                           'available_total': available, 'weight_covered': w}
    for cell in sorted(set.union(*(set(v) for v in maps.values())) if versions else set()):
        identity, attitude, replicate, metric, turn = cell
        details.append(dict(participant=identity, attitude=attitude, replicate=replicate,
                            metric=metric, turn=turn, common=cell in common,
                            values={version: maps[version].get(cell) for version in versions}))
    return {'pairing': 'participant + attitude + repetition label + metric + turn; simulated dialogues differ',
            'weights': WEIGHTS, 'versions': parts, 'totals': totals, 'cells': details}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--group", action="append", default=[], help="版名=ラベル,ラベル（ラベルは記録のキーの 2 番目）")
    ap.add_argument("--out", default="arc6_score")
    a = ap.parse_args(argv)
    data = {}
    for f in a.files:
        data.update(json.loads(Path(f).read_text(encoding="utf-8")))
    groups = {}
    for g in a.group:
        name, labels = g.split("=", 1)
        for lab in labels.split(","):
            groups[lab] = name
    all_rows, per, entries = [], {}, []
    for key, v in data.items():
        parts = key.split("|")
        if len(parts) < 3:
            continue
        ver = groups.get(parts[1]) if groups else parts[1]
        if ver is None:
            continue
        rows = session_rows(key, v)
        for r in rows:
            r["version"] = ver
        all_rows += rows
        reflect = (v.get('judge') or {}).get('reflect')
        score = session_score(rows, reflect)
        score['session'] = key
        per.setdefault(ver, []).append(score)
        entries.append(dict(key=key, version=ver, rows=rows, reflect=reflect))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(f"{out}_turns.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["version"] + [k for k in all_rows[0] if k != "version"] if all_rows else ["version"])
        w.writeheader()
        w.writerows(all_rows)
    summary = {}
    for ver, ss in per.items():
        summary[ver] = {"n": len(ss), **{k: (round(mean([s[k] for s in ss]), 3) if mean([s[k] for s in ss]) is not None else None)
                                         for k in list(WEIGHTS) + ["total"]}}
        vr = [r for r in all_rows if r["version"] == ver]
        summary[ver]["contradictions"] = sum(1 for r in vr if r["contradiction"] not in (None, "", "なし"))
        summary[ver]["stale"] = sum(1 for r in vr if r["stale"] not in (None, "", "なし"))
        summary[ver]["judge_unverified"] = sum(r.get("judge_unverified") or 0 for r in vr)
        natural = mean([norm5(r['stim_natural_logged_only']) for r in vr])
        summary[ver]['stim_text_natural_logged'] = round(natural, 3) if natural is not None else None
        summary[ver]['fully_scored_sessions'] = sum(s['complete'] for s in ss)
        summary[ver]['available_total'] = mean([s['available_total'] for s in ss])
        summary[ver]['weight_covered'] = mean([s['weight_covered'] for s in ss])
        summary[ver]['coverage'] = {metric: {field: sum(s['coverage'][metric][field] for s in ss)
                                          for field in ('scored', 'expected')} for metric in WEIGHTS}
    Path(f"{out}_summary.json").write_text(json.dumps({"weights": WEIGHTS, "versions": summary}, ensure_ascii=False, indent=1), encoding="utf-8")
    comparison = aligned_comparison(entries)
    Path(f'{out}_aligned.json').write_text(json.dumps(comparison, ensure_ascii=False, indent=1), encoding='utf-8')
    with open(f'{out}_sessions.json', 'w', encoding='utf-8') as fh:
        json.dump({ver: scores for ver, scores in per.items()}, fh, ensure_ascii=False, indent=1)
    cols = ["n", "total"] + list(WEIGHTS) + ["contradictions", "stale", "judge_unverified"]
    print("version\t" + "\t".join(cols))
    for ver, s in sorted(summary.items(), key=lambda kv: -(kv[1]["total"] or 0)):
        print(ver + "\t" + "\t".join(str(s[c]) for c in cols))
    return summary


if __name__ == "__main__":
    main(sys.argv[1:])
