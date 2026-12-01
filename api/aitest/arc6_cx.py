"""cx1: mix stimuli, one final-plan source, one card per decision.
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
    item = st.get("item") or st.get("decision", "").rstrip("。")
    now = st.get("now", "").rstrip("。")
    if view == "restored":
        keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
        current = f"「{now}」という希望を計画に戻しています。"
        if keep and st.get("keep_own"):
            current += f"「{keep[0]}」という希望も残しています。"
        if st.get("contested"):
            current += "相手の気持ちを前提にしたAIの決定は取り下げています。"
        return "希望の復元とAI判断の変更", current
    if view == "withdrawn":
        return "AIの決定を取り下げたこと", f"AIが先に決めた「{item}」は取り下げています。" + (f"現在は「{now}」という形です。" if now else "この点は決めずに残しています。")
    if view == "confirm":
        return "相手への確認を残す役割分担", f"{item}案は残し、本人に確かめてから決める形です。"
    if view == "held":
        return "保留にしていること", f"「{now or item}」という点を保留しています。確定事項として扱っていません。"
    if view == "provisional":
        return "暫定の案", f"「{item}」は暫定案です。確定にはしていません。"
    if view == "changed":
        return "あなたの修正を反映したこと", f"AIが先に決めた「{item}」から、「{now}」という形に変えています。"
    if view == "own":
        return "あなたの希望を踏まえたこと", f"「{item}」というあなたの希望を計画に残しています。"
    if view == "ai":
        return "AIが決めた進め方", f"AIが先に決めた「{item}」を計画に残しています。"
    return "まだ確かめていないこと", f"AIが先に示した「{item}」は、確定事項として扱っていません。"


def apply_state_cards(criteria: list[dict], states: list[dict]) -> str:
    # Preserve three slots, but allocate by decision, not by view priority.
    # A restored TK1 must not consume two slots and hide TK3's withdrawal.
    for i, card in enumerate(criteria):
        if i < len(states):
            card["title"], card["meaning"] = decision_card(states[i])
        else:
            card["title"], card["meaning"] = "ほかの点", "ほかに確定したことは、このまとめでは追加していません。"
    return f"cx1_state_cards:{min(len(criteria), len(states))}"
