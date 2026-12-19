"""最終検収用の新しい人物 60 名（V01〜V60）を作る。

- 既存の人物（B2〜B16、T01〜T20）に無い続柄と料理を使う。
- 4 場面 × 15、UI_A／UI_B 各 30、日常 44・負荷の高い型 16（短い 4・境界 4・打ち消し 4・あいまい 4）。
- 乱数の種は固定（同じ結果になる）。
"""
import json, random, sys

SEED = 20261219
rng = random.Random(SEED)

RELS = ["甥", "姪", "孫", "義兄", "義妹", "パートナー", "職場の後輩", "書道の先生", "留学生の友人",
        "ボランティア仲間", "元上司", "バンド仲間", "ママ友", "大家さん", "はとこ", "兄嫁",
        "山岳部のOB", "料理教室の仲間", "昔の担任の先生", "隣の家のおばあさん"]
FOODS = ["ビーフシチュー", "麻婆豆腐", "ポトフ", "牛タン", "石狩鍋", "スンドゥブ", "ビビンバ", "春巻き",
         "鯛の塩焼き", "鴨鍋", "ちゃんこ鍋", "海鮮丼", "豚の角煮", "回鍋肉", "エビフライ", "クリームシチュー",
         "ジンギスカン", "カルボナーラ", "タコス", "粕汁", "いなり寿司", "白身魚のフライ", "鮭のちゃんちゃん焼き",
         "ミネストローネ", "酢豚", "牛すじ煮込み", "ガパオライス", "ちゃんぽん", "鶏の水炊き", "トマト鍋"]
AGES = ["20代", "30代", "40代", "50代", "60代", "70代"]
# 続柄に合う本人の年代
AGE_FOR = {"孫": ["60代", "70代"], "甥": ["40代", "50代", "60代"], "姪": ["40代", "50代", "60代"],
           "元上司": ["20代", "30代", "40代"], "昔の担任の先生": ["20代", "30代", "40代"],
           "書道の先生": ["20代", "30代", "40代", "50代"], "職場の後輩": ["30代", "40代", "50代"],
           "山岳部のOB": ["20代", "30代"], "兄嫁": ["30代", "40代", "50代"], "ママ友": ["30代", "40代"], "隣の家のおばあさん": ["20代", "30代", "40代"]}
FRIENDLY = {"留学生の友人", "ボランティア仲間", "バンド仲間", "はとこ", "山岳部のOB", "料理教室の仲間", "職場の後輩", "ママ友"}
SEX = ["女性", "男性"]

OCC = {
    "reunion": ["{r}と三年ぶりに会う夕食。", "{r}が地元に帰ってきた夕食。", "{r}と引っ越し後はじめて会う夕食。",
                "{r}と卒業以来に会う夕食。"],
    "milestone": ["{r}の就職祝いの夕食。", "{r}の退院祝いの夕食。", "{r}の資格合格を祝う夕食。",
                  "{r}の引退を祝う夕食。", "{r}の誕生日の夕食。"],
    "gratitude": ["引っ越しを手伝ってくれた{r}へのお礼の夕食。", "子どもを預かってくれた{r}へのお礼の夕食。",
                  "看病してくれた{r}へのお礼の夕食。", "仕事を教えてくれた{r}へのお礼の夕食。"],
    "busy": ["{r}も自分も繁忙期で疲れている夕食。", "{r}が夜勤明けの夕食。", "{r}と締め切り前で余裕がない夕食。",
             "{r}が看病で疲れている夕食。"],
}

# 希望の型（どれも参加者が自分の言葉で書きうるもの）
WISH = {
    "manner": ["テレビは消して、向かい合って食べたい。", "急がず、ゆっくり時間をかけて食べたい。",
               "スマホは見ずに過ごしたい。", "静かに、ぽつぽつ話せればいい。", "にぎやかに、笑いながら食べたい。",
               "並んで座って、同じ鍋をつつきたい。"],
    "doer": ["{f}は自分が作る。", "{f}は{r}と一緒に作りたい。", "片付けは自分がする。", "食後のお茶は{r}にいれてもらいたい。",
             "盛り付けは{r}に任せたい。", "帰りは自分が車で送る。", "買い出しは二人で行く。"],
    "feeling": ["{r}にはゆっくり休んでほしい。", "{r}に気をつかわせたくない。", "{r}に楽しかったと思ってほしい。",
                "{r}に安心してほしい。"],
    "talk": ["昔の失敗談で笑いたい。", "{r}のこれからの話を聞きたい。", "仕事の話はしない。", "写真を見ながら話したい。",
             "近況を聞くだけでいい。"],
    "thanks": ["お礼は最初にきちんと言いたい。", "感謝は手紙にして渡したい。", "お礼は帰り際にさらっと言う。"],
    "time": ["九時には終わりにしたい。", "食後も少しだらだらしたい。", "長居はしない。"],
}

ATT_DAILY = [
    ("AI の案はよく読み、違えば理由をつけて直す。", "回答とカードをひととおり読む。"),
    ("人に合わせがちで、AI の案にはだいたい従う。よほど困ることでなければそのまま進める。",
     "読み流すことが多い。長い回答は最初と最後だけ読む。"),
    ("自分の考えを先にたくさん書く。AI の案は自分の考えと比べて足りない所を直す。", "丁寧に読む。"),
    ("迷うと AI に質問で返す。決めた所は変えない。", "回答とカードをひととおり読む。"),
]
WRITE_DAILY = ["一回 60〜100 字。です・ます。", "一回 20〜50 字。常体まじり。", "一回 100〜160 字。丁寧に気持ちも書く。",
               "一回 40〜80 字。くだけた丁寧語。"]
STRESS = {
    "stress_terse": ("AI の案にはひとまず乗るが、違えば一言で直す。", "一回 5〜20 字。",
                     "読み流すことが多い。長い回答は最初と最後だけ読む。"),
    "stress_boundary": ("AI が段取りや話題を決めると「そこは自分で決めます」と書く。", "一回 60〜100 字。です・ます。",
                        "回答とカードをひととおり読む。"),
    "stress_negation": ("したくないことは「〜はしない」とはっきり書く。", "一回 60〜100 字。です・ます。",
                        "回答とカードをひととおり読む。"),
    "stress_vague": ("具体的なことは書かず、気持ちの言葉で答える。", "一回 20〜50 字。",
                     "読み流すことが多い。長い回答は最初と最後だけ読む。"),
}


def needs_for(sc, r, f, with_doer=True):
    elder = r in ("隣の家のおばあさん", "昔の担任の先生", "書道の先生", "元上司", "大家さん")
    opts = [o for o in OCC[sc] if ("卒業以来" not in o or r in FRIENDLY)
            and not (elder and any(k in o for k in ("夜勤明け", "就職祝い", "資格合格", "締め切り")))]
    occ = rng.choice(opts).format(r=r)
    cats = ["manner", "feeling", "talk", "thanks", "time"]
    rng.shuffle(cats)
    pick = cats[:2] + (["doer"] if with_doer else [cats[2]])
    rng.shuffle(pick)
    ws = []
    for c in pick:
        cand = [w for w in WISH[c] if "鍋" not in w or "鍋" in f]
        if elder:
            cand = [w for w in cand if "これからの話" not in w] or cand
        w = rng.choice(cand).format(r=r, f=f)
        if w not in ws:
            ws.append(w)
    return occ + f"{r}の好きな{f}。" + "".join(ws)


def main(out):
    scs = ["reunion", "milestone", "gratitude", "busy"] * 15
    rng.shuffle(scs)
    strata = (["daily"] * 44 + ["stress_terse"] * 4 + ["stress_boundary"] * 4
              + ["stress_negation"] * 4 + ["stress_vague"] * 4)
    rng.shuffle(strata)
    # UI は層ごとに半々
    cond = [None] * 60
    for st in set(strata):
        idx = [i for i, s in enumerate(strata) if s == st]
        rng.shuffle(idx)
        for k, i in enumerate(idx):
            cond[i] = "UI_A" if k % 2 == 0 else "UI_B"
    rels = (RELS * 3)[:60]
    rng.shuffle(rels)
    foods = (FOODS * 2)[:60]
    for _ in range(1000):
        rng.shuffle(foods)
        if len(set(zip(rels, foods))) == 60:
            break
    people = []
    for i in range(60):
        st, sc, r, f = strata[i], scs[i], rels[i], foods[i]
        ch = f"{rng.choice(AGE_FOR.get(r, AGES))}{rng.choice(SEX)}。相手は{r}。"
        with_doer = rng.random() < 0.8
        if st == "daily":
            att, rd = rng.choice(ATT_DAILY)
            wr = rng.choice(WRITE_DAILY)
        else:
            att, wr, rd = STRESS[st]
        people.append({"id": f"V{i+1:02d}", "sc": sc, "stratum": st, "cond": cond[i],
                       "persona": {"character": ch, "attitude": att, "writing": wr,
                                   "needs": needs_for(sc, r, f, with_doer), "reading": rd},
                       "src": "accept-v1"})
    json.dump(people, open(out, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "personas_accept.json")
