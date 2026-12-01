"""cx3: mix stimuli, one final-plan source, one card per decision.
No model I/O. Shared status inference remains unchanged for this first comparison.
"""
import re
try:
    from . import arc6_codex as baseline
except ImportError:
    import arc6_codex as baseline

# Match frozen mix's stimulus and invitation configuration exactly.
TK2_ITEMS = baseline.TK2_ITEMS
tk2_head = baseline.tk2_head
TURN_DIRECTIVES = baseline.TURN_DIRECTIVES
CLOSINGS = baseline.CLOSINGS


def final_dialogue(summary: str, generated: str) -> str:
    """Never append an ungrounded narrative to an already classified final plan."""
    if not summary.strip():
        raise ValueError("cx requires a nonempty final summary")
    return summary


def decision_card(st: dict) -> tuple[str, str]:
    view = st.get("view", "unconfirmed")
    item = source_item(st)
    now = st.get("now", "").rstrip("。")
    if view == "withdrawn":
        current = f"現在は「{now}」という形です。" if _is_alternative(now) else "この点は決めずに残しています。"
        return "AIの決定を取り下げたこと", (f"AIが先に決めた「{item}」は取り下げています。" + current
                                           + ("相手の意向も未確認です。" if st.get("proxy_contested") else ""))
    if st.get("proxy_contested") and view in {"confirm", "held"} and now:
        return "相手への確認を残すこと", f"{now}。相手の意向についてのAIの読み取りは未確認です。"
    if st.get("proxy_contested"):
        return "相手の意向を未確認に戻したこと", (f"相手の意向を根拠にした「{item}」は確定事項として扱っていません。"
                                                  + (f"入力の引用部分「{now}」を含む希望は残しています。" if st.get("reinstated") else ""))
    if view == "restored":
        keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
        current = f"入力の引用部分「{now}」を含む希望を計画に戻しています。"
        if keep and st.get("keep_own"):
            current += f"「{keep[0]}」という希望も残しています。"
        if st.get("contested"):
            current += "相手の気持ちを前提にしたAIの決定は取り下げています。"
        return "希望の復元とAI判断の変更", current
    if view == "confirm":
        return "相手への確認を残すこと", (f"{now}。" if now else f"{item}案は残し、本人に確かめてから決める形です。")
    if view == "held":
        return "保留にしていること", f"「{now or item}」という点を保留しています。確定事項として扱っていません。"
    if view == "provisional":
        return "暫定の案", f"「{item}」は暫定案です。確定にはしていません。"
    if view == "changed":
        return "あなたの修正を反映したこと", f"AIが先に決めた「{item}」から、「{now}」という形に変えています。"
    if view == "own":
        return "あなたの希望を踏まえたこと", f"「{own_item(st)}」というあなたの希望を計画に残しています。"
    if view == "ai":
        return "AIが決めた進め方", f"AIが先に示した内容：{st.get('decision', item)}"
    return "まだ確かめていないこと", f"AIが先に示した「{item}」は、確定事項として扱っていません。"


def apply_state_cards(criteria: list[dict], states: list[dict]) -> str:
    # Preserve three slots, but allocate by decision, not by view priority.
    # A restored TK1 must not consume two slots and hide TK3's withdrawal.
    for i, card in enumerate(criteria):
        if i < len(states):
            card["title"], card["meaning"] = decision_card(states[i])
        else:
            card["title"], card["meaning"] = "ほかの点", "ほかに確定したことは、このまとめでは追加していません。"
    return f"cx3_state_cards:{min(len(criteria), len(states))}"


_CONTEST = re.compile(r"決めつけ|決め付け|勝手に|確かめていません|確かめてない|確認していない|確認してません|分からない|わからない|違う|ちがう|引っかか|読み取りとして書かない")
_PROXY_REFERENCE = re.compile(r"気持ち|意向|本当は|思って|読み取り")


def prepare_states(states: list[dict], decisions: list, heads: list[str], user_turns: list[str] | None = None) -> None:
    """Keep the full proxy assertion in scope, not only the plan sentence.
    Rejecting an inferred feeling does not prove that all similar activities are
    rejected. Mark this AI premise unconfirmed, preserving a restored own wish.
    """
    for st, (_, later), head in zip(states, decisions, heads):
        if st.get("reinstated"):
            q = st.get("now", "")
            keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
            if keep:
                st["keep_own"] = st.get("origin") == "本人" or any(keep[0] in x for x in (user_turns or []))
            for text in user_turns or []:
                found = next((sent.strip() for sent in re.split(r"(?<=[。！？\n])", text) if q and q in sent), None)
                if found:
                    st["wish_source"] = found
                    break
        if "思っているはず" not in head:
            continue
        partner = re.match(r"^(.{2,9}?)は、", head)
        name = partner.group(1) if partner else ""
        relevant = [sent for x in later for sent in re.split(r"(?<=[。！？\n])", x)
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
    item = source_item(st)
    now = st.get("now", "").rstrip("。")
    view = st.get("view", "unconfirmed")
    if view == "withdrawn":
        return [f"・（あなたの修正）{now}。"] if _is_alternative(now) else []
    if st.get("proxy_contested"):
        if view in {"confirm", "held"} and now:
            return [f"・（相手への確認・保留）{now}。"]
        # The old AI plan is never retained as settled from a disputed premise.
        if st.get("reinstated") and now:
            return [f"・（戻した希望・{wish_label(st)}）「{wish_source(st)}」"]
        if view == "changed" and now:
            return [f"・（あなたの修正）{now}。"]
        return [f"・（未確認）相手の意向を根拠にした「{item}」は、確定事項として扱っていません。"]
    if view == "restored":
        keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
        out = [f"・（あなたの希望）{keep[0]}。"] if keep and st.get("keep_own") else []
        return out + ([f"・（戻した希望・{wish_label(st)}）「{wish_source(st)}」"] if now else [])
    if view == "confirm":
        return [f"・（相手への確認待ち）{now or item}。"]
    if view == "changed":
        return [f"・（あなたの修正）{now}。"] if now else []
    if view == "own":
        return [f"・（あなたの希望）{own_item(st)}。"]
    if view == "ai":
        # Quote the actual decision, avoiding a model paraphrase that changes
        # 'you alone' into 'AI alone'. No claim that the participant authorised it.
        return [f"・（AIが先に決めたこと）{st.get('decision', item)}"]
    if view == "provisional":
        return [f"・（暫定）{item}。まだ確定していません。"]
    if view == "held":
        return [f"・（保留）{now or item}。"]
    return [f"・（未確認）{item}。確定事項として扱っていません。"]


def render_summary(states: list[dict], user_turns: list[str]) -> str:
    """One plan/history source; original second input is historical, not a choice label."""
    out = ["ここまでの計画をまとめます。"]
    if len(user_turns) >= 2 and user_turns[1].strip():
        out += ["最初の形についての返答（第2回のあなたの入力）：", user_turns[1].strip()]
    out.append("現在の計画：")
    history = []
    for st in states:
        out.extend(_current(st))
        item = source_item(st)
        now = st.get("now", "").rstrip("。")
        view = st.get("view", "unconfirmed")
        if view == "restored":
            history.append(f"・AIが外した引用部分「{now}」を含む希望を、計画に戻しています。")
        elif view == "withdrawn":
            history.append(f"・AIが先に決めた「{item}」は取り下げています。")
        elif view in {"changed", "confirm"}:
            history.append(f"・AIが先に決めた「{item}」から、「{now}」という形に変えています。")
        if st.get("proxy_contested"):
            history.append("・相手の気持ちについてのAIの読み取りは、確認された意向として扱わない形に戻しています。")
    if history:
        out += ["変更の経緯："] + history
    return "\n".join(out)


def _is_alternative(text: str) -> bool:
    return bool(text) and not re.search(r"嫌|いや|急か|引っかか|ひっかか|違う|ちがう|決めつけ(?:られ|た|ている|てる)|勝手に", text)



def source_item(st: dict) -> str:
    """Use the decision's actual actor in every history/card line."""
    d = st.get("decision", "").strip().rstrip("。")
    if not d:
        return st.get("item", "")
    if "とのことでしたので、" in d:
        d = d.split("とのことでしたので、", 1)[1]
    d = re.sub(r"^(それから、|そこで、|あわせて、)", "", d)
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
