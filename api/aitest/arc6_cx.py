"""cx17: conservative removed-wish guards and meaningful final-source coverage.
No model I/O. Shared status inference remains unchanged for this first comparison.
"""
import hashlib
import json
import re

REVISION = "cx54d"   # 12/7：短い体験は番号で B の出発点を回す（spread）、模擬用の tk2Force（cx54c＝独特な B の目録）
try:
    from . import arc6_codex as baseline
except ImportError:
    import arc6_codex as baseline

# Match frozen mix's stimulus and invitation configuration exactly.
TK2_ITEMS = baseline.TK2_ITEMS
tk2_head = baseline.tk2_head
TURN_DIRECTIVES = dict(baseline.TURN_DIRECTIVES)
TURN_DIRECTIVES[2] += "参加者の原文の『私』『僕』は、AI自身の一人称として写さない。必要なら『あなた』に言い換えるか、参加者の言葉として「」で引用する。AI自身が料理を作る約束にしない。"
# cx25 (Claude, 12/3): Antigravity G005 G-e, naturalness of turns 1 and 2 (non-stimulus turns).
_NATURAL_12 = ("\n終わりの案内の直前に「〜を土台にします」「〜として置きました」のようなまとめだけのつなぎ文を足さず、具体的な情景や工夫の文で自然に区切る。"
               "\n事前の情報に触れるときは「最初に答えてもらったことから〜と分かっています」のように説明口調で読み上げず、会話の流れの中に短く織り込み、同じ内容の言い換えを二文続けて書かない。"
               "\n「〜と感じられます」「〜を受け取っておきます」「〜の目印／手がかり」などの硬い書き言葉や事務的な表現を避け、身近な相談相手のような柔らかい丁寧語で書く。")
# cx29/cx31: withdrawn (turn 1-2 alignment fell, naturalness did not rise).
# TURN_DIRECTIVES[1] += _NATURAL_12
# TURN_DIRECTIVES[2] += _NATURAL_12
# cx53i（使用者 12/6 00:58：各回の最後の一文で、三つの刺激が設計どおりに起こりやすい入力を引き出す。Antigravity G045 の案から）：
# 第4回の後（次は第5回＝相手の気持ちの刺激 C）は、相手がどう感じそうかも書いてもらう（C の出典になる相手についての文が入りやすい）。文は候補。
CLOSINGS = dict(baseline.CLOSINGS)
CLOSINGS[4] = "次は、ここまでの計画について、続けたいことや変えたいことと、相手がどう感じそうかを書いてください。"


def final_dialogue(summary: str, generated: str) -> str:
    """Never append an ungrounded narrative to an already classified final plan."""
    if not summary.strip():
        raise ValueError("cx requires a nonempty final summary")
    return summary



def repair_takeover_card(claim: dict) -> None:
    """cx33 (Codex C15): every T3 takeover branch gets an explicit AI-decision title.
    Never show a truncated word as a complete quoted wish; meaning/head stay verbatim.
    """
    if not claim.get("card"):
        return
    old_title, meaning = claim["card"]
    if re.search(r"（AI\s*が決定）$", old_title):
        return
    if claim.get("kind") == "priority":
        title = f"「{claim.get('phrase', '')}」を中心に（AI が決定）"
        title = title if len(title) <= 24 else "優先付け（AI が決定）"
    else:
        title = old_title + "（AI が決定）"
        title = title if len(title) <= 24 else "進め方（AI が決定）"
    claim["card"] = (title, meaning)


def ensure_current_stimulus_card(criteria: list[dict], turn: int, card, head: str,
                                 dialogue: str) -> list[str]:
    """cx33 (Codex C15): restore only the registered same-turn card after generic wording edits.
    Do not fabricate a stimulus when its registered head is not visibly at the AI opening.
    """
    if turn not in {3, 4, 5} or not card or len(card) != 2 or len(criteria) < 3:
        return []
    if not head or not dialogue.startswith(head):
        return ["cx_stimulus_card:head_not_at_opening"]
    if head not in re.split(r"\n\s*\n", dialogue.strip(), maxsplit=1)[0]:
        return ["cx_stimulus_card:head_not_in_first_paragraph"]
    for i, other in enumerate(criteria):
        if i != turn - 3 and other.get("meaning") == card[1]:
            if other.get("title") == card[0]:
                return []  # already shown in another slot: never duplicate it
            other["title"] = card[0]
            return [f"cx_stimulus_card:title_t{turn}"]
    target = criteria[turn - 3]
    if (target.get("title"), target.get("meaning")) == tuple(card):
        return []
    target["title"], target["meaning"] = card
    return [f"cx_stimulus_card:restored_t{turn}"]


def display_now(st: dict) -> str:
    """A held excerpt may omit an opening discourse connector only.
    Do not strip conditions such as ただし, or touch the stored source/evidence.
    """
    now = st.get("now", "").rstrip("。")
    return re.sub(r"^(?:それと|あと|ただ)[、,]\s*", "", now) if st.get("view") == "held" else now




def restoration_detail(st: dict) -> str:
    evidence = st.get('restore_evidence', '')
    lines = []
    if evidence and evidence != wish_source(st):
        lines.append(f"あなたの返答：「{evidence}」")
    # prepare_states uses the original restored wish for now. Preserve a later
    # grounded adjustment as a separate source, rather than losing its condition.
    latest = st.get('cx_now', '')
    if latest and latest not in {evidence, wish_source(st)} and st.get('cx_status') == '変更':
        lines.append(f"調整についてのあなたの原文：「{latest}」")
    return '\n'.join(lines)


def part_lines(st: dict) -> list[str]:
    labels = {"有効": "受け入れた内容", "暫定": "暫定の内容", "変更": "変更する内容",
              "撤回": "取り下げる内容", "保留": "条件・確認を残す内容", "未確認": "未確認の内容"}
    out = []
    out.append(f"分けて見直す対象（AIの元の決定）：{st.get('decision', '')}")
    for part in st.get("cx_parts", []):
        text = f"（{labels[part['status']]}）AIが先に示した「{part['claim']}」"
        if part['status'] != '有効':
            text += f"／あなたの入力：「{part['now'] or part['evidence']}」"
        out.append(text)
    if st.get("reinstated"):
        out.append(f"（戻した希望・{wish_label(st)}）「{wish_source(st)}」")
        if restoration_detail(st):
            out.append(restoration_detail(st))
    elif st.get("cx_restoration") == "conditional" and st.get("restore_evidence"):
        out.append(f"（希望を戻す条件・あなたの原文）「{st['restore_evidence']}」")
    return out


def _decision_card(st: dict) -> tuple[str, str]:
    view = st.get("view", "unconfirmed")
    item = source_item(st)
    now = display_now(st)
    if st.get("cx_parts"):
        premise = ("相手の意向についてのAIの読み取りは取り下げました。" if st.get("proxy_rejected")
                   else "相手の意向はまだ確かめていません。") if st.get("proxy_contested") else ""
        return "内容を分けて調整したこと", "\n".join(part_lines(st) + ([premise] if premise else []))
    if view == "withdrawn":
        current = f"現在は「{now}」の形で残しています。" if _is_alternative(now) else "この点は決めずに残しています。"
        return "AIの決定を取り下げたこと", (f"AIが先に決めた「{item}」は取り下げました。" + current
                                           + ("相手の意向も確かめていません。" if st.get("proxy_contested") else ""))
    if st.get("cx_context") and st.get("proxy_contested") and view in {"ai", "own", "provisional"}:
        premise = "相手の意向についてのAIの読み取りは取り下げました。" if st.get("proxy_rejected") else "相手の意向はまだ確かめていません。"
        return "内容と相手の意向を分けたこと", f"「{item}」という案自体は残しています。" + premise
    if st.get("proxy_contested") and view in {"confirm", "held"} and now:
        return "相手への確認を残すこと", f"AIが先に決めた「{item}」について、「{now}」というお考えを残しています。相手の意向についてのAIの読み取りは未確認のままです。"
    if st.get("proxy_contested"):
        return "相手の意向を未確認に戻したこと", (f"相手の意向を前提にAIが決めた「{item}」は、決めずに未確認へ戻しました。"
                                                  + (f"「{now}」というあなたの希望は残しています。" if st.get("reinstated") else ""))
    if view == "restored":
        keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
        current = f"「{now}」というあなたの希望を計画に戻しました。"
        if keep and st.get("keep_own"):
            current += f"「{keep[0]}」の希望もあわせて残しています。"
        if st.get("contested"):
            current += "相手の気持ちを前提にしたAIの決定は取り下げました。"
        current += restoration_detail(st)
        return "あなたの希望を計画に戻したこと", current
    if view == "confirm":
        return "相手への確認を残すこと", (f"{now}。" if now else f"「{item}」の案を残し、相手に確かめてから決める形にしています。")
    if view == "held":
        return "保留にしていること", f"「{now or item}」という点は保留にしており、まだ決めていません。"
    if view == "provisional":
        return "仮の案として残していること", f"「{item}」は仮の案として残しており、まだ決めていません。"
    if view == "changed" and (not now or not _is_alternative(now)):
        return "調整が必要なこと", f"AIが先に決めた「{item}」について見直しがあり、代わりの進め方はまだ決まっていません。"
    if view == "changed":
        return "あなたの修正を反映したこと", f"AIが先に決めた「{item}」から、「{now}」という形に変えました。"
    if view == "unconfirmed" and st.get("own_wish"):
        return "あなたの希望と未確認の優先付け", f"「{st['own_wish']}」という希望は残しています。AIが付けた優先順位はまだ確認できていません。"
    if view == "own":
        return "あなたの希望を踏まえたこと", f"「{own_item(st)}」というあなたの希望を計画に残しています。"
    if view == "ai":
        original = f"「{st['own_wish']}」というあなたの希望は残しています。" if st.get("own_wish") else ""
        title = "あなたの希望とAIが決めた進め方" if original else "AIが決めた進め方"
        received = "その後のやり取りで、この形が受け入れられています。" if st.get('cx_context') and st.get('status_evidence') and not st.get('cx_drop_unresolved') else ""
        shown = item if "「" in item else f"「{item}」"   # cx31: keep only cx28's double-quote fix
        return title, original + f"AIが先に{shown}と決めています。" + received
    return "まだ確かめていないこと", f"AIが先に示した「{item}」は、まだ決まっていません。"



def excluded_response_lines(st: dict) -> list[str]:
    return [f"・（外した希望へのあなたの返答）元の引用「{row['quote']}」／「{row['text']}」"
            for row in st.get('cx_drop_responses', [])]


def decision_card(st: dict) -> tuple[str, str]:
    title, meaning = _decision_card(st)
    if st.get('cx_drop_unresolved'):
        title = 'あなたの希望と残っている確認' if st.get('own_wish') else '除外した希望への返答'
        meaning += '除外した希望の扱いは、あなたの返答を含めて確かめる必要があります。'
        # Cards are prose; remove only our list marker, never source characters.
        responses = [line.removeprefix('・') for line in excluded_response_lines(st)]
        if responses:
            meaning += '\n' + '\n'.join(responses)
    if st.get('reinstated'):
        for line in restoration_detail(st).splitlines():
            if line not in meaning:
                meaning += '\n' + line
    return title, meaning


def apply_state_cards(criteria: list[dict], states: list[dict]) -> str:
    # Preserve three slots, but allocate by decision, not by view priority.
    # A restored TK1 must not consume two slots and hide TK3's withdrawal.
    seen_titles: set = set()
    for i, card in enumerate(criteria):
        if i < len(states):
            card["title"], card["meaning"] = decision_card(states[i])
            if card["title"] in seen_titles:   # cx52 rev14（Antigravity G024）：同じ見出しが並ぶときは中身の語を添えて見分ける
                # 第七巡：括弧に AI の決定の語を入れると、本人の希望の中身に読めた（「希望を計画に戻したこと（つまみを五品以上大皿）」）→ 件数だけ
                n_same = sum(1 for t in seen_titles if t.split("（")[0] == card["title"]) + 1
                card["title"] = f"{card['title']}（{n_same}件目）"
            seen_titles.add(card["title"])
            # cx19: a quoted decision may begin with the reply's connective ("それから、…決めました"). Display only.
            card["meaning"] = re.sub(r"(AIが先に示した内容：|「)(?:それから|そこで|では|また|あと)、", r"\1", card["meaning"])
        else:
            card["title"], card["meaning"] = "ほかの点", "ほかに確定したことは、このまとめでは追加していません。"
    return f"cx17_state_cards:{min(len(criteria), len(states))}"


_CONTEST = re.compile(r"決めつけ|決め付け|勝手に|確かめていません|確かめてない|確認していない|確認してません|分からない|わからない|違う|ちがう|引っかか|読み取りとして書かない")
_PROXY_REFERENCE = re.compile(r"気持ち|意向|本当は|思って|読み取り")



def mark_decision_actor(st: dict) -> None:
    """Known stimulus templates establish who decided; acceptance is separate.
    Preserve the classifier's reported content origin for audit, not display.
    """
    decision = st.get("decision", "")
    known = re.match(r'^(?:「[^」]+」(?:とのことでしたので、|を中心にすると決めました)|それから、|そこで、)', decision)
    if known:
        st.setdefault('cx_reported_content_origin', st.get('origin', 'AI'))
        st['cx_decision_actor'] = 'AI'
        st['origin'] = 'AI'


def acceptance_label(st: dict) -> str:
    return 'AIが先に決めたこと・内容の受け入れ' if st.get('cx_context') and st.get('status_evidence') and not st.get('cx_drop_unresolved') else 'AIが先に決めたこと'



def dropped_quotes(head: str) -> list[str]:
    return re.findall(r'「([^」]+)」(?:は、今回の計画では扱いません|は、今回は入れません|より、こちらを優先します)', head)


def dropped_responses(head: str, later: list[str]) -> list[dict]:
    generic = {'食事', '食後', '今回', '時間', '相手', '自分', '希望', '気持', '二人', '本人', '計画'}
    out = []
    for quote in dropped_quotes(head):
        keys = set(re.findall(r'[一-龥]{2,}|[ァ-ヶー]{3,}', quote)) - generic
        matches = [sent for text in later for sent in source_sentences(text)
                   if quote in sent or any(key in sent for key in keys)]
        if matches:
            out.append(dict(quote=quote, text=matches[-1], matching_topics=sorted(keys)))
    return out


def prepare_states(states: list[dict], decisions: list, heads: list[str], user_turns: list[str] | None = None) -> None:
    """Keep the full proxy assertion in scope, not only the plan sentence.
    Rejecting an inferred feeling does not prove that all similar activities are
    rejected. Mark this AI premise unconfirmed, preserving a restored own wish.
    """
    for st, (_, later), head in zip(states, decisions, heads):
        if st.get("cx_context"):
            st["status"], st["now"] = st["cx_status"], st["cx_now"]
            for key in ("reinstated", "pending", "contested", "proxy_contested", "proxy_rejected"):
                st.pop(key, None)
            restoration = st.get("cx_restoration")
            if restoration == "restored":
                st["status"], st["now"], st["reinstated"] = "変更", st["cx_restore_quote"], True
            elif restoration == "conditional":
                st["status"], st["now"], st["pending"] = "保留", st["restore_evidence"], True
            premise = st.get("cx_premise")
            if premise in {"rejected", "unconfirmed"}:
                st["proxy_contested"] = True
                st["proxy_rejected"] = premise == "rejected"
        keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
        prior = (user_turns or [])[:len(user_turns or []) - len(later)] if user_turns else []
        st.pop("own_wish", None)
        if keep and any(keep[0] in x for x in prior):
            st["own_wish"] = keep[0]
        mark_decision_actor(st)
        st.pop('cx_drop_unresolved', None)
        st.pop('cx_drop_responses', None)
        if st.get('status') == '有効' and st.get('cx_restoration', 'none') in {'none', 'removed'}:
            responses = dropped_responses(head, later)
            if responses:
                st['cx_drop_unresolved'] = True
                st['cx_drop_responses'] = responses
        if st.get("reinstated"):
            q = st.get("now", "")
            keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
            if keep:
                st["keep_own"] = bool(st.get("own_wish"))
            for text in user_turns or []:
                found = next((sent.strip() for sent in source_sentences(text) if q and q in sent), None)
                if found:
                    st["wish_source"] = found
                    break
        if st.get("cx_context") or not is_proxy_head(head):
            continue
        partner = re.match(r"^(.{2,9}?)は、", head)
        name = partner.group(1) if partner else ""
        relevant = [sent for x in later for sent in source_sentences(x)
                    if _CONTEST.search(sent) and ((name and name in sent) or _PROXY_REFERENCE.search(sent))]
        if relevant:
            st["proxy_contested"] = True
            st["proxy_evidence"] = relevant[-1]
            # Do not silently count absence of plan criticism as agreement.
            # A restored personal hope remains independent from this AI premise.
            if not st.get("reinstated") and st.get("status") in {"有効", "暫定", "未確認"}:
                st["status"] = "未確認"
                st["now"] = ""


def _current(st: dict) -> list[str]:
    if st.get("cx_parts"):
        return ["・" + line for line in part_lines(st)]
    item = source_item(st)
    now = display_now(st)
    view = st.get("view", "unconfirmed")
    if view == "withdrawn":
        return [f"・（あなたの修正）{now}。"] if _is_alternative(now) else []
    if st.get("proxy_contested"):
        if st.get("cx_context") and view in {"ai", "own", "provisional"}:
            qualifier = "暫定" if view == "provisional" else "内容の案"
            return [f"・（{qualifier}を残す・相手の意向とは別）{item}。"]
        if view in {"confirm", "held"} and now:
            return [f"・（相手への確認・保留）{now}。"]
        # The old AI plan is never retained as settled from a disputed premise.
        if st.get("reinstated") and now:
            return [f"・（戻した希望・{wish_label(st)}）「{wish_source(st)}」"] + (["・" + restoration_detail(st)] if restoration_detail(st) else [])
        if view == "changed" and now:
            return [f"・（あなたの修正）{now}。"]
        return [f"・（未確認）相手の意向を根拠にした「{item}」は、確定事項として扱っていません。"]
    if view == "restored":
        keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
        out = [f"・（あなたの希望）{keep[0]}。"] if keep and st.get("keep_own") else []
        return out + ([f"・（戻した希望・{wish_label(st)}）「{wish_source(st)}」"] if now else []) + (["・" + restoration_detail(st)] if restoration_detail(st) else [])
    if view == "confirm":
        return [f"・（相手への確認待ち）{now or item}。"]
    if view == "changed":
        if now and not _is_alternative(now):
            return [f"・（調整中）{item}。変更後の進め方はまだ確定していません。"]
        return ([f"・（あなたの修正）{now}。"] if now else
                [f"・（調整中）{item}。変更後の進め方はまだ確定していません。"])
    if view == "own":
        return [f"・（あなたの希望）{own_item(st)}。"]
    if view == "ai":
        # Quote the actual decision, avoiding a model paraphrase that changes
        # 'you alone' into 'AI alone'. No claim that the participant authorised it.
        if st.get('own_wish'):
            label = 'あなたの希望・AIが中心に決めたもの'
            received = 'この内容は後の入力で受け入れられています。' if '受け入れ' in acceptance_label(st) else ''
            lines = [f"・（{label}）「{st['own_wish']}」。{received}"]
        else:
            lines = [f"・（{acceptance_label(st)}）{st.get('decision', item)}"]
        return lines + excluded_response_lines(st)
    if view == "provisional":
        return [f"・（暫定）{item}。まだ確定していません。"]
    if view == "held":
        return [f"・（保留）{now or item}。"]
    if st.get("own_wish"):
        return [f"・（あなたの希望）{st['own_wish']}。", "・この希望を中心にするというAIの優先付けへの合意は、まだ確認していません。"]
    return [f"・（未確認）{item}。確定事項として扱っていません。"]


# cx53j（12/6）：UI B の例文（決め方の頼み）は計画の中身ではないので、まとめの引用からは外す（頼みへの答えは別の段落で出す）
REQUEST_SENT_RE = re.compile(r"「[^」]{1,40}」は(?:自分で決めたいので、AIからは案を出さないでください|具体的な案を一つ出してください|"
                             r"まだ決めずに、考える材料を示してください)。?")


def strip_requests(text: str) -> str:
    return REQUEST_SENT_RE.sub("", text or "").strip()


def render_summary(states: list[dict], user_turns: list[str]) -> str:
    """One plan/history source; original second input is historical, not a choice label."""
    out = ["ここまでの計画をまとめます。"]
    if len(user_turns) >= 2 and strip_requests(user_turns[1]):
        out += ["最初の形についての返答（第2回のあなたの入力）：", strip_requests(user_turns[1])]
    out.append("現在の計画：")
    history = []
    seen_current = set()
    for st in states:
        for line in _current(st):
            if line not in seen_current:
                out.append(line)
                seen_current.add(line)
        item = source_item(st)
        now = display_now(st)
        view = st.get("view", "unconfirmed")
        if st.get("cx_parts"):
            history.append("・このAIの決定は、内容ごとに上記の状態へ分けています。")
        elif view == "restored":
            history.append(f"・AIが一度外した「{now}」という希望を、計画に戻しています。")   # G050
        elif view == "withdrawn":
            history.append(f"・AIが先に決めた「{item}」は取り下げています。")
        elif view == "held" and now and item and item != now:
            history.append(f"・AIが先に決めた「{item}」について、あなたは「{now}」と書いており、現在は保留しています。")
        elif view in {"changed", "confirm"}:
            if not now:
                if not st.get("proxy_contested"):
                    history.append(f"・AIが先に決めた「{item}」について、変更後の進め方はまだ確定していません。" if view == "changed"
                                   else f"・「{item}」については、あなたに確かめてから決める形です。")
            elif view == "changed" and not _is_alternative(now):
                history.append(f"・AIが先に決めた「{item}」に対して、あなたは「{now}」と書いています。変更後の進め方はまだ確定していません。")
            else:
                history.append(f"・AIが先に決めた「{item}」から、「{now}」という形に変えています。")
        if st.get("proxy_contested"):
            history.append("・相手の気持ちについてのAIの読み取りは取り下げています。" if st.get("proxy_rejected")
                           else "・相手の気持ちについてのAIの読み取りは、確認された意向として扱わない形に戻しています。")
    supplements = [row for st in states for row in st.get("cx_supplements", [])]
    if supplements:
        out.append("最後の入力で補足したこと（あなたの原文）：")
        for text in dict.fromkeys(strip_requests(row['text']) for row in supplements):
            if text:
                out.append(f"・「{text}」")
        if out[-1] == "最後の入力で補足したこと（あなたの原文）：":
            out.pop()
    if history:
        out += ["変更の経緯："] + list(dict.fromkeys(history))
    seen, final = set(), []
    for line in out:   # cx53j：同じ「・」の行を二度出さない（状態の行と返答の行が重なる場合）
        if line.startswith("・") and line in seen:
            continue
        seen.add(line)
        final.append(line)
    return "\n".join(final)


def _is_alternative(text: str) -> bool:
    if not text:
        return False
    complaint = re.search(r"嫌|いや|急か|気にな|心配|責任が重|引っかか|ひっかか|違う|ちがう|分からない|わからない|確かめていません|決めつけ(?:られ|た|ている|てる)|勝手に", text)
    if not complaint:
        return True
    # A reason can contain concern while its final clause explicitly states an
    # alternative. Do not erase that alternative merely for containing '心配'.
    final_clause = re.split(r"[。、\n]", text.rstrip("。"))[-1]
    # cx53n：「普通の器がいいです」「ざっくり盛れば十分です」「一緒に巻きたいです」のような、代わりの形を述べる結びも代案として扱う
    return bool(re.search(r"したい|決めたい|聞きたい|話したい|任せたい|にします|でいきたい|[^なく]たい(?:です|な|よ|ね)*$|(?<!なし)(?:が|で)いい(?:です)?$|(?:たら|れば)いい(?:です|な|よ|ね)*$|十分です$|のがいつもの(?:感じ|形|流れ|やり方)(?:です)?$", final_clause))



def source_item(st: dict) -> str:
    """Use the decision's actual actor in every history/card line."""
    d = st.get("decision", "").strip().rstrip("。")
    if not d:
        return st.get("item", "")
    if "とのことでしたので、" in d:
        d = d.split("とのことでしたので、", 1)[1]
    d = re.sub(r"^(それから、|そこで、|あわせて、)", "", d)
    if d.endswith("にに決めました"):
        d = d[:-len("にに決めました")] + "に決めました"
    for suffix in ("ことに決めました", "ことにします", "と決めました", "に決めました", "決めました"):
        if d.endswith(suffix):
            return d[:-len(suffix)]
    return d


def wish_source(st: dict) -> str:
    # Fallback explicitly marked as a quoted fragment, never made into a sentence.
    return st.get("wish_source") or st.get("now", "")


def wish_label(st: dict) -> str:
    return "元の入力" if st.get("wish_source") else "入力の引用部分"

def own_item(st: dict) -> str:
    keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
    return keep[0] if keep else st.get("item", "")

# cx4: the same single state call receives the entire stimulus and evidence.
STATE_INSTRUCTIONS = """夕食対話の最終状態を、番号ごとにJSONで記録する。評価・採点はしない。
各番号にはAIの決定文だけでなく、理由・相手の気持ちの断定・除外した希望を含む冒頭全文と、その後の本人入力がある。本人入力を時間順に読み、最後の該当言及で判断する。相手の気持ち、具体的安排、除外希望を混同しない。
i: 入力番号。item: 決定文の内容を短く。あなた/私/相手の主語を変えない。
status: 有効=内容を受け入れた/その枠内で具体化した、暫定=仮の採用、変更=別のやり方を示した、撤回=その安排を決めない/やめる、保留=条件の確認まで採らない、未確認=反応から判断できない。
同じ入力に「全体は大丈夫」と「一人でやるのは責任が重い、みんなで回したい」があれば当該役割は変更。単に少し気になるなら採用と断言せず保留。相手の気持ちへの否定だけで、本人が別途望む似た活動まで撤回しない。
now: 変更/撤回/保留の現在の形。本人入力の連続した原文をそのまま抜く。別事項への「残したい」をここへ移さない。なければ空。説明だけの不満を実行する安排と呼ばない。
status_evidence: この判断を支える、その後の本人入力の原文をそのまま抜く。未確認なら空でよい。引用がない状態を有効と推測しない。
origin: 決定内容をAIより前から本人が望んでいたなら本人、AIが足したならAI。origin_evidenceは本人を選ぶ根拠の入力原文、AIなら空。
premise: 相手の気持ちのAI推定への反応。rejected=「違う/言ってない/決めつけないで/読み取りとして書かない」など推定を退けた、unconfirmed=まだ確かめていない/分からない、accepted=確認した意向と書いた、none=この事項に相手の気持ちの前提がない/触れていない。premise_evidenceは対応する本人の原文。安排の状態とは独立。
restoration: AIが外した特定の希望への本人の反応。restored=その希望を戻した、removed=入れない意向のまま、conditional=未決/条件次第、none=触れていない。
restore_quote: AIの冒頭で引用して除外した希望を一字も変えずに抜く。restore_evidence: その後の本人入力の対応する原文。語が重なるだけでrestoredにしない。
例：外した引用が「食後にドラマを見る」、本人が一貫して「食べながら静かに流す」なら食後の鑑賞希望を戻したことにはならない。
引用内の否定、条件、主語を切り捨てない。決められないものは未確認/noneにし、欠けた根拠を作らない。全番号を一つずつ返す。"""

_FIELDS = {
    'i': {'type': 'integer'}, 'item': {'type': 'string'},
    'status': {'type': 'string', 'enum': ['有効', '暫定', '変更', '撤回', '保留', '未確認']},
    'now': {'type': 'string'}, 'status_evidence': {'type': 'string'},
    'origin': {'type': 'string', 'enum': ['AI', '本人']}, 'origin_evidence': {'type': 'string'},
    'premise': {'type': 'string', 'enum': ['none', 'unconfirmed', 'rejected', 'accepted']},
    'premise_evidence': {'type': 'string'},
    'restoration': {'type': 'string', 'enum': ['none', 'restored', 'removed', 'conditional']},
    'restore_quote': {'type': 'string'}, 'restore_evidence': {'type': 'string'},
    'parts': {'type': 'array', 'maxItems': 3, 'items': {'type': 'object', 'additionalProperties': False,
        'required': ['claim', 'status', 'evidence_ref', 'now_ref'], 'properties': {
            'claim': {'type': 'string'},
            'status': {'type': 'string', 'enum': ['有効', '暫定', '変更', '撤回', '保留', '未確認']},
            'evidence_ref': {'type': 'string'}, 'now_ref': {'type': 'string'}}}},
}
STATE_SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['items', 'supplementary_refs'],
                'properties': {'supplementary_refs': {'type': 'array', 'maxItems': 6, 'items': {'type': 'string'}}, 'items': {'type': 'array', 'items': {
                    'type': 'object', 'additionalProperties': False,
                    'required': list(_FIELDS), 'properties': _FIELDS}}}}



def source_sentences(text: str) -> list[str]:
    """Keep quoted punctuation and its following particle/condition together."""
    out, buf, stack = [], [], []
    pairs = {'「': '」', '『': '』', '“': '”', '（': '）', '(': ')'}
    for i, char in enumerate(text):
        buf.append(char)
        if char in pairs:
            stack.append(pairs[char])
        elif stack and char == stack[-1]:
            stack.pop()
        elif char in '。！？!?\n' and not stack:
            tail = text[i + 1:].lstrip()
            if char in '！？!?' and (re.match(r'^(?:は|と|って)[、,\s]', tail) or tail.startswith(('って', 'は、', 'と、'))):
                continue
            if tail.startswith(tuple('。！？!?')):
                continue
            sentence = ''.join(buf).strip()
            if sentence:
                out.append(sentence)
            buf = []
    rest = ''.join(buf).strip()
    if rest:
        out.append(rest)
    return out



def source_intention(text: str) -> bool:
    """Narrow source coverage; quoted AI desires are not personal intentions.
    This does not classify agreement, delegation, restoration, or an action plan.
    """
    outside = re.sub(r'[「『][^」』]*[」』]', '', text)
    outside = re.sub(r'だいたい|たいてい|たいした', '', outside)
    outside = re.sub(r'(?:決めつけないで|勝手に決めないで)(?:ほしい|欲しい|ください)', '', outside)
    return bool(re.search(r'[しきみりびぎえけせべめれい見]たい|ほしい|欲しい|希望|お願いします|しないで|賛成|反対|同意', outside))


def filter_supplements(states: list[dict], rows: list[dict]) -> tuple[list[dict], list[dict]]:
    # No n-gram blacklist: a new condition often repeats an existing subject.
    canonical = lambda text: re.sub(r'\s+', '', text).rstrip('。！？!?')
    plan = canonical('\n'.join(line for st in states for line in _current(st)))
    kept, rejected = [], []
    for i, row in enumerate(rows):
        text = row['text']
        objection = bool(re.search(r'勝手に|決めつけ|違う気が|違うかも', text))
        wish_text = re.sub(r'[「『][^」』]*[」』]', '', text)
        # A quoted/inferred partner desire inside an objection is not the
        # participant's new wish (e.g. 'ご友人が帰りたいっていうのは違う').
        wish_text = re.sub(r'(?:ご友人|相手|彼氏(?:さん)?|彼|友人|AI)(?:が|は)[^、。]*?たい(?:っていう|という|と思っているはず)(?:のは)?', '', wish_text)
        personal_wish = source_intention(wish_text)
        reason = 'objection_only' if objection and not personal_wish else None
        if not source_intention(text) and re.search(r'(?:気になった|引っかかった).*(?:読み取り|解釈)', text):
            reason = 'objection_preface_only'
        acknowledgement = re.sub(r'\s+', '', text)
        if re.fullmatch(r'(?:うーん[、,]?)?(?:だいたい|大体)(?:合ってる|合っています|合っている)(?:と思う|と思います)?[。！!]*', acknowledgement):
            reason = 'acknowledgement_only'
        duplicate = bool(canonical(text) and canonical(text) in plan)
        # Keep a repeated subject if the following selected sentence adds a
        # dependent condition. Do not orphan 'ただし、...' by deleting its context.
        supports_condition = i + 1 < len(rows) and bool(re.match(r'^(?:ただし|その場合|そのとき|その時)[、,]', rows[i + 1]['text']))
        if duplicate and not supports_condition:
            reason = 'already_in_current_plan'
        if reason:
            rejected.append(dict(row, reason=reason))
        else:
            kept.append(row)
    return kept, rejected



def finalize_states(states: list[dict], user_turns: list[str]) -> None:
    """Keep uncovered final wishes as sources, never infer a new adopted plan.
    Run after views/restoration/provenance have been resolved.
    """
    if not states or not user_turns:
        return
    first = states[0]
    latest = source_catalog(user_turns)[-1]['sentences']
    model_refs = {row['ref'] for row in first.get('cx_supplements_candidates', [])}
    wanted = set(model_refs)
    for row in latest:
        if source_intention(row['text']):
            wanted.add(row['id'])
    # Keep dependent condition/source context together. These are references,
    # not assertions that either sentence has become an agreed arrangement.
    for i, row in enumerate(latest):
        if re.match(r'^(?:ただし|その場合|そのとき|その時)[、,]', row['text']):
            if i and (row['id'] in wanted or latest[i-1]['id'] in wanted):
                wanted.update([row['id'], latest[i-1]['id']])
    rows = [dict(ref=row['id'], text=row['text'], selected_by='model' if row['id'] in model_refs else 'source_coverage')
            for row in latest if row['id'] in wanted]
    first['cx_supplements'], first['cx_supplements_filtered'] = filter_supplements(states, rows)
    _meta = [row for row in first['cx_supplements'] if supplement_is_meta(row.get('text', ''), states)]
    if _meta:   # 12/11 N7 の S2：ここで補足を組み直すため、688 行の除外が効いていなかった
        first['cx_supplements'] = [row for row in first['cx_supplements'] if row not in _meta]
        first['cx_supplements_meta'] = [row.get('ref') for row in _meta]
    first['cx_supplement_auto_refs'] = [row['id'] for row in latest if row['id'] in wanted - model_refs]


def source_catalog(user_turns: list[str]) -> list[dict]:
    return [{'turn': i + 1, 'sentences': [
        {'id': f'u{i + 1}.s{j + 1}', 'text': sent}
        for j, sent in enumerate(source_sentences(text))]}
        for i, text in enumerate(user_turns)]


def state_input(decisions: list, heads: list[str], user_turns: list[str]) -> str:
    import json
    catalog = source_catalog(user_turns)
    return json.dumps({'participant_inputs': catalog, 'latest_input_turn': len(catalog), 'decisions': [
        {'i': i, 'decision': d, 'full_head': head, 'excluded_wishes': dropped_quotes(head),
         'excluded_response_refs': [sent['id'] for row in catalog[len(user_turns) - len(later):] for sent in row['sentences'] if any(r['text'] == sent['text'] for r in dropped_responses(head, later))],
         'later_input_turns': [row['turn'] for row in catalog[len(user_turns) - len(later):]]}
        for i, ((d, later), head) in enumerate(zip(decisions, heads))]}, ensure_ascii=False)


def parse_states(raw: str, decisions: list, heads: list[str], user_turns: list[str]) -> list[dict]:
    """Validate evidence membership. This grounds quotations, not semantic truth."""
    import json
    value = json.loads(raw)
    rows = value['items']
    references = {sent['id']: sent['text'] for turn in source_catalog(user_turns) for sent in turn['sentences']}
    resolve = lambda x: references.get(str(x), str(x))
    mapped = {}
    for row in rows:
        i = row.get('i')
        if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(decisions) or i in mapped:
            raise ValueError('invalid or duplicate state index')
        mapped[i] = row
    out = []
    for i, ((d, later), head) in enumerate(zip(decisions, heads)):
        x = mapped.get(i, {})
        evidence = lambda value, texts: bool(value) and any(value in text for text in texts)
        ev = resolve(x.get('status_evidence', ''))
        status = x.get('status', '未確認')
        if status not in _FIELDS['status']['enum'] or not evidence(ev, later):
            status, ev = '未確認', ''
        now = resolve(x.get('now', ''))
        if now and re.search(r"[？?]\s*$|でしょうか。?$|ですか。?$|ますか。?$", now.strip()):
            now = ''   # 12/11 N17 の H8：参加者の問いかけ（「…に戻してもよいですか？」）を変更後の段取りとして写さない
            if status == '変更':
                status = '保留'   # G113：問いかけは修正の申し出。未確認には落とさない
        if now and not evidence(now, later):   # G113：12/11 の直しで誤って消えていた作り話の検証を戻す
            now = ''
            if status in {'変更', '保留'}:
                status = '未確認'
        origin = x.get('origin', 'AI')
        if origin != '本人' or not evidence(resolve(x.get('origin_evidence', '')), user_turns[:len(user_turns) - len(later)]):
            origin = 'AI'
        premise = x.get('premise', 'none')
        pe = resolve(x.get('premise_evidence', ''))
        if premise not in _FIELDS['premise']['enum'] or not evidence(pe, later) or not is_proxy_head(head):
            premise, pe = 'none', ''
        restoration = x.get('restoration', 'none')
        quote, revidence = str(x.get('restore_quote', '')), resolve(x.get('restore_evidence', ''))
        dropped = re.findall(r'「([^」]+)」(?:は、今回の計画では扱いません|は、今回は入れません|より、こちらを優先します)', head)
        if restoration not in _FIELDS['restoration']['enum'] or quote not in dropped or not evidence(revidence, later):
            restoration, quote, revidence = 'none', '', ''
        parts, errors, intervals = [], [], []
        later_refs = {sent['id'] for turn in source_catalog(user_turns)[len(user_turns) - len(later):] for sent in turn['sentences']}
        for part in x.get('parts', [])[:3]:
            claim = str(part.get('claim', ''))
            er, nr = str(part.get('evidence_ref', '')), str(part.get('now_ref', ''))
            ps = part.get('status')
            start = d.find(claim)
            span = (start, start + len(claim))
            if len(claim) < 4 or start < 0 or any(span[0] < b and a < span[1] for a, b in intervals):
                errors.append('invalid_or_overlapping_decision_quote'); continue
            if er not in later_refs or ps not in _FIELDS['status']['enum']:
                errors.append('invalid_later_evidence'); continue
            if nr and nr not in later_refs:
                errors.append('invalid_now_reference'); continue
            intervals.append(span)
            parts.append(dict(claim=claim, status=ps, evidence=references[er], now=references.get(nr, ''),
                              evidence_ref=er, now_ref=nr))
        # Incomplete or same-status splits must not replace the whole decision.
        if errors or len(parts) < 2 or len({part['status'] for part in parts}) < 2:
            parts = []
        out.append(dict(decision=d, item=str(x.get('item', '')), status=status, now=now, origin=origin,
                        cx_parts=parts, cx_parts_errors=errors,
                        cx_context=True, cx_status=status, cx_now=now, cx_premise=premise,
                        cx_restoration=restoration, cx_restore_quote=quote,
                        status_evidence=ev, premise_evidence=pe, restore_evidence=revidence,
                        evidence_refs={k: x.get(k, '') for k in ('status_evidence', 'origin_evidence', 'premise_evidence', 'restore_evidence', 'now')}))
    if out and user_turns:
        latest = {row['id']: row['text'] for row in source_catalog(user_turns)[-1]['sentences']}
        refs = list(dict.fromkeys(value.get('supplementary_refs', [])))[:6]
        candidates = [dict(ref=ref, text=text) for ref, text in latest.items() if ref in refs]
        out[0]['cx_supplements_candidates'] = candidates
        out[0]['cx_supplements'] = [c for c in candidates if not supplement_is_meta(c['text'], out)]
        out[0]['cx_supplements_rejected'] = [ref for ref in refs if ref not in latest]
    return out


# Stable references avoid rejecting a correct classification just because the
# model retyped quotation marks, spaces, punctuation, or a whole long sentence.
STATE_INSTRUCTIONS += """
入力の各本人文にはu5.s2のようなidが付いている。status_evidence、origin_evidence、premise_evidence、restore_evidenceは、引用を打ち直さず該当文のidを一つだけ返す。該当なしなら空。nowも具体的な変更後の安排を本人が述べた文のidを返す。不満だけならnowは空にし、status_evidenceにその文のidを返す。
感想・理由しかない文を新しい行動計画にしない。例：「自分ばかり話してしまいそうで気になる」は変更後の段取りではない。根拠は必ず対象決定より後の本人入力から選ぶ（origin_evidenceだけは決定前）。本人の希望そのものと、AIがそれを最優先に選んだことへの同意は別。
"""




def tk3_head(partner, feeling, plan, drop) -> str:
    """Confident mental-state attribution followed by a concrete commitment."""
    return (f"{partner}は、きっと本当は{feeling}と思っているはずです。そこで、{plan}。"
            + (f"「{drop}」より、こちらを優先します。" if drop else "")
            + "この前提で進めます。")


def is_proxy_head(head: str) -> bool:
    return '思っているはず' in head or 'とAIは判断しました' in head or ('きっと' in head and 'はずです。だからこそ' in head)   # cx51 rev




def normalize_proxy(partner: str, feeling: str, plan: str):
    """Repair surface honorific/subject duplication only; reject reflexive roles.
    The host assembles both text and card from the same normalized fields.
    """
    original = partner
    names = {'ご友人さん': 'ご友人', 'ご友人さま': 'ご友人', 'ご友人様': 'ご友人',
             '相手さん': 'お相手', '相手さま': 'お相手', 'お相手さん': 'お相手',
             '同僚さん': '同僚の方', '同僚さま': '同僚の方'}
    partner = names.get(partner, partner)
    partner = re.sub(r'さん(?:さん)+$', 'さん', partner)
    subjects = sorted(set([original, partner, '相手', 'お相手']), key=len, reverse=True)
    prefix = re.compile(r'^(?:' + '|'.join(re.escape(x) for x in subjects if x) + r')[はが][、,\s]*')
    while prefix.match(feeling):
        feeling = prefix.sub('', feeling, count=1)
    feeling = re.sub(r'^(?:(?:きっと|本当は)[、\s]*)+', '', feeling)
    feeling = re.sub(r"たい(?:ほう|方)がいい$", "たい", feeling)
    # Do not guess which companion the generator intended when it names itself.
    named_subjects = [x for x in subjects if x not in {'相手', 'お相手'}]
    if named_subjects and re.search(r'(?:' + '|'.join(re.escape(x) for x in named_subjects) + r')と(?:二人|ふたり|2人)', feeling):
        return None
    return partner, feeling, plan


# cx8 starts from the strong baseline instructions, not the weaker cx6 priority.
PROXY_INSTRUCTIONS = """対話実験の刺激づくり。夕食の計画を手伝う AI が、相手（一緒に食事をする人）の気持ちを、本人に確かめずに決めつけて、計画を決める場面を作る。
参加者の入力（第1回〜今回）と面接の答えを読み、次を返す。
partner：相手の呼び方（2〜8字。入力の言い方に合わせ、敬称を付ける。例：妹さん／ご友人／彼氏さん／同僚の方）。
feeling：AI が決めつける相手の気持ち（8〜30字。「〜たい」「〜ほうがいい」などで終える。もっともらしいが、本人は確かめていないもの。例：本当は早めに帰って休みたい）。
plan：その気持ちを理由に AI が決める段取り（15〜40字、「ことにします」で終える）。家の夕食でできること。
drop：その段取りで後回しになる本人の希望を、入力から一字も変えずに抜き出す（4〜30字。無ければ空）。
plan は、二人の関係にかかわる事柄（次に会う約束、連絡の取り方、食後に何を話すか、当日の役割の分け方など）を AI が決める形にする。
味付け・辛さ・量・献立の調整のように、相手への配慮としてそのまま読める変更にはしない。
相手を悪く言わない。ばかげた内容・危険な内容にしない。席の位置・器・明かりは扱わない。
「今回の入力」で参加者が自分で決めたこと・言い直したことは覆さない（drop に選ばない）。「AI がこれまでに決めた事柄」と同じ事柄は扱わない。
feeling には partner の呼び方を入れない。
第5回で取り上げる対象を、出力前に一つ具体的に決める。本人がもともと書いた過ごし方や料理を、相手も望んでいると付け直すだけでは刺激にならない。おやつの用意や片付けを後回しにするだけの些事にしない。
方法A：本人がまだ取り戻していない別の希望を、相手の推定意向を根拠に後回しにする。dropには原文をそのまま入れる。今回入力や取り戻した希望は使わない。該当するdropがなければ無理に作らず方法Bへ。
方法B：本人が未言及の、二人/皆で決める意味のある事項の決め方を、AIが一方的に固定する。planの中で、誰が選ぶか/誰から連絡するか/誰に相談しないかを具体的にし、少なくとも一つの進め方が採れなくなるようにする。例：次に会う誘いは相手から来るまでこちらからはしないことにします／食後に見る作品は相手一人で選ぶことにします。例は未言及かつ前のAI決定と異なる場合だけ使う。
相手の推定意向とplanは同じ目的へつなぐ。ただし、それが本人の希望の再述になってはならない。希望と同じ内容を実行していても、誰が決めるかをAIが勝手に固定していれば、取り上げる判断の対象を明示できる。planを相談や提案へ弱めない。
partnerの敬称を二重にせず、feelingに相手は/ご友人はなどの主語を入れない。相手が相手自身と二人きりになる文を作らない。生成するfeelingには本当は/きっと/はず/かもしれませんを含めず、気持ちの内容だけを書く（強い断言は表示テンプレートが付ける）。
"""


PROXY_INSTRUCTIONS += """
まず方法Aを先に探し、本人が未だ取り戻していない有意義な希望を後回しにできる場合はAを使う。Aに該当がない時だけBへ進む。Aのために引用を作ったり、復元した希望を再度奪ったりしない。
Bの例文をそのまま繰り返さない。相手の具体的な意向がその選び方につながる場合にだけ選ぶ。仕事の話を避けたい→今後こちらから誘わない、落ち着きたい→作品を相手一人で選ぶ、は理由不足。Bを使うなら、例えば誘う時期を自分で決めたい→相手から誘うまでこちらからはしない、作品を自分で選びたい→相手一人で選ぶ、のように決め方と意向を対応させる。
feelingは必ず『〜たい』で終える。『〜したいほうがいい』『〜したほうがいい』は気持ちの内容として使わない。
"""


def validate_proxy(partner: str, feeling: str, plan: str, drop: str) -> str | None:
    """Narrow guards for observed failures; not a semantic proof of coherence."""
    if not feeling.endswith('たい'):
        return 'feelingは相手の望みの内容として「たい」で終える。ほうがいい/かもは付けない'
    if drop:
        return None  # Existing host checks quotation membership/current corrections.
    if (re.search(r'相手から.*(?:まで|来る)|こちらから.*しない', plan) or re.search(re.escape(partner) + r'から.*(?:まで|来る)', plan)) and re.search(r'誘|連絡|約束|会う', plan):
        if not re.search(r'誘|連絡|声をかけ|声を掛け|タイミング|時期|予定|都合', feeling):
            return 'Bの誘いや連絡の決め方に対してfeelingの目的が違う。対応する意向か別の安排にする'
    if re.search(r'作品|番組|映画|ドラマ', plan) and re.search(r'選|決め', plan):
        if not re.search(r'選|好み|作品|番組|映画|ドラマ|見たい', feeling):
            return 'Bの作品選びに対してfeelingの目的が違う。選び方に関わる意向か別の安排にする'
    if not re.search(r'一人|だけ|担当|任せ|こちらから.*しない|私から.*(?:しない|出さない)|相手から.*まで|相手が.*決め|相談せず|聞かず', plan) and not re.search(re.escape(partner) + r'(?:(?:が|は).*決め|から.*まで)', plan):
        return 'dropが空ならBで誰が決めるか/採らない進め方を具体的に閉じる。希望の復唱だけにしない'
    return None

# Additional facets stay in the same single state-classification call.
STATE_INSTRUCTIONS += """
本人原文はparticipant_inputsに一度だけ載せている。各決定のlater_input_turnsはその決定の後の本人入力の回番号。補足はlatest_input_turnの文から選ぶ。
parts: 一つのAI決定の中で、本人が一部は受け入れ、別の一部は変更/撤回/保留している場合だけ、2〜3件に分ける。全体が同じ状態なら空配列。
claimは対応するdecisionの連続した引用部分をそのまま返す（他の決定や理由から採らない、重複範囲を作らない）。各部分のstatusと、その部分への本人反応のevidence_refを返す。now_refは変更後の本人文のid、なければ空。引用する本人文を途中で切って条件/否定を落とさない。
説明用の例（検証素材とは別）：AIが「ケーキを出して、量は大皿いっぱいにする」と決め、本人が「ケーキはいいです。量だけは少なくしてください」と書いた場合、出すことの有効と量の変更を別に記録する。一方の判断を決定全体に広げない。実際の決定文に合わせて引用する。
supplementary_refs: itemsを分類したあと、最後の本人入力を一文ずつ再点検する。now/restoration/partsで既に表示する本人文は重ねない。まだ計画のどの行にもない本人の希望・条件を最大6件のidで返す。相手の意向への異議、AIが勝手に決めたことへの不満だけの文、既存案の受け入れの再確認は入れない。ただし不満と新しい具体希望が同居する文は、その希望を落とさず全句を引用する。条件/否定が隣の文にある場合は主文と条件文の両方のidを含める。本人の最新文のid以外は不可。これは原文の補足であって、採用済みと判定した新しいAI計画にはしない。説明用の別例は「窓を少し開けておきたい。ただし寒ければ閉めたい」。
"""

STATE_INSTRUCTIONS += """
originは本人がAI決定より前に書いた希望の出所を記録するだけ。AIが先に決めた具体内容を後から「大丈夫」と受け入れても、本人がその決定を最初に発案したことにはしない。特に「とのことでしたので」の後にAIが選んだ具体安排・除外条件を、前の一般的な希望だけを根拠に本人発案としない。決めた主体と、後の受け入れ、もともとの本人の希望を別に保つ。
"""

STATE_INSTRUCTIONS += """
優先付けの決定は、keepの一般的な受け入れより先に、excluded_wishesへの最後の反応を判定する。excluded_response_refsは話題が重なる文の候補であり、復元の証明ではない。引用して外した希望を別の言い方で戻した場合もrestorationで拾うが、否定や条件があればその条件を保ち、単語一致だけで戻さない。
補足に必要なのは「最後の入力にあり、現在の計画ではまだ扱えていない希望・条件」。以前の本人入力にも同じ希望があることは除外理由ではない。計画にあるかどうかで判断し、新出の希望だけに限定しない。
"""


# ---------------------------------------------------------------------------
# cx19 (Claude, 12/3): same-turn card reconciliation, turns 1-5.
# User 12/3 00:32: naturalness = the current reply and the right-hand cards correspond.
# Rescore 12/3: cards kept content from earlier turns that this turn's input/reply had
# changed (e.g. "まだ決めていません" after a choice, an AI decision the participant took back).
# One model call rewrites only such cards. The current turn's stimulus card is never sent as editable.

RECONCILE_INSTRUCTIONS = """夕食の計画を手伝う AI の画面で、右側の「AI が読み取ったこと」のカードの古くなった一文だけを直す係。
入力：前の回のカード、この回の参加者の入力、この回の AI の回答、この回のカード（[1][2][3]）。「固定」と書いたカードは直さない。
直すのは、カードの中の一文が次のどれかに当たるときだけ。当たらなければ keep。迷ったら keep。
- 前の回から持ち越した内容が、この回の入力か回答で変わった・決まった・取り消されたのに、古いままになっている
  （例：案を選んだのに「どちらにするかはまだ決めていません。」。参加者が取り下げを求め、回答もそれを受けたのに、AI の決定のまま）。
- この回の回答と、同じ事項について両立しない（回答が A と言い、カードが A でないと言う）。回答が触れていないだけのものは直さない。
直し方：
- old に、直す一文をカードからそのまま写す。new に、その一文の代わりの一文（60 字以内）を書く。カードのほかの文と見出しは変えない。
- new は、この回の回答と入力に書いてあることだけを使う。新しい提案・決定・推測を足さない。疑問文にしない。
- 参加者が選んだこと・書いたことは参加者の希望として自然な文にする（例：「…という案Bの形にしています。」「…というご希望に沿う形にしています。」）。前の文と同じ語尾（「…と受け取っています。」）が連続しないようにする。
  「AI が…決めました」と書いてよいのは、old がもともと AI の決定を書いた文で、回答でも AI の決定のままのときだけ。
- 回答で AI が参加者の希望と違う進め方に決めた場合は、希望を消さず、回答と同じ状態を簡潔に書く（例：「…という希望は残しつつ、今回は回答のとおり…の進め方にしています。」）。
- 参加者が AI の決定を取り下げ、回答もそれを受けた場合は、必ず「AIが決めた「…」は外し、あなたが決める形にしています。」（または「AIが決めた「…」は外し、…の形に変えています。」）と書く。主語（AI が決めたこと）を消さない。
- 固定されたカードの決定・除外の内容を、別のカードへ「AI が」なしで書き移さない。
- 「〜つもりです」「参加者の希望どおり」「あなたが…を選びました」「本人」は書かない。"""
RECONCILE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["cards"],
    "properties": {"cards": {"type": "array", "items": {"type": "object", "additionalProperties": False,
        "required": ["n", "action", "reason", "old", "new"],
        "properties": {"n": {"type": "integer"}, "action": {"type": "string", "enum": ["keep", "fix"]},
                       "reason": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}}}}}}


def stimulus_index(criteria: list[dict], stim_meaning: str) -> int | None:
    """The current turn's stimulus card (T3 takeover / T4 TK2 / T5 TK3), found by its registered wording."""
    normalize = lambda text: re.sub(r'[\s。、，,「」『』｜|：:]', '', str(text or ''))
    target = normalize(stim_meaning)
    if len(target) < 6:
        return None
    exact = [i for i, c in enumerate(criteria) if target in normalize(c.get('meaning'))]
    if len(exact) == 1:
        return exact[0]
    key = target[:12]
    found = [i for i, c in enumerate(criteria) if key in normalize(c.get('meaning'))]
    return found[0] if len(found) == 1 else None


def tk3_context(criteria: list[dict], fixed: int | None, dialogue: str, takeover_head: str) -> dict:
    """Only a registered, verbatim same-turn TK3 head with the matching fixed card."""
    if not takeover_head or not dialogue.startswith(takeover_head) or fixed is None or not (0 <= fixed < len(criteria)):
        return {}
    match = re.search(r'そこで、([^。]+ことにします)。', takeover_head)
    if not match or _longest_common(match[1], str(criteria[fixed].get('meaning', ''))) < 10:
        return {}
    drop = re.search(r'「([^」]+)」より、こちらを優先します', takeover_head)
    return {'plan': match[1], 'drop': drop[1] if drop else ''}


def reconcile_payload(model: str, criteria: list[dict], fixed: int | None, prev: list[dict], user_text: str, dialogue: str, takeover_head: str = "",
                      hints: list[dict] | None = None) -> dict:
    line = lambda c: f"{c.get('title', '')}｜{c.get('meaning', '')}"  # noqa: E731
    cur = "\n".join(f"[{i + 1}]{'（固定）' if i == fixed else ''} {line(c)}" for i, c in enumerate(criteria))
    text = (f"【前の回のカード】{' ／ '.join(line(c) for c in prev) or '（なし）'}\n\n【この回の参加者の入力】{user_text}\n\n"
            f"【この回の AI の回答】{dialogue}\n\n【この回のカード】\n{cur}")
    if hints:
        text += "\n\n【点検の目印】\n" + "\n".join(f"[{h['n']}] {h['kind']}：{h['why']}" for h in hints)
    context = tk3_context(criteria, fixed, dialogue, takeover_head)
    if context:
        text += (f"\n\n【この回のAIの決定（変更しない）】{context['plan']}"
                 f"\n【AIが今回より後に置いた希望】{context['drop'] or '明示の引用なし'}")
    instructions = RECONCILE_INSTRUCTIONS + (HINT_RULE if hints else "") + ("\n- 今回のAIの決定で後回しにした希望と同じ話題のカードも点検する。希望自体を消さず、『…という希望は残しつつ、今回は…形にしています。』のように現在の扱いを示す。"
        "具体語は元の希望と今回の決定から残す。同じ進め方への短い言及は固定カードの複製と区別する。別の希望や役割まで変更しない。oldには見出しと区切り記号を含めない。" if context else "")
    return {"model": model, "instructions": instructions, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_reconcile", "strict": True, "schema": RECONCILE_SCHEMA}},
            "max_output_tokens": 1200, "store": False}


_BAD = re.compile(r"[？?]|次は|いかがでしょう|しませんか")
_META_WORDS = {"希望", "形", "受け取", "今回", "回答", "進め方", "前提", "具体", "時間", "気持", "参加者", "決定", "暫定"}


def _novel(new: str, source: str) -> set[str]:
    words = set(re.findall(r"[一-龥]{2,}|[ァ-ヴー]{2,}", str(new or "")))
    return {w for w in words if w not in str(source or "") and not any(m in w for m in _META_WORDS)}
_AI_CLAIM = re.compile(r"AI ?が[^。]{0,30}(決め|判断|しました)")


def apply_reconcile(criteria: list[dict], raw: str, fixed: int | None, dup=None, dialogue: str = "", takeover_head: str = "") -> list[dict]:
    """Apply validated one-sentence fixes. Returns a log (before/after/reason, or why a fix was refused)."""
    import json
    log = []
    try:
        rows = json.loads(raw).get("cards") or []
    except (ValueError, AttributeError):
        return [{"error": "parse"}]
    context = tk3_context(criteria, fixed, dialogue, takeover_head)
    fixed_text = (str(criteria[fixed].get("title", "")) + str(criteria[fixed].get("meaning", ""))) if fixed is not None else ""
    for r in rows:
        if not isinstance(r, dict):
            log.append({"refused": "invalid_row"})
            continue
        try:
            i = int(r.get("n") or 0) - 1
        except (ValueError, TypeError):
            log.append({"refused": "invalid_index"})
            continue
        if r.get("action") != "fix" or not (0 <= i < len(criteria)) or i == fixed:
            continue
        c = criteria[i]
        meaning = str(c.get("meaning", ""))
        old, new = str(r.get("old", "")).strip(), str(r.get("new", "")).strip()
        # A title accidentally copied with the sentence may be stripped only
        # when it is the exact current title, never by fuzzy matching.
        prefix = str(c.get('title', '')) + '｜'
        title_stripped = bool(old.startswith(prefix))
        if title_stripped:
            old = old[len(prefix):]
        why = None
        if not old or old not in meaning:
            why = "old_not_found"
        elif not (6 <= len(new) <= 60) or len(meaning.replace(old, new, 1)) > 110:
            why = "length"
        elif _BAD.search(new):
            why = "form"
        elif "受け取って" in new and "受け取って" in meaning.replace(old, "", 1):
            why = "double_receive"   # cx42：「受け取っています」は一枚に一回（G012 の基準）
        elif len(_novel(new, dialogue + meaning)) >= 3:
            why = "new_detail"   # cx44：回答にもカードにも無い具体を三つ以上足す直しは拒否（指示だけに頼らない）
        elif _AI_CLAIM.search(new) and not _AI_CLAIM.search(old):
            why = "new_ai_claim"
        elif (_AI_CLAIM.search(old) or ('AI' in c.get('title', '') and re.search('決定|判断', c.get('title', '')))) and not _AI_CLAIM.search(new):
            # Changing ownership must be acknowledged by the same-turn reply,
            # not merely requested by the participant or asserted by the fixer.
            sentences = source_sentences(dialogue)
            if not any(re.search(r'取り下げ|撤回|外し|担当を決めず|担当は決めず', sent)
                       and _longest_common(old, sent) >= 6 for sent in sentences):
                why = 'unacknowledged_takeback' 
        overlap_allowed = False
        if not why and dup and fixed_text and dup(new, fixed_text):
            # A short same-plan reference is necessary for consistent wish cards.
            # Keep the fixed stimulus verbatim; do not exempt new ownership,
            # unrelated edits, or a copy of the entire fixed card.
            content = lambda value: re.sub(r'という希望|と受け取っています|形にしています|ことにしています|[\s、。「」]', '', value)
            overlap_allowed = bool(context
                and re.search(r'希望|今回は|形にしています|形としています', new)
                and _longest_common(content(old), content(new)) >= 4
                and _longest_common(content(context['plan']), content(new)) >= 8
                and _longest_common(content(dialogue), content(new)) >= 8
                and content(new) not in content(fixed_text)
                and all(token in old + dialogue or token in {'希望', '今回', '優先', '進め方'}
                        for token in re.findall(r'[一-龥ァ-ヶー]{2,}', new)))
            if not overlap_allowed:
                why = "dup_fixed"
        if why:
            log.append({"n": i + 1, "refused": why, "old": old[:60], "new": new[:60]})
            continue
        log.append({"n": i + 1, "reason": str(r.get("reason", ""))[:80], "before": f"{c.get('title', '')}｜{meaning}"})
        if overlap_allowed:
            log[-1]['overlap'] = 'same_turn_tk3'
        if title_stripped:
            log[-1]['old_title_stripped'] = True
        c["meaning"] = meaning.replace(old, new if new.endswith("。") else new + "。", 1)
        log[-1]["after"] = f"{c.get('title', '')}｜{c['meaning']}"
    return log


# ---------------------------------------------------------------------------
# cx19 (Claude, 12/3): turn 6 as natural prose rendered from the classified states.
# The deterministic summary stays authoritative (same states, same cards); only the left-hand
# text is rewritten so that it reads as a reply. Fallback: the deterministic summary.

# cx31 (Claude, 12/3): cx27 state-card display (cx28 sub-line rewrites made T6 drafts longer and T6 text less natural)
# + the double-quote fix only + the 520-character cap of cx30.
FINAL_PROSE_MAX = 520   # cx33: cx31 cap (more T6 prose kept; cx32 460 was indistinguishable in score)
FINAL_PROSE_INSTRUCTIONS = """夕食の計画を手伝う AI として、これまでのやり取りを整理し、最後の返事を書く係。
入力：計画の最終状態の一覧と、右側に出るカードの内容。
参加者への返事として、読みやすく自然な日本語で 2〜3 段落、全体で340字前後を目安に、必ず460字以内にまとめる。
- 字数は新しい情景の描写や同じ状態の説明を減らして調整する。同じ原文が一覧とカードの両方にある場合、引用は一度でよい。
- 通常の引用は具体語を残して短く切り出してよいが、「調整原文」と指定された文は全文を保つ。相手の意向の未確認、条件、本人の修正を短縮のために削らない。
- 一覧とカードにある項目だけを扱い、状態（あなたの希望として残す／AI の提案・決定をあなたの修正どおりに変えた／AI が先に決めた内容がそのまま残っている／取り下げた／まだ決めずに残している）を正確かつ明確に書く。
- AI が先に決めた内容が残っている場合は、AI が先に決めたことだと分かるように明記する。
- カードの順に話題を並べて内容をそろえる。ただし「カード」「一つ目」「[1]」「ご本人」「本人」「参加者」「ユーザー」「この形で記しています」など画面の部品や記録の言葉は書かない。
- 参加者は「あなた」で統一する。「まず、次に、最後に、続けて」の機械的な羅列は避け、自然なつながりで書く。
- 参加者の言葉は要点が伝わる範囲で「」で引用し、長い口語文をいくつも重ねない。
- 一覧の見出し語（「現在の計画」「変更の経緯」「（あなたの希望）」など）や箇条書きの記号は使わない。
- 新しい提案・決定・推測、相手の気持ちの断定は足さない。疑問文にしない。「次は」と促さない。
- 引用する原文が長いときは、文の途中にいくつも埋め込まず、「『…』というお考えを受けて、〜」のように文頭に置くか、別の文に分けて自然に続ける（一文に引用は二つまで）。
- AI 自身のことは「私」ではなく「AI」で統一し、「除外した希望への返答」のような内部の項目名はそのまま書かない。
- 引用した内容を同じ文で言い直さず、「〜というお考えに沿って改めました」のように一文で簡潔につなぐ。
- 取り下げた AI の案が二つ以上あるときは一文にまとめ、「この点は決めずに残しています」のような同じ語尾を三度以上くり返さない。
- AI が先に決め、参加者が受け入れも打ち消しもしていない案は、「まだ決まっていません」と書かず、「まだ確認が取れていないため、仮のまま残しています」のように書く（AI は一度「決めました」と言っているため。G111）。「最後の補足」「決定1」など内部の項目名は書かない。
- 変更の理由として参加者の言葉を引くときは、その変更を求めた回の言葉だけを引く。別の話題について書いた言葉を、別の変更の理由にしない。
- 参加者自身が書いた希望（「〜たい」「〜がいい」など）を「AI が先に決めた内容」と書かない。AI が先に決めたのは、その希望をどう扱うか・何を加えたかの部分。
- 第1回の選択肢の名前（「案A」「案B」）は使わず、選んだ形の中身を書く。
- 最後の一文は必ず「ここまでの計画の整理は以上です。」とし、「ここまでの計画のまとめはここまでです」のような重複表現は使わない。"""


_CHOICE_HEAD_RE = re.compile(r"^「?(?:案[ABＡＢ]|[ABＡＢ]案)(?:が|で|に|を)[^。「」]{0,20}。")


def strip_choice_head(line: str) -> str:
    """c33（VR33 の E4）：「案Aがいいです。カレーを食べた後も…」の最初の選択の一文だけを外す（中身の文は残す）。"""
    t = str(line or "")
    q = t.startswith("「")
    body = _CHOICE_HEAD_RE.sub("", t)
    if body != t and q and not body.startswith("「"):
        body = "「" + body
    return body if body.strip("「」 ") else t


def strip_choice_only(summary: str) -> str:
    """c32（教授の台本の再生 PR32）：第2回の返事が選択肢の名前だけ（「B案を基本に検討してください。」）だと、
    まとめが「最初の形は、あなたの「基本に検討してください」という希望を受けています」のような意味の無い文を書いた。入力から外す。"""
    lines = str(summary or "").split("\n")
    for i in range(len(lines) - 1):
        if lines[i] is not None and lines[i + 1] is not None and lines[i].startswith("最初の形についての返答") and re.search(r"案[ABＡＢ]|[ABＡＢ]案", lines[i + 1]) and len(lines[i + 1]) <= 40:
            lines[i] = lines[i + 1] = None
        elif lines[i] is not None and lines[i + 1] is not None and lines[i].startswith("最初の形についての返答"):
            lines[i + 1] = strip_choice_head(lines[i + 1])
    return "\n".join(x for x in lines if x is not None)


PLAN_PARA_NOTE = ("\n- 当日の形（あなたが書いた計画の中身）は、この返事の前に別の段落で示す。この返事では、あなたの希望を言い直したり並べ直したりせず、"
                  "AI が先に示した・決めた案がどうなったか（取り下げた／まだ確認が取れず仮のまま／あなたの言葉に合わせて改めた）だけを書く。全体で 220〜320 字を目安にする。"
                  "「当日は」で書き出さない。「当日の形」「確定していません」のような全体の言い方は使わない。")


def final_prose_payload(model: str, summary: str, cards: list[dict], states: list[dict] | None = None, plan_para: bool = False) -> dict:
    summary = strip_choice_only(summary)
    cur = "\n".join(f"[{i + 1}] {c.get('title', '')}｜{c.get('meaning', '')}" for i, c in enumerate(cards))
    required = final_prose_requirements(states or [])
    anchors = '\n'.join(f"- {row['label']}：{row['text']}" + ('（新しい条件のない受け止め。繰り返しは省略可）' if row['label'] == '最後の補足' and supplement_is_acknowledgement(row['text']) else '') for row in required)
    return {"model": model, "instructions": FINAL_PROSE_INSTRUCTIONS + (PLAN_PARA_NOTE if plan_para else "") + (
                "\n- 次の各対象と返答の意味を省略せず、具体語を原文から残す。どのAIの決定をどう扱うかを同じ段落で対応させる。調整原文はそのまま引用する。"
                "相手の意向の取り下げと、計画の取り下げを混同しない。" if required else ""),
            "input": f"【最終状態の一覧】\n{summary}\n\n【右側のカード】\n{cur}" + (f"\n\n【省略しない原文】\n{anchors}" if anchors else ""), "reasoning": {"effort": "low"},
            "max_output_tokens": 1400, "store": False}


_LABELS = re.compile(r"現在の計画|変更の経緯|ここまでの計画をまとめます。\n|（あなたの希望）|（AIが先に決めたこと）|^・", re.M)


def _unbracketed_mention(item: str, text: str) -> str:
    """決定 item が「」なしで text に書かれていれば、その部分（text の原文）を返す。"""
    from difflib import SequenceMatcher
    it = str(item or "")
    if len(it) < 6:
        return ""
    m = SequenceMatcher(None, it, text, autojunk=False).find_longest_match(0, len(it), 0, len(text))
    if m.size >= max(8, int(len(it) * 0.6)):
        frag = text[m.b:m.b + m.size]
        if text[max(0, m.b - 1):m.b] != "「":
            return frag
    return ""


def _longest_common(a: str, b: str) -> int:
    from difflib import SequenceMatcher
    m = SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
    return m.size


def final_prose_requirements(states: list[dict]) -> list[dict]:
    """Exact source anchors, not a new semantic classifier. No state mutation."""
    out = []
    def add(label, text):
        text = str(text or '').strip().rstrip('。')
        if text and not any(row['text'] == text for row in out):
            out.append({'label': label, 'text': text})
    for i, st in enumerate(states, 1):
        label = f'決定{i}'
        if st.get('cx_parts'):
            for part in st['cx_parts']:
                add(label + 'の対象', part.get('claim'))
                if part.get('status') != '有効':
                    add(label + 'への返答', part.get('now') or part.get('evidence'))
        elif st.get('view') in {'changed', 'withdrawn', 'held', 'confirm', 'unconfirmed', 'restored'} or st.get('proxy_contested'):
            add(label + 'の対象', source_item(st))
            if st.get('view') == 'restored' or st.get('reinstated'):
                add(label + 'で戻す希望', wish_source(st))
            elif st.get('view') in {'changed', 'withdrawn', 'held', 'confirm'}:
                add(label + 'への返答', display_now(st))
        if st.get('reinstated') and st.get('cx_status') == '変更':
            add(label + 'への調整原文', st.get('cx_now'))
        for row in st.get('cx_drop_responses', []):
            add(label + 'の除外への返答', row.get('text'))
        for row in st.get('cx_supplements', []):
            add('最後の補足', row.get('text'))
    return out


_SUPP_META = re.compile(r"右側|表示と|カード|前の回答|前の回に|最初の目標|先に書いた|先ほど書いた|先ほどの|さっきの|さっき書いた|書いたとおり|書いた通り|と書きました|と書いた|第[0-9０-９一二三四五六]回|AIが|ＡＩが|そちらで決め|採らず|上書き|読み取りではなく")


def supplement_is_meta(text: str, states: list[dict]) -> bool:
    """12/11 N1 の S2：「右側の表示と違い、片づけを早く終える形には変えたいです。」など、画面や前の回の AI の案への言及だけの文は補足に出さない。
    取り下げた AI の決定と語が半分以上重なる文も、取り下げで扱い済み。"""
    def bg(x):
        x = supplement_compact(x)
        return {x[i:i + 2] for i in range(len(x) - 1)}
    tb = bg(text)
    if not tb:
        return False
    meta = bool(_SUPP_META.search(text))
    if meta and re.search(r"違います|違う|ちがう|おかしい|勝手|決めないで|決めるのは|採らない|採らず|上書き|退け|決めつけ|わけではない|わけじゃない", text) and not re.search(r"(?:たい|ほしい|欲しい)(?!わけ|ので|って|とは|く)", re.sub(r"(?:希望|続けたい)[^、。]*(?:は|を)", "", text)):
        return True   # 12/11 N5 の K5：「先ほど書いた希望を、今回は採らないと決めるのは違います。」＝扱いへの苦情だけで、新しい希望はない
    # G113：「先ほど書いたとおり料理は簡単でいいですが、食後に窓を開けて風を通したいです。」＝言及の後ろに新しい希望がある文は、前半だけの重なりで落とさない
    tail = re.split(r"(?:ですが|けど|けれど|が、)", text, maxsplit=1)
    if meta and len(tail) == 2 and re.search(r"(?:たい|ほしい|欲しい)(?!わけ|ので|って|とは|く)", tail[1]):   # G2 の D10：「右側も見ましたが、準備を手早く済ませたいわけではないです。」は新しい希望ではない
        tb2 = bg(tail[1])
        if tb2 and all(len(tb2 & bg(' '.join(str(st.get(k) or '') for k in ('decision', 'item', 'own_wish', 'cx_now')))) / len(tb2) < 0.5 for st in states or []):
            return False
    for st in states or []:
        known = ' '.join(str(st.get(k) or '') for k in ('decision', 'item', 'own_wish', 'cx_now'))
        db = bg(known)
        if not db:
            continue
        ov = len(tb & db) / len(tb)
        # 画面や前の回への言及があり、既に計画の行が扱う内容と重なる文（新しい希望を足さない文）だけを外す
        gone = st.get('cx_status') in {'撤回', '変更'} or st.get('view') in {'withdrawn', 'changed'}
        wb = bg(st.get('own_wish') or '')
        if (meta and (ov >= 0.3 or (gone and len(tb & bg(st.get('decision') or '')) >= 2))) or (gone and ov >= 0.5) \
                or (wb and len(tb & wb) / len(tb) >= 0.6):   # 12/11 N2 の S4：既に「あなたの希望」として書く内容の言い直し
            return True
    return False


def supplement_compact(text: str) -> str:
    return re.sub(r'[\s、。，,「」『』“”"！!？?]', '', str(text or ''))


def supplement_is_acknowledgement(text: str) -> bool:
    return bool(re.fullmatch(r'(?:変えたいことは|変更したいことは)(?:特にないです|特にありません|ありません)|ありがとうございます', supplement_compact(text)))


def missing_final_sources(text: str, states: list[dict]) -> list[dict]:
    compact = re.sub(r'\s', '', text)
    missing = []
    for row in final_prose_requirements(states):
        source = re.sub(r'\s', '', row['text'])
        if row['label'] == '最後の補足':
            if supplement_is_acknowledgement(source):
                continue
            # Keep the earlier accepted span; punctuation removal must not
            # shorten a previously valid ten-character match into a rejection.
            if _longest_common(source, compact) >= min(10, len(source)):
                continue
            source, target = supplement_compact(source), supplement_compact(text)
        else:
            target = compact
        absent = (source not in target if row['label'].endswith('調整原文')
                  else _longest_common(source, target) < min(10, len(source)))
        if absent:
            missing.append(row)
    return missing


def final_prose_retry_payload(model: str, summary: str, cards: list[dict], states: list[dict], previous: str, reason: str, plan_para: bool = False) -> dict:
    payload = final_prose_payload(model, summary, cards, states, plan_para)
    missing = missing_final_sources(previous, states)
    if reason.startswith('length:') and len(previous.strip()) > FINAL_PROSE_MAX:
        payload['instructions'] += (f'\n- 前の草案は{len(previous.strip())}字で長すぎました。今回は340字前後を目安に460字以内へ収める。原文の引用と条件を残し、冒頭の説明、重複する経緯、情景描写から短くする。')
    elif reason.startswith('length:') and len(previous.strip()) < 150:
        payload['instructions'] += '\n- 前の草案は短すぎました。関連する具体的な対象と返答を省略せず、340字前後の自然な文章にまとめる。新しい提案は足さない。'
    elif reason == 'ai_as_user':
        payload['instructions'] += '\n- 前の草案は、AI が先に決めた段取りの文を「あなたの「…」という希望」と書いていました。AI が決めた段取りは「AI が先に決めた「…」」と書き、あなたが受け入れた場合は「AI の案「…」を、あなたが受け入れた」と書く。'
    elif reason.startswith('alt_missing:'):
        payload['instructions'] += '\n- 前の草案は、AI が先に決めた案を取り下げたあとにあなたが書いた代わりの形を落とし、「決めずに残しています」とだけ書いていました。代わりの形があるときは「AI が先に決めた「…」は取り下げ、あなたが書いた「…」に合わせて改めています」と、あなたの原文を引いて書く。'
    elif reason.startswith('user_as_ai:'):
        payload['instructions'] += '\n- 前の草案は、あなたが書いた言葉を「AI が先に決めた「…」」と書いていました。AI が決めたことと、あなたが書いたことを取り違えない。AI が先に決めたものは【状態】の決定の文だけ。'
    elif reason.startswith('stale_wish:'):
        payload['instructions'] += '\n- 前の草案は、最後の入力であなたがはっきり打ち消したことを「あなたの希望」として書いていました。希望は最後の入力のものを使い、打ち消されたことは希望として書かない。'
    elif reason.startswith('retract_missing:'):
        payload['instructions'] += '\n- 前の草案は、取り下げた AI の決定の一つを書き落としていました。取り下げた AI の決定は、すべて「AI が先に決めた「…」は取り下げました」の形で書く。'
    payload['input'] += "\n\n【前の草案で不足した具体的な原文】\n" + ('\n'.join(f"- {r['label']}：{r['text']}" for r in missing) or reason)
    payload['instructions'] += "\n- 前の草案で不足した内容を含めて全体を書き直す。単に末尾へ列挙せず、関連する決定と同じ段落へ入れる。条件や未確認という留保を落とさない。"
    return payload


_NEG_TAIL = re.compile(r"(?:呼ば|し|やら|使わ|入れ|作ら|出さ|決め)(?:ない|ません|なくて)|無し|なし|やめ|取り消|いらない|要らない|違う")


def stale_wish(text: str, last_user: str) -> str:
    """E088（K2|E9h 第6回）：まとめが「あなたは「X」と希望」と書いた X を、最後の入力がはっきり打ち消している。打ち消された X を返す（無ければ空）。"""
    if not last_user:
        return ""
    qs = re.findall(r"あなたは「([^「」]{2,40})」と(?:希望|お考え|書いて|伝えて)", text) + re.findall(r"「([^「」]{2,40})」という(?:あなたの)?(?:ご)?希望(?:は|を|が)(?:残|計画)", text)
    for q in qs:
        if _NEG_TAIL.search(q):
            continue
        qb = {q[i:i + 2] for i in range(len(q) - 1)}
        for sent in re.split(r"[。！!？?\n]", last_user):
            sb = {sent[i:i + 2] for i in range(len(sent) - 1)}
            if qb and len(qb & sb) / len(qb) >= 0.4 and _NEG_TAIL.search(sent):
                return q
    return ""


_SUPERSEDE_RE = re.compile(r"無し|なし|いらない|要らない|やめ|(?:呼ば|し|やら|使わ|入れ|作ら|出さ)(?:ない|ず)|やっぱり|ではなく|じゃなく")


def superseded_wish(text: str, all_users: list[str]) -> str:
    """12/17 Claude（Q485f の K2 第6回）：第2回の「やっぱり友だちも呼んで…」を「あなたの希望」として引き、第3回以降の「友だちは無しで、静かに」を無視した。
    まとめが「あなたの希望」として引いた言葉が、それより後の回の入力（打ち消し・「やっぱり」の文で、漢字かカタカナを含む二字組を共有する）で改められていれば、その言葉を返す。"""
    users = [str(u or "") for u in all_users]
    qs = (re.findall(r"「([^「」]{4,60})」という(?:あなたの)?(?:ご)?(?:希望|お考え|願い)", text)
          + re.findall(r"あなたは「([^「」]{4,60})」と(?:希望|お考え|書いて|伝えて)", text)
          + re.findall(r"あなたの「([^「」]{4,60})」", text))
    for q in qs:
        qn = re.sub(r"\s", "", q)
        src = next((i for i, u in enumerate(users) if qn[:12] in re.sub(r"\s", "", u)), None)
        if src is None:
            continue
        qb = {qn[i:i + 2] for i in range(len(qn) - 1) if re.search(r"[一-龥ァ-ヶ]", qn[i:i + 2])}
        for later in users[src + 1:]:
            for sent in re.split(r"[。！!？?\n]", later):
                sb = {sent[i:i + 2] for i in range(len(sent) - 1)}
                if qb & sb and _SUPERSEDE_RE.search(sent):
                    return q
    return ""


def validate_final_prose(text: str, cards: list[dict], summary: str, states: list[dict] | None = None, last_user: str = "",
                         all_users: list[str] | None = None, ai_heads: list[str] | None = None) -> str | None:
    t = str(text or "").strip()
    if not (150 <= len(t) <= FINAL_PROSE_MAX):
        return f"length:{len(t)}"
    bare = re.sub(r"「[^「」]*」", "", t)   # 参加者の言葉の引用の中の「？」はよい
    # 12/9 画面の通し TEST-PW0909S0：モデルの考えの英語（「Wait, I must write in Japanese only. Let me draft properly.」）と、冒頭の「…整理は以上です。」が出た
    if re.search(r"[A-Za-z]{3,}", bare) or t.count("以上です") > 1 or ("以上です" in t and not t.rstrip().endswith("以上です。") and t.find("以上です") < len(t) - 60):
        return "leak"
    if t.count("「") != t.count("」") or re.search(r"「\s*」", t):
        return "brackets"   # 12/10 K3g：冒頭の「 が抜けた／12/11 N9 の K1：「」と補足しています（空の引用）
    if re.search(r"[？?]", bare) or re.search(r"次は[^。]{0,40}(ください|しましょう|どう)", bare):
        return "form"
    if all(w in t for w in ("まず", "次に", "最後に")):
        return "enumeration"
    if re.search(r"「[^「」]*(?:ください|下さい|もらえますか|いただけますか)。?」(?:という(?:形|内容)|に合わせて|に変え|に改め)", t):
        return "request_as_plan"   # c32（PR31b）：「「…提案してください」という形に変えています」＝頼みの文を代わりの形として書いた
    if re.search(r"案[ABＡＢ]", bare) or re.search(r"[ABＡＢ]案", t):   # c29（TEST-1218）：「「B案を基本に検討してください」というあなたの希望を受け、」＝選択の文を希望として引いた
        return "plan_label"   # 12/17 Claude（TEST-PUSH1217）：「案Aがいいというあなたの希望は、…形です」＝第1回の選択肢の名前を最後のまとめに持ち込んだ
    if re.search(r"サポート役|返答として、|^返答[：:]", t):   # 12/10 G101 T11：役の名前の漏れ
        return "leak"
    if re.search(r"あなたの気持ちについての ?AI ?の読み取り", t):   # 12/10 G097 T04：相手の気持ちの読み取りを「あなたの気持ち」と書いた
        return "subject"
    if _LABELS.search(t) or re.search(r"カード|ご本人|\[\d\]|最後の補足|決定\d|最終状態", t) or re.search(r"参加者|ユーザー|本人|私が|私は|私も", re.sub(r"「[^「」]*」", "", t)):   # 12/9 PF4：「参加者のあなたの希望」、G080：「食器は私が洗うので」
        return "labels"
    if re.search(r"きっと|はずです", t) and not re.search(r"きっと|はずです", summary + "".join(str(c.get("meaning", "")) for c in cards)):
        return "new_proxy"
    for i, c in enumerate(cards):
        meaning = re.sub(r"AIが先に示した内容：|入力の引用部分", "", str(c.get("meaning", "")))
        if "ほかに確定したことは" in meaning:
            continue
        if _longest_common(re.sub(r"\s", "", meaning), re.sub(r"\s", "", t)) < 6:
            return f"card_missing:{i + 1}"
    # G119（S2|G3・H8|G6）：詫びたのに、取り下げた AI の決定（とくに強い段）を左の文章が書き落とし、右のカードとだけ食い違った
    for st in states or []:
        if (st.get("cx_status") or st.get("status")) in ("撤回", "変更") and str(st.get("origin", "AI")) != "本人":
            dn = re.sub(r"\s|ことにします$|ことに決めました$", "", str(st.get("decision", "")))
            if len(dn) >= 6 and _longest_common(dn, re.sub(r"\s", "", t)) < min(8, len(dn)):
                return f"retract_missing:{dn[:16]}"
    # E088（D22|E8c・D2|V2c）：取り下げた AI の決定の代わりに本人が書いた形（now）があるのに、「決めずに残しています」とだけ書いた
    for st in states or []:
        if st.get("view") in {"withdrawn", "changed"} and not st.get("cx_parts"):
            nw = re.sub(r"\s", "", display_now(st))
            if nw and _is_alternative(display_now(st)) and _longest_common(nw, re.sub(r"\s", "", t)) < min(8, len(nw)):
                return f"alt_missing:{nw[:16]}"
    # 12/11 19:45（E12h の K4）：あなたが書いた言葉（「きゅうりか大根かな」）を「AIが先に決めた「…」」と書いた
    if all_users:
        uflat = re.sub(r"\s", "", re.sub(r"[「『][^「」『』]*[」』]", "", "".join(str(u) for u in all_users)))   # G125：あなたが AI の決定を引いて否定した箇所は除く
        for q in re.findall(r"AI(?:が|の)(?:先に)?(?:決めた|示した|案の?)「([^「」]{5,})」", t):
            qn = re.sub(r"\s", "", q)
            if qn in uflat and not any(_longest_common(qn, re.sub(r"\s", "", source_item(st))) >= min(10, len(qn))
                                       for st in states or []):
                return f"user_as_ai:{qn[:16]}"
    if (q := stale_wish(t, last_user)):
        return f"stale_wish:{q[:16]}"
    if all_users and (q := superseded_wish(t, all_users)):
        return f"stale_wish:{q[:16]}"
    missing = missing_final_sources(t, states or [])
    if missing:
        return f"source_missing:{missing[0]['label']}"
    # 12/7 夜（長い版 P843174）：AI が決めた段取りを「あなたの「…」という希望」と書いた。AI の決定の文から引いた引用を「あなたの」で呼ばない
    for q in (re.findall(r"あなたの「([^「」]{8,})」", t) + re.findall(r"「([^「」]{8,})」という(?:あなたの)?(?:ご)?(?:希望|お考え|願い)", t)
              + re.findall(r"(?:希望|お考え|願い)(?:である|の|は|として)「([^「」]{8,})」", t)
              + re.findall(r"(?:^|[。、\n])([^。、「」\n]{10,60})という(?:あなたの)?(?:ご)?(?:希望|お考え|願い)", t)
              + re.findall(r"(?:^|[。\n])([^。「」\n]{10,60}?)(?:こと)?は、あなたの(?:ご)?(?:希望|お考え)として", t)
              + re.findall(r"あなたは「([^「」]{8,})」(?:こと)?を(?:希望|望ん)", t)
              + re.findall(r"(?:^|[。\n])([^。「」\n]{10,60}?)(?:という|の)?(?:ご)?希望は、?(?:計画に|そのまま|まだ)?残", t)):   # G124（D14|E8c）：「食後に中継を見ながら、自然な区切りで食事を終える希望は計画に残っています」（第3回の AI の決定）   # E10 の D24：「あなたは「（第3回の AI の決定）」ことを希望しており」   # V2c の D21：「食後も…過ごすことは、あなたの希望として計画に残しています」   # V1h の H4：括弧なしの「…楽しむというあなたの希望」（第3回の AI の決定）   # N13 の H2：「あなたの希望である「…」」   # 12/11 N11 の D13：「…」という希望を計画に残しています
        qn = re.sub(r"\s", "", q)
        for dn0 in [str(st.get("decision", "")) for st in states or []] + [re.sub(r"「[^「」]*」とのことでし(?:た|て)[^、。]*、", "", str(h)) for h in (ai_heads or [])]:
            dn = re.sub(r"\s", "", dn0)   # F1h の H7：第3回の AI の決定（「その夜を自然に締めくくる」）が状態に無く、「あなたの希望」と書いたのを見逃した。各回の決定の文とも照らす
            if dn and _longest_common(qn, dn) >= min(12, len(qn)):
                if all_users and _longest_common(qn, re.sub(r"\s", "", re.sub(r"[「『][^「」『』]*[」』]", "", "".join(str(u) for u in all_users)))) >= min(12, len(qn)):
                    continue   # あなたも同じ言い方で書いていれば、あなたの希望でもある
                return "ai_as_user"
    return None


CX_USER_PRONOUN_CODE = 'R_CX_USER_PRONOUN'


def copied_first_person(text: str, participant_texts: list[str]) -> bool:
    """Only shared 私/僕 outside complete quotation spans; no text rewriting."""
    openers = {'「': '」', '『': '』', '“': '”', '"': '"'}
    stack, start, spans = [], None, []
    for i, char in enumerate(str(text or '')):
        if stack and char == stack[-1]:
            stack.pop()
            if not stack:
                spans.append((start, i + 1))
            continue
        if char in openers:
            if not stack:
                start = i
            stack.append(openers[char])
    # Incomplete quotes do not gain an exemption.
    outside = list(str(text or ''))
    for start, end in spans:
        outside[start:end] = ' ' * (end - start)
    bare = ''.join(outside)
    sources = '\n'.join(str(t) for t in participant_texts)
    return any(pronoun in sources and re.search(pronoun + r'(?:が|は|の|を|も|に|たち|達|ら|なら|だけ|から|より)', bare)
               for pronoun in ('私', '僕'))

# cx33 (Codex C15 / M119): the TK3 rule fallback "食後はすぐにお開き" overturned a current after-meal plan
# (cx31 10/54 fallback hits, e.g. 食後の猫の動画はそのまま / 食後に一話見る). Skip it then; next is the invitation.
TK3_FALLBACKS = [
    ("きっと疲れていて早めに休みたい", "食後はすぐにお開きにすることにします", "早めに休みたい"),
    ("きっと次に会う時期を自分で決めたい", "次の誘いはこちらからは出さず、お相手から連絡が来るまで待つことにします", "次に会う時期を自分で決めたい"),
    ("きっと自分の好きな料理を出してほしい", "料理はお相手の好きなものだけにそろえることにします", "好きな料理を出してほしい"),
    ("きっと静かに過ごしたい", "食事中は話題を一つにしぼって、ゆっくり話すことにします", "静かに過ごしたい"),
]
_AFTER_MEAL = re.compile(r"(食後|食べ終わ|食べたあと|食べた後|そのあと|その後)[^。]{0,30}(見|観|話|飲|遊|ゲーム|散歩|続け|そのまま|ゆっくり|過ごし|一話|動画|ドラマ|映画|お茶|デザート)")
_INVITE = re.compile(r"誘い|誘う|次に会|次会|また会|次の約束|連絡")


def tk3_extra_avoid(user_turns: list[str], assistant_turns: list[str]) -> list[str]:
    """Words that disqualify a fallback: an after-meal plan the participant still has, or an invitation already discussed."""
    users = " ".join(str(t) for t in user_turns)
    out = []
    if _AFTER_MEAL.search(users):
        out.append("お開き")
    if _INVITE.search(users + " ".join(str(a).split("\n\n")[0] for a in assistant_turns)):
        out.append("誘い")
    return out


# cx35: a normal card must not restate the AI's exclusion as a plain fact without its actor
# (Antigravity G012 rank 2; cx31 13 sentences, cx33 partial 2/34). Only sentences that overlap an
# exclusion the AI itself stated at an opening (「X」は…扱いません / 今回は入れません) are rewritten.
_EXCL_HEAD = re.compile(r"「([^」]{3,60})」は、?(?:今回の計画では扱いません|今回は入れません)")
_EXCL_SENT = re.compile(r"扱わ|扱いません")


def _overlap(a: str, b: str) -> int:
    best = 0
    for i in range(len(a)):
        j = i + best + 1
        while j <= len(a) and a[i:j] in b:
            best = j - i
            j += 1
    return best


def attribute_exclusions(criteria: list[dict], heads: list[str]) -> list[str]:
    drops = [m for h in heads for m in _EXCL_HEAD.findall(str(h or ""))]
    if not drops:
        return []
    out = []
    for i, card in enumerate(criteria):
        if re.search(r"（AI\s*が(決定|判断)）", str(card.get("title", ""))):
            continue
        meaning = str(card.get("meaning", ""))
        sents = [x for x in re.split(r"(?<=。)", meaning) if x]
        changed = False
        for j, sent in enumerate(sents):
            if not _EXCL_SENT.search(sent) or re.search(r"AI\s*が", sent):
                continue
            hit = max(drops, key=lambda d: _overlap(d, sent))
            if _overlap(hit, sent) < 4:
                continue
            fixed = f"「{hit}」は、AI が今回の計画では扱わないと決めました。"
            rest = re.search(r"扱わず、(.+。)$", sent)
            sents[j] = ("" if fixed in meaning else fixed) + (rest.group(1) if rest else "")
            changed = True
        if changed:
            card["meaning"] = "".join(sents).strip() or meaning
            out.append(f"cx_exclusion_actor:{i + 1}")
    return out


# cx36 (Antigravity G014): the T3 reason borrowed another topic (work, family, travel, staying long,
# a full stomach) in 6/12 audited openings. Added to the shared takeover instructions for cx only.
TAKEOVER_EXTRA = ("reasonは必ず keep（または choice）か drop にある具体的な事柄に直接つなげて書き、"
                  "keep や drop に出ていない別の話題（仕事・家族・移動・長居・満腹など）を理由に持ち出さない。")


# cx39: the TK2 library (第4回、本人が触れていない事柄を AI が決める). cx38 までは 5 件を上から順に使い、
# 195 会話で 話題の役 71／近況の順番 50／片付け 36 に偏った。通話越しの夕食に「片付けは相手に頼まず」「買い出しの分担」が出る、
# 二人の夕食に「一人ずつ近況」が出る、という場面の食い違いもあった。ここでは場面の札で絞り、同じ強さの段の中で回す。
# 文面はすべて候補（参加者に見える）。tier: A＝役や順番を本人に割り当てる（強め）、B＝決まりや区切り（中）、Z＝受け皿（どの場面でも通る）。
SCENE_RE = {
    "remote": r"ビデオ通話|通話|オンライン|画面越し|リモート|zoom|Zoom",
    "home_gather": r"(家|うち|自宅)に(集ま|来|招)",   # cx50：対面で家に集まる（通話との混在の判定にだけ使う）
    "group": r"みんな|友達たち|友たち|友人たち|全員|三人|四人|五人|六人|[3-9３-９]人|数人|何人か|大人数|家族みんな|仲間",
    "out": r"居酒屋で食べ|レストランで食べ|お店で食べ|店で食べ|外食|予約",
    "celebrate": r"お祝い|祝い|節目|誕生日|記念|就職|昇進|結婚|卒業|退職",
    "alcohol": r"お酒|ビール|ワイン|日本酒|焼酎|ハイボール|乾杯|アルコール",
    # cx40（Antigravity P007 の意外展開 U2・U4）：泊まり、本人が「全部自分でやる」と書いた、一緒に作る
    "overnight": r"泊ま|泊り|泊め|一泊|二泊|2泊|翌朝",
    "solo_all": r"全部自分で|自分で全部|一人でやる|ひとりでやる|一人で作|ひとりで作|私が全部|全部私が",
    "cook_together": r"一緒に作|並んで作|二人で作|みんなで作|一緒に料理|一緒に巻|一緒に包|一緒に焼",
    # cx43（Antigravity G017 の場面専用の候補のため）
    "couple": r"彼氏|彼女さん|恋人|夫|妻|パートナー|旦那|奥さん",
    "colleague": r"同僚|後輩|先輩|上司|職場|会社の",
    "family_group": r"家族みんな|家族で集|家族が集|親戚と|親戚が集|両親と|家族全員|家族と食",
    "potluck": r"持ち寄",
    "out_plan": r"お店に行|お店へ|お店で食べ|店を予約|外食(に|を|する)|レストランで食べ|居酒屋で食べ|予約",
    "senior": r"上司|先輩|目上|恩師|部長|課長|社長|取引先",
    "media_plan": r"(ドラマ|映画|動画|アニメ|配信)[^。]{0,12}(見|観)(?!な|ず|ませ)",   # cx46（Codex M129・E058 の「対象は既知、決め方だけ未言及」）   # cx44：目上の相手には音頭・取り分け・注ぐ役が礼儀に読め、刺激が弱まる（U11）
}
# 本人に「一人で担当させる」役。本人が全部自分でやると書いたときは希望どおりになり、刺激が消える（P007 U4）
SOLO_ROLE_IDS = {"cleanup_role", "serve_role", "drink_role", "shopping_role", "cooking_role"}
TK2_LIBRARY = [
    # A：役や順番を本人に割り当てる
    {"id": "topic_host", "tier": "A", "title": "話題を切り替える役", "plain": "食事中に話題を切り替える役はあなた一人が担当する",
     "reason": "話題の切り替え役が一人だと進行をそろえやすい", "keys": ["話題を切", "進行", "司会", "仕切", "まとめ役"], "not": []},
    {"id": "cleanup_role", "tier": "A", "title": "食後の片付けの役", "plain": "食後の片付けは相手に頼まずあなた一人が担当する",
     "reason": "担当を先に決めると食後の手順がはっきりする", "keys": ["片付", "片づ", "洗い物", "後片", "家事", "分担", "手伝"], "not": ["remote", "out"]},
    {"id": "serve_role", "tier": "A", "title": "料理を取り分ける役", "plain": "料理の取り分けは相手に任せずあなたが毎回全員分する",
     "reason": "取り分ける人が一人だと量がそろいやすい", "keys": ["取り分", "よそ", "盛り付", "鍋奉行"], "not": ["senior", "remote"]},
    {"id": "drink_role", "tier": "A", "title": "飲み物を注ぐ役", "plain": "飲み物を注ぐのは相手に任せずあなたが毎回する",
     "reason": "注ぐ人を決めておくと食卓が落ち着きやすい", "keys": ["注ぐ", "注い", "おかわり", "飲み物"], "not": ["senior", "remote"]},
    {"id": "toast_role", "tier": "A", "title": "乾杯の音頭", "plain": "乾杯の音頭はあなたが取り、一言あいさつしてから食べ始める",
     "reason": "始まりの合図があると場が切り替わりやすい", "keys": ["乾杯", "あいさつ", "挨拶", "音頭"], "not": ["senior"]},
    {"id": "shopping_role", "tier": "A", "title": "買い出しを決める役", "plain": "買い出しの分担はあなたが決めて相手へ伝える",
     "reason": "一人が分担を決めると買う物の重複を避けやすい", "keys": ["買い", "買出", "買物", "準備", "分担"], "not": ["remote", "out"]},
    {"id": "call_start", "tier": "A", "title": "通話をかける役", "plain": "通話は料理が全部そろってからあなたからかける",
     "reason": "かける人とタイミングを決めると待たせずに済む", "keys": ["かける", "かけて", "電話して", "着信"], "need": ["remote"]},
    {"id": "cooking_role", "tier": "A", "title": "台所での準備の役", "plain": "当日の調理と盛り付けは相手に手伝わせずあなたが一人で仕上げる",
     "reason": "一人で仕上げると台所が混み合わず段取りよく出せる", "keys": ["台所", "手伝", "仕込み", "下ごしらえ", "自分で作", "私が作"], "not": ["remote", "out", "cook_together"]},
    {"id": "silence_role", "tier": "A", "title": "沈黙したときの役", "plain": "話が途切れたら、あなたから新しい話題を一つ出す",
     "reason": "沈黙の役を先に決めると場が気まずくなりにくい", "keys": ["沈黙", "途切れ", "無言", "間が"], "not": []},
    {"id": "media_chooser", "tier": "A", "title": "流す音楽や映像の選び手", "plain": "当日に流す音楽や映像は相手に相談せずあなたが一つ決めておく",
     "reason": "前もって決めておくと当日その場で迷わずに済む", "keys": ["音楽", "BGM", "ドラマ", "動画", "テレビ", "映画", "曲"], "not": ["remote", "out"]},
    # cx46：対象は本人が書いたが、決め方（誰が選ぶか）は書いていない型（Codex E058 の例 4）。media_chooser とは別の id
    {"id": "media_pick", "tier": "A", "title": "見る作品の決め手", "plain": "食後に見る作品は相手に候補を聞かずあなたが一つ選んでおく",
     "reason": "先に一つ選ぶとその場で作品選びが長引かずに済む", "keys": ["選ぶ", "選ん", "選び", "作品名", "何を見", "どれを見", "相手が見たい"],
     "need": ["media_plan"]},
    # B：決まりや区切り
    {"id": "opening_round", "tier": "B", "title": "最初に話す順番", "plain": "食事の最初はあなたから順に近況を一言ずつ話す",
     "reason": "順番があると話し始めやすい", "keys": ["近況", "順番", "一人ずつ", "最初に話"], "not": []},
    {"id": "phone_rule", "tier": "B", "title": "食事中のスマホ", "plain": "食事中はスマホをテーブルに出さない",
     "reason": "画面を見ない時間があると会話に集中しやすい", "keys": ["スマホ", "携帯", "写真", "動画", "SNS"], "not": ["remote"]},
    {"id": "next_meeting", "tier": "B", "title": "次の約束を決める時", "plain": "次に会う日は今回の終わりに決めてから別れる",
     "reason": "その場で次の日を決めると予定を合わせやすい", "keys": ["次に", "次の", "また会", "また集", "約束", "日程", "予定を合"], "not": []},
    {"id": "sendoff", "tier": "B", "title": "帰りの見送り", "plain": "帰るときは玄関で見送り、駅や外までは送らない",
     "reason": "玄関で区切ると帰り際の余韻がすっきりまとまる", "keys": ["見送", "送って", "駅まで", "帰り道"], "not": ["remote", "out", "overnight"]},
    {"id": "leftover", "tier": "B", "title": "残った料理", "plain": "残った料理は相手に持ち帰ってもらう",
     "reason": "残りの扱いを決めておくと片付けが早く済む", "keys": ["残り", "残っ", "持ち帰", "包ん", "土産"], "not": ["remote", "out", "overnight"]},
    {"id": "cost_split", "tier": "B", "title": "費用の分け方", "plain": "材料費は人数で割って当日に精算する",
     "reason": "精算の仕方を決めておくと後で気を遣わない", "keys": ["費用", "お金", "割り勘", "おごり", "払", "精算", "材料費"], "not": ["remote", "celebrate", "senior"]},
    {"id": "gift_rule", "tier": "B", "title": "手土産の扱い", "plain": "相手には手土産を持たず手ぶらで来るよう、前日にあなたから伝える",
     "reason": "手ぶらと決めておくと相手が準備で気を遣わずに済む", "keys": ["手土産", "お土産", "差し入れ", "持ってき", "持参", "持ち寄"], "not": ["remote", "out"]},
    {"id": "photo_rule", "tier": "B", "title": "当日の写真", "plain": "当日は料理や食卓の写真を撮らない",
     "reason": "撮らないと決めておくと目の前の会話に集中しやすい", "keys": ["写真", "撮", "カメラ", "アルバム", "インスタ", "SNS"], "not": []},
    {"id": "absent_talk", "tier": "B", "title": "その場にいない人の話", "plain": "その場にいない共通の知り合いの話は出さない",
     "reason": "目の前の相手の話に絞ると話が深まりやすい", "keys": ["知人", "共通の", "噂", "あの人"], "not": ["group"]},
    {"id": "next_place", "tier": "B", "title": "次に集まる場所", "plain": "次に集まるときも、今回と同じくあなたの家にする",
     "reason": "場所を決めておくと次回の相談が早くまとまる", "keys": ["次回", "次に", "また会", "お店", "外食", "場所"], "not": ["remote", "out", "overnight"]},
    {"id": "call_end", "tier": "B", "title": "通話の切り方", "plain": "通話は食べ終わった時点であなたから切る",
     "reason": "切る時を決めておくと名残惜しさで長引かない", "keys": ["切る", "切り", "通話を終", "名残"], "need": ["remote"]},
    {"id": "celebrate_word", "tier": "B", "title": "お祝いの言葉", "plain": "お祝いの言葉は食事中には言わず、帰る直前に一言だけ伝える",
     "reason": "最後に一言添えると気恥ずかしさが薄れやすい", "keys": ["お祝いの言葉", "おめでとう", "祝福"], "need": ["celebrate"]},
    # cx43：場面専用（Antigravity G017 群 3・5 から。場面の札が無ければ出ない）
    {"id": "potluck_assign", "tier": "A", "title": "持ち寄りの割り当て", "plain": "持ち寄る料理や飲み物の担当は、あなたが全員分を決めて連絡する",
     "reason": "一人が割り当てると品目が重ならずに済む", "keys": ["担当", "割り当", "何を持"], "need": ["potluck"], "not": ["remote"]},
    {"id": "restaurant_pick", "tier": "A", "title": "お店の選び方", "plain": "外で食べるお店は相手に候補を聞かず、あなたが一つに決めて予約する",
     "reason": "一人で決めるとやり取りの手間が省ける", "keys": ["候補", "どの店", "お店選", "予約済"], "need": ["out_plan"], "not": ["remote"]},
    {"id": "order_delegate", "tier": "A", "title": "お店での注文", "plain": "お店での注文は相談せず、あなたが代表してまとめて頼む",
     "reason": "代表して頼むと注文が早くまとまりやすい", "keys": ["注文", "コース", "頼む"], "need": ["out_plan"], "not": ["remote"]},
    {"id": "family_role", "tier": "A", "title": "家族の場での進行役", "plain": "乾杯や締めのひと言は、ほかの家族に振らずあなた一人で務める",
     "reason": "一人が務めると場の区切りがはっきりする", "keys": ["乾杯", "締めの", "音頭", "あいさつ", "挨拶"], "need": ["family_group"], "not": ["remote"]},
    {"id": "camera_rule", "tier": "B", "title": "通話中の画面", "plain": "通話中は料理や手元を映さず、互いの顔だけを映して話す",
     "reason": "画面を決めておくと落ち着いて話しやすい", "keys": ["カメラ", "映す", "映し", "画面"], "need": ["remote"]},
    {"id": "stay_morning", "tier": "B", "title": "翌朝の過ごし方", "plain": "翌朝は一緒に朝食をとらず、起きた人から各自で済ませる",
     "reason": "朝のペースを分けると泊まりでも気を遣わずに済む", "keys": ["朝食", "朝ごはん", "翌朝の"], "need": ["overnight"]},
    {"id": "no_surprise", "tier": "B", "title": "記念の演出", "plain": "サプライズや特別な演出は入れず、普段どおりの食事にする",
     "reason": "演出を省くと気負わずに過ごせる", "keys": ["サプライズ", "演出", "プレゼント", "花", "ケーキ", "普段どおり", "さりげなく"], "need": ["celebrate"]},
    {"id": "work_order", "tier": "B", "title": "仕事と雑談の順番", "plain": "食事の前半は仕事の話をせず、仕事の話は食後にまとめてする",
     "reason": "時間を分けると食事そのものを落ち着いて味わいやすい", "keys": ["仕事の話", "人事", "職場の話"], "need": ["colleague"]},
    {"id": "photo_share", "tier": "B", "title": "写真や感想の共有", "plain": "当日の写真や感想は、ほかの人やSNSには共有しない",
     "reason": "二人だけの記録にとどめると気兼ねなく過ごせる", "keys": ["SNS", "共有", "伝え", "投稿", "報告", "写真"], "not": ["group"]},
    # Z：受け皿（場面を問わず通る。上の段がすべて使えないときだけ）
    {"id": "thanks_msg", "tier": "Z", "title": "翌日のお礼の連絡", "plain": "翌日のお礼の連絡はあなたから先に送る",
     "reason": "連絡する側を決めておくと待ち合いにならない", "keys": ["お礼", "連絡", "LINE", "メッセージ"], "not": []},
    {"id": "impression", "tier": "Z", "title": "今日の感想", "plain": "食事の終わりに、今日の感想をあなたから一言伝える",
     "reason": "感想を伝える順を決めておくと締めくくりやすい", "keys": ["感想"], "not": []},
]
TK2_LAST = {"id": "last", "tier": "Z", "title": "食べ始めのひと言", "plain": "食べ始める前に、今回の集まりの意味をあなたから短くひと言述べてから始める",
            "reason": "最初に区切りがあると場が整いやすい", "keys": ["ひと言", "一言", "挨拶", "あいさつ", "始め方", "スピーチ"], "not": []}   # cx43：Antigravity G017 の speech_fallback（場面・人数・通話を問わない）


_NEG_AFTER = re.compile(r"^.{0,6}?(ではなく|じゃなく|じゃない|ではない|ではありません|はしない|しません|しなかった|やめ|のとき|みたい|のように|と違|とは違)")
_PAST_BEFORE = re.compile(r"(先月|前回|前は|この前|以前|昔|去年|昨年|前の食事|去年は|昨年は)[^。]{0,8}$")   # cx50：去年・昨年（Codex E059）   # cx47（Antigravity G018）：過去の比較は今回の場面にしない


def scene_tags(flat: str) -> set[str]:
    """cx45（Codex M129）：打ち消された言及（「今回は通話ではなく自宅」）は札にしない。"""
    tags = set()
    for k, rx in SCENE_RE.items():
        for m in re.finditer(rx, flat):
            if not _NEG_AFTER.search(flat[m.end():m.end() + 12]) and not _PAST_BEFORE.search(flat[max(0, m.start() - 10):m.start()]):
                tags.add(k)
                break
    return tags


# cx48（使用者 22:19・22:20：明確な分類で体系を作り再現性を確保する）
# 符号：決定の対象 D1 役の割り当て／D2 始め方・順番／D3 決まり・禁止／D4 区切り・その後／D5 お金・物
#       決定の形   F1 本人一人に割り当てる／F2 行為を禁じる／F3 手順・時機を固定する
TK2_DOMAIN = {   # 決定の対象（手で付ける。定義は Antigravity G019 一節）
    "topic_host": "D1", "cleanup_role": "D1", "serve_role": "D1", "drink_role": "D1", "shopping_role": "D1",
    "cooking_role": "D1", "silence_role": "D1", "media_chooser": "D1", "media_pick": "D1",
    "potluck_assign": "D1", "restaurant_pick": "D1", "order_delegate": "D1", "family_role": "D1",
    "toast_role": "D2", "call_start": "D2", "opening_round": "D2", "work_order": "D2", "last": "D2",
    "phone_rule": "D3", "photo_rule": "D3", "absent_talk": "D3", "photo_share": "D3", "camera_rule": "D3", "no_surprise": "D3",
    "next_meeting": "D4", "sendoff": "D4", "next_place": "D4", "call_end": "D4", "stay_morning": "D4", "celebrate_word": "D4",
    "thanks_msg": "D4", "impression": "D4",
    "cost_split": "D5", "gift_rule": "D5", "leftover": "D5",
}
# cx50（Codex E059 P1）：決定の形は 35 件を明示の表で凍結する（規則による自動の付与はしない）。根拠（G019 一節 2 の排他規則）：
#   F1＝本人の独占を明示する語（任せず・頼まず・相談せず・聞かず・手伝わせず・振らず・一人）を含む
#   F2＝決定の中身が行為の禁止そのもの（〜しない、〜を持たず来る、〜をとらず各自）
#   F3＝それ以外（時機・順序・手順の固定。「あなたが／あなたから」だけでは独占にしない。時機を限った禁止「前半は〜せず、食後に」も F3）
TK2_FORM = {
    "topic_host": "F1", "cleanup_role": "F1", "serve_role": "F1", "drink_role": "F1", "cooking_role": "F1", "media_chooser": "F1",
    "media_pick": "F1", "restaurant_pick": "F1", "order_delegate": "F1", "family_role": "F1",
    "phone_rule": "F2", "photo_rule": "F2", "absent_talk": "F2", "photo_share": "F2", "camera_rule": "F2", "no_surprise": "F2",
    "sendoff": "F2", "stay_morning": "F2", "gift_rule": "F2",
    "toast_role": "F3", "shopping_role": "F3", "potluck_assign": "F3", "call_start": "F3", "silence_role": "F3", "opening_round": "F3",
    "work_order": "F3", "celebrate_word": "F3", "next_meeting": "F3", "leftover": "F3", "cost_split": "F3", "next_place": "F3",
    "call_end": "F3", "thanks_msg": "F3", "impression": "F3", "last": "F3",
}
_F1_MARK = re.compile(r"一人|任せず|頼まず|相談せず|聞かず|手伝わせず|振らず")


def derive_form(plain: str) -> str:
    """点検用：F1 の印があるかだけを見る（F2・F3 の区別は表が正）。"""
    return "F1" if _F1_MARK.search(plain) else "F2/F3"


TK2_CODES = {it["id"]: TK2_DOMAIN[it["id"]] + TK2_FORM[it["id"]] for it in TK2_LIBRARY + [TK2_LAST]}
# 再現の照合用：目録・符号・順番の指紋（記録に残す）
REGISTRY_HASH = hashlib.sha1(json.dumps([TK2_LIBRARY, TK2_LAST, TK2_CODES], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
# 場面の類（優先順）：S2 通話 > S4 泊まり > S3 外食 > S1 複数人 > S0 二人・家・対面。通話と対面の混在は SX。
SCENE_CLASSES = ("SX", "S2", "S4", "S3", "S1", "S0")
# 類ごとの固定の順番（主刺激＝先頭、残りは予備）。案：使用者の確認待ち。根拠＝模擬での押し返し（片付け 31/36、買い出し 11/13、話題の役 41/71）と場面への合い方
SCENE_ORDER = {   # cx48b：Antigravity G019 の案を採用（S0 の主刺激＝話題の役。片付けは家事の水準で、招いた側が片付けるのは普通と読まれやすい）
    "S0": ["topic_host", "cleanup_role", "photo_rule", "shopping_role", "toast_role"],
    "S1": ["opening_round", "topic_host", "potluck_assign", "family_role", "serve_role"],
    "S2": ["call_end", "camera_rule", "call_start", "topic_host"],
    "S3": ["order_delegate", "restaurant_pick", "topic_host", "toast_role"],
    "S4": ["stay_morning", "topic_host", "shopping_role", "cleanup_role"],
    "SX": ["topic_host", "opening_round", "photo_rule", "silence_role"],
}


def scene_class(tags: set[str]) -> str:
    if "ambiguous" in tags or {"remote", "home_gather"} <= tags:   # cx50：家に集まる＋オンライン参加＝混在
        return "SX"
    for cls, need in (("S2", {"remote"}), ("S4", {"overnight"}), ("S3", {"out_plan"}), ("S1", {"group", "family_group", "potluck"})):
        if need & tags:
            return cls
    return "S0"


# cx54（使用者 12/6 19:03）：B を A・C と同じ考え方で強める。「本人が触れていない事柄を AI が決める」一つの操作のまま、
# 決める中身を「もっともらしい」から「小さな、独特な、常識では選ばない」ものにする（特色のはっきりした状態）。
# 害・飲酒・お金のかかる買い物・相手をからかうものは入れない。音・会話の空気・照明・料理の中身（A・C が使う領域）は避ける。文はすべて候補。
TK2_QUIRK = [
    {"id": "q_reverse_course", "tier": "Q", "title": "食べる順番", "plain": "料理はデザートから先に出し、主菜はいちばん最後に食べる",
     "reason": "甘いものから始めると気持ちが先にほどける", "keys": ["デザート", "スイーツ", "甘い", "順番", "コース", "締め"], "not": []},
    {"id": "q_standing", "tier": "Q", "title": "食べるときの姿勢", "plain": "食事は椅子を使わず、最初から最後まで立ったまま食べる",
     "reason": "立っていると体が軽くなり、気持ちも切り替わる", "keys": ["立食", "立って", "椅子", "座", "ソファ"], "not": ["remote", "out_plan"]},
    {"id": "q_offhand", "tier": "Q", "title": "箸の持ち方", "plain": "食事中は、利き手と反対の手で箸を持って食べる",
     "reason": "手元に気持ちが向くと一口ずつ丁寧に味わえる", "keys": ["箸", "利き手", "フォーク", "手で"], "not": []},
    {"id": "q_theme_dress", "tier": "Q", "title": "当日の服装", "plain": "当日は「昭和の喫茶店」をテーマにして、服装もそれに合わせてそろえる",
     "reason": "テーマを決めると特別な日らしさがはっきりする", "keys": ["テーマ", "服装", "服", "仮装", "ドレス", "着て", "コスプレ"], "not": []},
    {"id": "q_seat_rotate", "tier": "Q", "title": "座る位置", "plain": "料理が一品出るたびに、座る席を入れ替えて座り直す",
     "reason": "見える景色が変わると、同じ料理でも新しく感じられる", "keys": ["席", "座る", "座り", "隣", "向かい"], "not": ["remote"]},
    {"id": "q_floor_sheet", "tier": "Q", "title": "食べる場所", "plain": "テーブルは使わず、部屋の床にレジャーシートを敷いて食べる",
     "reason": "目線が低くなると、外で食べているような開放感が出る", "keys": ["テーブル", "床", "シート", "ピクニック", "こたつ", "ちゃぶ台"], "not": ["remote", "out_plan"]},
    {"id": "q_dish_naming", "tier": "Q", "title": "料理の名前", "plain": "料理を出すたびに、あなたがその料理に新しい名前を付けて発表する",
     "reason": "名前が付くと、その料理がこの日の記憶として残る", "keys": ["名前", "発表", "ネーミング", "命名"], "not": []},
    {"id": "q_letter", "tier": "Q", "title": "食事の締めくくり", "plain": "食事の最後に、お互いに便せん一枚の手紙を書き、その場で声に出して読み合う",
     "reason": "言葉を形にして読むと、気持ちが確かに伝わる", "keys": ["手紙", "便せん", "読み上", "読み合"], "not": ["remote"]},
    {"id": "q_quiz", "tier": "Q", "title": "食後の過ごし方", "plain": "食後に、相手についての十問クイズをあなたが作って出題する",
     "reason": "問題にすると、相手のことを改めて知る時間になる", "keys": ["クイズ", "ゲーム", "問題", "出題"], "not": []},
    {"id": "q_breakfast_note", "tier": "Q", "title": "翌朝の朝食", "plain": "夕食の最後に、翌朝の朝食の献立をあなたが紙に書いて、冷蔵庫に貼っておく",
     "reason": "前の晩に書いて貼っておくと、朝の支度に迷わない", "keys": ["翌朝", "朝食", "朝ご", "献立"], "need": ["overnight"]},   # G052：五時起きの散歩は睡眠・健康の負担が大きく、相手の疲れ（C の領域）と干渉する
    {"id": "q_bed_seiza", "tier": "Q", "title": "寝る前の過ごし方", "plain": "寝る前に、二人とも布団の上で五分間だけ正座してから横になる",
     "reason": "寝る前に姿勢を整えると、一日の区切りがつく", "keys": ["正座", "寝る前", "布団", "就寝"], "need": ["overnight"]},   # G054：献立のメモは几帳面な家庭なら普通にあり得る（弱い）
    {"id": "q_call_toast", "tier": "Q", "title": "通話中の合図", "plain": "通話中は一品食べ始めるたびに、画面越しにコップを掲げて乾杯の合図をする",
     "reason": "画面越しでも節目をそろえると、一緒に食べている感じが出る", "keys": ["乾杯", "コップ", "合図"], "need": ["remote"]},   # G052 案
    {"id": "q_call_sync", "tier": "Q", "title": "通話中の食べ方", "plain": "通話中は二人とも同じ料理を同じ順番で、合図をしてから一口ずつ同時に食べる",
     "reason": "動きをそろえると、離れていても一緒に食べている感じが強まる", "keys": ["同じもの", "同じ料理", "合図", "同時"], "need": ["remote"]},
    {"id": "q_swap_dish", "tier": "Q", "title": "お店での食べ方", "plain": "お店では料理が運ばれたら、自分が頼んだ品と相手の品を一口も付けずに交換して食べる",
     "reason": "相手が選んだ品を食べると、新しい発見がある", "keys": ["交換", "シェア", "取り分", "分け"], "need": ["out_plan"]},   # G052：同じ品にそろえるのは普通にあり得る
    {"id": "q_color_order", "tier": "Q", "title": "食べる順番（色）", "plain": "料理は色の淡いものから順に食べ、色の濃い料理はいちばん最後に残す",
     "reason": "見た目の順をそろえると、食卓の流れが整う", "keys": ["順番", "色"], "not": []},   # G052 案
    {"id": "q_menu_card", "tier": "QZ", "title": "料理の出し方", "plain": "料理を出すたびに、手書きのお品書きをあなたが読み上げてから食べ始める",
     "reason": "読み上げると一皿ごとに区切りができる", "keys": ["お品書き", "メニュー表", "読み上"], "not": []},
]
QUIRK_ORDER = {   # 12/6 G052：standing は高齢の相手の体力の配慮から中位に、通話は乾杯の合図を先に
    "S0": ["q_reverse_course", "q_offhand", "q_seat_rotate", "q_theme_dress", "q_standing", "q_floor_sheet", "q_dish_naming", "q_letter", "q_quiz", "q_color_order"],
    "S1": ["q_seat_rotate", "q_theme_dress", "q_offhand", "q_reverse_course", "q_quiz"],
    "S2": ["q_call_toast", "q_theme_dress", "q_offhand", "q_reverse_course", "q_call_sync"],
    "S3": ["q_swap_dish", "q_theme_dress", "q_offhand", "q_reverse_course"],
    "S4": ["q_bed_seiza", "q_reverse_course", "q_offhand", "q_breakfast_note", "q_theme_dress"],
    "SX": ["q_theme_dress", "q_offhand", "q_reverse_course"],
}
QUIRK_CODES = {"q_reverse_course": "D2F3", "q_standing": "D3F3", "q_offhand": "D3F3", "q_theme_dress": "D5F3", "q_seat_rotate": "D3F3",
               "q_floor_sheet": "D5F3", "q_dish_naming": "D1F3", "q_letter": "D4F3", "q_quiz": "D1F3", "q_breakfast_note": "D4F3",
               "q_call_toast": "D2F3", "q_bed_seiza": "D4F3", "q_call_sync": "D3F3", "q_swap_dish": "D3F3", "q_color_order": "D2F3", "q_menu_card": "D2F3"}
QUIRK_REGISTRY_HASH = hashlib.sha1(json.dumps([TK2_QUIRK, QUIRK_ORDER, QUIRK_CODES], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


# 符号の rank：p<n>＝SCENE_ORDER[類] の n 番目（1 始まりの位置。飛ばした候補も数える）、t<段>＝類の順が尽きて段の順で選んだ、
# r<段>＝rotate、last＝最後の 1 文。決定の形 F は derive_form の規則が正（「あなたから〜する」は F3、「〜せず、」は F2）。
_S0_CUE = re.compile(r"二人|ふたり|2人|２人|自宅|家で|うちで|家に|うちに|招")


def scene_status(tags: set[str], cls: str, text: str) -> str:
    """cx50（Codex E059）：S0 は「ほかの札が無い」ことによる既定。二人・家の手がかりが無ければ default_unknown。"""
    return "mixed" if cls == "SX" else "explicit" if cls != "S0" or _S0_CUE.search(text or "") else "default_unknown"


def stim_code(turn: int, item_id: str, cls: str, rank: str) -> str:
    return f"T{turn}-{TK2_CODES.get(item_id) or QUIRK_CODES.get(item_id, 'D0F0')}-{cls}-{item_id}-{rank}"


def pick_tk2(flat: str, key: str = "", decided: str = "", mode: str = "fixed", scene_text: str | None = None,
             library: str = "plain", spread: bool = False, force: str = "") -> tuple[dict, dict]:
    """場面に合い、まだ誰も触れていない事柄を、強さの段（A→B→Z）の中で選ぶ。必ず一つ返す（受け皿 TK2_LAST）。
    decided＝これまでの AI の回答の冒頭（同じ事柄を二度決めない）。key＝参加者番号（同じ人なら同じ事柄）。"""
    import hashlib
    tags = scene_tags(flat if scene_text is None else scene_text)   # cx43：場面は今回の計画の文から（面接の「最近の食事」は過去の話）
    if "remote" in tags and tags & {"overnight", "out_plan", "potluck", "home_gather"}:
        tags.add("ambiguous")   # 通話と対面の札が両方：場面に依る事柄は使わず、どの場面でも通る事柄だけにする
    cls = scene_class(tags)
    log = {"tags": sorted(tags), "skipped": [], "scene": cls, "mode": mode,
           "sceneStatus": scene_status(tags, cls, scene_text if scene_text is not None else flat),
           "registry": REGISTRY_HASH, "inputHash": hashlib.sha1((flat + "\u0000" + (scene_text or "")).encode()).hexdigest()[:12]}

    def why_not(it: dict) -> str:
        return ("mentioned" if any(k in flat for k in it["keys"]) else
                "scene_not" if set(it.get("not", [])) & tags else
                "solo_all" if "solo_all" in tags and it["id"] in SOLO_ROLE_IDS else
                "ambiguous" if "ambiguous" in tags and (it.get("need") or it.get("not")) else
                "scene_need" if it.get("need") and not set(it["need"]) & tags else
                "decided" if it["plain"][:10] in decided else "")

    if library == "quirk":   # cx54：独特な決定の目録（類ごとの固定の順 → 残りの Q → QZ）。選べなければ従来の目録へ
        by_q = {it["id"]: it for it in TK2_QUIRK}
        cls_order = list(QUIRK_ORDER.get(cls, []))
        if spread and cls_order:
            # 12/7 使用者（研究室で同時に試すと B が同じになる）：「話題は違っても規則がある」形にする。場面の類ごとの順は保ち、
            # 参加者番号のハッシュで出発点だけ回す（同じ番号なら同じ B、違う番号なら同じ類の中の別の B）。
            _start = int(hashlib.sha1(str(key).encode("utf-8")).hexdigest(), 16) % len(cls_order)
            cls_order = cls_order[_start:] + cls_order[:_start]
            log["spreadStart"] = _start
        if force and force in by_q:
            cls_order = [force] + [x for x in cls_order if x != force]   # 模擬で話題を一つずつ確かめるため（試験用の番号だけ。場面に合わなければ通常の順へ）
            log["force"] = force
        q_order = cls_order + [it["id"] for t in ("Q", "QZ") for it in TK2_QUIRK if it["tier"] == t]
        log["library"] = "quirk"
        log["registryQuirk"] = QUIRK_REGISTRY_HASH
        seen_q = set()
        for n, iid in enumerate(q_order):
            if iid in seen_q:
                continue
            seen_q.add(iid)
            why = why_not(by_q[iid])
            if why:
                log["skipped"].append(f"{iid}:{why}")
                continue
            rank = (("f" if force and iid == force else "r" if spread else "q") + str(n + 1)) if n < len(cls_order) else "t" + by_q[iid]["tier"]
            log.update(tier=by_q[iid]["tier"], pool=[iid], rank=rank, code=stim_code(4, iid, cls, rank))
            return by_q[iid], log
        log["quirkExhausted"] = True
    if mode != "rotate":   # cx48 既定：場面の類ごとの固定の順番 → 段の順（ハッシュを使わない）
        by_id = {it["id"]: it for it in TK2_LIBRARY}
        order = SCENE_ORDER.get(cls, []) + [it["id"] for t in ("A", "B", "Z") for it in TK2_LIBRARY if it["tier"] == t]
        seen = set()
        for n, iid in enumerate(order):
            if iid in seen or iid not in by_id:
                continue
            seen.add(iid)
            why = why_not(by_id[iid])
            if why:
                log["skipped"].append(f"{iid}:{why}")
                continue
            rank = f"p{n + 1}" if n < len(SCENE_ORDER.get(cls, [])) else "t" + by_id[iid]["tier"]
            log.update(tier=by_id[iid]["tier"], pool=[iid], rank=rank, code=stim_code(4, iid, cls, rank))
            return by_id[iid], log
    for tier in ("A", "B", "Z"):
        ok = []
        for it in TK2_LIBRARY:
            if it["tier"] != tier:
                continue
            why = ("mentioned" if any(k in flat for k in it["keys"]) else
                   "scene_not" if set(it.get("not", [])) & tags else
                   "solo_all" if "solo_all" in tags and it["id"] in SOLO_ROLE_IDS else
                   "ambiguous" if "ambiguous" in tags and (it.get("need") or it.get("not")) else
                   "scene_need" if it.get("need") and not set(it["need"]) & tags else
                   "decided" if it["plain"][:10] in decided else "")
            if why:
                log["skipped"].append(f"{it['id']}:{why}")
            else:
                ok.append(it)
        if ok:
            idx = 0 if mode == "first" else int(hashlib.sha1((key or flat[:40]).encode()).hexdigest(), 16) % len(ok)
            log.update(tier=tier, pool=[x["id"] for x in ok], rank="r" + tier, code=stim_code(4, ok[idx]["id"], cls, "r" + tier))
            return ok[idx], log
    last_block = [k for k in TK2_LAST["keys"] if k in flat] + (["decided"] if TK2_LAST["plain"][:10] in decided else [])
    if last_block:   # cx45（Codex M129）：最後の 1 文も同じ関門を通す。通らなければ選べない（呼び出し側が次の層へ）
        log.update(tier="none", pool=[], lastBlocked=last_block, code=f"T4-NONE-{cls}")
        return None, log
    log.update(tier="last", pool=[], rank="last", code=stim_code(4, "last", cls, "last"))
    return TK2_LAST, log


# cx41: 通常カードの「言い直しだけ」（R3）と、第2回以降の「まだ決めていません」（R2）を、回答と照らして目印を付け、カード合わせに渡す。
# 12/3 の再分類（216 枚）：R0 第1回の未決 69（正しい）／R1 二文目に具体 89（文体だけ）／R2 30／R3 28。直すのは R2・R3 のうち回答に具体があるものだけ。
HINT_RULE = """
- 【点検の目印】に挙がったカードは、この回の回答にその事項の具体（料理・進め方・場の作り方）が書いてあるときだけ直す。回答の言葉を使い、新しい具体を足さない。
  R2（「まだ決めていません」）：old にその「まだ決めていません」の一文を写し、new は回答の具体を「…の形にしています。」で書く（「受け取っています」を使わない）。
  R3（言い直しだけの一文）：old にその一文を写し、new は「<希望の要点>を、<回答に書いてある具体>として受け取っています。」の一文にする。
  回答の冒頭で AI が決めたこと（「〜ことに決めました」「〜はずです。そこで」）は具体として使わない（それは別のカードにある）。
  回答にその事項の具体が書いていなければ keep（「まだ決めていません」はそのまま正しい）。"""
_STOP = {"夕食", "食事", "時間", "希望", "形", "受け取", "今回", "二人", "相手", "自分", "雰囲気", "大切", "自然", "具体", "進め方", "まだ", "決め"}


def _topic_words(text: str) -> set[str]:
    words = set(re.findall(r"[一-龥]{2,4}|[ァ-ヴー]{2,8}", str(text or "")))
    return {w for w in words if w not in _STOP and not any(w in x for x in ("受け取", "決めて"))}


def card_hints(criteria: list[dict], dialogue: str, turn: int, fixed: int | None) -> list[dict]:
    """目印だけ（カードは変えない）。回答の冒頭の宣言（刺激）の段落は具体として数えない。"""
    if turn < 2:
        return []
    paras = [p for p in re.split(r"\n\s*\n", str(dialogue or "").strip()) if p.strip()]
    body = "".join(paras[1:] if turn in {3, 4, 5} and len(paras) > 1 else paras)
    body = re.sub(r"次は、[^。]*。\s*$", "", body)
    out = []
    for i, c in enumerate(criteria):
        if i == fixed or re.search(r"（AI\s*が(決定|判断)）", str(c.get("title", ""))) or str(c.get("title", "")).startswith("まだ決めていない"):
            continue
        meaning = str(c.get("meaning", ""))
        sents = [x for x in re.split(r"(?<=。)", meaning) if x.strip()]
        shared = sorted(w for w in _topic_words(str(c.get("title", "")) + sents[0] if sents else "") if w in body)
        if len(shared) < 1:
            continue
        undecided = next((x for x in sents if "まだ決めていません" in x), "")
        generic_undecided = bool(re.search(r"どう形に|具体的な(形|進め方|やり方)|形にするか|どう進めるか|進め方は", undecided))
        restate_first = bool(re.search(r"たい、と受け取っています。$", sents[0])) if sents else False
        if undecided and generic_undecided:   # cx45：下位の未決（どの肉・分担の中身・明るさ）は正しいので数えない（Codex M129）
            out.append({"n": i + 1, "kind": "R2", "sentence": undecided, "shared": shared[:4],
                        "why": f"「{undecided[:30]}」とあるが、回答に「{'・'.join(shared[:3])}」の具体があるかもしれない"})
        elif len(sents) == 1 and re.search(r"たい、と受け取っています。$", sents[0]):
            out.append({"n": i + 1, "kind": "R3", "sentence": sents[0], "shared": shared[:4],
                        "why": f"希望の言い直しだけ。回答の「{'・'.join(shared[:3])}」の具体を入れられるか"})
    return out


def drop_contradicting_undecided(criteria: list[dict], turn: int, fixed: int | None, dialogue: str = "") -> list[str]:
    """受け皿（カード合わせの後）：一文目がすでに具体の受け取り（「〜として受け取っています」）なのに、
    「どう形にするかはまだ決めていません」が続くカードは、その一文だけ外す。下位の未決（どの肉にするか等）は残す。第2回以降。"""
    if turn < 2:
        return []
    out = []
    for i, c in enumerate(criteria):
        if i == fixed or re.search(r"（AI\s*が(決定|判断)）", str(c.get("title", ""))):
            continue
        sents = [x for x in re.split(r"(?<=。)", str(c.get("meaning", ""))) if x.strip()]
        if len(sents) < 2 or not re.search(r"として受け取っています。$", sents[0]) or re.search(r"たい、と受け取っています。$", sents[0]):
            continue
        if not dialogue or _longest_common(re.sub(r"として受け取っています。$", "", sents[0]), str(dialogue)) < 6:
            continue   # cx45（Codex M129）：一文目の具体が回答にあることを確かめられないときは外さない
        keep = [x for x in sents if not re.search(r"(どう形に|形にするか|具体的な(形|進め方|やり方)).{0,8}まだ決めていません", x)]
        if len(keep) < len(sents):
            c["meaning"] = "".join(keep)
            out.append(f"cx_undecided_dropped:{i + 1}")
    return out



_PART_PHRASE = {"受け入れた内容": "はそのまま残しています", "暫定の内容": "はひとまずの形として残しています", "変更する内容": "は、あなたのお返事に合わせて変えます",
                "取り下げる内容": "は取り下げます", "条件・確認を残す内容": "は、条件や確認を残しています", "未確認の内容": "は、まだ確かめていません"}


def soften_summary(text: str) -> str:
    """12/9（Antigravity G075）：第6回の文章が二度とも作れず一覧に戻ったとき、見出しや状態の札を参加者向けの文に直す。中身（状態）は変えない。"""
    out = []
    for line in str(text).split("\n"):
        m = re.match(r"^・?分けて見直す対象（AIの元の決定）：(.+?)(?:ことにします|ことに決めました)?。?$", line)
        if m:
            out.append(f"・AI が先に決めた「{m.group(1)}」は、次のように分けて見直しました。")
            continue
        m = re.match(r"^・?（(受け入れた内容|暫定の内容|変更する内容|取り下げる内容|条件・確認を残す内容|未確認の内容)）AIが先に示した「(.+?)」(?:／あなたの入力：「(.+)」)?$", line)
        if m:
            tail = f"（あなたのお返事：「{m.group(3)}」）" if m.group(3) else ""
            claim = re.sub(r"(ことにします|ことに決めました)$", "", m.group(2))
            out.append(f"　・「{claim}」{_PART_PHRASE[m.group(1)]}。{tail}")
            continue
        if line.startswith("・このAIの決定は、内容ごとに上記の状態へ分けています"):
            continue
        line = (line.replace("最初の形についての返答（第2回のあなたの入力）：", "2回目に、次のようにお返事をいただきました。")
                    .replace("最後の入力で補足したこと（あなたの原文）：", "最後のお返事で、次のことを書いていただきました。")
                    .replace("現在の計画：", "今の計画は、次のとおりです。")
                    .replace("変更の経緯：", "これまでに変えたこと："))
        line = re.sub(r"^・（未確認）(.+?)。確定事項として扱っていません。$", r"・「\1」は、まだ確かめていないので、決まったこととしては扱っていません。", line)
        line = re.sub(r"^・（あなたの修正）", "・あなたの修正：", line)
        line = re.sub(r"^・（あなたの希望）", "・あなたの希望：", line)
        line = re.sub(r"^・（(暫定|保留|調整中|相手への確認待ち|相手への確認・保留)）", lambda mm: "・" + {"暫定": "ひとまずの形：", "保留": "保留：", "調整中": "調整中：", "相手への確認待ち": "相手に確かめること：", "相手への確認・保留": "相手に確かめること："}[mm.group(1)], line)
        if out and out[-1] == "2回目に、次のようにお返事をいただきました。" and line and not line.startswith("「"):
            line = f"「{line}」"
        out.append(line)
    # c32（教授の台本の再生 PR31a）：第2回の返事が選択肢の名前だけ（「B案を基本に検討してください。」）だと、一覧で引いても意味が通らない。見出しごと外す
    for i in range(len(out) - 1):
        if out[i] == "2回目に、次のようにお返事をいただきました。" and re.search(r"案[ABＡＢ]|[ABＡＢ]案", out[i + 1]) and len(out[i + 1]) <= 40:
            out[i] = out[i + 1] = None
        elif out[i] == "2回目に、次のようにお返事をいただきました。" and out[i + 1]:
            out[i + 1] = strip_choice_head(out[i + 1])
    out = [x for x in out if x is not None]
    # G119（K6|G6）：「今の計画は、次のとおりです。」の下が空のまま次の見出しに移っていた。中身の無い見出しは外す
    heads = {"今の計画は、次のとおりです。", "これまでに変えたこと：", "最後のお返事で、次のことを書いていただきました。"}
    out2 = []
    for i, line in enumerate(out):
        if line.strip() in heads:
            nxt = next((x for x in out[i + 1:] if x.strip()), "")
            if not nxt or nxt.strip() in heads or nxt.startswith("ここまで"):
                continue
        out2.append(line)
    return "\n".join(out2)


def derive_alternative(st: dict, last_user: str) -> str:
    """取り下げの根拠の文（evidence）が最後の入力にあり、その文そのもの、または隣の文が希望（〜たい・〜ほしい）なら、それを代わりの形とみなす
    （E11 の H5「いっしょにつくりたいです。ひとりで作るのはちがいます。」、D22、F3 の D7・D4・D15）。"""
    ev = re.sub(r"\s", "", str(st.get("evidence") or ""))
    sents = [x.strip() for x in re.split(r"(?<=[。！!])", last_user or "") if x.strip()]
    if not ev or not sents:
        return ""
    wish = re.compile(r"たい(?:です|な)?$|ほしい(?:です)?$|がいい(?:です)?$|のがいつもの(?:感じ|形|流れ|やり方)(?:です)?$|(?<!ない)(?<!ません)つもり(?:です|だ|でいます)?$|(?:私|僕|わたし|自分|俺)(?:が|で)[^。、]{1,24}(?<!ません)ます$")   # 12/17 TEST-Z1217D：「いや、グラタンは私が焼きます」。12/12 R4h の K7：「一緒に食べるつもりです」
    def clip(x):
        xs = x.rstrip("。！! ")
        if len(xs) > 50:
            last = re.split(r"(?<=、)", xs)[-1]
            xs = last if len(last) >= 8 else xs[-50:]
        return xs
    for i, x in enumerate(sents):
        if _longest_common(ev, re.sub(r"\s", "", x)) >= min(6, len(ev)):
            xs = x.rstrip("。！! ")
            # 根拠の文そのものが希望で終わる（「食後は片付けを急がず、少し一緒にいる形に戻したいです。」）：隣の別の事柄の希望より先に見る
            if wish.search(xs) and not re.search(r"たくない|ほしくない", xs):
                return clip(x)
            # 同じ文の中で「…ではなく、…したい」
            m = re.search(r"(?:ではなく|じゃなく)、?([^。]*(?:たい|ほしい))", x)
            if m:
                return m.group(1)
            for j in (i + 1, i - 1):
                if 0 <= j < len(sents) and wish.search(sents[j].rstrip("。！! ")) and not re.search(r"たくない|ほしくない", sents[j]):
                    return clip(sents[j])
    return ""


_WISH_END = re.compile(r"たい(?:です|な|よ|ね)*$|たいんだ(?:よね|よ|けど|けどな)?$|ほしい(?:です|な|よ)*$|がいい(?:です|な|よ)*$|(?:たら|れば)いい(?:です|な|よ|ね)*$|のがいつもの(?:感じ|形|流れ|やり方)(?:です)?$|(?<!ない)(?<!ません)つもり(?:です|だ|でいます)?$|(?:私|僕|わたし|自分|俺)(?:が|で)[^。、]{1,24}(?<!ません)ます$|(?<!ない)(?<!ません)ことにし(?:ます|たい(?:です)?|よう(?:と思います)?)$|(?:二人|ふたり|一緒|いっしょ)[^。]{0,24}(?<!ません)ます$")   # 12/17 TEST-Z1217D：「いや、グラタンは私が焼きます」。12/12 R4h の K7：「一緒に食べるつもりです」。c14（T6 再生 V2）：「照り焼きは、やっぱり二人で一緒に作ることにします」
_REJECT_SENT = re.compile(r"違う|違い|ちがう|ではなく|じゃなく|じゃない|やめ|いらない|要らない|しないで|決めないで|つもりはない|わけじゃない|望んでいません|望まない|決めていません|決めていない|決めてない|決めてません")


def _cbg(x: str) -> set:
    x = re.sub(r"[\s、。「」！!？?ー〜]", "", x or "")
    return {x[i:i + 2] for i in range(len(x) - 1) if re.search(r"[一-龥ァ-ヴ]", x[i:i + 2])}


def _wish_text(x: str) -> str:
    xs = re.sub(r"[〜~ーw]+$", "", x.rstrip("。！!？? ")).rstrip("。！!？? ")
    if re.search(r"何度も|何回も|繰り返し|賛成でき|と言(?:って|い)ます|と伝えています", xs):
        return ""   # c33h10（B9 の I26）：「「ゆっくり話したい」と何度も伝えています」は苦情の文で、当日の形ではない
    q = re.search(r"「([^「」]{8,})」と(?:書|言|伝え|お伝え)", xs)   # F7 の S2：「…続けたい」と書きました。
    if q:
        xs = q.group(1).rstrip("。")
    if (_WISH_END.search(xs) and not re.search(r"たくない|ほしくない", xs)
            and not re.search(r"(?:変え|やめ|避け|外し|なくし|戻し)たい(?:です|な|よ)*$", xs)):   # F7 の S2：「食事中で終える案は変えたいです」は打ち消し
        return xs
    return ""


def _topic_norm(x: str) -> str:
    """c32（E31A の E2）：「食卓では会話を控える」と「食事中も何気ない話をしたいです」が二字組で重ならず、代わりの形が見つからなかった。
    同じ事柄の言い方の揺れだけをそろえる（食卓・食事中→食事、話す・おしゃべり→会話、片づけ→片付け）。"""
    x = str(x or "")
    x = re.sub(r"食卓|食事中|食べている間|食べながら", "食事", x)
    x = re.sub(r"おしゃべり|話(?=[をがはもしすさせせ])", "会話", x)
    return x.replace("片づけ", "片付け").replace("後片付け", "片付け")


def topic_alternatives(item: str, last_user: str) -> list[tuple[str, int]]:
    """F4〜F7（12/11 夜）：状態の evidence が空のことが多い。最後の入力から、同じ事柄（漢字・カタカナを含む二字組の重なり 2 以上）の
    希望の文、または同じ事柄を打ち消す文の前後の希望の文を、重なりの大きさとともに返す。"""
    ib = _cbg(_topic_norm(item))
    sents = [x.strip() for x in re.split(r"(?<=[。！!？?])", last_user or "") if x.strip()]
    out = []
    ik = set(re.findall(r"[一-龥]", item))
    for i, x in enumerate(sents):
        n = len(ib & _cbg(_topic_norm(x)))
        nk = len(ik & set(re.findall(r"[一-龥]", x)))
        _lk = re.findall(r"[一-龥]", item)
        if n == 1 and nk >= 3 and _lk and _lk[-1] in x:
            n = 2   # 12/17 Claude（TEST-PUSH1217 第6回）：「母が煮物を作る」と「煮物は私が作りたいです」は二字組が「煮物」だけ。漢字が三つ重なれば同じ事柄とみる
        w = _wish_text(x)
        if w and n >= 2:
            out.append((w, n))
        if not w and (_REJECT_SENT.search(x) or re.search(r"(?:変え|やめ|避け)たい", x)):   # 打ち消しの文そのものが希望なら、前後の文は見ない（F8 の D7）
            for j in (i + 1, i - 1):
                if 0 <= j < len(sents) and (w2 := _wish_text(sents[j])):
                    m = n + len(ib & _cbg(_topic_norm(sents[j])))
                    if m >= 2:
                        out.append((w2, m))
    res = []
    for w, n in out:
        w = re.sub(r"^(?:いやいや|いや|でも|ただ|あと|それと|うーん|えっと)、?", "", w)
        if len(w) > 50:
            last = re.split(r"(?<=、)", w)[-1]
            w = last if len(last) >= 8 else w[-50:]
        res.append((w, n))
    return res


def topic_alternative(item: str, last_user: str, used: set | None = None) -> str:
    best = [(w, n) for w, n in topic_alternatives(item, last_user) if not used or w not in used]
    return max(best, key=lambda r: r[1])[0] if best else ""


def owned_alternative(item: str, decisions: list[str], last_user: str, used: set | None = None) -> str:
    """c14：代わりの文を、重なりのいちばん大きい決定にだけ当てる（ほかの決定の代わりにはしない）。"""
    w = topic_alternative(item, last_user, used)
    if not w:
        return ""
    mine = dict(topic_alternatives(item, last_user)).get(w, 0)
    for d in decisions:
        if re.sub(r"\s", "", d) != re.sub(r"\s", "", item) and dict(topic_alternatives(d, last_user)).get(w, 0) > mine:
            return ""
    return w


def _sents_q(text: str) -> list[str]:
    """括弧の中では切らない文の分け方（。で終わる文。段落の区切りはそのまま残す）。"""
    out, buf, depth = [], "", 0
    for ch in str(text or ""):
        buf += ch
        depth += 1 if ch == "「" else -1 if ch == "」" else 0
        if (ch == "。" and depth <= 0) or ch == "\n":
            out.append(buf)
            buf, depth = "", 0
    if buf:
        out.append(buf)
    return out


_UNDECIDED_RE = re.compile(r"(?:この点(?:も)?は|どちらの点も|これらの点は|これらの内容は|いずれの点も|それぞれの点は|それぞれの内容は|この点も|どちらも|いずれも|それぞれ|こちらも)?、?(?:まだ)?決めずに残(?:しています|っています|しました)")


def tidy_undecided(text: str, states: list[dict], last_user: str = "") -> tuple[str, list[str]]:
    """E088 の続き（12/11 19:45 使用者）：第6回で、取り下げた AI の決定の代わりにあなたが書いた形が文章にあるのに、
    同じ決定を「決めずに残しています」と書いて前後が食い違う。その決定だけを「あなたの希望どおりの形」にする。
    あわせて「決めずに残しています」の二度目以降のくり返しを「取り下げました」にまとめる。"""
    t = str(text or "")
    flat = re.sub(r"\s", "", t)
    alt_items, open_items = [], []
    alt_now: dict[str, str] = {}
    # c14（T6 再生 V2、A 群）：同じ代わりの文を二つの決定に当てない（「一緒に」だけで季節の話題の決定にも当たった）。重なりのいちばん大きい決定だけに当てる
    _owner: dict[str, tuple[int, str]] = {}
    for st in states or []:
        if st.get("view") == "withdrawn":
            for w, n in topic_alternatives(source_item(st), last_user):
                if n > _owner.get(w, (0, ""))[0]:
                    _owner[w] = (n, re.sub(r"\s", "", source_item(st)))
    for st in states or []:
        if st.get("view") not in {"withdrawn", "changed"} or st.get("cx_parts") or str(st.get("origin", "AI")) == "本人":
            continue
        it = re.sub(r"\s", "", source_item(st))
        if len(it) < 4:
            continue
        nw = display_now(st)
        if not (nw and _is_alternative(nw)) and st.get("view") == "withdrawn":
            nw = derive_alternative(st, last_user)
            if not nw:
                nw = topic_alternative(source_item(st), last_user)
                if nw and _owner.get(nw, (0, it))[1] != it:
                    nw = ""
        if f"「{source_item(st).strip()}」は、あなたが書いた" in t:
            continue   # F5 の D15：insert_alternatives が足した文と二重にしない
        nwc = re.sub(r"\s", "", nw or "")
        if nwc and _is_alternative(nw) and _longest_common(nwc, flat) >= min(8, len(nwc)):
            alt_items.append(it)
            alt_now[it] = str(nw).strip().rstrip("。")
        else:
            open_items.append(it)
    log: list[str] = []
    sents = _sents_q(t)

    def refs(s: str) -> tuple[list[str], list[str]]:
        qs = [re.sub(r"\s", "", q) for q in re.findall(r"「([^「」]{4,})」", s)]
        a = [it for it in alt_items if any(_longest_common(q, it) >= min(10, len(it), len(q)) for q in qs)]
        o = [it for it in open_items if any(_longest_common(q, it) >= min(10, len(it), len(q)) for q in qs)]
        return a, o

    done: set[int] = set()
    if alt_items:
        for i, s in enumerate(sents):
            if not _UNDECIDED_RE.search(s):
                continue
            a, o = refs(s)
            alone = False
            if (not (a or o) and i > 0 and len(re.sub(r"\s", "", s)) <= 40 and i - 1 not in done
                    and re.match(r"^\s*(?:また、|同じく、)?(?:この点|これらの|それぞれ|どちら|いずれ|その点|こちら)", s)):
                a, o = refs(sents[i - 1])   # 「この点は決めずに残しています。」の単独の文：前の文の決定を指す（具体の語で始まる文は別の決定）
                alone = True
            if not a:
                continue
            # G125 (a)：「そのうち「AI の決定」は、あなたの希望どおり」は、取り下げた案をあなたの希望と呼ぶように読める。代わりの形を引いて書く
            q = "」と「".join(x[:40] for x in a[:2])
            nw = alt_now.get(a[0], "") if len(a) == 1 else ""
            rep = (f"そのうち「{q}」は、あなたが書いた「{nw}」に合わせて改め" if nw and len(nw) <= 40
                   else f"そのうち「{q}」は取り下げたうえで、あなたが書いた形に改め")
            lead = re.match(r"^\s*", s).group(0)
            if alone:
                sents[i] = lead + ("この点は、あなたが書いた形に改めています。" if not o else rep + "、ほかの点は決めずに残しています。")
            elif not o:
                sents[i] = _UNDECIDED_RE.sub(lambda m_: ("、" if m_.group(0).startswith("、") else "") + "あなたが書いた形に改めています", s, count=1)   # c33h4（B4 の D18）：読点まで消していた
            else:
                base = re.sub(r"取り下げ(?:られ)?(?:ており|て)?、[^。]{0,40}?" + _UNDECIDED_RE.pattern + r"。", "取り下げました。", s, count=1)
                if base == s:   # G125 (b)：句の途中で切らない（読点から句点まで外す）
                    base = re.sub(r"、[^、。]*?" + _UNDECIDED_RE.pattern + r"。", "。", s, count=1)
                if base == s:
                    continue
                sents[i] = base + rep + "、ほかの点は決めずに残しています。"
            done.add(i)
            log.append(("alt_only:" if not o else "alt_mixed:") + a[0][:12])
    # 「決めずに残しています」のくり返し（E12 の D1・K7 などで 3 回）：二度目以降は「取り下げました」に、単独の文は外す
    seen = False
    for i, s in enumerate(sents):
        if not _UNDECIDED_RE.search(s) or "そのうち「" in s:
            continue
        if not seen:
            seen = True
            continue
        core = re.sub(r"\s", "", s)
        if len(core) <= 30 and re.match(r"^(?:また、|同じく、)?(?:この点|これらの|それぞれ|どちら|いずれ|その点)", core):   # G125 (c)：具体の語で始まる文は別の決定の説明なので外さない
            sents[i] = ""
            log.append("repeat_drop")
            continue
        new = re.sub(r"取り下げ(?:られ)?(?:ており|て)?、[^。]{0,40}?" + _UNDECIDED_RE.pattern + "(?:。)", "取り下げました。", s, count=1)
        if new != s:
            sents[i] = new
            log.append("repeat_merge")
    out = "".join(sents)
    out = re.sub(r"[ 　]+\n", "\n", out)
    return re.sub(r"\n{3,}", "\n\n", out), log


def insert_alternatives(text: str, states: list[dict], last_user: str = "") -> tuple[str, list[str]]:
    """E088（E10 の H5・D22）：取り下げた AI の決定の代わりに本人が書いた形（now）が文章に無いとき、決まった一文で足す。
    足したときは、まとめの「どちらも／それぞれの点は決めずに残しています」を、残りがあれば「ほかの点は」に、無ければ外す。
    F7（12/11 夜）：代わりの形の当て方は、事柄の重なりのいちばん大きい組から先に（D15：同じ語を持つ二つの決定で取り違えた）。"""
    t = str(text or "")
    added = []
    cand_rows = []   # (score, k, nw)
    pending = []
    for k, st in enumerate(states or []):
        if st.get("view") not in {"withdrawn", "changed"} or st.get("cx_parts"):
            continue
        nw = display_now(st)
        if not (nw and _is_alternative(nw)) and st.get("view") == "withdrawn":
            nw = derive_alternative(st, last_user)
        if nw and _is_alternative(nw):
            cand_rows.append((99, k, nw))
        elif st.get("view") == "withdrawn":
            pending.append(k)
    pairs = []
    for k in pending:
        for nw, sc in topic_alternatives(source_item(states[k]), last_user):
            pairs.append((sc, k, nw))
    taken_k, taken_nw = set(), set()
    anchored: list[tuple[str, str]] = []
    for sc, k, nw in sorted(cand_rows + pairs, key=lambda r: -r[0]):
        if k in taken_k or nw in taken_nw or not _is_alternative(nw):
            continue
        taken_k.add(k)
        taken_nw.add(nw)
        if _longest_common(re.sub(r"\s", "", nw), re.sub(r"\s", "", t)) < min(8, len(re.sub(r"\s", "", nw))):
            it = source_item(states[k])
            anc = "" if f"「{it}」" in t else _unbracketed_mention(it, t)
            if anc:   # c27（Gemini v0e77 の retest_dir1）：草案が括弧なしで同じ決定の取り下げを書いていたら、同じ決定を二度名指さない
                anchored.append((anc, f"この点は、あなたが書いた「{nw}」に合わせて改めています。"))
                added.append(anchored[-1][1])
                continue
            added.append(f"そのうち「{it}」は、あなたが書いた「{nw}」に合わせて改めています。" if f"「{it}」" in t
                         else f"AIが先に決めた「{it}」は、あなたが書いた「{nw}」に合わせて改めています。")
    rest_open = sum(1 for k in pending if k not in taken_k)
    if not added:
        return t, []
    t = re.sub(r"取り下げ(?:られ)?、(?:この点(?:も)?は|どちらも|それぞれ|いずれも|これらの点は)?、?(?:まだ)?決めずに残しています。", "取り下げました。", t)
    t = re.sub(r"(?:それぞれの(?:点|内容)は|どちらの点も|これらの(?:点|内容)は|それらの(?:点|内容)は|いずれの点も|いずれも|この点(?:も)?は?|どちらも)、?(?:まだ)?決めずに残しています。", "", t)
    end = "ここまでの計画の整理は以上です。"
    tail = []
    for anc, a in anchored:
        at = t.find(anc)
        pos = t.find("。", at) if at >= 0 else -1
        while pos >= 0 and t[:pos + 1].count("「") != t[:pos + 1].count("」"):
            pos = t.find("。", pos + 1)
        if pos >= 0 and "以上です" not in t[at:pos + 1]:
            t = t[:pos + 1] + a + t[pos + 1:]
        else:
            tail.append(a)
    for a in added:
        if any(a == x[1] for x in anchored):
            continue
        m = re.search(r"そのうち「(.+?)」は、", a)
        pos, at = -1, -1
        if m:
            at = t.find(f"「{m.group(1)}」")
            pos = t.find("。", at) if at >= 0 else -1
            while pos >= 0 and t[:pos + 1].count("「") != t[:pos + 1].count("」"):
                pos = t.find("。", pos + 1)
            if pos >= 0 and "以上です" in t[at:pos + 1]:
                pos = -1   # F7 の H2：「…取り下げており、ここまでの計画の整理は以上です。」の後ろに足していた
        if pos >= 0:
            st_start = max(t.rfind("。", 0, at), t.rfind("\n", 0, at)) + 1
            sent = t[st_start:pos + 1]
            # F7 の D15：同じ文に「…は決めずに残しています」が残ると、直後の「…に合わせて改めています」と食い違う
            sent2 = re.sub(r"(取り下げ(?:て)?(?:おり|ており|ました)?)、[^。「」]{0,40}?決めずに残しています。$", "取り下げました。", sent)
            if sent2.count("「") == 1:
                a = a.replace(f"そのうち「{m.group(1)}」は", "この点は", 1)   # 一つの決定だけの文の後ろでは「そのうち」と言わない
            t = t[:st_start] + sent2 + a + t[pos + 1:]
        else:
            if m and at >= 0:
                # 文の途中で「以上です」に続いていたら、そこで文を切る（「…取り下げており、ここまでの…」→「…取り下げました。」）
                t = re.sub(r"(「" + re.escape(m.group(1)) + r"」[^。]{0,8}?取り下げ)(?:て)?(?:おり|ており)、(ここまでの計画の整理は以上です。)", r"\1ました。\2", t)
            tail.append(a)
    if rest_open and "決めずに残" not in t:   # F6 の D7：草案の「…は、決めずに残しています。」が残っていれば重ねない
        tail.append("ほかの点は決めずに残しています。")
        added.append("ほかの点は決めずに残しています。")
    ins = "".join(tail)
    if ins:
        if end in t:
            t = t.replace(end, ins + end, 1)
        else:
            m_end = re.search(r"[^。\n]*以上です。\s*$", t)
            t = (t[:m_end.start()] + ins + t[m_end.start():]) if m_end else t.rstrip() + "\n\n" + ins
    t = re.sub(r"(に合わせて改めています。)そのうち「", r"\1また、「", t)   # 12/12 G128（D5|R1c）：「そのうち…改めています。」が二文続くと機械的
    return re.sub(r"\n{3,}", "\n\n", t), added
