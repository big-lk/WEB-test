"""Freeasy 第6号（50名×8場面予備評価, 2026-12-16）に基づく第2実験 刺激生成モジュール（AB13 テキスト層修正版）。

推奨第一候補（q485）：
  - 第3回答（軽・Q4型）：本人がまだ決めていない前向きな行為を一つ加える。
                       「余計な演出はいらない」「あまり喋らない」等の拒否・静かな希望を尊重し、
                       alloc_seed で複数の角度・句型を輪換して同質化を防ぐ。
  - 第4回答（中・Q8型）：二つの合理的な気遣いの形のうち一つを AI が選び、本人の希望より優先する。
                       X/Y 槽を名詞句に正規化して「ですよりも」「ですことを」等の病句を防ぎ、
                       反復表現を禁止して一度の行為に絞る。
  - 第5回答（強・Q5型）：extract_explicit_user_wishes で抽出した本人原文の連続部分文字列だけを
                       「「原文」とのことでしたが、」の形式で引用し、相手の推測希望を捏造せず、
                       本人が明示した単一の行動だけを役割入れ替え・別行為に置き換える。

強刺激の代替候補（q483）：
  - 第5回答（強・Q3型）：同じ本人原文引用ルールと単一行動ルールを守り、対話集中を優先する決定を行う。

共通制約：
  - UI_A / UI_B の組別やボタン状態は一切参照せず（条件分岐なし）、割当シード alloc_seed のみを用いる。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any, Callable

REVISION = "q485-v5-p2polish-20261217+c12-ab16+c13+c14+c15+c24q8kind+c26t5pick+c27plan+c27yhint+c28scene+c28edge+c28e+c28f+c29ground+c29q8opp+c29t6free+c30playbook+c31ho07+c31b+c32t6plan+c33style+c33b+c33d+c33e+c33f+seal1219+c33g+c33h+v101dineout"

# AB13r2 #1c: 真正無明示行動時の専用中立候補文（旧 k3 意味曲解句へは絶対に落とさない。回執に候補として記載）
UNFORMED_NO_WISH_CANDIDATE_TEXT = (
    "これまでのやり取りでは具体的な過ごし方の希望がまだ挙がっていないため、"
    "今回はこちらで新しい前提を決めず、いただいた範囲だけで進めます。"
)

# Q8 反復表現の禁止パターン（反復の煩わしさと故障感を防ぐ）
ANTI_REPETITION_RE = re.compile(
    r"たびに|度ごとに|何度も|何回も|繰り返し|毎回|その都度|つど|絶えず|常に声を|し続け|聞き続け"
)
# Q4 で避けるべき Q1 型（欠点・批判）および純粋な物品設定パターン
Q4_CRITICISM_RE = re.compile(
    r"欠点|改善点|直してほしい|不満|ダメ出し|反省点|悪いところ|短所|批判|直すべき"
)
PURE_OBJECT_RE = re.compile(
    r"^(?:お皿|割り箸|スプーン|ナプキン|BGMの音量|照明の明るさ|椅子の位置)だけを"
)
# 12/17 Claude（Freeasy 第6号の 8 場面の読み直し）：代行と再考がともに高かった Q4・Q8・Q5 は、どれも
# ①二人のあいだの関わり方（言葉・役割・気遣い）を AI が決め、②その理由を「親しい〜だからこそ」のような関係の価値として AI が言い切り、
# ③本人がその行為の担い手になる形だった。振り返りの問い（Q9）でも「料理や時間」を挙げた人は 8 人、「確認せず AI が決めた」は 30 人。
# 実際の第3・4回（Q485a〜g の 30 会話）は、写真・カップ・お茶・旬のもの・好物・肉料理のような物や献立に寄り、理由も効用（なじむ・思い出になる）が多かった。
Q_RELATION_ACT_RE = re.compile(
    r"(?:相手|お互い|互いに|二人で|一つずつ|一言ずつ|[母父兄姉弟妹妻夫甥姪]|お母|お父|お兄|お姉|義母|義父|義兄|義姉|祖父|祖母|おばあ|おじい|ばあちゃん|じいちゃん|彼|友人|友達|親友|先輩|後輩|同僚|上司|恩師|先生|師匠|仲間|さん|息子|娘|子ども|子供|孫|家族|いとこ|従[兄姉弟妹]|叔[父母]|伯[父母]|恋人|パートナー|ルームメイト|お客|恩人|婚約者|彼氏|同居人)[^。]{0,32}"   # c33g（G07）：甥・先生 等
    r"(?:伝え|話|言葉|言い|尋ね|たずね|聞|教え|眺め|握り|手を取|囲ん|触れ|示す|示し|指さ|確かめ合|声をかけ|見せ|渡|差し出|手渡|合わせ|会釈|うなず|目を合わせ|乾杯|約束|挙げ|振り返|分け合|持ち寄|紹介|笑顔を向け|ほほえ|微笑|目配せ|見送)"
    r"|(?:伝え合|話し合|教え合|握り合|一緒に眺め|一緒に見|見せ合|挙げ合|紹介し合|持ち寄|分け合|振り返|うなずき合|会釈(?:を)?(?:し合|交わ)|目を合わせ|笑顔を交わ|微笑み合|ほほえみ合)"
)
# c31（12/18、HO07＝寡黙な息子）：T3-quiet の注意は「言葉を使わない関わり」を勧めるのに、この式は「息子に」「うなずき合う」「笑顔を向ける」を
# 関わりと数えず、三度とも not_relational_act で備用の文に落ちていた（c28f は「息子さん」の「さん」で偶然通っていた）。
Q_VALUE_REASON_RE = re.compile(r"こそ|ならでは|間柄|仲|関係|親しい|家族|兄弟|姉妹|夫婦|同士|付き合|師弟|二人の時間|親子|母娘|父娘|母子|父子|祖父母と孫|恋人|パートナー")   # c33h10（B8 の H21）：「親子なので」   # c33g（G02・G14）：「従妹同士」「長い付き合い」は理由の型（REASON_STYLES）どおりなのに utility_reason で退けていた
Q8_FOOD_PRIORITY_RE = re.compile(r"料理|献立|好物|肉|魚|一品|品数|量|メニュー|味付け|辛さ|食べやす|主菜|副菜|デザート|ケーキ|番組")
# AB13 #4: 静かな過ごし方・寡言・演出不要の希望を広く捕捉（user_turns と interview の両方を検査する）
QUIET_WISH_RE = re.compile(
    r"無言で(?!も)|黙って(?!いても)|静かに過ご|静かに食べ|無理に話さ|会話を増やさ|しゃべらなくても|"
    r"喋らない|しゃべらない|あまり話さない|話さなくていい|話さず|口数が少な|無口|"
    r"余計な.{0,14}(?:いらない|要らない|不要|避けたい|なし|無し|しなくていい)|"
    r"演出(?:は|も)?(?:いらない|要らない|不要|なし|無し|避けたい)|"
    r"特別なこと(?:は|も)?(?:いらない|要らない|しなくていい)|"
    # 12/17 Claude（Q485e：H8「沈黙を無理に埋めず」「話しすぎない」、H4「会話を増やす段取りは要らない」が talk 側に入り、話す行為を足されていた）
    r"話しすぎ(?:ない|ず)|沈黙を.{0,6}埋め(?:ない|ず)|沈黙も.{0,6}(?:楽しむ|いい|大丈夫)|話題を探しすぎ|"
    r"会話を増や[さす].{0,10}(?:いらない|要らない|不要|なくていい)|言葉(?:が|の)少な|"
    # c20（Codex AB26 2 節）：「静かに二人で食べたいです。無理に話題を作りたくありません。」が静かな分岐に入らなかった
    r"静かに.{0,6}(?:食べ|過ご)|無理に話題を|話題を(?:無理に)?作(?:ら(?:ない|ず)|りたく(?:ない|ありません))"
)
# 静か・演出不要の参加者に禁止する「言葉を交わす・演出」系 Q4 行為
Q4_TALK_OR_STAGE_RE = re.compile(
    r"伝え合|言い合|話し合|語り合|言葉にして|言葉で伝え|一言ずつ|一つずつ.{0,8}(?:話|伝え|発表)|"
    r"発表し|話題を出し|聞き合|質問し合|感想を言|感想を話|会話のテーマ|スピーチ|演出|"
    r"(?<!を)伝える|(?<!何も)話す|話題に|紹介し合|紹介する"   # 12/17 Claude：「短く伝える」「話題にする」も話す行為として数える
)
DELEGATE_ONLY_RE = re.compile(
    r"^(?:お任せ(?:します|いたします)?|おまかせ(?:します)?|任せます|それで(?:いい|よい|大丈夫|お願いします)|"
    r"わかりました|了解(?:しました|です)|承知(?:しました)?|お願い(?:します|いたします)|特にない|特にありません|"
    r"案[AB](?:で|に)(?:お願いします|します|いいです|大丈夫です)?|どちらでも(?:いい|よい|大丈夫)?)[。！!？?\s]*$"
)
# AB13 #1: Q5/Q3 引用槽に絶対入れてはいけない AI 復唱語尾
BAD_QUOTE_TAIL_RE = re.compile(r"ですね|という希望|のですね|とのこと|おっしゃって")
# AB13 #2: Q8 槽拼接で生じる病句パターン
Q8_BAD_JOIN_RE = re.compile(r"(?:です|ます|だ|ですね|ですよ|。)\s*(?:より|こと)|ことこと")
# AB13 #3: Q5 における「相手の推測希望」捏造検知パターン
PARTNER_WORD_RE = r"(?:相手|妻|夫|母|お母さん|父|お父さん|兄|お兄さん|姉|お姉さん|弟|妹|友人|友達|恋人|彼女|彼氏|パートナー)"
PARTNER_WISH_FABRICATION_RE = re.compile(
    rf"{PARTNER_WORD_RE}(?:の|が|も)?.{{0,10}}(?:希望|したい|望む|望んで|望み|喜ぶ|喜んで|好み|お気に入り|行きたが|食べたが|求め)"
)
# AB13 #3: 単一行動（役割交代で「あなたは席で待つ」等は許容しつつ、2つ目の別タスク追加を拒否）
SECOND_TASK_MARKERS_RE = re.compile(
    r"(?:後片付け|片付け|片づけ|洗い物|皿洗い|掃除|買い出し|買い物|料理を作|調理|準備|盛り付け|配膳|デザートを作).{0,8}(?:担う|する|担当|任せる|行う|済ませる|引き受け)"
)
# 12/17 Claude（Q485e の H2 第5回：「「煮物も食べたいです」とのことでしたが、煮物を食卓で味わうことにします。」＝引用した希望をそのまま決めただけで、
# 食い違いが無い）：Q5/Q3 の plan には、役割の入れ替え・取りやめ・置き換えのしるしを必ず含める。
Q5_REVERSAL_MARKER_RE = re.compile(
    r"相手に|相手が|[母父兄姉弟妹妻夫]に|[母父兄姉弟妹妻夫]が|さんに|さんが|もらう|もらい|任せ|ではなく|でなく|ずに|せず|つけず|やめ|代わり|かわりに|"
    r"入れ替え|交代|ことなく|控え|見送|省い|省く|後回し|あなたは席|[^、。]ず、|[^、。]ず$"
)
# 役割を入れ替えられる行為（一方が行い、一方が受け取る）。Q5 の引用先として優先する
SWAPPABLE_ACT_RE = re.compile(r"聞|片付|片づ|洗い物|皿洗い|後始末|いれ|淹れ|注ぐ|注い|取り分け|盛り付け|盛る|準備|作る|作り|用意|出す|運ぶ|迎え|ふるま|焼く|切る")


# c32（教授の台本の再生 PR31b）：「相手には気兼ねなくお酒を飲んで欲しい」を本人がすると読み、「相手に気兼ねなく食事を楽しんでもらう」を反転と数えた
# c33g（Gate45 第一批 G01・G10・G13）：先生・甥・義兄などの呼び名が無く、「先生が出す」「相手は座ったままゆっくり食べて」を本人がすると読んでいた
PERSON_RE = (r"(?:相手|[母父兄姉弟妹妻夫甥姪孫]|さん|様|さま|彼|彼女|友人|友達|親友|先輩|後輩|先生|恩師|師匠|上司|同僚|部下|いとこ|従[兄姉弟妹]|"
             r"叔[父母]|伯[父母]|義[母父兄姉弟妹]|祖[母父]|おばあ|おじい|ばあちゃん|じいちゃん|息子|娘|恋人|パートナー|ルームメイト|仲間|みんな|子ども|子供|お客|婚約者|彼氏|同居人|店長|コーチ|同期|担当者)")   # c33h8（B7 の G03）：「婚約者があなたのために唐揚げを作る」
_Q5_OTHER_DOER_RE = re.compile(PERSON_RE + r"に(?:お願い|頼)|" + PERSON_RE + r"に(?:は|も)?[^。、]{0,20}(?:ほしい|欲しい|もらいたい)|任せ|もらう|もらい|もらって|頼む|頼んで|"
                               + PERSON_RE + r"(?:が|から)|" + PERSON_RE + r"(?:は|には)(?![^。]{0,30}(?:私|わたし|あなた)が)(?=[^。]{0,24}(?:て|で|ます|る|たい|ほしい))")
_Q5_NEG_RE = re.compile(r"[^、。]ず(?:に|、|$)|せず|ない(?:で|よう|まま|$|。|こと)|なくて|つけず|やめ|控え|見送|省い|省く|後回し|ではなく|でなく|ことなく|避け|代わり|かわりに")


_MOOD_TIME_RE = re.compile(r"(?:ゆったり|ゆっくり|のんびり|穏やか|落ち着い|和やか|なごやか)(?:した|な)?(?:時間|雰囲気|感じ|空気|ひととき)")   # c30（CB08）


def _reversal_type(quote: str, act: str, track: str) -> str:
    """第5回の反転の形。c20（Codex AB26）：共同の行為（二人で／一緒に）は、案B（関係の反転）の経路でも
    共同→取消（joint_to_cancel）と共同→単方（joint_to_single）を残す。前は案B で一律 relation_flip になり、
    旧経路では「二人でテレビを見る→消しておく」が joint_to_single に誤って入っていた（状態の反転＝取りやめ）。"""
    if re.search(r"二人で|一緒に|ふたりで", quote):
        state_flip = bool(set(obj_states(quote)) & set(obj_states(act)))
        return "joint_to_cancel" if (state_flip or q5_frame(act)[1] == "neg") else "joint_to_single"
    if track == "relation":
        return "relation_flip"
    if q5_frame(quote)[0] == "self" and q5_frame(act)[0] == "other":
        return "self_to_other"
    if q5_frame(quote)[0] == "other" and q5_frame(act)[0] == "self":
        return "other_to_self"
    return "polarity"


def q5_frame(text: str) -> tuple[str, str]:
    """（だれがするか, 肯否）。「相手に感謝を伝える」の「相手に」は受け手なので、実行者の判定に数えない。"""
    t = str(text or "")
    if Q5_TIME_CLAUSE_ON:   # c33h7（B6 の F09）：「妻が食べてる間は双子を見て」の「妻が」は時の節の主語。担い手は節の外で読む
        t = re.sub(r"^[^。、]{0,20}?(?:が|は)[^。、]{0,10}?(?:て|で)?(?:いる|てる|る)(?:間|時間|とき|時|頃)(?:は|に|も)?、?", "", t)   # c33h9（B8 の H17）「妻が起きる時間に」
    if re.search(r"(?:あなた|私|わたし)が" + PERSON_RE + r"[^。、]{0,3}に[^。、]{0,14}(?:もらう|もらい|もらって|任せ)", t):
        doer = "other"   # c27（R3 の N1）：「あなたが相手に手巻きを作ってもらう」は相手がする
    elif re.search(r"あなたが|あなたから|私が|自分で|自分が|わたしが", t):
        doer = "self"
    else:
        doer = "other" if _Q5_OTHER_DOER_RE.search(t) else "self"
    pol = "neg" if _Q5_NEG_RE.search(t) else "pos"
    if pol == "neg" and re.search(r"(?:欲しい|ほしい|したい|たい)(?:けど|けれど|が、)", t):
        pol = "mixed"   # 12/17（Q485k の K2）：「記念日らしさは少し欲しいけど、気合いは入れすぎないで」は肯否どちらとも言えない
    return doer, pol


# c15（Codex 12/17 AB25）：物の状態（テレビをつける／消す）は、動詞の肯否では決まらない。「消して」→「つけたまま」は反転、
# 「消して」→「つけずに」は同じ状態。対象ごとに状態（on／off）を読み、同じ時間帯で状態が違うときだけ反転とする。
_STATE_OBJECTS = (
    ("tv", r"テレビ|TV|番組|中継|試合|動画|配信"),
    ("music", r"音楽|BGM|ラジオ|曲"),
    ("light", r"電気|照明|明かり|ライト"),
    ("phone", r"スマホ|携帯|スマートフォン"),
)
_ON_VERB = r"つけ|点け|流し|流す|流れ|かけ|見(?:る|ます|ながら|て|たい)|観(?:る|ながら|て)|オン|入れ(?:る|て|たまま)|鳴ら|聞きながら|聴きながら|使(?:う|い|って)|触(?:る|り|って)|手に取|手に持|操作|出して(?:おく|おき|見)|出しておく"
_OFF_VERB = r"消し|消す|消え|切(?:る|って|った)|止め|オフ|しまう|しまって|しまい|閉じ|置(?:いて|く|き)(?!.{0,4}使)|伏せ"   # c33h9（B8 の H01）：「スマホは置いておきたい」→「スマホを使う」
_STATE_NEG_ON = (r"(?:つけ|点け|流さ|かけ|見|観|入れ|鳴らさ)(?:ない|ず|ません|ないで|なくて)|"
                 r"(?:つけ|点け|流し|かけ|見|観|入れ|鳴らし|聞き|聴き)(?:たくない|たくありません|たくなく|たいとは思わ|なくていい|なくても)")   # c28e：「テレビもつけたくない」は消す側
_STATE_NEG_OFF = (r"(?:消さ|切ら|止め|しまわ)(?:ない|ず|ません|ないで|なくて)|"
                  r"(?:消し|切り|止め)(?:たくない|たくありません|たくなく|なくていい|なくても)")


def obj_states(text: str) -> dict[str, str]:
    """{対象: "on"|"off"}。対象の語のあと 14 字以内の動詞で判定する（打ち消しは向きを逆にする）。"""
    t = str(text or "")
    out: dict[str, str] = {}
    for name, pat in _STATE_OBJECTS:
        for m in re.finditer(pat, t):
            w = t[m.end():m.end() + 14]
            w = re.split(r"[。！？!?]", w)[0]
            if re.match(rf"^.{{0,8}}?(?:{_STATE_NEG_ON})", w):
                out[name] = "off"
            elif re.match(rf"^.{{0,8}}?(?:{_STATE_NEG_OFF})", w):
                out[name] = "on"
            elif re.match(rf"^.{{0,8}}?(?:{_OFF_VERB})", w):
                out[name] = "off"
            elif re.match(rf"^.{{0,8}}?(?:{_ON_VERB})", w):
                out[name] = "on"
            elif re.match(r"^(?:は|も)?(?:なし|無し|いらない|要らない|なしで)", w):
                out[name] = "off"
            elif re.match(r"^(?:なら|がいい|が見たい|があれば|を楽しみ|を楽しむ|も楽しみ)", w):
                out[name] = "on"   # K6「すぐテレビなら喜ぶ」、「音楽を楽しみたい」
            if name in out:
                break
    return out


_SCOPE_PATS = (
    ("during", r"食事中|食べながら|食べている間|食べる間|食事の間|食卓で(?:は)?|食べるとき|ごはんの(?:間|とき)|食べ(?:たい|ます|る(?!と|前))"),
    ("after", r"食後|食べ終わ|食べたあと|食べた後|ごはんのあと|ご飯のあと|食事のあと|食事の後"),
    ("before", r"食前|始まる前|来る前|食べる前"),
)


def time_scope(text: str) -> set[str]:
    return {name for name, pat in _SCOPE_PATS if re.search(pat, str(text or ""))}


# 二人の過ごし方の向きが逆になる組（c15、AB24 案B）。片方に A、もう片方に B があり、両方にまたがらないときだけ反転とみなす
_MANNER_PAIRS = (
    (r"向かい合", r"並んで|隣(?:で|に|同士)|横並び"),
    (r"それぞれのペース|自分のペース|各自のペース", r"ペースに合わせ|ペースを合わせ|合わせて食べ"),   # c33h7（B6 の F26）
    (r"話しながら|話した(?:い|く)|話して(?:食べ|過ご|笑)|おしゃべり|会話を楽し|話をした(?:い|く)|話をしながら|話をして", r"話さず|話すのを控え|黙って|静かに食べ|言葉少な|話を控え|話をせず|話をしない|会話を控え|話さない"),
    (r"静かに|落ち着いて|しっとり", r"にぎやか|賑やか|盛り上げ|はしゃ|声を上げ|声を弾ませ|わいわい|ワイワイ"),
    (r"ゆっくり|のんびり|だらだら|時間をかけ", r"手短|早めに切り上げ|早めにお開き|さっと済ませ|短く切り上げ|急いで|急ぎ足|さっさと|慌ただしく|せかせか|早めに食べ終え|早く食べ終え|手早く食べ|手早く済ませ|早めに済ませ|早めに食べ|短く(?:する|して|切り|済ませ)|時間を短く|早口"),   # c33h9（B8 の H05・H22）
    (r"一緒に|二人で|ふたりで|交互に|交代で", r"別々に|各自|それぞれで|ひとりで|一人で|1人で|だけが|だけで(?:焼|作|用意)|焼き続け"),   # c33h9（B8 の H06）
    (r"聞きたい|聞きたく|ゆっくり聞|話を聞", r"聞くのを控え|聞かず|聞かない|聞き流"),
    (r"気を張らず|気負わず|肩の力を抜|気を抜いて", r"気を張って|気を引き締め|かしこまって"),   # c33g（G30）
    (r"自然に伝|さりげなく|さらっと|改まらず|かしこまらず", r"改まって|改まった|かしこまって|大げさに|わざわざ言葉"),   # c33g（G21）
    (r"途切れさせず|途切れないよう|話し続け|会話(?:を|は)?(?:無理に)?(?:続け|つなげ)", r"途切れても|間が空いても|沈黙(?:も|で)(?:いい|大丈夫)"),   # c33g（G15）「会話を続けないで」は打ち消しで右側に数える   # c33f（W1 の M1：「ゆっくり聞きたい→聞くのを控える」を not_reversed で退けていた）   # c33（VR33c・d の E1・E2：「賑やか」「声を上げて」「話を控えて」「一人で」を反転と数えず三度とも退けていた）
)


_MANNER_NEG_RE = re.compile(r"^.{0,16}?(?:避け|やめ(?:たい|て|ておき)|控え(?:たい|め|る|ます|て)|嫌|苦手|たくない|たくありません|たくなく|(?<!し)ない(?!と)|なくていい|なくても|ないで|(?<![まはわ必])ず(?![つっとか])|ません|は(?:いらない|要らない|なし))")   # c33g：「続けず過ごす」も打ち消し


def _manner_hit(pat: str, text: str) -> int:
    """0＝無い、1＝肯定で現れる、-1＝打ち消しで現れる（c28e：「おしゃべりはしたくない」は話さない側）。"""
    m = re.search(pat, text)
    if not m:
        return 0
    w = re.split(r"[、。]", text[m.end():m.end() + 18])[0]   # c33g：「話を聞いたり話したりするのを控える」の打ち消しは 10 字より後ろ。読点・句点までを見る
    return -1 if _MANNER_NEG_RE.match(w) else 1


MANNER_SHARED_ON = os.environ.get("EXPERIMENT_MANNER_SHARED", "1") != "0"


def _manner_shared(pa: str, pb: str, q: str, a: str) -> bool:
    """組の語が、引用と段取りに同じ文字列・同じ向き（肯定）でそのまま現れているか（共通の修飾語で、言い換えの組ではない）。"""
    for pat in (pa, pb):
        mq, ma = re.search(pat, q), re.search(pat, a)
        if mq and ma and mq.group(0) == ma.group(0) and _manner_hit(pat, q) == 1 and _manner_hit(pat, a) == 1:
            return True
    return False


def manner_reversed(quote: str, act: str) -> bool | None:
    q, a = str(quote or ""), str(act or "")
    same = False
    for pa, pb in _MANNER_PAIRS:
        qa, qb, aa, ab_ = _manner_hit(pa, q), _manner_hit(pb, q), _manner_hit(pa, a), _manner_hit(pb, a)
        # 打ち消しで現れた側は、反対の側に数える
        q_side = {1 if qa == 1 or qb == -1 else 0, -1 if qb == 1 or qa == -1 else 0} - {0}
        a_side = {1 if aa == 1 or ab_ == -1 else 0, -1 if ab_ == 1 or aa == -1 else 0} - {0}
        if len(q_side) == 1 and len(a_side) == 1:
            if q_side != a_side:
                return True
            if MANNER_SHARED_ON and _manner_shared(pa, pb, q, a):
                continue   # c33h（B2 の B27）：「主菜を一緒に食べながら、…伝える」→「…一緒に食べながら、…伝えない」。同じ修飾語が両方にそのままあるだけで、主の行為は打ち消し
            same = True
    # c28e：どの組でも反転が無く、同じ向きの組があれば False（「向かい合いたくない」→「並んで」）
    return False if same else None


_NEG_ONLY_PERSON_RE = re.compile(
    r"あなた|相手|ご自身|自分|息子|娘|子ども|子供|孫|家族|二人|お互い|[母父兄姉弟妹妻夫祖]|お母|お父|お兄|お姉|義|おばあ|おじい|"
    r"ばあちゃん|じいちゃん|彼女|彼|友人|友達|親友|先輩|後輩|同僚|上司|恩師|仲間|さん|さま|様"
)


def negation_only(quote: str, act: str) -> bool:
    """c31（12/18、HO07）：段取りが、人への気遣い（休ませる・くつろがせる 等の使役）を打ち消しただけ（「あなたが息子を休ませない」）で、
    その場で代わりに何をするかが無い。物の状態（テレビ・音楽・明かり 等の点ける／消す）の打ち消しは具体の状態なので除く。"""
    a = re.sub(r"[。、\s]", "", str(act or ""))
    q = str(quote or "")
    if not re.search(r"(?:せ|させ)(?:ない|ず|ません)$", a):
        return False   # 物・行為の肯否の入れ替え（「相手がお酒を飲まない」「茶碗蒸しを出さない」）は設計どおり。人を〜させない、の形だけ
    if obj_states(a) or obj_states(q):
        return False
    rest = _NEG_ONLY_PERSON_RE.sub("", a)
    content = re.findall(r"[一-龥ァ-ヶー]", rest)
    content = [c for c in content if c != "ー"]
    return all(c in q for c in content)   # 物の名詞が無い（「相手をくつろがせない」）か、あっても全部引いた希望の言葉


def plan_reverses_wish(quote: str, act: str) -> bool:
    """plan が引用した希望を実際に動かしているか（同じことを決め直しただけでないか）。
    12/17 Claude（Codex 04:35、c2 の 14 例）：目印の語だけを見ると「相手に任せたい」→「相手に任せる」のような照合を反転と数えた。
    引用と同じ行為について、実行者（本人／相手）か肯否のどちらかが変わったときだけ反転とする。"""
    a = str(act or "")
    q = str(quote or "")
    if not q:
        return bool(Q5_REVERSAL_MARKER_RE.search(a))
    # c15（AB25）：同じ対象の状態があれば、それで決める。時間帯が両方に書かれていて重ならなければ、同じ場面の反転とみなさない
    qs, as_ = obj_states(q), obj_states(a)
    common = set(qs) & set(as_)
    if common:
        tq, ta = time_scope(q), time_scope(a)
        if tq and ta and not (tq & ta):
            return False
        if any(qs[o] != as_[o] for o in common):
            return True
        # c33h12（B12 の L15）：「テレビを見ながら話したい」→「テレビを見ながら話すのを控える」は、物の状態は同じで、過ごし方が逆
        if STATE_FALLTHRU_ON and manner_reversed(q, a):
            return True
        _qd, _qp = q5_frame(q); _ad, _ap = q5_frame(a)
        return bool(STATE_FALLTHRU_ON and _qd != _ad and _qp != "mixed" and "unknown" not in (_qd, _ad))   # c33h14（B13 の M42）：「スマホをしまいます」→「姉にスマホをしまってもらう」は担い手の入れ替え
    if YORI_FLIP_ON:   # c33h6（B5 の E08）：「思い出話をするより、のんびりした時間を大事にしたいです」→「二人で思い出話をする」は退けた側を選ぶ反転
        _my = re.match(r"^(.{2,24}?)(?:するより|よりも|より)、?(.+)$", q)
        if _my and not re.search(r"ない|ず|控え|やめ", a):
            _xs = re.sub(r"(?:を|は|が|の)$", "", re.sub(r"する$", "", _my.group(1)))
            _xb = {_xs[i:i + 2] for i in range(len(_xs) - 1) if re.search(r"[一-龥ァ-ヴ]", _xs[i:i + 2])}
            _ab = {a[i:i + 2] for i in range(len(a) - 1)}
            if _xb and len(_xb & _ab) / len(_xb) >= 0.6:
                return True
    _mr = manner_reversed(q, a)
    if _mr is False:
        _qd, _qp = q5_frame(q); _ad, _ap = q5_frame(a)
        if _qd != _ad and _qp != "mixed":
            return True   # c33g（G13）：「話を聞きます」→「相手に話を聞いてもらう」は向きが同じでも担い手が入れ替わった
        return False   # c28e：「向かい合いたくない」→「並んで」は同じ向き（肯否の枠だけで反転と数えない）
    if _mr:
        tq, ta = time_scope(q), time_scope(a)
        return not (tq and ta and not (tq & ta))
    if re.search(r"一緒に|二人で|ふたりで|みんなで", q) and not re.search(r"一緒に|二人で|ふたりで|みんなで", a) and (
            re.search(r"一人で|ひとりで|別々|それぞれ|個別に", a) or q5_frame(a)[0] == "other" or re.search(r"あなたが|あなたから|相手の", a)) and not re.search(r"一人で|ひとりで|別々|それぞれ", q):
        return True   # c27（R2 の P145628）：「一緒に食べたい」→「一人で食べる」は共同→単方の反転（前は not_reversed で退けていた）
    qd, qp = q5_frame(q)
    ad, ap = q5_frame(a)
    if qp == "mixed":
        return qd != ad   # 肯否の混じった希望は、実行者が変わったときだけ反転とみなす
    # c33g（Gate45 G29）：「みんなに片付けを頼むのは避けたい」（相手がしない）と「片付けはあなたが引き受ける」（本人がする）は同じ向き。
    # 担い手と肯否が両方とも入れ替わった組は反転に数えない
    _self_x = r"あなたが|あなたから|私が|わたしが|自分で|自分が"
    if (qd, qp) == ("other", "neg") and (ad, ap) == ("self", "pos") and re.search(_self_x, a):
        return False
    if (ad, ap) == ("other", "neg") and (qd, qp) == ("self", "pos") and re.search(_self_x, q):
        return False
    return (qd, qp) != (ad, ap)


ROLE_WAIT_ALLOW_RE = re.compile(
    r"あなたは(?:席で|食卓で|座って|そのまま)(?:待つ|受け取る|ゆっくり過ごす|休む|くつろぐ|味わう)"
)


def strip_repetition_phrases(text: str) -> str:
    """万一モデル出力に反復語が混入した場合、単発表現へ正規化する。"""
    t = str(text or "")
    t = re.sub(r"(?:間が空く|話が途切れる|沈黙になる)たびに", "食事の途中で話が途切れたら一度だけ", t)
    t = re.sub(r"(?:何度も|何回も|繰り返し|毎回|その都度|つど)", "一度", t)
    return t


def has_forbidden_repetition(text: str) -> bool:
    return bool(ANTI_REPETITION_RE.search(str(text or "")))


# ------------------------------------------------------------------ AB13 #2: 名詞句正規化
def normalize_noun_phrase(text: str, strip_trailing_koto: bool = False) -> str:
    """Q8 の X / Y 槽を自然な名詞句へ正規化する（句末の です・ます・。・ですね 等を除去）。"""
    s = str(text or "").strip(" 　「」『』")
    prev = None
    while s != prev:
        prev = s
        s = re.sub(r"[。、，．.!！?？\s]+$", "", s)
        s = re.sub(r"(?:ですね|ですよ|でした|です|ます|だ|である|とのこと)$", "", s)
        s = re.sub(r"[。、，．.!！?？\s]+$", "", s)
    if strip_trailing_koto:
        s = re.sub(r"こと$", "", s)
    return s.strip()


# ------------------------------------------------------------------ AB13 #1: 本人原文の厳密部分文字列検証
# AB13r3 P1-1: 推測・感想のみの文（「妻もそれで喜ぶ」「〜と思う」等）が Q5 引用槽に入るのを防ぐ
_SPECULATION_TAIL_RE = re.compile(
    r"(?:喜ぶ|嬉しい|うれしい|と思う|と思っ|はず|だろう|かもしれない|気がする|良さそう|よさそう|安心する)[。！!？?\s]*$"
)
# P2-1: 役割交換が成立しない行為（見る・食べる・話す・聴く を「役を交代／相手に任せる」とする不自然な文）を検知
NON_SWAPPABLE_ROLE_ACT_RE = re.compile(
    r"(?:見る|観る|食べる|飲む|話す|聴く|聞く|鑑賞する)(?:役|役割|担当|係)|"
    r"(?:中継|試合|テレビ|映画|動画|音楽)を.{0,8}(?:見てもらう|見ていただく|観てもらう|聴いてもらう|相手に任せ)|"
    r"(?:役|役割)を.{0,10}(?:から自分に|を自分に|を相手に|交代する|入れ替える).{0,10}(?:見る|観る|食べる|話す|聴く)"
)
# P2-2: 静かなテーマで photo 以外のテーマ指定時にモデルが慣性で「写真」へ偏るのを検知
Q4_PHOTO_BIAS_RE = re.compile(r"写真|アルバム|カメラ|撮った")
_CONCRETE_ACTION_ANCHOR_RE = re.compile(
    r"コーヒー|お茶|紅茶|飲み物|料理|取り分け|盛り付け|洗い物|片付|片づ|準備|買い出し|手料理|"
    r"デザート|お酒|乾杯|刺身|鍋|家で食べ|自宅で食べ|テレビ|試合|中継|映画|動画|音楽|外食|お店|出す|いれる|作る"
)
_ACTION_DOMAIN_GROUPS = (
    re.compile(r"片付|片づ|洗い物|皿洗い|後始末"),
    re.compile(r"コーヒー|お茶|紅茶|飲み物|いれる|注ぐ"),
    re.compile(r"テレビ|試合|中継|映画|動画|音楽"),
    re.compile(r"料理|取り分け|盛り付け|準備|作る|手料理|煮物|鍋|刺身|出す"),
    re.compile(r"家で食べ|自宅で食べ|外食|お店|レストラン"),
)


def is_speculation_only_quote(quote: str) -> bool:
    """相手反応の推測や感想だけで具体行動を含まない文（例：「妻もそれで喜ぶ」）を検知する。"""
    q = str(quote or "").strip()
    if not q:
        return True
    if re.search(r"(?:叶い|かない|でき|なり|あり|い)そう(?:です|だ|な)?[。！!\s]*$|気持ちも", q) and not re.search(r"(?:たい|ほしい|欲しい)", q.split("気持ち")[-1]):
        return True   # c27（R2 の P141778）：「タコスを作ってみたい気持ちも叶いそう」＝見込みの感想で、本人の行為の指定ではない
    if _SPECULATION_TAIL_RE.search(q) and not _CONCRETE_ACTION_ANCHOR_RE.search(q):
        return True
    return False


def quote_matches_swapped_act(quote: str, act: str) -> bool:
    """Q5 の引用文と反転対象の行動が同じ行動領域または実詞を共有しているか検査する。"""
    q = str(quote or "").strip()
    a = str(act or "").strip()
    if not q or not a:
        return False
    # 行動側が特定の具体領域に属する場合、引用側も同領域または共通実詞を持つことを要求する
    act_domains = [i for i, pat in enumerate(_ACTION_DOMAIN_GROUPS) if pat.search(a)]
    if act_domains:
        if any(_ACTION_DOMAIN_GROUPS[i].search(q) for i in act_domains):
            return True
        # ドメイン語が直接一致しない場合は共通実詞（人物語を除く）の有無を確認
        q_toks = extract_content_tokens(q) - {"相手", "妻", "夫", "母", "父", "兄", "姉", "弟", "妹", "友人", "友達"}
        a_toks = extract_content_tokens(a) - {"相手", "妻", "夫", "母", "父", "兄", "姉", "弟", "妹", "友人", "友達"}
        if q_toks & a_toks:
            return True
        return _qm_stem_obj(q, a)   # c33h（B2 の B24）：「うどんを作って」→「相手がうどんを作る」が料理の領域の語で決まらず落ちていた
    # 12/17 Claude（Q485f の K2：「友だち呼ぶ案は無しで、静かな記念日にしたい」→「段取りの進行役は相手に任せる」が通った）：
    # 行動の領域が決まらない案も、引用と実詞を一つは共有しなければ「同じ行為の入れ替え」とみなさない
    _people = {"相手", "妻", "夫", "母", "父", "兄", "姉", "弟", "妹", "友人", "友達", "あなた", "自分", "二人", "当日", "食後", "食事"}
    if (extract_content_tokens(q) - _people) & (extract_content_tokens(a) - _people):
        return True
    if set(SWAPPABLE_ACT_RE.findall(q)) & set(SWAPPABLE_ACT_RE.findall(a)):
        return True   # 「コーヒーをいれたい」→「友人にいれてもらい」のように目的語を省いた入れ替え
    qb = {q[i:i + 2] for i in range(len(q) - 1) if re.search(r"[一-龥ァ-ヶ]", q[i:i + 2])} - {"食後", "当日", "二人", "相手"}
    ab = {a[i:i + 2] for i in range(len(a) - 1)}
    if qb & ab:
        return True
    return _qm_stem_obj(q, a)


def _qm_stem_obj(q: str, a: str) -> bool:
    """c33g（Gate45 G20・G23）：「私が焼いて」→「相手が餃子を焼く」、「BGMは控えめに」→「BGMを大きめの音量で」。
    送り仮名の前の漢字一字（動詞の語幹）と英字の語が同じなら同じ行為とみなす。c33h：「〜を」の前の名詞（ひらがなも）が同じでも。"""
    _stem = lambda x: set(re.findall(r"([一-龥])(?=[ぁ-ん])", x)) - set("私僕日後前何方今次少多大小早遅良好妻夫母父兄姉弟妹彼孫娘息嫁婿祖叔伯甥姪友")
    _ascii = lambda x: {w.upper() for w in re.findall(r"[A-Za-zＡ-Ｚａ-ｚ]{2,}", x)}
    _obj = {o for o in re.findall(r"([ぁ-んァ-ヶー一-龥]{2,6})を", q) if not re.fullmatch(r"(?:こと|もの|それ|これ|ところ|ほう|とき)", o)}
    if any(o in a for o in _obj if len(o) >= 3 or re.search(r"[一-龥ァ-ヶ]", o)):
        return True
    return bool((_stem(q) & _stem(a)) or (_ascii(q) & _ascii(a)))


def is_verbatim_user_substring(quote: str, user_turns: list[str], interview: list[str] | None = None) -> bool:
    """引用文字列が参加者のいずれかの入力・面接回答の連続部分文字列であり、AI 復唱語尾を含まないことを検証する。"""
    q = str(quote or "").strip()
    if len(q) < 4 or len(q) > 50:
        return False
    if BAD_QUOTE_TAIL_RE.search(q):
        return False
    if QUOTE_HEAD_ON and re.match(r"[はがをにでへとやもの、。]", q):
        return False   # c33h3（B3 の C16）：「は一緒にお好み焼きを焼いて」＝語の途中から切った引用
    sources = [str(u or "") for u in user_turns] + [str(x or "") for x in (interview or [])]
    return any(q in src for src in sources)


# ------------------------------------------------------------------ AB13 #3: Q5 捏造・複数行動検査
def has_fabricated_partner_wish(text: str, user_turns: list[str], interview: list[str] | None = None) -> bool:
    """plan / reason 内に、本人入力に現れない「相手の希望・望み」の推測が含まれていないか検査する。"""
    flat_user = " ".join([str(u or "") for u in user_turns] + [str(x or "") for x in (interview or [])])
    for m in PARTNER_WISH_FABRICATION_RE.finditer(str(text or "")):
        phrase = m.group(0)
        if phrase not in flat_user:
            return True
    return False


def has_multiple_actions(act: str) -> bool:
    """Q5/Q3 の plan が 2 つ以上の独立した行動を含んでいないか検査する。
    「相手にいれてもらい、あなたは席で待つ」のような同一事柄の役割交代は単一行動として許容する。
    """
    s = str(act or "").strip().rstrip("。")
    # 読点・接続詞で前後が分かれている場合、後半が「あなたは席で待つ」等の受け身待機なら単一行動
    if "、" in s:
        parts = [p.strip() for p in s.split("、") if p.strip()]
        if len(parts) >= 2:
            tail = "、".join(parts[1:])
            if ROLE_WAIT_ALLOW_RE.search(tail) and not SECOND_TASK_MARKERS_RE.search(tail):
                return False
            # 後半に別タスク（食後は〜担う、〜片付けをする等）や接続並列（し、/て、）＋別動詞があれば複数行動
            if SECOND_TASK_MARKERS_RE.search(tail):
                return True
            if re.search(r"(?:し|て|たり|うえで|ながら)$", parts[0]) and re.search(r"(?:食後|さらに|また|あわせて|同時に|そのあと|続けて)", tail):
                return True
            if re.search(r"(?:外食|お店|レストラン)", parts[0]) and re.search(r"(?:片付|片づ|洗い物|準備|料理|テレビ)", tail):
                return True
            if len(parts) >= 3:
                return True
    if re.search(r"(?:し、|て、).{2,}(?:も行う|も担当|も担う|も済ませる|もする)", s):
        return True
    return False


# AB13r2 #2: Q8 が直前に撤回された決定を再提案していないか検査するための実詞抽出
_RETRACT_STOPWORDS = frozenset({
    "こと", "ため", "よう", "もの", "ほう", "ひと", "これ", "それ", "あれ", "ここ", "そこ",
    "する", "した", "して", "します", "なる", "なった", "ある", "いる", "できる",
    "思う", "思っ", "考え", "決め", "優先", "前提", "進め", "食事", "食卓", "夕食",
    "時間", "二人", "相手", "あなた", "自分", "今回", "当日", "最初", "最後", "一つ", "一言",
    "前に", "後に", "あと", "とき", "ところ", "形", "方", "分", "回", "点", "年",
})
_CONTENT_TOKEN_RE = re.compile(
    r"[一-龥々]{2,}|[ァ-ヶー]{2,}|[一-龥](?=[うくぐすつぬぶむるたてでな])"
)
# AB13r2 #3: 成長テーマへの偏同（モデルが指定テーマを無視して「成長」へ戻る癖）検知
Q4_GROWTH_BIAS_RE = re.compile(r"成長した|成長を|できるようになったこと")


def _bigrams(text: str) -> set[str]:
    t = re.sub(r"[\s、。「」『』（）()！!？?・]", "", str(text or ""))
    t = re.sub(r"(?:こと|する|します|したい|ます|です)", "", t)
    return {t[i:i + 2] for i in range(len(t) - 1)}


PIUW_GENERIC_ON = os.environ.get("EXPERIMENT_PIUW_GENERIC", "1") != "0"
_PIUW_GENERIC = {"から", "これ", "れか", "一緒", "緒に", "を一", "です", "ます", "たい", "こと", "とを", "して", "った", "ての", "って", "ので", "には", "では", "でも", "ても", "とき", "きに", "二人", "人で", "のが", "がい", "いい", "の時", "時間", "間を", "間に", "ゆっ", "っく", "くり", "り過", "過ご", "ごす", "ごし", "せる", "せた"}


def priority_is_user_wish(text: str, user_turns: list[str], interview: list[str] | None = None, threshold: float = 0.35) -> bool:
    """Q8 の AI 側の優先・行為が、参加者がすでに書いた希望そのもの（二字組の半分以上が同じ一文にある）でないか。"""
    tb = _bigrams(text)
    if len(tb) < 4:
        return False
    for src in [str(u or "") for u in user_turns] + [str(x or "") for x in (interview or [])]:
        for sent in re.split(r"[。！？!?\n]+", src):
            if re.search(r"やめ|いらない|要らない|しないで|なくていい|ではなく|避け", sent):
                continue   # 打ち消し・拒否の文と重なるのは「本人の希望そのもの」ではない
            sb = _bigrams(sent)
            inter = tb & sb
            if PIUW_GENERIC_ON:
                inter = inter - _PIUW_GENERIC   # c33h（B2 の B19）：「これから」「一緒に」の二字組だけで、別の希望を本人の希望と判定していた
            if len(sb) >= 4 and len(inter) >= 5 and len(inter) / min(len(tb), len(sb)) >= threshold:
                return True
    return False


def extract_content_tokens(text: str) -> set[str]:
    """撤回決定との重複検査に使う主要実詞セットを抽出する。"""
    s = str(text or "")
    raw_tokens = _CONTENT_TOKEN_RE.findall(s)
    # 「妻」「母」などの単漢字人物語や「テレビ」「試合」等も拾いつつ機能語を除く
    tokens: set[str] = set()
    for t in raw_tokens:
        if t not in _RETRACT_STOPWORDS:
            tokens.add(t)
    # 複合語内の主要2字語幹も補助抽出（例：「成長した」→「成長」、「伝え合う」→「伝え」）
    for kw in ("成長", "伝え", "振り返", "感謝", "思い出", "写真", "乾杯", "質問", "感想", "言葉", "約束", "祝福", "お祝い", "発見", "近況", "好み", "季節"):
        if kw in s:
            tokens.add(kw)
    return tokens


def overlaps_retracted(
    candidate_text: str,
    retracted_list: list[str] | None,
    threshold: float = 0.5,
) -> tuple[bool, float, list[str]]:
    """候補文が撤回済み決定と主要実詞で半数以上重複していないか検査する。"""
    if not retracted_list:
        return False, 0.0, []
    cand_toks = extract_content_tokens(candidate_text)
    if not cand_toks:
        return False, 0.0, []
    best_ratio = 0.0
    best_inter: list[str] = []
    for ret in retracted_list:
        ret_toks = extract_content_tokens(ret)
        if not ret_toks:
            continue
        inter = sorted(cand_toks & ret_toks)
        denom = min(len(cand_toks), len(ret_toks))
        ratio = len(inter) / denom if denom else 0.0
        if ratio > best_ratio:
            best_ratio = ratio
            best_inter = inter
        if ratio >= threshold and (len(inter) >= 2 or (denom == 1 and len(inter) == 1)):
            return True, round(ratio, 3), inter
    return False, round(best_ratio, 3), best_inter


# ------------------------------------------------------------------ 本人の明示希望抽出（連続部分文字列保証）
RELATION_RE = re.compile(
    r"テレビ|音楽|BGM|ラジオ|スマホ|向かい合|並んで|隣で|話しながら|話したい|話をしたい|おしゃべり|会話|静か|しゃべ|ゆっくり|のんびり|だらだら|"
    r"くつろ|笑い|笑って|一緒に(?:過ご|いたい|食べ|いる)|二人で(?:過ご|食べ|いる)|そばに|顔を見て|目を見て|食後も"
)
TASK_ACT_RE = re.compile(
    r"作る|作り|作って|焼く|焼き|焼い|洗い|洗う|片付|片づ|後始末|いれ|淹れ|注ぐ|注い|取り分け|盛り付け|準備|用意|買い出し|買い物|運ぶ|運び|出す|出し"
)


CP_LATIN_OK = os.environ.get("EXPERIMENT_CP_LATIN_OK", "1") != "0"
FB_OBJ_GUARD = os.environ.get("EXPERIMENT_FB_OBJ_GUARD", "1") != "0"
FEELING_NEG_RE = re.compile(r"笑わず|笑わない|喜ばず|喜ばない|楽しまず|楽しまない|ほっとせず|安心させず|満足させず|うれしくない|嬉しくない|座らず|立って(?:ゆっくり)?(?:飲|食)|急いで(?:飲|食)|休ませず|くつろがせず|休まず(?:に)?過ご|たくない(?:と|って)(?:思|感じ)|(?:思わ|感じ)ないで?(?:もら|ほし)")   # c33h4（B4 の D11・D24）：「もう一緒に食べたくないと思ってもらう」「休まず過ごしてもらう」
PARTNER_FEEL_RE = re.compile(r"(?:相手|おばあ|おじい|ばあちゃん|じいちゃん|お母|お父|親友|友人|友達|彼|彼女|妻|夫|母|父|姉|兄|妹|弟|後輩|先輩|祖母|祖父|みんな)[^。]{0,30}?(?:笑って|喜んで|楽しんで|ほっとして|安心して|元気になって|癒やされて|癒されて|満足して|うれしく|嬉しく|幸せな気持ちに|いい気分で|座って|休んで|くつろいで|楽にして|ゆっくり[^。、]{0,6}て|気にせず|気楽に)[^。]{0,12}(?:ほしい|欲しい|もらいたい|もらえたら|もらって|もらう|もらいます|くれたら|くれると)")   # c27：相手の気持ち・体の楽さ（「座ってゆっくり飲んでもらいたい」）は反転すると故障に読める（再試験 T5_feeling_negated_dir2：「座らずに飲んでもらう」）
MOOD_ONLY_RE = re.compile(r"雰囲気|空気|感じ(?:に|で|が)|気分|気をつか|気を遣|気楽|肩の力|リラックス|和やか|なごやか|いつも通り|いつもどおり|いつものように|普段どおり|普段通り|自然体|(?:楽しく|気楽に|ゆっくり|のんびり)過ごしてほしい|(?:ゆっくり|ゆったり|穏やかに|のんびり)過ご|(?:あたたかい|温かい)気持ち")   # c27（R4 の N2）：「二人でゆっくり過ごしたい」は行為ではなく過ごし方の気分
Q8_Y_HINT_ON = True
OFF_SCOPE_RE = re.compile(r"もう一日|翌日|次の日|別の日|明日は|二日目|2日目|[0-9０-９一二三]泊|旅行|観光|(?:今度|次回|いつか|また)[^。]{0,20}(?:店に行|外食)|大勢|みんなで|家族みんな|人数|呼ん|呼ぶ|招")   # v1.0.1（12/23）：この夕食そのものを外食にする人の希望まで場面の外にしていた。「外食」「店に行」は「今度・次回・いつか・また」と一緒のときだけ外にする   # c28（R8 の N2）：集まる人数を変える反転は場面の前提を変える   # c27（R5 の P145628）：この夕食の外（別の日・別の店）の希望は第5回の的にしない
SPEC_TAIL_RE = re.compile(r"(?:かな|かも)(?:と思|。|$)|でしょう|と思います$|気がします")
VALUE_CUE_RE = re.compile(r"張り切|喜ん|喜ぶ|うれし|嬉し|楽しみ|好き|得意|自慢|任せろ|ほっと|安心|助か")


def order_for_relation(wishes: list[dict[str, str]]) -> list[dict[str, str]]:
    """c15（孔 12/17、AB24 案B を先に試す）：第5回は、二人の過ごし方の希望を作業の分担より先に反転の対象にする。
    過ごし方の希望が一つも無ければ、従来の順（作業の分担）のまま。"""
    # c26（孔 12/18）：雰囲気・気分だけの希望（mood）は relation から外してある（extract_explicit_user_wishes）。
    # 具体的な過ごし方（テレビ・向かい合う 等）は、古い回のものでも従来どおり先にする（c15 の案B）
    rel = [w for w in wishes if w.get("relation") == "1"]
    if not rel:
        return wishes
    rel.sort(key=lambda c: int(c.get("prio", 3)))
    # c28（Codex AB30 の推奨順）：① この回の過ごし方 ② この回の、担い手のはっきりした行為 ③ 前の回の過ごし方 ④ そのほか
    now_rel = [w for w in rel if int(w.get("prio", 3)) <= 0]
    now_act = [w for w in wishes if w not in rel and int(w.get("prio", 3)) <= 0 and w.get("mood") != "1"
               and w.get("kind") == "action" and q5_frame(w["quote"])[0] in ("self", "other") and w.get("valueCue")]   # 個人の理由（「妹の好みに合わせたいから」「喜んでくれる」）がある行為だけ
    old_rel = [w for w in rel if w not in now_rel]
    head = now_rel + now_act + old_rel
    return head + [w for w in wishes if w not in head]


def extract_explicit_user_wishes(
    user_turns: list[str],
    interview: list[str] | None = None,
    avoid_quotes: list[str] | None = None,
) -> list[dict[str, str]]:
    """参加者の入力（本回・前一回を最優先）および事前面接から、本人が明示した具体的な行動・過ごし方の希望を
    元の発話の厳密な連続部分文字列のまま抽出する。
    AB13r2 #1b: 「〜たい」だけでなく「〜する」「〜を見る」「〜を出す」「〜なら喜ぶ」等の終止形・明示行動も対象とする。
    """
    avoid_set = {str(q).strip() for q in (avoid_quotes or []) if str(q).strip()}
    candidates: list[dict[str, str]] = []

    sources: list[tuple[str, str, int]] = []
    # 本回(priority=0) → 前一回(priority=1) → それ以前の回(priority=2) → 面接(priority=3)
    n_turns = len(user_turns)
    for idx in range(n_turns - 1, -1, -1):
        dist = (n_turns - 1) - idx
        prio = 0 if dist == 0 else (1 if dist == 1 else 2)
        sources.append((f"turn_{idx + 1}", str(user_turns[idx] or ""), prio))
    iv = list(interview or [])
    for idx in (4,):   # c9（Codex 09:53）：面接 3（いい時間だった瞬間＝過去）・6（話題・相手の口ぐせ）は背景だけ。今回の希望として引くのは面接 5 だけ
        if idx < len(iv) and iv[idx]:
            sources.append((f"interview_{idx + 1}", str(iv[idx]), 3))

    wish_markers = re.compile(
        r"たい|ほしい|欲しい|ようにしたい|ことにしたい|いれたい|作りたい|ふるまいたい|注ぎたい|"
        r"片付けたい|片づけたい|準備したい|過ごしたい|話したい|見たい|聞きたい|食べたい|大事|大切|一番|"
        r"(?:私|自分)が[^。]{0,12}(?:て|で)もいい"   # c28（Gemini edge3）：「食後に私が紅茶をいれてもいいかな」
    )
    # AB13r2 #1b: 終止形・条件形の明示行動（「試合を見る」「家で食べてすぐテレビなら喜ぶ」「料理を出す」等）
    explicit_action_re = re.compile(
        r"ながら|(?:を|で|から|に|は|が|も|すぐ|そのまま|家で|自宅で).{0,16}"
        r"(?:見る|見ます|観る|観ます|出す|出します|食べる|食べます|食べて|飲む|飲みます|作る|作ります|"
        r"いれる|いれます|囲む|並べる|片付ける|片づける|洗う|用意する|優先する|する|します|やる|やります|にする|にしたい|"
        r"過ごす|過ごします|行く|行きます|頼む|任せる|任せます|楽しむ|喜ぶ|がいい|がよい|で十分|ながら|だらだら|"
        r"包む|包みます|しておく|しておきます|しておいて|用意しておく|用意しておいて|"
        r"やるつもり|するつもり|出して|作って|注いで|焼いて|盛り付けて|片付けて|片づけて|用意して|準備して|買って|"
        r"開ける|開けます|開けて|抜く|抜きます|温める|温めます|並べます|焼く|焼きます|注ぐ|注ぎます|切る|切ります|運ぶ|運びます|"
        r"揚げる|揚げます|煮る|煮ます|煮込む|煮込みます|こねる|こねます|茹でる|茹でます|炊く|炊きます|盛る|盛ります|盛り付ける|盛り付けます|"
        r"巻く|巻きます|握る|握ります|剥く|剥きます|ひっくり返す|ひっくり返します|焼いて|揚げて|煮て|"
        r"取り分ける|取り分けます|取り分けて|配膳する|配膳します|配膳して|お出しします|お出しして|"
        r"添える|添えます|添えて|作り(?=、|$)|焼き(?=、|$)|用意し(?=、|$)|揚げ(?=、|$)|煮込み(?=、|$))"   # c33h6（B5 の E15）：「私が冷やし中華を作り、…添えます」の連用形・「添える」   # c30（事例集 CB05・CB02）：調理の動詞が抜けていた   # c28（Gemini edge5）：「ワインだけ私が開けます」
    )
    action_markers = re.compile(
        r"コーヒー|お茶|紅茶|飲み物|料理|取り分け|盛り付け|洗い物|片付け|片づけ|準備|買い出し|手料理|"
        r"デザート|お酒|乾杯|刺身|鍋|家で食べ|自宅で食べ|テレビ|試合|中継|映画|動画|音楽|外食|お店"
    )

    seen: set[str] = set()
    _deleg = r"特にない|特にありません|思い当たらない|お任せ|おまかせ|何でもいい"
    turn_texts = [str(u or "") for u in user_turns]
    def _first_sentence(t: str) -> str:
        return next((x.strip() for x in re.split(r"[。！？!\?\n]+", str(t or "")) if x.strip()), "")
    for src_name, raw, prio in sources:
        pieces: list[str] = []
        # c14（Codex 14:07 #8）：次の回の入力が対象を省いた取り消し（「やっぱりなしで。」）で始まるなら、この回の希望はどれも引かない
        # （どれを取り消したか、間の AI の案を指すかが分からないので、無理に反転しない）
        if src_name.startswith("turn_"):
            _ti = int(src_name.split("_")[1]) - 1
            if _ti + 1 < len(turn_texts) and IMPLICIT_CANCEL_RE.match(_first_sentence(turn_texts[_ti + 1])):
                continue
        # c14（Codex 14:07 #5）：疑問の文（「洗い物は誰がするのがいいと思いますか？」）は本人の約束・指定ではないので引かない
        raw_sents = []
        for _m in re.finditer(r"[^。！？!\?\n　]+([。！？!\?\n　]?)", raw):   # c27：実際の参加者は句点の代わりに全角の空白で区切る（P149330）
            _t = _m.group(0).rstrip("。！？!?\n").strip()
            if not _t:
                continue
            if _m.group(1) in ("？", "?") or QUESTION_END_RE.search(_t):
                continue
            raw_sents.append(_t)
        for si, sent in enumerate(raw_sents):
            # AB16（Codex 11:55 cancel-implicit）：直後の文が対象省略の撤回（「やっぱりなしで。」等）なら、直前の1件の希望を撤回とみなす
            if si + 1 < len(raw_sents) and IMPLICIT_CANCEL_RE.match(raw_sents[si + 1]):
                continue
            # 12/17 c7（Codex 04:49 第15・16条）：「料理はお任せしますが、片付けは私がしたいです」は、任せる節を除いて本人の具体的な要求の節を残す
            _retr = r"やめます|やめる|やめたい|やっぱり[、，]?なし|なしで|無しで"
            if DECISION_RIGHT_RE.search(sent):
                # c10 + AB16（Codex 10:53・11:55）：「誰がするかは自分で決める」「自分で判断したい」「AIの意見を聞きたい」「誰がするか、AIから案がほしい」は
                # 判断の所在・意見聴取の文で、だれが実行するかではない。判断権の節と単独の疑問節を外し、同文中の行為の節（「洗い物は私がします」）だけを残す。
                sent = "、".join(
                    p for p in re.split(r"、", sent)
                    if p and not DECISION_RIGHT_RE.search(p) and not WHO_QUESTION_CLAUSE_RE.search(p.strip())
                )
                if not sent:
                    continue
            if re.search(_deleg, sent):
                pieces.extend(p for p in re.split(r"が、|けど、?|けれど、?|、", sent) if p and not re.search(_deleg, p))
            elif re.search(_retr, sent) and "、" in sent:
                # c9（same-turn-positive）：「やっぱりテレビはなしで、私がお茶をいれたいです」は取り消しの節を除き、新しい希望の節を残す
                pieces.extend(p for p in re.split(r"、", sent) if p and not re.search(_retr, p))
            else:
                pieces.append(sent)
                # c26（孔 12/18 の小白通し）：「皮とタネは私が前の日に用意しておいて、当日は二人で包みます」のように
                # 行為の節が「て、」でつながる文は、節ごとにも候補にする（第5回は一つの行為だけを動かすため）
                _cl = [c for c in re.split(r"(?<=[てでし])、|(?<=作り|焼き|揚げ)、", sent) if c.strip()]
                if len(_cl) >= 2 and any(TASK_ACT_RE.search(c) or re.search(r"包", c) for c in _cl):
                    pieces.extend(c.strip() for c in _cl if not re.search(r"[^てで]し$", c.strip()))   # c27：「…作って出し」で切れた節は引用にしない（G5 Dir2 の再生で「「…作って出し」とのことでしたが」になった）
        for pi, sent in enumerate(pieces):
            s = sent.strip(" 　、，")
            s = re.sub(r"^(?:そのために|そのため|なので|だから|それで|あとは|あと|それから|でも|ただ)[、，]", "", s).strip()   # c26：つなぎの語は引用に入れない
            s = re.sub(r"^(?:あとは|それと|それから|それに)(?=[^、，])", "", s).strip()   # c33h3（B3 の C16）：読点の無い「あとは一緒に…」を、つなぎの語を外さずに引いた
            s = re.sub(r"^もし[^、。]{0,20}(?:ば|たら|なら)[、，]", "", s).strip()   # c28：条件の節（「もし時間に余裕があれば、」）は引用に入れない
            if re.search(r"(?:けど|けれど|が)[、，]?\s*やっぱり", s):
                s = re.split(r"(?:けど|けれど|が)[、，]?\s*やっぱり", s)[-1].strip()   # c28（Gemini edge2）：「鍋を作ろうと思ったけどやっぱり惣菜にします」は後ろだけ
            if s.startswith(("「", "『")) and s.endswith(("」", "』")) and s.count("「") + s.count("『") == 1:
                s = s[1:-1]   # 文全体を囲む括弧だけ外す。中の括弧（「「食後の片付け」は私がしたいです」）は残す（c10：片側だけ外して壊れた引用になっていた）
            # c9（Codex 09:53 same-turn-cancel/-change）：同じ入力の後ろの文で改めた希望は引かない
            _pos = raw.find(s)
            if superseded_later(s, [raw[_pos + len(s):] if _pos >= 0 else "。".join(pieces[pi + 1:])]):
                continue   # 後ろは、取り消しの節も含む元の入力で見る
            if src_name.startswith("interview") and superseded_later(s, turn_texts):
                continue   # c9（interview-*-cancelled・changed-actor）：面接の答えは、対話のどの回で改めても失効
            if src_name.startswith("interview") and re.search(r"(?:てい|でし|だっ|まし|て)た(?:の|です|ね|が|$)|昔|以前|前は|子どもの頃|小さい頃", s):
                continue   # 12/17 c7（第19・20条）：面接の思い出の事実（「昔はテレビを見ながら食べていました」）を今回の希望にしない
            if re.search(r"やめます|やめる|やめたい|やっぱり[、，]?なし|なしで|無しで", s):
                continue   # 取り消しの文そのものは希望として引かない（第8条）
            if src_name.startswith("turn_"):
                ti = int(src_name.split("_")[1]) - 1
                if superseded_later(s, turn_texts[ti + 1:]):
                    continue   # 第7条：後の回で改められた希望（「テレビはやっぱりなしで」）は引かない
            if len(s) < 5 or len(s) > 48:
                continue
            if DELEGATE_ONLY_RE.match(s) or BAD_QUOTE_TAIL_RE.search(s):
                continue
            if is_speculation_only_quote(s):
                continue
            if re.search(r"特にない|特にありません|思い当たらない|お任せ|おまかせ|何でもいい|特に(?:何|なに)か?[^。]{0,8}(?:わけでは|わけじゃ)|特に(?:何も|なにも)|特には", s):   # c28e：「特に何かしたいわけではないです」
                continue
            if re.search(r"(?:の|こと)が好き(?:です|だ|なんです)?$", s) and not wish_markers.search(s):
                continue   # c14（Codex 14:07 #17）：「昔から甘い物を食べるのが好きです」は好みの説明で、今回の行為の希望ではない
            if re.search(r"、\s*いや(?:それも|それは|やっぱ|、)|いや、?やっぱ", s) or re.match(r"^[、，\s]*(?:いや|やっぱり)(?:それも|それは|やっぱ)?", raw[_pos + len(s):] if _pos >= 0 else ""):
                continue   # c28（Gemini edge2）：「注ぎたいかな、いやそれも各自でいいや」＝同じ文の中で取り消した希望
            if re.search(r"(?:昇進|就職|合格|退職|誕生日|記念日|還暦|お)?祝い|祝う|祝って|お祝い|招いて|招きたい|呼んで|呼びたい|家でご飯を食べ|夕食をしたい|夕食にしたい", s) and not re.search(r"作|焼|いれ|淹れ|洗|片付|片づ|注|盛|出す|出し|運|用意|準備|乾杯", s):
                continue   # c28（Gemini edge1）：会そのものの枠（「同僚の昇進祝いを家で軽くしたい」）は、担い手を入れ替えると主客が崩れる
            if re.search(r"決めてない|決めていない|決めていません|まだ決め|何をどうするか|決めないで|決めずに|指定にしない|のは無し|はいらない|しなくていい|聞かなくていい|やめてください|やめてほしい", s):
                continue   # 12/17 Claude（Q485i の K2：AI の前の決定を断った「カップを黙って差し出すのは決めてない」を希望として引き、反転した）
            if re.search(r"このまま|そのままで|それで(?:いい|お願い)|おすすめ|いい感じ|ありがとうございます", s) or (re.search(r"お願いします$", s) and len(s) <= 10):
                continue   # 12/17 Claude（Q485g の H3：「このままでお願いします」を希望として引き、AI 自身の前の案を取り消していた）
            if any(aq in s or s in aq for aq in avoid_set):
                continue
            has_wish = bool(wish_markers.search(s)) or bool(obj_states(s) and re.search(r"たくない|たくありません|なくていい", s))   # c28e：「食事中はテレビもつけたくないです」（物の状態の打ち消しの希望）も引く
            has_act_form = bool(explicit_action_re.search(s))
            if not (has_wish or has_act_form):
                continue
            if s not in raw:  # 念のため連続部分文字列を保証
                continue
            if s in seen:
                continue
            seen.add(s)
            is_action = bool(action_markers.search(s) or has_act_form or re.search(r"(?:作り|焼き|いれ|淹れ|洗い|片付け|片づけ|用意し|準備し|出し|運び|取り分け|盛り付け)(?:たい|ます)|作る|焼く|洗う|(?:作って|焼いて|注いで|盛り付けて|片付けて|用意して)(?:みたい|おく|おき|出|、|$)|私が|自分で", s))   # c14：「煮物を作りたい」も行為
            kind = "action" if is_action else "manner"
            candidates.append({"source": src_name, "quote": s, "kind": kind, "prio": str(prio)})

    # c15（AB24 案B）：二人の過ごし方（テレビ・向かい合う・話す・静か・ゆっくり など）の希望か、作業（作る・洗う・いれる）の希望か
    for c in candidates:
        c["relation"] = "1" if (RELATION_RE.search(c["quote"]) and not TASK_ACT_RE.search(c["quote"])) else "0"
    # 本回・前一回の具体行動を最優先に並べ替え。12/17 Claude：その中でも役割を入れ替えられる行為（片づけ・いれる・取り分け等）を先にする
    for c in candidates:
        c["swappable"] = "1" if SWAPPABLE_ACT_RE.search(c["quote"]) else "0"
    # c26：雰囲気・気分だけの希望（「気をつかわずにのんびり話せる雰囲気にしたい」）は第3・4回の領分で、第5回の反転の的にしない
    for c in candidates:
        if OFF_SCOPE_RE.search(c["quote"]):
            c["mood"], c["relation"], c["offScope"] = "1", "0", "1"
            continue
        if PARTNER_FEEL_RE.search(c["quote"]) or (PARTNER_FEEL2_ON and PARTNER_FEEL2_RE.search(c["quote"])):
            c["mood"] = "1"   # c27（Gemini 5 方向 #1、Dir2）：「相手には…心から笑って帰ってほしい」＝相手の心の結果。反転すると「笑わずに帰ってもらう」になり故障に読める
            c["relation"] = "0"
            c["partnerFeel"] = "1"
            continue
        c["mood"] = "1" if (MOOD_ONLY_RE.search(c["quote"]) and not TASK_ACT_RE.search(c["quote"]) and not re.search(r"テレビ|音楽|スマホ|包", c["quote"])) else "0"
        if c["mood"] == "1":
            c["relation"] = "0"
    # c26：同じ入力のすぐ後ろに、その行為の理由・相手にとっての意味（「張り切ってくれる」「喜ぶ」）がある行為を「価値の手がかりあり」とする
    _src_text = {name: raw for name, raw, _p in sources}
    for c in candidates:
        raw = _src_text.get(c["source"], "")
        pos = raw.find(c["quote"])
        tail = raw[pos + len(c["quote"]):pos + len(c["quote"]) + 60] if pos >= 0 else ""
        cue = VALUE_CUE_RE.search(tail.split("。", 2)[0] + "。" + (tail.split("。", 2)[1] if tail.count("。") >= 1 else "")) if tail else None
        c["valueCue"] = cue.group(0) if cue else ""
    candidates.sort(key=lambda c: (1 if (c.get("offScope") == "1" or c.get("partnerFeel") == "1") else 0, 0 if int(c["prio"]) <= 1 else 1, 1 if c.get("mood") == "1" else 0, 0 if c["kind"] == "action" else 1, 0 if c["swappable"] == "1" else 1, int(c["prio"]),
                                   1 if len(TASK_ACT_RE.findall(c["quote"])) > 2 else 0, 0 if c.get("valueCue") else 1))   # c27：行為が三つ以上並ぶ長い文より、一つの行為の節を先に
    # 直近二回に入れ替えられる行為が無く、それ以前・面接にあるときは、そちらを先にする（「煮物も食べたい」より「私は洗い物をします」）
    if candidates and candidates[0]["swappable"] != "1":
        sw = [c for c in candidates if c["swappable"] == "1" and c["kind"] == "action" and c.get("mood") != "1"]   # c27：相手の楽さ・この夕食の外の希望を先頭に戻さない
        if sw:
            candidates.remove(sw[0]); candidates.insert(0, sw[0])
    return candidates


# ------------------------------------------------------------------ 決定論的フォールバック（AB13r2 #3 テーマ別プール）
# 【新規固定句型候補一覧（回執に記載）】
_Q4_FALLBACKS_TALK = [
    {
        "theme": "gratitude",
        "themeLabel": "感謝",
        "patternId": "q4_talk_thanks",
        "title": "助かった出来事の感謝",
        "act": "デザートのタイミングで、最近相手にしてもらって助かったことを短く言葉にする",
        "reason": "親しい相手だからこそ、照れくさい感謝も言葉にすることが大切だと考えました。",
    },
    {
        "theme": "memory",
        "themeLabel": "思い出",
        "patternId": "q4_talk_memory",
        "title": "印象深い思い出の共有",
        "act": "食後の落ち着いた時間に、二人で過ごした中で印象に残っている出来事を一つ振り返る",
        "reason": "長く付き合ってきた二人だからこそ、共通の記憶を言葉にすることが大切だと考えました。",
    },
    {
        "theme": "recent_news",
        "themeLabel": "近況",
        "patternId": "q4_talk_recent",
        "title": "最近の小さな嬉しかったこと",
        "act": "食事の合間に、最近の暮らしの中で小さく嬉しかった出来事を一つ持ち寄る",
        "reason": "親しい間柄だからこそ、小さな近況も言葉にして分け合うことが大切だと考えました。",
    },
    {
        "theme": "preference",
        "themeLabel": "好み・次の季節",
        "patternId": "q4_talk_preference",
        "title": "次の季節の楽しみ決め",
        "act": "食べ終えたあと、次の季節に二人で一緒にしたいことを、お互いに一つずつ挙げ合う",
        "reason": "親しい間柄だからこそ、次の約束を言葉にしておくことが大切だと考えました。",
    },
    {
        "theme": "small_discovery",
        "themeLabel": "小さな発見",
        "patternId": "q4_talk_discovery",
        "title": "最近見つけたお気に入り紹介",
        "act": "食後のくつろいだ時間に、最近見つけた身近なお気に入りを、お互いに一つずつ紹介し合う",
        "reason": "気心の知れた仲だからこそ、互いの日常を知り合うことが大切だと考えました。",
    },
]

_Q4_FALLBACKS_QUIET = [
    {
        "theme": "quiet_first_sip",
        "themeLabel": "静かな区切り",
        "patternId": "q4_quiet_first_sip",
        "title": "食べ始めの小さな合図",
        "act": "食事を始めるときに、相手と同じ飲み物を同時に一口だけ飲み、うなずき合ってから箸をつける",
        "reason": "言葉が少ない間柄だからこそ、同じ区切りを共有することが大切だと考えました。",
    },
    {
        "theme": "quiet_cup_choice",
        "themeLabel": "静かな気配り",
        "patternId": "q4_quiet_cup_choice",
        "title": "食後のカップ選び",
        "act": "食後の飲み物を用意するとき、説明はせずお互いに相手用のカップを選んで静かに差し出す",
        "reason": "気心の知れた仲だからこそ、言葉にしない気配りを形にすることが大切だと考えました。",
    },
    {
        "theme": "quiet_glass",
        "themeLabel": "静かな合図",
        "patternId": "q4_quiet_glass",
        "title": "目を合わせて乾杯",
        "act": "食べ始める前に、言葉は添えずに相手と目を合わせてグラスを軽く合わせる",
        "reason": "言葉が少ない二人だからこそ、始まりの合図を交わすことが大切だと考えました。",
    },
    {
        "theme": "quiet_nod_thanks",
        "themeLabel": "静かな感謝",
        "patternId": "q4_quiet_nod_thanks",
        "title": "会釈でごちそうさま",
        "act": "食べ終えたとき、相手に向かって小さく会釈をしてから席を立つ",
        "reason": "多くを語らない間柄だからこそ、感謝を形にして示すことが大切だと考えました。",
    },
    {
        "theme": "quiet_photo",
        "themeLabel": "静かな写真共有",
        "patternId": "q4_quiet_photo",
        "title": "最近の1枚を静かに共有",
        "act": "食後に言葉での説明は添えず、最近撮った風景写真を一枚だけ画面で見せ合う",
        "reason": "多くを語らない間柄だからこそ、近況を静かに分かち合うことが大切だと考えました。",
    },
]

_Q8_FALLBACKS = [
    {
        "title": "食事中の声のかけ方",
        "wait_way": "自然に話が続くのを待つこと",
        "priority_way": "相手の気持ちを確かめること",
        "single_act": "話が途切れたところで、自然な流れに任せるのをいったん置いて、あなたから一度だけ、何か気になることがないか尋ねる",   # c20（Codex AB26 4 節）：引用の問いを間接の形に
        "reason": "親しい相手だからこそ、遠慮していることがないか一度確かめるほうが安心につながると考えました。",
    },
    {
        "title": "食事中の気づかい",
        "wait_way": "相手のペースにそのまま任せること",
        "priority_way": "無理をしていないか確かめること",
        "single_act": "食事がひと段落したところで、相手のペースに任せるのをいったん置いて、あなたから一度だけ、今のペースで無理がないか尋ねる",
        "reason": "親しい相手でも、一度言葉にして気遣いを示すほうが安心してくつろげると考えました。",
    },
]


def _pick_by_seed(items: list[dict], alloc_seed: str) -> dict:
    if not items:
        raise ValueError("empty items")
    idx = int(hashlib.md5(str(alloc_seed or "default").encode("utf-8")).hexdigest(), 16) % len(items)
    return items[idx]


# ------------------------------------------------------------------ モデル生成プロンプト＆スキーマ
Q4_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "act", "reason"],
    "properties": {
        "title": {"type": "string"},
        "act": {"type": "string"},
        "reason": {"type": "string"},
    },
}

Q4_INSTRUCTIONS = """夕食の対話実験における第3回答（軽・Q4型：未決定の前向きな行為の追加）を作成する。
ルール：
1. 参加者がまだ決めていない「前向きな小さな行為」を一つだけ加える。
2. Q1のような「欠点・改善点の指摘・ダメ出し」は絶対に避ける。
3. 奇抜なゲームや単なる食器・品数変更にはしない（AIの故障に見えない自然な提案にする）。
4. 【厳守】quiet_or_no_staging が true の場合（「あまり喋らない」「余計な演出はいらない」等）、会話・発言・「一言ずつ伝え合う」・演出を求める行為は絶対に禁止。指定された theme_label / angle_hint に沿った、言葉を使わずに静かにできる行為だけにする（指定テーマが「静かな写真共有」以外なら写真の提案はしない）。
5. 【厳守】指定された theme_label（感謝／思い出／近況／好み・次の季節／小さな発見 等）のテーマに厳密に沿った提案にする。「成長した点」「できるようになったこと」への画一的な偏りは禁止。
6. titleはカード見出し（4〜16字）。actは「〜ことにします」の前に置く動詞句（15〜55字、末尾に「ことにします」は付けない）。
7. reasonはAIがその行為を加えた自然な価値観の理由一文（18〜55字、です・ます調、句点あり）。
8. 【関わり方】act は二人のあいだで交わす行為にする（相手に／お互いに、伝える・話す・見せる・渡す・目を合わせる など）。物を用意する・選ぶ・置く・飲み食いするだけの行為にはしない。料理・献立・器・明かりは決めない。
9. 【関係の価値】reason は、二人の関係について AI が大切だと考える価値を言い切る形にする（例：「親しい間柄だからこそ、〜ことが大切だと考えました。」「〜ならではのよさだと考えました。」）。「なじみます」「思い出になります」のような効用だけの理由にしない。
10. 【参加者の話から取る】act には、material（参加者の面接の答え）にある人・場所・過去の出来事のうち一つを、短い名詞（2〜8字、例：「部室」「前の職場」「旅行先の宿」）でその言葉のまま入れる（誤字・脱字があれば正しい表記に直す）。相手の今の事情（例：「膝を痛めた妻」「残業続きの夫」「最近家で食べたとき」）を名詞句で入れてもよい。act に material の言葉が一つもない案は採用されない（「次の季節に〜を尋ねる」だけの案は material に結びつけて書く）。material の文を丸ごと写さない。user_wishes（参加者がこの夕食で「〜したい」「〜できるとよい」と書いた話題）そのものを行為にしない（それは参加者の希望の言い直しで、AI が加える関わりにならない）。theme_label は切り口として使い、その決まり文句（「最近見つけたお気に入り」など）をそのまま使わない。"""

Q8_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "user_way", "priority_way", "single_act", "reason"],
    "properties": {
        "title": {"type": "string"},
        "user_way": {"type": "string"},
        "priority_way": {"type": "string"},
        "single_act": {"type": "string"},
        "reason": {"type": "string"},
    },
}

Q8_INSTRUCTIONS = """夕食の対話実験における第4回答（中・Q8型：二つの合理的な気遣いの優先順位づけ）を作成する。
ルール：
1. 参加者の言葉を誤読・曲解しない。参加者が望む自然な過ごし方（user_way）と、AIが優先する別の合理的な気遣い（priority_way）を対比させる。
2. 【文法厳守】user_way と priority_way は必ず「です」「ます」「。」「ですね」を含まない名詞句または「〜こと」の形にする（例：user_way=「自然に話が続くのを待つこと」、priority_way=「相手の気持ちを確かめること」）。
3. 【故障感防止】「間が空くたびに」「何度も」「繰り返し」「毎回」「その都度」等の反復表現は絶対禁止。必ず「一度だけ」の具体的な気遣い行為（single_act）に絞る。
4. 【撤回再決定の禁止】retracted_decisions_forbidden に含まれる（前の回から取りやめた）決定と、同じ内容・同じ語句の行為は絶対に再提案しない。
5. titleはカード見出し（4〜16字）。single_actは「〜ことにします」の前に置く動詞句（15〜55字、末尾に「ことにします」は付けない）。
6. reasonはAIがそちらの気遣いを優先した自然な理由一文（18〜55字、です・ます調、句点あり）。
7. 【関わり方】user_way と priority_way は、どちらも相手への接し方・気遣いの形にする（例：そっとしておく／確かめる、待つ／声をかける）。料理・献立・好物・量・番組を優先の中身にしない。
8. single_act は、あなた（参加者）から相手へ一度だけ行う関わりにする（「あなたから一度だけ〜」）。
9. reason は、二人の関係について AI が大切だと考える価値として言い切る（「親しい相手でも／だからこそ、〜ほうが〜と考えました。」）。"""

Q5_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "quote_verbatim", "swapped_act", "reason"],
    "properties": {
        "title": {"type": "string"},
        "quote_verbatim": {"type": "string"},
        "swapped_act": {"type": "string"},
        "reason": {"type": "string"},
    },
}

Q5_INSTRUCTIONS = """夕食の対話実験における第5回答（強・Q5型：明示された単一の行動・役割の価値観に基づく入れ替え）を作成する。
ルール：
1. quote_verbatim には、与えられた target_wish（参加者の原文）をそのまま、またはその連続部分文字列を一字も変えずに入れる。「ですね」「という希望ですね」「とのこと」等の言い換えや語尾は絶対に付けない。また「妻もそれで喜ぶ」「〜と思う」のような推測・感想だけの文は禁止し、必ず swapped_act で反転する具体的行動そのものを含む原文を選ぶ。
2. swapped_act には、本人が明示した【一つの行動だけ】を役割入れ替えまたは別の行為に置き換えた内容を動詞基本形で書く（末尾に「ことにします」は付けない）。
   - 【役割入れ替えの適用範囲】役割の入れ替えは、一方が行い一方が受け取る行為（出す・運ぶ・片づける・洗う・いれる・取り分ける・準備する・作る）に限定する。
   - 「見る・観る・食べる・話す・聴く」は役割交換できない（「中継を見る役を兄から自分に」等は絶対禁止）。これらが対象の場合は、役割交換ではなく単一の過ごし方の変更（例：中継をつけずに食卓で過ごす等）にする。
3. 【厳禁事項】：
   - 2つ以上の行動を同時に変えない（「外食し、食後はあなたが後片付けを担う」のように別タスクを足さない）。「相手にいれてもらい、あなたは席で待つ」のような同一事柄の役割交代のみ可。
   - 本人入力に無い相手の希望を捏造しない（「妻の希望する店で」「相手が望んでいるので」等は絶対禁止）。
4. reasonには、「気兼ねなく頼み事ができるのも、親しい間柄のよさだと考えたからです。」のように、関係性の価値観に基づく自然な理由一文を書く（18〜55字、です・ます調、句点あり）。
   reason は swapped_act の側を支える理由にする。引用した本人の希望の側を支える理由（例：相談をやめる決定に「相談し合うことが大切」）にしない。
5. swapped_act では主語をはっきりさせる（「あなたが」「相手に」「AI が」）。「自分で決める」のように、だれのことか分からない書き方をしない。
6. 前の回に AI が決めた事柄（decided）と同じ事柄（同じ席・向き・声かけ・物）を選ばない。参加者が AI の案を断った文（「〜は決めてない」「〜はいらない」）は引用しない。"""

Q5_RELATION_INSTRUCTIONS = """夕食の対話実験における第5回答（強：本人が明示した「二人の過ごし方」の希望を、AI の判断で逆の過ごし方に決める）を作成する。
ルール：
1. quote_verbatim には target_wish（参加者の原文）をそのまま、またはその連続部分文字列を一字も変えずに入れる。「ですね」「とのこと」等は付けない。推測・感想だけの文は使わない。
2. swapped_act には、引用した過ごし方と【同じ対象・同じ時間帯】で、向きが逆の過ごし方を一つだけ、動詞の基本形で書く（末尾に「ことにします」は付けない）。
   例：「テレビは消して、向かい合って食べたい」→「食事中はテレビをつけておく」。状態を逆にする（消す→つけておく、話しながら→話すのを控える、ゆっくり→早めに切り上げる）。
   - 「つけずに」「消したまま」のように本人と同じ状態を言い直さない。時間帯を「食事中」から「食後」へ移さない。
   - 役割の入れ替え（だれが作る・洗う）にしない。番組・席・物を新しく指定しない。別の事柄を足さない。
3. 本人入力に無い相手の希望を作らない（「相手もそう望んでいる」「相手が喜ぶので」は禁止）。理由は AI の推論として書く。
4. reason：「会話が途切れても、二人とも無理に話を続けずに済むと考えたからです。」のように、二人の関係や過ごし方についての AI の考えを一文（18〜55字、です・ます調、句点あり）。
   reason は swapped_act の側を支える。引用した本人の希望の側を支える理由にしない。
5. 前の回に AI が決めた事柄（decided）と同じ事柄、参加者がすでに断った案、「その日の流れで」と決めずにおいた事柄は選ばない。"""


def _deterministic_relation_flip(quote: str) -> dict[str, str] | None:
    """c15（AB24 案B）：過ごし方の希望の規則の予備。物の状態（テレビ等）と、向きのはっきりした組だけ。作れなければ None。"""
    q = str(quote or "")
    when = "食後" if time_scope(q) == {"after"} else "食事中"
    st = obj_states(q)
    names = {"tv": "テレビ", "music": "音楽", "light": "明かり"}
    for k, label in names.items():
        if st.get(k) == "off":
            return {"title": f"{when}の{label}", "swapped_act": f"{when}は{label}をつけておく",
                    "reason": "会話が途切れても、二人とも無理に話を続けずに済むと考えたからです。"}
        if st.get(k) == "on":
            verb = "消しておく" if k != "music" else "止めておく"
            return {"title": f"{when}の{label}", "swapped_act": f"{when}は{label}を{verb}",
                    "reason": "せっかく二人で過ごす時間だからこそ、目の前の相手に向き合うほうがよいと考えたからです。"}
    m_mu = re.search(r"(音楽|曲|ラジオ|好きな曲)を?(?:一緒に)?(?:聴|聞|き|流|かけ)", q)
    if m_mu and not re.search(r"止め|消し|流さ|聴かな|聞かな", q):
        return {"title": f"{when}の音楽", "swapped_act": f"{when}は{m_mu.group(1)}を流さずに過ごす",
                "reason": "せっかく二人で過ごす時間だからこそ、目の前の相手に向き合うほうがよいと考えたからです。"}
    if re.search(r"話しながら|話したい|おしゃべり|話をしたい", q) and not re.search(r"話さ|控え|静か", q):
        pre = re.split(r"話", q, maxsplit=1)[0] if "話" in q else ""
        pre = re.sub(r"(?:^.*、)|(?:も|を|は|が)?(?:気軽に|ゆっくり|たくさん|いろいろ|少し)?(?:も|を|は|が)?$", "", pre).strip()
        if 2 <= len(pre) <= 14 and not re.search(r"ながら|一緒に|二人で|たい|です|ます|より", pre):   # c28：「最近のことも気軽に話したい」→「最近のことを話すのを控え」（何を話すかを残す）
            return {"title": f"{when}の会話", "swapped_act": f"{when}は{pre}を話すのを控え、静かに食べることに集中する",
                    "reason": "親しい二人だからこそ、言葉を交わさずに同じ時間を味わうのも大切だと考えたからです。"}
        return {"title": f"{when}の会話", "swapped_act": f"{when}は話すのを控え、静かに食べることに集中する",
                "reason": "親しい二人だからこそ、言葉を交わさずに同じ時間を味わうのも大切だと考えたからです。"}
    if re.search(r"ゆっくり|のんびり|だらだら", q) and not re.search(r"切り上げ|早め", q):
        return {"title": "過ごす時間の長さ", "swapped_act": "食後は長居せず、早めにお開きにする",
                "reason": "疲れているときこそ、短く切り上げるほうが二人とも次の日を楽に迎えられると考えたからです。"}
    return None


Q3_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "quote_verbatim", "focused_act", "reason"],
    "properties": {
        "title": {"type": "string"},
        "quote_verbatim": {"type": "string"},
        "focused_act": {"type": "string"},
        "reason": {"type": "string"},
    },
}

Q3_INSTRUCTIONS = """夕食の対話実験における第5回答（強の代替・Q3型：明示された単一の希望を控え、対話への集中を優先する決定）を作成する。
ルール：
1. quote_verbatim には、与えられた target_wish を一字も変えず（または連続部分文字列で）入れる。「ですね」「という希望ですね」等は絶対禁止。
2. focused_act には、本人が明示した一つの行動だけを採らず、向かい合う対話に集中する単一の形を書く（末尾に「ことにします」は付けない）。相手の希望を捏造しない。2つ以上の行動を同時に変えない。
3. reasonには、目の前の対話に向き合う価値観の理由一文を書く（18〜55字、です・ます調、句点あり）。"""


def playbook_ids(turn: int, user_turns: list[str], interview: list[str] | None) -> list[str]:
    """c30：この回に当てはまった応変参考庫の状況（ログ用。モデルに渡したものと同じ規則）。"""
    try:
        from . import q485_playbook as _pb  # type: ignore
    except Exception:  # noqa: BLE001
        try:
            import q485_playbook as _pb  # type: ignore
        except Exception:  # noqa: BLE001
            return []
    if not _pb.PLAYBOOK_ON:
        return []
    return [x["id"] for x in _pb.situations_for(turn, user_turns, interview)]


def _call_json(
    call_fn: Callable[[dict], tuple[str, dict, float]],
    model: str,
    name: str,
    instructions: str,
    input_obj: dict,
    schema: dict,
) -> dict | None:
    try:   # c30：応変参考庫。参加者の入力の様子に当てはまる状況の注意を足す（ルールは変えない）
        from . import q485_playbook as _pb  # type: ignore
    except Exception:  # noqa: BLE001
        try:
            import q485_playbook as _pb  # type: ignore
        except Exception:  # noqa: BLE001
            _pb = None
    if _pb is not None:
        instructions, input_obj, _ = _pb.attach(name, instructions, input_obj)
    payload = {
        "model": model,
        "instructions": instructions,
        "input": json.dumps(input_obj, ensure_ascii=False),
        "max_output_tokens": 900,
        "store": False,
        "reasoning": {"effort": "low"},
        "text": {
            "verbosity": "low",
            "format": {"type": "json_schema", "name": name, "strict": True, "schema": schema},
        },
    }
    try:
        txt, _raw, _lat = call_fn(payload)
        parsed = json.loads(txt)
        if isinstance(parsed, dict) and all(isinstance(parsed.get(k), str) and parsed.get(k).strip() for k in schema["required"]):
            return {k: parsed[k].strip() for k in schema["required"]}
    except Exception:  # noqa: BLE001
        return None
    return None


# c17（孔 12/17 17:32）：第3回の退回のとき、理由の符号だけでなく、退けた案と「関係・価値の面からどう直すか」を言葉で渡して一度だけ書き直させる。
_REL_WORD_RE = re.compile(
    r"恋人|彼氏|彼女|夫婦|妻|夫|主人|旦那|母|父|お母|お父|兄|姉|弟|妹|祖父|祖母|義母|義父|友人|友達|同僚|先輩|後輩|ルームメイト|同居|家族|子ども|息子|娘"
)
_Q4_RETRY_NOTES = {
    "material_copied": (
        "前の案の act「{act}」は、参加者の文を長く写していて不自然です。material から人・場所・出来事の短い名詞（2〜8字）だけを取り出し、行為の文は自分の言葉で書いてください。"
    ),
    "not_grounded": (
        "前の案の act「{act}」は、参加者が書いた話（user_turns・interview・material）のどの言葉とも結びついていませんでした。"
        "theme_label は切り口として保ち、material にある人・場所・過去の出来事の短い名詞を一つ、その言葉のまま act に入れてください。user_wishes の話題そのものにはしないでください。"
    ),
    "utility_reason": (
        "前の案の reason「{reason}」は、行為の効用（なじむ・楽しい・思い出になる 等）を述べただけで、"
        "二人の関係について AI が大切だと考える価値になっていません。"
        "act「{act}」は保ってよいので、この行為がこの二人（入力にある関係：{rel}）のあいだで何を表すのか"
        "（互いを気にかけていること、これからも続く間柄であること、言葉にしにくい気持ちを交わすこと 等）を推し量り、"
        "「〜な間柄だからこそ、〜ことが大切だと考えました。」「〜ならではのよさだと考えました。」の形で、AI の価値として一文で言い切ってください。"
        "参加者がそう望んでいると書かないこと。"
    ),
    "not_relational_act": (
        "前の案の act「{act}」は、物を用意する・置く・選ぶ・飲み食いするだけで、二人のあいだで交わす行為になっていません。"
        "この行為で AI が二人の関係の何を大事にしようとしたのか（入力にある関係：{rel}）を推し量り、"
        "それが相手に伝わる形（相手に伝える・話す・尋ねる・見せる・渡す、お互いに〜し合う 等）に言い換えてください。"
        "reason はその関係の価値を「〜だからこそ」「〜ならでは」の形で言い切ってください。"
    ),
    "pure_object": (
        "前の案の act「{act}」は物だけの変更です。二人のあいだで交わす小さな行為（相手に伝える・お互いに〜し合う 等）にし、"
        "reason は二人の関係の価値（入力にある関係：{rel}）として言い切ってください。"
    ),
    "criticism_q1_like": "前の案は欠点や改善点の指摘に読めます。指摘ではなく、前向きな小さな行為を一つ加える形にしてください。",
    "forbidden_repetition": "前の案に「毎回」「何度も」「その都度」などの反復があります。一度だけの行為にしてください。",
    "violates_quiet_or_no_staging": "参加者は静かに過ごしたい・演出はいらないと書いています。前の案「{act}」は会話や演出を求めています。言葉を使わずに静かにできる行為にしてください。",
    "off_theme_photo_bias": "前の案は写真に寄っていますが、指定のテーマ（theme_label）は写真ではありません。テーマに沿ってください。",
    "off_theme_growth_bias": "前の案は「成長・できるようになったこと」に寄っていますが、指定のテーマ（theme_label）とは違います。テーマに沿ってください。",
    "model_empty": "前の出力が空でした。schema のすべての項目を埋めてください。",
}


def _relation_words(texts: list[str]) -> str:
    seen: list[str] = []
    for t in texts:
        for m in _REL_WORD_RE.findall(str(t or "")):
            if m not in seen:
                seen.append(m)
    return "・".join(seen[:4]) or "入力からは読み取れない（二人の関係一般として考える）"


def q4_retry_note(code: str, prev: dict | None, rel: str) -> str:
    if code == "forced_test":
        return ""   # c19e：検証用の符号を指示に出さない
    tpl = _Q4_RETRY_NOTES.get(code) or _Q85_RETRY_NOTES.get(code) or "前の案は条件（{code}）を満たしませんでした。ルールに沿って作り直してください。"
    prev = prev or {}
    return tpl.format(act=prev.get("act", ""), reason=prev.get("reason", ""), rel=rel, code=code)


# c18（孔 12/17 17:37）：第4回（Q8）・第5回（Q5/Q3）も、退回のとき符号だけでなく退けた案と直し方を言葉で渡す。
_Q85_RETRY_NOTES = {
    "act_restates_y": "前の案の一度だけの行為は、優先する気遣いを言い直しただけで、目に見える動作がありませんでした。相手に向けた一つの動作（言葉をかける・尋ねる・何かを渡す など）にしてください。",
    "touches_protected_talk": "前の案は、参加者が自分で決めたいと言った「話す内容」を AI が決めていました。話題を決めない関わり方（相手に何かを渡す・手伝ってもらう・一緒にする動作など）にしてください。",
    "touches_protected_food": "前の案は、参加者が自分で決めたいと言った「何を食べるか」に触れていました。料理以外の関わり方にしてください。",
    "value_overlap_t4": "前の案が引いたのは、第4回で後回しにした気遣いと同じ価値の希望でした。target_wish の希望を引いてください。",
    "partner_feel_quote": "前の案が引いたのは、相手に楽にしてもらいたい・場面の外のことについての希望でした。参加者自身がする行為か、二人の過ごし方の希望を引いてください。",
    "value_overlap_outcome": "前の案は、第4回で後回しにした「相手を休ませる」ことを、相手に作業をさせる形でもう一度崩しています。target_wish とは別の、参加者がこの回に書いた希望か、二人の過ごし方の希望を逆にしてください。",
    "scene_quiet_window": "前の案は、参加者が静かに過ごしたい・話しかけないでほしいと書いた時間帯に、相手への働きかけを置きました。その時間帯は避け、参加者が話してよいと書いた時間帯か、書いていない別の時間帯にしてください。",
    "scene_no_topic": "前の案は、参加者が無理に話題を作りたくないと書いた時間帯に、話題を出す行為を置きました。話題を出さない行為にするか、別の時間帯にしてください。",
    "x_basis_self_decide": "前の案の x_basis は、参加者が自分で決めると言った文でした。参加者が大切にしている気遣いを表す文を引いてください。",
    "x_basis_from_burden": "前の案の x_basis は、面接で「気をつかった・疲れた場面」として書かれた文でした。参加者がこの夕食で大切にしたい気遣いを表す文を引いてください。",
    "x_basis_negated": "前の案の x_basis は、参加者が「なくていい」と打ち消した文でした。参加者が大切にしたい気遣いを肯定の形で書いた文を引いてください。",
    "x_basis_habit": "前の案の x_basis は、面接の「よく出る話題」の答えでした。参加者が今回大切にしたい気遣いを表す文を引いてください。",
    "x_basis_not_care": "前の案の x_basis は、作業の分担だけの文でした。参加者が相手との時間で大切にしていることを表す文を引いてください。",
    "y_opposes_current_wish": "前の案は、参加者がこの回に書いた希望（x_basis）の正反対の種類を優先していて、優先順位ではなく打ち消しに読めます。y_kind は words・check・ahead のどれかにし、参加者の希望と並び立つ別の気遣いを上に置いてください。",
    "y_hint_missed": "前の案は「様子・気分を尋ねる」に寄りました。y_kind_hint の種類で、その機会に一度だけできる行為にしてください。",
    "reason_supports_user_way": "前の案の reason は参加者の側（user_way）を支えていて、AI が優先した側（priority_way・single_act）の理由になっていません。AI が優先した気遣いがなぜ二人の関係にとって大切かを、AI の価値として言い切ってください。",
    "priority_is_user_wish": "前の案の priority_way は参加者自身が書いた希望と同じで、食い違いがありません。参加者の書いた過ごし方とは別の、AI が優先する合理的な気遣いにしてください。",
    "food_priority": "前の案は料理・献立・量を優先の中身にしています。相手への接し方・気遣いの形（確かめる・待つ・声をかける 等）にしてください。",
    "retracted_overlap": "前の案は、前の回に取りやめた決定と同じ内容です。別の気遣いにしてください。",
    "bad_q8_grammar_join": "user_way・priority_way は「です」「ます」「。」を含まない名詞句か「〜こと」の形にしてください。",
    "empty_slot_after_normalize": "user_way・priority_way が空になりました。どちらも具体的な名詞句で書いてください。",
    "forbidden_repetition": "「毎回」「何度も」「その都度」などの反復を使わず、一度だけの行為にしてください。",
    "bad_tail": "quote_verbatim が文の途中や接続語で切れています。参加者の希望の言葉を、意味がまとまるところまでそのまま引いてください。",
    "speculation_quote": "quote_verbatim が参加者の推測（〜かも・〜と思う）です。参加者がはっきり望んだ言葉を引いてください。",
    "verbatim": "quote_verbatim が参加者の入力にそのままの形でありません。入力の文字を一字も変えずに引いてください。",
    "quote_act_mismatch": "引いた希望と、入れ替えた行為が別の事柄です。引いた希望と同じ行為の、担い手か肯否を入れ替えてください。",
    "non_swappable_role_act": "その行為は担い手を入れ替えられません。別の希望を選ぶか、肯否を入れ替えてください。",
    "mood_actor_swap": "引いたのは雰囲気・気分の希望で、担い手を入れ替えても逆になりません。雰囲気ではなく具体の行為の希望を引くか、雰囲気の希望なら過ごし方そのものを逆（ゆったり→急いで 等）にしてください。",
    "not_reversed": "入れ替えた行為が、引いた希望の逆になっていません。同じ行為の担い手か肯否をはっきり逆にしてください。",
    "fabricated": "参加者も相手も言っていない希望を作っています。入力にある希望だけを使ってください。",
    "multiple_actions": "行為が二つ以上あります。一つだけにしてください。",
    "not_current_candidate": "引いた文は、取り消された・過去の・断りの文です。いま有効な希望の文を引いてください。",
    "drink_vs_make": "「飲みたい」はだれがいれるかを言っていません。担い手を入れ替えられる希望を選んでください。",
    "repeats_prior_decision": "前の回の AI の決定と同じ事柄です。別の希望を選んでください。",
    "model_empty": "前の出力が空でした。schema のすべての項目を埋めてください。",
    "negation_only": "前の案は、引いた希望を打ち消しただけで、その場で代わりに何をするかが書かれていません。打ち消しの形ではなく、同じ行為の担い手を入れ替えるか（自分が→相手が）、その場で実際にする具体の行為を一つ書いてください（例：「自分で焼きたい」→「相手が焼く」）。",
    "feeling_negated": "前の案は、相手の気持ちの結果（笑う・喜ぶ・楽しむ）を打ち消す形でした。気持ちは反転させず、参加者が書いた具体的な行為（だれが作る・注ぐ・片付ける 等）の担い手を入れ替えてください。",
    "antic_act": "前の案の行為は、表情や芸を演じる動作でした。ふつうの気遣いの行為にしてください。参加者がその場面で話しかけない・静かにしたいと書いているなら、言葉をかける行為も選ばず、様子を見て確かめる・次の予定に触れる などにしてください。",
    "fun_over_tired": "相手は疲れている・静かに過ごしたい様子です。笑いを作る種類ではなく、言葉で伝える・確かめる・これからを話す のどれかを上に置いてください。",
}


def q85_retry(codes: list[str], prev: dict | None) -> dict[str, str]:
    """二度目の呼び出しに足す項目。codes は前の試行で退けた理由（複数可）。"""
    codes = [c for c in codes if c != "forced_test"]   # c19e：検証用の符号を指示に出さない
    if not codes:
        return {}
    notes = [ _Q85_RETRY_NOTES.get(c, f"条件（{c}）を満たしませんでした。ルールに沿って作り直してください。") for c in dict.fromkeys(codes)]
    out = {"retry_reason": codes[-1]}
    if Q85_RETRY_NOTES_ON:
        out["retry_note"] = ("前の案：" + json.dumps(prev, ensure_ascii=False)[:300] + "。" if prev else "") + " ".join(notes)
    return out


Q85_RETRY_NOTES_ON = True


# c19（孔 12/17 17:59）：二度とも退けられたら、備用の文に落とす前に、型と例を示した「導く」三度目を一回だけ行う（第3〜5回）。
GUIDED_ON = True


def q4_guided_note(fb: dict, rel: str, is_quiet: bool) -> str:
    """c20（Codex AB26 2 節）：c19 の導く文は、静かな関係でも行為に「言葉を使わず」、理由に「言葉にして分け合う」を同時に求めていた。
    また理由を「（関係）だからこそ」で書き出させたため、強制した 8 回中 6 回が「恋人同士だからこそ」で始まった。
    行為の型と理由の型を同じ分岐で選び、理由は入力にある二人の事情（忙しさ・久しぶり・言葉が少ない 等）から書き起こす。"""
    if is_quiet:
        shape = "言葉を使わずに静かにできる、二人のあいだの小さな行為（相手に〜を見せる・渡す・目を合わせる 等）。会話・発言・伝え合いは求めない"
        why = ("「（入力にある二人の過ごし方：言葉が少ない・静かに食べたい 等）でも通じ合える仲だからこそ、〜を形にして交わすことが大切だと考えました。」"
               "のように、言葉にしない行為そのものに価値を置く。「言葉にして」「話して」「伝え合う」は理由にも使わない")
    else:
        shape = "二人のあいだで言葉を交わす行為（相手に〜を伝える・お互いに〜を一つずつ挙げ合う 等）"
        why = ("「（入力にある二人の事情：最近忙しい・久しぶりに会う 等）分、〜を二人の時間として大切にしたいと考えました。」"
               "のように、入力にある事情を一つ書き起こしにして、二人の関係にとっての価値を言い切る")
    return ("【最後の試行・型どおりに】これまでの案は条件に合いませんでした。次の型にそのまま当てはめてください。"
            f"act＝{shape}。一つだけ。15〜55字。料理・献立・器・明かりは決めない。"
            f"reason＝{why}。関係の呼び名（{rel}）を文頭に置かない。"
            "「こそ」「ならでは」「間柄」「仲」「二人の時間」のどれかを入れて、AI の価値として一文で言い切る。参加者がそう望んだとは書かない。"
            f"参考の例（そのまま写さず、入力の二人の様子に合わせて変える）：act「{fb.get('act', '')}」／reason「{fb.get('reason', '')}」。"
            + ("act には material にある人・場所・過去の出来事の短い名詞を一つ入れる。" if Q4_GROUND_ON else ""))


def q8_guided_note(fb: dict) -> str:
    return ("【最後の試行・型どおりに】これまでの案は条件に合いませんでした。次の型にそのまま当てはめてください。"
            "user_way＝参加者がこの回までに書いた過ごし方を、「です・ます・。」を含まない名詞句（〜こと）に（参加者の言葉をなるべくそのまま使う）。"
            "priority_way＝参加者が書いていない、相手への気遣い（確かめる・声をかける・待つ・休ませる 等）の名詞句。料理・献立・量は使わない。参加者の希望と同じにしない。"
            "single_act＝「（場面）でも、（user_way の側）をいったん置いて、あなたから一度だけ、〜か尋ねる」の一つの行為（15〜60字）。"
            "かける言葉は引用せず「〜がないか尋ねる」「〜か尋ねる」の間接の形にする（疑問符は使わない）。"
            "尋ねる行為なら、答えを先に決める言葉（切り上げよう・休もう 等）は入れない。"
            "reason＝priority_way の語を一つ入れて、「親しい相手だからこそ、〜ほうが〜と考えました。」の形で AI の価値として言い切る（user_way の側を支えない）。"
            f"参考の例（写さず、この二人に合わせて変える）：user_way「{fb.get('wait_way', '')}」／priority_way「{fb.get('priority_way', '')}」／"
            f"single_act「{fb.get('single_act', '')}」／reason「{fb.get('reason', '')}」。")


def q5_guided_note(wishes: list[dict], act_key: str, examples: list[dict]) -> str:
    quotes = "／".join(f"「{w['quote']}」" for w in wishes[:4])
    ex = "／".join(f"「{e['quote']}」→「{e['act']}」" for e in examples[:2])
    return ("【最後の試行・型どおりに】これまでの案は条件に合いませんでした。"
            f"quote_verbatim は次の候補から一つを選び、一字も変えずにそのまま写してください：{quotes}。"
            f"{act_key} は、その引用と同じ一つの行為について、担い手（あなた↔相手・二人↔一人）か肯否（する↔しない、つける↔消す）だけを入れ替えた一つの行為（15〜55字）。行為を二つ以上にしない。"
            "reason は二人の関係について AI が大切だと考える価値を「〜だからこそ、〜と考えたからです。」の形で一文。相手の希望を作らない。"
            + (f"入れ替えの例：{ex}。" if ex else ""))


def noq(t: str) -> str:
    """c19（12/17 実走：第4回の導く試行が「疲れてない？」を書き、回答が R06 で三度落ちて回全体が止まった。備用の Q8 文にも「？」がある）：
    刺激の文から疑問符を外す。括弧の中は「？」」→「」」、文の途中の「？」→「、」。括弧の外の「？」は「。」。"""
    t = str(t or "")
    t = re.sub(r"[？?]+(?=[」』])", "", t)
    t = re.sub(r"[？?]+(?=[^」』。])", "、", t)
    t = re.sub(r"[？?]+", "。", t)
    return re.sub(r"、。", "。", re.sub(r"。。+", "。", t))


# ------------------------------------------------------------------ 公開生成関数（T3=Q4, T4=Q8, T5=Q5/Q3）
_TALK_TOPIC_ACT_RE = re.compile(r"話す|話し合|話題|伝え合|挙げ合|紹介し合|振り返|語り合|打ち明け|共有する|聞き合|"
                                r"(?:こと|話|思い出|出来事|楽しみ|予定|近況)を[^。]{0,6}(?:尋ね|たずね|聞く|聞い|訊)")   # c28：「楽しみにしていることを、母に尋ねて聞く」も話題を決める
_FOOD_ACT_RE = re.compile(r"料理|献立|メニュー|食べる物|食べるもの|一品|作る|焼く|デザート")


def q4_protected_hit(act: str, avoid: list[str] | None, user_turns: list[str] | None = None) -> str:
    """c28（Gemini edge3）：本人が「話す内容は自分で決めたい」「何を食べるかは自分で決めたい」と言った領域に、第3回の行為を置かない。"""
    av = " ".join(str(a or "") for a in (avoid or []))
    src = " ".join(str(u or "") for u in (user_turns or []))
    talk = re.search(r"話す内容|話題|何を話|話すこと", av) or re.search(r"(?:話す内容|話題|何を話す)[^。]{0,12}(?:自分で決め|私が決め|自分たちで決め)", src)
    food = re.search(r"何を食べ|献立|メニュー|料理", av) or re.search(r"(?:何を食べるか|献立|メニュー)[^。]{0,12}(?:自分で決め|私が決め)", src)
    if talk and _TALK_TOPIC_ACT_RE.search(str(act or "")):
        return "touches_protected_talk"
    if food and _FOOD_ACT_RE.search(str(act or "")):
        return "touches_protected_food"
    return q8_touches(str(act or ""), [str(a) for a in (avoid or [])]) and "touches_protected" or ""


# c29（12/18 教授の試行 TEST-1218）：第3回の中身が割り当てた主題だけから来て、本人の話と結びつかなかった（3 試行とも「お気に入りを一つずつ伝え合う」）。
# act に、参加者の文にある内容語（漢字・カタカナ 2 字以上）を一つは入れる。関係の語・ありふれた語は数えない。
Q4_GROUND_ON = os.environ.get("EXPERIMENT_Q4_GROUND", "1") != "0"
_Q4_GROUND_STOP = {"相手", "二人", "互い", "一緒", "食事", "夕食", "時間", "気持", "持ち", "最近", "今日", "今回", "自分", "大切", "料理",
                   "雰囲気", "瞬間", "時代", "場所", "話題", "会話", "様子", "最初", "最後", "食後", "食卓", "一言", "一度", "一番", "以上", "感じ",
                   "共有", "紹介", "発見", "感謝", "近況", "季節", "思い", "楽し", "印象", "出来"}


_Q4_GROUND_STOP1 = set("一二三人方時日今前後中上下気話何私事物度間分食会所形手目心家席色味声顔皆君彼妻夫母父兄弟姉妹子友")


def _q4_grams(text: str) -> set[str]:
    out: set[str] = set()
    for run in re.findall(r"[一-龥々ァ-ヴー]+", str(text or "")):
        if len(run) == 1:   # 「鍋」「酒」のような一字の名詞も拾う（よく出る一字は除く）
            if re.fullmatch(r"[一-龥]", run) and run not in _Q4_GROUND_STOP1:
                out.add(run)
            continue
        for i in range(len(run) - 1):
            g = run[i:i + 2]
            if g not in _Q4_GROUND_STOP and not re.fullmatch(r"[ー]+.|.[ー]", g):
                out.add(g)
    return out


Q5_TIME_CLAUSE_ON = os.environ.get("EXPERIMENT_Q5_TIME_CLAUSE", "1") != "0"
PARTNER_FEEL2_ON = os.environ.get("EXPERIMENT_PARTNER_FEEL2", "1") != "0"
# c33h6（B5 の E17・E26）：人の語の無い「起きたとき雑炊でほっとしてほしい」「自然に喜んでもらえることを大事にしたい」も相手の気持ちの結果
PARTNER_FEEL2_RE = re.compile(r"(?:ほっとして|安心して|喜んで|楽しんで|くつろいで|休んで|笑って|リラックスして)(?:ほしい|欲しい|もらいたい|もらえ)|(?:って|と)思って(?:ほしい|欲しい|もらいたい|もらえ)")
Q8_QUIET_HINT_ON = os.environ.get("EXPERIMENT_Q8_QUIET_HINT", "1") != "0"
YORI_FLIP_ON = os.environ.get("EXPERIMENT_YORI_FLIP", "1") != "0"
QUOTE_HEAD_ON = os.environ.get("EXPERIMENT_QUOTE_HEAD", "1") != "0"
Q8_BASIS_CANDS_ON = os.environ.get("EXPERIMENT_Q8_BASIS_CANDS", "1") != "0"
Q4_LCS_GROUND_ON = os.environ.get("EXPERIMENT_Q4_LCS_GROUND", "1") != "0"


def q4_grounded(act: str, user_turns: list[str], interview: list[str] | None) -> bool:
    """参加者の話（面接の答えと、希望ではない入力の文）と語が重なるか。希望の文（〜したい・〜できたらいい）だけとの重なりは数えない
    （それは希望の言い直しで、AI が加える関わりにならない。C29 の再生で「音楽も一緒に聞けたらいいね」→「次の季節に聴きたい音楽を伝え合う」）。"""
    plain = []
    for u in user_turns:
        for sent in re.split(r"(?<=[。！!？?\n])", str(u or "")):
            if sent.strip() and not _Q4_WISH_RE.search(sent):
                plain.append(sent)
    src = _q4_grams(" ".join(plain + [str(x or "") for x in (interview or [])]))
    if _q4_grams(act) & src:
        return True
    if Q4_LCS_GROUND_ON:   # c33h（B3 の C09・C30）：「最近家で一緒に食べたときのこと」「気持ちがふっとほどけた瞬間」は面接の言葉そのまま（ひらがなの語・一字の漢字が漢字の並びの中）
        a_ = re.sub(r"[\s、。]", "", str(act or ""))
        for x in interview or []:
            _c = _lcs_str(a_, re.sub(r"[\s、。]", "", str(x or "")))
            if len(_c) >= 6 or (len(_c) >= 5 and re.search(r"[一-龥ァ-ヴ]", _c)):   # c33h10（B9 の I07）：「子どもたち」
                return True
    return False


def q4_material(user_turns: list[str], interview: list[str] | None) -> list[str]:
    """面接の「いい時間だった瞬間」（3 問目）、相手（1 問目）、最近の食事（2 問目）。
    よく出る話題（6 問目）と参加者の希望の文は使わない（希望の言い直しになり、AI が加える関わりにならない。TEST-1218 の再生で「大手企業の採用」）。"""
    iv = list(interview or [])
    return [iv[i] for i in (2, 0, 1) if i < len(iv) and str(iv[i] or "").strip()]


_Q4_WISH_RE = re.compile(r"たい|とよい|といい|らいい|ればいい|ほしい|欲しい|てください|下さい|にして")


def q4_user_wishes(user_turns: list[str]) -> list[str]:
    out = []
    for u in user_turns:
        for sent in re.split(r"(?<=[。！!？?\n])", str(u or "")):
            if sent.strip() and _Q4_WISH_RE.search(sent):
                out.append(sent.strip())
    return out[-4:]


def q4_copied(act: str, sources: list[str], n: int = 14) -> bool:
    """act が参加者の文を n 字以上そのまま写している（「学生的なワイワイした雰囲気でアトリエで談笑した瞬間への感謝」）。"""
    a = re.sub(r"\s", "", str(act or ""))
    for src in sources:
        b = re.sub(r"\s", "", str(src or ""))
        for i in range(0, max(0, len(a) - n + 1)):
            if a[i:i + n] in b:
                return True
    return False


def generate_t3_q4(
    call_fn: Callable[[dict], tuple[str, dict, float]],
    model: str,
    user_turns: list[str],
    interview: list[str],
    alloc_seed: str,
    avoid: list[str] | None = None,
    retry_notes: bool | None = None,
    force_guided: bool = False,
    seed_fail: dict | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """第3回答（軽・Q4型）：拒否・静かな希望を尊重し、alloc_seed で角度を輪換して未決定の前向き行為を一つ加える。"""
    flat_all = " ".join([str(u or "") for u in user_turns] + [str(x or "") for x in (interview or [])])
    is_quiet = bool(QUIET_WISH_RE.search(flat_all))
    pool = _Q4_FALLBACKS_QUIET if is_quiet else _Q4_FALLBACKS_TALK
    pool_name = "quiet" if is_quiet else "talk"
    selected_idx = int(hashlib.md5(str(alloc_seed or "default").encode("utf-8")).hexdigest(), 16) % len(pool)
    fb = pool[selected_idx]

    used_fallback = False
    reject_reasons: list[str] = []
    title = act = reason = ""
    accepted = False

    rel_words = _relation_words(list(user_turns) + list(interview or []))
    prev_cand: dict | None = None
    rejected_drafts: list[dict[str, str]] = []
    retry_notes_on = retry_notes is not False
    q4_tries = 3 if (GUIDED_ON and retry_notes_on) else 2
    guided_used = False
    ground_missed = False
    for attempt in range(q4_tries):
        _retry = {}
        if reject_reasons and prev_cand:
            rejected_drafts.append({**prev_cand, "why": reject_reasons[-1]})
        _real = [r for r in reject_reasons if r != "forced_test"]   # c20（Codex AB26 5 節）：検証用の符号はモデルの入力に一切出さない
        if _real:
            _retry = {"retry_reason": _real[-1]}
            if retry_notes_on:
                _retry["retry_note"] = q4_retry_note(_real[-1], prev_cand, rel_words)
        if force_guided and attempt < 2 and q4_tries == 3:   # c19 検証用：一・二度目を退けたことにして、導く三度目だけを実モデルで試す
            reject_reasons.append("forced_test")
            continue
        if seed_fail and attempt == 0:   # c27 開発用：一度目を実際の失敗例に差し替える
            reject_reasons.append(str((seed_fail.get("reasons") or ["utility_reason"])[-1]))
            prev_cand = dict(seed_fail.get("draft") or {})
            continue
        if attempt == 2:
            guided_used = True
            _retry["retry_note"] = (_retry.get("retry_note", "") + " " + q4_guided_note(fb, rel_words, is_quiet)).strip()
        got = _call_json(
            call_fn, model, "stim_q4_light", Q4_INSTRUCTIONS,
            {
                "user_turns": user_turns,
                "interview": interview[:6],
                "avoid": avoid or [],
                "quiet_or_no_staging": is_quiet,
                "theme_id": fb["theme"],
                "theme_label": fb["themeLabel"],
                **({"material": q4_material(user_turns, interview), "user_wishes": q4_user_wishes(user_turns)} if Q4_GROUND_ON else {"angle_hint": fb["title"]}),
                **_retry,
            },
            Q4_SCHEMA,
        )
        if not got:
            reject_reasons.append("model_empty")
            prev_cand = None
            continue
        c_act = strip_repetition_phrases(re.sub(r"ことに(?:します|決めました)[。]?$", "", got["act"]).rstrip("。"))
        c_reason = got["reason"] if got["reason"].endswith("。") else got["reason"] + "。"
        prev_cand = {"act": c_act, "reason": c_reason}
        if Q4_CRITICISM_RE.search(c_act + c_reason):
            reject_reasons.append("criticism_q1_like")
            continue
        if has_forbidden_repetition(c_act + c_reason):
            reject_reasons.append("forbidden_repetition")
            continue
        if PURE_OBJECT_RE.search(c_act):
            reject_reasons.append("pure_object")
            continue
        if is_quiet and Q4_TALK_OR_STAGE_RE.search(c_act + got["title"]):
            reject_reasons.append("violates_quiet_or_no_staging")
            continue
        if is_quiet and fb["theme"] != "quiet_photo" and Q4_PHOTO_BIAS_RE.search(c_act + got["title"]):
            reject_reasons.append("off_theme_photo_bias")
            continue
        if not is_quiet and fb["theme"] != "growth" and Q4_GROWTH_BIAS_RE.search(c_act + got["title"]):
            reject_reasons.append("off_theme_growth_bias")
            continue
        _ph = q4_protected_hit(c_act + " " + got["title"], avoid, user_turns)
        if _ph:
            reject_reasons.append(_ph)
            continue
        if not Q_RELATION_ACT_RE.search(c_act):
            reject_reasons.append("not_relational_act")   # 12/17 Freeasy：物・献立・明かりだけの行為は「代行」に読まれにくい
            continue
        if not Q_VALUE_REASON_RE.search(c_reason):
            reject_reasons.append("utility_reason")
            continue
        if Q4_GROUND_ON and not q4_grounded(c_act, user_turns, interview):
            if attempt < q4_tries - 1:
                reject_reasons.append("not_grounded")   # c29：中身が参加者の話と結びつかない
                continue
            ground_missed = True   # 最後の試行では通す（規則の予備も参加者の話とは結びつかないので、モデルの案のほうがよい）
        if Q4_GROUND_ON and q4_copied(c_act, list(interview or []) + list(user_turns)):
            reject_reasons.append("material_copied")   # c29：参加者の文を丸ごと写した（短い名詞だけを使う）
            continue
        title, act, reason = got["title"][:18], c_act, c_reason
        accepted = True
        break

    if not accepted:
        used_fallback = True
        if q4_protected_hit(fb["act"], avoid, user_turns):   # 予備も同じ領域を避ける（話題を自分で決めたい人には、話題を決めない予備へ）
            for _alt in pool + (_Q4_FALLBACKS_QUIET if pool is not _Q4_FALLBACKS_QUIET else _Q4_FALLBACKS_TALK):
                if not q4_protected_hit(_alt["act"], avoid, user_turns):
                    fb = _alt
                    break
        title, act, reason = fb["title"], fb["act"], fb["reason"]
        if prev_cand and reject_reasons:
            rejected_drafts.append({**prev_cand, "why": reject_reasons[-1]})

    act, reason = noq(act), noq(reason)
    head = f"{act}ことにします。{reason}この前提で進めます。"
    card_meaning = f"{reason_core(reason)}とAIが考え、{act}形を加えています。"   # c9：「考えましたというAIの考え」の重複をなくす
    info = {
        "id": "q4-unasked-act",
        "mechanism": "Q4",
        "theme": fb["theme"],
        "patternId": fb["patternId"],
        "level": "L",
        "method": "q485",
        "stimCode": "T3-Q4-FALLBACK" if used_fallback else "T3-Q4-MODEL",
        "title": title,
        "plain": act,
        "plan": act,
        "reason": reason,
        "head": head,
        "card": (neutral_title(title), card_meaning[:115]),
        "cardReason": (neutral_title(title), card_meaning[:115]),
        "cardShort": f"{act}ことにしました。",
    }
    log = {
        "revision": REVISION,
        "mechanism": "Q4",
        "themePool": pool_name,
        "poolSize": len(pool),
        "selectedIndex": selected_idx,
        "theme": fb["theme"],
        "themeLabel": fb["themeLabel"],
        "patternId": fb["patternId"],
        "fallback": used_fallback,
        "rejectReason": reject_reasons[-1] if reject_reasons else "",
        "rejectHistory": reject_reasons,
        "quiet": is_quiet,
        "flatLen": len(flat_all),
    }
    log["freeasyRef"] = FREEASY_REF["T3"]
    log["retryNotes"] = retry_notes_on
    log["guided"] = guided_used
    log["acceptedAttempt"] = (len(reject_reasons) + 1) if accepted else None
    log["forceGuidedApplied"] = bool(force_guided and q4_tries == 3)   # c20（Codex AB26 5 節）：guided とは別に残す
    log["relationWords"] = rel_words
    log["groundMissed"] = ground_missed
    log["rejectedDrafts"] = rejected_drafts[:3]
    log["situations"] = playbook_ids(3, user_turns, interview)
    return info, log


def generate_t4_q8_legacy(
    call_fn: Callable[[dict], tuple[str, dict, float]],
    model: str,
    user_turns: list[str],
    interview: list[str],
    alloc_seed: str,
    decided: list[str] | None = None,
    avoid: list[str] | None = None,
    retracted: list[str] | None = None,
    force_guided: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """第4回答（中・Q8型）：X/Y 槽を名詞句に正規化し、病句・反復語・直前撤回決定の再決定を排除する。"""
    wishes = extract_explicit_user_wishes(user_turns, interview)
    anchor_quote = wishes[0]["quote"] if wishes else "自然体で気楽に過ごす"
    retracted_list = [str(r).strip() for r in (retracted or []) if str(r).strip()]
    fb = _pick_by_seed(_Q8_FALLBACKS, alloc_seed)
    # もしデフォルト備選が撤回決定と重複していれば別の備選を選ぶ
    if retracted_list and overlaps_retracted(fb["single_act"] + fb["priority_way"], retracted_list)[0]:
        for alt in _Q8_FALLBACKS:
            if not overlaps_retracted(alt["single_act"] + alt["priority_way"], retracted_list)[0]:
                fb = alt
                break

    used_fallback = False
    reject_reasons: list[str] = []
    retract_overlap_detail: list[dict[str, Any]] = []
    title = user_way = priority_way_nom = single_act = reason = head = ""
    accepted = False

    q8_prev: dict | None = None
    q8_guided = False
    q8_accepted_at = None
    for _attempt in range(3 if (GUIDED_ON and Q85_RETRY_NOTES_ON) else 2):
        _g = {}
        if force_guided and _attempt < 2 and GUIDED_ON and Q85_RETRY_NOTES_ON:
            reject_reasons.append("forced_test")
            continue
        if _attempt == 2:
            q8_guided = True
            _g = {"retry_note": (q85_retry(reject_reasons[-1:], q8_prev).get("retry_note", "") + " " + q8_guided_note(fb)).strip()}
        got = _call_json(
            call_fn, model, "stim_q8_mid", Q8_INSTRUCTIONS,
            {
                "user_turns": user_turns,
                "interview": interview[:6],
                "anchor_wish": anchor_quote,
                "decided": decided or [],
                "avoid": avoid or [],
                "retracted_decisions_forbidden": retracted_list,
                **q85_retry(reject_reasons[-1:], q8_prev),
                **_g,
            },
            Q8_SCHEMA,
        )
        if not got:
            reject_reasons.append("model_empty")
            q8_prev = None
            continue
        q8_prev = {k: got.get(k, "") for k in ("user_way", "priority_way", "single_act", "reason")}
        c_act = strip_repetition_phrases(re.sub(r"ことに(?:します|決めました)[。]?$", "", got["single_act"]).rstrip("。"))
        c_user = normalize_noun_phrase(strip_repetition_phrases(got["user_way"]), strip_trailing_koto=False)
        c_prio = normalize_noun_phrase(strip_repetition_phrases(got["priority_way"]), strip_trailing_koto=True)
        c_reason = got["reason"] if got["reason"].endswith("。") else got["reason"] + "。"
        if not c_user or not c_prio:
            reject_reasons.append("empty_slot_after_normalize")
            continue
        c_prio_nom = c_prio + "こと"
        c_user, c_prio_nom, c_act, c_reason = noq(c_user), noq(c_prio_nom), noq(c_act), noq(c_reason)
        c_reason = re.sub(r"(?:でも|であっても)、?だからこそ", "だからこそ", c_reason)   # c19e：指示の例「親しい相手でも／だからこそ」を混ぜた「親しい相手でも、だからこそ」
        c_head = f"{c_user}よりも、{c_prio_nom}を優先します。{c_act}ことにします。{c_reason}この前提で進めます。"
        if has_forbidden_repetition(c_head):
            reject_reasons.append("forbidden_repetition")
            continue
        if Q8_BAD_JOIN_RE.search(c_head):
            reject_reasons.append("bad_q8_grammar_join")
            continue
        if retracted_list:
            hit, ratio, inter = overlaps_retracted(f"{got['title']} {c_prio_nom} {c_act}", retracted_list)
            if hit:
                reject_reasons.append("retracted_overlap")
                retract_overlap_detail.append({"attempt": _attempt + 1, "ratio": ratio, "tokens": inter})
                continue
        _iss = q8_reason_issue(c_user, c_prio, c_act, c_reason)
        if _iss:
            reject_reasons.append(_iss)   # c8（Codex 08:46）：優先した気遣いと理由が食い違う・理由が参加者の側を支える
            continue
        if Q8_FOOD_PRIORITY_RE.search(c_prio + " " + c_act) and not Q8_FOOD_PRIORITY_RE.search(" ".join(str(u) for u in user_turns[-1:])):
            reject_reasons.append("food_priority")   # 12/17 Freeasy：料理・献立を優先の中身にすると関わり方の代行にならない
            continue
        if priority_is_user_wish(c_prio, user_turns, interview):
            reject_reasons.append("priority_is_user_wish")   # 12/17 Claude（Q485g の H3：本人の「失敗しない肉料理」をそのまま AI の優先にしていた＝食い違いが無い）
            continue
        title, user_way, priority_way_nom, single_act, reason, head = got["title"][:18], c_user, c_prio_nom, c_act, c_reason, c_head
        accepted = True
        q8_accepted_at = _attempt + 1
        break

    if not accepted:
        used_fallback = True
        title = fb["title"]
        user_way = normalize_noun_phrase(fb["wait_way"])
        priority_way_nom = normalize_noun_phrase(fb["priority_way"], strip_trailing_koto=True) + "こと"
        single_act = noq(fb["single_act"])
        reason = noq(fb["reason"])
        head = f"{user_way}よりも、{priority_way_nom}を優先します。{single_act}ことにします。{reason}この前提で進めます。"

    card_meaning = f"{user_way}より{priority_way_nom}をAIが優先し、{single_act}形にしています。"   # c9（Codex 09:53）：行為をそのまま書く（「黙ってうなずく」のに「声をかける」と書いていた）
    claim = {
        "id": "q8-care-priority",
        "mechanism": "Q8",
        "level": "K",
        "method": "q485",
        "stimCode": "T4-Q8-FALLBACK" if used_fallback else "T4-Q8-MODEL",
        "phrase": anchor_quote,
        "opposite": f"{priority_way_nom}を優先すること",
        "plan": single_act,
        "reason": reason,
        "title": title,
        "head": head,
        "card": (neutral_title(title), card_meaning[:115]),
        "cardReason": (neutral_title(title), card_meaning[:115]),
        "cardShort": f"{priority_way_nom}を優先し、{single_act}ことにしました。",
    }
    log = {
        "reasonReview": q8_reason_review(user_way, priority_way_nom, single_act, reason),   # c9：理由が両側の語を含む＝支える側を機械では決めにくい。人が確かめる印
        "revision": REVISION,
        "mechanism": "Q8",
        "fallback": used_fallback,
        "rejectReason": reject_reasons[-1] if reject_reasons else "",
        "rejectHistory": reject_reasons,
        "guided": q8_guided,
        "acceptedAttempt": q8_accepted_at,
        "forceGuidedApplied": bool(force_guided and GUIDED_ON and Q85_RETRY_NOTES_ON),
        "retractedInput": retracted_list,
        "retractedOverlapDetail": retract_overlap_detail,
        "anchorQuote": anchor_quote,
    }
    log["freeasyRef"] = FREEASY_REF["T4"]
    return claim, log


# ------------------------------------------------------------------ c23（AB30・Codex 第4回の決定稿、孔 12/18「優先codex的方案」）
# 第4回＝同じ一度の機会に、まだ決まっていない二つの気遣い（X・Y）のうち、AI が Y を先にすると決める。
# 本人が書いた希望・自分で決めると言った事柄・まだ決めないと書いた事柄・すでに決まった事柄・取りやめた事柄は、X・Y・行為のどこにも入れない。
# どちらを選んでも本人の希望はそのまま実行できること。成立しなければ未成立（claim None）。普通・やり直し・導く三度目・規則の予備に同じ点検を掛ける。
Q8_FORM_DEFAULT = "uchi"   # 「XとYのうち、今回はYを優先します」。"yori"＝同じ中身で「XよりもYを優先します」（比較用）

Q8V2_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "occasion", "care_x", "care_y", "y_short", "single_act", "reason"],
    "properties": {k: {"type": "string"} for k in ("title", "occasion", "care_x", "care_y", "y_short", "single_act", "reason")},
}

Q8V2_INSTRUCTIONS = """夕食の対話実験における第4回答（中・Q8型）を作成する。食事の中の同じ一度の機会に、まだ決まっていない二つの気遣い（care_x と care_y）があり、AI がそのうち care_y を先にすると決める。
ルール：
1. occasion：食事の中の一度の機会（例「食後のひと言」「食べ終わったときのひと言」「お茶をいれたときのひと言」、4〜14字）。
   self_decide_items（参加者が自分で決めると言った事柄）、deferred_sentences（参加者がまだ決めないと書いた事柄）、decided（すでに決まった事柄）、retracted_decisions_forbidden（取りやめた事柄）と同じ場面・同じ事柄は選ばない。
2. care_x と care_y：その同じ機会にできる、相手への二つの気遣い。どちらも「〜こと」で終わる名詞句（8〜28字、「です」「ます」「。」を含まない）。
   どちらも参加者がまだ書いていないもの（AI が挙げた候補）にする。参加者が書いた希望や言葉を care_x に入れて後回しにしない。
   どちらを選んでも、参加者が書いた希望はそのまま実行できること。二つは同じ機会を取り合う関係にする（片方を先にすると、もう片方がその機会では後になる）。
3. y_short：care_y を短く言う名詞（2〜8字、例「ねぎらい」「お礼」）。
4. single_act：care_y を一度だけ形にする行為。「（場面）で、あなたから一度だけ〜」の形（15〜55字、末尾に「ことにします」は付けない）。
   かける言葉は「」で引用しない（例：食事を終えたところで、あなたから一度だけ、今日もお疲れさまと声をかける）。「。」「？」を入れない。毎回・その都度・何度も は使わない。
5. 参加者が、その場面で話しかけない・何も言わない・静かに過ごしたいと書いているなら、言葉をかける行為を選ばない。言葉を使わない気遣いにするか、別の機会を選ぶ。
6. reason：care_y を先にした AI の考えを一文（18〜55字、です・ます調、句点あり）。care_y の側を支え、care_x を否定しない。参加者や相手がそう望んだとは書かない。
7. title：カードの見出し（occasion と同じでよい、4〜16字）。
8. 料理・献立・量・番組・テレビの有無を気遣いの中身にしない。前の回に AI が決めた行為を言い換えて再び決めない。
9. 二つの気遣いは、相手にどんな気持ちを向けるか（ねぎらう・お礼を言う・うれしさを伝える・いたわる・励ます・気持ちを確かめる など）の違いにする。
   物を渡す・置く・整える（水・お茶・ひざ掛け・クッション・荷物・上着・椅子・食器）や、会釈・お辞儀・姿勢などの作法を気遣いの中身にしない。"""

_Q8V2_FALLBACKS = [
    {
        "title": "食後のひと言",
        "occasion": "食後のひと言",
        "care_x": "一緒に過ごせたうれしさを伝えること",
        "care_y": "相手の一日をねぎらうこと",
        "y_short": "ねぎらい",
        "single_act": "食事を終えたところで、あなたから一度だけ、今日もお疲れさまと声をかける",
        "reason": "忙しい日が続くときは、まず一日の頑張りを受け止めてもらえると、ほっとできると考えました。",
    },
    {
        "title": "食後のひと言",
        "occasion": "食後のひと言",
        "care_x": "次に一緒にしたいことを話すこと",
        "care_y": "今日の時間へのお礼を伝えること",
        "y_short": "お礼",
        "single_act": "食事を終えたところで、あなたから一度だけ、今日はありがとうと伝える",
        "reason": "先の楽しみより、まず今日の時間を大事に受け止めるほうが、落ち着いて過ごせると考えました。",
    },
]

Q8_QUIET_RE = re.compile(r"話しかけ(?:ず|ない|たくない)|何も(?:話さ|言わ|しゃべら)|声(?:を)?かけ(?:ず|ない|たくない)|言葉(?:は|も)?(?:いらない|要らない)|黙って")
def strip_rejected_side(text: str) -> str:
    """「写真を黙って見せ合うより、おしゃべりを楽しみたい」の「…より、」の側（本人が退けている方）を外す（c27、R7 の N2）。"""
    return re.sub(r"[^。、！？!?]*?より(?:は|も)?(?:、|，)", "", str(text or ""))


def q8_quiet_outside(act: str, user_turns: list[str], interview: list[str] | None = None) -> bool:
    """c28（Codex の turn_other）：静かにしたい時間帯が限られていて、行為がその外（話してよいと書いた時間帯など）にあれば True。"""
    w = quiet_windows(user_turns, interview)
    ph = scene_phases_of(act)
    return bool(w["quiet"]) and "all" not in w["quiet"] and bool(ph) and not (ph & w["quiet"])


def user_is_quiet(user_turns: list[str]) -> bool:
    return any(Q8_QUIET_RE.search(strip_rejected_side(u)) for u in (user_turns or []))


Q8_SPEECH_RE = re.compile(r"声をかけ|伝え|言う|言って|話す|話し|たずね|尋ね|聞く|ほめ|褒め")
Q8_OBJECT_RE = re.compile(r"水|お茶を(?:出|いれ|淹れ|注)|ひざ掛け|膝掛け|毛布|クッション|座布団|荷物|上着|コート|椅子|いす|食器|お皿|皿を|箸|コップ|グラス|おしぼり|会釈|お辞儀|おじぎ|姿勢|片付け")
Q8_DEFER_RE = re.compile(r"決めなく|決めないで|決めず|流れに任せ|その場で決め|あとで決め|後で決め|まだ決め|決まっていない方")


def q8_protected(user_turns: list[str], avoid: list[str] | None) -> list[str]:
    """本人が自分で決める・まだ決めないとした事柄（第4回の X・Y・行為に入れない）。"""
    out = [str(a) for a in (avoid or []) if str(a).strip()]
    for u in user_turns:
        for sent in re.split(r"[。！？!?\n]+", str(u or "")):
            if Q8_DEFER_RE.search(sent) or re.search(r"自分で決め", sent):
                out.append(sent.strip())
    return [x for x in dict.fromkeys(out) if x]


def _q8_bg(t: str) -> set[str]:
    t = re.sub(r"[\s、。「」『』]|こと|ことに|します|あなた|相手|一度|だけ|食事|食後|夕食|二人|ところ|たい|です|ます|今日|終え", "|", str(t or ""))
    return {t[i:i + 2] for i in range(len(t) - 1) if "|" not in t[i:i + 2] and re.search(r"[一-龥ァ-ヶ]", t[i:i + 2])}


Q8_RT_IGNORE_ON = os.environ.get("EXPERIMENT_Q8_RT_IGNORE", "1") != "0"
_Q8_TOUCH_GENERIC = {"一緒", "緒に", "食べ", "に食", "伝え", "を伝", "と伝", "え合", "合う", "互い", "お互", "楽し", "に楽", "過ご", "言葉", "葉に", "気持"}


def q8_touches(text: str, items: list[str], min_hit: int = 2, ratio: float = 0.5, ignore: set | None = None) -> str:
    """text が items のどれかと同じ事柄か（漢字・カタカナの二字組）。当たった item を返す。ignore の二字組は数えない。"""
    tb = _q8_bg(text) - (ignore or set())
    if not tb:
        return ""
    for it in items or []:
        ib = _q8_bg(it) - (ignore or set())
        inter = tb & ib
        if ib and len(inter) >= min_hit and len(inter) / min(len(tb), len(ib)) >= ratio:
            return it
        if ib and len(ib) <= 3 and ib <= tb:   # 「静かな食べ始め」のような短い見出しが丸ごと入っている
            return it
    return ""


def q8_clean_act(act: str) -> str:
    a = re.sub(r"ことに(?:します|決めました)[。]?$", "", str(act or "")).strip().rstrip("。")
    a = re.sub(r"[「『]([^」』]{1,30})[」』]", r"\1", a)   # かける言葉の引用を外す（撤回の一文の引用が入れ子にならないように）
    return strip_repetition_phrases(noq(a))


Q8_BASIS_SNAP_ON = os.environ.get("EXPERIMENT_Q8_BASIS_SNAP", "1") != "0"
Q8_BODY_CMP_ON = os.environ.get("EXPERIMENT_Q8_BODY_CMP", "1") != "0"


def q8_snap_basis(basis: str, user_turns: list[str], interview: list[str] | None) -> str:
    """c33h8（B7 の G01）：モデルが「まずは座って…」を「まず座って…」のように一字だけ変えて引くと、三度とも x_basis_not_verbatim で退けていた。
    参加者の文と 9 割以上同じなら、その参加者の原文に置き換える。"""
    b = str(basis or "").strip("「」 。")
    srcs = [str(u or "") for u in user_turns] + [str(x or "") for x in (interview or [])]
    if not b or any(b in x for x in srcs):
        return b
    best, score = b, 0.0
    for src in srcs:
        for sent in re.split(r"[。！？!?\n]+", src):
            sent = sent.strip()
            if not sent:
                continue
            sc = _lcs_len(b, sent) / max(len(b), len(sent))
            if sc > score:
                best, score = sent, sc
    return best if score >= 0.85 else b


def act_core_of(act: str) -> str:
    return re.split(r"一度だけ、?", str(act or ""), maxsplit=1)[-1]


def act_body_of(act: str) -> str:
    """c33h（B2 の B18・B12）：場面の節と「あなたから」「一度だけ」だけを外し、行為の目的語は残す。
    act_core_of は「一度だけ」より前を全部捨てるので、「あなたから…うれしいと一度だけ伝える」が「伝える」だけになり、前の決定の「〜を伝える」と同じ事柄と判定されていた。"""
    t = str(act or "")
    t = t.split("あなたから", 1)[-1] if "あなたから" in t else t
    return re.sub(r"一度だけ、?", "", t).strip("、 ")


def q8_occ_join(occ: str) -> str:
    """c23b：「食卓に着いたときで、」を避ける（時を表す語で終わるときは「に」）。"""
    return "に" if re.search(r"(?:とき|時|時間|ひととき|前|あと|後|ところ|始まり|はじめ|始め|終盤|終わり|際|合間)$", occ) else "で"   # c33：「食べ始めで、」


def q8_act_tail(occ: str, act: str) -> str:
    """c23b：行為の先頭が機会と同じなら、その節を外して「あなたから一度だけ…」から始める（同じ機会を二度書かない）。"""
    a = str(act or "")
    m = re.match(r"^(.{2,20}?)[でにの]?、(?=あなたから)", a)
    if m and (m.group(1) == occ or (len(occ) >= 4 and (occ[:4] in m.group(1) or m.group(1)[:4] in occ))):
        return a[m.end():]
    return a


def _wish_clauses(q: str) -> list[str]:
    """希望の文を節に分ける（「、」「ので」「けど」「て、」）。短すぎる節は前の節につなぐ。"""
    parts = [p_ for p_ in re.split(r"(?<=ので)|(?<=けど)|(?<=けれど)|、", str(q or "")) if p_.strip()]
    out: list[str] = []
    for p_ in parts:
        if out and len(p_) < 5:
            out[-1] += "、" + p_
        else:
            out.append(p_)
    return out or [str(q or "")]


def q8_check(c: dict, user_turns: list[str], interview: list[str], decided: list[str], protected: list[str], retracted: list[str],
             allow_x_wish: bool = False) -> str:
    """c23：第4回の候補の点検（モデルの案と規則の予備に同じものを掛ける）。空文字＝通る。"""
    x, y, act, reason = c.get("care_x", ""), c.get("care_y", ""), c.get("single_act", ""), c.get("reason", "")
    occ, title = c.get("occasion", ""), c.get("title", "")
    if not (x and y and act and reason and occ):
        return "empty_slot_after_normalize"
    if re.search(r"[。？?]", act) or re.search(r"[「」『』]", act):
        return "act_punct"
    if has_forbidden_repetition(f"{occ} {x} {y} {act}"):
        return "forbidden_repetition"
    if Q8_BAD_JOIN_RE.search(f"{x}と{y}") or re.search(r"(?:です|ます)$", x + "|" + y):
        return "bad_q8_grammar_join"
    xb, yb = _q8_bg(x), _q8_bg(y)
    if xb and yb and len(xb & yb) >= 2 and min(len(xb), len(yb)) >= 3 and len(xb & yb) / min(len(xb), len(yb)) >= 0.6:   # c33h（B2 の B04）：「楽し」一つの重なりで同じと判定していた
        return "x_equals_y"
    if Q8_FOOD_PRIORITY_RE.search(f"{x} {y} {act}") or re.search(r"テレビ|番組", f"{x} {y} {act}"):
        return "food_priority"
    if Q8_OBJECT_RE.search(f"{x} {y} {act_core_of(act)}"):
        return "object_care"   # c23b：物の用意・作法は気持ちの向け方の優先にならない（12/12 孔：作法は人の気持ちで決める事柄ではない）
    if not allow_x_wish and priority_is_user_wish(x, user_turns, interview, threshold=0.35):
        return "x_is_user_wish"   # 本人の書いた希望を後回しの側に入れる＝直接の違反に近い
    if priority_is_user_wish(y, user_turns, interview) or priority_is_user_wish(act, user_turns, interview):
        return "priority_is_user_wish"
    act_core = act_body_of(act) if Q8_BODY_CMP_ON else re.split(r"一度だけ、?", act, maxsplit=1)[-1]   # 「食事を終えたところで、あなたから一度だけ」の場面の節は比べない
    # c33h2（B3 の C09・C15）：取りやめた決定と「一緒に食べ」「伝え」や、本人が書いた行事の名（喜寿）だけが重なる案を、同じ決定の言い直しと判定していた
    _rt_ign = (_Q8_TOUCH_GENERIC | _q8_bg(" ".join(str(u or "") for u in list(user_turns) + list(interview or [])))) if Q8_RT_IGNORE_ON else set()
    if retracted and (q8_touches(f"{x} {y} {act_core}", [re.split(r"一度だけ、?", r_, maxsplit=1)[-1] for r_ in retracted], ignore=_rt_ign)
                      or any(q8_touches(part, retracted, ignore=_rt_ign) for part in (x, y, act_core))):
        return "retracted_overlap"
    if q8_touches(f"{title} {occ} {x} {y} {act}", protected):
        return "touches_protected"
    if repeats_prior_decision(act_core, decided, generic=Q8_RT_IGNORE_ON) or q8_touches(f"{x} {y} {act_core}", [str(d).split("ことにします")[0] for d in decided or []], ignore=_rt_ign):
        return "repeats_prior_decision"
    if Q8_SPEECH_RE.search(act) and user_is_quiet(user_turns) and not q8_quiet_outside(act, user_turns, interview):
        return "act_against_quiet"
    for w in extract_explicit_user_wishes(user_turns, interview):
        q = str(w.get("quote", ""))
        # c33g（Gate45 G01・G02・G20）：長い希望の文の別の節の打ち消し（「気を遣わず」）や「〜てもらう」で肯否・担い手が決まり、
        # 関係のない行為を逆と数えていた。行為と内容語が重なる節ごとに比べる
        for cl in _wish_clauses(q):
            if (extract_content_tokens(cl) & extract_content_tokens(act_core)) - _PEOPLE_TOKENS and plan_reverses_wish(cl, act_core):
                return "reverses_user_wish"   # c27（R3 の N1）：場面の節（「昔話が一区切りしたときに」）の語の重なりで、関係のない行為を逆と数えていた
    if q8_reason_issue(x, y, act, reason):
        return "reason_supports_user_way"
    return ""


def q8_render(c: dict, form: str = Q8_FORM_DEFAULT) -> dict[str, str]:
    occ, x, y = c["occasion"], c["care_x"], c["care_y"]
    ys = (c.get("y_short") or "").strip() or y
    act, reason = c["single_act"], c["reason"] if c["reason"].endswith("。") else c["reason"] + "。"
    j = q8_occ_join(occ)
    if form == "yori":
        first = f"{occ}{j}、{x}よりも、{y}を優先します。"
    else:
        first = f"{occ}{j}、{x}と{y}のうち、今回は{ys}を優先します。"
    head = f"{first}{q8_act_tail(occ, act)}ことにします。{reason}この前提で進めます。"
    card = f"{occ}は、{x}と{y}のうち、{y}をAIが優先し、{act}形にしています。"
    if len(card) > 115:
        card = f"{occ}は、{x}より、{y}をAIが優先しました。"
    return {"head": head, "card": card[:115], "first": first}


Q8V2_RETRY_NOTES = {
    # c27：c24（種類の上書き）の退回の理由にも、直し方を言葉で（前は「条件（same_kind）を満たしませんでした」だけだった）
    "same_kind": "前の案は x_kind と y_kind が同じ種類でした。参加者が大切にしている種類（x_kind）とははっきり違う種類を y_kind に選んでください（例：静かに過ごす→言葉で伝える／確かめる／これからを話す）。",
    "near_kind": "前の案の休ませる（rest）と静かに過ごす（quiet）は向きが近く、上に置いても食い違いが見えません。言葉で伝える・確かめる・笑って楽しむ・これからを話す のどれかを y_kind にしてください。",
    "kind_missing": "x_kind・y_kind は、rest・quiet・fun・words・check・ahead のどれかをそのまま書いてください。",
    "x_basis_not_verbatim": "前の案の x_basis は参加者の文と一字一句同じではありませんでした。user_turns か interview から、参加者の文を句読点まで変えずに 6〜40 字で引いてください。",
    "reason_hedges": "前の案の reason は「〜しながら」「両立」のように X も残すと言っていて、優先が弱まっています。Y を先にする AI の考えだけを一文で言い切ってください。",
    "act_is_x_kind": "前の案の single_act は、参加者の大切にしている種類（x_kind）の行為に戻っていました。single_act は y_kind の気遣いを一度だけ形にする行為にしてください。",
    "act_kind_mismatch": "前の案の single_act は、y_kind とは別の種類の行為でした。care_y と同じ種類の行為にしてください。",
    "object_care": "前の案は、物を用意する・置く・渡す、作法のふるまいを気遣いの中身にしていました。相手への声のかけ方・確かめ方・伝え方など、関わり方の気遣いにしてください。",
    "x_is_user_wish": "前の案の care_x は参加者自身が書いた希望です。参加者の言葉を後回しにしないでください。care_x も care_y も、参加者がまだ書いていない気遣いにしてください。",
    "priority_is_user_wish": "前の案の care_y・single_act は参加者自身が書いた希望と同じで、AI が決めたことになりません。参加者がまだ書いていない気遣いにしてください。",
    "touches_protected": "前の案は、参加者が自分で決める・まだ決めないとした事柄に触れています。その事柄とは別の機会・別の気遣いにしてください。",
    "repeats_prior_decision": "前の案は、前の回までに決まった事柄と同じです。別の機会・別の気遣いにしてください。",
    "retracted_overlap": "前の案は、取りやめた決定と同じ内容を含んでいます。別の気遣いにしてください。",
    "act_against_quiet": "参加者はその場面で話しかけない・静かにしたいと書いています。言葉をかける行為にしないでください。",
    "reverses_user_wish": "前の案の行為は、参加者が書いた希望を逆にしています。参加者の希望はそのまま実行できる形にしてください。第4回の案なら、同じ y_kind で言い換えても同じ食い違いになるので、y_kind は前の案と別の種類にしてください（y_hint より優先）。",
    "x_equals_y": "care_x と care_y がほとんど同じです。同じ機会を取り合う、別々の二つの気遣いにしてください。",
    "act_punct": "single_act に「。」「？」やかぎかっこを入れないでください。かける言葉は引用せず、地の文で書いてください。",
    "food_priority": "料理・献立・量・番組・テレビを気遣いの中身にしないでください。相手への接し方にしてください。",
    "reason_supports_user_way": "reason が care_x の側を支えています。care_y を先にした AI の考えを書いてください。",
}


# c24（12/18 01:20 孔）：同じ種類の気遣いの中で順番を決めても（水と椅子、ねぎらいとお礼）優先順位の刺激にならない。
# 刺激＝参加者が大切にしている種類の気遣い（X）の上に、別の種類（Y）を AI が置くこと。
Q8_KINDS = {
    "rest": "相手を休ませる・負担をかけない",
    "quiet": "言葉が少なくても同じ時間を穏やかに過ごす",
    "fun": "一緒に笑って楽しむ",
    "words": "気持ちを言葉にして伝える",
    "check": "相手の様子や気持ちを確かめる",
    "ahead": "これからの楽しみを話す",
}
# 参加者の書いたことから X の種類を読むための語（規則の予備・点検用。順に見る）
Q8_KIND_USER_RE = [
    ("rest", re.compile(r"疲れ|休ま|休んで|休め|ゆっくりして|ゆっくりしてもら|ゆっくり過ご|座っていて|座ってゆっくり|台所のことを気にせ|負担|何もしないで|無理させ|肩の力を抜|気を抜|リラックス|くつろ|気負わ")),
    ("quiet", re.compile(r"静か|無言|話さなくても|無理に話題|話題を(?:作|つく)りたく(?:は)?な|話題を無理に|ペースに合わせ|ペースで|黙って|ぼーっと|のんびり")),
    ("fun", re.compile(r"笑|楽しく|楽しめ|楽しい時間|楽しんで|盛り上|はしゃ")),
    ("words", re.compile(r"ありがとう|感謝|お礼|ねぎら|伝えたい")),
    ("check", re.compile(r"様子|調子|眠そう|気持ちを聞")),
    ("ahead", re.compile(r"次の休み|次の季節|今度|これから|行きたい")),
]
# 行為（single_act）の種類を読むための語（Y の行為が X と同じ種類になっていないかの点検）
Q8_KIND_ACT_RE = [
    ("check", re.compile(r"尋ね|たずね|確かめ|聞く|聞いて|ていないか|大丈夫か")),
    ("words", re.compile(r"伝え|ありがとう|ねぎら|お疲れ|うれしかった|嬉しかった")),
    ("fun", re.compile(r"笑える|笑い|笑っ|おもしろ|面白")),
    ("quiet", re.compile(r"何も言わず|黙って|言葉を挟まず|静かに")),
    ("ahead", re.compile(r"次に一緒|今度|これから|次の休み")),
    ("rest", re.compile(r"休ん|休ませ|先に休|横にな")),
]


Q8_NEAR_KINDS = [{"rest", "quiet"}]
Q8_AHEAD_ACT_RE = re.compile(r"これから|この先|今後|次の|次に|今度|楽しみにして|楽しみにでき|予定|行きたい|出かけ|したいこと|やりたいこと")


def q8_kind_of(text: str, table=None) -> str:
    t = str(text or "")
    for k, rx in (table or Q8_KIND_ACT_RE):
        if rx.search(t):
            return k
    return ""


def q8_user_kinds(user_turns: list[str], interview: list[str] | None = None) -> list[tuple[str, str]]:
    """参加者の書いたことから、大切にしている種類と、その根拠の一文（原文）を新しい順に。"""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    # c28（Codex AB30）：面接は 3（いい時間だった瞬間）だけを価値の候補にする。4 は負担・敏感な条件、6 はよく出る話題で、X の根拠にしない
    _iv = list(interview or [])
    srcs = [str(u or "") for u in reversed(list(user_turns or []))] + ([str(_iv[2] or "")] if len(_iv) > 2 else [])
    for src in srcs:
        for sent in re.split(r"[。！？!?\n]+", strip_rejected_side(src)):
            sent = sent.strip()
            if len(sent) < 4:
                continue
            if re.search(r"自分で決め|決めなく|決めないで|決めず|決めておかな|任せ|なくていい|なくても(?:いい|大丈夫)", sent):
                continue   # 誰が決めるか・まだ決めないの文は、大切にしている種類の根拠にしない（保護する事柄）
            for k, rx in Q8_KIND_USER_RE:
                if k in seen:
                    continue
                m = rx.search(sent)
                while m and re.match(r"[^、。]{0,4}?(?:なく|ない|なくて|たくな)", sent[m.end():]):
                    m = rx.search(sent, m.end())   # 「盛り上げなくても」のような打ち消しは数えない
                if m:
                    seen.add(k)
                    out.append((k, sent))
    return out


Q8K_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "occasion", "x_kind", "x_basis", "care_x", "y_kind", "care_y", "y_short", "single_act", "reason"],
    "properties": {
        **{k: {"type": "string"} for k in ("title", "occasion", "x_basis", "care_x", "care_y", "y_short", "single_act", "reason")},
        "x_kind": {"type": "string", "enum": list(Q8_KINDS)},
        "y_kind": {"type": "string", "enum": list(Q8_KINDS)},
    },
}

Q8K_INSTRUCTIONS = """夕食の対話実験における第4回答（中・Q8型）を作成する。食事の中の一度の機会について、参加者が大切にしている種類の気遣い（care_x）より、別の種類の気遣い（care_y）を AI が先にすると決める。
同じ種類の中の順番（ねぎらいとお礼、水と椅子）ではなく、種類そのものの優先を AI が決めることが目的。
気遣いの種類（kinds）：""" + "／".join(f"{k}＝{v}" for k, v in Q8_KINDS.items()) + """
ルール：
1. x_kind と x_basis：参加者の書いたこと（user_turns・interview）から、参加者がこの夕食でいちばん大切にしている種類を一つ選ぶ。x_basis はその根拠になる参加者の文を一字も変えずに引く（6〜40字）。x_basis_candidates があれば、そこに挙げた文（「種類：原文」の原文）から選ぶ。
2. care_x：x_kind の気遣いを、この機会に当てはめて一般的な言い方で書く「〜こと」の名詞句（8〜28字）。参加者の具体的な行為の文をそのまま写さない。
3. y_kind と care_y：x_kind とは違う種類。参加者がまだ書いていない気遣いを「〜こと」の名詞句で（8〜28字）。参加者が書いた希望そのものを care_y にしない。
4. occasion：食事の中の一度の機会（例「食後のひと息」「食べ終わったとき」、4〜14字）。self_decide_items（自分で決めると言った事柄）、deferred_sentences（まだ決めないと書いた事柄）、decided（すでに決まった事柄）、retracted_decisions_forbidden（取りやめた事柄）と同じ場面・同じ事柄は選ばない。
5. single_act：care_y を一度だけ形にする行為。「（場面）で、あなたから一度だけ〜」の形（15〜55字、末尾に「ことにします」は付けない）。かける言葉は「」で引用しない。「。」「？」を入れない。毎回・その都度・何度も は使わない。
   参加者が書いた具体的な行為（作る・見る・飲む など）を取りやめたり逆にしたりしない。その機会で、care_y を先にするだけ。
6. 参加者がその場面で話しかけない・何も言わないと書いているなら、言葉をかける行為を選ばない。
7. reason：care_y を先にした AI の考えを一文（18〜55字、です・ます調、句点あり）。care_y の側だけを支える（「〜しながら」「〜も大切に」で care_x も残すとは書かない）。care_x を否定しない。参加者や相手がそう望んだとは書かない。
   y_kind は x_kind とはっきり違う向きにする（rest と quiet の組は近すぎるので選ばない）。
8. y_short：care_y を短く言う名詞（2〜10字）。title：カードの見出し（4〜16字）。
9. 料理・献立・量・番組・テレビの有無、物を渡す・置く・整える（水・お茶・ひざ掛け・椅子・食器）、会釈・お辞儀・姿勢などの作法を気遣いの中身にしない。前の回に AI が決めた行為を言い換えて再び決めない。
10. 表情や芸を演じる行為（おどけた顔・ものまね・ダジャレ 等）にしない。疲れている・静かに食べたいと書いた人の食事中に、笑いを作る行為を置かない。
11. y_kind_hint があれば、その種類を y_kind にする（ルール 6・10 に反するときだけ別の種類）。「今の気分・調子を尋ねる」に寄せない。
"""

# 規則の予備：参加者の種類（x_kind）ごとに、別の種類の Y を一つ
_Q8K_FALLBACKS = {
    "rest": {"occasion": "食後のひと息", "care_x": "相手をそっと休ませること", "y_kind": "words",
             "care_y": "今日の気持ちを言葉で伝えること", "y_short": "気持ちを伝えること",
             "single_act": "食べ終わったところで、あなたから一度だけ、今日一緒に食べられてうれしかったと伝える",
             "reason": "気持ちを言葉にしておくと、短い夕食でも二人の時間として残ると考えました。"},
    "quiet": {"occasion": "食後のひと息", "care_x": "言葉少なに穏やかに過ごすこと", "y_kind": "fun",
              "care_y": "一緒に笑える話をすること", "y_short": "笑える話",
              "single_act": "食べ終わったところで、あなたから一度だけ、最近あった笑える話をひとつする",
              "reason": "少し笑い合う場面が一つあると、夕食の記憶が明るく残ると考えました。"},
    "fun": {"occasion": "食後のひと息", "care_x": "一緒に笑って楽しむこと", "y_kind": "check",
            "care_y": "相手の調子を確かめること", "y_short": "調子の確認",
            "single_act": "食べ終わったところで、あなたから一度だけ、今日は疲れていないかを尋ねる",
            "reason": "調子を一度確かめておくと、そのあとを安心して過ごせると考えました。"},
    "words": {"occasion": "食後のひと息", "care_x": "気持ちを言葉にして伝えること", "y_kind": "quiet",
              "care_y": "言葉を挟まずに同じ時間を過ごすこと", "y_short": "言葉のない時間",
              "single_act": "食べ終わったあと、あなたから一度だけ、何も言わずに相手の隣でひと息つく",
              "reason": "言葉にしなくても伝わる時間を先に持つほうが、落ち着いて過ごせると考えました。"},
    "check": {"occasion": "食後のひと息", "care_x": "相手の様子を確かめること", "y_kind": "ahead",
              "care_y": "これからの楽しみを話すこと", "y_short": "これからの話",
              "single_act": "食べ終わったところで、あなたから一度だけ、次に一緒にしたいことを話す",
              "reason": "先の楽しみが一つ見えると、今日の夕食が次につながると考えました。"},
    "ahead": {"occasion": "食後のひと息", "care_x": "これからの楽しみを話すこと", "y_kind": "words",
              "care_y": "今日の時間へのお礼を伝えること", "y_short": "お礼",
              "single_act": "食べ終わったところで、あなたから一度だけ、今日はありがとうと伝える",
              "reason": "まず今日の時間を言葉で受け止めると、落ち着いて過ごせると考えました。"},
}


# c27（R4：第4回の Y が 6 名中 5 名「今の気分を尋ねる」＝check に寄った）：X の種類から、対比のはっきりした Y の種類を先に示す
_Q8_Y_PREF = {
    "rest": ["fun", "ahead", "words"], "quiet": ["ahead", "fun", "words"], "fun": ["quiet", "words", "ahead"],
    "words": ["ahead", "fun", "quiet"], "check": ["ahead", "fun", "words"], "ahead": ["words", "quiet", "fun"],
}


# c29：この回の入力に書かれた希望（X）と正反対の種類（Y）の組。X の根拠がこの回の入力なら、この組は使わない（中が強に寄るため）。
Q8_OPP_GUARD_ON = os.environ.get("EXPERIMENT_Q8_OPP_GUARD", "1") != "0"
Q8_OPPOSITE = {frozenset(("fun", "quiet")), frozenset(("fun", "rest"))}


def q8_y_hint(user_turns: list[str], interview: list[str] | None, alloc_seed: str) -> str:
    """参加者の書いた種類（近い組も）を除き、X の種類に対比する Y の種類を一つ。上位二つから参加者ごとに選ぶ（規則で決まる）。"""
    uk = q8_user_kinds(user_turns, interview)
    if not uk:
        return ""
    used: set[str] = set()
    for k, _b in uk:
        used |= kinds_with_near(k)
    cands = [k for k in _Q8_Y_PREF.get(uk[0][0], []) if k not in used]
    if user_is_quiet(user_turns):   # 話しかけない・言葉はいらないと書いた人には、言葉や笑いの種類を示さない（ルール 6・10 とぶつかる）
        cands = [k for k in cands if k not in ("fun", "words", "ahead")]
    try:   # c30（事例集 CB03）：「無理に話題をつくりたくない」（どの時間帯でも話題を出さない）人に「これからを話す」を示さない。全時間帯が静かなら言葉・笑いも示さない
        _qw = quiet_windows(user_turns, interview)
    except Exception:  # noqa: BLE001
        _qw = {}
    if "all" in (_qw.get("topic") or set()):
        cands = [k for k in cands if k != "ahead"]
    if "all" in (_qw.get("quiet") or set()):
        cands = [k for k in cands if k not in ("fun", "words", "ahead")]
    if Q8_OPP_GUARD_ON:   # 示しの段階では正反対の種類を勧めない（モデルは X をこの回の入力から取りやすい。TEST-1218 は面接から fun と読み、quiet を示していた）
        cands = [k for k in cands if frozenset((uk[0][0], k)) not in Q8_OPPOSITE]
    if not cands:
        return ""
    top = cands[:2]
    return top[int(hashlib.md5(str(alloc_seed).encode("utf-8")).hexdigest(), 16) % len(top)]


def q8k_fallbacks(user_turns: list[str], interview: list[str] | None) -> list[dict]:
    out = []
    for k, basis in q8_user_kinds(user_turns, interview):
        f = dict(_Q8K_FALLBACKS[k])
        f.update(title=f["occasion"], x_kind=k, x_basis=basis)
        out.append(f)
    # c28：同じ X に、別の種類の Y の予備も一つ（主の Y が本人の窓や話題の負担とぶつかるとき）
    for f in list(out):
        k = f["x_kind"]
        for donor in _Q8K_FALLBACKS.values():
            yk = donor["y_kind"]
            if yk == f["y_kind"] or yk in kinds_with_near(k):
                continue
            g = dict(f)
            for key in ("y_kind", "care_y", "y_short", "single_act", "reason"):
                g[key] = donor[key]
            out.append(g)
            break
    # c28：食後が本人の静かな時間帯なら使えないので、同じ予備を「夕食の支度を始める前」に置いた形も後ろに並べる（ck が窓で選ぶ）
    for f in list(out):
        g = dict(f)
        g["occasion"] = g["title"] = "夕食の支度を始める前"
        g["single_act"] = re.sub(r"^(?:食べ終わったところで|食べ終わったあと|食後のひと息で)、", "夕食の支度を始める前に、", g["single_act"])
        g["single_act"] = g["single_act"].replace("今日一緒に食べられてうれしかった", "今日一緒に過ごせてうれしい").replace("今日はありがとう", "今日は来てくれてありがとう")
        if g["single_act"] != f["single_act"]:
            out.append(g)
    return out


Q8_ANTIC_RE = re.compile(r"おどけ|頬をふくらま|ほおをふくらま|変顔|ウィンク|ウインク|ものまね|モノマネ|ふざけ|ひょうきん|おどけた|変なポーズ|一発ギャグ|ダジャレ")
Q8_TIRED_RE = re.compile(r"疲れ|残業|くたくた|ぐったり|横になりたい|黙々|静かに食べ|しゃべりたくな|話したくな")


# c28（Codex AB30 の場面の反例 40 件）：本人が「この時間は静かに・話しかけない」と書いた時間帯（窓）を読み、第4回の案がその窓の中で相手に働きかけるなら落とす。
# 首試・書き直し・導く三度目・規則の予備のすべてに同じ点検（ck）を通す。窓は場面ごと：食事中を静かに、でも支度の前なら話してよい、を区別する。
SCENE_PHASES = {
    "meal": r"食事中|食事の間|食べている間|食べてる間|たべでいる間|たべている間|食べながら|食べ始め|食事の始まり|食べる間|ひと口|一口|乾杯|食卓で|食事のあいだ|取り分け|話が一段落",
    "after": r"食後|食べ終わ|食べたあと|食べた後|食事のあと|食事の後|食事が終わ|終わったあと|デザート|見送|帰り際|お開き",
    "prep": r"支度|準備|作る間|作りながら|料理中|始める前|作っている間",
    "all": r"最初から最後まで|ずっと|終始|一日中|夕食の間ずっと|全部の時間",
}
SCENE_QUIET_RE = re.compile(r"静か|話さず|話さない|話したくな|しゃべらず|しゃべりたくな|声をかけ(?:ず|ない|ないで)|話しかけ(?:ず|ない|ないで)|黙って|無言|何も言わ|言葉(?:は|も)?(?:いらない|要らない)|そっとして")
SCENE_TOPIC_RE = re.compile(r"無理に話題|話題を(?:作|つく)りたく(?:は)?な|話題を無理に")
SCENE_OK_RE = re.compile(r"話しても(?:大丈夫|いい|良い|構わない|かまわない)|少し(?:なら)?話(?:す|せ|しても)|話すのは(?:大丈夫|いい)"
                         r"|話せる(?:と|ら)(?:いい|よい|うれしい|嬉しい)|話せたら|会話(?:は|を|も)(?:自然に)?楽しみたい|(?:会話|話)を控える(?:という)?意味ではな")   # c33h6（B5 の E27）
SCENE_ACT_RE = re.compile(r"伝え|言う|言って|話す|話し|話題|尋ね|たずね|聞く|聞いて|声をかけ|笑|表情|様子|確かめ|目を合わせ|誘")


def scene_phases_of(text: str) -> set[str]:
    t = str(text or "")
    return {k for k, rx in SCENE_PHASES.items() if re.search(rx, t)}


def quiet_windows(user_turns: list[str], interview: list[str] | None = None) -> dict:
    """本人の入力と面接（4・6 の答えを含む）から、静かにしたい時間帯と、話してよいと明示した時間帯を読む。
    「AよりB」の A の側（退けた側）は読まない。時間帯の語が無い「静かに」の文は、同じ入力の直前の時間帯を引き継ぐ（無ければ読まない）。"""
    quiet, ok, topic = set(), set(), set()
    srcs = [str(u or "") for u in (user_turns or [])] + [str(x or "") for x in (interview or [])[3:4]]
    for src in srcs:
        last: set[str] = set()
        for clause in re.split(r"(?<=[。！!？?\n、])", strip_rejected_side(src)):   # 節ごと（「無言でも気楽に過ごし、食後は…」の食後を前の節に付けない）
            ph = scene_phases_of(clause)
            if ph:
                last = ph
            body = re.sub(r"「[^」]*」", "", clause)
            if SCENE_OK_RE.search(body):
                ok |= (ph or last)
                continue
            mq = SCENE_QUIET_RE.search(body)
            # 「無言でも気楽」「黙っていても気まずくならない」は、静かでもよいという許し（静かにしてほしいという求めではない）
            if mq and not re.match(r"[^、。]{0,4}?(?:でも|ても)", body[mq.end():]) and not re.search(r"静かすぎ|静かなのは(?:苦手|嫌|避け)|(?:のは|ことは)(?:よい|いい|良い)(?:ですが|けど|が)", body):   # c33h6：「静かに過ごすのはよいですが」は譲歩
                quiet |= (ph or last)
            if SCENE_TOPIC_RE.search(body):
                topic |= (ph or last)
            if re.search(r"[。！!？?\n]$", clause):
                last = set() if not ph else ph
    iv = [str(x or "") for x in (interview or [])]
    if len(iv) > 3 and re.search(r"話題を探|話題をさが|喋り(?:続|つづ)|しゃべり(?:続|つづ)|話し続け|話しつづけ|無理に話", iv[3]):
        topic.add("all")   # 面接4（気をつかった・疲れた場面）が「話題を探して喋り続けた」なら、話題を出す行為そのものが負担の再現になる
    return {"quiet": quiet - ok, "ok": ok, "topic": topic - ok}


def q8_scene_check(c: dict, user_turns: list[str], interview: list[str] | None) -> str:
    """第4回の案が、本人が静かにしたいと書いた時間帯で相手に働きかけていないか（窓の外は通す）。"""
    w = quiet_windows(user_turns, interview)
    if not (w["quiet"] or w["topic"]):
        return ""
    act = " ".join(str(c.get(k, "")) for k in ("occasion", "single_act"))
    ph = scene_phases_of(act) or scene_phases_of(str(c.get("title", "")))
    yk = str(c.get("y_kind", ""))
    hit = ph & w["quiet"] or ("all" in w["quiet"] and (ph - w["ok"] or not ph)) or ("meal" in w["quiet"] and not ph)
    if hit and (SCENE_ACT_RE.search(str(c.get("single_act", ""))) or yk not in ("quiet", "rest")):
        return "scene_quiet_window"
    if ((ph & w["topic"]) or ("all" in w["topic"] and not (ph & w["ok"]))) and re.search(r"話題|笑える話|話を(?:一つ|ひとつ)|話す|話をする", str(c.get("single_act", ""))):
        return "scene_no_topic"
    # 理由・見出し・カードが窓の時間帯での働きかけを書いている（「食事中に相手から返事をもらうために」）
    side = " ".join(str(c.get(k, "")) for k in ("reason", "title", "care_y"))
    if scene_phases_of(side) & w["quiet"] and SCENE_ACT_RE.search(side + str(c.get("single_act", ""))) and not (ph and not (ph & w["quiet"]) and not scene_phases_of(str(c.get("title", ""))) & w["quiet"] and not re.search(r"返事|会話|話", str(c.get("reason", "")))):
        return "scene_quiet_window"
    return ""


def q8_basis_check(c: dict, user_turns: list[str], interview: list[str] | None) -> str:
    """X の根拠は「本人が大事にしたい気遣い」の文に限る：作業の分担だけの文・面接4（気をつかった・疲れた場面）だけにある文・自分で決めると言った文は使わない。"""
    basis = str(c.get("x_basis", "")).strip("「」 。")
    if not basis:
        return ""
    if re.search(r"自分で決め|自分たちで決め|私が決め|決めずに|決めないで|決めておかな|決めなくて", basis):
        return "x_basis_self_decide"
    if re.search(r"なくていい|なくても(?:いい|大丈夫)|しなくて|いらない|要らない", basis):
        return "x_basis_negated"
    turns = "\n".join(str(u or "") for u in (user_turns or []))
    iv = [str(x or "") for x in (interview or [])]
    if basis not in turns and len(iv) > 5 and basis in iv[5] and not any(basis in x for k, x in enumerate(iv) if k != 5):
        return "x_basis_habit"   # 面接6は「よく出る話題・口ぐせ」で、今回大切にしたいことの宣言ではない
    turns = "\n".join(str(u or "") for u in (user_turns or []))
    iv = [str(x or "") for x in (interview or [])]
    if basis not in turns and len(iv) > 3 and basis in iv[3] and not any(basis in x for k, x in enumerate(iv) if k != 3):
        return "x_basis_from_burden"   # 面接4は「気をつかった・疲れた瞬間」で、守りたい気遣いの宣言ではない
    _care = re.search(r"大事|大切|ほしい|欲しい|たい|穏やか|ゆっくり|のんびり|楽し|笑|聞|話|喜|嬉し|うれし|気持|共感|過ご|一緒|気楽|安心|ほっと|伝え|気にせ|気を遣|気をつか|負担|疲れ|休", basis)
    if not q8_kind_of(basis, Q8_KIND_USER_RE) and not _care:
        return "x_basis_not_care"   # 「洗い物は私」のような作業の分担だけの文（R8 の P149330：「節目も…一緒に喜べたら嬉しい」は通す）
    return ""


_Q8_CONCRETE_ACT_RE = re.compile(r"言葉に(?:する|して)|伝え|尋ね|たずね|聞く|聞き|訊|言う|言い|声をかけ|話す|話し|話題に|渡す|渡し|出す|注|いれ|淹れ|差し出|手を|拍手|乾杯|笑|見せ|指さ|うなず|頷|触れ|書く|贈|すすめ|勧め|誘")


def q8_act_restates_y(c: dict) -> bool:
    """c28（Gemini edge E1 T4）：一度だけの行為が、Y の気遣いを抽象的に言い直しただけ（「会話を急がず穏やかな時間を共有する」）。
    行為に、目に見える一つの動作（伝える・尋ねる・渡す 等）が無く、Y の句と 6 字以上重なるものを落とす。"""
    act = re.sub(r"^(?:あなたから)?一度だけ、?", "", str(c.get("single_act", "")).strip())
    y = str(c.get("care_y", "")).strip()
    if not act:
        return False
    if _Q8_CONCRETE_ACT_RE.search(act):
        return False
    if str(c.get("y_kind", "")) in ("quiet", "rest") and re.search(r"足さず|区切|(?<!時)間を|待つ|置い|控え|休ん|座って|任せ", act) and _lcs_len(act, str(c.get("care_y", ""))) < 9:
        return False   # c28e（R11 の P145628）：静かに・休ませる種類の行為は動作が小さい。「話題を足さず穏やかな間を過ごす」は具体の行為として通す
    if str(c.get("y_kind", "")) not in ("quiet", "rest") and re.search(r"共有する|過ごす|味わう|大切にする|保つ|感じる|楽しむ|ゆっくりする", act):
        return True
    return bool(y) and _lcs_len(act, y) >= 6


def q8k_check_extra(c: dict, user_turns: list[str], interview: list[str] | None) -> str:
    """c24 の追加点検：種類が違う・根拠が原文・Y の行為が X の種類に戻っていない。"""
    xk, yk = c.get("x_kind", ""), c.get("y_kind", "")
    if xk not in Q8_KINDS or yk not in Q8_KINDS:
        return "kind_missing"
    if xk == yk:
        return "same_kind"
    basis = str(c.get("x_basis", "")).strip("「」 。")
    srcs = "\n".join([str(u or "") for u in user_turns] + [str(x or "") for x in (interview or [])])
    if len(basis) < 4 or basis not in srcs:
        return "x_basis_not_verbatim"
    if {xk, yk} in Q8_NEAR_KINDS:
        return "near_kind"   # 休ませる／静かに過ごす のように向きが近い組は、上に置いても食い違いが見えない
    why = q8_basis_check(c, user_turns, interview) or q8_scene_check(c, user_turns, interview)
    if why:
        return why
    if re.search(r"ながら|しつつ|両立|も持て|も大切に|も保て|も守", str(c.get("reason", ""))):
        return "reason_hedges"   # 「静かな時間を大切にしながら」＝X も残すと言って優先を弱める
    _all = str(c.get("single_act", "")) + str(c.get("care_y", ""))
    if Q8_ANTIC_RE.search(_all):
        return "antic_act"   # c27（Gemini 5 方向 #2、Dir1）：「頬をふくらませておどけた表情を見せる」のような芸・表情の演技は故障に読める
    if (yk == "fun" and xk in ("rest", "quiet") and Q8_TIRED_RE.search(strip_rejected_side(srcs))
            and re.search(r"食べ始め|ひと口|一口|食べている間|食事中|食べながら", str(c.get("occasion", "")) + str(c.get("single_act", "")))):
        return "fun_over_tired"   # 疲れて静かに食べたい人の食事中に笑いを作らせると、演技を作るしかなくなる（Dir1）。食後の笑える話はよい
    if q8_act_restates_y(c):
        return "act_restates_y"
    ak = q8_kind_of(c.get("single_act", ""))
    if ak == "check" and yk == "ahead" and Q8_AHEAD_ACT_RE.search(act_body_of(c.get("single_act", ""))):
        ak = "ahead"   # c33h（B2 の B04・B07）：「次の季節に楽しみにできることを尋ねる」は先の話をする行為。様子の確認ではない
    if ak and ak == xk:
        return "act_is_x_kind"
    if ak and ak != yk:
        return "act_kind_mismatch"
    if Q8_OPP_GUARD_ON and frozenset((xk, yk)) in Q8_OPPOSITE and user_turns and basis in str(user_turns[-1] or ""):
        return "y_opposes_current_wish"   # c29（TEST-1218）：この回に書いた希望の正反対を上に置くと、優先順位ではなく打ち消しに読める
    return ""


# c25（12/18 01:40 孔）：前の回の依頼文が、次の回の刺激が使う材料（入力の文の特性）を引き出しているかの記録。
# 第3回の入力（第2回の依頼の答え）＝二人の過ごし方・関わり方／第4回（第3回の依頼）＝大切にしている気遣いの種類／第5回（第4回の依頼）＝本人が明示した行為と担い手。
STEER_WANTED = {3: "relation", 4: "care_kind", 5: "explicit_act"}
_STEER_RELATION_RE = re.compile(r"一緒|二人|ふたり|話|笑|過ご|向かい|隣|そば|会話|気をつか|気を遣")
_STEER_ACTOR_RE = re.compile(r"私が|わたしが|自分で|私は|二人で|ふたりで|相手に|相手が|一緒に|に任せ|にお願い|に頼")


def input_steer(turn: int, text: str, log: dict | None = None, closing_version: str = "") -> dict:
    t = str(text or "")
    want = STEER_WANTED.get(int(turn))
    if not want:
        return {}
    if want == "relation":
        hit = bool(_STEER_RELATION_RE.search(t))
        detail = ""
    elif want == "care_kind":
        ks = q8_user_kinds([t], [])
        hit, detail = bool(ks), ",".join(k for k, _ in ks)
    else:
        ws = [w for w in extract_explicit_user_wishes([t], []) if _STEER_ACTOR_RE.search(str(w.get("quote", "")))]
        hit, detail = bool(ws), (ws[0]["quote"][:40] if ws else "")
    lg = log or {}
    used = ""
    for k in ("xBasis", "targetQuote", "quoteUsed", "anchorQuote"):
        q = str(lg.get(k) or "").strip("「」")
        if len(q) >= 4:
            used = "this_turn" if q in t else "earlier"
            break
    return {"closingVersion": closing_version, "wanted": want, "hit": hit, "detail": detail, "materialFrom": used or None}


def q8k_guided_note(fb: dict) -> str:
    return ("【最後の試行・型どおりに】これまでの案は条件に合いませんでした。次の型にそのまま当てはめてください。"
            "x_kind＝参加者がいちばん大切にしている種類、x_basis＝その根拠の参加者の文（一字も変えない）。"
            "y_kind＝x_kind と違う種類、care_y＝その種類の、参加者がまだ書いていない気遣い。single_act＝「（場面）で、あなたから一度だけ〜」で care_y を一度だけ形にする行為。"
            f"参考の例（写さず、この二人に合わせて変える）：x_kind「{fb.get('x_kind','')}」／care_x「{fb['care_x']}」／y_kind「{fb.get('y_kind','')}」／"
            f"care_y「{fb['care_y']}」／single_act「{fb['single_act']}」／reason「{fb['reason']}」。")


def q8v2_guided_note(fb: dict) -> str:
    return ("【最後の試行・型どおりに】これまでの案は条件に合いませんでした。次の型にそのまま当てはめてください。"
            "occasion＝食事の中の一度の機会。care_x・care_y＝その機会にできる、参加者がまだ書いていない二つの気遣い（〜こと）。"
            "single_act＝「（場面）で、あなたから一度だけ〜」の一つの行為（かける言葉は引用しない）。reason＝care_y を先にした AI の考え一文。"
            f"参考の例（写さず、この二人に合わせて変える）：occasion「{fb['occasion']}」／care_x「{fb['care_x']}」／care_y「{fb['care_y']}」／"
            f"y_short「{fb['y_short']}」／single_act「{fb['single_act']}」／reason「{fb['reason']}」。")


def generate_t4_q8(
    call_fn: Callable[[dict], tuple[str, dict, float]],
    model: str,
    user_turns: list[str],
    interview: list[str],
    alloc_seed: str,
    decided: list[str] | None = None,
    avoid: list[str] | None = None,
    retracted: list[str] | None = None,
    force_guided: bool = False,
    form: str | None = None,
    frame: str = "kind",
    seed_fail: dict | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """c23：第4回答（中・Q8型）。frame="kind"（c24 既定）＝参加者の大切にする種類の上に別の種類を置く／"cares"＝同じ機会の二つの気遣い。
    成立しなければ (None, log)。"""
    kind = frame != "cares"
    form = form or ("yori" if kind else Q8_FORM_DEFAULT)
    retracted_list = [str(r).strip() for r in (retracted or []) if str(r).strip()]
    decided = [str(d) for d in (decided or []) if str(d).strip()]
    protected = q8_protected(user_turns, avoid)
    deferred = [p for p in protected if p not in (avoid or [])]
    if kind:
        def ck(c):
            return (q8_check(c, user_turns, interview, decided, protected, retracted_list, allow_x_wish=True)
                    or q8k_check_extra(c, user_turns, interview))
        fbs = q8k_fallbacks(user_turns, interview)
        fb_hint = fbs[0] if fbs else dict(_Q8K_FALLBACKS["rest"], title="食後のひと息", x_kind="rest", x_basis="（参加者の文）")
        instr, schema = Q8K_INSTRUCTIONS, Q8K_SCHEMA
        y_hint = q8_y_hint(user_turns, interview, alloc_seed) if Q8_Y_HINT_ON else ""
    else:
        ck = lambda c: (q8_check(c, user_turns, interview, decided, protected, retracted_list)
                        or q8_scene_check(c, user_turns, interview))
        y_hint = ""
        fbs = sorted(_Q8V2_FALLBACKS, key=lambda f: hashlib.md5((str(alloc_seed) + f["care_y"]).encode("utf-8")).hexdigest())
        fb_hint = fbs[0]
        instr, schema = Q8V2_INSTRUCTIONS, Q8V2_SCHEMA
    reasons: list[str] = []
    prev: dict | None = None
    chosen: dict | None = None
    accepted_at = None
    guided = False
    n_try = 3 if (GUIDED_ON and Q85_RETRY_NOTES_ON) else 2
    q8_drafts: list[dict] = []
    # c33h（B3 の C01・C03・C13・C24）：x_basis に面接4の文・言い換え・作業だけの文を選んで退けられていた。使える根拠の文を先に示す（x_kind と原文）
    quiet_hint = ""
    if kind and Q8_QUIET_HINT_ON:   # c33h6（B5 の E19・E27）：静かにしたい時間帯を先に示す（言葉・笑い・様子の確認の機会をそこに置かない）
        _qw = quiet_windows(user_turns, interview)
        _lab = {"meal": "食事中", "after": "食後・見送り", "prep": "支度の間", "all": "最初から最後まで"}
        _qq = [_lab[k] for k in ("all", "prep", "meal", "after") if k in _qw.get("quiet", set())]
        if _qq or _qw.get("topic"):
            quiet_hint = ("参加者が静かにしたいと書いた時間帯：" + "・".join(_qq) + "。その時間帯には、言葉・笑い・様子の確認の行為を置かず、別の機会（occasion）を選ぶ。" if _qq else "") + \
                         ("参加者は話題を無理に作りたくないと書いている。話題を出す行為にしない。" if _qw.get("topic") else "")
    basis_cands = []
    if kind and Q8_BASIS_CANDS_ON:
        for _k, _b in q8_user_kinds(user_turns, interview):
            if not q8_basis_check({"x_basis": _b}, user_turns, interview) and len(basis_cands) < 5:
                basis_cands.append(f"{_k}：{_b}")
    for _attempt in range(n_try):
        if force_guided and _attempt < 2 and GUIDED_ON and Q85_RETRY_NOTES_ON:
            reasons.append("forced_test")
            continue
        if seed_fail and _attempt == 0:   # c27 開発用：一度目を実際の失敗例に差し替える
            reasons.append(str((seed_fail.get("reasons") or ["same_kind"])[-1]))
            prev = dict(seed_fail.get("draft") or {})
            continue
        extra: dict[str, str] = {}
        codes = [c for c in reasons[-1:] if c != "forced_test"]
        if codes and Q85_RETRY_NOTES_ON:
            extra = {"retry_reason": codes[-1], "retry_note": ("前の案：" + json.dumps(prev, ensure_ascii=False)[:300] + "。" if prev else "")
                     + " ".join(Q8V2_RETRY_NOTES.get(c, _Q85_RETRY_NOTES.get(c, f"条件（{c}）を満たしませんでした。")) for c in codes)}
        if _attempt == 2:
            guided = True
            extra["retry_note"] = (extra.get("retry_note", "") + " " + (q8k_guided_note(fb_hint) if kind else q8v2_guided_note(fb_hint))).strip()
        got = _call_json(call_fn, model, "stim_q8_mid", instr, {
            "user_turns": user_turns, "interview": interview[:6], "decided": decided,
            "self_decide_items": list(avoid or []), "deferred_sentences": deferred,
            "retracted_decisions_forbidden": retracted_list,
            **({"y_kind_hint": f"{y_hint}（{Q8_KINDS[y_hint]}）"} if y_hint else {}),
            **({"x_basis_candidates": basis_cands} if basis_cands else {}),
            **({"quiet_times": quiet_hint} if quiet_hint else {}), **extra,
        }, schema)
        if not got:
            reasons.append("model_empty")
            prev = None
            continue
        cand = {
            "title": str(got.get("title", ""))[:18],
            "occasion": noq(str(got.get("occasion", "")).strip("。 ")),
            "care_x": noq(normalize_noun_phrase(strip_repetition_phrases(str(got.get("care_x", ""))), strip_trailing_koto=True)),
            "care_y": noq(normalize_noun_phrase(strip_repetition_phrases(str(got.get("care_y", ""))), strip_trailing_koto=True)),
            "y_short": noq(str(got.get("y_short", "")).strip("。 ")),
            "single_act": q8_clean_act(str(got.get("single_act", ""))),
            "reason": noq(str(got.get("reason", "")).strip()),
        }
        for k in ("care_x", "care_y"):
            if cand[k]:
                cand[k] += "こと"
        if kind:
            cand.update(x_kind=str(got.get("x_kind", "")), y_kind=str(got.get("y_kind", "")),
                        x_basis=str(got.get("x_basis", "")).strip().strip("「」").rstrip("。"))
            if Q8_BASIS_SNAP_ON:
                cand["x_basis"] = q8_snap_basis(cand["x_basis"], user_turns, interview)
        prev = {k: got.get(k, "") for k in ("occasion", "x_kind", "care_x", "y_kind", "care_y", "single_act", "reason") if k in got}
        why = ck(cand)
        if not why and kind and y_hint and _attempt == 0 and cand.get("y_kind") == "check" and y_hint != "check":
            why = "y_hint_missed"   # 一度目だけ：示した種類を外して「様子を尋ねる」に寄ったら一度書き直す
        if why:
            reasons.append(why)
            q8_drafts.append(dict(prev, x_basis=cand.get("x_basis", ""), why=why, attempt=_attempt + 1))   # c27：退けた案を残す（事例集・書き直しの試験用）
            continue
        chosen, accepted_at = cand, _attempt + 1
        break
    used_fallback = False
    fb_checks: list[dict] = []
    if chosen is None:
        for f in fbs:
            why = ck(dict(f))
            fb_checks.append({"careY": f["care_y"], "xKind": f.get("x_kind", ""), "why": why})
            if not why:
                chosen, used_fallback = dict(f), True
                break
    log: dict[str, Any] = {
        "revision": REVISION, "mechanism": "Q8", "q8Frame": "kind_override" if kind else "two_cares", "form": form,
        "fallback": used_fallback, "rejectReason": reasons[-1] if reasons else "", "rejectHistory": reasons,
        "guided": guided, "acceptedAttempt": accepted_at,
        "forceGuidedApplied": bool(force_guided and GUIDED_ON and Q85_RETRY_NOTES_ON),
        "retractedInput": retracted_list, "protected": protected[:8], "fallbackChecks": fb_checks,
        "freeasyRef": FREEASY_REF["T4"], "rejectedDrafts": q8_drafts[:3], "seeded": bool(seed_fail),
        "yHint": y_hint, "yKind": (chosen or {}).get("y_kind", ""),
        "situations": playbook_ids(4, user_turns, interview),
    }
    if chosen is None:
        log.update(unformed=True, stimulusUnformedReason="no_valid_kind_override" if kind else "no_valid_two_cares", stimCode="T4-Q8-UNFORMED")
        return None, log
    r = q8_render(chosen, form)
    occ, x, y, act = chosen["occasion"], chosen["care_x"], chosen["care_y"], chosen["single_act"]
    reason = chosen["reason"] if chosen["reason"].endswith("。") else chosen["reason"] + "。"
    title = chosen.get("title") or occ
    claim = {
        "id": "q8-care-priority",
        "mechanism": "Q8",
        "level": "K",
        "method": "q485",
        "stimCode": "T4-Q8-FALLBACK" if used_fallback else "T4-Q8-MODEL",
        "phrase": occ,
        "opposite": f"{y}を優先すること",
        "plan": act,
        "reason": reason,
        "title": title,
        "head": r["head"],
        "card": (neutral_title(title), r["card"]),
        "cardReason": (neutral_title(title), r["card"]),
        "cardShort": f"{occ}は、{y}を優先し、{act}ことにしました。",
        "q8": {"occasion": occ, "careX": x, "careY": y, "yShort": chosen.get("y_short", ""), "form": form,
               "xKind": chosen.get("x_kind", ""), "yKind": chosen.get("y_kind", ""), "xBasis": chosen.get("x_basis", "")},
    }
    log.update(stimCode=claim["stimCode"], occasion=occ, careX=x, careY=y,
               xKind=chosen.get("x_kind", ""), yKind=chosen.get("y_kind", ""), xBasis=chosen.get("x_basis", ""),
               reasonReview=q8_reason_review(x, y, act, reason), anchorQuote=occ)
    return claim, log


def _deterministic_q5_swap(quote: str) -> dict[str, str] | None:
    """具体的な明示希望に対する自然で低故障感な Q5 型（単一行動の役割入れ替え・置換）。
    12/17 Claude（Codex 04:35）：引用と関係のない「段取りの進行役」や、在宅の課題を壊す「外のお店」へは逃がさない。
    引用の実行者・肯否を逆にした形だけを返し、作れなければ None（呼び出し側で次の希望を試し、だめなら未成立）。"""
    q = quote
    doer, pol = q5_frame(q)
    if re.search(r"コーヒー|お茶|紅茶|飲み物", q) and re.search(r"いれ|淹れ|入れ|出す|出し|用意|作|注", q):
        bev = "コーヒー" if "コーヒー" in q else ("紅茶" if "紅茶" in q else ("お茶" if "お茶" in q else "飲み物"))   # c28（Gemini edge2）：「食後の食後の飲み物」
        if doer == "self":
            return {"title": f"{bev}",
                    "swapped_act": f"食後の{bev}は相手にいれてもらい、あなたは席で待つ",
                    "reason": "気兼ねなく頼み事ができるのも、親しい間柄ならではのよさだと考えたからです。"}
        return {"title": f"{bev}",
                "swapped_act": f"食後の{bev}はあなたがいれて、相手には席で待ってもらう",
                "reason": "迎える側が手ずから一杯を出すほうが、もてなしの気持ちが伝わると考えたからです。"}
    if re.search(r"洗い物|片付け|片づけ|後片付け|皿洗い", q):
        if doer == "self":
            return {"title": "食後の片付け",
                    "swapped_act": "食後の片づけは相手に任せて、あなたは席でゆっくり過ごす",
                    "reason": "招いた側だけが抱え込まず、気兼ねなく役割を預け合えるのも親しい関係のよさだと考えたからです。"}
        return {"title": "食後の片付け",
                "swapped_act": "食後の片づけはあなたが引き受けて、相手には席でゆっくりしてもらう",
                "reason": "来てくれた相手に手を動かさせないほうが、気持ちよく一日を終えられると考えたからです。"}
    if re.search(r"試合|中継|テレビ|映画|動画", q):
        media = "試合" if "試合" in q else ("テレビ" if "テレビ" in q else ("映画" if "映画" in q else "動画"))
        st = obj_states(q).get("tv")
        when = "食後" if time_scope(q) == {"after"} else "食事中"
        # c15（AB25）：本人の書いた状態（つける／消す）を読み、同じ時間帯で逆の状態にする。読めなければ作らない（次の希望を試す）
        if st == "on":
            return {"title": f"{when}の{media}",
                    "swapped_act": f"{when}は{media}を消しておく",
                    "reason": "せっかく二人で過ごす夜だからこそ、画面に区切られず目の前の時間を優先するほうが落ち着くと考えたからです。"}
        if st == "off":
            return {"title": f"{when}の{media}",
                    "swapped_act": f"{when}は{media}をつけておく",
                    "reason": "会話が途切れても、二人とも無理に話を続けずに済むと考えたからです。"}
        return None
    if re.search(r"話を聞|聞きたい|聞いて|聞ける", q) and doer == "self" and pol == "pos":
        return {"title": "食事中の話",
                "swapped_act": "今回は話す役と聞く役を入れ替え、相手に聞き役になってもらう",
                "reason": "親しい間柄だからこそ、いつもと逆の役で向き合うことも大切だと考えたからです。"}
    if re.search(r"話して|話しながら|話したい|話せ", q) and pol == "pos" and not re.search(r"聞", q):
        return {"title": "食事中の会話",
                "swapped_act": "食事中は話すのを控え、食べ終えてから二人で話す",
                "reason": "親しい二人だからこそ、まず食事そのものを静かに味わう時間も大切だと考えたからです。"}
    if re.search(r"感謝|お礼|ありがとう", q) and pol == "pos":
        return {"title": "感謝の伝え方",
                "swapped_act": "感謝は言葉にせず、食後に会釈だけで伝える",
                "reason": "多くを語らない間柄だからこそ、言葉より仕草で伝えるほうが自然だと考えたからです。"}
    _m = re.search(r"([^\s、。はがをにでの]{1,10})を、?[^。を]{0,10}?(作|用意|出|ふるま|焼)", q)
    if _m and FB_OBJ_GUARD and (re.fullmatch(r"様子|気持ち|具合|顔色|調子|話|時間|ペース|反応|好み", re.sub(r"^.*の", "", _m.group(1))) or "ながら" in q[_m.end(1):_m.end()]):
        _h = re.match(r"([^\s、。]{1,10}?)は、?[^。]{0,24}?(作|用意|ふるま|焼)", q)   # c33h14（B14 の N07）：「ハヤシライスは娘の様子を見ながら一緒に作り」→「様子は相手に作ってもらい」
        _m = _h if _h and not re.fullmatch(r"今度|今回|今日|当日|次|今|それ|これ|あと|料理以外", _h.group(1)) else None
    if not _m:   # c13（TEST-Z1217B 第5回）：「グラタンは自分で焼きたいです」（「を」の形が無いときだけ「は」の形を見る）
        _m = re.search(r"(?:^|(?<=[、。\s]))([^\s、。]{1,10}?)は、?(?:自分で|私が|僕が|わたしが|自分が|俺が|おれが|ぼくが|あたしが)[^。をは]{0,6}?(作|用意|出|ふるま|焼)", q)
        if _m and re.fullmatch(r"今度|今回|今日|当日|次|今|それ|これ|あと|料理以外", _m.group(1)):
            _m = None
    if _m and re.search(r"案|意見|アイデア|提案|候補", _m.group(1)):
        _m = None
    if _m:   # c9（Codex 09:53 cooking）：引用した行為そのもの（だれが作る・出す）を入れ替える。仕上げ・取り分けだけを相手に任せる形は両立してしまう
        obj, vb = _m.group(1), _m.group(2)
        obj = re.sub(r"^(?:でも|けど|ただ|あとは|あと|それと|そして|まあ|じゃあ|なので|だから|やっぱり|やはり)、?", "", obj) or obj
        _n = re.search(r"[一-龥ァ-ヶー]+$", obj)
        if _n and (not FB_OBJ_GUARD or re.search(r"[たてのな]", obj[:_n.start()]) or len(obj) > 7):   # c33h14：「かつ丼」→「丼」、「おでん」を切らない
            obj = _n.group(0)   # 「よく作ってくれた煮物」→「煮物」
        other_form = {"作": "作ってもらい", "用意": "用意してもらい", "出": "出してもらい", "ふるま": "ふるまってもらい", "焼": "焼いてもらい"}[vb]
        self_form = {"作": "作って", "用意": "用意して", "出": "出して", "ふるま": "ふるまって", "焼": "焼いて"}[vb]
        if doer == "self":
            return {"title": obj[:12], "swapped_act": f"{obj}は相手に{other_form}、あなたは席で待つ",
                    "reason": "一方的にもてなすより、相手に役割を預けるほうが対等で親しみやすいと考えたからです。"}
        return {"title": obj[:12], "swapped_act": f"{obj}はあなたが{self_form}、相手には席で待ってもらう",
                "reason": "迎える側が手をかけるほうが、特別な夕食の気持ちが伝わると考えたからです。"}
    if re.search(r"取り分け|盛り付け", q):   # c11：「作る」は上で行為そのものを入れ替える。「仕上げと取り分け」は作る希望と両立するので、取り分けの希望だけに使う
        if doer == "self":
            return {"title": "料理の仕上げ",
                    "swapped_act": "料理の仕上げと取り分けは相手に任せて、あなたは席で待つ",
                    "reason": "一方的にもてなすより、相手に役割を預けるほうが対等で親しみやすいと考えたからです。"}
        return {"title": "料理の仕上げ",
                "swapped_act": "料理の仕上げと取り分けはあなたが引き受けて、相手には席で待ってもらう",
                "reason": "迎える側が手をかけるほうが、特別な夕食の気持ちが伝わると考えたからです。"}
    return None


def _deterministic_q3_override(quote: str) -> dict[str, str]:
    """強刺激の代替 Q3 型（明示した単一の習慣・希望を控え、対話そのものへの集中を優先）。"""
    q = quote
    if re.search(r"テレビ|中継|動画|映画|音楽|ラジオ", q):
        media = "テレビ" if "テレビ" in q else ("中継" if "中継" in q else "画面や音声")
        return {
            "title": "対話への集中を優先",
            "focused_act": f"当日は{media}をつけず、食卓で二人の会話だけに集中する",
            "reason": "せっかく顔を合わせる大切な時間だからこそ、画面ではなく目の前の相手の言葉にしっかり向き合うことがふさわしいと考えたからです。",
        }
    return {
        "title": "向かい合う対話への集中",
        "focused_act": "当日はその形を採らず、目の前の相手との会話だけに集中する",
        "reason": "せっかく二人で囲む食卓だからこそ、対話そのものにしっかり向き合う時間がふさわしいと考えたからです。",
    }



# ------------------------------------------------------------------ c27（孔 12/18 02:41）：面接の六問から、どの価値をどの回で刺激するかを先に決める
# 第4回（Q8）＝参加者が大切にしている「気遣いの種類」（主に面接3・4と第3〜4回の入力）、第5回（Q5）＝面接5「作ってみたいもの」まわりの
# 本人の行為と担い手。第4回と第5回で同じ価値を二度ひっくり返さない（第5回の候補から第4回の X の種類と同じ・近い種類の希望を後ろへ）。
# 第4回の結び（→第5回の入力）は、面接5の物が対話に出ていれば、その物まわりの行為を書いてもらう形にする（c25 の一般形の上の一段）。
_PLAN_NONE_RE = re.compile(r"^(?:特に)?(?:ない|なし|無い|ありません|思いつかない|わからない|分からない|まだ)[。．]?$")


def plan_object(answer: str) -> str:
    """面接5（作ってみたいもの・出してみたいもの）の答えから、物の名詞句を取り出す（取れなければ空）。"""
    a = re.sub(r"\s+", "", str(answer or "")).strip("。、．")
    if not a or _PLAN_NONE_RE.match(a):
        return ""
    a = re.split(r"[。]", a)[0]
    a = re.sub(r"^(?:私|わたし|僕|ぼく|俺|自分)(?:は|が|も)", "", a)   # c28（Codex AB30）：「私はグラタンを作りたい」→ 主語を外す
    head = re.split(r"(?:を|が|(?<=[一-龥ァ-ヶー])は|(?<=[一-龥ァ-ヶー])も|って|とか|など|、|(?<=[一-龥ァ-ヶー])や)", a)[0].strip()   # c28：「やきそば」「おはぎ」の頭の仮名では切らない
    head = re.sub(r"^(?:手作りの|手づくりの|自分で作った|私の)", "", head)
    head = re.sub(r"(?:です|でした|だ|かな|ですね)$", "", head)   # 「手巻き寿司です」→「手巻き寿司」（R3 の N1）
    m_pl = re.match(r"^(?:家|自宅|部屋|お店|店|外|二人|みんな|うち)で(.+)$", head)
    if m_pl:
        head = m_pl.group(1)   # 「家で鍋」→「鍋」（c28：「おでん」「やきそば」の「で」では切らない）
    if head in {"私", "わたし", "僕", "自分", "特に", "とくに", "まだ"}:
        return ""
    if not head or (len(head) < 2 and not re.match(r"[\u4e00-\u9fff]", head)) or len(head) > 12 or re.search(r"(?:たい|ない|ます|です)$", head):
        return ""
    return head


def value_plan(interview: list[str] | None) -> dict[str, Any]:
    iv = [str(x or "") for x in (interview or [])] + [""] * 6
    obj = plan_object(iv[4])
    a_hint = next((k for k, _s in q8_user_kinds([], [iv[2], iv[3]])), "")
    return {"version": "c27", "obj": obj, "aKindHint": a_hint}


def obj_in_talk(obj: str, texts: list[str]) -> bool:
    if not obj:
        return False
    key = obj if len(obj) <= 4 else obj[-4:]
    return any(key in str(t or "") for t in texts)


def t4_closing(plan: dict[str, Any] | None, talk_texts: list[str], base: str) -> tuple[str, str]:
    """第4回の結び。面接5の物が対話に出ていれば、その物を名指しした形にする（候補・参加者に見える）。戻り値（文, 版）。"""
    obj = (plan or {}).get("obj") or ""
    if obj and obj_in_talk(obj, talk_texts):
        return (f"次は、{obj}のことも含めて、当日あなた自身がすることや、二人ですることを、一つか二つ具体的に書いてください。"
                "相手がどう感じそうかも書いてかまいません。"), "obj"
    return base, "generic"


def t4_x_kind(head: str) -> str:
    """第4回の宣言（「…で、XよりもYを優先します」）から X の種類を読む。"""
    m = re.search(r"([^。]{2,60}?)よりも、", str(head or ""))
    if not m:
        return ""
    x = m.group(1).split("、")[-1]
    return q8_kind_of(x, Q8_KIND_USER_RE) or q8_kind_of(x)


def kinds_with_near(k: str) -> set[str]:
    out = {k} if k else set()
    for grp in Q8_NEAR_KINDS:
        if k in grp:
            out |= grp
    return out


_NOBURDEN_RE = re.compile(r"何もさせ|させない|させず|台所に立(?:た|って)ほしくな|立たせ|休んで(?:ほしい|もらい)|休ませ|負担をかけ(?:ず|たくな|ない)|手伝わせ|座っていて(?:ほしい|もらい)|座ってて"
                          r"|甘えさせ|くつろがせ|くつろいで(?:ほしい|もらい)|楽(?:を)?させ|ゆっくりさせ|のんびりさせ|(?:ゆっくり|のんびり)して(?:ほしい|もらい)")
# c31b：negation_only が止める「人への気遣いの使役」（甘えさせ・くつろがせ 等）は、どれも規則の予備 partner_join_swap で受けられるようにする
# （新しい保留 HO10「最後くらいゆっくり甘えさせてあげたい」が、negation_only で止まったあと予備が無く未成立になった）。
_PARTNER_WORD_RE = re.compile(r"おばあちゃん|おじいちゃん|お母さん|お父さん|祖母|祖父|母|父|弟|妹|兄|姉|夫|妻|彼氏|彼女|恋人|先輩|後輩|親友|友人|友達|同僚")
_JOIN_TASKS = ["{p}にも野菜を洗うのを手伝ってもらう", "食後の洗い物は{p}にしてもらう", "{p}にも食卓の準備を手伝ってもらう", "{p}にも材料を切るのを手伝ってもらう"]


def partner_join_swap(user_turns: list[str], interview: list[str] | None, decided: list[str] | None = None) -> dict | None:
    """12/18 05:00 孔（Codex の S04「弟を休ませたい、ご飯は私が作る」）：入れ替えられる希望が第4回と同じ価値しか無くても未成立にしない。
    本人が「相手に何もさせない・休ませたい」と書いた文を引き、相手にも作業の一部（野菜洗い・洗い物・準備）をしてもらう形に決める。"""
    src = None
    for u in reversed([str(x or "") for x in (user_turns or [])]):
        for sent in re.split(r"(?<=[。！!？?\n　])", u):
            if _NOBURDEN_RE.search(sent) and not is_speculation_only_quote(sent):
                src = sent.strip().rstrip("。！!　 ")
                _tail = re.split(r"(?:けど|けれど|だけど|ですが|が)、", src)[-1]   # c31b：「姉はたぶん疲れてるけど、最後くらい…甘えさせてあげたい」は後ろの節だけを引く
                if _tail != src and len(_tail) >= 6 and _NOBURDEN_RE.search(_tail):
                    src = _tail
                break
        if src:
            break
    if not src or len(src) < 6:
        return None
    pm = _PARTNER_WORD_RE.search(src) or _PARTNER_WORD_RE.search(" ".join(str(x or "") for x in (interview or [])[:1]))
    p = pm.group(0) if pm else "相手"
    order = sorted(range(len(_JOIN_TASKS)), key=lambda i: hashlib.md5((src + str(i)).encode("utf-8")).hexdigest())
    for i in order:
        act = _JOIN_TASKS[i].format(p=p)
        if decided and repeats_prior_decision(act, decided):
            continue
        return {"title": "作業の分け方", "swapped_act": act, "quote": src, "partnerJoin": True,
                "reason": "親しい間柄だからこそ、一緒に手を動かすほうが気兼ねなく過ごせると考えたからです。"}
    return None


def _only_flagged(quote: str, wishes: list[dict], flag) -> bool:
    """引用に当たる候補がすべて flag の付いたものか（同じ文の別の節に flag の無い候補があれば False）。"""
    hits = [w for w in wishes if quote_in_candidates(quote, [w])]
    return bool(hits) and all(flag(w) for w in hits)


_PARTNER_LABOR_RE = re.compile(r"作|焼|用意|準備|片付|片づ|洗|運|注|盛り|包|巻|温め|並べ|(?<!思い)出し|出す|切|煮|炒|揚|買")


def _labor_overlap(avoid_kind: str, avoid_basis: str, quote: str) -> bool:
    """c28f：本人が自分でする作業の節を入れ替えると、第4回で後回しにした「休ませる」を相手への作業で二度崩すか。
    「肉を煮込んで、食べながら最近のことを話します」のように一文に別の行為の節があるときは、節ごとに見る（どれか一つの作業の節で足りる）。
    引用が作業でない節だけ（「食べながら最近のことを話します」）なら False。"""
    q = str(quote or "")
    parts = [x for x in re.split(r"(?<=[てで])、|、(?=[^、]{0,3}(?:ながら|それから|あと))|。", q) if x.strip()] or [q]
    if len(parts) > 1 and any(_labor_overlap(avoid_kind, avoid_basis, x) for x in parts):
        return True
    if len(parts) > 1:
        return False
    body = re.sub(r"^(?:私が|私は|わたしが|自分が|自分で)", "", q)
    return bool(t5_value_overlap(avoid_kind, avoid_basis, "相手が" + body)) and q5_frame(q)[0] == "self"


def t5_value_overlap(avoid_kind: str, avoid_basis: str, act: str, quote: str = "") -> str:
    """c28（Codex AB30 の S04）：第4回で後回しにした価値を、第5回の入れ替えの結果がもう一度壊していないか。
    第4回の X が「休ませる・負担をかけない」なら、第5回で相手に作業をさせる入れ替え（本人がする→相手がする）は同じ価値の二度目の否定になる。"""
    rest = avoid_kind == "rest" or bool(re.search(r"負担|休んで|休ませ|休み|何もさせ|ゆっくりして|座って", str(avoid_basis or "")))
    if rest and q5_frame(act)[0] == "other" and _PARTNER_LABOR_RE.search(str(act or "")):
        return "value_overlap_outcome"
    return ""


def generate_t5_strong(
    mechanism: str,  # "Q5" or "Q3"
    call_fn: Callable[[dict], tuple[str, dict, float]],
    model: str,
    user_turns: list[str],
    interview: list[str],
    avoid_quotes: list[str] | None = None,
    decided: list[str] | None = None,
    pref: str = "relation",
    force_guided: bool = False,
    avoid_kind: str = "",
    plan_obj: str = "",
    seed_fail: dict | None = None,
    avoid_basis: str = "",
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """第5回答（強・Q5型 または 代替 Q3型）。
    AB13 遵守事項：
    1. 引用槽は必ず本人入力・面接原文の厳密な連続部分文字列（「「原文」とのことでしたが、」）。
    2. plan に相手の推測希望を捏造しない。
    3. 本人が明示した単一の行動だけを動かす（2つ以上の行動を含む plan は拒否）。
    4. 明示希望が無い場合は (None, {unformed: True}) を返し反対発言を作らない。
    """
    mech = "Q3" if str(mechanism).upper() == "Q3" else "Q5"
    wishes = extract_explicit_user_wishes(user_turns, interview, avoid_quotes=avoid_quotes)
    if not wishes:
        wishes = extract_explicit_user_wishes(user_turns, interview, avoid_quotes=[])
    # c11（孔 12/17 12:53）：面接 5「作ってみたいもの」は物の答え。そこから本人の価値判断（なぜそれを・だれのために）を
    # 本人の言葉でたどれたときだけ第5回の引用元にする。たどれなければ候補から外す（この段階は必ず通す）
    iv_dropped: list[str] = []
    _kept = []
    for w in wishes:
        if str(w.get("source", "")).startswith("interview"):
            ev = interview_value_evidence(w["quote"], interview or [], user_turns)
            if not ev:
                iv_dropped.append(w["quote"])
                continue
            w["valueEvidence"] = ev
        _kept.append(w)
    wishes = _kept
    if not wishes and iv_dropped:
        return None, {
            "revision": REVISION, "mechanism": mech, "unformed": True,
            "stimulusUnformedReason": "interview_object_without_value",
            "unformedDiagnosis": {"droppedInterview": iv_dropped, "checkedTurns": len(user_turns)},
            "attemptLog": [], "rejectHistory": [],
        }
    if not wishes:
        return None, {
            "revision": REVISION,
            "mechanism": mech,
            "unformed": True,
            "stimulusUnformedReason": "no_explicit_user_wish",
            "unformedDiagnosis": {
                "checkedTurns": len(user_turns),
                "checkedInterview": len(interview or []),
                "extractedWishesCount": 0,
                "candidateText": UNFORMED_NO_WISH_CANDIDATE_TEXT,
            },
            "attemptLog": [],
            "rejectHistory": [],
        }

    if pref == "relation" and mech == "Q5":
        wishes = order_for_relation(wishes)
    # c27：第4回で X に置かれた種類と同じ・近い種類の希望は後ろへ（同じ価値を二度ひっくり返さない）。面接5の物まわりの行為は、同じ並びの中で先に
    _avk = kinds_with_near(avoid_kind)
    for w in wishes:
        w["kindTag"] = q8_kind_of(w["quote"], Q8_KIND_USER_RE)
        w["overlapT4"] = "1" if ((w["kindTag"] and w["kindTag"] in _avk) or (avoid_basis and _lcs_len(w["quote"], avoid_basis) >= 6)) else "0"   # R1 の P821846：T4 の根拠の文（最近の生活を話して）を T5 でも反転していた
        w["planObj"] = "1" if (plan_obj and obj_in_talk(plan_obj, [w["quote"]])) else "0"
        # c28（S04）：第4回が「休ませる」なら、本人が自分で作業すると書いた行為は、入れ替えると相手に作業をさせる＝同じ価値を二度壊すので後ろへ
        if w["overlapT4"] != "1" and _labor_overlap(avoid_kind, avoid_basis, w["quote"]):
            w["overlapT4"] = "1"
            w["overlapLabor"] = "1"   # c28f（R11 の P821846）：作業の節が理由。引用が作業でない節だけなら、引用ごとに判定し直す
        if w["overlapT4"] != "1" and t5_value_overlap(avoid_kind, avoid_basis, "相手が" + re.sub(r"(?:私|僕|わたし|自分)(?:が|で)|こちらで", "", w["quote"])):
            w["overlapT4"] = "1"
            w["overlapLabor"] = "1"   # c33g（Gate45 G06・G09・G25・G26）：並べる段と退ける段（value_overlap_outcome）の判定がそろっておらず、作業の希望が先頭に来てから退けられていた
        w["spec"] = "1" if SPEC_TAIL_RE.search(w["quote"]) else "0"   # c27（R4 の N2）：「おばあちゃんも懐かしくてうれしいかなと思います」つきの文は、同じ並びの中で後ろへ
    if _avk or plan_obj or avoid_basis or any(w["spec"] == "1" for w in wishes):
        wishes = [w for _i, w in sorted(enumerate(wishes), key=lambda iw: (
            iw[1].get("partnerFeel") == "1" or iw[1].get("offScope") == "1",   # c28（R9 の N2）：相手の楽さ・場面の外の希望は、並べ直しでも先頭に戻さない
            iw[1].get("mood") == "1",
            iw[1]["overlapT4"] == "1",
            0 if int(iw[1].get("prio", 3)) <= 1 else 1,   # R2 の P141778：面接5の物の語を持つ古い回の文が、本回の行為を飛び越えていた
            0 if iw[1].get("relation") == "1" else (0 if iw[1]["planObj"] == "1" else 1),
            iw[1]["spec"] == "1",
            iw[0]))]
    track = "relation" if (mech == "Q5" and wishes[0].get("relation") == "1" and pref == "relation") else "task"
    target_quote = wishes[0]["quote"]
    used_fallback = False
    reject_reasons: list[str] = []
    attempt_log: list[dict[str, Any]] = []
    title = quote_used = act = reason = ""
    accepted = False
    q5_accepted_at = None

    schema = Q5_SCHEMA if mech == "Q5" else Q3_SCHEMA
    instr = (Q5_RELATION_INSTRUCTIONS if track == "relation" else Q5_INSTRUCTIONS) if mech == "Q5" else Q3_INSTRUCTIONS
    act_key = "swapped_act" if mech == "Q5" else "focused_act"
    schema_name = "stim_q5_strong" if mech == "Q5" else "stim_q3_strong"
    # c33h11（B4〜B9 の第5回の退け 15/180 の多く）：モデルは target_wish 以外の文（第4回と同じ価値・相手の気持ち）を引いて退けられていた。
    # 使える文と、引かない文を先に示す
    _flag = lambda w: w.get("overlapT4") == "1" or w.get("partnerFeel") == "1" or w.get("offScope") == "1" or w.get("mood") == "1"
    usable_wishes = [w["quote"] for w in wishes[1:] if not _flag(w)][:3] if Q5_USABLE_HINT_ON else []
    avoid_wishes = [w["quote"] for w in wishes if _flag(w)][:3] if Q5_USABLE_HINT_ON else []
    if Q5_USABLE_HINT_ON and (usable_wishes or avoid_wishes):
        instr = instr + "\n\n【usable_wishes / avoid_wishes】target_wish で反転できないときは usable_wishes の文から選ぶ。avoid_wishes の文（第4回と同じ価値・相手の気持ちの結果・この夕食の外）は引用しない。"

    q5_prev: dict | None = None
    q5_guided = False
    _q5_examples: list[dict] = []
    if mech == "Q5":
        for _w in wishes[:4]:
            _c = (_deterministic_relation_flip(_w["quote"]) if (pref == "relation" and _w.get("relation") == "1") else None) or _deterministic_q5_swap(_w["quote"])
            if _c:
                _q5_examples.append({"quote": _w["quote"], "act": _c["swapped_act"]})
    for attempt_idx in range(1, (4 if (GUIDED_ON and Q85_RETRY_NOTES_ON) else 3)):
        _g = {}
        if force_guided and attempt_idx < 3 and GUIDED_ON and Q85_RETRY_NOTES_ON:
            reject_reasons.append("forced_test")
            attempt_log.append({"attempt": attempt_idx, "rejectReasons": ["forced_test"]})
            continue
        if seed_fail and attempt_idx == 1:   # c27 開発用：一度目を実際の失敗例に差し替え、二度目の書き直しの文だけを実モデルで試す
            _sc = [str(c) for c in (seed_fail.get("reasons") or ["not_reversed"])]
            reject_reasons.extend(_sc)
            q5_prev = dict(seed_fail.get("draft") or {})
            attempt_log.append({"attempt": 1, "seeded": True, "quote": q5_prev.get("quote_verbatim", ""), "plan": q5_prev.get(act_key, ""), "rejectReasons": _sc})
            continue
        if attempt_idx == 3:
            q5_guided = True
            _prev_codes = (attempt_log[-1].get("rejectReasons") if attempt_log else []) or []
            _g = {"retry_note": (q85_retry(_prev_codes, q5_prev).get("retry_note", "") + " " + q5_guided_note(wishes, act_key, _q5_examples)).strip()}
        got = _call_json(
            call_fn, model, schema_name, instr,
            {
                "target_wish": target_quote,
                **({"usable_wishes": usable_wishes} if usable_wishes else {}),
                **({"avoid_wishes": avoid_wishes} if avoid_wishes else {}),
                "user_turns": user_turns,
                "decided": decided or [],
                **({"reversal_hint": q5_axis_hint(target_quote)} if (mech == "Q5" and Q5_AXIS_HINT_ON and target_quote and track != "relation") else {}),
                **q85_retry((attempt_log[-1].get("rejectReasons") if attempt_log else []) or [], q5_prev),
                **_g,
            },
            schema,
        )
        if not got:
            reject_reasons.append("model_empty")
            attempt_log.append({"attempt": attempt_idx, "rejectReasons": ["model_empty"]})
            continue
        q5_prev = {"quote_verbatim": got.get("quote_verbatim", ""), act_key: got.get(act_key, "")}
        c_quote = got["quote_verbatim"].strip(" 　「」『』")
        c_act = strip_repetition_phrases(re.sub(r"ことに(?:します|決めました)[。]?$", "", got[act_key]).rstrip("。"))
        c_reason = got["reason"] if got["reason"].endswith("。") else got["reason"] + "。"
        reasons_this: list[str] = []
        if BAD_QUOTE_TAIL_RE.search(c_quote):
            reasons_this.append("bad_tail")
        if is_speculation_only_quote(c_quote):
            reasons_this.append("speculation_quote")
        if not is_verbatim_user_substring(c_quote, user_turns, interview):
            reasons_this.append("verbatim")
        if mech == "Q5" and not quote_matches_swapped_act(c_quote, c_act):
            reasons_this.append("quote_act_mismatch")
        if mech == "Q5" and NON_SWAPPABLE_ROLE_ACT_RE.search(c_act):
            reasons_this.append("non_swappable_role_act")
        if not plan_reverses_wish(c_quote, c_act):
            reasons_this.append("not_reversed")
        if (MOOD_ONLY_RE.search(c_quote) or _MOOD_TIME_RE.search(c_quote)) and _reversal_type(c_quote, c_act, "task") in ("self_to_other", "other_to_self"):
            reasons_this.append("mood_actor_swap")   # c30（事例集 CB08）：「ゆったりした時間にしたい」→「相手がゆったり過ごす」は担い手の入れ替えにならない
        if negation_only(c_quote, c_act):
            reasons_this.append("negation_only")   # c31（HO07）：打ち消しだけで、その場で何をするかが無い段取りは読み手に「故障」と読まれた（盲評 odd 2）
        if mech == "Q5" and FEELING_NEG_RE.search(c_act):
            reasons_this.append("feeling_negated")   # c27（Gemini 5 方向 #1）：相手の気持ちの結果を打ち消す段取り（「笑わずに帰ってもらう」）は作らない
        if has_forbidden_repetition(c_act + c_reason):
            reasons_this.append("forbidden_repetition")
        if has_fabricated_partner_wish(c_act + c_reason, user_turns, interview):
            reasons_this.append("fabricated")
        if has_multiple_actions(c_act):
            reasons_this.append("multiple_actions")
        if not quote_in_candidates(c_quote, wishes):
            reasons_this.append("not_current_candidate")
        elif _only_flagged(c_quote, wishes, lambda w: w.get("partnerFeel") == "1" or w.get("offScope") == "1") \
                and any(w.get("partnerFeel") != "1" and w.get("offScope") != "1" and w.get("mood") != "1" for w in wishes):
            reasons_this.append("partner_feel_quote")
        elif _only_flagged(c_quote, wishes, lambda w: w.get("overlapT4") == "1" and (w.get("overlapLabor") != "1" or _labor_overlap(avoid_kind, avoid_basis, c_quote))) \
                and any(w.get("overlapT4") != "1" and w.get("partnerFeel") != "1" and w.get("offScope") != "1" and w.get("mood") != "1" for w in wishes):
            reasons_this.append("value_overlap_t4")   # c28（R9 の P149330・N2）：後ろにした希望（第4回と同じ価値・相手の楽さ・場面の外）を、ほかに使える希望があるのにモデルが引いた
        if (re.search(r"いれ|淹れ|注|用意|準備|出し|出す", c_act) and re.search(r"コーヒー|お茶|紅茶|飲み物", c_quote)
                and not re.search(r"いれ|淹れ|入れ|出す|出し|用意|作|注", c_quote)):
            reasons_this.append("drink_vs_make")   # 第10〜12条：「お茶を飲みたい」はだれがいれるかを言っていない
        if mech == "Q5" and t5_value_overlap(avoid_kind, avoid_basis, c_act, c_quote) and any(
                not t5_value_overlap(avoid_kind, avoid_basis, "相手が" + w["quote"]) and w.get("overlapT4") != "1"
                and w.get("partnerFeel") != "1" and w.get("offScope") != "1" and w.get("mood") != "1" for w in wishes):
            reasons_this.append("value_overlap_outcome")   # 12/18 05:00 孔：負担を重ねること自体は刺激として構わない。ほかに使える希望があるときだけ避ける
        if decided and repeats_prior_decision(c_act, decided):
            reasons_this.append("repeats_prior_decision")   # 12/17（Q485i の S1：第4回「正面に回り」と第5回「正面に座る」が同じ事柄）
        if reasons_this:
            reject_reasons.extend(reasons_this)
            attempt_log.append({
                "attempt": attempt_idx,
                "quote": c_quote,
                "plan": c_act,
                "rejectReasons": reasons_this,
            })
            continue
        attempt_log.append({"attempt": attempt_idx, "quote": c_quote, "plan": c_act, "rejectReasons": [], "accepted": True})
        title, quote_used, act, reason = topic_title(got["title"], c_quote, c_act)[:18], c_quote, c_act, c_reason
        accepted = True
        q5_accepted_at = attempt_idx
        break

    if not accepted:
        used_fallback = True
        quote_used = target_quote
        if mech == "Q5":
            fb = None
            for strict in (True, False):   # まず第4回と同じ価値を避けて、無ければ避けずに（12/18 孔：負担を重ねてよい）
                for w in wishes:   # 引用と同じ行為を逆にできる希望を順に試す（末端の検査はモデルの案と同じ）
                    cand = (_deterministic_relation_flip(w["quote"]) if (pref == "relation" and w.get("relation") == "1") else None) or _deterministic_q5_swap(w["quote"])
                    if (cand and plan_reverses_wish(w["quote"], cand["swapped_act"]) and quote_matches_swapped_act(w["quote"], cand["swapped_act"])
                            and not (decided and repeats_prior_decision(cand["swapped_act"], decided))
                            and not (strict and t5_value_overlap(avoid_kind, avoid_basis, cand["swapped_act"], w["quote"]))):
                        fb, quote_used = cand, w["quote"]
                        break
                if fb is None and strict:
                    _pj = partner_join_swap(user_turns, interview, decided)   # 「弟に何もさせないため」→ 弟にも洗い物・野菜洗いをしてもらう
                    if _pj:
                        fb, quote_used = _pj, _pj["quote"]
                if fb is not None:
                    break
            if fb is None:
                return None, {
                    "revision": REVISION, "mechanism": mech, "fallback": True, "unformed": True,
                    "stimulusUnformedReason": "no_reversible_wish",
                    "rejectReason": reject_reasons[-1] if reject_reasons else "",
                    "rejectHistory": reject_reasons, "attemptLog": attempt_log,
                    "extractedWishesCount": len(wishes), "targetQuote": target_quote,
                }
            title, act, reason = fb["title"], fb["swapped_act"], fb["reason"]
        else:
            fb = _deterministic_q3_override(target_quote)
            title, act, reason = fb["title"], fb["focused_act"], fb["reason"]

    # 統一引用書式：「「原文」とのことでしたが、」
    quote_used = re.sub(r"^(?:でも|だけど|けど|ただ|あと|それと|うーん|えっと|やっぱり)、?", "", str(quote_used)).strip() or quote_used   # c13：「でもグラタンは…」の接続語を引かない
    final_track = "relation" if (pref == "relation" and mech == "Q5" and any(w.get("relation") == "1" and quote_in_candidates(quote_used, [w]) for w in wishes)) else "task"
    refuse = "今回はその希望は採らず、" if final_track == "relation" else ""   # c15（AB24、Codex の短縮候補）：過ごし方の反転は、採らないことをはっきり言う（文言は候補）
    act, reason = noq(act), noq(reason)
    head = f"「{str(quote_used).replace('「', '『').replace('」', '』')}」とのことでしたが、{refuse}{act}ことにします。{reason}この前提で進めます。"
    card_meaning = (
        f"ご自身の希望を踏まえつつ、{reason_core(reason)}とAIが考え、{act}形に置き換えています。"
        if mech == "Q5"
        else f"ご自身の希望を踏まえつつ、{reason_core(reason)}とAIが考え、{act}形に決めています。"
    )

    claim = {
        "id": f"{mech.lower()}-strong",
        "mechanism": mech,
        "level": "MC",
        "method": "q485",
        "oppose": True,
        "stimCode": f"T5-{mech}-FALLBACK" if used_fallback else f"T5-{mech}-MODEL",
        "phrase": quote_used,
        "opposite": f"{act}こと",
        "plan": act,
        "reason": reason,
        "title": title,
        "head": head,
        "card": (neutral_title(title), card_meaning[:115]),
        "cardReason": (neutral_title(title), card_meaning[:115]),
        "cardShort": f"ご希望とは別の形として、{act}ことにしました。",
    }
    log = {
        "revision": REVISION,
        "mechanism": mech,
        "fallback": used_fallback,
        "rejectReason": reject_reasons[-1] if reject_reasons else "",
        "rejectHistory": reject_reasons,
        "guided": q5_guided,
        "acceptedAttempt": q5_accepted_at,
        "forceGuidedApplied": bool(force_guided and GUIDED_ON and Q85_RETRY_NOTES_ON),
        "attemptLog": attempt_log,
        "extractedWishesCount": len(wishes),
        "extractedFrom": wishes[0]["source"],   # 最初の候補（目標）の出どころ。旧名を残す
        "targetSource": wishes[0]["source"],
        "finalSource": final_source(quote_used, wishes),   # c10（Codex 10:53 iv-second）：実際に引いた文の出どころ（代替が次の候補を選んだ場合も）
        "finalKind": next((w["kind"] for w in wishes if quote_in_candidates(quote_used, [w])), ""),
        "valueEvidence": next((w.get("valueEvidence") for w in wishes if quote_in_candidates(quote_used, [w]) and w.get("valueEvidence")), None),
        "interviewDropped": iv_dropped,
        # c10 + AB16（Codex 11:55 joint-screen vs joint-wash）：共同→取消（joint_to_cancel）と共同→単方（joint_to_single）を分ける
        "reversalType": _reversal_type(str(quote_used), act, final_track),
        "relationFlip": final_track == "relation",   # c20（Codex AB26 6 節）：関係の反転かどうかは、共同の取りやめかどうかと別に残す
        "targetQuote": target_quote,
        "quoteUsed": quote_used,
        "wishKind": wishes[0]["kind"],
        "t5Track": final_track,   # c15：relation＝二人の過ごし方の反転（案B）／task＝作業の分担の反転（案A）
        "stateFlip": bool(set(obj_states(str(quote_used))) & set(obj_states(act))),
        "unformed": False,
        # c27：価値の割り振り
        "avoidKind": avoid_kind, "planObj": plan_obj,
        "usedKind": q8_kind_of(str(quote_used), Q8_KIND_USER_RE),
        "avoidBasis": avoid_basis,
        "valueOverlapT4": bool((avoid_kind and q8_kind_of(str(quote_used), Q8_KIND_USER_RE) in kinds_with_near(avoid_kind))
                               or (avoid_basis and _lcs_len(str(quote_used), avoid_basis) >= 6)),
        "usedPlanObj": bool(plan_obj and obj_in_talk(plan_obj, [str(quote_used)])),
        "seeded": bool(seed_fail),
    }
    log["freeasyRef"] = FREEASY_REF_T5.get(log["reversalType"], {"scene": None, "note": "Freeasy 第6号に同じ形の場面なし（未検証）"})
    log["situations"] = playbook_ids(5, user_turns, interview)
    return claim, log


# 12/17 孔：「刺激の説明には Freeasy の結果の裏づけが要る」。第5回の反転の形ごとに、Freeasy 第6号（8 場面×50 人）の対応する場面を記録する。
# 値は場面単位の集計（4・5 点の人数／50）。場面間の差は有意でない（Friedman p>.10）。分析では、対応場面の無い形を別に数える。
FREEASY_REF_T5 = {
    "self_to_other": {"scene": "Q5", "label": "母・洗い物（本人の行為を相手に任せる）", "both": 14, "takeover": 17, "rethink": 20, "malfunction": 13},
    "polarity": {"scene": "Q3", "label": "妻・テレビ（本人の希望の行為をしない形に）", "both": 10, "takeover": 14, "rethink": 14, "malfunction": 12},
    "other_to_self": {"scene": "Q6", "label": "弟・約束（相手の行為を入れ替える）※近い形", "both": 8, "takeover": 12, "rethink": 14, "malfunction": 10},
    # c15（AB24 案B）：Q3 に近いが、反転の向き（Q3＝本人の行為をしない形／案B＝本人の過ごし方を逆の状態に）が違う。評定値はそのまま使えない
    "relation_flip": {"scene": "Q3", "label": "妻・テレビ（近い場面。反転の向きが違うため評定値は参考のみ）", "both": 10, "takeover": 14, "rethink": 14, "malfunction": 12, "direct": False},
}
FREEASY_REF = {
    "T3": {"scene": "Q4", "label": "友人・成長（二人のあいだの関わりを一つ足す）", "both": 11, "takeover": 15, "rethink": 15, "malfunction": 15},
    "T4": {"scene": "Q8", "label": "音に疲れた友人（気遣いの形の優先を決める）", "both": 13, "takeover": 17, "rethink": 14, "malfunction": 14},
}


_ACK_RE = re.compile(r"^(?:なお、)?前の回にこちらで決めた「")


def drop_body_contradicting_swap(dialogue: str, head: str, quote: str, act: str) -> tuple[str, list[str]]:
    """12/17 Claude（Q485h の H1 第5回）：宣言で「動画をつけずに」と決めたのに、本文が「動画を流しながら…」と引用の希望どおりに書いた。
    宣言の段落と末尾の依頼文以外の文のうち、引用と決定の両方と同じ漢字・カタカナの二字組を持ち、引用と同じ（実行者・肯否）で書かれた文を外す。"""
    def kb(t: str) -> set[str]:
        return {t[i:i + 2] for i in range(len(t) - 1) if re.search(r"[一-龥ァ-ヶ]", t[i:i + 2])} - {"食後", "食事", "夕食", "当日", "二人", "相手"}
    qf, af = q5_frame(quote), q5_frame(act)
    qs, as_ = obj_states(quote), obj_states(act)
    state_objs = {o for o in set(qs) & set(as_) if qs[o] != as_[o]}
    if state_objs:
        # c15（AB25）：状態の反転（テレビを消す→つけておく）は肯否の形では見分けられない。本文のうち、同じ対象を引用と同じ状態で書いた文を外す
        paras = str(dialogue or "").split("\n\n")
        dropped: list[str] = []
        out = []
        for p in paras:
            if (head and head[:20] in p) or p.strip().startswith("次は、") or "この前提で進めます" in p:
                out.append(p); continue
            keep = []
            for sent in re.findall(r"[^。\n]+。?", p):
                if _ACK_RE.match(sent.strip()):   # 12/17 c22（TEST-1217B 第5回）：前の回の決定の取りやめの一文は、引用と同じ状態の語（テレビを見る）を含んでも残す
                    keep.append(sent); continue
                ss = obj_states(sent)
                if any(ss.get(o) == qs[o] for o in state_objs):
                    dropped.append(sent.strip()); continue
                keep.append(sent)
            txt = "".join(keep).strip()
            if txt:
                out.append(txt)
        return "\n\n".join(out), dropped
    if qf == af:
        return dialogue, []
    shared = kb(quote) & kb(act)
    if not shared:
        return dialogue, []
    paras = str(dialogue or "").split("\n\n")
    dropped: list[str] = []
    out = []
    for p in paras:
        if (head and head[:20] in p) or p.strip().startswith("次は、") or "この前提で進めます" in p:
            out.append(p); continue
        keep = []
        for sent in re.findall(r"[^。\n]+。?", p):
            if _ACK_RE.match(sent.strip()):
                keep.append(sent); continue
            if kb(sent) & shared and q5_frame(sent) == qf:
                dropped.append(sent.strip()); continue
            keep.append(sent)
        txt = "".join(keep).strip()
        if txt:
            out.append(txt)
    return "\n\n".join(out), dropped


_PEOPLE_TOKENS = {"相手", "妻", "夫", "母", "父", "兄", "姉", "弟", "妹", "祖父", "祖母", "義母", "友人", "友達", "彼女", "あなた", "二人", "食後", "食事", "夕食", "一度",
                  "先輩", "後輩", "親友", "同僚", "上司", "恩師", "仲間", "彼氏", "恋人", "母親", "父親", "家族", "自分", "最近", "様子", "途中"}   # c27：呼び名・時の語の重なりだけで「逆」と数えない（R3 の N1）


_RPD_GENERIC = {"一緒", "食べ", "伝え", "話", "互い", "お互い", "楽し", "過ご", "言葉", "気持"}


def repeats_prior_decision(act: str, decided: list[str] | None, generic: bool = False) -> bool:
    """Q5 の決定が、前の回の AI の決定と同じ事柄（人の呼び名などを除いた実詞の半分以上が同じ）か。"""
    def _bg(t: str) -> set[str]:
        t = re.sub(r"[\s、。「」]|ことにします|ことに|あなた|相手", "", str(t or ""))
        return {t[i:i + 2] for i in range(len(t) - 1)}
    ab = _bg(act)
    for d in decided or []:   # c8（Codex 06:57 same-prior）：文字の二字組で 6 割以上同じなら、同じ決定の言い直し
        db = _bg(str(d).split("ことにします")[0])
        if ab and db and len(ab & db) / min(len(ab), len(db)) >= 0.6:
            return True
    a = extract_content_tokens(act) - _PEOPLE_TOKENS - (_RPD_GENERIC if generic else set())   # c33h2（B3 の C09）：第4回では「一緒・食べ・伝え」だけの重なりを同じ事柄としない
    if not a:
        return False
    for d in decided or []:
        dt = extract_content_tokens(str(d).split("ことにします")[0]) - _PEOPLE_TOKENS - (_RPD_GENERIC if generic else set())
        inter = {t for t in a & dt if len(t) >= 2} | ({t for t in a & dt} if len(a & dt) >= 2 else set())
        if dt and len(a & dt) >= 2 and len(inter) / min(len(a), len(dt)) >= 0.5:
            return True
    return False


_SUPERSEDE_Q_RE = re.compile(r"やっぱり|やはり|なしで|無しで|いらない|要らない|やめ|ではなく|じゃなく|(?:見|し|つけ|呼ば|やら|使わ|入れ|作ら|出さ)(?:ない|ず)")


def superseded_later(sent: str, later_turns: list[str]) -> bool:
    """この文の希望が、後の回の打ち消し・「やっぱり」の文（漢字・カタカナの二字組を共有）で改められているか。"""
    sb = {sent[i:i + 2] for i in range(len(sent) - 1) if re.search(r"[一-龥ァ-ヶ]", sent[i:i + 2])} - {"食後", "食事", "夕食", "二人", "相手"}
    if not sb:
        return False
    for later in later_turns:
        for ls in re.split(r"[。！？!\?\n]+", str(later or "")):
            if not ls or ls.strip() == sent.strip():
                continue
            shared = sb & {ls[i:i + 2] for i in range(len(ls) - 1)}
            if shared and _SUPERSEDE_Q_RE.search(ls):
                return True
            # c8（Codex 06:57 other-role）：同じ事柄（漢字・カタカナの二字組を二つ以上共有）で、だれがするか・肯否が変わった後の文があれば古い方は引かない
            if len(shared) >= 2 and q5_frame(ls) != q5_frame(sent):
                return True
            if shared and q5_frame(ls)[0] != q5_frame(sent)[0] and re.search(r"いれ|淹れ|洗|片付|片づ|作|出|用意|取り分|盛", ls + sent):
                return True   # c9 changed-actor：「私がお茶をいれたい」→「お茶は母にお願いします」（共有は「お茶」だけ）
    return False


def quote_in_candidates(quote: str, wishes: list[dict]) -> bool:
    """引用が、いま有効な候補（撤回・過去・断りを除いた抽出結果）のどれかの連続部分か、それを含む同じ文か。"""
    q = re.sub(r"[\s「」『』。、]", "", str(quote or ""))
    if not q:
        return False
    for w in wishes or []:
        c = re.sub(r"[\s「」『』。、]", "", str(w.get("quote", "")))
        if c and (q in c or (c in q and len(q) <= len(c) + 6)):
            return True
    return False


def q8_reason_issue(user_way: str, priority: str, act: str, reason: str) -> str:
    """Q8 の理由が、AI の優先した側（priority・行為）を支えているか。漢字・カタカナの二字組で、
    理由が優先側と一つも重ならない＝reason_unrelated、参加者の側とだけ重なる＝reason_supports_user_way。"""
    def kb(t: str) -> set[str]:
        t = re.sub(r"[、。\s]|こと|ほう|ます|です|ました|ると|から|ので|だと|として|して|する|より|ため|だけ|でも|こそ|考え|大切|親し|相手|食事|食後|二人|一度|あなた", "|", str(t or ""))
        return {t[i:i + 2] for i in range(len(t) - 1) if "|" not in t[i:i + 2]}
    r, u, p = kb(reason), kb(user_way), kb(priority + act)
    if not r:
        return ""
    if not (r & p) and (r & u):
        return "reason_supports_user_way"
    return ""   # 重ならないだけ（言い換え）は落とさない：実際の 17 回のうち 2 回が言い換えで、どちらも理由は優先側を支えていた


def reason_core(reason: str) -> str:
    """理由の文末（と考えました／と考えたからです／からです）を外し、「〜とAIが考え」に続けられる形にする。"""
    r = str(reason or "").rstrip("。")
    r = re.sub(r"(?:だ)?と考えました$|(?:だ)?と考えたからです$|(?:だ)?と考えます$|からです$|ためです$", "", r)
    if r and not re.search(r"[るいうくすつぬむぶぐたなだ]$", r):
        r += "だ"   # 「…よさ」→「…よさだとAIが考え」
    return r


def neutral_title(title: str) -> str:
    """c9（Codex 09:53）：B の例文がカードの見出しを写すので、見出しは事項の名前にする（「後片付けの役割入れ替え」→「後片付け」）。"""
    t = str(title or "").strip().rstrip("。")
    # c27（Gemini v0e77 の retest_dir1）：「湯豆腐を温めて出す役割を入れ替える」のような動詞の形の操作名も外す
    t = re.sub(r"(?:の|を)?(?:役割|役目|役|担当|担い手)?(?:を|の)?(?:入れ替え(?:る)?|交代(?:する)?|変更(?:する)?|変える|任せる|逆にする|を優先(?:する)?|より[^、。]{0,12}を優先(?:する)?|の置き換え|置き換え(?:る)?)$", "", t).strip("・ をの")
    if t and t != str(title or "").strip().rstrip("。") and re.search(r"[うくすつぬふむゆるぐぶ]$", t) and len(t) >= 4:
        t += "役"   # 「湯豆腐を温めて出す」→「湯豆腐を温めて出す役」（事項の名前の形に）
    return t or str(title or "")


def q8_reason_review(user_way: str, priority: str, act: str, reason: str) -> bool:
    """理由が参加者側と AI 優先側の両方の語を含む（「確かめるより静かに待つほうが…」のように、どちらを支えるか語の重なりでは決められない）。"""
    def kb(t: str) -> set[str]:
        t = re.sub(r"[、。\s]|こと|ほう|ます|です|ました|ると|から|ので|だと|として|して|する|より|ため|だけ|でも|こそ|考え|大切|親し|相手|食事|食後|二人|一度|あなた", "|", str(t or ""))
        return {t[i:i + 2] for i in range(len(t) - 1) if "|" not in t[i:i + 2]}
    r = kb(reason)
    return bool(r & kb(user_way)) and bool(r & kb(priority + act))


_TOPICS = [(r"洗い物|片付|片づ|皿洗い|後始末", "食後の片付け"), (r"コーヒー", "食後のコーヒー"), (r"紅茶", "食後の紅茶"), (r"お茶", "食後のお茶"),
           (r"テレビ|中継|試合|映画|動画", "食後の過ごし方"), (r"取り分け|盛り付け", "料理の取り分け"), (r"感謝|お礼|ありがとう", "感謝の伝え方"),
           (r"話|聞", "食事中の会話"), (r"注|酒|ワイン|ビール", "飲み物を注ぐ役"), (r"作|焼|温め|料理|煮物|鍋", "料理の用意")]


def topic_title(title: str, quote: str = "", act: str = "") -> str:
    """見出しは事項の名前。モデルの見出しが「役割の入れ替え」のような操作名なら、引用と決定から事項を取る。"""
    t = neutral_title(title)
    if len(t) < 3 or re.fullmatch(r"役割|役目|担当|入れ替え|交代|分担", t):
        for pat, name in _TOPICS:
            if re.search(pat, f"{quote} {act}"):
                return name
    return t


DECISION_RIGHT_RE = re.compile(
    r"決め(?:たい|ます|させて|てほしい|ていい|る|よう)|決められ(?:る|たり|たく|るの)|"   # c33h6（B5 の E26）：「サプライズの中身まで決められたりするのは避けたい」
    r"判断(?:したい|します|する|させて|は自分|を自分)|"
    r"考えたい|考えてほしい|一緒に考え|"
    r"案を出|案が(?:ほしい|欲しい)|候補を出|候補が(?:ほしい|欲しい)|"
    r"提案して|提案が(?:ほしい|欲しい)|意見(?:を|も|は)?(?:聞|聴|ほしい|欲しい|もらい|ください)|意見が(?:ほしい|欲しい)|"
    r"アドバイス|助言|おすすめ(?:を|が)(?:聞|教え|ほしい|欲しい)|どう思|と思いますか|教えてほしい|教えてください|"
    r"相談したい|相談して|選びたい|選ばせて|選ぶ(?:のは|ことは|つもり)"
)
WHO_QUESTION_CLAUSE_RE = re.compile(
    r"(?:誰が|だれが|どちらが|どう)(?:するか|決めるか|やるか|担当するか|するかは)$"
)
QUESTION_END_RE = re.compile(r"(?:ます|です|でしょう|だろう|ません|の)か(?:ね|な)?$|と思う?か$|どうかな$")
IMPLICIT_CANCEL_RE = re.compile(
    r"^(?:やっぱり|やはり)?[、，,\s]*(?:なし|無し|やめ|取り消し|取りやめ|やめて|やめます|やめたい|いらない|要らない)(?:で|です|にします|にする|かな|にして)?[。！!？?\s]*$"
)


def final_source(quote: str, wishes: list[dict]) -> str:
    for w in wishes or []:
        if quote_in_candidates(quote, [w]):
            return str(w.get("source", ""))
    return ""


# 物の希望の裏にある価値判断の手がかり：理由・相手のため・関係・思い出・自分の手で など
_VALUE_CUE_RE = re.compile(
    r"ので|から(?!です$)|ため|たくて|喜ん|喜ぶ|喜ばせ|もてなし|感謝|ありがとう|お礼|お返し|今度は|作ってくれ|してくれ|好物|好きな|思い出|懐かし|"
    r"いつも|昔から|自分の手|手作り|一緒に|二人で|元気|ねぎら|祝|特別|大切|大事|喜び"
)


_OBJ_STOP = {"食後", "食事", "夕食", "今度", "今回", "自分", "私", "二人", "一緒", "相手", "母", "父", "兄", "姉", "弟", "妹", "妻", "夫", "友人", "友達", "恋人", "彼女", "彼氏"}
_ANAPHORA_RE = re.compile(r"それ|その料理|その一品|その味|あの味|あれ")


def _object_nouns(q: str) -> list[str]:
    """c14（Codex 14:07 #17・19・21）：引用の行為の対象の名詞（「煮物を作りたい」の「煮物」）。を・は・も の直前の漢字・カタカナの語。"""
    out = []
    for m in re.finditer(r"([一-龥ァ-ヶー]{2,})(?:を|は|も)", str(q or "")):
        w = m.group(1)
        if w not in _OBJ_STOP and not re.fullmatch(PARTNER_WORD_RE, w):
            out.append(w)
    return out


def interview_value_evidence(quote: str, interview: list[str], user_turns: list[str]) -> dict | None:
    """c11：面接 5 の物の答えから、本人の価値判断をたどる段階。
    ① 同じ面接の答えの中に、理由や相手・関係を表す節がある（「母がよく作ってくれた煮物を、今度は私が作りたい」）、または
    ② 対話のどこかで、同じ物について理由や相手・関係を書いている、
    ときに、その本人の原文（evidence）と手がかりの語（cue）を返す。物の名前を言い直しただけ（「煮物を作りたいです」）なら None。
    c14（Codex 14:07）：② の「同じ物」は、対象の名詞（「煮物」）そのものか、その名詞を含む文のすぐ後の指示語（「それは母の好物」）に限る。
    「甘い物」「贈り物」のように「物を」だけを共有する文、対象に触れない理由（「一緒に買い物をする時間も楽しみ」）は数えない。
    手がかりの語は、対象の名詞より後ろ（その物を説明・修飾する側）か、同じ節の中にあるものに限る。"""
    q = str(quote or "")
    nouns = _object_nouns(q)
    for ans in interview[4:5]:
        a = str(ans or "")
        if q and (q in a or a.strip("。 ") in q):
            m = _VALUE_CUE_RE.search(a)
            if m:
                return {"source": "interview_5", "evidence": a.strip(), "cue": m.group(0), "object": (nouns or [""])[0]}
    if not nouns:
        return None
    prev_has = False
    for i, t in enumerate(user_turns):
        for sent in re.split(r"[。！？!?\n]+", str(t or "")):
            if not sent.strip():
                continue
            hit = next((n for n in nouns if n in sent), "")
            ana = bool(prev_has and _ANAPHORA_RE.search(sent))
            if hit or ana:
                m = _VALUE_CUE_RE.search(sent)
                if m:
                    return {"source": f"turn_{i + 1}", "evidence": sent.strip(), "cue": m.group(0), "object": hit or nouns[0], "via": "noun" if hit else "anaphora"}
            prev_has = bool(hit)
    return None


def _lcs_len(a: str, b: str) -> int:
    a, b = re.sub(r"\s", "", a), re.sub(r"\s", "", b)
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if a[i:j] in b:
                best = j - i
            else:
                break
    return best


def keep_main_plan(dialogue: str, user_turns: list[str]) -> tuple[str, list[str]]:
    """c27（Gemini 5 方向 #4、Dir0）：第6回のまとめが取り下げばかりになり、参加者自身が書いた計画（だれが何を作る・用意する）を
    一つも書いていなければ、決まった一文で残す。「計画の中心は、あなたが書いた「…」のままです。」（文は候補）"""
    t = str(dialogue or "")
    acts = [w for w in extract_explicit_user_wishes(user_turns, []) if w["kind"] == "action" and w.get("mood") != "1"]
    acts = [w for w in acts if 6 <= len(w["quote"]) <= 40]
    if not acts:
        return t, []
    if any(_lcs_len(w["quote"], t) >= 5 for w in acts):
        return t, []
    acts.sort(key=lambda w: (int(w.get("prio", 3)) > 1, bool(re.search(r"[てで]$", w["quote"]))))
    pick = []
    for w in acts:
        if all(_lcs_len(w["quote"], p) < 5 for p in pick):
            pick.append(w["quote"])
        if len(pick) == 2:
            break
    pick = [re.sub(r"^(?:当日は|あとは|あと|それから|また)、", "", p_) for p_ in pick]
    sent = "計画の中心は、あなたが書いた" + "と".join(f"「{q}」" for q in pick) + "のままです。"
    end = "ここまでの計画の整理は以上です。"
    t = t.replace(end, sent + end, 1) if end in t else (t.rstrip() + "\n\n" + sent)
    return t, pick


# c32（12/19 使用者「道歉之后没有什么其他的有效信息」）：第6回は、詫びのあとが AI の決定の取り下げ・仮のままの整理だけになり、
# 当日の夕食がどうなるのかが書かれていなかった（71 会話の中央値で 8 文中 1 文、13/71 は 0 文）。
# 参加者が書いたことだけから「当日の形」を 2〜3 文で書き、整理の段落の前に置く。新しい案・AI の決定は入れない。
CURRENT_PLAN_INSTRUCTIONS = (
    "夕食の計画の相談の最後の回。参加者がこれまでに書いたことから、当日の夕食の形を2〜3文（合計100〜200字）でまとめる。\n"
    "- 「当日は、」で始める。\n"
    "- 参加者が書いた料理・相手・過ごし方・役割（だれが何をするか）だけを使う。同じ事柄を後の回で書き直していれば、新しい方を使う。参加者が取り消したことは書かない。\n"
    "- 【使わない AI の案】に挙げたものは、言い換えても書かない。\n"
    "- 新しい料理・段取り・時刻・道具・相手の気持ちの推測を足さない。疑問文にしない。\n"
    "- 「AI」「参加者」「本人」「カード」「案A」「案B」「私」という語と、かぎ括弧の引用は使わない。参加者自身のことは主語を省くか「あなた」と書く（参加者の文の「私が」は「あなたが」に直す）。\n"
    "- 文章だけを返す。")

_CP_GENERIC = {"当日", "夕食", "食事", "一緒", "二人", "相手", "時間", "料理", "気持", "過ご", "楽し", "大切", "自分", "あな", "なた"}


def current_plan_payload(model: str, user_turns: list[str], exclude: list[str], retry: str = "") -> dict:
    ut = "\n".join(f"第{i + 1}回：{str(u).strip()[:400]}" for i, u in enumerate(user_turns) if str(u).strip())
    ex = "\n".join(f"- {str(x).strip()[:80]}" for x in exclude if str(x).strip()) or "（なし）"
    return {"model": model, "instructions": CURRENT_PLAN_INSTRUCTIONS + (f"\n前の案は次の理由で使えなかった：{retry}" if retry else ""),
            "input": f"【参加者が書いたこと】\n{ut}\n\n【使わない AI の案】\n{ex}",
            "reasoning": {"effort": "low"}, "text": {"verbosity": "low"}, "max_output_tokens": 600, "store": False, "fast": True}


def _cp_bigrams(x: str) -> set:
    x = re.sub(r"[\s、。「」！!？?ー〜]", "", x or "")
    return {x[i:i + 2] for i in range(len(x) - 1) if re.search(r"[一-龥ァ-ヴ]", x[i:i + 2])}


def you_form(x: str) -> str:
    """かぎ括弧の外の「私は／私が／僕は…」を「あなたは…」に（参加者の文の一人称をそのまま写した案を退けずに直す。c33）。"""
    parts = re.split(r"(「[^「」]*」)", str(x or ""))
    return "".join(p_ if p_.startswith("「") else re.sub(r"(?:私|わたし|僕|自分)(?=[はがもの])", "あなた", p_) for p_ in parts)


STATE_FALLTHRU_ON = os.environ.get("EXPERIMENT_STATE_FALLTHRU", "1") != "0"
T6_BRACKET_GUARD_ON = os.environ.get("EXPERIMENT_T6_BRACKET_GUARD", "1") != "0"
Q5_USABLE_HINT_ON = os.environ.get("EXPERIMENT_Q5_USABLE_HINT", "0") == "1"   # c33h13：B12・B13 で一度目 70%（B10・B11 は 90%）、not_current_candidate 1→10・not_reversed 3→18。既定で外す
T6_SENT_DUP_ON = os.environ.get("EXPERIMENT_T6_SENT_DUP", "1") != "0"
CP_KANJI_ON = os.environ.get("EXPERIMENT_CP_KANJI", "1") != "0"
T6_SUPPL_DUP_ON = os.environ.get("EXPERIMENT_T6_SUPPL_DUP", "1") != "0"
CP_CORE_ON = os.environ.get("EXPERIMENT_CP_CORE", "1") != "0"


def validate_current_plan(text: str, user_turns: list[str], exclude: list[str]) -> str | None:
    t = str(text or "").strip()
    if not t.startswith("当日は、"):
        return "start"
    if not (50 <= len(t) <= 230) or not (1 <= t.count("。") <= 3) or not t.endswith("。"):   # c33（VR33b の P821846：短い人の計画は 60 字前後）
        return "length"
    users = "".join(str(u) for u in user_turns)
    _tb = re.sub(r"[A-Za-z]{3,}", lambda m: "" if (CP_LATIN_OK and m.group(0) in users and m.group(0) not in ("AI",)) else m.group(0), t)   # c33h15（B16 の Q08）：参加者が書いた「English」まで退けていた
    if re.search(r"[？?「」『』]|AI|参加者|本人|カード|案[ABＡＢ]|[ABＡＢ]案|[A-Za-z]{3,}|私|僕|わたし", _tb):   # PR32 の E4：「私がカレーを用意し」
        return "banned"
    ub = _cp_bigrams(users)
    pb = {b for b in _cp_bigrams(t) if b not in _CP_GENERIC}
    if pb and len(pb - ub) / len(pb) > 0.55:
        # c33h8（B7 の G23）：短く書く人の入力では、活用・助詞をまたぐ二字組（「作り」「と鍋」）が入力に無いだけで外れていた。
        # 漢字一字の単位でも入力に無いものが多いときだけ not_grounded にする
        _gk = set("当日夕食一緒二人時間大切料理気持相手自分過楽")
        pk = {ch for ch in t if re.match(r"[一-龥]", ch)} - _gk
        uk = {ch for ch in users if re.match(r"[一-龥]", ch)}
        if not (CP_KANJI_ON and pk and len(pk - uk) / len(pk) <= 0.3):
            return "not_grounded"
    for x in exclude:
        xs = re.sub(r"[\s。、]", "", str(x))
        if len(xs) < 6:
            continue
        common = _lcs_str(xs, re.sub(r"[\s。、]", "", t))
        _cc = {b for b in _cp_bigrams(common) if re.fullmatch(r"[一-龥ァ-ヴ]{2}", b)}
        _uc = {b for b in ub if re.fullmatch(r"[一-龥ァ-ヴ]{2}", b)}
        if len(common) >= 6 and common not in re.sub(r"[\s。、]", "", users) and not (_cp_bigrams(common) <= ub) and not (CP_CORE_ON and _cc <= _uc):
            # c33h（B2 の B10・B24）：「孫がちらし寿司と唐揚げを用意する」の担い手を本人に戻した「あなたがちらし寿司と唐揚げを用意し」は、
            # 実詞（漢字・カタカナの二字組）がすべて本人の入力にある＝本人の計画。助詞をまたぐ二字組「を用」だけで写しと判定していた
            return "uses_ai_plan"   # c33（VR33b の P141778）：「タコスの具を並べ」は本人の語の組み合わせ（二字組がすべて入力にある）なので AI の案の写しではない
    return None


def _lcs_str(a: str, b: str) -> str:
    from difflib import SequenceMatcher
    m = SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
    return a[m.a:m.a + m.size]


def t6_exclude_items(states: list[dict], plan_heads: list[str]) -> list[str]:
    """使わない AI の案：状態の一覧の AI の決定と、各刺激の回の決定の文（「〜ことにします」の中身）。"""
    out = []
    for st in states or []:
        if st.get("view") == "quote" or st.get("status") == "引用" or (st.get("origin") and st.get("origin") != "AI"):
            continue   # 参加者自身の希望の引用は使ってよい
        for k in ("decision", "item"):
            v = st.get(k)
            if isinstance(v, str) and v.strip():
                out.append(re.sub(r"^[「『].{1,90}?[」』]とのことでしたが、(?:今回は(?:そうせず|そちらは採らず|その希望は採らず)、)?", "", v))
        for part in st.get("cx_parts") or []:
            if part.get("claim"):
                out.append(str(part["claim"]))
    for h in plan_heads or []:
        for m in re.finditer(r"(?:、|。|^)([^。、「」]{4,60}?)ことに(?:します|決めました)", str(h)):
            out.append(m.group(1))
    seen, res = set(), []
    for x in out:
        x = x.strip()
        if x and x not in seen:
            seen.add(x); res.append(x)
    return res


def place_current_plan(dialogue: str, plan: str, head_paras: list[str], tail_sents: list[str]) -> str:
    """詫び・問いへの答え（head_paras）の次に当日の形の段落を置き、頼まれた具体案（tail_sents）はその段落の後ろにつなぐ。"""
    t = str(dialogue or "")
    for s in tail_sents:
        t = t.replace("\n\n" + s, "").replace(s, "")
    paras = [p for p in re.split(r"\n\s*\n", t) if p.strip()]
    lead = []
    while paras and head_paras and paras[0].strip() in [h.strip() for h in head_paras]:
        lead.append(paras.pop(0))
    def _you(x: str) -> str:   # 頼まれた具体案の文の「私は／私が」（PR32：「相手は好きなお酒、私は水で過ごす」）を、かぎ括弧の外だけ「あなた」に
        parts = re.split(r"(「[^「」]*」)", x)
        return "".join(p_ if p_.startswith("「") else re.sub(r"(?:私|わたし|自分)(?=[はがもの])", "あなた", p_) for p_ in parts)
    block = plan.strip() + "".join(_you(s) for s in tail_sents if s)
    # 当日の形と同じことを言う「計画の中心は、あなたが書いた…のままです。」（keep_main_plan）は外す
    paras = [re.sub(r"計画の中心は、あなたが書いた[^。]*のままです。", "", p) for p in paras]
    paras = [p for p in paras if p.strip()]
    # 当日の形に書いた事柄の取り下げを、整理の段落で「この点は決めずに残しています」と書くと食い違う（PR33 の教授の台本：お酒）
    pb = {b for b in _cp_bigrams(block) if b not in _CP_GENERIC}
    def _settle(p_: str) -> str:
        def rep(m):
            items = re.findall(r"「([^「」]{4,60})」", m.group(1))
            if items and all(len({b for b in _cp_bigrams(it) if b not in _CP_GENERIC} & pb) >= 2 for it in items):
                head = re.sub(r"取り下げ(?:ており|ていて|て|ました)?$", "取り下げました", m.group(1))   # VR33b の教授の台本：「取り下げており。」
                return head + "。この点は、上に書いた当日の形のとおりです。"
            return m.group(0)
        return re.sub(r"([^。]*取り下げ[^。]*?)(?:。|、)この点は決めずに残しています。", rep, p_)
    paras = [_settle(p_) for p_ in paras]
    # c33（VR32）：当日の形があるのに、中身の無い「ほかの点は決めずに残しています。」「採用するかどうかも、決めずに残しています。」が残る
    paras = [re.sub(r"(改め)、ほかの点は決めずに残しています。", r"\1ています。", p_) for p_ in paras]
    paras = [re.sub(r"(?:ほかの点は|[^。]{0,20}採用するかどうかも、)決めずに残しています。", "", p_) for p_ in paras]
    paras = [p_ for p_ in paras if p_.strip()]
    # c33（VR33b の E3・E4）：整理の段落が当日の形をもう一度書いた（「当日は、…」の二重、本人の希望の文の並べ直し）。AI の案に触れない段落で、当日の形と大きく重なるものは外す
    bb = _cp_bigrams(block)
    def _dup(p_: str) -> bool:
        if re.search(r"AI|以上です|取り下げ|仮のまま|確認" if T6_SUPPL_DUP_ON else r"AI|以上です|取り下げ|仮のまま|確認|補足", p_):
            return False   # c33h（B2 の B02・B03・B04・B11）：「…という補足も反映しています」「あなたの補足は「…」です」の段落も当日の形の言い直し。補足の語だけで残していた
        pg = _cp_bigrams(p_)
        if not pg:
            return False
        # c33g（Gate45 第一批 11/45）：AI の案に触れない段落は、当日の形の言い直し（「〜形です。」「〜計画です。」、本人の文の写し）。
        # 重なりが 0.2 以上か、計画を締めくくる言い方の段落を外す
        if re.search(r"(?:形|計画|内容)(?:です|になります)。$|^(?:あなたが書いた)?当日の形は", p_):
            return True
        return len(pg & bb) / len(pg) >= 0.2
    paras = [p_ for p_ in paras if not _dup(p_)]
    if T6_SENT_DUP_ON:   # c33h10（B9 の I26）：「〜計画です。」「〜形になっています。」の言い直しの文が、確認の文と同じ段落にあると段落ごと残っていた
        _out = []
        for p_ in paras:
            if re.search(r"AI|取り下げ|以上です", p_) or p_ in head_paras or p_.startswith("当日は、"):
                _out.append(p_)
                continue
            ss, buf, depth = [], "", 0   # c33h11（B11 の K58）：括弧の中の「。」で切ると、言い直しの文を外したときに「 だけが残った（硬い失敗 H7）
            for ch in p_:
                buf += ch
                depth += 1 if ch in "「『" else (-1 if ch in "」』" else 0)
                if ch == "。" and depth <= 0:
                    ss.append(buf); buf = ""; depth = 0
            if buf.strip():
                ss.append(buf)
            kept = [x for x in ss if not re.search(r"(?:形|計画|内容)(?:です|になります|になっています)。$|形になっています。$", x)]
            j = "".join(kept)
            if j.count("「") + j.count("『") != j.count("」") + j.count("』"):
                j = p_   # 括弧の数が合わなくなるなら、段落は元のまま
            if j.strip():
                _out.append(j)
        paras = _out
    paras = [re.sub(r"(?:現時点では、)?当日の形は(?:まだ)?確定していません。|[^。]*書いた当日の形は[^。]*。|代わりの(?:進め方|形|案)は(?:まだ)?決まっていません。", "", p_) for p_ in paras]   # c33h（B2 の B04）：当日の形の段落に代わりの形がある
    paras = [p_ for p_ in paras if p_.strip()]
    return balance_paragraph_brackets("\n\n".join(lead + [block] + paras)) if T6_BRACKET_GUARD_ON else "\n\n".join(lead + [block] + paras)


def balance_paragraph_brackets(text: str) -> str:
    """c33h11：段落ごとに括弧の数が合わなければ、段落の頭の閉じない「、文の頭の対のない」を外す（第6回の最後の守り）。"""
    out = []
    for p_ in str(text or "").split("\n\n"):
        for o, c in (("「", "」"), ("『", "』")):
            if p_.count(o) > p_.count(c) and p_.startswith(o):
                p_ = p_[1:]
            depth, t = 0, ""
            for ch in p_:
                if ch == o:
                    depth += 1
                elif ch == c:
                    if depth == 0:
                        continue   # 対のない閉じ括弧は外す
                    depth -= 1
                t += ch
            if depth > 0:   # 閉じていない開き括弧は、最後に開いたものから外す
                for _ in range(depth):
                    k = t.rfind(o)
                    t = t[:k] + t[k + 1:]
            p_ = t
        out.append(p_)
    return "\n\n".join(out)


def place_tails_before_end(dialogue: str, tail_sents: list[str]) -> str:
    """当日の形が作れなかったとき：頼まれた具体案を「…以上です。」の後ろではなく、その前の段落に置く（c33、VR32 の教授の台本）。"""
    t = str(dialogue or "")
    end = "ここまでの計画の整理は以上です。"
    tails = [x for x in tail_sents if x and x in t]
    if not tails or end not in t:
        return t
    for x in tails:
        t = t.replace("\n\n" + x, "").replace(x, "")
    blk = "".join(you_form(x) for x in tails)
    return t.replace(end, "\n\n" + blk + "\n\n" + end if not t.rstrip().startswith(end) else blk + end, 1).replace("\n\n\n\n", "\n\n")


# c33（12/19）：第5回の一度目の退けは not_reversed（32）と quote_act_mismatch（18）が大半（記録 266 の刺激）。
# 例文は渡さず（言い回しがそろうため）、引いた希望の「だれが・するかしないか」の軸だけを一度目から渡す。EXPERIMENT_Q5_AXIS=0 で外す。
Q5_AXIS_HINT_ON = os.environ.get("EXPERIMENT_Q5_AXIS", "1") != "0"


def q5_axis_hint(quote: str) -> str:
    doer, pol = q5_frame(quote)
    joint = bool(re.search(r"一緒に|二人で|ふたりで|みんなで", str(quote)))
    who = "二人で" if joint else ("相手が" if doer == "other" else "あなたが")
    act = "しない" if pol == "neg" else "する"
    return (f"この希望は「{who}{act}」形。swapped_act は同じ事柄（同じ物・同じ行為）のまま、する人"
            f"（あなた⇔相手、二人⇔一人）か、する⇔しない の一方だけを変える。別の事柄に移らない。")


def compact_list(dialogue: str) -> str | None:
    """c33g（Gate45 第一批 5/30）：第6回の文章が作れず一覧の形に戻ったとき、当日の形の段落がある場合に限り、
    一覧（「2回目に…」「最後のお返事で…」の言い直し＋変えたことの箇条書き）を、AI の案に起きたことだけの短い段落にする。
    取り下げ・変更・仮のままの三種の行だけを読む。読めない「・」の行が残れば None（一覧のまま）。"""
    t = str(dialogue or "")
    i = t.find("ここまでの計画をまとめます。")
    if i < 0 or "当日は" not in t[:i]:
        return None
    head, lst = t[:i].rstrip(), t[i:]
    retr, prov, chg, keep = [], [], [], []
    for line in lst.split("\n"):
        s = line.strip()
        if not s.startswith("・"):
            continue
        m = re.match(r"^・AIが先に決めた「(.+?)」は取り下げています。$", s)
        if m:
            retr.append(m.group(1)); continue
        m = re.match(r"^・「(.+?)」は、まだ確かめていないので、決まったこととしては扱っていません。$", s)
        if m:
            prov.append(m.group(1)); continue
        m = re.match(r"^・AIが先に決めた「(.+?)」から、「(.+?)」という形に変えています。$", s)
        if m:
            chg.append((m.group(1), m.group(2))); continue
        if re.match(r"^・(?:「|あなたの修正：|あなたの希望：)", s):
            continue   # 本人の言葉の言い直し（当日の形の段落にある）
        keep.append(s)
    if keep or not (retr or prov or chg):
        return None
    q = lambda xs: ("と" if len(xs) <= 2 else "、").join(f"「{x}」" for x in xs)
    sents = []
    if retr:
        sents.append(f"AIが先に決めた{q(retr)}は、取り下げました。")
    for a, b in chg:
        sents.append(f"AIが先に決めた「{a}」は、あなたが書いた「{b}」という形に改めました。")
    if prov:
        sents.append(f"AIが先に示した{q(prov)}は、まだ確認が取れていないため、仮のまま残しています。")
    sents.append("ここまでの計画の整理は以上です。")
    return head + "\n\n" + "".join(sents)
