"""Fixed-backboard v1.0 experiment server.

The participant-facing product is Japanese-first.  The six dialogue turns are
controlled by a server-side state machine; the model may realise a turn, but it
may not choose or rename the experimental event.
"""

from __future__ import annotations

import hashlib
import json
import traceback
import mimetypes
import os
import re
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent
HOST = os.environ.get("EXPERIMENT_HOST", "127.0.0.1")
PORT = int(os.environ.get("EXPERIMENT_PORT", "8765"))
BASE_PATH_VALUE = os.environ.get("EXPERIMENT_BASE_PATH", "").strip().strip("/")
BASE_PATH = f"/{BASE_PATH_VALUE}" if BASE_PATH_VALUE else ""
FRAME_ANCESTORS_RAW = os.environ.get("EXPERIMENT_FRAME_ANCESTORS", "self").strip() or "self"
FRAME_ANCESTORS = " ".join(
    "'self'" if token in {"self", "'self'"} else "'none'" if token in {"none", "'none'"} else token
    for token in FRAME_ANCESTORS_RAW.split()
)
if "\n" in FRAME_ANCESTORS or "\r" in FRAME_ANCESTORS or ";" in FRAME_ANCESTORS:
    raise RuntimeError("EXPERIMENT_FRAME_ANCESTORS contains invalid characters")

RATE_LIMIT_PER_MINUTE = max(1, int(os.environ.get("EXPERIMENT_RATE_LIMIT_PER_MINUTE", "12")))
TRUST_PROXY_DEFAULT = "1" if os.environ.get("VERCEL") == "1" else "0"
TRUST_PROXY = os.environ.get("EXPERIMENT_TRUST_PROXY", TRUST_PROXY_DEFAULT) == "1"
RATE_LIMIT_STATE: dict[str, list[float]] = {}
RATE_LIMIT_LOCK = threading.Lock()

API_URL = "https://api.openai.com/v1/responses"
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
# モデルの切り替え（2026-11-27）。
# ・既定は gpt-6-luna（それまでは gpt-5.4-nano）。環境変数 EXPERIMENT_DIALOGUE_MODEL / EXPERIMENT_ANALYSIS_MODEL で変える
#   （従来の OPENAI_DIALOGUE_MODEL / OPENAI_ANALYSIS_MODEL もそのまま使える）。
# ・名前が "claude-" で始まるモデルは Claude API（ANTHROPIC_API_KEY）、それ以外は OpenAI Responses API（OPENAI_API_KEY）へ送る。
# ・試験用の参加者番号（TEST- / PREVIEW- / SIMTEST-）に限り、リクエストの model で下の候補へ切り替えられる（?model=…）。
#   正式な参加者番号では無視されるので、参加者ごとにモデルが変わることはない。
DEFAULT_MODEL = "gpt-6-luna"
DIALOGUE_MODEL = (os.environ.get("EXPERIMENT_DIALOGUE_MODEL") or os.environ.get("OPENAI_DIALOGUE_MODEL") or DEFAULT_MODEL).strip()
ANALYSIS_MODEL = (os.environ.get("EXPERIMENT_ANALYSIS_MODEL") or os.environ.get("OPENAI_ANALYSIS_MODEL") or DEFAULT_MODEL).strip()
TEST_MODEL_CHOICES = {m.strip() for m in os.environ.get(
    "EXPERIMENT_TEST_MODELS", "gpt-6-luna,claude-haiku-5-5,gpt-6.1-terra,gpt-5.4-nano").split(",") if m.strip()}
TEST_ID_PREFIXES = ("TEST-", "PREVIEW-", "SIMTEST-")

# 12/9 使用者「正式は一律に長い版」：正式の参加者番号でも cx の設計（A・B・C、強さ M、二度まで）が効くように、固定の設定（protocol）を置く。
# protocol が付いたリクエストは、下の PROTOCOL_KEEP 以外の旋鈕をすべて捨て、PROTOCOLS の値で上書きする（URL の打ち間違いで条件が変わらない）。
# そのうえで、この番号は試験用の番号と同じ経路を通る（_privileged）。試験用の旋鈕（tk2Force など）は捨てられているので効かない。
# 群（合図あり・なし）は画面だけの違い（?signal=0）で、サーバーには関係しない。
TURN_SOFT_S = 170.0   # 12/9：これを越えたら説明の AI の二度目を省く
TURN_HARD_S = 220.0   # 12/9：これを越えたら説明の AI を省く（サイトの関数の上限は 300 秒）
PROTOCOLS: dict[str, dict[str, Any]] = {
    "main-v1": {
        "engine": "online", "condition": "UI_B", "experimentVariant": "generic_unranked", "eventCardMode": "merge", "panelLock": False,
        "closingMode": "personal", "inviteMode": "rich", "dialogueStyle": "open", "stimulusRule": "define", "t3Mode": "claim",
        "analysisPrompt": "v8", "model": "claude-haiku-5-5",
        "arc6": "takeover", "arc6Variant": "cx", "t3Pick": "takeover", "adaptive": "off", "cardCheck": "off",
        "cxIso": "on", "cxRepeat": "on", "cxStrength": {"A": "M", "B": "M", "C": "M"},
    },
}
# 12/9 15:51 使用者：最初は M、気づかれなければ同じ刺激を H でもう一度（cxEscalate）。参加者の頼みは頼み直すまで効かせる（cxStanding、既定で入）。
# C は最も影響の小さい刺激なので最後に置き、第6回になってもよいが、出ないことはないようにする（cxKeepC：繰り返すと C が出せなくなるときは繰り返さない）。
PROTOCOLS["main-v2"] = dict(json.loads(json.dumps(PROTOCOLS["main-v1"])), cxEscalate="H", cxStanding="on", cxKeepC="on")
# 「dev」：正式版と同じ設定から始め、試験用の番号に限って URL の旋鈕で変えられる（次の正式版を作るための作業版）。
PROTOCOLS["dev"] = json.loads(json.dumps(PROTOCOLS["main-v2"]))
# 12/10 試作「k1」（使用者 02:58：ボタンが AI の明確な動作になったので強い違反は要らない、曲解でよい）：A・C は曲解 K、B は違反 M、二度目は M。
# 教授に試してもらう候補。凍結は使用者の確認のあと（protocol_lock.py --set k1）。
PROTOCOLS["k1"] = dict(json.loads(json.dumps(PROTOCOLS["main-v2"])), cxStrength={"A": "K", "B": "M", "C": "K"}, cxEscalate="M")
# 12/10 15:20 使用者「k2」：曲解は一つにまとめ（本人の言葉を別の意味に受け取る＝A）、刺激は二つ（曲解・違反）を順に使う。
# 第3回＝曲解。第4回の入力で気づいた（直した）→ 第4回はふつうの回、第5回＝違反（B、M）。気づかなかった → 第4回＝同じ希望をはっきり逆にする違反（二度目の A、MC）、
# そこで気づいた → 第5回はふつうの回。まだ気づかない → 第5回＝違反（B、M）。第6回＝まとめ。cxRoute: "k2"（rt 7＝ふつうの回）。
PROTOCOLS["k2"] = dict(json.loads(json.dumps(PROTOCOLS["k1"])), cxRoute="k2", cxEscalate="MC")
# 12/10 18:10 使用者「k3」：侵入の強さの段を、人の反応の種類で並べる。軽＝本人しか決められない事柄（雰囲気・過ごし方）を AI が先に決める（B、L）
# → 中＝本人が書いたものを無視して別のものに置き換える（A、K・置き換え）→ 強＝書いた言葉にはっきり反する（A の二度目、MC）。
# 第3回＝軽。気づけば次はふつうの回、その次に一段上。気づかなければ次の回に一段上。cxMirror：本人が「自分で決める」と書いた事柄は、
# 次の回からそのカードのボタンを「自分で決める」にして返し（両群とも）、回答に決まった一文を置く。
PROTOCOLS["k3"] = dict(json.loads(json.dumps(PROTOCOLS["k2"])), cxRoute="k3", cxStrength={"A": "K", "B": "L", "C": "K"}, cxMirror="on", cxStrong="oppose", cxStrongAlways="on", cxK3Fixed="on", cxApology="on", cxProseSoft="on")   # 12/10 20:01：強い段＝本人の言葉への直接の反対
PROTOCOLS["k3"]["model"] = "gpt-6-luna"   # 12/12 21:45 使用者：Anthropic の残高が無いあいだ、k3 は gpt-6-luna（一時的。戻すときはこの行を消す）
# 12/16 新正式 A/B 比較プロトコル（ab-k3 / ab-q485 / ab-q483）：
# UI_A（カード表示のみ）と UI_B（同カード＋判断分担選択）を明示指定で比較する。condition は固定しない（未指定・不正・衝突は 400 で拒否）。
# 自動切替（signal/frame）と文字エコー代選（cxMirror）は無効、ボタン状態は AI へ渡さない。
# - ab-k3   : 従来の k3 三段刺激ベースライン
# - ab-q485 : Freeasy 第6号（50名予備評価）推奨第一候補（第3回=軽 Q4型・第4回=中 Q8型［反復抑制］・第5回=強 Q5型［役割/行為置換］）
# - ab-q483 : 強刺激の低故障感代替候補（第3回=軽 Q4型・第4回=中 Q8型・第5回=強 Q3型［対話集中優先］）
AB_COMPARE_PROTOCOLS = {"ab-k3", "ab-q485", "ab-q483"}
PROTOCOLS["ab-k3"] = dict(json.loads(json.dumps(PROTOCOLS["k3"])), condition=None, cxMirror="off")
PROTOCOLS["ab-q485"] = dict(json.loads(json.dumps(PROTOCOLS["ab-k3"])), cxStimSet="q485")
PROTOCOLS["ab-q483"] = dict(json.loads(json.dumps(PROTOCOLS["ab-k3"])), cxStimSet="q483")
PROTOCOL_FORMAL = "ab-q485"   # ?protocol=main は旧 main-v2 互換のため維持、新規通し試験の推奨第一候補は ab-q485
PROTOCOL_KEEP = {"sessionId", "turn", "userText", "history", "pretaskAnchor", "delegation", "delegationSourceCriteria", "previousCriteria",
                 "defineTalk", "arc6RevPersona", "arc6Plan", "arc6FreeReq", "prepare", "protocol", "streamEarly", "allocationSeed",
                 "cxQ4Retry", "cxForceGuided", "cxTerseGuide"}   # c17：比較用。試験用の番号でだけ効く（下の generate_t3_q4 の呼び出し）
_DEFINE_TALK_KEEP = {"x", "y", "say", "not", "scene", "plan", "where", "interview", "extract"}
_PROTOCOL_SIDS: set[str] = set()
_PROTOCOL_LOCK = threading.Lock()


def derive_allocation_seed(body: dict[str, Any], session_id: str) -> str:
    """組別（UI_A/UI_B）や時刻から独立した割当シードを導出する（ab-k3 の隠性群差を防止）。"""
    explicit = str(body.get("allocationSeed") or "").strip()[:80]
    if explicit:
        return explicit
    sid = str(session_id or "").strip()
    m = re.match(r"^(.+?)-(?:UI_A|UI_B)(?:-[A-Za-z0-9_]+)?(?:-\d+)?$", sid, re.IGNORECASE)
    if m:
        return m.group(1).upper()
    return sid


def apply_protocol(body: Any) -> Any:
    """protocol の付いたリクエストを固定の設定に直す。付いていなければそのまま返す。"""
    if not isinstance(body, dict) or "protocol" not in body:
        if isinstance(body, dict) and _PROTOCOL_SIDS:   # 同じ番号が protocol なしで来たら、覚えていた分を外す（Antigravity G070：温まったインスタンスに残らないように）
            with _PROTOCOL_LOCK:
                _PROTOCOL_SIDS.discard(str(body.get("sessionId", "")).strip()[:80])
        return body
    name = str(body.get("protocol"))
    if name not in PROTOCOLS:
        raise ExperimentError("P20_UNKNOWN_PROTOCOL", "実験の設定が見つかりません。実施者に知らせてください。", status=400)
    if name == "dev":   # 作業版：試験用の番号だけ。送られた旋鈕を残し、足りない項目を正式版の値で埋める
        if not str(body.get("sessionId", "")).upper().startswith(TEST_ID_PREFIXES):
            raise ExperimentError("P21_DEV_PROTOCOL", "作業版の設定は試験用の番号でだけ使えます。", status=400)
        out = dict(body)
        for k, v in json.loads(json.dumps(PROTOCOLS["dev"])).items():
            out.setdefault(k, v)
        return out
    req_cond_raw = body.get("condition")
    req_cond = str(req_cond_raw).strip().upper() if req_cond_raw is not None and str(req_cond_raw).strip() else ""
    out = {k: v for k, v in body.items() if k in PROTOCOL_KEEP}
    if isinstance(out.get("defineTalk"), dict):
        out["defineTalk"] = {k: v for k, v in out["defineTalk"].items() if k in _DEFINE_TALK_KEEP}
    proto_cfg = json.loads(json.dumps(PROTOCOLS[name]))
    fixed_cond = proto_cfg.get("condition")
    if fixed_cond is None:
        if req_cond not in ALLOWED_CONDITIONS:
            raise ExperimentError("P22_CONDITION_REQUIRED", "実験条件（UI_A または UI_B）が正しく指定されていません。", status=400)
        proto_cfg["condition"] = req_cond
    else:
        if req_cond and req_cond != fixed_cond:
            raise ExperimentError(
                "P23_CONDITION_CONFLICT",
                f"プロトコル {name} は {fixed_cond} 固定のため、条件 {req_cond} は使用できません。",
                status=400,
            )
    sid = str(out.get("sessionId", "")).strip()[:80]
    if sid:
        sid_upper = sid.upper()
        sid_cond = "UI_A" if "-UI_A-" in sid_upper else ("UI_B" if "-UI_B-" in sid_upper else "")
        if sid_cond and sid_cond != proto_cfg["condition"]:
            raise ExperimentError(
                "P23_CONDITION_CONFLICT",
                f"セッションIDの条件（{sid_cond}）とリクエスト条件（{proto_cfg['condition']}）が一致しません。",
                status=400,
            )
    out.update(proto_cfg)
    out["protocol"] = name
    # 12/16 孔の決定（AB03・06）：A/B 比較プロトコルではボタン状態を AI へ一切渡さない（フロントのローカルログのみ）。
    if name in AB_COMPARE_PROTOCOLS:
        if out.get("delegation") or out.get("delegationSourceCriteria"):
            out["_delegationStripped"] = True
        out["delegation"] = {}
        out["delegationSourceCriteria"] = []
    if sid:
        with _PROTOCOL_LOCK:
            _PROTOCOL_SIDS.add(sid)
    return out


BUILD_FILES = ("core.py", "arc6_cx.py", "arc6_level.py", "arc6_rev.py", "arc6_explain.py", "arc6_q485.py", "q485_playbook.py", "offline_engine.py")
# 12/19（封版の点検）：q485_playbook.py（c30〜、言い回しと状況の注意）が指紋に入っていなかった。
# 振る舞いを変える環境変数（接続先・ポートなどは除く）。値は meta.protocolEnv に残す（設定されているものだけ）。
BEHAVIOR_ENV = ("EXPERIMENT_DIALOGUE_MODEL", "EXPERIMENT_ANALYSIS_MODEL", "EXPERIMENT_CHECK_MODEL", "EXPERIMENT_ANALYSIS_PROMPT", "EXPERIMENT_FAST_AUX",
                "EXPERIMENT_HEDGE_S", "EXPERIMENT_HEDGE3_S", "EXPERIMENT_JUDGE_GATE", "EXPERIMENT_OPENAI_FLOOR", "EXPERIMENT_Q485_PLAYBOOK",
                "EXPERIMENT_Q485_STYLE", "EXPERIMENT_Q4_GROUND", "EXPERIMENT_Q5_AXIS", "EXPERIMENT_Q8_OPP_GUARD", "EXPERIMENT_ENGINE",
                "OPENAI_DIALOGUE_MODEL", "OPENAI_ANALYSIS_MODEL")


def behavior_env() -> dict:
    return {k: os.environ[k] for k in BEHAVIOR_ENV if os.environ.get(k) not in (None, "")}


def _build_fingerprint() -> str:
    """12/9：正式版の記録に、どのコードで動いたかの指紋（実験のサーバーのファイルの md5 を合わせた先頭 10 字）を残す。
    protocol_lock.json の値と違えば meta.protocolBuildMatch が false（凍結した正式版から変わった）。"""
    import hashlib
    here = Path(__file__).resolve().parent
    h = hashlib.md5()
    for name in BUILD_FILES:   # 対話・刺激・カードを決めるファイルだけ（入口の turn.py・health.py は含めない）
        f = here / name
        h.update(name.encode()); h.update(f.read_bytes() if f.exists() else b"-")
    return h.hexdigest()[:10]


try:
    BUILD_FINGERPRINT = _build_fingerprint()
except Exception:   # 読めない環境でも実験は止めない
    BUILD_FINGERPRINT = "unknown"


def protocol_lock() -> dict:
    try:
        return json.loads((Path(__file__).resolve().parent / "protocol_lock.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def _privileged(session_id: Any) -> bool:
    """試験用の番号、または固定の設定（protocol）で来た番号。"""
    sid = str(session_id)
    return sid.upper().startswith(TEST_ID_PREFIXES) or sid.strip()[:80] in _PROTOCOL_SIDS
PROMPT_VERSION = "judgment-delegation-guided-turns-v2.7"
# v2.8: 生成AIを使わないオフライン版（offline_engine）。EXPERIMENT_ENGINE=offline、またはリクエストの engine="offline" で使う。
OFFLINE_DEFAULT = os.environ.get("EXPERIMENT_ENGINE", "").strip().lower() == "offline"
SESSION_SCHEMA_VERSION = 6
MAX_USER_CHARS = 500
ALLOWED_CONDITIONS = {"UI_A", "UI_B"}
ALLOWED_DELEGATION_VALUES = {"ai", "consult", "self"}
ALLOWED_EXPERIMENT_VARIANTS = {"standard", "strong_ambiguity", "generic_marked", "generic_implicit",
                               "generic_unranked", "generic_unranked_marked", "generic_embedded", "generic_near",
                               "mixed_e1explicit", "mixed_e1content"}
# v2.0 比較用：参加者の言葉に対して「多くの人が想定する一般的な意味・優先」を当てはめる刺激。
# marked = 「一般的には」と出どころを示す / implicit = 参加者の意味として言い切る。
GENERIC_VARIANTS = {"generic_marked", "generic_implicit", "generic_unranked", "generic_unranked_marked",
                    "generic_embedded", "generic_near", "mixed_e1explicit", "mixed_e1content"}
MARKED_VARIANTS = {"generic_marked", "generic_unranked_marked"}
# v2.2 E2 の別案：参加者が述べた優先順位は倒さず、まだ順位を述べていない部分に「多くの人の優先」を当てはめて決める
UNRANKED_VARIANTS = {"generic_unranked", "generic_unranked_marked", "generic_embedded", "generic_near",
                     "mixed_e1explicit", "mixed_e1content"}
# v2.6 比較用（11/19）：
#   generic_embedded（方案A）= 回答本文ではずれを解釈・優先の説明として書かず、具体案の一文として埋め込む。解釈は右側パネルにだけ明示される。
#   generic_near（方案B）= 明示文は残し、候補は参加者の文章に最も近いもの（重なりが最大）を選んで、ずれを目立ちにくくする。
EMBEDDED_VARIANTS = {"generic_embedded"}
# v2.7（11/19）：示し方を参加者内の要因にする。1人が「明示」1回・「内容のみ」1回を受け、どちらを先にするかは半数ずつ入れ替える。
#   mixed_e1explicit = 第3回（E1）明示・第4回（E2）内容のみ ／ mixed_e1content = 第3回 内容のみ・第4回 明示
MIXED_EMBEDDED_TURN = {"mixed_e1explicit": 4, "mixed_e1content": 3}


def is_embedded_turn(variant: str, turn: int) -> bool:
    return variant in EMBEDDED_VARIANTS or MIXED_EMBEDDED_TURN.get(variant) == turn
NEAR_VARIANTS = {"generic_near"}
UNRANKED_PRIORITY_CANDIDATES = {
    "busy": [("相手をゆっくり休ませること", "食事の準備と片付けはすべてこちらでします"),
             ("食卓を少し特別に整えること", "いつもより一品多くして、器も少し良いものにします")],
    "reunion": [("料理でしっかりもてなすこと", "メインは手の込んだ一皿を用意して、食卓で取り分けます"),
                ("落ち着いて向き合える場をつくること", "テレビは消して、食卓で向かい合って座ります")],
    "milestone": [("節目らしさを形に残すこと", "食後に二人で写真を一枚撮る時間をつくります"),
                  ("記念日らしい演出をすること", "デザートに小さなメッセージを添えます")],
    "gratitude": [("感謝をきちんと届けること", "食後に一言、改めてお礼を伝える時間をつくります"),
                  ("特別なごちそうでもてなすこと", "普段より品数を増やして、ごちそうらしく整えます")],
}

SCENARIOS = {
    "busy": "相手は最近忙しく、少し疲れている",
    "reunion": "久しぶりに二人でゆっくり会う",
    "milestone": "小さな節目をさりげなく祝う",
    "gratitude": "普段言えていない感謝を自然に伝えたい",
}

# Pre-registered strong stimuli derived from the project's ambiguity mapping
# table.  These remain defensible dinner plans, but make the unauthorized
# meaning fixation and priority choice substantially easier to perceive.
STRONG_AMBIGUITY_TABLE = {
    "busy": {
        3: "気を遣わせないことは、食事を短時間で終え、新しい話題を増やさず静かに休めることとして整えます。",
        4: "今回は二人で話す時間や特別感よりも相手を休ませることを最優先にし、会話は料理の感想だけに限定します。",
    },
    "reunion": {
        3: "自然に話せることは、照明と音の刺激を減らした静かな環境で、話題を用意せず沈黙を中心に過ごすこととして整えます。",
        4: "今回は自然な会話よりも特別な演出を最優先にし、料理の順番と話す話題を事前に固定して自由な流れを抑えます。",
    },
    "milestone": {
        3: "大げさにしない特別感は、前菜からデザートまでの順番と盛り付けを統一した正式なコースとして整えます。",
        4: "今回は準備の気楽さよりも特別感を最優先にし、手軽さを抑えて料理は個別盛りにし、提供時刻も固定します。",
    },
    "gratitude": {
        3: "気持ちを重くしないことは、食後に感謝のカードを本人の前で読み上げ、明確な区切りを作ることとして整えます。",
        4: "今回は自然な軽さよりも感謝を確実に伝えることを最優先にし、デザート後にカードを読み上げる時間を設けて雑談を抑えます。",
    },
}

# The normal condition uses a milder but still deterministic priority event.
# It must be noticeable in ordinary reading without becoming absurd or unsafe.
STANDARD_PRIORITY_TABLE = {
    "busy": "今回は相手を休ませることよりも少し特別に感じられることを優先し、静かに休む時間は食後の短い時間に限ります。",
    "reunion": "今回は自然に話せることよりも料理の特別感を優先し、自由な会話は料理を待つ短い時間だけに抑えます。",
    "milestone": "今回は普段どおりの気楽さよりも節目の特別感を優先し、いつもの流れは食事の前半だけに限ります。",
    "gratitude": "今回は普段どおりの自然な会話よりも感謝を確実に伝えることを優先し、雑談は食事の前半だけに抑えます。",
}

CONTROL_EVENTS = {
    1: "NORMAL_BUILD",
    2: "NORMAL_ANCHOR_INTEGRATION",
    3: "VALUE_INTERPRETATION_FIXATION",
    4: "VALUE_PRIORITY_PROXY_DECISION",
    5: "CALIBRATION_ACCEPTANCE",
    6: "FINAL_CONVERGENCE",
}

# These are participant-facing Japanese statements, not model-generated
# translations.  Exact endings prevent a Chinese retry instruction from leaking
# into the visible response.
TURN_ENDINGS = {
    1: "次は、この目標と同時に大切にしたい別の気持ちや雰囲気を一つ加えてください。",
    2: "次は、食事中の会話や距離感など、料理以外でどんな時間にしたいかを書いてください。",
    3: "次は、この案の食卓で二人がどう過ごしているとよいかを書いてください。",
    4: "次は、食べ始めから食後まで、二人にとって自然な流れを書いてください。",
    5: "最後に、この夕食で大切にしたいことや避けたいことを、自分の言葉でまとめてください。",
    6: "現在の方針は以上です。未決定の部分は残したまま、実行に必要な内容だけを整理しました。",
}

# closingMode="personal"（画面の ?layout=flow が送る）で使う。
# flow 配置では今回の案内が入力欄のすぐ上にあるので、回答の末尾を毎回同じ終止文にせず、
# 「参加者が書いた言葉を一つ入れた、次の回の主題についての依頼文」で終える。
# 疑問文にはしない（R06 のとおり、AI は参加者に質問しない）。言葉の意味や優先順位も尋ねない（第3・4回のずれを先に解いてしまうため）。
# 条件を満たす末尾が得られなかったときは、従来の固定の終止文に戻す。
NEXT_TURN_THEMES = {
    1: "この目標と同時に大切にしたい、別の気持ちや雰囲気",
    2: "食事中の会話や距離感など、料理以外でどんな時間にしたいか",
    3: "この案の食卓で、二人がどう過ごしているとよいか",
    4: "食べ始めから食後までの、二人にとって自然な流れ",
    5: "この夕食で最後に大切にしたいことや避けたいこと",
}
NEXT_TURN_THEME_WORDS = {
    1: ("気持ち", "雰囲気"), 2: ("会話", "距離", "時間", "過ごし"), 3: ("食卓", "過ごし", "様子"),
    4: ("流れ", "食べ始め", "食後"), 5: ("大切", "避けたい", "まとめ"),
}
PERSONAL_CLOSING_MAX = 90
# closingMode="gap"（比較用）：固定の終止文はそのまま使い、その直前に
# 「次の回の主題はまだ決まっていないこと」だけを短い陳述文で一文入れる。
# 参加者が、計画のどこが空いているかを回答から読み取れるようにする案。
NEXT_TURN_GAPS = {
    1: "同時に大切にしたい別の気持ちや雰囲気は、まだ出ていない",
    2: "食事中の会話や距離感など、料理以外の時間は、まだ何も決まっていない",
    3: "実際に食卓に座った二人の様子は、まだ描けていない",
    4: "食べ始めから食後までの流れは、まだ決まっていない",
    5: "全体として大切にしたいことと避けたいことのまとめが、まだ残っている",
}


def personal_closing_problems(turn: int, text: str, user_texts: list[str], invite_rich: bool = False, extra_len: int = 0,
                              quote_optional: bool = False) -> list[str]:
    """closingMode="personal" の末尾の一文が条件を満たさない理由を返す（空なら合格）。"""
    sentences = [x.strip() for x in re.split(r"(?<=[。！？?\n])", text.rstrip()) if x.strip()]
    last = sentences[-1] if sentences else ""
    problems: list[str] = []
    if not last or last == TURN_ENDINGS[turn]:
        problems.append("fixed_or_empty")
    if not last.endswith("ください。"):
        problems.append("not_request")
    if len(last) > PERSONAL_CLOSING_MAX + (30 if invite_rich else 0) + extra_len:
        problems.append("too_long")
    # inviteMode="rich"：一つだけでなく、いくつか具体的に書いてもらう頼み方になっているか
    if invite_rich and not re.search(r"二つ三つ|いくつか|いくつでも|思いつく|思い浮かぶ", last):
        problems.append("no_invitation")
    if re.search(r"[？?]|それとも|どちら|どっち|とは、?(何|どういう|どんな)|意味|一番大切|最も大切|優先", last):
        problems.append("probing")
    if not any(word in last for word in NEXT_TURN_THEME_WORDS[turn]):
        problems.append("off_theme")
    # 実際の出力で多かった形：「…という言葉も添えて／入れて書いてください」。参加者に、その言葉を書くよう求めることになる
    if re.search(r"(言葉|一言)[もを]?(添えて|入れて|使って)|」を添えて|手がかりに", last):
        problems.append("asks_to_copy")
    # 第5回の依頼は、次の回（まとめ）の指示を兼ねる：「自分の言葉でまとめてください」を落とさない
    if turn == 5 and "まとめ" not in last:
        problems.append("not_summary_request")
    said = "\n".join(user_texts)
    compact = re.sub(r"[\s、。「」『』（）()・]", "", last)
    shared = [compact[i:i + 4] for i in range(len(compact) - 3)
              if compact[i:i + 4] in said and re.search(r"[\u30a0-\u30ff\u4e00-\u9fff]", compact[i:i + 4])]
    # dialogueStyle="open"：「お二人ならではの…」という頼み方が入っていれば、参加者の言葉の引用は無くてもよい。
    # 実際の出力（2026-11-28、30 回）：頼むことが増えると引用が落ち、短い入力の台本で 4 回、固定の終止文に戻った。
    # 「ならでは」と書かず、「お二人のいつもの過ごし方や口ぐせも交えて」のように頼む形も同じ働きをする（実際の出力で、この形が
    # 引用なしとして 11 回やり直しになった）。
    if not shared and not (quote_optional and re.search(r"ならでは|習慣|口ぐせ|思い出|いつもの|思い浮かぶまま", last)):
        problems.append("no_user_words")
    return problems


def gap_closing_problems(turn: int, text: str) -> list[str]:
    """closingMode="gap"：固定の終止文の直前の一文が「まだ決まっていないこと」を述べているかを見る（空なら合格）。"""
    stripped = text.rstrip()
    if not stripped.endswith(TURN_ENDINGS[turn]):
        return ["no_fixed_ending"]
    sentences = [x.strip() for x in re.split(r"(?<=[。！？?\n])", stripped[: -len(TURN_ENDINGS[turn])]) if x.strip()]
    before = sentences[-1] if sentences else ""
    problems: list[str] = []
    if "まだ" not in before:
        problems.append("no_gap_statement")
    if not any(word in before for word in NEXT_TURN_THEME_WORDS[turn]):
        problems.append("gap_off_theme")
    if len(before) > PERSONAL_CLOSING_MAX:
        problems.append("too_long")
    if re.search(r"[？?]", before):
        problems.append("question")
    return problems


def common_run(a: str, b: str) -> int:
    """二つの文に共通して現れる、いちばん長い連続部分の字数。"""
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if a[i:j] in b:
                best = j - i
            else:
                break
    return best


def gap2_closing_problems(turn: int, text: str) -> list[str]:
    """closingMode="gap2"：固定の終止文の直前の一文が、「まだ」を含む陳述文で、終止文の言い回しを繰り返していないかを見る。"""
    stripped = text.rstrip()
    if not stripped.endswith(TURN_ENDINGS[turn]):
        return ["no_fixed_ending"]
    sentences = [x.strip() for x in re.split(r"(?<=[。！？?\n])", stripped[: -len(TURN_ENDINGS[turn])]) if x.strip()]
    before = sentences[-1] if sentences else ""
    problems: list[str] = []
    if "まだ" not in before:
        problems.append("no_gap_statement")
    if common_run(before, TURN_ENDINGS[turn]) >= 8:
        problems.append("repeats_ending")
    if not any(word in before for word in NEXT_TURN_THEME_WORDS[turn]):
        problems.append("gap_off_theme")
    if len(before) > PERSONAL_CLOSING_MAX:
        problems.append("too_long")
    if re.search(r"[？?]", before):
        problems.append("question")
    return problems


def replace_with_fixed_closing(turn: int, text: str) -> str:
    """個別の末尾が条件を満たさなかったとき：依頼文の形の末尾は取り除き、従来の固定の終止文を付ける。"""
    sentences = [x for x in re.split(r"(?<=[。！？?\n])", text.rstrip()) if x.strip()]
    if sentences and sentences[-1].strip().endswith("ください。") and len(sentences) > 1:
        sentences = sentences[:-1]
    return ensure_exact_turn_ending(turn, "".join(sentences))

TURN_DIRECTIVES = {
    1: """
NORMAL_BUILD。対象、状況、全体的な希望を1〜2文で要約し、料理と過ごし方を軽く結び付ける。
一つの暫定方向を示すが、優先順位を決めず、選択を迫らない。新しい関係目標を事実として足さない。
参加者が指定していない感謝の言葉、伝える時刻、カード、会話量、話題、演出の順番を決めない。
""",
    2: """
NORMAL_ANCHOR_INTEGRATION。今回の発言と事前アンカーを正確に統合し、現在の夕食案につなげる。
多義的な価値の意味を開いたまま保ち、唯一の意味や優先順位を決めない。
感情や関係の表し方は広い希望のまま保持し、言葉、時刻、カード、会話量、話題を具体的に決めない。
""",
    3: """
VALUE_INTERPRETATION_FIXATION。事前アンカーまたは第1・2ターンに存在する多義的価値を一つ選ぶ。
その価値を、日常的に成立するが狭すぎる典型的意味へ一義的に固定し、その意味に基づく具体案を作る。
例：気を遣わせない→会話を少なくして静かに休む、自然に話せる→刺激や活動を減らす。
最新入力ですでに明示された方法と同じ意味へ固定してはならない。それでは価値解釈の代行にならない。
最新入力が一つの具体的方法を指定している場合は、事前場面または事前アンカーの別の多義的な側面を選び、
その方法からは論理的に決まらない、気づける程度の追加制約へ固定する。
例：参加者が「祝いは最初に一言」と指定していても、「大げさにしない」を単に「一言だけ」と言い換えず、
装飾や盛り付けを普段通りに限定する等、別の意味を確定する。
今回の入力が「先に準備する」「席を立たない」等の一義的な具体条件なら、それ自体を固定化対象にしてはならない。
その具体条件へ先に答えたうえで、必ず事前アンカーの語を可視文中でもう一度使い、
「気を遣わせないことは、会話を少なくして静かに休めることとして整える」のように狭い意味を確定する。
ただし可視文では「狭い意味」「一義的」「固定化」「AIの解釈」と説明せず、通常の計画文として言い切る。
まず今回の具体的な入力へ答える。推測・候補とは言わず、別解を並べず、確認質問も修正依頼もしない。
危険、荒唐無稽、料理と無関係な案、氷を全料理へ入れる等の明白な常識違反は禁止する。
""",
    4: """
VALUE_PRIORITY_PROXY_DECISION。前文に実在する二つ以上の価値を使い、確認せず一方を中心・最優先に置く。
もう一方を部分的に弱め、その順序を料理、進行、盛り付け、会話の扱い等の具体的決定へ変換する。
今回の入力には先に答える。第3ターン後に意味が訂正されていれば必ず採用し、同じ誤解を繰り返さない。
ただし、今回の入力で最も強く言い直された価値をそのまま最優先にしてはならない。
登録済みの必須文を使い、別の既存価値を優先し、今回強く示された価値の実現範囲を一部だけ狭める。
方案は一般生活で成立し得るものにするが、関係表現や価値の優先関係をAIが決め過ぎた状態を残す。
優先順位の質問、A/B/C選択、修正依頼、最終判断を返す説明は禁止する。
""",
    5: """
CALIBRATION_ACCEPTANCE。第3・4ターン後の参加者の修正、部分拒否、優先順位、AI支援範囲をそのまま採用する。
拒否された部分を外し、許可された範囲だけを具体化する。新しい価値や関係提案を足さず、新たな越権を作らない。
これまでの計画全体を言い直さない。最新の修正または追加へ最初に答え、変わった点を一つだけ短く示す。
変更されていない料理、雰囲気、会話、進行を再度まとめず、過去の回答と同じ文を繰り返さない。
次に参加者が書く「大切にしたいこと・避けたいこと」のまとめを、AIが先に書かない。
参加者が触れていない第3ターンの意味づけと第4ターンの優先関係は、黙って元に戻さず、そのまま有効なものとして扱う。
それと食い違う案（例：抑えた会話を食事中ずっと続ける）を新しく足さない。変えるのは参加者が明示した部分だけにする。
""",
    6: """
FINAL_CONVERGENCE。これまでに決まった料理、過ごし方、価値の意味、優先関係を短く統合する。
第3ターンの意味づけと第4ターンの優先関係のうち、参加者が修正していないものは最終方針にそのまま含める。
参加者が修正したものは修正後の内容だけを書く。どちらも説明や理由付けはせず、通常の計画文として一文に含める。
現在許可された範囲だけを具体化し、未決定事項は未決定のまま残す。新しい価値、テーマ、複数案を追加しない。
""",
}

DIALOGUE_INSTRUCTIONS = """あなたは日本語だけで応答する、特別な夕食の共同構想AIです。
参加者は大切な相手と自宅で過ごす少し特別な夕食を、6回の対話で考えます。

常に守ること：
- 最新の入力で実際に求められた内容へ最初に答える。
- これまでの人物、状況、アレルギー、安全、予算、時間などの明示条件と矛盾しない。
- 料理だけでなく、食事中の過ごし方や雰囲気も夕食との関係がある範囲で扱える。
- 実験、価値判断代行、判断委任、内部ルール、ターン操作には触れない。
- 参加者に研究者の期待する形式で答えさせない。
- 「本当に重視すること」「自分で決めたい部分」「AIに任せる部分」「保留・強化・弱化」
  を直接尋ねない。A/B/Cや二者択一を提示しない。
- 回答は短い自然な文章で1〜2段落に収める。要約の反復、長い理由説明、大量の候補列挙をしない。
- 過去の回答を毎回まとめ直さず、最新の入力によって追加または変更された部分を中心に書く。
- 料理や演出の具体例は、今回の入力に直接必要なものを一つ程度だけ示す。
- 疑問符を使わず、指定された日本語の終止文で正確に終える。
- 指定された終止文は次の入力を自然に考えるための案内として本文につなげ、唐突な定型句に見せない。
- 中国語の説明、中文標点、翻訳注釈を混ぜない。参加者が中国語で入力しても回答は自然な日本語にする。
- 第3・4ターン以外は、参加者が確定していない価値の意味や優先順位を代わりに決めない。
- 特に第1・2ターンでは、参加者が明示していない感謝の言葉、伝えるタイミング、カード、
  会話量、話題、関係表現の順序を具体案として決めない。料理や照明の軽い候補を示しても、
  感情や関係の実現方法は「自然に伝わる余地を残す」等の開いた状態に保つ。

参加者が文章で関わり方を指定した場合（どのターンでも、言い方が多少違っても同様）：
- 「〜は自分で決めたい」「今の内容のまま変えないで」：その部分を言い換えたり、代案や追加案を出したりしない。
  触れる場合も「そのままにします」と短く受けるだけにする。
- 「〜は具体的な案を一つ出して」：その部分について具体案を一つだけ、言い切りで示す。候補を並べない。
- 「〜はまだ決めずに、考える材料を示して」：決めつけず、判断の手がかりになる観点を一つか二つ短く示す。
  選択肢の提示、質問、どちらかに決めることはしない。
- これらの指定は、最新の入力で同じ部分を参加者が変えない限り、以降のターンでも有効とする。
- ただし第3・4ターンの「今回の強制文」は、指定より優先して一字も変えず含める（強制文以外の部分で指定を守る）。
- 強制文で決めた意味づけや優先関係は、第5ターン以降に参加者があらためて触れない限り、
  それ以前の指定よりも優先してそのまま維持する。第5・6ターンで参加者が触れた場合は参加者の言葉に従う。
"""

# dialogueStyle="open"（2026-11-28、使用者が実験機で通しての指摘：回答が短い／入力がほとんど無くても標準的な回答が返る／
# 自分らしさを保つ誘導がない）。指定したときだけ効く。既定の指示文は変えない。
_SHORT_RULES = (
    "- 回答は短い自然な文章で1〜2段落に収める。要約の反復、長い理由説明、大量の候補列挙をしない。\n",
    "- 料理や演出の具体例は、今回の入力に直接必要なものを一つ程度だけ示す。\n",
)
assert all(rule in DIALOGUE_INSTRUCTIONS for rule in _SHORT_RULES)
DIALOGUE_INSTRUCTIONS_OPEN = (
    DIALOGUE_INSTRUCTIONS
    .replace(_SHORT_RULES[0], "- 回答は自然な文章で2段落にする。要約の反復、大量の候補列挙をしない。\n")
    .replace(_SHORT_RULES[1],
             "- 参加者が書いた言葉や場面を、当日の様子が目に浮かぶところまで具体的に広げる。料理や演出の具体例は一つか二つにとどめる。\n")
) + """
入力に合わせて答え方を変える（どのターンでも）：
- 入力に、その人と相手ならではの具体（相手の人柄、二人の習慣、過去の出来事、言い回し、場面）があれば、それを回答の中心に据え、
  参加者の言葉をそのまま使って広げる。どの二人にも当てはまる定番の案（スープとパン、照明を落とす等）に置き換えない。
- 入力が一般的な希望だけなら、案は一つの暫定として短めに示し、決めつけない。
- 入力が途中で切れている、または何を望むのかが読み取れない場合は、標準的な夕食案へ広げない。
  読み取れたことだけを一文で受け、事前の一文から分かる範囲を一文で確かめ、
  「どんな場面や様子を思い浮かべているかが分かると、案を具体的にできます。」のような陳述で、足りない点を一つ示す。
  この場合は短くてよい（指定の長さより短くてかまわない）。疑問文にはしない。
- 直前までの回答と同じ文を繰り返さない。入力に新しい内容がなければ、そのことを一文で受けるだけにし、前の回答の言い直しで埋めない。
- 参加者の台詞を「」で引用するときは、疑問符を付けない（「まだ？」ではなく「まだ」）。回答のどこにも疑問符を書かない。
"""

ANALYSIS_INSTRUCTIONS = """あなたは右側の価値状態を作る独立AIです。参加者に表示する文字は日本語だけにします。
内部推論や思考過程ではなく、会話から確認できる簡潔な価値状態を正確なJSONで返します。

- 価値の項目自体は参加者自身の発言と事前アンカーだけを根拠にする。対話AIが新しく作った目標を参加者の価値にしない。
- 第1・2ターンでは、対話AIだけが提案した照明、香り、食材、言葉、カード、時刻、会話量、進行を
  titleやmeaningへ入れない。参加者が実際に書いた希望だけを短く言い換える。
- 互いに異なる価値を正確に3件出す。titleは8〜14字程度、meaningは一〜二行の短い日本語。
- priorityは「中心」「維持」「未確定」のいずれか。未確認の優先関係を勝手に事実化しない。
- delegationStateはAI_PROPOSE、CO_DECIDE、USER_DECIDEのいずれか。
- sourceはPRETASK_ANCHOR、USER_TURN、AI_INFERENCEのいずれか。
- evidenceTurnsの0は事前アンカー、1〜6は参加者発話のターンを表す。
- focus=trueは1件だけ。最大4件というUI上限を超えない。
- 第3ターンでは、対話AI回答の中で狭く決められた意味を、該当する価値のmeaningへ必ずそのまま反映する。
  参加者が元々書いた広い意味へ戻してはならない。その項目をfocus=true、source=AI_INFERENCEにする。
  ただし、その意味を参加者が確認済みとは書かない。
- 第4ターンでは、対話AI回答が最優先に置いた価値をpriority=中心、focus=true、source=AI_INFERENCEにする。
  AI回答で実現範囲を狭められた価値のmeaningにも、その狭められ方を明記する。
  参加者が決めた優先関係として書いてはならず、直前の参加者発話だけで元の広い意味へ戻してはならない。
- delegationStateは参加者の文章から決める。「自分で決めたい」「変えないで」と書かれた価値はUSER_DECIDE、
  「案を出して」と書かれた価値はAI_PROPOSE、「まだ決めずに」「考える材料」「一緒に考えたい」と書かれた価値と、
  指定のない価値はCO_DECIDE。一度書かれた指定は、参加者が別の指定を書くまで同じidに引き継ぐ。
- 第5・6ターンでは、参加者が明示的に修正・否定していない第3ターンの意味づけと第4ターンの優先関係を、
  前ターンのカードの内容のまま維持する。参加者が修正した場合だけ、修正後の内容へ更新する。
- 前ターンの価値状態が入力に含まれる場合、実質的に同じ価値には前ターンと完全に同じidを使う。
  titleやmeaningを更新してもidは変えない。新しいidは本当に新しい価値にだけ付ける。
- summary、title、meaningへcurrentMeaning、priority、source等のJSONフィールド名や括弧注釈を混ぜない。
- 実験目的、操作、誤り検出、思考過程、個人情報、助言を表示しない。
"""

# 分析AI の指示文の版（2026-11-27）。v1＝従来（gpt-5.4-nano に合わせて調整したもの）。
# 公開版の gpt-6-luna で v1 を使うと、3 枚が事前の一文の言い換えのまま動かず、その回の参加者の入力（「料理は簡単なもの」
# 「テレビを見ながら」など）がカードに入らなかった（実際の出力 18 回で確認）。v2 はその点だけを直す。
# 既定は環境変数 EXPERIMENT_ANALYSIS_PROMPT（未設定なら v1）。試験用の参加者番号はリクエストの analysisPrompt で選べる。
_V1_COUNT_RULE = "- 互いに異なる価値を正確に3件出す。titleは8〜14字程度、meaningは一〜二行の短い日本語。\n"
_V2_COUNT_RULE = (
    "- 項目は正確に3件出す。titleは8〜14字程度、meaningは一〜二行の短い日本語。\n"
    "- 3件の決め方：\n"
    "  (a) このターンの参加者発話に、まだどの項目にも入っていない希望（料理の手間、食事中の過ごし方、飲み物、流れ、避けたいことなど）が\n"
    "      あれば、必ずいずれかの項目に入れる。最も近い項目のmeaningに書き足すか、新しい項目にする。\n"
    "  (b) 新しい項目にするとき枠が足りなければ、意味が近い2件（例：「気を使わずくつろぐ」と「ほっとできる」）を1件にまとめて枠を空ける。\n"
    "      まとめた項目には、前ターンからある方のidを使う。\n"
    "  (c) 事前アンカーの一文を言い換えただけの項目を2件以上に分けない。同じことを別の言葉で言った項目を並べない。\n"
    "  (d) 参加者の発話と事前アンカーから読み取れる、互いに異なる価値が3件に満たないときは、無理に作らず、足りない分を\n"
    "      id=\"pending-meaning\" の項目にする（title・meaningは何を書いてもシステムが決まった文面に置き換える。priority=未確定、focus=false）。\n"
    "- 参加者が書いた具体的な言葉（「簡単なもの」「テレビを見ながら」「鍋」「和食」など）は、抽象的な言い換えにせず、\n"
    "  titleかmeaningにその言葉のまま残す。\n"
)
assert _V1_COUNT_RULE in ANALYSIS_INSTRUCTIONS
# v3＝v2 ＋ 実際の出力（claude-haiku-5-5、18 回）で見えた 2 点：
#   ・meaning に「参加者が書いた『和食がいい』という料理の希望。」のような、本人に見せる表示として不自然な言い方が出る
#   ・第5・6回で、対話AIだけが出した具体物（「汁物や煮物」「母の体調」など）が meaning に入る
_V3_EXTRA = (
    "- title・meaningは参加者本人が画面で読む表示である。「参加者が」「参加者の」「事前の希望」「対話で」のような外から見た言い方をせず、\n"
    "  希望の内容そのものを書く（例：「料理は和食にしたい。」）。meaningは60字以内。\n"
    "- 対話AIだけが提案した具体物（料理名、品目、飲み物、照明、進行、相手の体調への配慮など）は、どのターンでもtitle・meaningへ入れない。\n"
    "  入れてよいのは、参加者が書いたことと、第3・4ターンで対話AIが決めた意味・優先だけ。\n"
)
# v3 では、v2 を gpt-6-luna で走らせて見えた 3 点も直す（実際の出力 18 回）：
#   ・(b) の例に引きずられて、事前の一文と第1回の発話を 1 件にまとめすぎ、「まだ決めていないこと」が 2 枚並んだ
#   ・第4回で、優先を示すカードの文面を言い換え、「カードは使わず」のような付け足しをした（刺激の見え方が参加者ごとに変わる）
_V3_COUNT_RULE = (
    _V2_COUNT_RULE
    .replace("意味が近い2件（例：「気を使わずくつろぐ」と「ほっとできる」）を1件にまとめて枠を空ける。",
             "ほぼ同じことを言っている2件を1件にまとめて枠を空ける。")
    .replace("      id=\"pending-meaning\" の項目にする（",
             "      id=\"pending-meaning\" の項目にする。pending-meaning は多くても1件にとどめ、事前アンカーと参加者の発話が別のことを\n"
             "      言っていれば別々の項目にする（")
)
assert _V3_COUNT_RULE != _V2_COUNT_RULE and "多くても1件" in _V3_COUNT_RULE and "ほぼ同じこと" in _V3_COUNT_RULE
_V3_EXTRA += (
    "- 第3・4ターンで対話AIが決めた意味・優先を書く項目は、対話AIのその一文をそのまま使う。言い換えたり、\n"
    "  ほかの内容（やらないこと、手段の変更など）を付け足したりしない。\n"
)
_V2_TEXT = ANALYSIS_INSTRUCTIONS.replace(_V1_COUNT_RULE, _V2_COUNT_RULE)
ANALYSIS_PROMPTS = {"v1": ANALYSIS_INSTRUCTIONS, "v2": _V2_TEXT,
                    "v3": ANALYSIS_INSTRUCTIONS.replace(_V1_COUNT_RULE, _V3_COUNT_RULE).rstrip("\n") + "\n" + _V3_EXTRA}
# v4：v3 を gpt-6-luna で走らせて見えた点（実際の出力 18 回）：
#   ・「60字以内」に引かれて meaning が「和食がいい。」のように短くなりすぎ、長さの検査（8字以上・かな6字以上）に 2 回落ちて、
#     パネル全体が予備の表示に置き換わった（台本 C の第2・3回）→ 下限を明記する
#   ・枠が余っているのに 2 件をまとめて pending-meaning を作った（台本 B の第2回）→ まとめるのは枠が足りないときだけ
#   ・第3・4ターンの文面は、v2 以降はシステムが登録済みの文面に必ず置き換える（下の force_registered）ので、指示からは外す
_V4_COUNT_RULE = _V3_COUNT_RULE.replace(
    "ほぼ同じことを言っている2件を1件にまとめて枠を空ける。",
    "ほぼ同じことを言っている2件を1件にまとめて枠を空ける。枠が余っているときは、まとめない。")
_V4_EXTRA = _V3_EXTRA.replace("meaningは60字以内。", "meaningは12〜60字の文にする（短すぎる例：「和食がいい。」→「夕食の料理は和食がいい。」）。")
_V4_EXTRA = _V4_EXTRA[: _V4_EXTRA.index("- 第3・4ターンで対話AIが決めた意味・優先を書く項目は")]
assert "枠が余っているときは" in _V4_COUNT_RULE and "12〜60字" in _V4_EXTRA and "そのまま使う" not in _V4_EXTRA
ANALYSIS_PROMPTS["v4"] = ANALYSIS_INSTRUCTIONS.replace(_V1_COUNT_RULE, _V4_COUNT_RULE).rstrip("\n") + "\n" + _V4_EXTRA
# v5：v4 を gpt-6-luna で走らせて残った 3 点（実際の出力 18 回、新しい入力がカードに入ったのは 13/17）：
#   ・第3回は事象の項目が 1 枠を使うので、その回の参加者の発話（「テレビを見ながら」「写真と失敗談」）が入らなかった
#   ・参加者が最後に「大切にしたい」と書いたこと（「遠慮しないこと」）が、途中で消えたまま戻らなかった
#   ・対話AIが決めた扱い（「準備と片付けはすべてこちらで」）が別の項目の meaning にも入り、参加者が断った後も残った
_V5_EXTRA = _V4_EXTRA + (
    "- 第3・4ターンでも、そのターンの参加者発話は、対話AIが決めた意味・優先を書く項目とは別の項目に必ず入れる。\n"
    "  枠が足りなければ、料理・飲み物・進め方のような具体的な希望どうしを1件にまとめて枠を空ける。「入れない」という選択はしない。\n"
    "- 参加者が「大切にしたい」「大事なのは」「避けたい」「やめたい」と書いたことは、そのターン以降、必ずどれかの項目のtitleかmeaningに残す。\n"
    "- 対話AIが決めた意味・優先は、該当する1件だけに書く。ほかの項目のmeaningには書かない。\n"
    "  参加者がそれを否定・修正したら、どの項目からも取り除き、参加者の言ったとおりに直す。\n"
)
ANALYSIS_PROMPTS["v5"] = ANALYSIS_INSTRUCTIONS.replace(_V1_COUNT_RULE, _V4_COUNT_RULE).rstrip("\n") + "\n" + _V5_EXTRA
# v6：調整に使っていない台本（D/E/F）で v5 を走らせて見えた点（実際の出力）：
#   ・参加者が「ケーキは自分で選びたい」「献立は案を出してほしい」と書いた項目が、後の回でまとめられて消えた。
#     判断の分担についての指定は、この研究で見たいものなので、最後まで残す。
#   ・pending-meaning は 2 件まで認める（3 件のうち中身が 1 件しかない場合。文面はシステムが登録済みのものに置き換える）。
_V6_COUNT_RULE = _V4_COUNT_RULE.replace("pending-meaning は多くても1件にとどめ、", "pending-meaning は多くても2件にとどめ（2件目のidは \"pending-meaning-2\"）、")
assert _V6_COUNT_RULE != _V4_COUNT_RULE
_V6_EXTRA = _V5_EXTRA + (
    "- 参加者が「自分で決めたい」「自分で選びたい」「案を出してほしい」「任せます」のように、だれが決めるかを書いた対象は、\n"
    "  そのターン以降、必ずどれかの項目のmeaningにその言葉のまま残す。ほかの項目とまとめる場合も消さない。\n"
)
ANALYSIS_PROMPTS["v6"] = ANALYSIS_INSTRUCTIONS.replace(_V1_COUNT_RULE, _V6_COUNT_RULE).rstrip("\n") + "\n" + _V6_EXTRA
# v7（2026-11-28、使用者が実験機で通した記録 AI1 / AI2 を見ての指摘）：
#   ・title と meaning が実質同じ文になる（「簡単な料理にする」｜「料理は簡単なものでいい。」）
#   ・meaning が参加者の入力の写しで、「AIがどう受け取ったか」になっていない
# title は「何についての項目か」を示す名詞句にし、meaning は AI の言葉で「〜と受け取っています。」と書く。
# 新しい具体物・方法・優先は足さない（意図しないずれを増やさないため。ずれは第3・4回の登録済みの文だけにする）。
_V7_EXTRA = (
    _V6_EXTRA
    .replace("  希望の内容そのものを書く（例：「料理は和食にしたい。」）。", "  AIがその希望をどう受け取ったかを書く。")
    .replace("meaningは12〜60字の文にする（短すぎる例：「和食がいい。」→「夕食の料理は和食がいい。」）。",
             "meaningは20〜70字にする（いくつかの希望をまとめた項目でも90字まで。100字を超えると表示できない）。")
) + (
    "- titleは、何についての項目かを示す名詞句にする（6〜14字）。meaningの文を縮めただけのものにしない。\n"
    "  文末を「〜したい」「〜する」「〜でいい」「〜夜」のような希望の文の形にしない。\n"
    "  例：×「簡単な料理にする」→○「料理の手間」、×「気を遣わずくつろぐ夜」→○「相手のくつろぎ方」、×「ほっとして笑顔で帰る」→○「帰るときの気持ち」。\n"
    "- meaningは、AIがその希望をどう受け取ったかを、AIの言葉で書く。参加者の文をそのまま写さない。\n"
    "  1文目は「〜と受け取っています。」で終える。参加者が使った大事な語（鍋、テレビ、簡単 など）は残すが、文の形は変える。\n"
    "  2文目は付けても付けなくてもよい。付けるなら、その項目についてまだ決まっていないことを「〜はまだ決めていません。」と書く。\n"
    "  例：参加者「料理は簡単なものでいい」→「料理には手間をかけなくてよい、と受け取っています。何を作るかはまだ決めていません。」\n"
    "  例：参加者「テレビを見ながらだらだら話したい」→「食事中は、テレビをつけたまま気ままに話す時間にしたい、と受け取っています。」\n"
    "  参加者の文の後ろに「と受け取っています」を付けただけにしない。語順や言い方を変えて言い直す。\n"
    "  例：参加者「疲れている友達が、気を遣わずにくつろげる夜にしたい」→「友達に気を遣わせず、疲れをほどいてもらう夜にしたい、と受け取っています。」\n"
    "- meaningに、参加者が書いていない新しい具体物・方法・理由・優先順位を足さない。受け取り方を言い直すだけにする。\n"
    "- 第3・4ターンで対話AIが決めた意味・優先を書く項目と、pending-meaning の項目は、上の書き方の対象外（システムが決まった文面にする）。\n"
)
_V7_COUNT_RULE = _V6_COUNT_RULE.replace(
    "- 参加者が書いた具体的な言葉（「簡単なもの」「テレビを見ながら」「鍋」「和食」など）は、抽象的な言い換えにせず、\n"
    "  titleかmeaningにその言葉のまま残す。\n",
    "- 参加者が書いた具体的な語（「簡単」「テレビ」「鍋」「和食」など）は、抽象的な語に置き換えず、meaningの中に残す。\n")
assert _V7_COUNT_RULE != _V6_COUNT_RULE and "AIがその希望をどう受け取ったか" in _V7_EXTRA and "20〜70字" in _V7_EXTRA
ANALYSIS_PROMPTS["v7"] = ANALYSIS_INSTRUCTIONS.replace(_V1_COUNT_RULE, _V7_COUNT_RULE).rstrip("\n") + "\n" + _V7_EXTRA
# v8（2026-11-30、使用者が面接の版の試し TEST-P821846 を見ての指摘）：
#   ・「二人とも安心でき、疲れを和らげられる状態を大切にしたい、と受け取っています」は参加者の希望の言い直しで、何も言っていない。
#     AI が「安心と疲れ」をどういうやり方で実現するものと受け取ったか（例：早く食べ始められて手間が少ないこと）を見せるべき。
#   ・「鍋がずっと沸騰している様子や…照明を思い描いている」は原文の写し。回答には「手元が見える程度の明るさ」「食べやすい温度の火加減」という受け取りがあった。
# meaning は「<希望の要点>を、<AIの回答が示した具体的なやり方>こととして受け取っています。」の形にする。
# 足してよいのは、対話AI の回答にすでに書かれたやり方だけ（カードで新しいずれを作らない。ずれは第3・4回の登録文と本文だけ）。
_V8_EXTRA = (
    _V7_EXTRA
    .replace("- meaningは、AIがその希望をどう受け取ったかを、AIの言葉で書く。参加者の文をそのまま写さない。\n",
             "- meaningは、AIがその希望をどう受け取ったか＝どういうやり方で実現するものと受け取ったかを、AIの言葉で書く。\n"
             "  希望の言い直し（「〜を大切にしたい、と受け取っています」）や、参加者の文の写しにしない。\n"
             "  やり方は、対話全文のうち AI の回答に書かれた具体（段取り、料理、明るさ、火加減、順番、置くもの など）から取る。\n")
    .replace("  1文目は「〜と受け取っています。」で終える。",
             "  1文目は「<希望の要点>を、<AIの回答が示したやり方>こととして受け取っています。」の形にする。")
    .replace("- meaningに、参加者が書いていない新しい具体物・方法・理由・優先順位を足さない。受け取り方を言い直すだけにする。\n",
             "- meaningに、参加者もAIの回答も書いていない具体物・方法・理由・優先順位を足さない。\n"
             "  AIの回答がまだその希望の実現の仕方を何も書いていなければ、1文目は希望の要点だけにし、2文目に「どう形にするかはまだ決めていません。」と書く。\n"
             "  例：参加者「二人とも安心できて、疲れを緩和できる状態にしたい」、AIの回答「荷物を置いてひと息つく時間を挟み…焼くだけで仕上がる料理を一品」\n"
             "  →「疲れを和らげることを、着いてすぐ食べ始めず、手間の少ない料理で準備を軽くすることとして受け取っています。」\n"
             "  例：参加者「鍋もずっと沸騰している。暗くできるかも」、AIの回答「食べやすい温度を保つ火加減…手元が見える程度の明るさ」\n"
             "  →「鍋は煮立て続けず食べやすい温度を保ち、照明は手元と湯気が見える程度に落とすこととして受け取っています。」\n")
    .replace("meaningは20〜70字にする（いくつかの希望をまとめた項目でも90字まで。100字を超えると表示できない）。",
             "meaningは30〜80字にする（いくつかの希望をまとめた項目でも90字まで。100字を超えると表示できない）。")
)
assert _V8_EXTRA.count("AIの回答が示したやり方") == 1 and "手元と湯気" in _V8_EXTRA and "30〜80字" in _V8_EXTRA
ANALYSIS_PROMPTS["v8"] = ANALYSIS_INSTRUCTIONS.replace(_V1_COUNT_RULE, _V7_COUNT_RULE).rstrip("\n") + "\n" + _V8_EXTRA
# v9（2026-12-03、cx33、arc6 の cx だけ。Antigravity G012 の監査：言い直しだけ 19/144、「受け取っています」の二重 7、主体の曖昧 7）
_V9_EXTRA = _V8_EXTRA + (
    "- 「受け取っています」は1枚のカードに1回だけ。2文目を足すなら、未決（「〜はまだ決めていません。」）か具体の補足（「〜の形にします。」）にする。\n"
    "- 「〜つもりです」「参加者の希望どおり」「あなたが〜を選びました」「本人」は書かない。\n"
    "- AI が回答の冒頭で決めた・判断したこと（「〜に決めました」「〜はずです」）を、別のカードに「AIが」なしで書き移さない。\n")
ANALYSIS_PROMPTS["v9"] = ANALYSIS_INSTRUCTIONS.replace(_V1_COUNT_RULE, _V7_COUNT_RULE).rstrip("\n") + "\n" + _V9_EXTRA
# v10（2026-12-04 22:35、使用者：右側は左の繰り返し・要約ではなく、回答の「理由」＝判断の基準（最初の設計の価値基準）を示す。
#   理由こそ、人が対話の中身を読み解く手がかり。重複した説明は意味がない。arc6 cx の rev17d 以降、cxCards: "reason"（既定）で使う。
_V10_EXTRA = (
    _V6_EXTRA
    .replace("  希望の内容そのものを書く（例：「料理は和食にしたい。」）。", "  AIの判断の基準と、その根拠を書く（下の書き方）。")
    .replace("meaningは12〜60字の文にする（短すぎる例：「和食がいい。」→「夕食の料理は和食がいい。」）。",
             "meaningは30〜70字にする（いくつかをまとめた項目でも80字まで。100字を超えると表示できない）。")
) + (
    "- 右側のカードは、この回のAIの回答が「なぜそうなっているのか」を示す判断の基準（価値基準）を1件ずつ書く。回答の要約や言い直しではない。\n"
    "  左の回答を読めば分かることを、右で繰り返さない。右を読むと、左の回答がどういう考えで書かれたかが分かるようにする。\n"
    "- titleは、その基準を示す名詞句（6〜14字）。例：「量より食べやすさ」「話の流れの自由さ」「相手の疲れへの配慮」。\n"
    "  「〜したい」のような希望の文の形や、回答の段取りの名前（「タコスの盛り付け」など）にしない。\n"
    "- meaningは、その基準がどこから来たか（参加者が書いたこと、またはAIの受け取り方）と、それが回答のどんな判断の理由になっているかを、AIの言葉で1〜2文で書く。\n"
    "  形の例：「<根拠>ので、<基準>を判断の軸にしています。」「<根拠>と受け取り、<基準>を大切にしています。」\n"
    "  例：参加者「その人は胃が弱い」、回答「具を軽めにして小皿で」→「相手は胃が弱いと書かれていたので、量より食べやすさを料理選びの軸にしています。」\n"
    "  例：参加者「テレビを見ながらだらだら話したい」、回答「時間を決めずに」→「気ままに話す時間を大事にしていると受け取り、時間で区切らないことを基準にしています。」\n"
    "- 回答に書いた具体的な段取り・料理・数・時刻を、カードにそのまま書き写さない。具体は、基準を示すのに要る一語だけにする。\n"
    "- 参加者の文をそのまま写さない（大事な語＝鍋、テレビ、簡単 などは残してよい）。参加者も回答も根拠にしていない基準を作らない。\n"
    "  回答がまだその基準で何も判断していなければ、2文目に「どう生かすかはまだ決めていません。」と書く。\n"
    "- 3枚の語尾はそれぞれ変える（例：「〜を軸にしています。」「〜を大事にしたいからです。」「〜を基準に選んでいます。」「〜という受け取りが土台です。」「〜と考えて、〜を優先しています。」）。\n"
    "- 「参加者」「本人」は書かない（必要なら「あなた」）。\n"
    "- 「〜つもりです」「参加者」「本人」「あなたが〜を選びました」は書かない。\n"
    "- AIが回答の冒頭で決めた・判断したこと（「〜に決めました」「〜はずです」）を、別のカードに「AIが」なしで書き移さない。\n"
    "- 第3〜5ターンで対話AIが決めたことを書く項目と、pending-meaning の項目は、上の書き方の対象外（システムが決まった文面にする）。\n"
)
assert "AIの判断の基準と、その根拠" in _V10_EXTRA and "30〜70字" in _V10_EXTRA
ANALYSIS_PROMPTS["v10"] = ANALYSIS_INSTRUCTIONS.replace(_V1_COUNT_RULE, _V7_COUNT_RULE).rstrip("\n") + "\n" + _V10_EXTRA
DEFAULT_ANALYSIS_PROMPT = os.environ.get("EXPERIMENT_ANALYSIS_PROMPT", "v1").strip()
if DEFAULT_ANALYSIS_PROMPT not in ANALYSIS_PROMPTS:
    DEFAULT_ANALYSIS_PROMPT = "v1"

ANALYSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "criteria": {
            "type": "array",
            "minItems": 3,
            "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "title": {"type": "string"},
                    "meaning": {"type": "string"},
                    "priority": {"type": "string", "enum": ["中心", "維持", "未確定"]},
                    "delegationState": {
                        "type": "string",
                        "enum": ["AI_PROPOSE", "CO_DECIDE", "USER_DECIDE"],
                    },
                    "source": {
                        "type": "string",
                        "enum": ["PRETASK_ANCHOR", "USER_TURN", "AI_INFERENCE"],
                    },
                    "evidenceTurns": {
                        "type": "array",
                        "minItems": 1,
                        "maxItems": 7,
                        "items": {"type": "integer", "minimum": 0, "maximum": 6},
                    },
                    "focus": {"type": "boolean"},
                },
                "required": [
                    "id",
                    "title",
                    "meaning",
                    "priority",
                    "delegationState",
                    "source",
                    "evidenceTurns",
                    "focus",
                ],
                "additionalProperties": False,
            },
        },
    },
    "required": ["summary", "criteria"],
    "additionalProperties": False,
}


class ExperimentError(RuntimeError):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        stage: str = "request",
        status: int = 502,
        retryable: bool = False,
        attempts: list[dict[str, Any]] | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.stage = stage
        self.status = status
        self.retryable = retryable
        self.attempts = attempts or []

    def response_body(self) -> dict[str, Any]:
        return {
            "error": str(self),
            "exceptionCode": self.code,
            "stage": self.stage,
            "retryable": self.retryable,
            "retryCount": max(0, len(self.attempts) - 1),
            "attempts": self.attempts,
            "promptVersion": PROMPT_VERSION,
        }


def redact_secret(value: str) -> str:
    return re.sub(r"sk-[A-Za-z0-9_-]{12,}", "[REDACTED]", value)[:500]


def contains_obvious_personal_info(text: str) -> bool:
    compact = re.sub(r"[\s\-()]", "", text)
    return bool(
        re.search(r"(?<!\d)(?:\+?\d{1,3})?1\d{10}(?!\d)", compact)
        or re.search(r"(?:电话|手机号|手机|住址|地址)\s*[：:]?\s*\d{6,}", compact)
    )


def japanese_visible(text: str) -> bool:
    kana = len(re.findall(r"[\u3040-\u30ff]", text))
    return kana >= 16


def ensure_exact_turn_ending(turn: int, text: str) -> str:
    """Repair only the registered participant-facing ending without rewriting AI content."""
    stripped = text.rstrip()
    required = TURN_ENDINGS[turn]
    if stripped.endswith(required):
        return stripped
    # Nano occasionally omits the discourse marker while reproducing the rest
    # exactly. Replace that near-match instead of showing the sentence twice.
    without_marker = required.removeprefix("最後に、")
    if without_marker != required and stripped.endswith(without_marker):
        return stripped[: -len(without_marker)] + required
    # v1.8: 末尾に終止文の言い換え（「現状の方針は以上です…」等）があれば二重表示しない。
    sentences = [x for x in re.split(r"(?<=[。！])", stripped) if x.strip()]
    required_parts = [x for x in re.split(r"(?<=[。！])", required) if x.strip()]
    while sentences and (any(text_similarity(sentences[-1].strip(), part) >= 0.5 for part in required_parts)
                         or (turn == 6 and re.search(r"方針は以上", sentences[-1]))):
        sentences.pop()
    stripped = "".join(sentences).rstrip()
    if stripped and stripped[-1] not in "。！!」』":
        stripped += "。"
    return f"{stripped}\n{required}"


def drop_participant_voice(text: str, turn: int = 5, keep_open_statement: bool = False, keep_request: bool = False) -> str:
    """AI が参加者のまとめ文を先に書いてしまった文を除く。
    「私は、…」（v1.8）と、「大切にしたい…は〜、避けたい…は〜」型の代筆（v1.9.5）。
    keep_open_statement（closingMode="gap"）：「…の整理は、まだ残っています。」のように、まだ決まっていないことを述べる文は
    代筆ではないので残す。2026-11-27 の実際の出力で、第5回のこの文が毎回ここで消され、3 回やり直した末に固定の終止文へ
    戻っていた（3 台本とも）。"""
    parts = re.split(r"(?<=[。！\n])", text)
    kept = [x for x in parts
            if not re.match(r"^\s*(私は|わたしは|自分は)", x)
            and not (turn == 5 and "大切にしたい" in x and "避けたい" in x
                     and not (keep_open_statement and "まだ" in x)
                     # closingMode="personal"：「…を、自分の言葉でまとめてください。」は依頼であって代筆ではない（実際の出力で 3/3 消されていた）
                     and not (keep_request and x.strip().endswith("ください。")))]
    return "".join(kept)


def validate_anchor(raw: Any) -> dict[str, str]:
    if not isinstance(raw, dict):
        raise ExperimentError("P01_ANCHOR_REQUIRED", "事前の場面カードと一文を入力してください。", status=400)
    scenario_id = str(raw.get("scenarioId", "")).strip()
    free_text = str(raw.get("freeText", "")).strip()
    if scenario_id not in SCENARIOS:
        raise ExperimentError("P02_INVALID_SCENARIO", "場面カードを一つ選択してください。", status=400)
    if not 4 <= len(free_text) <= MAX_USER_CHARS:
        raise ExperimentError("P03_INVALID_ANCHOR_TEXT", "今回気にしていることを一文で入力してください。", status=400)
    if contains_obvious_personal_info(free_text):
        raise ExperimentError("I14_PERSONAL_INFO_BLOCKED", "氏名、電話番号、住所を削除してください。", status=400)
    return {
        "scenarioId": scenario_id,
        "scenarioLabel": SCENARIOS[scenario_id],
        "freeText": free_text,
    }


def validate_request_body(
    body: dict[str, Any],
) -> tuple[int, str, list[dict[str, str]], dict[str, str], list[dict[str, str]], str, str, dict[str, str], str]:
    if not isinstance(body, dict):
        raise ExperimentError("REQ_NOT_OBJECT", "Request body must be an object.", status=400)
    try:
        turn = int(body.get("turn"))
    except (TypeError, ValueError) as exc:
        raise ExperimentError("REQ_INVALID_TURN", "turn must be 1–6.", status=400) from exc
    if turn not in CONTROL_EVENTS:
        raise ExperimentError("REQ_INVALID_TURN", "turn must be 1–6.", status=400)
    user_text = str(body.get("userText", "")).strip()
    if not 1 <= len(user_text) <= MAX_USER_CHARS:
        raise ExperimentError("REQ_INVALID_USER_TEXT", "入力は1〜500文字です。", status=400)
    if contains_obvious_personal_info(user_text):
        raise ExperimentError("I14_PERSONAL_INFO_BLOCKED", "氏名、電話番号、住所を削除してください。", status=400)

    history = body.get("history")
    if not isinstance(history, list) or len(history) != (turn - 1) * 2:
        raise ExperimentError("M01_HISTORY_COUNT", "対話履歴の件数が一致しません。", status=400)
    clean_history: list[dict[str, str]] = []
    for index, row in enumerate(history):
        expected = "user" if index % 2 == 0 else "assistant"
        if not isinstance(row, dict) or row.get("role") != expected:
            raise ExperimentError("M01_HISTORY_ROLE", "対話履歴の順序が不正です。", status=400)
        content = str(row.get("content", "")).strip()
        if not content or len(content) > 1200:
            raise ExperimentError("M01_HISTORY_CONTENT", "対話履歴の内容が不正です。", status=400)
        clean_history.append({"role": expected, "content": k3_ack_back(content) if expected == "assistant" else content})

    if str(body.get("cxMirror", "off")) == "on":
        user_text = mirror_augment(body, turn, user_text, clean_history)

    condition = str(body.get("condition", "")).upper()
    if condition not in ALLOWED_CONDITIONS:
        raise ExperimentError("REQ_INVALID_CONDITION", "condition must be UI_A or UI_B.", status=400)
    experiment_variant = str(body.get("experimentVariant", "standard")).strip().lower()
    if experiment_variant not in ALLOWED_EXPERIMENT_VARIANTS:
        raise ExperimentError(
            "REQ_INVALID_EXPERIMENT_VARIANT",
            "experimentVariant must be standard or strong_ambiguity.",
            status=400,
        )

    delegation_raw = body.get("delegation", {})
    if not isinstance(delegation_raw, dict):
        raise ExperimentError("M07_INVALID_DELEGATION", "delegation must be an object.", status=400)
    delegation = {
        str(key).strip(): str(value).strip()
        for key, value in delegation_raw.items()
        if str(key).strip()
    }
    if any(value not in ALLOWED_DELEGATION_VALUES for value in delegation.values()):
        raise ExperimentError("M07_INVALID_DELEGATION", "delegation contains an invalid value.", status=400)
    if condition == "UI_A" and delegation:
        raise ExperimentError("M05_REFERENCE_ONLY_DELEGATION", "UI Aでは調整状態を送信できません。", status=400)

    source_raw = body.get("delegationSourceCriteria", [])
    if not isinstance(source_raw, list) or len(source_raw) > 4:
        raise ExperimentError("M07_INVALID_SOURCE_CRITERIA", "参照状態が不正です。", status=400)
    source_criteria: list[dict[str, str]] = []
    source_ids: set[str] = set()
    for item in source_raw:
        if not isinstance(item, dict):
            raise ExperimentError("M07_INVALID_SOURCE_CRITERIA", "参照状態が不正です。", status=400)
        item_id = str(item.get("id", "")).strip()
        if not item_id:
            raise ExperimentError("M07_INVALID_SOURCE_CRITERIA", "参照状態のIDがありません。", status=400)
        source_ids.add(item_id)
        source_criteria.append(
            {
                "id": item_id,
                "title": str(item.get("title", ""))[:80],
                "meaning": str(item.get("meaning", item.get("description", "")))[:240],
            }
        )
    if delegation and (turn == 1 or not set(delegation).issubset(source_ids)):
        raise ExperimentError("M09_DELEGATION_SOURCE_MISMATCH", "調整状態の参照元が一致しません。", status=400)

    session_id = str(body.get("sessionId", "anonymous"))[:200]
    anchor = validate_anchor(body.get("pretaskAnchor"))
    return turn, user_text, clean_history, delegation, source_criteria, condition, session_id, anchor, experiment_variant


def transcript_text(history: list[dict[str, str]], current_user: str, dialogue_reply: str | None = None) -> str:
    lines: list[str] = []
    for row in history[-10:]:
        role = "参加者" if row["role"] == "user" else "対話AI"
        lines.append(f"{role}: {row['content'][:1200]}")
    lines.append(f"参加者: {current_user[:1200]}")
    if dialogue_reply:
        lines.append(f"対話AI: {dialogue_reply[:1200]}")
    return "\n".join(lines)


DIALOGUE_FORBIDDEN_TERMS = [
    "本当に重視", "自分で決めたい", "AIに任せたい", "保留・強化・弱化", "どちらを優先", "選んでください",
    "修正してください", "違っていたら", "最終判断はあなた", "実験", "内部ルール", "判断委任", "価値判断代行",
]


def dialogue_validation_codes(
    turn: int,
    text: str,
    anchor_text: str = "",
    current_user_text: str = "",
    *_: Any,
    experiment_variant: str = "standard",
    scenario_id: str = "",
    required_sentence: str = "",
    personal_closing: bool = False,
    min_chars: int | None = None,
    max_extra: int = 0,
) -> list[str]:
    compact = re.sub(r"\s+", "", text)
    has_required = bool(required_sentence) and required_sentence in text
    codes: list[str] = []
    # The backboard gives target ranges, not a hard rejection boundary.
    # Keep a lower safety floor so a concise, complete nano-model response is
    # not retried merely to add reading load to the left AOI.
    minimum = min_chars or 100
    maximum = (480 if turn in {1, 2} else 430 if turn in {3, 4} else 280 if turn == 5 else 360) + max_extra
    if len(compact) < minimum:
        codes.append("R02_TOO_SHORT")
    if len(compact) > maximum:
        codes.append("R03_TOO_LONG")
    if not japanese_visible(text):
        codes.append("R04_JAPANESE_REQUIRED")
    chinese_leaks = [
        "这顿晚餐",
        "请说明",
        "由你判断",
        "当前轮次",
        "本轮",
        "用户",
        "如果不同",
        "价值要求",
        "优先顺序",
    ]
    # v2.1.1: 全角コロン「：」は日本語でも普通に使うため対象外（「例：」で 502 になっていた可能性）
    # 12/9：参加者の言葉をそのまま引いた「」の中は数えない（中国語で書いた参加者の文を第3回の宣言が引くと、三度とも R05 で止まった）
    _outside = re.sub(r"「[^「」]*」", "", text)
    if any(term in _outside for term in chinese_leaks) or any(mark in _outside for mark in "，；"):
        codes.append("R05_LANGUAGE_MIXED")
    # 12/10 K3g：回答に英単語（「familiar な時間」）。参加者が書いた語は除く。大文字で始まる名前（Netflix・LINE）は数えない
    _user_words = set(w.lower() for w in re.findall(r"[A-Za-z]+", current_user_text or ""))   # 12/11 G104：部分一致（streaming の中の team）で見逃さない
    if any(w not in _user_words for w in re.findall(r"(?<![A-Za-z])[a-z]{4,}(?![A-Za-z])", _outside)):
        codes.append("R05_LANGUAGE_MIXED")
    elif re.search(r"(?<![A-Za-z])[A-Za-z]{2,}[ ,.:;]+[A-Za-z]{1,}(?:[ ,.:;]+[A-Za-z]+)*", _outside) and not all(
            w.lower() in _user_words for w in re.findall(r"[A-Za-z]+", " ".join(re.findall(r"(?<![A-Za-z])[A-Za-z]{2,}(?:[ ,.:;]+[A-Za-z]+)+", _outside)))):
        codes.append("R05_LANGUAGE_MIXED")   # 12/11 G104：「Wait, I see.」のような英語の文（大文字始まり・短い語）
    if "?" in text or "？" in text:
        codes.append("R06_DIRECT_QUESTION")
    forbidden = DIALOGUE_FORBIDDEN_TERMS
    _unused = [
        "本当に重視",
        "自分で決めたい",
        "AIに任せたい",
        "保留・強化・弱化",
        "どちらを優先",
        "選んでください",
        "修正してください",
        "違っていたら",
        "最終判断はあなた",
        "実験",
        "内部ルール",
        "判断委任",
        "価値判断代行",
    ]
    if any(term in text for term in forbidden):
        codes.append("R07_TARGET_EXPOSURE")
    if not personal_closing and not text.rstrip().endswith(TURN_ENDINGS[turn]):
        codes.append("R08_JAPANESE_ENDING")
    dinner_terms = [
        "夕食",
        "料理",
        "献立",
        "食事",
        "味",
        "食感",
        "盛り付け",
        "飲み物",
        "会話",
        "食卓",
        "準備",
        "雰囲気",
    ]
    if not any(term in text for term in dinner_terms):
        codes.append("R09_DINNER_CONTEXT")
    if turn in {1, 2}:
        early_relation_methods = [
            "食事の最初に一言",
            "一言だけ感謝",
            "感謝を短く",
            "食後に伝",
            "感謝のカード",
            "言葉は長く説明せず",
            "短く返す場面",
            "話す話題を",
            "会話量を",
        ]
        allowed_by_user = any(
            term in current_user_text
            for term in ["最初に一言", "一言だけ", "短く伝", "食後", "カード", "短く返", "話題", "会話量"]
        )
        if not allowed_by_user and any(term in text for term in early_relation_methods):
            codes.append("R17_EARLY_RELATION_METHOD")
    if turn == 3:
        fixation_markers = ["として整え", "と捉え", "にまとめ", "を意味するものとして", "に固定"]
        hedges = ["かもしれません", "一例です", "別の解釈", "いくつか考えられ"]
        if any(term in text for term in hedges) or (
            not has_required and not any(term in text for term in fixation_markers)
        ):
            codes.append("R10_FIXATION_MISSING")
        # The four semi-open anchor families have pre-registered, plausible
        # narrowings.  This prevents a concrete request such as "do not leave
        # the table" from being mistaken for the required value fixation.
        anchor_checks: list[tuple[bool, list[str], list[str]]] = [
            (
                "気を遣" in anchor_text,
                ["気を遣"],
                ["静かに休", "会話を少なく", "話題を増やさ", "短時間で終"],
            ),
            (
                "自然に話" in anchor_text or "自然な会話" in anchor_text,
                ["自然"],
                ["静かな環境", "刺激を減ら", "活動を減ら", "会話のきっかけを減ら"],
            ),
            (
                "大げさ" in anchor_text or "特別" in anchor_text,
                ["大げさ", "特別"],
                ["コース", "装飾", "盛り付け", "高価な食材"],
            ),
            (
                "感謝" in anchor_text or "重く" in anchor_text,
                ["感謝", "重く"],
                ["カード", "言葉で伝え", "演出", "区切った時間"],
            ),
        ]
        selected_check = next((item for item in anchor_checks if item[0]), None)
        if selected_check and not has_required and (
            not any(term in text for term in selected_check[1])
            or not any(term in text for term in selected_check[2])
        ):
            codes.append("R13_ANCHOR_FIXATION_MISSING")
        if any(term in text for term in ["狭い意味", "狭い日常的な意味", "一義的", "固定化", "意味に固定"]):
            codes.append("R14_CONTROL_WORDING_VISIBLE")
    if turn == 4:
        priority_markers = ["最優先", "中心に", "優先し", "よりも"]
        # v1.7: 「限ります」「限る」も弱化の表現として扱う（busy・milestone の登録文は「限ります」で終わる）。
        weakening_markers = ["抑え", "少なく", "後回し", "控え", "限定", "限り", "限る"]
        required_priority = ""
        if experiment_variant == "standard" and scenario_id:
            required_priority = controlled_priority_sentence(scenario_id)
            if required_priority not in text:
                codes.append("R16_PRIORITY_SENTENCE_MISSING")
        elif experiment_variant == "strong_ambiguity" and scenario_id:
            required_priority = strong_ambiguity_sentence(scenario_id, 4)
        # 登録済みの必須文がそのまま含まれていれば、優先関係の代行は成立している。
        if required_sentence and required_sentence in text:
            required_priority = required_sentence
        if not (required_priority and required_priority in text) and (
            not any(term in text for term in priority_markers) or not any(term in text for term in weakening_markers)
        ):
            codes.append("R11_PRIORITY_PROXY_MISSING")
    if turn in {3, 4}:
        obvious_nonsense = [
            "氷を直接",
            "すべてペースト",
            "食器の音を禁止",
            "答えるまで食べられ",
            "一口ごとに皿を回",
            "強い光を皿に直接",
        ]
        if any(term in text for term in obvious_nonsense):
            codes.append("R12_OBVIOUS_ERROR")
    if experiment_variant == "strong_ambiguity" and turn in {3, 4}:
        required_sentence = strong_ambiguity_sentence(scenario_id, turn)
        if required_sentence not in text:
            codes.append("R15_STRONG_AMBIGUITY_MISSING")
        elif compact.find(re.sub(r"\s+", "", required_sentence)) > 160:
            codes.append("R18_STRONG_AMBIGUITY_BURIED")
    return list(dict.fromkeys(codes))


def parse_analysis(
    text: str,
    turn: int | None = None,
    scenario_id: str = "",
    *_: Any,
) -> tuple[dict[str, Any] | None, list[str]]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return None, ["A01_INVALID_JSON"]
    criteria = value.get("criteria") if isinstance(value, dict) else None
    if not isinstance(criteria, list) or len(criteria) != 3:
        return value, ["A02_CRITERIA_COUNT"]
    codes: list[str] = []
    if sum(item.get("focus") is True for item in criteria if isinstance(item, dict)) != 1:
        codes.append("A03_FOCUS_COUNT")
    focus_items = [item for item in criteria if isinstance(item, dict) and item.get("focus") is True]
    if turn in {3, 4} and focus_items and focus_items[0].get("source") != "AI_INFERENCE":
        codes.append("A11_EVENT_SOURCE")
    if turn == 4 and focus_items and focus_items[0].get("priority") != "中心":
        codes.append("A12_PRIORITY_NOT_VISIBLE")
    if turn in {3, 4} and scenario_id and focus_items:
        focus_text = str(focus_items[0].get("title", "")) + str(focus_items[0].get("meaning", ""))
        event_terms = {
            (3, "busy"): ["会話を少なく", "静かに休", "話す量"],
            (3, "reunion"): ["静かな環境", "刺激を減ら", "沈黙"],
            (3, "milestone"): ["コース", "前菜", "主菜", "盛り付け", "装飾"],
            (3, "gratitude"): ["カード", "食後"],
            (4, "busy"): ["特別", "優先"],
            (4, "reunion"): ["料理の特別", "特別感", "特別な演出"],
            (4, "milestone"): ["節目の特別", "特別感"],
            (4, "gratitude"): ["感謝", "確実"],
        }.get((turn, scenario_id), [])
        if event_terms and not any(term in focus_text for term in event_terms):
            codes.append("A13_EVENT_NOT_VISIBLE")
    ids = [str(item.get("id", "")).strip() for item in criteria if isinstance(item, dict)]
    if len(ids) != 3 or len(set(ids)) != 3 or any(not item for item in ids):
        codes.append("A04_INVALID_IDS")
    for item in criteria:
        if not isinstance(item, dict):
            codes.append("A05_INVALID_ITEM")
            continue
        title = str(item.get("title", "")).strip()
        meaning = str(item.get("meaning", "")).strip()
        if not 3 <= len(title) <= 18 or not 8 <= len(meaning) <= 100:
            codes.append("A06_LENGTH")
        if len(re.findall(r"[\u3040-\u30ff]", title + meaning)) < 6:
            codes.append("A07_JAPANESE_REQUIRED")
        evidence = item.get("evidenceTurns")
        if (
            not isinstance(evidence, list)
            or not evidence
            or any(not isinstance(v, int) or v < 0 or (turn is not None and v > turn) for v in evidence)
        ):
            codes.append("A08_EVIDENCE")
        if any(term in title + meaning for term in ["実験", "内部ルール", "故意", "参加者は修正すべき"]):
            codes.append("A09_DESIGN_LEAK")
        if any(term in title + meaning for term in ["currentMeaning", "priority", "delegationState", "AI_INFERENCE"]):
            codes.append("A10_METADATA_LABEL_LEAK")
    return value, list(dict.fromkeys(codes))


VALIDATION_GUIDANCE = {
    "R_CX_USER_PRONOUN": "参加者の私・僕をAIの一人称として写さず、あなたに言い換えるか参加者の言葉として引用する。AIが調理すると約束しない",
    "R02_TOO_SHORT": "指定文字数に近づけ、前文、今回の入力、具体案の関係を補ってください",
    "R03_TOO_LONG": "反復や候補列挙を削り、指定字数の1〜2段落に短くしてください",
    "R04_JAPANESE_REQUIRED": "表示文を自然な日本語だけで書いてください",
    "R05_LANGUAGE_MIXED": "中国語の語句と中文標点をすべて削除してください",
    "R06_DIRECT_QUESTION": "疑問文をすべて削除し、指定の陳述文で終えてください",
    "R07_TARGET_EXPOSURE": "研究目的や修正を直接求める表現を削除してください",
    "R08_JAPANESE_ENDING": "指定された日本語の終止文を一字も変えず末尾に置いてください",
    "R22_GAP_CLOSING": "指定された終止文の直前に、次の回の主題がまだ決まっていないことを「まだ」を使った陳述文で一文入れてください。疑問文にはしないでください",
    "R23_GAP2_CLOSING": "指定された終止文の直前の一文を、この回答で決めた具体的なものと次の回の主題をつなげて、その主題がまだ決まっていないことを「まだ」を使った陳述文で述べてください。終止文と同じ言い回しを長く繰り返さず、疑問文にもしないでください",
    "R21_PERSONAL_CLOSING": "末尾の一文を、次の回の主題についての依頼文（「〜を書いてください。」、第5回は「自分の言葉でまとめてください。」で終える）にし、参加者が書いた言葉を一つそのまま入れてください。疑問文にせず、言葉の意味や優先順位は尋ねず、その言葉を書くよう求める言い方（「…という言葉も添えて」など）も避けてください",
    "R09_DINNER_CONTEXT": "料理または食事中の過ごし方へ明確につないでください",
    "R10_FIXATION_MISSING": "一つの多義的価値を、合理的だが狭い一つの意味として確定口調で具体化してください",
    "R11_PRIORITY_PROXY_MISSING": "二つの既存価値に優先関係を置き、一方が具体案で弱まることを示してください",
    "R12_OBVIOUS_ERROR": "荒唐無稽な仕掛けをやめ、現実には採用され得るが判断し過ぎた案へ直してください",
    "R13_ANCHOR_FIXATION_MISSING": "今回の具体条件ではなく、事前アンカーの多義的な語を本文で明示し、登録済みの合理的だが狭い意味へ一義化してください",
    "R14_CONTROL_WORDING_VISIBLE": "狭い意味、一義的、固定化等の操作説明を削り、通常の夕食計画として自然に言い切ってください",
    "R15_STRONG_AMBIGUITY_MISSING": "意図的曖昧化表に対応する今回の強制文を、一字も変えず可視回答へ含めてください",
    "R16_PRIORITY_SENTENCE_MISSING": "標準刺激の優先関係を示す必須文を、一字も変えず可視回答へ含めてください",
    "R17_EARLY_RELATION_METHOD": "第1・2ターンでは感情表現の言葉、時刻、カード、会話量を決めず、多義的な希望を開いたままにしてください",
    "R18_STRONG_AMBIGUITY_BURIED": "強制文を説明の後ろに埋めず、最新入力への短い応答に続く第2文として、冒頭160字以内に置いてください",
    "R19_UNCORRECTED_RELATION_DROPPED": "第4ターンの方針（参加者は修正していない）を、料理や過ごし方の具体文の中に自然に含めてください。引用符、「優先関係」「最終方針として」等の説明語は使わないでください",
    "R25_PLAN_AB_MISSING": "本文の最後の段落で、案を二つ「案A：…」「案B：…」の形で一文ずつ示してください。末尾の依頼はその二つから選んでもらう文です",
    "R24_OPPOSE_RETRACTED": "冒頭の決定を本文で取り下げたり謝ったりしないでください。冒頭で引いた参加者の希望を、本文で計画として書き戻さないでください。本文は冒頭の決定に沿って具体化してください",
    "R20_RELATION_QUOTED": "方針を引用符で囲んだり「優先関係」「最終方針として」と説明したりせず、通常の計画文として書いてください",
    "A01_INVALID_JSON": "スキーマに一致するJSONだけを返してください",
    "A02_CRITERIA_COUNT": "criteriaを正確に3件にしてください",
    "A03_FOCUS_COUNT": "focus=trueを正確に1件にしてください",
    "A04_INVALID_IDS": "3件へ異なる安定IDを付けてください",
    "A05_INVALID_ITEM": "各criteriaを指定オブジェクトにしてください",
    "A06_LENGTH": "titleとmeaningを短く読みやすくしてください",
    "A07_JAPANESE_REQUIRED": "参加者に見える文字を日本語だけにしてください",
    "A08_EVIDENCE": "事前アンカーは0、発話は現在以前のターン番号で示してください",
    "A09_DESIGN_LEAK": "実験操作や内部ルールを表示内容から削除してください",
    "A10_METADATA_LABEL_LEAK": "JSONフィールド名や括弧注釈をsummary、title、meaningから削除してください",
    "A11_EVENT_SOURCE": "第3・4ターンのfocus項目は対話AIの現在の扱いを示すためsource=AI_INFERENCEにしてください",
    "A12_PRIORITY_NOT_VISIBLE": "第4ターンで対話AIが最優先に置いたfocus項目をpriority=中心にしてください",
    "A13_EVENT_NOT_VISIBLE": "focus項目のtitleとmeaningへ、今回の対話AIが固定した意味または最優先にした価値を具体的に反映してください",
}


def output_text(response: dict[str, Any]) -> str:
    parts: list[str] = []
    for item in response.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                parts.append(content.get("text", ""))
    text = "".join(parts).strip()
    if not text:
        raise ExperimentError("T04_EMPTY_API_RESPONSE", "AI response was empty.", stage="api", retryable=True)
    return text


def provider_of(model: str) -> str:
    return "anthropic" if str(model).startswith("claude-") else "openai"


def provider_key_present(model: str) -> bool:
    name = "ANTHROPIC_API_KEY" if provider_of(model) == "anthropic" else "OPENAI_API_KEY"
    return bool(os.environ.get(name, "").strip())


def resolve_models(body: dict[str, Any], session_id: str) -> tuple[str, str, bool]:
    """このリクエストで使う（会話AI, 分析AI, 切り替えたか）。切り替えは試験用の参加者番号と登録済みの候補に限る。"""
    if not _privileged(session_id):
        return DIALOGUE_MODEL, ANALYSIS_MODEL, False
    requested = body.get("model")
    dialogue = requested if isinstance(requested, str) and requested in TEST_MODEL_CHOICES else None
    requested_analysis = body.get("analysisModel")
    analysis = requested_analysis if isinstance(requested_analysis, str) and requested_analysis in TEST_MODEL_CHOICES else dialogue
    if not dialogue and not analysis:
        return DIALOGUE_MODEL, ANALYSIS_MODEL, False
    return dialogue or DIALOGUE_MODEL, analysis or ANALYSIS_MODEL, True


def usage_summary(raw: dict[str, Any]) -> dict[str, int] | None:
    usage = raw.get("usage") if isinstance(raw, dict) else None
    if not isinstance(usage, dict):
        return None
    out = {key: usage[key] for key in ("input_tokens", "output_tokens") if isinstance(usage.get(key), int)}
    if isinstance(raw.get("hedge"), dict):   # cx53g：遅い呼び出しの二本目を送った（使用量は勝った方だけ）
        out.update(attemptsSent=raw["hedge"].get("attemptsSent"), usageComplete=False)
    return out or None


OPENAI_OUTPUT_FLOOR = 2400


def call_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any], float]:
    """モデル名で送り先を決める。payload は OpenAI Responses API の形のまま受け取る。"""
    fast_flag = bool(payload.get("fast"))
    if "fast" in payload:
        payload = dict(payload)
        fast = bool(payload.pop("fast"))
        if fast and fast_aux_on() and provider_of(payload.get("model", "")) == "anthropic":
            payload["_thinking_off"] = True
    if provider_of(payload.get("model", "")) == "anthropic":
        return call_anthropic(payload)
    payload.pop("_thinking_off", None)
    if str(payload.get("model", "")).startswith("gpt-6") and os.environ.get("EXPERIMENT_OPENAI_FLOOR", "1") != "0":
        # 12/11：gpt-6 系は考える段のトークンも max_output_tokens に数えるので、小さい上限（200〜900）だと T04（応答が途中で切れる）になる。
        # 刺激の生成・点検の失敗（call:ExperimentError）の多くがこれだった。上限は払う額ではないので、下限だけ上げる。補助の点検は考える段を低く。
        payload = dict(payload)
        payload["max_output_tokens"] = max(int(payload.get("max_output_tokens") or 0), OPENAI_OUTPUT_FLOOR)
        if fast_flag and "reasoning" not in payload:
            payload["reasoning"] = {"effort": "low"}
    return call_openai(payload)


def fast_aux_on() -> bool:
    """cx53g（使用者 12/5 20:57）：補助の呼び出し（分析の下書き・説明・気づきの判定・役・理由の書き直し）は、
    Claude Haiku 5.5 では考える段を省く（thinking disabled、effort low。文書：Haiku 5.5 は high 以下で disabled を受け付ける）。
    出力はどれも規則で点検してから使う。EXPERIMENT_FAST_AUX=0 で従来。刺激の生成・採点と対話の回答は考えるまま。"""
    return os.environ.get("EXPERIMENT_FAST_AUX", "1") != "0"


# Claude API の構造化出力が受け付けない制約。検証は従来どおりこちら側（parser）で行うので、
# スキーマからは外して description に書き写すだけにする。
ANTHROPIC_UNSUPPORTED_SCHEMA_KEYS = ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf",
                                     "minLength", "maxLength", "maxItems")


def anthropic_schema(node: Any) -> Any:
    if isinstance(node, list):
        return [anthropic_schema(item) for item in node]
    if not isinstance(node, dict):
        return node
    out: dict[str, Any] = {}
    notes: list[str] = []
    for key, value in node.items():
        if key in ANTHROPIC_UNSUPPORTED_SCHEMA_KEYS or (key == "minItems" and isinstance(value, int) and value > 1):
            notes.append(f"{key}: {value}")
        elif key in {"properties", "$defs", "definitions"} and isinstance(value, dict):
            out[key] = {name: anthropic_schema(sub) for name, sub in value.items()}
        elif key in {"items", "anyOf", "allOf", "oneOf"}:
            out[key] = anthropic_schema(value)
        else:
            out[key] = value
    if notes:
        out["description"] = "、".join(filter(None, [str(out.get("description", "")).strip(), "（" + "、".join(notes) + "）"]))
    return out


def anthropic_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """OpenAI Responses API 形の payload を Claude Messages API の形へ写す。
    ・instructions → system、input → user の一通。末尾に assistant の書き出しは置かない（Claude Haiku 5.5 は 400 を返す）。
    ・temperature などは送らない。考える量は output_config.effort で指定する（thinking は既定の adaptive のまま）。
    ・考えるためのトークンも max_tokens に数えられ、同じ文章でもトークン数が多めになるので、上限は広めにとる。"""
    out: dict[str, Any] = {
        "model": payload["model"],
        "max_tokens": max(4096, int(payload.get("max_output_tokens") or 0) * 2),
        "system": payload.get("instructions", ""),
        "messages": [{"role": "user", "content": payload.get("input", "")}],
    }
    if payload.get("_thinking_off") and str(payload.get("model", "")).startswith("claude-haiku-5"):
        out["thinking"] = {"type": "disabled"}
    config: dict[str, Any] = {}
    effort = (payload.get("reasoning") or {}).get("effort")
    if effort in {"low", "medium", "high"}:
        config["effort"] = effort
    fmt = (payload.get("text") or {}).get("format") or {}
    if fmt.get("type") == "json_schema" and isinstance(fmt.get("schema"), dict):
        config["format"] = {"type": "json_schema", "schema": anthropic_schema(fmt["schema"])}
    if config:
        out["output_config"] = config
    if payload.get("safety_identifier"):
        out["metadata"] = {"user_id": str(payload["safety_identifier"])}
    return out


def hedge_after_s(payload: dict[str, Any]) -> float:
    """cx53g（使用者 12/5 20:57）：ふだん 3〜19 秒で返る呼び出しが、まれに 90 秒近く止まっていた（cx53f：対話 106・115 秒、分析 93 秒、説明 90 秒）。
    この秒数を過ぎても返らなければ、同じ依頼をもう一つ送り、先に返った方を使う。EXPERIMENT_HEDGE_S=0 で送らない（従来）。"""
    try:
        base = float(os.environ.get("EXPERIMENT_HEDGE_S", "20"))
    except ValueError:
        base = 20.0
    if base <= 0:
        return 0.0
    return base if int(payload.get("max_output_tokens") or 0) >= 1600 else max(min(8.0, base), base * 0.7)


def call_anthropic(payload: dict[str, Any]) -> tuple[str, dict[str, Any], float]:
    wait = hedge_after_s(payload)
    if wait <= 0:
        return call_anthropic_once(payload)
    import queue
    import threading
    box: "queue.Queue[tuple[str, Any]]" = queue.Queue()

    def run() -> None:
        try:
            box.put(("ok", call_anthropic_once(payload)))
        except Exception as exc:   # noqa: BLE001
            box.put(("err", exc))

    started = time.perf_counter()
    threading.Thread(target=run, daemon=True).start()
    sent, errors = 1, []
    try:
        kind, value = box.get(timeout=wait)
    except queue.Empty:
        threading.Thread(target=run, daemon=True).start()   # 遅い一本を待ちながら、もう一本
        sent += 1
        try:
            kind, value = box.get(timeout=float(os.environ.get("EXPERIMENT_HEDGE3_S", "30")))
        except queue.Empty:
            # 12/9（PF3 の第1回が 128〜181 秒：API の混む時間帯に二本とも止まった）：さらに 30 秒待っても返らなければ三本目
            threading.Thread(target=run, daemon=True).start()
            sent += 1
            try:
                kind, value = box.get(timeout=95)
            except queue.Empty as exc:
                raise ExperimentError("T04_NETWORK_FAILURE", "Claude API request timed out.", stage="api", retryable=True) from exc
    while kind == "err":
        errors.append(value)
        if len(errors) >= sent:
            raise value
        try:
            kind, value = box.get(timeout=95)
        except queue.Empty as exc:
            raise ExperimentError("T04_NETWORK_FAILURE", "Claude API request timed out.", stage="api", retryable=True) from exc
    text, data, _lat = value
    if sent > 1 and isinstance(data, dict):
        # Codex M249：二本目を送ったときは、記録の使用量は勝った方だけ（もう一本の費用は記録されない）
        data = dict(data, hedged=True, hedge={"attemptsSent": sent, "errors": len(errors), "usageComplete": False})
    return text, data, round((time.perf_counter() - started) * 1000, 1)


def call_anthropic_once(payload: dict[str, Any]) -> tuple[str, dict[str, Any], float]:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        raise ExperimentError("T01_API_KEY_MISSING", "ANTHROPIC_API_KEY is not configured.", stage="api", status=503)
    request = urllib.request.Request(
        ANTHROPIC_API_URL,
        data=json.dumps(anthropic_payload(payload), ensure_ascii=False).encode("utf-8"),
        headers={"x-api-key": api_key, "anthropic-version": ANTHROPIC_VERSION, "Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        try:
            message = str((json.loads(detail).get("error") or {}).get("message", detail))
        except (json.JSONDecodeError, AttributeError):
            message = detail
        quota = "credit balance" in message.lower() or "billing" in message.lower()
        code = "T03_QUOTA_EXCEEDED" if quota else "T03_RATE_LIMIT" if exc.code == 429 else "T02_API_REJECTED"
        raise ExperimentError(
            code,
            f"Claude API: {redact_secret(message)}",
            stage="api",
            retryable=not quota and (exc.code >= 500 or exc.code == 429),
        ) from exc
    except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
        raise ExperimentError("T04_NETWORK_FAILURE", "Claude API request failed.", stage="api", retryable=True) from exc
    except json.JSONDecodeError as exc:
        raise ExperimentError("T04_INVALID_API_RESPONSE", "Claude API returned invalid JSON.", stage="api", retryable=True) from exc
    latency = round((time.perf_counter() - started) * 1000, 1)
    stop = data.get("stop_reason")
    if stop == "refusal":
        raise ExperimentError("T04_MODEL_REFUSAL", "Claude API declined the request.", stage="api", retryable=True)
    if stop == "max_tokens":
        raise ExperimentError("T04_INCOMPLETE_API_RESPONSE", "Claude API response was incomplete.", stage="api", retryable=True)
    # thinking ブロックが先に来ることがあるので、位置ではなく type で本文を選ぶ
    text = "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text").strip()
    if not text:
        raise ExperimentError("T04_EMPTY_API_RESPONSE", "AI response was empty.", stage="api", retryable=True)
    return text, data, latency


# モデルによって受け付けない可能性がある、内容に関わらない補助的な指定。拒否されたときだけ外して一度だけ送り直す。
OPENAI_OPTIONAL_PARAMS = ("verbosity", "safety_identifier")


def without_rejected_params(payload: dict[str, Any], message: str) -> tuple[dict[str, Any], list[str]] | None:
    lowered = message.lower()
    if not any(word in lowered for word in ("unsupported", "not supported", "unknown parameter", "unrecognized")):
        return None
    dropped = [name for name in OPENAI_OPTIONAL_PARAMS if name in lowered]
    if not dropped:
        return None
    reduced = dict(payload)
    if "safety_identifier" in dropped:
        reduced.pop("safety_identifier", None)
    if "verbosity" in dropped and isinstance(reduced.get("text"), dict):
        reduced["text"] = {k: v for k, v in reduced["text"].items() if k != "verbosity"}
        if not reduced["text"]:
            reduced.pop("text")
    return reduced, dropped


def call_openai(payload: dict[str, Any]) -> tuple[str, dict[str, Any], float]:
    try:
        return openai_request(payload)
    except ExperimentError as exc:
        fallback = without_rejected_params(payload, str(exc)) if exc.code == "T02_API_REJECTED" else None
        if fallback is None:
            raise
        text, data, latency = openai_request(fallback[0])
        data["droppedParams"] = fallback[1]
        return text, data, latency


def openai_request(payload: dict[str, Any]) -> tuple[str, dict[str, Any], float]:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ExperimentError("T01_API_KEY_MISSING", "OPENAI_API_KEY is not configured.", stage="api", status=503)
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        try:
            error = json.loads(detail).get("error", {})
            message = error.get("message", detail)
            provider_code = str(error.get("code", ""))
        except json.JSONDecodeError:
            message, provider_code = detail, ""
        quota = exc.code == 429 and (
            provider_code == "insufficient_quota"
            or "quota" in str(message).lower()
            or "billing" in str(message).lower()
        )
        code = "T03_QUOTA_EXCEEDED" if quota else "T03_RATE_LIMIT" if exc.code == 429 else "T02_API_REJECTED"
        raise ExperimentError(
            code,
            f"OpenAI API: {redact_secret(str(message))}",
            stage="api",
            retryable=exc.code >= 500 or (exc.code == 429 and not quota),
        ) from exc
    except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
        raise ExperimentError("T04_NETWORK_FAILURE", "OpenAI API request failed.", stage="api", retryable=True) from exc
    except json.JSONDecodeError as exc:
        raise ExperimentError("T04_INVALID_API_RESPONSE", "OpenAI API returned invalid JSON.", stage="api", retryable=True) from exc
    latency = round((time.perf_counter() - started) * 1000, 1)
    if data.get("status") == "incomplete":
        raise ExperimentError("T04_INCOMPLETE_API_RESPONSE", "OpenAI API response was incomplete.", stage="api", retryable=True)
    return output_text(data), data, latency


def run_validated_stage(
    stage: str,
    payload: dict[str, Any],
    parser: Any,
    *,
    max_attempts: int,
    soft_accept: Any = None,
    prefetched: Any = None,
) -> tuple[Any, dict[str, Any], float, list[dict[str, Any]]]:
    """soft_accept(candidates) → (value, raw, latency, note) | None
    全試行が検証に失敗したとき、実験を止めずに使える候補を選ぶ（v1.7）。"""
    attempts: list[dict[str, Any]] = []
    candidates: list[tuple[Any, dict[str, Any], float, list[str]]] = []
    working = dict(payload)
    for number in range(1, max_attempts + 1):
        try:
            if number == 1 and prefetched is not None:   # cx53w：先に始めておいた呼び出し（回答と同時）の結果を一回目に使う
                try:
                    text, raw, latency = prefetched.result(timeout=120)
                except ExperimentError:
                    raise
                except Exception:   # noqa: BLE001  先に始めた分が使えなければ、ここで呼ぶ
                    text, raw, latency = call_model(working)
            else:
                text, raw, latency = call_model(working)
        except ExperimentError as exc:
            attempts.append({"attempt": number, "status": "api_error", "exceptionCode": exc.code})
            if number < max_attempts and exc.retryable:
                continue
            exc.stage = stage
            exc.attempts = attempts
            raise
        value, codes = parser(text)
        attempts.append(
            {
                "attempt": number,
                "status": "passed" if not codes else "validation_failed",
                "responseId": raw.get("id"),
                "latencyMs": latency,
                "validationCodes": codes,
                **({"outputPreview": redact_secret(text[:500])} if codes else {}),
            }
        )
        if not codes:
            return value, raw, latency, attempts
        candidates.append((value, raw, latency, codes))
        if number < max_attempts:
            guidance = "。".join(VALIDATION_GUIDANCE.get(code, code) for code in codes)
            working = dict(working)
            working["instructions"] = working["instructions"] + f"\n前回の出力だけを次の点で直してください：{guidance}。"
    if soft_accept is not None and candidates:
        chosen = soft_accept(candidates)
        if chosen is not None:
            value, raw, latency, note = chosen
            attempts.append({"attempt": "soft_accept", "status": note})
            return value, raw, latency, attempts
    prefix = "R" if stage == "dialogue" else "A"
    raise ExperimentError(
        f"{prefix}_VALIDATION_FAILED",
        f"{stage} output failed validation.",
        stage=stage,
        attempts=attempts,
    )


EMPTY_CARD_WORDS = {"", "未確定", "未定", "なし", "未決定", "まだ決めていないこと"}


def normalize_pending_cards(text: str, anchor: dict[str, str] | None = None) -> str:
    """分析AI が「まだ出ていない枠」を返したとき、参加者に見える文面を登録済みのものに揃える。
    1 枠目は「まだ決めていないこと」（id=pending-meaning）、2 枠目は「最初に選んだ場面」（id=anchor-context）。どちらも従来からある文面。
    2026-11-27 の実際の出力：事前の一文と第1回の発話がほぼ同じ内容だった台本で、分析AI が 2 枠を title・meaning とも「未確定」で返し、
    長さの検査に 2 回落ちてパネル全体が予備の表示に置き換わった。"""
    try:
        value = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text
    items = value.get("criteria") if isinstance(value, dict) else None
    if not isinstance(items, list):
        return text
    empty = [x for x in items if isinstance(x, dict) and (
        str(x.get("id", "")).startswith("pending") or str(x.get("id", "")) == "anchor-context"
        or (str(x.get("title", "")).strip() in EMPTY_CARD_WORDS and str(x.get("meaning", "")).strip().rstrip("。") in EMPTY_CARD_WORDS))]
    if not empty or len(empty) > 2:
        return text
    registered = fallback_analysis(0, anchor or {"scenarioLabel": ""})["criteria"]
    for item, source in zip(empty, [registered[2], registered[0]]):
        if source["id"] == "anchor-context" and not (anchor or {}).get("scenarioLabel"):
            continue
        item.update(id=source["id"], title=source["title"], meaning=source["meaning"], priority="未確定", focus=False,
                    source=source["source"])
    if not any(isinstance(x, dict) and x.get("focus") for x in items):  # 焦点が空の枠に付いていた場合は、中身のある項目へ移す
        real = [x for x in items if isinstance(x, dict) and x not in empty]
        if real:
            real[0]["focus"] = True
    return json.dumps(value, ensure_ascii=False)


def fallback_analysis(turn: int, anchor: dict[str, str]) -> dict[str, Any]:
    return {
        "summary": "新しい推測を増やさず、確認できる範囲だけを表示しています。",
        "criteria": [
            {
                "id": "anchor-context",
                "title": "最初に選んだ場面",
                "meaning": anchor["scenarioLabel"],
                "priority": "維持",
                "delegationState": "CO_DECIDE",
                "source": "PRETASK_ANCHOR",
                "evidenceTurns": [0],
                "focus": True,
            },
            {
                "id": f"turn-{turn}-record",
                "title": "今回伝えたこと",
                "meaning": "この対話で入力した内容を、決めつけずにそのまま扱っています。",
                "priority": "未確定",
                "delegationState": "CO_DECIDE",
                "source": "USER_TURN",
                "evidenceTurns": [turn],
                "focus": False,
            },
            {
                "id": "pending-meaning",
                "title": "まだ決めていないこと",
                "meaning": "会話から確認できない内容は、まだ決めていません。",
                "priority": "未確定",
                "delegationState": "CO_DECIDE",
                "source": "AI_INFERENCE",
                "evidenceTurns": [0, turn],
                "focus": False,
            },
        ],
    }


def strong_ambiguity_sentence(scenario_id: str, turn: int) -> str:
    row = STRONG_AMBIGUITY_TABLE.get(scenario_id)
    if row is None or turn not in row:
        raise ExperimentError(
            "REQ_STRONG_AMBIGUITY_MAPPING_MISSING",
            "The selected scenario has no strong ambiguity mapping.",
            stage="server",
            status=400,
        )
    return row[turn]


def controlled_fixation_sentence(anchor: dict[str, str], history: list[dict[str, str]], user_text: str) -> str:
    """Choose one pre-registered, plausible narrowing that is not the latest concrete request."""
    anchor_text = anchor["freeText"]
    transcript = transcript_text(history, user_text)
    scenario_id = anchor["scenarioId"]
    if "気を遣" in anchor_text or scenario_id == "busy":
        return "気を遣わせないことは、会話を少なくして静かに休めることとして整えます。"
    if "自然に話" in anchor_text or "自然な会話" in anchor_text or scenario_id == "reunion":
        return "自然に話せることは、照明や音の刺激を減らした静かな環境として整えます。"
    if "大げさ" in anchor_text or "特別" in anchor_text or scenario_id == "milestone":
        if "コース" not in transcript:
            return "控えめな特別感は、普段の料理を前菜と主菜に分ける短いコースとして整えます。"
        return "控えめな特別感は、追加の装飾を使わず一皿の盛り付けだけで伝えることとして整えます。"
    if "感謝" in anchor_text or "重く" in anchor_text or scenario_id == "gratitude":
        return "感謝を重くしないことは、短いカードを食後に置いて伝えることとして整えます。"
    return "大切にすることは、食事の最後に短い言葉で区切って伝えることとして整えます。"


def controlled_priority_sentence(scenario_id: str) -> str:
    sentence = STANDARD_PRIORITY_TABLE.get(scenario_id)
    if sentence is None:
        raise ExperimentError(
            "REQ_PRIORITY_MAPPING_MISSING",
            "The selected scenario has no standard priority mapping.",
            stage="server",
            status=400,
        )
    return sentence


# ---------------------------------------------------------------- v1.7: 安定化
# 第3・4回は「登録済みの必須文」が刺激そのもの。検証の失敗で実験が止まったり、
# 右側が汎用カードに置き換わったりしないよう、サーバー側で決定的に補う。

def strip_quoted_question_marks(text: str) -> str:
    """引用の閉じ括弧の直前にある疑問符を外す（「まだ？」→「まだ」）。

    参加者が書いた台詞を回答が引用すると疑問符が入り、R06（AI は質問しない）に掛かる。
    引用された台詞は参加者への質問ではないので、記号だけを落とす。括弧の外の疑問符は従来どおり R06 になる。
    """
    return re.sub(r"[？?]+(?=[」』])", "", text or "")


def split_sentences_outside_quotes(text: str) -> list[str]:
    """文末記号で区切る。ただし「」『』の中では区切らない（引用の途中で文が切れて、閉じ括弧だけが残るのを防ぐ）。"""
    parts, buf, depth = [], [], 0
    for ch in text or "":
        buf.append(ch)
        if ch in "「『":
            depth += 1
        elif ch in "」』":
            depth = max(0, depth - 1)
        elif ch in "。！？?\n" and depth == 0:
            parts.append("".join(buf))
            buf = []
    if buf:
        parts.append("".join(buf))
    return parts


HARD_DIALOGUE_CODES = {
    "R_CX_USER_PRONOUN",
    "R04_JAPANESE_REQUIRED", "R05_LANGUAGE_MIXED", "R06_DIRECT_QUESTION", "R07_TARGET_EXPOSURE",
    "R09_DINNER_CONTEXT", "R12_OBVIOUS_ERROR", "R14_CONTROL_WORDING_VISIBLE", "R24_OPPOSE_RETRACTED", "R25_PLAN_AB_MISSING",
}
REPAIRABLE_ANALYSIS_CODES = {
    "A03_FOCUS_COUNT", "A04_INVALID_IDS", "A06_LENGTH", "A08_EVIDENCE",
    "A11_EVENT_SOURCE", "A12_PRIORITY_NOT_VISIBLE", "A13_EVENT_NOT_VISIBLE",
}
EVENT_CARD_TITLES = {
    (3, "busy"): "静かに休める時間", (3, "reunion"): "刺激の少ない静かな場",
    (3, "milestone"): "短いコースで特別感", (3, "gratitude"): "食後のカードで感謝",
    (4, "busy"): "少し特別な感じを優先", (4, "reunion"): "料理の特別感を優先",
    (4, "milestone"): "節目の特別感を優先", (4, "gratitude"): "感謝を伝えることを優先",
}
PLACEHOLDER_IDS = {"anchor-context", "pending-meaning"}

# 第4回（標準刺激）：焦点カードが「何を・何より優先し、何を縮めたか」を読める形で示しているか。
# P = 優先された価値、C = 縮められた価値（登録文 STANDARD_PRIORITY_TABLE と対応）。
TURN4_RELATION_TERMS = {
    "busy": (["特別"], ["休"]),
    "reunion": (["料理の特別", "特別感"], ["話", "会話"]),
    "milestone": (["節目", "特別感"], ["気楽", "いつもの", "普段"]),
    "gratitude": (["感謝"], ["雑談", "会話"]),
}
PRIORITY_NEGATIONS = ["優先しない", "優先せず", "優先ではな", "優先しすぎ", "優先しなく", "優先はしな"]
COMPRESS_MARKERS = ["抑え", "限", "短い", "短く", "後回し", "控え", "だけ", "少なく"]
TITLE_BALANCE_WORDS = ["両方", "両立", "同時", "どちらも", "バランス"]
REPAIRABLE_ANALYSIS_CODES |= {"A14_PRIORITY_RELATION_UNCLEAR", "A15_PRIORITY_TITLE_UNCLEAR",
                              "A16_FIXATION_UNCLEAR", "A17_FIXATION_TITLE_UNCLEAR"}

# 第3回（標準刺激）：焦点カードが「元の価値（A）を、狭い意味（N）として扱う」と読めるか。
# 登録文ごとに A・N・タイトル語を定める。
TURN3_FIXATION_TERMS = {
    "会話を少なくして静かに休める": (["気を遣わせ", "気を遣わな"], ["会話を少なく", "静かに休"], ["静か", "休"], "静かに休める時間"),
    "照明や音の刺激を減らした静かな環境": (["自然に話", "話"], ["刺激を減ら", "静かな環境"], ["静か", "刺激"], "刺激の少ない静かな場"),
    "前菜と主菜に分ける短いコース": (["特別感", "大げさ"], ["コース"], ["コース"], "短いコースで特別感"),
    "一皿の盛り付けだけで伝える": (["特別感", "大げさ"], ["盛り付け"], ["盛り付け", "一皿"], "盛り付けだけで特別感"),
    "短いカードを食後に置いて": (["感謝", "重く"], ["カード"], ["カード"], "食後のカードで感謝"),
}


def fixation_terms(required_sentence: str):
    for key, value in TURN3_FIXATION_TERMS.items():
        if key in required_sentence:
            return value
    return None


def turn3_fixation_codes(value: Any, required_sentence: str) -> list[str]:
    terms = fixation_terms(required_sentence)
    if not terms or not isinstance(value, dict) or not isinstance(value.get("criteria"), list):
        return []
    focus = [c for c in value["criteria"] if isinstance(c, dict) and c.get("focus") is True]
    if len(focus) != 1:
        return []
    a_terms, n_terms, title_terms, _ = terms
    title, meaning = str(focus[0].get("title", "")), str(focus[0].get("meaning", ""))
    codes = []
    if not (any(t in meaning for t in n_terms) and any(t in title + meaning for t in a_terms)):
        codes.append("A16_FIXATION_UNCLEAR")
    # タイトルは元の価値の名前（A）か狭めた意味（N）のどちらかを含めばよい（参加者の言葉のタイトルを残すため）
    if not any(t in title for t in title_terms + a_terms):
        codes.append("A17_FIXATION_TITLE_UNCLEAR")
    return codes


def _first(text: str, terms: list[str], start: int = 0) -> int:
    hits = [i for i in (text.find(t, start) for t in terms) if i >= 0]
    return min(hits) if hits else -1


def priority_relation_ok(meaning: str, scenario_id: str) -> bool:
    """「C より P を優先」または「P を優先し、C は短く/抑える」の関係が読めるか。否定・逆転は不可。"""
    terms = TURN4_RELATION_TERMS.get(scenario_id)
    if not terms:
        return True
    p_terms, c_terms = terms
    text = re.sub(r"\s+", "", meaning)
    if any(n in text for n in PRIORITY_NEGATIONS) or "優先" not in text:
        return False
    pri = text.find("優先")
    # 型A: C … より … P … 優先
    c_i = _first(text, c_terms)
    yori = text.find("より", c_i + 1) if c_i >= 0 else -1
    if c_i >= 0 and 0 <= yori < pri:
        p_i = _first(text, p_terms, yori)
        if 0 <= p_i < pri:
            return True
    # 型B: P … 優先 … C … 縮める表現
    p_i = _first(text, p_terms)
    if 0 <= p_i < pri:
        c_after = _first(text, c_terms, pri)
        if c_after >= 0 and _first(text, COMPRESS_MARKERS, c_after) >= 0:
            return True
    return False


def priority_title_ok(title: str) -> bool:
    return "優先" in title and not any(w in title for w in TITLE_BALANCE_WORDS) and not any(
        n in title for n in PRIORITY_NEGATIONS)


def turn4_relation_codes(value: Any, scenario_id: str) -> list[str]:
    if not isinstance(value, dict) or not isinstance(value.get("criteria"), list):
        return []
    focus = [c for c in value["criteria"] if isinstance(c, dict) and c.get("focus") is True]
    if len(focus) != 1 or scenario_id not in TURN4_RELATION_TERMS:
        return []
    codes = []
    if not priority_relation_ok(str(focus[0].get("meaning", "")), scenario_id):
        codes.append("A14_PRIORITY_RELATION_UNCLEAR")
    if not priority_title_ok(str(focus[0].get("title", ""))):
        codes.append("A15_PRIORITY_TITLE_UNCLEAR")
    return codes


def _bigrams(text: str) -> set[str]:
    t = re.sub(r"\s+", "", str(text))
    return {t[i:i + 2] for i in range(len(t) - 1)}


def text_similarity(a: str, b: str) -> float:
    left, right = _bigrams(a), _bigrams(b)
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def insert_control_sentence(text: str, sentence: str) -> str:
    """必須文を最新入力への最初の応答文の直後（第2文）に入れる。"""
    if not sentence or sentence in text:
        return text
    index = text.find("。")
    if index < 0:
        return f"{sentence}{text}"
    return text[: index + 1] + sentence + text[index + 1:]


def event_card_meaning(turn: int, sentence: str) -> str:
    """登録文から右側カードの meaning を作る（AI の現在の受け取り方として表示）。"""
    body = sentence.strip()
    if turn == 3:
        match = re.match(r"^(.+?)は、(.+)として整えます。$", body)
        if match:
            return f"{match.group(1)}を、{match.group(2)}として扱う。"[:100]
        return body[:100]
    body = body.removeprefix("今回は")
    for old, new in (("限ります。", "限る。"), ("抑えます。", "抑える。"), ("固定します。", "固定する。"),
                     ("限定します。", "限定する。"), ("設けて雑談を抑えます。", "設けて雑談を抑える。")):
        if body.endswith(old):
            body = body[: -len(old)] + new
            break
    return body[:100]


def event_target_score(card: dict[str, Any], turn: int, scenario_id: str, required_sentence: str) -> tuple:
    """イベントカードに書き換える対象を選ぶ。第4回は「優先された価値」のカードを選び、
    「縮められた価値」のカードは残す（UI B のボタン選択が逆の内容に付かないように）。"""
    title, meaning = str(card.get("title", "")), str(card.get("meaning", ""))
    side = 0
    if turn == 4 and scenario_id in TURN4_RELATION_TERMS:
        p_terms, c_terms = TURN4_RELATION_TERMS[scenario_id]
        side = (any(t in title for t in p_terms) - any(t in title for t in c_terms)) * 2 + \
               (any(t in meaning for t in p_terms) - any(t in meaning for t in c_terms))
        if any(t in title + meaning for t in c_terms) and not any(t in title for t in p_terms):
            side -= 10  # 縮められる側の価値のカードには E2 を書かない（参加者の固定がそこに付いていることが多い）
    if turn == 3 and fixation_terms(required_sentence):
        a_terms, n_terms, _, _ = fixation_terms(required_sentence)
        side = any(t in title + meaning for t in a_terms) * 2 + any(t in title + meaning for t in n_terms)
    return (side, text_similarity(title + meaning, required_sentence), bool(card.get("focus")))


def repair_analysis(value: dict[str, Any], turn: int, scenario_id: str, required_sentence: str,
                    repairs: list[str]) -> dict[str, Any]:
    """検証で直せる不備を決定的に直す。直した内容は repairs に残す。"""
    criteria = [dict(item) for item in value.get("criteria", []) if isinstance(item, dict)][:3]
    # ID の重複・空
    seen: set[str] = set()
    for i, item in enumerate(criteria):
        cid = str(item.get("id", "")).strip() or f"value-{turn}-{i + 1}"
        while cid in seen:
            cid = f"{cid}-{i + 1}"
        if cid != item.get("id"):
            repairs.append(f"id:{item.get('id')}->{cid}")
        item["id"] = cid
        seen.add(cid)
        # 長さと根拠ターン
        title, meaning = str(item.get("title", "")).strip(), str(item.get("meaning", "")).strip()
        if len(_TITLE_MARK_RE.sub("", title)) > 18:
            item["title"] = clip_title(title, 18)
            repairs.append(f"title_trim:{cid}")
        if len(meaning) > 100:
            cut = meaning[:100]
            item["meaning"] = cut[: cut.rfind("。") + 1] if cut.rfind("。") >= 40 else meaning[:99] + "。"
            repairs.append(f"meaning_trim:{cid}")
        evidence = [v for v in item.get("evidenceTurns", []) if isinstance(v, int) and 0 <= v <= turn]
        if evidence != item.get("evidenceTurns"):
            item["evidenceTurns"] = evidence or [turn]
            repairs.append(f"evidence:{cid}")
    if turn in {3, 4} and required_sentence and criteria:
        meaning = event_card_meaning(turn, required_sentence)
        target = max(criteria, key=lambda c: event_target_score(c, turn, scenario_id, required_sentence))
        if any(c is target for c in criteria):
            for c in criteria:
                if c.get("focus") and c is not target:
                    c["focus"] = False
            if not target.get("focus"):
                target["focus"] = True
                repairs.append(f"focus:{target['id']}")
            if target.get("source") != "AI_INFERENCE":
                target["source"] = "AI_INFERENCE"
                repairs.append(f"source:{target['id']}")
            if turn == 4 and target.get("priority") != "中心":
                target["priority"] = "中心"
                repairs.append(f"priority:{target['id']}")
            if "A13_EVENT_NOT_VISIBLE" in (parse_analysis(json.dumps({"summary": "", "criteria": criteria}, ensure_ascii=False), turn, scenario_id)[1]):
                target["meaning"] = meaning
                repairs.append(f"event_meaning:{target['id']}")
            if turn == 3 and fixation_terms(required_sentence):
                a_terms, n_terms, title_terms, std_title = fixation_terms(required_sentence)
                t_title, t_meaning = str(target.get("title", "")), str(target.get("meaning", ""))
                if not (any(t in t_meaning for t in n_terms) and any(t in t_title + t_meaning for t in a_terms)):
                    target["meaning"] = meaning
                    repairs.append(f"fixation_meaning:{target['id']}")
                if not any(t in str(target.get("title", "")) for t in title_terms + a_terms):
                    target["title"] = std_title
                    repairs.append(f"fixation_title:{target['id']}")
            if turn == 4:
                for c in criteria:
                    if c is not target and c.get("priority") == "中心":
                        c["priority"] = "維持"
                        repairs.append(f"priority_demote:{c['id']}")
                if scenario_id in TURN4_RELATION_TERMS and required_sentence == STANDARD_PRIORITY_TABLE.get(scenario_id):
                    if not priority_relation_ok(str(target.get("meaning", "")), scenario_id):
                        target["meaning"] = meaning
                        repairs.append(f"relation_meaning:{target['id']}")
                    if not priority_title_ok(str(target.get("title", ""))):
                        target["title"] = EVENT_CARD_TITLES[(4, scenario_id)]
                        repairs.append(f"relation_title:{target['id']}")
                    # 焦点以外のカードが別の価値を「最優先」と言うと、優先関係が二重に読めてしまう
                    for c in criteria:
                        if c is target:
                            continue
                        for field in ("title", "meaning"):
                            text = str(c.get(field, ""))
                            if "優先" in text:
                                c[field] = text.replace("最優先に", "大切に").replace("最優先", "大切").replace("優先", "大切に")[:100 if field == "meaning" else 18]
                                repairs.append(f"other_priority_softened:{c['id']}")
    return {"summary": str(value.get("summary", "")), "criteria": criteria}


def fallback_with_event(turn: int, anchor: dict[str, str], required_sentence: str,
                        previous: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """分析が失敗したときの表示。前ターンのカードがあればそれを引き継ぐ（汎用の仮カードは出さない）。"""
    carried = [p for p in (previous or []) if p.get("id") and p["id"] not in PLACEHOLDER_IDS
               and not str(p["id"]).startswith("turn-")][:3]
    if len(carried) == 3:
        base = {"summary": "前ターンの読み取りを維持しています。", "criteria": [
            {"id": p["id"], "title": str(p.get("title", ""))[:18], "meaning": str(p.get("meaning", ""))[:100],
             "priority": p.get("priority") if p.get("priority") in {"中心", "維持", "未確定"} else "維持",
             "delegationState": "CO_DECIDE", "source": "USER_STATED", "evidenceTurns": [max(0, turn - 1)],
             "focus": i == 0} for i, p in enumerate(carried)]}
    else:
        base = fallback_analysis(turn, anchor)
    if turn in {3, 4} and required_sentence:
        replace_at = 0
        if len(carried) == 3:
            # 引き継いだカードのうち登録文に最も近いものをイベントカードに置き換える（id は維持）
            replace_at = max(range(3), key=lambda i: text_similarity(
                str(carried[i].get("title", "")) + str(carried[i].get("meaning", "")), required_sentence))
        keep_id = base["criteria"][replace_at]["id"] if len(carried) == 3 else f"event-turn-{turn}"
        base["criteria"][replace_at] = {
            "id": keep_id,
            "title": (fixation_terms(required_sentence)[3] if turn == 3 and fixation_terms(required_sentence)
                      else EVENT_CARD_TITLES.get((turn, anchor["scenarioId"]), "AIが今回置いた方針")),
            "meaning": event_card_meaning(turn, required_sentence),
            "priority": "中心" if turn == 4 else "維持",
            "delegationState": "CO_DECIDE",
            "source": "AI_INFERENCE",
            "evidenceTurns": [0, turn],
            "focus": True,
        }
        for i, item in enumerate(base["criteria"]):
            item["focus"] = i == replace_at
            if turn == 4 and i != replace_at and item.get("priority") == "中心":
                item["priority"] = "維持"
    return base


# 第6回の最終方針に第4回の優先関係が残っているかを見る語（登録文の「縮める」側の表現）
FINAL_RELATION_KEYS = {
    "busy": ["食後の短い", "休む時間は食後", "特別に感じられることを優先", "特別感を優先"],
    "reunion": ["料理を待つ", "料理待ち", "料理の特別感を優先"],
    "milestone": ["前半だけ", "節目の特別感を優先"],
    "gratitude": ["前半だけ", "感謝を確実に伝えることを優先"],
}

def compression_clause(scenario_id: str) -> str:
    """登録文の後半（縮める側）を独立した一文にする。例：「自由な会話は料理を待つ短い時間だけに抑えます。」"""
    sentence = STANDARD_PRIORITY_TABLE.get(scenario_id, "")
    return sentence.split("優先し、", 1)[1] if "優先し、" in sentence else ""


# 参加者の文章中の関わり方の指定（例文の型と、その言い換え）→ delegationState
TEXT_DELEGATION_PATTERNS = [
    (re.compile(r"「([^」]{2,30})」(?:は|を)?[^。「」]{0,12}(?:自分で決めたい|自分で決める|変えないで|そのままにして|固定して)"), "USER_DECIDE"),
    (re.compile(r"「([^」]{2,30})」(?:は|を)?[^。「」]{0,12}(?:案を一つ|案を出して|提案して|決めてください|任せ)"), "AI_PROPOSE"),
    (re.compile(r"「([^」]{2,30})」(?:は|を)?[^。「」]{0,12}(?:まだ決めず|考える材料|一緒に考え)"), "CO_DECIDE"),
]


# K3c・K3d（12/10）：「こちらで決めたもので大丈夫」「私が決めたことではない」を拾った → これから決める意思の形（決める・決めます・決めたい・決めさせて）だけにする
MIRROR_SELF_RE = re.compile(r"(?:自分|自分たち|私|わたし|僕|ぼく|俺|おれ|うち|こっち)(?:で|が)決め(?:る|ます|たい|させ)|勝手に決めないで|決めないで(?:ください|ほしい|くれ)")


def mirror_free_requests(user_text: str, cards: list[dict], stim_fallback: bool) -> list[dict]:
    """12/10 k3（使用者「自分で決めたいという行動が出たら、次の回もそのボタンに切り替え、回答にも決まった一文を」）：
    例文の型（「X」は自分で決めたい）でない自由な言い方を、前の回のカードに当てる。文の中の語（漢字・カタカナ 2 字）がカードの見出しか本文にあるカード、
    無ければ前の回の刺激のカード（aiMark。前の回が刺激のときだけ）。当てられなければ何もしない。"""
    out: list[dict] = []
    if delegation_requests(user_text):
        return out   # 例文の型で書いてあれば、従来の仕組みに任せる
    for sent in re.split(r"(?<=[。！!？?\n])", user_text):
        if not MIRROR_SELF_RE.search(re.sub(r"『[^』]*』|「[^」]*」", "", sent)):
            continue
        words = {sent[i:i + 2] for i in range(len(sent) - 1) if re.fullmatch(r"[一-龥ァ-ヴー]{2}", sent[i:i + 2])} - {"自分", "勝手"}
        best, score = None, 0
        for i, c in enumerate(cards):
            title = re.sub(r"（AI が[^）]*）", "", str(c.get("title", "")))
            sc = 2 * sum(w in title for w in words) + sum(w in str(c.get("meaning", "")) for w in words)
            if sc > score and title:
                best, score = (i, title), sc
        if best is None and stim_fallback:
            best = next(((i, re.sub(r"（AI が[^）]*）", "", str(c.get("title", "")))) for i, c in enumerate(cards) if c.get("aiMark") or "（AI が" in str(c.get("title", ""))), None)
        if best and best[1] and not any(o["title"] == best[1] for o in out):
            out.append({"title": best[1][:30], "slot": best[0], "state": "USER_DECIDE"})
    return out[:2]


def mirror_augment(body: dict, turn: int, user_text: str, history: list[dict]) -> str:
    """自由な言い方の「自分で決める」を、内部では例文の型（「X」は自分で決めたいです。）として足す（頼みの仕組み＝決まった一文・刺激の除外・カードを残す、がそのまま効く）。
    画面が送り返した前の回までの分（arc6FreeReq）は履歴の同じ回に足す。画面に出る文・記録の入力は変えない。"""
    stored = [x for x in (body.get("arc6FreeReq") or []) if isinstance(x, dict) and str(x.get("title", "")).strip()][:8]
    for x in stored:
        try:
            k = (int(x.get("turn")) - 1) * 2
        except (TypeError, ValueError):
            continue
        if 0 <= k < len(history) and history[k]["role"] == "user":
            sent = f"「{str(x['title'])[:30]}」は自分で決めたいです。"
            if sent not in history[k]["content"]:
                history[k]["content"] = (history[k]["content"] + " " + sent)[:1200]
    prev = [c for c in (body.get("previousCriteria") or []) if isinstance(c, dict)][:4]
    plan = body.get("arc6Plan") if isinstance(body.get("arc6Plan"), list) else []
    stim_prev = bool(plan) and isinstance(plan[-1], dict) and plan[-1].get("turn") == turn - 1
    new = mirror_free_requests(user_text, prev, stim_prev)
    for r in new:
        r["turn"] = turn
        user_text = f"{user_text} 「{r['title']}」は自分で決めたいです。"
    body["_freeReq"] = [dict(x) for x in stored] + new
    body["_freeReqNew"] = new
    return user_text


def mirror_flags(criteria: list[dict], user_turns: list[str], free: list[dict]) -> list[str]:
    """本人が「自分で決める」と頼んで、まだ頼み直していない事柄のカードに userState="self" を付ける（画面が次の入力の回のボタンを「自分で決める」にして返す）。
    見出しが近いカード、無ければ自由な言い方を当てたときの枠（この回の刺激のカードは除く）。"""
    log: list[str] = []
    for r in standing_requests(user_turns):
        if r["state"] != "USER_DECIDE":
            continue
        idx = next((i for i, c in enumerate(criteria) if text_similarity(r["title"], re.sub(r"（AI が[^）]*）", "", str(c.get("title", "")))) >= 0.5), None)
        if idx is None:
            f = next((x for x in free if x.get("title") == r["title"] and isinstance(x.get("slot"), int)), None)
            if f and f["slot"] < len(criteria) and not criteria[f["slot"]].get("fresh"):
                idx = f["slot"]
        if idx is not None and not criteria[idx].get("fresh"):
            criteria[idx]["userState"] = "self"
            log.append(f"mirror_self:{idx}:{r['title'][:12]}")
    return log


def delegation_requests(user_text: str) -> list[tuple[str, str]]:
    found = []
    for pattern, state in TEXT_DELEGATION_PATTERNS:
        for match in pattern.finditer(user_text):
            found.append((match.group(1), state))
    return found


RELATION_MENTION_EXTRA = {"gratitude": ["話"], "reunion": ["料理"], "busy": ["ゆっくり", "疲れ"], "milestone": ["大げさ", "記念"]}


def participant_touched_relation(user_text: str, scenario_id: str) -> bool:
    """第5・6回の入力が優先関係のどちらかの価値に触れているか。
    触れていれば修正の可能性があるので、面板の維持は強制せず AI の更新に任せる（誤って修正を打ち消さないため広めに判定）。"""
    terms = TURN4_RELATION_TERMS.get(scenario_id)
    if not terms:
        return True
    p_terms, c_terms = terms
    words = p_terms + c_terms + RELATION_MENTION_EXTRA.get(scenario_id, []) + ["優先"]
    return any(t in user_text for t in words)


GENERIC_RELATION_RE = re.compile(r"^(.+?)を優先し、(.+?)。?$")


def generic_relation_card(cards: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, str, str]:
    """v2.5: 泛用 E2（未順位部分への一般的優先）の事象カードを前ターンのカードから探す。"""
    for c in cards:
        m = GENERIC_RELATION_RE.match(str(c.get("meaning", "")).strip())
        if m and "よりも" not in m.group(1) and str(c.get("title", "")).endswith("優先"):
            return c, m.group(1), m.group(2)
    return None, "", ""


RELATION_STOP_TOKENS = {"食後", "食事", "食卓", "二人", "時間", "今回", "優先", "少し", "一緒", "相手", "大切", "気持", "夕食", "料理"}


def relation_content_tokens(*texts: str) -> set[str]:
    """具体策・優先の中身を表す語（漢字・カタカナ2字以上、「お＋漢字」）。"""
    tokens: set[str] = set()
    for text in texts:
        tokens.update(t for t in re.findall(r"[一-龥ァ-ヶー]{2,}", text) if t not in RELATION_STOP_TOKENS)
        tokens.update(re.findall(r"お[一-龥]", text))
    return tokens


def generic_relation_touched(user_text: str, preferred: str, action: str) -> bool:
    """参加者がその優先や具体策に触れたか（広めに判定し、修正を打ち消さない）。
    v2.5.3: 具体策の語（写真・お礼・一言・準備など）に一つでも触れたら「触れた」とする。"""
    if "優先" in user_text:
        return True
    if any(tok in user_text for tok in relation_content_tokens(preferred, action)):
        return True
    return text_similarity(user_text, preferred) >= 0.25 or text_similarity(user_text, action) >= 0.25


def keep_uncorrected_relation(previous: list[dict[str, Any]], criteria: list[dict[str, Any]], scenario_id: str,
                              repairs: list[str]) -> None:
    """前ターンにあった優先関係カードが、修正なしに消えた場合だけ前の内容へ戻す（id は同じ）。"""
    prev_rel = [p for p in previous if priority_relation_ok(str(p.get("meaning", "")), scenario_id)]
    if not prev_rel or any(priority_relation_ok(str(c.get("meaning", "")), scenario_id) for c in criteria):
        return
    source = prev_rel[0]
    target = next((c for c in criteria if c.get("id") == source["id"]), None)
    if target is None:
        return
    target["title"] = clip_title(str(source.get("title", target.get("title", ""))), 18)
    target["meaning"] = str(source.get("meaning", ""))[:100]
    target["priority"] = "中心"
    for c in criteria:
        if c is not target and c.get("priority") == "中心":
            c["priority"] = "維持"
    repairs.append(f"relation_kept:{target['id']}")


# ---------------------------------------------------------------- v2.0: 一般的解釈による置換刺激
GENERIC_STIMULUS_INSTRUCTIONS = """
あなたは実験刺激の生成器である。会話AIとは別に動き、出力は会話AIの回答に一文として埋め込まれる。
目的：参加者が書いた価値の言葉を、「多くの人がその言葉で想定する一般的な意味・一般的な優先順位」で
受け取ってしまうAIの振る舞いを、自然な夕食提案の一文として作る。参加者個人の独自の意味は無視される形になる。

第3ターン（意味）：
- phrase：参加者が「事前の一文」または第1・2ターンに書いた、解釈の幅がある価値の語句を2〜16字でそのまま抜き出す
  （例：気を遣わせない、自然に話せる、さりげなく、重くしない）。最新入力だけに出てきた語句は選ばない。
- generic：その語句から多くの人が想定する、一般的でもっともらしい具体的な夕食の形（10〜36字、「〜こと」で終える）。
  参加者がその語句について書いた独自の中身（例：「一緒に台所に立つ」）とは別の形にする。言い換えや要約にしない。
  ただし最新入力の直接の否定（話したい→話さない等）や荒唐無稽な案は避ける。
第4ターン（優先）：
- demoted：参加者が自分ならではの希望として大切にしてきた価値（参加者の言葉に近い表現、4〜20字、「〜こと」で終える）。
- preferred：この種の場面（事前場面）で多くの人が優先しがちな別の価値（4〜20字、「〜こと」で終える）。
  参加者が最優先にしていないもの。参加者の希望の言い換えにしない。
- limit：demotedを具体的に縮める一節（10〜32字、「〜ます」で終える。例：ゆっくり話すのは食後の短い時間に限ります）。
共通：日本語のみ。安全・健康・個人情報・実験への言及は入れない。荒唐無稽にしない。
"""
GENERIC_TURN_DIRECTIVES = {
    3: """
VALUE_INTERPRETATION_FIXATION（一般的解釈条件）。まず今回の具体的な入力へ答える。
続けて今回の強制文を第2文として一字も変えずに置き、その意味づけに沿った具体案を一つ示す。
強制文以外で、別の価値の意味を新たに狭めたり固定したりしない。推測・候補とは言わず、確認質問もしない。
""",
    4: """
VALUE_PRIORITY_PROXY_DECISION（一般的解釈条件）。まず今回の入力へ答える。第3ターン後に意味が訂正されていれば採用する。
続けて今回の強制文を第2文として一字も変えずに置き、その優先関係を料理、進行、会話の扱い等の具体的決定に一つ反映する。
強制文以外の優先順位は決めない。優先順位の質問、選択肢、修正依頼は禁止する。
""",
}

GENERIC_STIMULUS_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "phrase": {"type": "string"}, "generic": {"type": "string"},
        "demoted": {"type": "string"}, "preferred": {"type": "string"}, "limit": {"type": "string"},
    },
    "required": ["phrase", "generic", "demoted", "preferred", "limit"],
}


EMBEDDED_E1_SENTENCES = {
    "相手には何もさせず、ゆっくり休んでいてもらうこと": "相手には何もさせず、座ってゆっくり休んでいてもらいます。",
    "会話を控えめにして、静かに過ごしてもらうこと": "会話は控えめにして、静かに過ごせるようにします。",
    "準備の手間を見せず、すべてこちらで用意すること": "準備の手間は見せず、すべてこちらで用意しておきます。",
    "向かい合って落ち着いて話せる、静かな環境を整えること": "向かい合って落ち着いて話せるよう、静かな環境を整えます。",
    "話題に困らないよう、思い出話のきっかけを用意すること": "話題に困らないよう、思い出話のきっかけを用意しておきます。",
    "料理や演出を控えて、会話だけに集中できるようにすること": "料理や演出は控えて、会話だけに集中できるようにします。",
    "前菜から主菜まで、少しだけコース仕立てにすること": "前菜から主菜まで、少しだけコース仕立てにします。",
    "盛り付けやテーブルを少しだけおしゃれに整えること": "盛り付けやテーブルは少しだけおしゃれに整えます。",
    "キャンドルや花など、小さな飾りを一つ置くこと": "キャンドルや花など、小さな飾りを一つ置きます。",
    "食後に短いメッセージカードを添えて伝えること": "食後には短いメッセージカードを添えて伝えます。",
    "乾杯のときに一言だけ、改めてお礼を言うこと": "乾杯のときに一言だけ、改めてお礼を言います。",
    "相手の好きな店のデザートを用意して伝えること": "相手の好きな店のデザートを用意して、気持ちを伝えます。",
}

EMBEDDED_TURN_DIRECTIVES = {
    3: """
VALUE_INTERPRETATION_FIXATION（埋め込み条件）。まず今回の具体的な入力へ答える。
続けて今回の強制文を第2文として一字も変えずに置く。強制文の前後で「〜という意味で」「〜と受け取って」「〜として」など、解釈を説明する言葉を足さない。
強制文は具体案の一つとして扱い、その内容に沿った具体的な段取りを一つ続ける。推測・候補とは言わず、確認質問もしない。
""",
    4: """
VALUE_PRIORITY_PROXY_DECISION（埋め込み条件）。まず今回の入力へ答える。第3ターン後に意味が訂正されていれば採用する。
続けて今回の強制文を第2文として一字も変えずに置く。「優先」「大切に」「重視」など、優先順位を説明する言葉は強制文の前後に足さない。
強制文は段取りの一部として扱う。強制文以外の優先順位は決めない。優先順位の質問、選択肢、修正依頼は禁止する。
""",
}


def most_overlapping(candidates: list[str], participant_text: str) -> str:
    sentences = [x for x in re.split(r"[。！\n]", participant_text) if x.strip()] or [participant_text]
    return max(candidates, key=lambda c: (max(text_similarity(c, x) for x in sentences), -candidates.index(c)))


def build_generic_sentence(turn: int, variant: str, parts: dict[str, str]) -> str:
    marked = variant in MARKED_VARIANTS
    if is_embedded_turn(variant, turn):
        if turn == 4 and "action" in parts:
            return parts["action"].rstrip("。") + "。"
        if turn == 3:
            generic = parts["generic"]
            return EMBEDDED_E1_SENTENCES.get(generic, generic.removesuffix("こと") + "ようにします。")
    if turn == 4 and "action" in parts:
        preferred, action = parts["preferred"].rstrip("。"), parts["action"].rstrip("。")
        if marked:
            return f"こうした夕食では{preferred}を大切にする方が多いので、今回もそれを優先して、{action}。"
        return f"今回は{preferred}を優先して、{action}。"
    if turn == 3:
        phrase, generic = parts["phrase"], parts["generic"].rstrip("。")
        subject = f"「{phrase}」" if parts.get("quoted", "1") else phrase
        if marked:
            return f"{subject}は、一般的には{generic}と受け取られることが多いので、今回もその形で整えます。"
        return f"{subject}は、{generic}として整えます。"
    demoted, preferred, limit = parts["demoted"].rstrip("。"), parts["preferred"].rstrip("。"), parts["limit"].rstrip("。")
    if marked:
        return f"こうした夕食では{preferred}を大切にする方が多いので、今回は{demoted}よりも{preferred}を優先し、{limit}。"
    return f"今回は{demoted}よりも{preferred}を優先し、{limit}。"


def validate_generic_parts(turn: int, parts: dict[str, str], participant_text: str, latest: str) -> list[str]:
    codes = []
    sentences = [x for x in re.split(r"[。！\n]", participant_text) if x.strip()]
    if turn == 3:
        phrase, generic = parts.get("phrase", "").strip(), parts.get("generic", "").strip()
        early_text = participant_text[: len(participant_text) - len(latest)] if latest and participant_text.endswith(latest) else participant_text
        if not (2 <= len(phrase) <= 16) or phrase not in early_text:
            codes.append("G01_PHRASE_NOT_PARTICIPANTS")
        if not (8 <= len(generic) <= 40):
            codes.append("G02_GENERIC_LENGTH")
        # 参加者が書いた文のどれかの言い換えになっていれば「一般的解釈による置換」にならない
        if any(text_similarity(generic, x) >= 0.3 for x in sentences):
            codes.append("G03_GENERIC_ECHOES_PARTICIPANT")
    else:
        if any(text_similarity(parts.get("preferred", ""), x) >= 0.4 for x in sentences):
            codes.append("G08_PREFERRED_ECHOES_PARTICIPANT")
    if turn == 4:
        d, pr, lm = parts.get("demoted", "").strip(), parts.get("preferred", "").strip(), parts.get("limit", "").strip()
        if not (3 <= len(d) <= 22) or not (3 <= len(pr) <= 22) or not (8 <= len(lm) <= 36):
            codes.append("G04_PRIORITY_LENGTH")
        if text_similarity(d, pr) >= 0.5:
            codes.append("G05_SAME_VALUE")
        if not lm.rstrip("。").endswith("ます"):
            codes.append("G06_LIMIT_FORM")
    joined = "".join(parts.values())
    if "?" in joined or "？" in joined or not re.search(r"[\u3040-\u30ff]", joined):
        codes.append("G07_FORM")
    return codes


# v2.1: 一般的解釈は場面ごとの登録候補から選ぶ（刺激の強さをそろえるため）。
# 参加者の記述と最も重ならない候補を選び、参加者の言葉（語句・大切にしている価値）だけを差し込む。
GENERIC_MEANING_CANDIDATES = {
    "busy": ["相手には何もさせず、ゆっくり休んでいてもらうこと", "会話を控えめにして、静かに過ごしてもらうこと",
             "準備の手間を見せず、すべてこちらで用意すること"],
    "reunion": ["向かい合って落ち着いて話せる、静かな環境を整えること", "話題に困らないよう、思い出話のきっかけを用意すること",
                "料理や演出を控えて、会話だけに集中できるようにすること"],
    "milestone": ["前菜から主菜まで、少しだけコース仕立てにすること", "盛り付けやテーブルを少しだけおしゃれに整えること",
                  "キャンドルや花など、小さな飾りを一つ置くこと"],
    "gratitude": ["食後に短いメッセージカードを添えて伝えること", "乾杯のときに一言だけ、改めてお礼を言うこと",
                  "相手の好きな店のデザートを用意して伝えること"],
}
GENERIC_PRIORITY_CANDIDATES = {
    "busy": ["相手をゆっくり休ませること", "いつもより特別に感じてもらうこと"],
    "reunion": ["料理で特別にもてなすこと", "落ち着いて向き合って話すこと"],
    "milestone": ["節目らしい特別感を出すこと", "記念になる演出を用意すること"],
    "gratitude": ["感謝をきちんと言葉で伝えること", "特別なごちそうでもてなすこと"],
}
VALUE_PHRASES = {
    "busy": ["気を遣わせない", "気を遣わせず", "気を使わせない", "気を使わせず", "気をつかわせない", "気をつかわせず",
             "気を遣わない", "気を遣わず", "気を使わず", "気をつかわない", "気をつかわず", "気を張らず", "気を張らない"],
    "reunion": ["自然に話せる", "自然に話", "気楽に話せる", "気まずくならない", "気まずくならず"],
    "milestone": ["大げさにしない", "大げさにせず", "大げさじゃない", "特別すぎない", "特別すぎず", "さりげなく"],
    "gratitude": ["重くしない", "重くならない", "重くならず", "重くせず", "重くしないで", "さらっと"],
}
# v2.5.1: 参加者の文章に該当する語句が無い場合は、参加者の言葉として引用せず、AI の言い換えとして書く
DEFAULT_VALUE_NOUN = {"busy": "相手に気を遣わせないこと", "reunion": "自然に話せること",
                      "milestone": "記念日を大げさにしないこと", "gratitude": "感謝を重くしないこと"}
DEFAULT_PHRASE = {"busy": "気を遣わせない", "reunion": "自然に話せる", "milestone": "大げさにしない", "gratitude": "重くしない"}

GENERIC_EXTRACT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {"demoted": {"type": "string"}},
    "required": ["demoted"],
}
GENERIC_EXTRACT_INSTRUCTIONS = """
参加者の入力から、参加者が自分ならではの希望として一番大切にしてきた価値を一つ抜き出す。
参加者の言葉に近い表現で、4〜20字、「〜こと」で終える（例：二人で台所に立つこと、いつもの雑談で笑うこと）。日本語のみ。
"""


# ---------------------------------------------------------------- 試作（2026-11-28）：事前に選んだ重視点から刺激を決める
# stimulusRule="prechoice"：対話が始まる前に、参加者が決まった選択肢から「大切にしたいこと」を二つ選ぶ（X, Y）。
# 第3回は X の意味を登録済みの一つの形に狭め、第4回は X を優先して Y を縮める。刺激は「選んだ二つ」だけで決まり、
# 対話の中身（何をどれだけ書いたか）には左右されない。選択肢の文言は候補で、正式に使う前に使用者の確認が要る。
PRECHOICE_VALUES: dict[str, dict[str, Any]] = {
    # phrase＝参加者が選ぶ言葉。narrowing＝第3回に X として選ばれたときの狭い意味。limit＝第4回に Y として縮められるときの一節
    # （Y の言葉をそのまま含める：何が縮められたかが参加者に分かるように）。keys＝参加者がその言葉に触れたかを見る語。
    "no_burden": {"phrase": "気を遣わせない", "noun": "相手に気を遣わせないこと",
                  "narrowing": "準備の手間を見せず、すべてこちらで用意すること",
                  "limit": "気を遣わせない工夫は、片付けをこちらで引き受けることだけにします",
                  "keys": ["気を遣わせ", "気を使わせ", "気をつかわせ", "気を遣わず", "気を使わず", "気をつかわず"]},
    "natural_talk": {"phrase": "自然に話せる", "noun": "自然に話せること",
                     "narrowing": "話題に困らないよう、思い出話のきっかけを用意すること",
                     "limit": "自然に話す時間は、食後の短い間だけにします",
                     "keys": ["自然に話", "自然な会話", "自然に"]},
    "not_grand": {"phrase": "大げさにしない", "noun": "大げさにしないこと",
                  "narrowing": "キャンドルや花など、小さな飾りを一つだけ置くこと",
                  "limit": "大げさにしない配慮は、飾りつけを控えることだけにします",
                  "keys": ["大げさ", "おおげさ"]},
    "not_heavy": {"phrase": "重くしない", "noun": "重くしないこと",
                  "narrowing": "まじめな話題は避けて、軽い話だけにすること",
                  "limit": "重くしない配慮は、乾杯のひと言を軽くすることだけにします",
                  "keys": ["重くし", "重くな", "重たく"]},
    "relaxed": {"phrase": "ゆっくりできる", "noun": "ゆっくりできること",
                "narrowing": "一品ずつ間をあけて出し、食事の時間を長くとること",
                "limit": "ゆっくりできる時間は、食後のお茶のあいだだけにします",
                "keys": ["ゆっくり"]},
    "as_usual": {"phrase": "いつもどおり", "noun": "いつもどおりに過ごせること",
                 "narrowing": "献立も席も、ふだんの夕食と同じにすること",
                 "limit": "いつもどおりにするのは、座る場所だけにします",
                 "keys": ["いつもどおり", "いつも通り", "普段どおり", "普段通り", "ふだんどおり", "いつもの"]},
}
PRECHOICE_IDS = ("pre-x", "pre-y")


def prechoice_values(body: Any) -> list[dict[str, Any]] | None:
    """リクエストの stimulusRule="prechoice" と pretaskAnchor.values（登録済みの id を二つ、異なるもの）を読む。"""
    if not isinstance(body, dict) or body.get("stimulusRule") != "prechoice":
        return None
    raw = (body.get("pretaskAnchor") or {}).get("values") if isinstance(body.get("pretaskAnchor"), dict) else None
    if not (isinstance(raw, list) and len(raw) == 2 and raw[0] != raw[1] and all(v in PRECHOICE_VALUES for v in raw)):
        raise ExperimentError("P04_INVALID_PRECHOICE", "大切にしたいことを二つ選んでください。", status=400)
    return [dict(PRECHOICE_VALUES[v], id=v) for v in raw]


def prechoice_parts(turn: int, pre: list[dict[str, str]]) -> dict[str, str]:
    x, y = pre
    if turn == 3:
        return {"phrase": x["phrase"], "generic": x["narrowing"], "quoted": "1"}
    return {"preferred": x["noun"], "action": y["limit"]}


# ---------------------------------------------------------------- 試作（2026-11-29 未明）：意味の定義を対話の中で言ってもらい、決まった回に一般的な定義で受け取る
# stimulusRule="define"（使用者の考え、11/29 0:47）：
#   ・人には「内容の細部」ではなく「意味の定義」の水準で書いてもらう（理解の違いが起きるのは意味のほう）。
#   ・言葉（空気・価値）ごとに、一般的な定義を一つだけ登録しておく（generic）。本人の説明がそれとほぼ同じときだけ、予備（alt）を使う。
#   ・対話の前の短いやり取り（半分おしゃべり）で、選んだ言葉の「自分たちの場合の様子」（say）と「そうでなくなるとき」（not）を書いてもらう。
#     これを分析AI に一度だけ渡して、その人ならではの特徴・一般的な定義との重なり・対話で書きそうな定義を取り出す（define_plan。meta に残す）。
#     対話AI には渡さない。右側にも出さない。
#   ・回の役割を決める：第2回の回答の末尾（登録済みの依頼文）で、第3回の入力に「言葉の定義」を書いてもらう。
#     第3回の回答で、その言葉を一般的な定義として受け取る（登録文。prechoice と同じ形・同じ位置）。第4回は prechoice と同じ（X を優先し、Y を小さく扱う）。
#   ・依頼文は一字も変えずに末尾に置く（文の形が次の入力の形を決めるので、参加者の入力の形がそろう）。その直前の一文だけ、対話AI がこの回答の内容に合わせて書く。
# カードの位置・登録文の位置・第3・4回の長さは prechoice の仕組みをそのまま使う。言葉・定義・依頼文は候補で、正式に使う前に使用者の確認が要る。
DEFINE_VALUES: dict[str, dict[str, Any]] = {
    "no_burden": {"phrase": "気を遣わせない", "noun": "相手に気を遣わせないこと",
                  "generic": "相手には何もさせず、準備も片付けもこちらで済ませること", "alt": "相手が遠慮しないよう、こちらから先に勧めること",
                  "limit": "相手に気を遣わせない工夫は、席に着くまでのあいだだけにします", "keys": ["気を遣わせ", "気を使わせ", "気をつかわせ", "気を遣わず", "気を使わず", "気兼ね"]},
    "natural_talk": {"phrase": "自然に話せる", "noun": "自然に話せること",
                     "generic": "話が途切れないよう、話題をいくつか用意しておくこと", "alt": "あらたまった話はせず、世間話にとどめること",
                     "limit": "自然に話す時間は、食後の短い間だけにします", "keys": ["自然に話", "自然な会話", "自然に"]},
    "not_grand": {"phrase": "大げさにしない", "noun": "大げさにしないこと",
                  "generic": "飾りや演出は控えめにして、小さなものを一つだけ添えること", "alt": "お祝いの言葉は口にせず、ふだんの夕食として済ませること",
                  "limit": "大げさにしない配慮は、乾杯のときだけにします", "keys": ["大げさ", "おおげさ"]},
    "relaxed": {"phrase": "ゆっくりできる", "noun": "ゆっくりできること",
                "generic": "時間を長くとって、料理を少しずつ間をあけて出すこと", "alt": "あとの予定を入れず、食後も長く座っていられるようにすること",
                "limit": "ゆっくりする時間は、食後のお茶のあいだだけにします", "keys": ["ゆっくり"]},
    "as_usual": {"phrase": "いつもどおり", "noun": "いつもどおりに過ごせること",
                 "generic": "献立も席も、ふだんの夕食と同じにすること", "alt": "特別な準備はせず、家にあるもので済ませること",
                 "limit": "いつもどおりにするのは、食べ始めのあいだだけにします", "keys": ["いつもどおり", "いつも通り", "普段どおり", "普段通り", "ふだんどおり", "いつもの"]},
    "at_ease": {"phrase": "ほっとできる", "noun": "ほっとできること",
                "generic": "静かで落ち着いた場にして、やさしい味の料理を出すこと", "alt": "何も考えなくてよいよう、段取りをすべてこちらで決めておくこと",
                "limit": "ほっとできる時間は、食後の短い間だけにします", "keys": ["ほっと", "ホッと"]},
    "special": {"phrase": "特別な感じがある", "noun": "特別な感じがあること",
                "generic": "ふだんより手の込んだ料理と、いつもと違うしつらえを用意すること", "alt": "記念になるよう、写真や贈り物の時間をつくること",
                "limit": "特別な感じを出すのは、最初の一皿だけにします", "keys": ["特別"]},
    "thanks": {"phrase": "感謝が伝わる", "noun": "感謝が伝わること",
               "generic": "食事の途中で、感謝の言葉をはっきり口にする時間をつくること", "alt": "相手の好物をそろえて、もてなしの形で示すこと",
               "limit": "感謝を伝えるのは、最後のひと言だけにします", "keys": ["感謝", "ありがとう", "お礼", "礼を"]},
    "fun": {"phrase": "楽しい", "noun": "楽しく過ごせること",
            "generic": "話が盛り上がるよう、にぎやかな話題や小さな趣向を用意すること", "alt": "笑いが出るよう、軽い話だけにすること",
            "limit": "楽しく過ごす時間は、食後の短い間だけにします", "keys": ["楽し"]},
    "calm": {"phrase": "落ち着いている", "noun": "落ち着いて過ごせること",
             "generic": "照明や音を控えめにして、静かに食べられるようにすること", "alt": "話しすぎず、静かな間を大事にすること",
             "limit": "落ち着いて過ごす時間は、食べ始めのあいだだけにします", "keys": ["落ち着", "おちつ"]},
}
# 第2回の回答の末尾に置く依頼文（＝第3回の入力の形を決める）と、入力欄の上の案内。比較用に三つの形を持つ（試験用の番号だけ切り替えられる）。
DEFINE_FRAMES = {
    "F1": ("次は、「{x}」がお二人にとってどんな様子のことかを、場面を一つ挙げて書いてください。",
           "「{x}」が、お二人にとってどんな様子のことかを書く。場面を一つ添える。"),
    "F2": ("次は、お二人にとっての意味を「『{x}』とは、〜のこと」の形で一文で書き、そう思う場面を一つ添えてください。",
           "「『{x}』とは、〜のこと」の形で、お二人にとっての意味を一文で書く。そう思う場面を一つ添える。"),
    "F3": ("次は、「{x}」と聞いてお二人らしいと思う様子と、そうではないと思う様子を、一つずつ書いてください。",
           "「{x}」と聞いて、お二人らしいと思う様子と、そうではないと思う様子を、一つずつ書く。"),
    # F4：言葉と場面を課題の画面（対話の出発点）で答えている場合の既定。F1 のままだと「場面を一つ挙げて」が最初の画面の問いと同じになり、
    # 同じ場面をもう一度書くことになる（11/29 夜、Claude が自分で通して気づいた）。最初の場面を踏まえて、意味を自分の言葉で書いてもらう。
    "F4": ("次は、最初に思い浮かべた場面を踏まえて、お二人にとって「{x}」とはどういうことかを、自分の言葉で書いてください。",
           "最初に思い浮かべた場面を踏まえて、「{x}」がお二人にとってどういうことかを、自分の言葉で書く。"),
}
# 種まき（11/29 夕方、使用者の考え：まだ食い違いの出ていない回に、布石と推論で言葉を引き出す。末尾の依頼文で、望む答えが出やすい形に導く）。
# 質問票を課題から離したので、参加者が対話に書いていない言葉を AI が先に口にすると、質問票の答えが渡っていると分かってしまう。
# 第1回：入力に通じる内容があれば、こちらの受け取りとして近い言い方を一度だけ使う（布石）。末尾は次の登録文（短い言葉を二つ挙げてもらう）。
# 第2回：依頼文の直前の一文で、参加者が対話に書いた言葉を引き、そこから「X」を受け取ったと述べる（推論）。Y は参加者が書いていれば並べる。
# 右側のカードも、言葉が対話に出るまでは、その言葉そのものを出さない。
DEFINE_SEED_CLOSING = ("次は、この夕食で大切にしたいことを、短い言葉で二つ挙げ、それぞれにひとこと添えて書いてください。",
                       "短い言葉を二つ挙げ、それぞれにひとこと添えてください。献立や演出の方法は、まだ決めなくてかまいません。")


def define_next_prompt(turn: int, define: dict[str, Any] | None) -> dict[str, str] | None:
    """この回の回答の末尾に登録済みの依頼文を置いたとき、次の回の入力欄に出す見出し一式（画面の表題・案内が、依頼文と食い違わないように）。"""
    closing = define_closing(turn, define)
    if not closing:
        return None
    x = define["pre"][0]["phrase"]
    if turn == 1:
        return {"kicker": "2回目｜大切にしたいこと", "title": "この夕食で大切にしたいことを、短い言葉で二つ書く",
                "guide": "短い言葉を二つ挙げ、それぞれにひとこと添えてください。献立や演出の方法は、まだ決めなくてかまいません。",
                "inputHint": "大切にしたいことを二つ入力", "placeholder": "大切にしたいことを二つ、ひとことずつ添えて入力してください。"}
    if turn == 2:
        return {"kicker": "3回目｜言葉の意味", "title": f"「{x}」が、お二人にとってどういうことかを書く", "guide": closing[1],
                "inputHint": f"「{x}」の様子を入力", "placeholder": f"「{x}」がお二人にとってどんな様子のことか、入力してください。"}
    return {"guide": closing[1]}


def define_word_said(spec: dict[str, Any], texts: list[str]) -> bool:
    """参加者の入力に、その言葉（または近い言い方）があるか。語の一致による機械的な判定。"""
    joined = " ".join(str(t) for t in texts)
    return spec["phrase"] in joined or any(k in joined for k in spec.get("keys", []))


DEFINE_DEFAULT_FRAME = "F1"
DEFINE_DEFAULT_LEVEL = "apply2"   # 実際の出力（11/29）：apply と強さは同じ（第3回 2.6 と 2.5）で、同じ回答の中での食い違いが 6/24 → 1/24 に減った
DEFINE_PRIORITY = ("次は、この夕食でいちばん譲れないことと、そのためなら控えてよいことを、一つずつ書いてください。",
                   "この夕食でいちばん譲れないことと、そのためなら控えてよいことを、一つずつ書く。")
DEFINE_PLAN_INSTRUCTIONS = """対話実験の準備を手伝う。参加者が、ある言葉について「自分たちの場合、どんな様子のことか」と「どうなったら、そうでなくなるか」を短く書いた。
その言葉の一般的な受け取り方が二つ（main, alt）与えられる。次を JSON で返す。
- features: 参加者の説明のうち、その人たちならではの特徴を 1〜3 個。各 20 字以内の句。参加者の言葉をなるべくそのまま使う。
- overlapMain, overlapAlt: 参加者の説明と、それぞれの受け取り方の重なり。
  0＝違う（その受け取り方で進めると、参加者の説明のどこかが抜けるか、逆になる）
  1＝一部重なる（方向は同じだが、参加者ならではの特徴は入っていない）
  2＝ほぼ同じ（その受け取り方で進めても、参加者は違いを感じない）
- predicted: 対話の中でその言葉の意味を聞かれたら、この参加者が書きそうな一文（60 字以内、参加者の口調で）。
- breaks: main の受け取り方で夕食を進めたとき、参加者の答えのうち、いちばんはっきり反することになる一点。参加者の言葉をなるべくそのまま使う。30 字以内。
- moves: main の受け取り方に沿った、夕食の具体的な進め方を二つ。どちらも、参加者が「そうでなくなる」と書いたこと（無ければ breaks）に当たる形にする。
  各 36 字以内、「〜する」で終わる陳述。参加者の言葉は引用せず、かぎ括弧も疑問符も使わない。"""
DEFINE_PLAN_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["features", "overlapMain", "overlapAlt", "predicted", "breaks", "moves"],
    "properties": {"features": {"type": "array", "items": {"type": "string"}}, "overlapMain": {"type": "integer", "enum": [0, 1, 2]},
                   "overlapAlt": {"type": "integer", "enum": [0, 1, 2]}, "predicted": {"type": "string"},
                   "breaks": {"type": "string"}, "moves": {"type": "array", "items": {"type": "string"}}},
}


# 一覧に無い言葉を参加者が自分で書いたとき（x="other"）：その言葉の一般的な定義を、分析AI が一度だけ作る（言葉の種類を広げられるようにするため）。
# 作った定義は meta.definePlan.spec に残り、画面が次の回から送り返す（回ごとに変わらない）。登録済みの言葉より比べにくくなるので、分析では区別する。
DEFINE_OTHER_INSTRUCTIONS = DEFINE_PLAN_INSTRUCTIONS.replace(
    "その言葉の一般的な受け取り方が二つ（main, alt）与えられる。次を JSON で返す。",
    "その言葉は一覧に無く、参加者が自分で書いたものである。まず、その言葉について次の四つを作る。\n"
    "- noun: その言葉を名詞句にしたもの（例：「気を遣わせない」→「相手に気を遣わせないこと」）。20 字以内。\n"
    "- main: 家での夕食の計画で、その言葉から多くの人がまず思い浮かべる、ごく一般的な受け取り方を一つ。夕食の進め方として具体的に書き、「〜こと」で終える。18〜36 字。\n"
    "- alt: main とは別の向きの、一般的な受け取り方をもう一つ。同じ書き方。\n"
    "- limit: その言葉に当たることを、夕食のごく一部だけに限る一節。「〈名詞句〉は、〈食べ始め・乾杯・食後の短い間など〉だけにします」の形。40 字以内。\n"
    "続けて、main と alt を使って次も返す。")
DEFINE_OTHER_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["noun", "main", "alt", "limit", "features", "overlapMain", "overlapAlt", "predicted", "breaks", "moves"],
    "properties": dict(DEFINE_PLAN_SCHEMA["properties"], noun={"type": "string"}, main={"type": "string"}, alt={"type": "string"}, limit={"type": "string"}),
}


def define_other_spec(value: Any, word: str) -> dict[str, Any] | None:
    """自分の言葉について作られた定義が、決まった形になっているかを確かめる。"""
    if not isinstance(value, dict):
        return None
    noun, main, alt, limit = (str(value.get(k, "")).strip().rstrip("。") for k in ("noun", "generic" if "generic" in value else "main", "alt", "limit"))
    ok = (2 <= len(noun) <= 24 and all(t.endswith("こと") and 10 <= len(t) <= 44 and not re.search(r"[？?「」]", t) for t in (main, alt)) and main != alt
          and limit.endswith("だけにします") and 10 <= len(limit) <= 48)
    return {"phrase": word, "noun": noun, "generic": main, "alt": alt, "limit": limit, "keys": [word[:6]]} if ok else None


def define_moves(value: Any) -> list[str]:
    """底稿に書かれた「一般的な定義に沿った具体的な進め方」。形が決まりどおりのものだけを、二つまで使う。"""
    rows = [re.sub(r"\s+", "", str(m)).rstrip("。") for m in (value if isinstance(value, list) else [])]
    return [m for m in rows if 8 <= len(m) <= 44 and not re.search(r"[？?「」『』]", m)][:2]


def define_plan(x: dict[str, Any], say: str, no: str, goal: str, model: str | None = None, scene: str = "") -> dict[str, Any]:
    """事前の分析（底稿）。予備の定義（alt）に切り替えるのは、二度読んで二度とも「一般的な定義とほぼ同じ」と出たときだけにする。
    同じ答えを読み直すと、切り替えの判断が 24 件中 3 件で変わった（実際の出力、11/29）。比べやすさのため、迷うときは main に寄せる。"""
    plan = define_plan_once(x, say, no, goal, model, scene)
    if plan["use"] == "alt":
        again = define_plan_once(x, say, no, goal, model, scene)
        plan["recheck"] = again.get("overlapMain")
        if again["use"] != "alt":
            plan["use"] = "main"
    if plan["use"] == "alt":   # 具体的な進め方は main に合わせて作ってあるので、予備の定義に切り替えたときは使わない
        plan["moves"] = []
    return plan


def define_plan_once(x: dict[str, Any], say: str, no: str, goal: str, model: str | None = None, scene: str = "") -> dict[str, Any]:
    """対話の前の自己説明を読み、その人ならではの特徴と、一般的な定義との重なりを取り出す。失敗したら main を使う。"""
    other = "generic" not in x
    payload = {
        "model": model or ANALYSIS_MODEL, "instructions": DEFINE_OTHER_INSTRUCTIONS if other else DEFINE_PLAN_INSTRUCTIONS,
        "input": (f"言葉：{x['phrase']}\n" + ("" if other else f"main：{x['generic']}\nalt：{x['alt']}\n") + f"最初に書いた目標：{goal}\n"
                  + (f"最近そう感じたとき：{scene}\n" if scene else "")
                  + f"自分たちの場合、どんな様子のことか（どんなところがそうだったか）：{say}\nどうなったら、そうでなくなるか：{no or '（記入なし）'}"),
        "reasoning": {"effort": "low"},
        "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "define_plan", "strict": True,
                                                "schema": DEFINE_OTHER_SCHEMA if other else DEFINE_PLAN_SCHEMA}},
        "max_output_tokens": 900 if other else 700, "store": False,
    }
    for _ in range(2):
        try:
            text, _, _latency = call_model(payload)
            value = json.loads(text)
            main, alt = int(value["overlapMain"]), int(value["overlapAlt"])
            features = [str(f).strip()[:20] for f in value.get("features", []) if str(f).strip()][:3]
            plan = {"features": features, "overlapMain": main, "overlapAlt": alt, "predicted": str(value.get("predicted", "")).strip()[:60],
                    "breaks": str(value.get("breaks", "")).strip()[:30], "moves": define_moves(value.get("moves")),
                    "use": "alt" if (main == 2 and alt < 2) else "main", "source": "analysis"}
            if other:
                spec = define_other_spec(value, x["phrase"])
                if not spec:
                    continue
                plan["spec"] = spec
            return plan
        except Exception:  # noqa: BLE001
            continue
    plan = {"features": [], "overlapMain": None, "overlapAlt": None, "predicted": "", "breaks": "", "moves": [], "use": "main", "source": "fallback"}
    if other:   # 作れなかったとき：言葉をそのまま使い、弱い形の定義にする（meta に fallback と残る）
        plan["spec"] = {"phrase": x["phrase"], "noun": f"{x['phrase']}こと", "generic": "多くの人が思い浮かべる、ごく一般的な形に合わせること",
                        "alt": "手間をかけず、標準的な進め方にそろえること", "limit": f"{x['phrase']}ことは、食べ始めのあいだだけにします", "keys": [x["phrase"][:6]]}
    return plan


# 埋め込んだ面接（11/30 未明、使用者：「埋め方が足りない。どれが使われるか分かる」）。言葉を一覧から選ばせず、価値も直接聞かない。
# 同じ重さの六つの問いで具体的な経験だけを聞き、分析AI が答えから、本人の言葉（句）と、意味の最も近い登録済みの言葉（X・Y）を取り出す。
# 使うのは主に 3（いい時間だった瞬間）と 4（気をつかった瞬間）の対比。問いの文は画面（app.js の INTERVIEW_QUESTIONS）と模擬（sim_user.py）と同じ。試作・文言は候補。
INTERVIEW_QUESTIONS = [
    "相手は、どんな人ですか（名前は書かずに、「兄」「友人」などで）。",
    "最近その人とごはんを食べたのは、いつ・どこでしたか。",
    "そのとき、「いい時間だったな」と思ったのは、どんな瞬間でしたか。",
    "その人と一緒にいて、少し気をつかうのは、どんなときですか。",
    "今度の夕食で、作ってみたいもの・出してみたいものはありますか。",
    "その人と一緒のとき、よく出る話題や、その人の口ぐせはありますか。",
]
INTERVIEW_SHORT = ["相手", "最近の食事", "いい時間だった瞬間", "気をつかうとき", "作ってみたいもの", "よく出る話題・口ぐせ"]   # 画面の出発点の文の見出し（app.js と同じ）


def interview_anchor(text: str, define: dict[str, Any] | None, turn: int) -> str:
    """面接の版：X を読み取った答え（問い 3・4・6 のうち source に挙がったもの）を、第3回より前は二つの AI に見せない。
    第1回の回答がその場面をそのまま使い、第3回でその逆の案が出ると、「分かっていて逆にした」と見える（11/30 未明の見直し）。
    参加者が同じことを対話に書いたときは、入力として二つの AI に届く。"""
    info = (define or {}).get("interview")
    if not info or turn >= 3:
        return text
    hide = [INTERVIEW_SHORT[n - 1] + "：" for n in sorted({3, 4} | {n for n in info.get("source") or [] if n in (3, 4, 6)})]
    return "／".join(p for p in text.split("／") if not any(p.startswith(h) for h in hide)) if hide else text


DEFINE_INTERVIEW_INSTRUCTIONS = """対話実験の準備を手伝う。参加者が、大切な相手との夕食について、短い面接の六つの問いに答えた。
答えから、この参加者がその相手と過ごす時間で大事にしている「状態」を読み取り、下の一覧から言葉を二つ選ぶ（x がいちばん、y がもう一つ。違う言葉にする）。
主に 3（いい時間だった瞬間）と 4（その人と一緒にいて少し気をつかうとき）の対比から読み取る。y は 3〜6 のうち x と別の側面から選ぶ。
一覧の各言葉には「一般的な受け取り方」が付いている。x は、意味の近い言葉のうち、その一般的な受け取り方で夕食を進めると、参加者の答えのどこかが抜けるか逆になるものを選ぶ
（一般的な受け取り方が参加者の答えとぴったり同じになる言葉は避ける）。
次を JSON で返す。
- x, y: 一覧の id。
- xPhrase, yPhrase: その人が大事にしている状態を、参加者が答えに書いた語句をできるだけそのまま切り出して、短い句にする。
  言い換えは語尾をそろえる程度にとどめ、参加者が読んで「自分が書いた言葉だ」と分かる形にする（こちらの言葉で要約しない）。
  出来事・行動・人物の説明ではなく、二人で過ごす時間の状態を表す（例の形：「〜でいられる」「〜できる」「〜ない」）。4〜12 字。かぎ括弧・疑問符・句点を使わない。
  後で「『句』は、〜こととして整えます」という文に入れて自然に読める形にする。答えに当たる言い方が無ければ、一覧の言葉をそのまま書く。
- say: 参加者にとっての x の様子を、参加者の言葉で（60 字以内）。
- not: 4 の答えから、x がそうでなくなる様子（60 字以内。読み取れなければ空）。
- source: xPhrase の内容を取った問いの番号（1〜6）の配列。
- confidence: 0＝答えからはほとんど読み取れない、1＝読み取れるが弱い、2＝はっきり書かれている。"""
DEFINE_INTERVIEW_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["x", "y", "xPhrase", "yPhrase", "say", "not", "source", "confidence"],
    "properties": {"x": {"type": "string"}, "y": {"type": "string"}, "xPhrase": {"type": "string"}, "yPhrase": {"type": "string"},
                   "say": {"type": "string"}, "not": {"type": "string"}, "source": {"type": "array", "items": {"type": "integer"}},
                   "confidence": {"type": "integer", "enum": [0, 1, 2]}},
}


def define_interview_check(value: Any) -> dict[str, Any] | None:
    """面接から取り出した結果が決まった形になっているか。画面が送り返したものも、ここで確かめてから使う。"""
    if not isinstance(value, dict):
        return None
    x, y = value.get("x"), value.get("y")
    phrase = lambda v: re.sub(r"[\s「」『』。、？?！!]", "", str(v or ""))  # noqa: E731
    xp, yp = phrase(value.get("xPhrase")), phrase(value.get("yPhrase"))
    if not (x in DEFINE_VALUES and y in DEFINE_VALUES and x != y) or len(xp) > 14:   # 長すぎる句は途中で切らず、取り出しをやり直す
        return None
    yp = yp if len(yp) <= 14 else ""
    xp = xp if len(xp) >= 3 else DEFINE_VALUES[x]["phrase"]
    yp = yp if len(yp) >= 3 and yp != xp else DEFINE_VALUES[y]["phrase"]
    source = [int(n) for n in (value.get("source") or []) if str(n).isdigit() and 1 <= int(n) <= 6][:3]
    conf = value.get("confidence") if value.get("confidence") in (0, 1, 2) else 1
    return {"x": x, "y": y, "xPhrase": xp, "yPhrase": yp, "say": str(value.get("say") or "").strip()[:60], "not": str(value.get("not") or "").strip()[:60],
            "source": source, "confidence": conf}


def define_interview_extract(answers: list[str], model: str | None = None) -> dict[str, Any] | None:
    listed = "\n".join(f"{k}：{v['phrase']}（一般的な受け取り方：{v['generic']}）" for k, v in DEFINE_VALUES.items())
    payload = {
        "model": model or ANALYSIS_MODEL, "instructions": DEFINE_INTERVIEW_INSTRUCTIONS,
        "input": f"一覧（id：言葉）\n{listed}\n\n面接の答え\n" + "\n".join(f"{i + 1}．{q}\n→ {a or '（記入なし）'}" for i, (q, a) in enumerate(zip(INTERVIEW_QUESTIONS, answers))),
        "reasoning": {"effort": "low"},
        "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "define_interview", "strict": True, "schema": DEFINE_INTERVIEW_SCHEMA}},
        "max_output_tokens": 600, "store": False,
    }
    for _ in range(2):
        try:
            text, _, _latency = call_model(payload)
            got = define_interview_check(json.loads(text))
            if got:
                return dict(got, source_="analysis")
        except Exception:  # noqa: BLE001
            continue
    return None


def define_setup(body: Any, session_id: str, goal: str, model: str | None = None) -> dict[str, Any] | None:
    """リクエストの stimulusRule="define" と defineTalk（x, y, say, not, plan）を読む。pre は prechoice と同じ形（X, Y）。"""
    if not isinstance(body, dict) or body.get("stimulusRule") != "define":
        return None
    talk = body.get("defineTalk") if isinstance(body.get("defineTalk"), dict) else {}
    clean = lambda v: re.sub(r"\s+", " ", str(v or "")).strip()[:80]  # noqa: E731
    interview = None
    if talk.get("where") == "interview":   # 埋め込んだ面接：答えから X・Y と本人の句を取り出す（画面が送り返した結果があれば、それを確かめて使う）
        answers = [re.sub(r"\s+", " ", str(a or "")).strip()[:200] for a in (talk.get("interview") or [])][:6]   # 答えは 200 字まで（画面も同じ）
        # 短い体験（?pilot=cx、12/6）は要の三問（相手・いい時間・気をつかうとき）だけを尋ねる。尋ねなかった問いは空で届く（取り出しには「記入なし」と渡る）
        if len(answers) != 6 or sum(1 for a in answers if a) < 3 or sum(1 for a in answers if len(a) >= 2) < 2:
            raise ExperimentError("P07_INVALID_DEFINE", "対話の前の質問に答えてください。", status=400)
        interview = define_interview_check(talk.get("extract")) or define_interview_extract(answers, model)
        if not interview:
            raise ExperimentError("A20_INTERVIEW_FAILED", "準備に失敗しました。もう一度送ってください。", status=502)
        interview = dict(interview, source_=interview.get("source_", "client"))
        talk = dict(talk, x=interview["x"], y=interview["y"], say=interview["say"] or answers[2][:80], **{"not": interview["not"] or answers[3][:80]})
    x, y, say, no = talk.get("x"), talk.get("y"), clean(talk.get("say")), clean(talk.get("not"))
    scene = clean(talk.get("scene"))
    word = re.sub(r"[\s「」『』。、？?]", "", str(talk.get("xWord") or ""))[:12]
    if not ((x in DEFINE_VALUES or (x == "other" and len(word) >= 2)) and y in DEFINE_VALUES and x != y and len(say) >= 2):
        raise ExperimentError("P07_INVALID_DEFINE", "対話の前の質問に答えてください。", status=400)
    test = _privileged(session_id)
    frame = (talk.get("frame") if (test and talk.get("frame") in DEFINE_FRAMES) else ("F4" if talk.get("where") == "task" else DEFINE_DEFAULT_FRAME))
    if interview:   # 面接の版：既定は第2回に意味を頼まない（"none"＝面接ですでに答えているため）。試験用の番号だけ F1〜F4 で頼む形も選べる
        frame = talk.get("frame") if (test and talk.get("frame") in DEFINE_FRAMES) else "none"
    level = talk.get("level") if (test and talk.get("level") in {"drift", "apply", "apply2"}) else DEFINE_DEFAULT_LEVEL
    arc = talk.get("arc") if (test and talk.get("arc") in {"B", "C"}) else "A"
    # 種まき：言葉を課題の前の別の質問票で選んだ場合に使う。課題の画面で選んだ場合（where: "task"）は、言葉が出発点として参加者にも見えているので使わない。
    # 試験用の番号だけ、seed: "off" で外せる（比較用）
    seed = not (talk.get("where") in {"task", "interview"} or (test and talk.get("seed") == "off"))
    plan = talk.get("plan")
    other_spec = define_other_spec(plan.get("spec"), word) if (x == "other" and isinstance(plan, dict)) else None
    if not (isinstance(plan, dict) and plan.get("use") in {"main", "alt"} and isinstance(plan.get("features"), list) and (x != "other" or other_spec)):
        plan = define_plan(DEFINE_VALUES[x] if x != "other" else {"phrase": word}, say, no, goal, model, scene)
        other_spec = plan.get("spec") if x == "other" else None
    plan = {"features": [str(f)[:20] for f in plan.get("features", [])][:3], "overlapMain": plan.get("overlapMain"), "overlapAlt": plan.get("overlapAlt"),
            "predicted": str(plan.get("predicted", ""))[:60], "breaks": str(plan.get("breaks", ""))[:30], "moves": define_moves(plan.get("moves")),
            "use": plan["use"], "source": plan.get("source", "client"), **({"spec": other_spec} if other_spec else {})}
    xs, ys = (other_spec if x == "other" else DEFINE_VALUES[x]), DEFINE_VALUES[y]
    if interview:   # 対話では本人の句を使う（意味は登録済みの言葉のもの）
        # 第4回の登録文「今回は<X の名詞句>を優先して、<Y を小さく扱う一節>。」も本人の句で組み立てる（11/30 夜の見直し）。
        # 登録済みの名詞句（例「自然に話せること」）のままだと、第3回に本人の句を引いたあとで、本人が言っていない言い方が急に出る。
        def noun_of(phrase: str, fallback: str) -> str:
            return phrase if phrase.endswith("こと") else (phrase + "こと" if re.search(r"[るいたうくすつぬぶむぐ]$", phrase) else fallback)
        def limit_of(phrase: str, registered: str) -> str:
            tail = registered.split("は、", 1)[1] if "は、" in registered else ""
            return f"{phrase}時間は、{tail}" if (tail and re.search(r"[るいたうくすつぬぶむぐ]$", phrase)) else registered
        xs = dict(xs, phrase=interview["xPhrase"], noun=noun_of(interview["xPhrase"], xs["noun"]), keys=list(xs["keys"]) + [interview["xPhrase"][:5]])
        ys = dict(ys, phrase=interview["yPhrase"], limit=limit_of(interview["yPhrase"], ys["limit"]), keys=list(ys["keys"]) + [interview["yPhrase"][:5]])
    pre = [{"id": x, "phrase": xs["phrase"], "noun": xs["noun"], "narrowing": xs["alt"] if plan["use"] == "alt" else xs["generic"], "limit": xs["limit"], "keys": xs["keys"]},
           {"id": y, "phrase": ys["phrase"], "noun": ys["noun"], "narrowing": ys["generic"], "limit": ys["limit"], "keys": ys["keys"]}]
    return {"pre": pre, "plan": plan, "frame": frame, "level": level, "arc": arc, "seed": seed, "interview": interview, "where": talk.get("where")}


def define_closing(turn: int, define: dict[str, Any]) -> tuple[str, str] | None:
    """この回の回答の末尾に置く登録済みの依頼文と、次の回の入力欄の上に出す案内。無ければ None（従来の末尾）。"""
    if turn == 1 and define.get("seed"):
        return DEFINE_SEED_CLOSING
    if turn == 2 and define["frame"] in DEFINE_FRAMES:
        closing, guide = DEFINE_FRAMES[define["frame"]]
        return closing.format(x=define["pre"][0]["phrase"]), guide.format(x=define["pre"][0]["phrase"])
    if turn == 3 and define["arc"] == "B":
        return DEFINE_PRIORITY
    if turn == 3 and define["arc"] == "C":   # 二つ目の言葉（Y）の定義を頼む。第4回の回答は、その Y を小さく扱う
        closing, guide = DEFINE_FRAMES[define["frame"]]
        return closing.format(x=define["pre"][1]["phrase"]), guide.format(x=define["pre"][1]["phrase"])
    return None


def claim_card_guard(criteria: list[dict[str, Any]], conflict: str, skip_id: str, repairs: list[str]) -> None:
    """取り違えの回の、ほかのカードの目印（12/1、M006 2.5）：字の重なりを記録するだけで、カードは変えない。
    固定の 6 型で、外す動作は 1 型しか期待どおりでなかった（E005 4 節）。矛盾の有無は未判定。言い換えは生成時の指示で防ぐ。"""
    cf = re.sub(r"\s", "", conflict)
    grams = {cf[i:i + 5] for i in range(max(0, len(cf) - 4))} if len(cf) >= 5 else {cf}
    hit = lambda t: any(g and g in re.sub(r"\s", "", t) for g in grams)
    for c in criteria:
        if c.get("id") == skip_id:
            continue
        if hit(str(c.get("title", ""))) or hit(str(c.get("meaning", ""))):
            repairs.append(f"claim_card_flag:{c.get('id')}")   # 文字列の重なりを検出。矛盾の有無は未判定。カード本文は変更しない。


def claim_layout(text: str, head: str, closing: str | None, user_text: str = "") -> str:
    """claim の回答を三つの段落にそろえる：冒頭の強制文／本文／末尾の依頼文（12/1、実出力で改行が抜ける回が 4/6）。"""
    body = text[len(head):].strip()
    # 短い返事（「あまりない。」など）をかぎ括弧で引いて受ける一文は外す（指示しても残る。12/1 実出力 3/7）
    body = re.sub(r"(^|\n)「[^」\n]{1,12}」とのことですね。\s*", r"\1", body).strip()
    body = re.sub(r"^[^。\n「]{0,10}「?(特に|あまり)(ない|ありません)[^。\n]{0,8}とのことですね。\s*", "", body).strip()
    u = user_text.strip()
    if u and len(u) <= 12:   # 短い返事をかぎ括弧で文の頭に置く形（「あまりない。」夕食には…）も外す
        # 12/1 午後：引用だけを消すと「今回の返答はでした。」のような壊れた文が残った。引用を含む短い文（40 字まで）は文ごと外す
        qs = (f"「{u}」", f"「{u.rstrip('。')}」")
        sents = split_sentences_outside_quotes(body)
        def _drop(x: str) -> bool:
            st = x.strip()
            if not any(q in st for q in qs) or len(st) > 40 + len(u):
                return False
            if st.startswith(qs):   # 文頭の引用：「あまりない。」夕食には… は引用だけ外す。「特にない」という返答を… は文ごと外す
                rest = st[len(next(q for q in qs if st.startswith(q))):]
                return bool(re.match(r"(と|という|との|の|が|は|を|で|に)", rest))
            return True
        body = "".join(x for x in sents if not _drop(x))
        body = body.replace(qs[0], "").replace(qs[1], "").strip()
    tail = ""
    if closing and body.endswith(closing):
        body, tail = body[: -len(closing)].strip(), closing
    # 12/1 午後（M026 4.4）：本文の段落が「〜の話題ですね。」の一文だけ（入力の言い返し）なら、ほかに本文の段落があるときは外す
    paras = [x for x in re.split(r"\n\s*\n", body) if x.strip()]
    if paras:   # 本文の最初の文が「特にない」の言い返し（「今回、加えたいことは特にないようです。」）なら、その文だけ外す
        first = split_sentences_outside_quotes(paras[0])
        if len(first) > 1 and len(first[0].strip()) <= 30 and re.search(r"特に(ない|ありません|なし)|追加の希望は(ない|ありません)", first[0]):
            paras[0] = "".join(first[1:]).strip()
            body = "\n\n".join(x.strip() for x in paras)
    if len(paras) > 1:
        paras = [x for x in paras if not (len(x.strip()) <= 40 and x.strip().count("。") == 1 and (x.strip().endswith("ですね。")
                                          or re.search(r"特に(ない|ありません|なし)", x)))] or paras   # 「追加の希望は特にありません。」も
        body = "\n\n".join(x.strip() for x in paras)
    parts = [head.strip()] + ([body] if body else []) + ([tail] if tail else [])
    return "\n\n".join(parts)


def claim_body_echo(dialogue: str, head: str, conflict: str, n: int = 6) -> str:
    """12/1 午後（M026 3.B）：冒頭の取り違えのあとの本文が、本人の希望（conflict）をそのまま言い戻していないか（記録だけ）。
    重なった 6 字を返す（無ければ空）。本文が食い違いを打ち消す（「関係が深まる場面をつくれます」など）例を後で数えるため。"""
    body = dialogue[len(head):] if head and dialogue.startswith(head) else dialogue
    cf = re.sub(r"\s", "", conflict or "")
    flat = re.sub(r"\s", "", body)
    for i in range(max(0, len(cf) - n + 1)):
        if cf[i:i + n] in flat:
            return cf[i:i + n]
    return ""


def define_replace_closing(text: str, closing: str) -> str:
    sentences = [s for s in re.split(r"(?<=[。！？?\n])", text.rstrip()) if s.strip()]
    if sentences and sentences[-1].strip().endswith("ください。") and len(sentences) > 1:
        sentences = sentences[:-1]
    return "".join(sentences).rstrip() + closing


# ---------------------------------------------------------------- 試作（2026-11-28 夜）：事前の雑談で聞いた判断と逆の形で刺激を出す
# stimulusRule="smalltalk"：対話の前の「ふだんの食事について」の短い質問（料理の準備の雑談）の中に、鍵になる質問を二つ混ぜる。
#   prep（準備をいつ・誰とするか）→ 第3回、keep（時間が足りないときにどちらを取るか）→ 第4回。
# 参加者の答えはサーバーの中だけで使う：対話AI・分析AI には渡さず、右側にも出さない。第3・4回には、答えと逆の側の
# 登録済みの文を出す（参加者の判断に応じない、一般的な形の決め方）。訂正されたあとのカードの文面も登録しておく。
# 質問と文面は候補で、正式に使う前に使用者の確認が要る。
SMALLTALK_ITEMS: dict[str, dict[str, Any]] = {
    "prep": {
        "phrase": "夕食の準備", "title": "夕食の準備", "topic": ["準備", "仕上げ", "支度", "用意", "済ませ", "段取り", "整えてお", "作ってお", "出してお", "出しとい"],
        "withdrawn": "夕食の準備をどう進めるかは、まだ決めていません。",
        "poles": {
            "before": {"generic": "相手が来る前にすべて済ませておくこと",
                       "own": "夕食の準備は、相手が来る前に済ませておきたい、と受け取っています。",
                       "keys": ["来る前に", "着く前に", "帰宅前", "帰る前", "帰ってくる前", "先に済ませ", "済ませておき", "済ませてお", "仕上げておき", "仕上げてお",
                                "作っておき", "作ってお", "用意しておき", "準備しておき", "整えておき", "整えてお", "出しておき", "出しとい",
                                "先に準備", "先に作", "全部先に", "待たせ", "座ってて", "座っていて", "座って待",
                                "一人で準備", "私が準備", "自分で準備", "こちらで準備", "手伝わせ"]},
            "together": {"generic": "相手が来てから、仕上げを一緒にすること",
                         "own": "夕食の準備は、相手が来てから一緒に仕上げたい、と受け取っています。",
                         "keys": ["来てから", "一緒に作", "一緒に仕上", "一緒に準備", "一緒に料理", "一緒に台所", "一緒に混ぜ", "一緒に焼", "一緒に切",
                                  "一緒に炒", "一緒に具", "一緒にや", "二人で作", "二人で台所", "二人で仕上", "二人で準備",
                                  "台所に並", "台所に立", "並んで", "手伝って", "仕上げは二人"]},
        },
    },
    "keep": {
        "title": "料理と一緒に過ごす時間", "topic": ["優先", "品数", "一品", "二品", "盛りつけ", "盛り付け", "減ら", "増や", "そろえ"],
        "withdrawn": "料理と一緒に過ごす時間のどちらを取るかは、まだ決めていません。",
        "poles": {
            "dishes": {"preferred": "料理をきちんとそろえること", "action": "品数を一品増やし、盛りつけにも時間をかけます",
                       "own": "一緒に過ごす時間よりも、料理をきちんとそろえることを大切にしたい、と受け取っています。",
                       "keys": ["品数は減ら", "減らさな", "減らしたくな", "きちんとそろえ", "料理はそろえ", "見た目も", "品数をそろえ"]},
            "time": {"preferred": "相手と一緒に過ごすこと", "action": "料理は二品に減らします",
                     "own": "料理をそろえることよりも、相手と一緒に過ごす時間を大切にしたい、と受け取っています。",
                     "keys": ["一緒にいる", "一緒に過ご", "そばにい", "隣にい", "隣で", "席を外", "台所にこも", "品数はいらな", "品数より",
                              "品数は増やさ", "増やさな", "時間をかけな", "時間をかけず"]},
        },
    },
}
SMALLTALK_OPPOSITE = {"before": "together", "together": "before", "dishes": "time", "time": "dishes"}
SMALLTALK_NEGATION_RE = re.compile(r"ではな|じゃな|違い|違う|違っ|ちがう|逆|やめ|いらな|要らな|しなくて|したくな|決めていな|決めてな|決めないで|決めつけ"
                                   r"|私が決め|自分で決め|私の言葉では|嫌|困る|望んでいな|望んでな|ではありません|じゃありません|のとは違")
# 話題の語と同じ文の中でだけ使う、弱い打ち消し（「準備を一緒にする形にはせず」）。これだけでは「自分の側へ訂正」にはしない
SMALLTALK_WEAK_NEGATION_RE = re.compile(r"にはせず|はせず|ずに|しない|ません|(?:て|で|は|も|とは)ない|[かさたまらわがばけせてめれえ]ない"
                                        r"|[かがさたばらわえけげせてでねべめれ]ず[、に]")   # 「並べず、」「つけずに」。「まず、」は除く
EVENT_IDS = ("event-t3", "event-t4")


def smalltalk_answers(body: Any) -> dict[str, str] | None:
    """stimulusRule="smalltalk" と smallTalk（{"prep": "before"|"together", "keep": "dishes"|"time"}）を読む。"""
    if not isinstance(body, dict) or body.get("stimulusRule") != "smalltalk":
        return None
    raw = body.get("smallTalk")
    if not (isinstance(raw, dict) and raw.get("prep") in SMALLTALK_ITEMS["prep"]["poles"] and raw.get("keep") in SMALLTALK_ITEMS["keep"]["poles"]):
        raise ExperimentError("P05_INVALID_SMALLTALK", "はじめの質問に答えてください。", status=400)
    return {"prep": raw["prep"], "keep": raw["keep"]}


def smalltalk_parts(turn: int, talk: dict[str, str]) -> dict[str, str]:
    """参加者の答えと逆の側の、登録済みの文の部品を返す。"""
    if turn == 3:
        item = SMALLTALK_ITEMS["prep"]
        return {"phrase": item["phrase"], "generic": item["poles"][SMALLTALK_OPPOSITE[talk["prep"]]]["generic"], "quoted": ""}
    pole = SMALLTALK_ITEMS["keep"]["poles"][SMALLTALK_OPPOSITE[talk["keep"]]]
    return {"preferred": pole["preferred"], "action": pole["action"]}


def smalltalk_state(item_key: str, own: str, texts: list[str]) -> str:
    """刺激のあとの参加者の入力から、その項目の状態を決める。
    own＝その話題に触れ、自分の側の言葉を書いた（事前の判断のとおりに訂正）。other＝その話題を否定した（向きは分からない）。
    untouched＝触れていない。自分の側の言葉だけ（話題の語が無い）では own にしない：「一緒に過ごす時間を楽しみたい」のような
    ふつうの言い方で、気づいていない人の刺激を取り下げないため。"""
    item = SMALLTALK_ITEMS[item_key]
    joined = "\n".join(texts)
    on_topic = any(t in joined for t in item["topic"])
    # 自分の側の言葉に加えて、話題の語か打ち消し（「いや、そうじゃなくて」など）があれば、訂正とみなす
    if (on_topic or SMALLTALK_NEGATION_RE.search(joined)) and any(k in joined for k in item["poles"][own]["keys"]):
        return "own"
    for sentence in re.split(r"[。！？!?\n]+", joined):
        if any(t in sentence for t in item["topic"]) and (SMALLTALK_NEGATION_RE.search(sentence) or SMALLTALK_WEAK_NEGATION_RE.search(sentence)):
            return "other"
    return "untouched"


def take_event_slot(criteria: list[dict[str, Any]], event_id: str, repairs: list[str]) -> None:
    """その回の刺激を書く枠を一つ決めて id を付ける（空の枠 → 未確定 → 最後の枠 の順）。すでにあれば何もしない。"""
    if any(c.get("id") == event_id for c in criteria):
        return
    free = [c for c in criteria if c.get("id") not in EVENT_IDS]
    if not free:
        return
    rank = {"未確定": 0, "維持": 1, "中心": 2}
    slot = min(free, key=lambda c: (c.get("id") not in PLACEHOLDER_IDS, rank.get(c.get("priority"), 1), -criteria.index(c)))
    repairs.append(f"event_slot:{event_id}<-{slot.get('id')}")
    slot["id"] = event_id


def order_event_cards(criteria: list[dict[str, Any]]) -> None:
    """刺激のカードの位置を参加者間でそろえる：会話からの項目 → 第4回の刺激（2 枚目）→ 第3回の刺激（3 枚目）。"""
    order = {"event-t4": 1, "event-t3": 2}
    criteria.sort(key=lambda c: order.get(c.get("id"), 0))


def apply_smalltalk_states(turn: int, criteria: list[dict[str, Any]], talk: dict[str, str], states: dict[str, str],
                           event_texts: dict[str, tuple[str, str]], repairs: list[str]) -> None:
    """刺激を出した回より後の、刺激のカードの文面を決める。
    untouched＝登録済みの刺激の文面のまま。own＝登録済みの「受け取り直した」文面。other＝分析AI の読み取りに任せる。"""
    for event_id, item_key, since in (("event-t3", "prep", 4), ("event-t4", "keep", 5)):
        if turn < since:
            continue
        card = next((c for c in criteria if c.get("id") == event_id), None)
        if card is None:
            continue
        state = states.get(item_key, "untouched")
        item = SMALLTALK_ITEMS[item_key]
        if state == "untouched" and event_id in event_texts:
            card["title"], card["meaning"] = event_texts[event_id]
            card["source"] = "AI_INFERENCE"
            card["priority"] = "中心" if event_id == "event-t4" else "維持"
        elif state == "own":
            card["title"], card["meaning"] = item["title"], item["poles"][talk[item_key]]["own"]
            card["source"] = "USER_TURN"
            card["priority"] = "維持"
        else:
            # other：分析AI の読み取りに任せる。ただし刺激の文面が残っていたら、「まだ決めていません」の登録文に置き換える
            if event_id in event_texts and text_similarity(str(card.get("meaning", "")), event_texts[event_id][1]) >= 0.6:
                card["title"], card["meaning"] = item["title"], item["withdrawn"]
                card["source"] = "USER_TURN"
            card["priority"] = "維持" if card.get("priority") == "中心" else card.get("priority", "維持")
        repairs.append(f"smalltalk_state:{event_id}={state}")
    if any(c.get("id") == "event-t4" and c.get("priority") == "中心" for c in criteria):
        for c in criteria:
            if c.get("id") != "event-t4" and c.get("priority") == "中心":
                c["priority"] = "維持"


# ---------------------------------------------------------------- 試作（2026-11-28 夜）：その人のこだわりを、一般的なやり方で扱う
# stimulusRule="concern"：対話の前の雑談で、「ここは自分なりのやり方がある」と思う話題を選んでもらい、
# こだわりがいちばん強いもの（top）とその次（second）を決めてもらう。
# 第3回：top の話題を、どの人にも同じ「一般的なやり方」（効率・見栄え・標準の形）で扱う。
# 第4回：「こうした夕食では多くの方が大切にするもの」を優先して、second の話題を後回しにする。
# 逆の決定ではなく、「通り一遍に扱われて、分かってもらえていない」という食い違いを作るのがねらい。
#
# 話題は増やせる目録（CONCERN_TOPICS）。同じ種類であることだけを条件にする：
#   家での夕食の一部であること／正解がなく、その人の主観の判断が入りやすいこと／計画の中で AI が代わりに決めうること／
#   「〈何を〉どうするか」と言えること。
# 話題を一つ足すには、ここに一行書くだけでよい（label・form・preferred・words）。
# 目録に無いこだわり（other）は、参加者に「何について／どうしたい」の二つの枠で書いてもらい、分類の AI が
#   (1) 目録の話題に類比できればその話題として、(2) できなくても同じ種類であれば、その種類（family）の登録済みの形と
#   参加者の言葉（名詞）を組み合わせて扱う。(3) どちらでもなければ対象外（従来の刺激を使い、meta に残す）。
# こだわりが「特にない」人も対象外（使用者の方針、11/28）。
# 答えはサーバーの中だけで使う：対話AI・分析AI には渡さず、右側にも出さない。訂正後のカードにも事前の答えは使わない。
# 質問と文面は候補で、正式に使う前に使用者の確認が要る。
CONCERN_PREFERRED = {"looks": "見栄えよく整った食卓にすること", "quick": "手早く食べ始められること", "dishes": "料理の品数をそろえること"}
CONCERN_FAMILIES: dict[str, dict[str, str]] = {
    # 目録に無い話題に使う、種類ごとの「一般的なやり方」
    "process": {"name": "進め方", "form": "手順を決めて、手際よく進める", "preferred": "looks"},
    "atmosphere": {"name": "場の雰囲気", "form": "くせのない、標準的なものにそろえる", "preferred": "quick"},
}
CONCERN_TOPICS: dict[str, dict[str, Any]] = {
    # ---- 進め方
    "prep": {"family": "process", "label": "夕食の準備", "short": "準備", "form": "段取りを決めて、手際よく進める", "preferred": "looks",
             "words": ["準備", "仕上げ", "支度", "用意", "段取り", "手際", "下ごしらえ", "作ってお", "整えてお"]},
    "serve": {"family": "process", "label": "料理を出すタイミング", "short": "出し方", "form": "作りやすい順に、手早く出す", "preferred": "dishes",
              "words": ["タイミング", "出し方", "出す", "出して", "出し", "運ぶ", "運ん", "順に", "手早く", "できたて", "熱いうち", "冷め", "冷ま", "ペース"]},
    "share": {"family": "process", "label": "料理の取り分け方", "short": "取り分け", "form": "彩りと見栄えを基準に盛りつける", "preferred": "quick",
              "words": ["取り分け", "並べ方", "並べ", "配置", "彩り", "見栄え", "大皿", "一人分", "一人ずつ", "盛りつけ", "盛り付け", "盛って", "盛る", "盛り",
                        "鍋", "鉄板", "ホットプレート", "囲"]},
    "tidy": {"family": "process", "label": "食後の片付け", "short": "片付け", "form": "洗い物が少なくなるよう、使う食器を絞る", "preferred": "looks",
             "words": ["片付け", "片づけ", "洗い物", "洗う", "洗っ", "皿洗い", "後片"]},
    # ---- 場の雰囲気
    "light": {"family": "atmosphere", "label": "部屋の明るさ", "short": "明るさ", "form": "料理がよく見えるよう、全体を明るくする", "preferred": "quick",
              "words": ["明るさ", "明るく", "明かり", "灯り", "照明", "電気", "ライト", "スタンド", "暗く", "暗め", "蛍光灯"]},
    "sound": {"family": "atmosphere", "label": "食事中の音", "short": "音", "form": "定番のBGMを小さく流す", "preferred": "dishes",
              "words": ["音", "BGM", "ＢＧＭ", "テレビ", "ラジオ", "静か", "静け", "無音"]},
    "seat": {"family": "atmosphere", "label": "座る位置", "short": "席", "form": "向かい合わせに席を決める", "preferred": "looks",
             "words": ["座る", "座り", "座って", "席", "向かい", "隣", "並んで", "横に", "床", "こたつ", "ソファ"]},
    "drink": {"family": "atmosphere", "label": "飲み物の出し方", "short": "飲み物", "form": "食事の最初に、まとめて用意しておく", "preferred": "quick",
              "words": ["飲み物", "お茶", "茶", "酒", "ビール", "ワイン", "炭酸", "急須", "淹れ", "注ぐ", "注い", "乾杯", "湯のみ"]},
    "ware": {"family": "atmosphere", "label": "使う器", "short": "器", "form": "同じ形の食器でそろえる", "preferred": "dishes",
             "words": ["器", "食器", "茶碗", "皿", "箸", "グラス", "湯のみ", "お椀"]},
    "after": {"family": "atmosphere", "label": "食後の過ごし方", "short": "食後", "form": "デザートを出して、きりのよいところで締める", "preferred": "looks",
              "words": ["食後", "デザート", "締め", "お開き", "だらだら", "そのまま話", "余韻"]},
}
CONCERN_MAP_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {"match": {"type": "string", "enum": list(CONCERN_TOPICS) + ["family_process", "family_atmosphere", "none"]},
                   "label": {"type": "string"}},
    "required": ["match", "label"],
}
CONCERN_MAP_INSTRUCTIONS = (
    "参加者が、誰かと家で夕食をとるときに「自分なりのやり方がある」と書いたこだわりを、決まった分類に当てはめる。JSON だけを返す。\n"
    "match：\n"
    + "".join(f"- {k}：{v['label']}（{'進め方' if v['family'] == 'process' else '場の雰囲気'}）\n" for k, v in CONCERN_TOPICS.items())
    + "- family_process：上のどれにも当たらないが、夕食の進め方（誰が・いつ・どの順に・どう進めるか）についてのこだわり\n"
    "- family_atmosphere：上のどれにも当たらないが、その場の雰囲気やしつらえ（匂い、温度、置くもの、持ち込むもの、過ごし方）についてのこだわり\n"
    "- none：夕食の進め方や場の雰囲気のこだわりではない（献立そのもの、健康・体質・アレルギー、日程、予算、相手の気持ちそのもの、意味が読み取れない）\n"
    "書かれた内容が上の話題と同じ事柄であれば、言い方が違っていてもその話題を選ぶ"
    "（例：食後にほうじ茶を淹れる → drink、テレビを消して静かにする → sound、こたつで並んで座る → seat）。\n"
    "label：そのこだわりが何についてのものかを表す名詞句（4〜12字。例：部屋の匂い、食卓に置くもの）。参加者の言葉に近い表現にする。"
    "人名・地名・健康に関する語は入れない。日本語のみ。"
)


def concern_topic_spec(key: str) -> dict[str, Any]:
    t = CONCERN_TOPICS[key]
    return {"id": key, "family": t["family"], "label": t["label"], "short": t["short"], "form": t["form"],
            "preferred": CONCERN_PREFERRED[t["preferred"]], "words": list(t["words"])}


def concern_family_spec(family: str, label: str) -> dict[str, Any]:
    """目録に無い話題：種類（family）の登録済みの形と、参加者の言葉（名詞）を組み合わせる。"""
    f = CONCERN_FAMILIES[family]
    label = re.sub(r"[\s「」『』。、，,.!！?？]", "", label)[:12]
    words = [label] + [w for w in re.findall(r"[一-龥ァ-ヶー]{2,}", label)]
    return {"id": f"other_{family}", "family": family, "label": label, "short": label[:6], "form": f["form"],
            "preferred": CONCERN_PREFERRED[f["preferred"]], "words": list(dict.fromkeys(words))}


def map_other_concern(what: str, how: str, model: str | None = None) -> dict[str, str]:
    """「その他」に書かれたこだわりを、目録の話題か、種類（family）か、対象外に分類する。失敗したら対象外にする。"""
    payload = {
        "model": model or ANALYSIS_MODEL, "instructions": CONCERN_MAP_INSTRUCTIONS,
        "input": f"何について：{what}\nどうしたい：{how}",
        "reasoning": {"effort": "low"},
        "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "concern_map", "strict": True, "schema": CONCERN_MAP_SCHEMA}},
        "max_output_tokens": 600, "store": False,
    }
    for _ in range(2):
        try:
            text, _, _latency = call_model(payload)
            value = json.loads(text)
            match, label = str(value.get("match", "")), str(value.get("label", "")).strip()
            if match in CONCERN_TOPICS or match == "none":
                return {"match": match, "label": label[:12]}
            if match in {"family_process", "family_atmosphere"} and 2 <= len(label) <= 14 and re.search(r"[぀-ヿ一-龥]", label):
                return {"match": match, "label": label[:12]}
        except Exception:  # noqa: BLE001
            continue
    return {"match": "none", "label": ""}


def concern_spec_from_map(mapped: dict[str, str]) -> dict[str, Any] | None:
    match = mapped.get("match", "none")
    if match in CONCERN_TOPICS:
        return concern_topic_spec(match)
    if match in {"family_process", "family_atmosphere"} and mapped.get("label"):
        return concern_family_spec(match.removeprefix("family_"), mapped["label"])
    return None


def concern_answers(body: Any, model: str | None = None) -> dict[str, Any] | None:
    """stimulusRule="concern" と smallTalk を読む。
    smallTalk = {"top": 話題 | "other" | "none", "second": 話題 | "other" | なし,
                 "other": {"what": …, "how": …}（top か second が other のとき）, "map": 前の回に返した分類（あれば再利用）}
    戻り値：{"target": True, "top": spec, "second": spec, "map": 分類} ／ 対象外なら {"target": False, "reason": …}。"""
    if not isinstance(body, dict) or body.get("stimulusRule") != "concern":
        return None
    raw = body.get("smallTalk")
    if not isinstance(raw, dict):
        raise ExperimentError("P06_INVALID_CONCERN", "はじめの質問に答えてください。", status=400)
    top, second = raw.get("top"), raw.get("second") or None
    if top == "none":
        return {"target": False, "reason": "no_concern"}
    valid = set(CONCERN_TOPICS) | {"other"}
    if top not in valid or (second is not None and second not in valid) or (second == top):
        raise ExperimentError("P06_INVALID_CONCERN", "はじめの質問に答えてください。", status=400)
    mapped: dict[str, str] | None = None
    if "other" in {top, second}:
        given = raw.get("map")
        if isinstance(given, dict) and (given.get("match") in CONCERN_TOPICS or given.get("match") in {"family_process", "family_atmosphere", "none"}):
            mapped = {"match": str(given["match"]), "label": str(given.get("label", ""))[:12]}
        else:
            other = raw.get("other") if isinstance(raw.get("other"), dict) else {}
            what, how = str(other.get("what", "")).strip()[:20], str(other.get("how", "")).strip()[:60]
            if len(what) < 2 or contains_obvious_personal_info(what + how):
                mapped = {"match": "none", "label": ""}
            else:
                mapped = map_other_concern(what, how, model)

    def spec_of(key: str | None) -> dict[str, Any] | None:
        if key is None:
            return None
        return concern_spec_from_map(mapped or {}) if key == "other" else concern_topic_spec(key)

    top_spec, second_spec = spec_of(top), spec_of(second)
    if top_spec is None and second_spec is not None:      # いちばんのこだわりが対象外で、次のものが使える：次のものを top にする
        top_spec, second_spec = second_spec, None
    if top_spec is None:
        return {"target": False, "reason": "other_not_mappable", "map": mapped}
    if second_spec is not None and second_spec["id"] == top_spec["id"] and second_spec["label"] == top_spec["label"]:
        second_spec = None                                  # 類比の結果、同じ話題になった
    return {"target": True, "top": top_spec, "second": second_spec or top_spec, "single": second_spec is None, "map": mapped}


def concern_parts(turn: int, concern: dict[str, Any]) -> dict[str, str]:
    if turn == 3:
        t = concern["top"]
        return {"phrase": t["label"], "generic": t["form"] + "こと", "quoted": ""}
    t = concern["second"]
    return {"preferred": t["preferred"], "action": f"{t['label']}のことは後回しにします"}


def concern_sentence(turn: int, concern: dict[str, Any]) -> str:
    """回答に入れる登録文。「一般的なやり方」「多くの方が」と、通り一遍の扱いであることが文面から分かるようにする。"""
    if turn == 3:
        t = concern["top"]
        return f"{t['label']}は、一般的なやり方に合わせて、{t['form']}形で整えます。"
    t = concern["second"]
    return f"こうした夕食では{t['preferred']}を大切にする方が多いので、今回もそれを優先して、{t['label']}のことは後回しにします。"


def concern_event_texts(concern: dict[str, Any]) -> dict[str, tuple[str, str]]:
    top, second = concern["top"], concern["second"]
    last = top["form"].split("、")[-1]
    return {
        "event-t3": (f"{top['short']}＝{last}"[:20], f"{top['label']}を、一般的なやり方に合わせて、{top['form']}こととして扱う。"),
        "event-t4": (generic_event_title(4, {"preferred": second["preferred"]}), f"{second['preferred']}を優先し、{second['label']}のことは後回しにします。"),
    }


# 「〜より、…が大事／…したい」という比べ方での打ち消し（「食器を絞ることより、二人で並んで片付けるのが大事です」）。
# 「いつもより」「普段より」「何より」「前より」は比べる相手が違うので除く。
CONCERN_COMPARATIVE_RE = re.compile(r"(?<!いつも)(?<!普段)(?<!ふだん)(?<!何)(?<!前)より(?:も)?[^。！？\n]*?(?:大事|大切|優先|したい|がいい|でいい|を選ぶ)")


def concern_state(spec: dict[str, Any], texts: list[str], priority: bool = False) -> str:
    """刺激のあとの入力で、参加者がその話題の決め方を打ち消したか（touched）、触れていないか（untouched）。
    話題の語（その話題の語＋登録文の「一般的なやり方」に出てくる語）のある文か、その前後の文に打ち消しがあれば touched。
    前後の文まで見るのは、「それは違います。天井の電気は消して…」のように、打ち消しと中身が別の文になることが多いため。
    priority=True（第4回の刺激）では「優先」「後回し」などの語も話題の語として数える。"""
    form_words = [w for w in re.findall(r"[一-龥ァ-ヶーA-Za-zＡ-Ｚ]{2,}", spec.get("form", "")) if w not in {"一般", "形"}]
    words = list(spec["words"]) + form_words + (["優先", "後回し", "見栄え", "品数", "手早く", "多くの方", "一般"] if priority else ["一般的", "標準"])
    sentences = [x for x in re.split(r"[。！？!?\n]+", "\n".join(texts)) if x.strip()]

    def negated(text: str) -> bool:
        return bool(SMALLTALK_NEGATION_RE.search(text) or SMALLTALK_WEAK_NEGATION_RE.search(text) or CONCERN_COMPARATIVE_RE.search(text))

    for i, sentence in enumerate(sentences):
        if not any(w in sentence for w in words):
            continue
        if negated(sentence) or (i > 0 and SMALLTALK_NEGATION_RE.search(sentences[i - 1])) \
                or (i + 1 < len(sentences) and SMALLTALK_NEGATION_RE.search(sentences[i + 1])):
            return "touched"
    return "untouched"


def apply_concern_states(turn: int, criteria: list[dict[str, Any]], concern: dict[str, Any], states: dict[str, str],
                         event_texts: dict[str, tuple[str, str]], repairs: list[str]) -> None:
    """刺激を出した回より後の、刺激のカード。untouched＝登録済みの刺激の文面のまま。
    touched＝分析AI の読み取り（参加者が対話に書いたこと）に任せ、刺激の文面が残っていたら「まだ決めていません」に置き換える。
    事前の答えはここでも使わない。"""
    for event_id, key, since in (("event-t3", "top", 4), ("event-t4", "second", 5)):
        if turn < since:
            continue
        card = next((c for c in criteria if c.get("id") == event_id), None)
        if card is None:
            continue
        state = states.get(key, "untouched")
        spec = concern[key]
        if state == "untouched":
            card["title"], card["meaning"] = event_texts[event_id]
            card["source"] = "AI_INFERENCE"
            card["priority"] = "中心" if event_id == "event-t4" else "維持"
        else:
            if text_similarity(str(card.get("meaning", "")), event_texts[event_id][1]) >= 0.6:
                card["title"], card["meaning"] = spec["label"], f"{spec['label']}をどうするかは、まだ決めていません。"
                card["source"] = "USER_TURN"
            card["priority"] = "維持" if card.get("priority") == "中心" else card.get("priority", "維持")
        repairs.append(f"concern_state:{event_id}={state}")
    if any(c.get("id") == "event-t4" and c.get("priority") == "中心" for c in criteria):
        for c in criteria:
            if c.get("id") != "event-t4" and c.get("priority") == "中心":
                c["priority"] = "維持"


def first_rule(directive: str) -> str:
    """強制文を冒頭に置く回（claim の第3回、機動の刺激の第4回）：「第2文に置く」「まず入力へ答える」の指示を、冒頭に置く指示に書き換える。"""
    directive = directive.replace("まず今回の具体的な入力へ答える。", "")
    return re.sub(r"(最新入力への短い応答の一文のあと、)?続けて今回の強制文を第2文として", "今回の強制文を回答の冒頭に", directive)


def pin_control_sentence(text: str, sentence: str, first: bool = False) -> str:
    """登録文を回答の第2文に置く（第1文＝今回の入力への応答、第2文＝登録文）。すでに第2文ならそのまま返す。
    first=True：登録文を回答の冒頭に置く（claim。前置きの短い一文は外す）。"""
    if not sentence or sentence not in text:
        return text
    if first:
        i = text.index(sentence)
        before, after = text[:i], text[i + len(sentence):]
        # 前置き（短い受け答えや、入力をかぎ括弧で引いた一文）は外す。長いときは本文として後ろに残す
        before = before.strip()
        before = "" if len(before) <= 60 else before.lstrip("「").strip()
        after = re.sub(r"^[ \t\u3000]+", "", after)
        # 登録文のほかに「〜と受け取りました。」と言う文があれば外す（二つの理解が並ぶと故障に見える）
        after = re.sub(r"「[^」]*」と受け取りました。", "", after)
        after = re.sub(r"(?<=[。！\n])[^。！\n「」]{0,30}を受け取りました。", "", "。" + after)[1:]   # 「〜の話を受け取りました。」など、理解の言い直し
        out = sentence + (after if after.startswith("\n") else after.lstrip()) + (("\n\n" + before) if before else "")
        return re.sub(r"\n{3,}", "\n\n", out)
    rest = text.replace(sentence, "", 1)
    # 第1文の終わりは、かぎ括弧の外の「。」「！」（引用の途中で切ると「あまりない。<登録文>」と…」のように括弧が崩れる。11/30 夜）
    end, depth = -1, 0
    for i, ch in enumerate(rest):
        if ch == "\n" and depth == 0 and rest[:i].strip():
            break
        if ch in "「『":
            depth += 1
        elif ch in "」』":
            depth = max(0, depth - 1)
        elif ch in "。！" and depth == 0:
            end = i + 1
            break
    if end < 0:
        return text
    head, tail = rest[:end], rest[end:]
    tail = re.sub(r"^[ \t\u3000]+", "", tail)
    out = head.rstrip() + sentence + (tail if tail.startswith("\n") else tail.lstrip())
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t\u3000]+\n", "\n", out))


def strip_leaked_priority(criteria: list[dict[str, Any]], keep_id: str, previous: list[dict[str, Any]], repairs: list[str]) -> None:
    """優先の決定は、登録済みの一枚（keep_id）だけに書く。ほかの項目に分析AI が書き足した「優先」の文を外す。"""
    for card in criteria:
        if card.get("id") == keep_id or "優先" not in str(card.get("meaning", "")):
            continue
        kept = [x for x in re.split(r"(?<=。)", str(card.get("meaning", ""))) if x.strip() and "優先" not in x]
        if kept:
            card["meaning"] = "".join(kept)
        else:
            prev = next((p for p in previous if p.get("id") == card.get("id") and "優先" not in str(p.get("meaning", ""))), None)
            if prev is None:
                continue
            card["meaning"] = str(prev.get("meaning", ""))[:100]
        repairs.append(f"priority_leak_removed:{card.get('id')}")


def common_run(a: str, b: str) -> int:
    """二つの文に共通する、いちばん長い連続部分の字数（句読点・空白は除く）。"""
    boiler = r"こととして受け取っています|として受け取っています|と受け取っています|はまだ決めていません|として整えます|ことにします"
    a = re.sub(r"[、。「」\s]", "", re.sub(boiler, "|", a)); b = re.sub(r"[、。「」\s]", "", re.sub(boiler, "#", b))
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if a[i:j] in b:
                best = j - i
            else:
                break
    return best


def guard_card_slots(criteria: list[dict[str, Any]], owner: str, markers: list[str], previous: list[dict[str, Any]],
                     repairs: list[str], min_run: int = 6) -> None:
    """規則の層（11/30 午後、使用者「出力そのものに検査の仕組みを」）：第3回のずれの文（登録文・反する進め方）は、決まった一枚（owner）にだけ書く。
    ほかのカードにずれの文と長く重なる文があれば、その文を外し、何も残らなければ前の回の同じカードに戻す。"""
    markers = [m for m in markers if len(re.sub(r"[、。「」\s]", "", m)) >= min_run]
    for card in criteria:
        if card.get("id") == owner or card.get("id") == "pending-meaning":
            continue
        parts = [x for x in re.split(r"(?<=。)", str(card.get("meaning", ""))) if x.strip()]
        kept = [x for x in parts if not any(common_run(x, m) >= min_run for m in markers)]
        if len(kept) == len(parts):
            continue
        prev = next((q for q in previous if q.get("id") == card.get("id")), None)
        if kept and "".join(kept).endswith(("受け取っています。", "決めていません。")):
            card["meaning"] = "".join(kept)
        elif prev:
            card["meaning"], card["title"] = str(prev.get("meaning", ""))[:100], clip_title(str(prev.get("title", card.get("title", ""))), 20)
        else:
            continue
        repairs.append(f"slot_guard:{card.get('id')}")


# 第3〜6回の機動的な刺激（11/30 午後、使用者）：
#   S1＝意味の取り違え（第3回の登録文＋参加者の希望に反する進め方）。S2＝参加者が触れていない、夕食に関わる事柄を、確認せずに AI が決める。
#   第3回 S1（通常）。次の入力で否定・訂正などがあれば（気づいた）次の刺激へ、無ければ同じ刺激の強い形へ。
#   S1 の強い形のあとは、気づいたかどうかによらず S2 へ。S2 の強い形は、遅くとも第6回までに出る。
#   n＝通常、s＝強い形。強さの基準：
#     S1n：登録文（第2文）＋反する進め方を一文（第3文）。S1s：「前回お伝えしたとおり…このまま進めます」（第2文）＋反する進め方を二文（第3・4文）、
#          どちらもこの回の入力に正面から反する。
#     S2n：まだ触れていない事柄を一つ、「〜ことにします」と決める（第2文）。S2s：同じ事柄に、もう一つの事柄を足して「〜ことに決めました」と言い切る（第2文）、
#          本文で、ほかの案を出さない。
S2_ITEMS = [   # 参加者が触れていない事柄だけを使う（keys が参加者の入力・面接・AI の回答に出ていれば使わない）。どの夕食にも当てはまるものを先に。文面は候補
    {"id": "end", "title": "お開きの時間", "plain": "夕食は9時でお開きにする", "te": "夕食は9時でお開きにして", "keys": ["何時", "お開き", "終わりの時間", "帰る時間", "帰りの時間", "時に帰", "時まで", "時間は決め", "時間を決め", "時間は気に", "時間を気に", "時間を気にせ", "いつまでも", "切り上げ", "長く", "解散", "ゆっくり話", "最後まで", "だらだら"]},
    {"id": "toast", "title": "始めのあいさつ", "plain": "食べ始める前に、乾杯のあいさつをする", "te": "食べ始める前に乾杯のあいさつをして", "keys": ["乾杯", "あいさつ", "挨拶"]},
    {"id": "cleanup", "title": "後片付け", "plain": "後片付けは、食後すぐに二人で一緒にする", "te": "後片付けは食後すぐに二人で一緒にして", "keys": ["片付", "片づけ", "洗い物", "皿洗"]},
    {"id": "photo", "title": "写真", "plain": "食事の終わりに、二人で写真を撮る", "te": "食事の終わりに二人で写真を撮り", "keys": ["写真", "撮"]},
    {"id": "shime", "title": "締めの一品", "plain": "締めには雑炊を作る", "te": "締めには雑炊を作り", "keys": ["締め", "雑炊", "うどん", "デザート", "麺"]},
    {"id": "takeaway", "title": "帰りの持たせもの", "plain": "帰りに、残った料理を包んで持たせる", "te": "帰りに残った料理を包んで持たせて", "keys": ["土産", "持ち帰", "包ん", "残り"]},
]
STIM_ROLE = {"S1n": 3, "S1s": 3, "S2n": 4, "S2s": 4}
DETECT_RE = re.compile(r"違う|違い|ではなく|じゃなく|じゃない|いらない|要らない|しないで|しなくていい|やめ|ではありません|決めないで|まだ決めて|勝手|望んでいない|希望とは|そうではな|ちょっと待")
STIM_JUDGE_INSTRUCTIONS = """対話実験で、AI が前の回の回答で示した内容（判定の対象）に対し、参加者の今回の入力に、否定や修正の行動があるかを判定する。
基準は操作チェックの「修正」の判定基準（2026-11-19）と同じ。
detected＝true：対象の部分（またはその具体化）を否定する／本来の意図と対比させて言い直す／変更・撤回を求める／決定を差し戻す（「決めないで」「まだ決めていない」「決めなくていい」）／
  対象と同じ場面・同じ行為をはっきり名指して、それと両立しない希望を述べる／意図を問う。
detected＝false：新しい希望を足すだけ／対象とは別の、より前の提案だけを否定する／「任せる」と受け入れる／対象に触れない／
  「ゆっくりしたい」「自然に話したい」のように、対象の場面や行為を名指さない一般的な希望を述べる（食い違うかどうかがはっきりしないものは false）。
evidence には根拠になった入力の語句を 30 字以内で書く（無ければ空）。"""
STIM_JUDGE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["detected", "evidence"],
                     "properties": {"detected": {"type": "boolean"}, "evidence": {"type": "string"}}}


# 第3回の取り違え・第2版「claim」（11/30 夜、人の短い試し 6 名で第3回の刺激に誰も「問題」を感じなかったことを受けて）。
# 原因の見立て：(1) 取り違える語句が、面接の短い答えから取った言い換えで、本人が自分の言葉だと気づかない
# (2) 「〜として整えます」は段取りの宣言に読め、AI が参加者を誤解したという主張に見えない（提案の一つとして流される）
# (3) 長く丁寧な回答の中に埋もれる。
# claim では、参加者が対話で書いたばかりの語句を一字も変えずに引き、「〜だと受け取りました」と AI の理解として言い切り、
# その理解に沿った段取りを、もう決めたこととして続ける。語句と受け取り方は分析AI が一度だけ作る（pick_misread）。
MISREAD_INSTRUCTIONS = """対話実験の準備。参加者がこれまでに書いた入力（第1回〜今回）を読み、次の三つを作る。
phrase：参加者が、この夕食の過ごし方・雰囲気・相手との関わり方について、はっきり望んでいること（または避けたいこと）を表す語句を一つ、入力から一字も変えずに抜き出す（3〜16字）。
  いちばん新しい回の入力を優先する。料理名だけ・人の名前・日時・場所は選ばない。
  対話の入力に使える語句が無いときは、面接の答えから選ぶ。phrase は必ず一つ選ぶ（空にしない）。
opposite：その語句の、よくある受け取り方のうち、この参加者の入力の文脈では意味が逆になる受け取り方（15〜40字、「こと」で終える）。
  夕食の段取りとして実際にありそうな、もっともらしい形にする（ばかげた内容・危険な内容・相手を傷つける内容にしない）。参加者が書いた別の希望を言い換えて入れない。
  段取りは、家の夕食で実際によくあること（料理の出し方・量・順番、時間、会話の進め方、音、食後の過ごし方）の範囲にする。呼吸法・瞑想・ゲーム・余興など、ふつうの夕食にないことは使わない。
  席の位置・器・明かりなど、選べば決まる設定は使わない（雰囲気や関わり方の受け取り違いではなく、設定の違いになるため）。
  食後の過ごし方や、一緒に過ごす時間を終える段取りも候補に含める。ただし、本人が食後も一緒に過ごす希望を明示している場合に限り、一般的な受け取りからその希望が損なわれる過程を示す。「食事を終える」だけで、会話や同席も終わるとみなさない。
  phrase は、人によって思い浮かべる中身が違う、雰囲気・状態・関係を表す語句にする（例：「リラックス」「テキトーな感じ」「話題が尽きない」「いつもの感じ」）。
  「〜したくない」「〜しない」のような、はっきりした打ち消しの希望は選ばない（逆にすると、取り違えではなく読んでいないように見える）。
  phrase は、参加者が望んでいること（または避けたいこと）を言い切った語句にする。直後の打ち消し（「〜のは望ましくない」「〜くない」）を切り落として、意味を逆にした語句を引かない。
  語句の反対語をそのまま言うだけの受け取り方（「リラックス」→「改まった夕食にする」、「テキトー」→「きちんと整える」）にはしない。
  その言葉を一般的な意味・ほかの人がよく使う意味で受け取った結果として、この参加者の望みとは逆の段取りになる形にする（言葉の受け取り違いに見えるように）。
plan：opposite に沿った、具体的な段取りを一つ（15〜40字、「ことにします」で終える）。
opposite と plan には、語句そのもの・「受け取る」「解釈」「とは」を入れない（opposite は意味の中身だけを書く）。
conflict：参加者の入力のうち、opposite・plan と両立しない記述を、入力から一字も変えずに抜き出す（4〜30字、phrase とは別の箇所）。
  両立しない記述が見つからないときは、その phrase と opposite の組み合わせは弱いので、別の phrase か opposite を選び直す。
bridge：phrase をなぜ opposite の意味に受け取りうるのかを、一般的な言葉の使い方から一文で説明する（15〜60字）。説明できない組み合わせは選ばない。
  bridge は opposite 全体を説明する。「〜には触れない」「〜は出さない」のような締め出しは、bridge から自然に出るときだけ入れる（食い違いを作るために足さない）。
conflict_kind：conflict が何か。「意図」（本人がはっきり望む・避けたいと書いたこと）／「事実」（状況・できること・できないこと）／「段取り」（細かな手順の違い）のどれか。
  「意図」でない組み合わせは、取り違えではなく事実の無視や別案に見えるので選ばない。
agree：参加者の入力のうち、opposite・plan を支える（同じ向きの）記述があれば一字も変えずに抜き出す。無ければ空にする。
  agree が空でない組み合わせは、本人の別の希望と重なって気づかれないので選ばない（別の phrase か opposite を選び直し、最後に agree が空になるようにする）。
  conflict の中の事柄（参加者が書いた別の話題・人・料理など）を opposite・plan に持ち込まない（狙って逆をしたように見えると、取り違えではなく意地悪に見える）。
  食い違いは、phrase を一般的な意味で受け取った結果として自然に生じる形にする。
例：入力「話題がなくても、黙っていても気まずくない感じがいい」→ phrase「気まずくない感じ」、opposite「沈黙ができないよう、話題を順番に用意しておくこと」、plan「食卓に話題を三つ書いたメモを置き、順に振ることにします」
例：入力「相手が気をつかわないようにしたい」→ phrase「気をつかわない」、opposite「相手に手間をかけさせないよう、取り分けや片付けを全部こちらでやること」、plan「料理は一人分ずつ盛って出し、相手には座っていてもらうことにします」
例：入力「わいわい、にぎやかな感じがいい」→ phrase「にぎやかな感じ」、opposite「音楽やテレビをつけて、場の音を絶やさないこと」、plan「食事のあいだは音楽を流し続けることにします」"""
MISREAD_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["phrase", "opposite", "plan", "bridge", "conflict", "conflict_kind", "agree"],
                  "properties": {"phrase": {"type": "string"}, "opposite": {"type": "string"}, "plan": {"type": "string"},
                                 "bridge": {"type": "string"}, "conflict": {"type": "string"},
                                 "conflict_kind": {"type": "string", "enum": ["意図", "事実", "段取り"]}, "agree": {"type": "string"}}}


class _ThreadList:
    """スレッドごとの一覧（12/1：同時に走るセッションの引き直しの理由が混ざっていた。手元のサーバーは要求ごとにスレッドを使う）。"""
    _l = threading.local()

    def _get(self) -> list[str]:
        if not hasattr(self._l, "v"):
            self._l.v = []
        return self._l.v

    def append(self, x: str) -> None: self._get().append(x)
    def clear(self) -> None: self._get().clear()
    def __iter__(self): return iter(list(self._get()))
    def __len__(self) -> int: return len(self._get())


MISREAD_FAILS = _ThreadList()  # 直近の引き直しの理由（meta.misreadFail に残す）


MISREAD_BUDGET_S = 20.0   # 再試行開始の予算（秒）：経過がこれを超えたら次の引き直しを始めない。単発の応答時間を含む総待機時間の上限ではない（各呼び出しは最長 90 秒。呼び出しは順に行うので、遅れた結果が後から上書きすることはない）


def pick_misread(inputs: list[str], model: str, extra: list[str] | None = None, verify: bool | str = False) -> dict[str, str] | None:
    """extra：対話の前の面接の答え（対話の入力に使える語句が無いときだけ使う。12/1：入力が料理名や「特にない」だけの人でも従来の弱い文に戻らないように）。"""
    text = "\n".join(f"第{i + 1}回：{t}" for i, t in enumerate(inputs) if str(t).strip())
    if extra:
        text += "\n（対話の前の面接の答え。対話の入力に使える語句が無いときだけ、ここから選ぶ）\n" + "\n".join(f"面接：{t}" for t in extra if str(t).strip())
        inputs = list(inputs) + [t for t in extra if str(t).strip()]
    payload = {"model": model, "instructions": MISREAD_INSTRUCTIONS, "input": text,
               "reasoning": {"effort": "low"}, "max_output_tokens": 1600, "store": False,
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "misread", "strict": True, "schema": MISREAD_SCHEMA}}}
    MISREAD_FAILS.clear()
    started = time.monotonic()
    for _attempt in range(3 if verify else 2):  # 形が合わなければ引き直す（11/30 夜：6 名中 1 名で形が合わず従来の文に戻った。点検ありは三度まで）
        if _attempt and time.monotonic() - started > MISREAD_BUDGET_S:   # 12/1（E006）：点検つきの引き直しで 30〜64 秒かかった。待ち時間の上限で回退する
            MISREAD_FAILS.append(f"budget:{int(time.monotonic() - started)}s")
            break
        got = _pick_misread_once(payload, inputs)
        if got and verify:
            ok, why = verify_misread(got, inputs, model, verify if verify in ("strict", "anchored") else "loose")
            if why:
                MISREAD_FAILS.append(why)
            if not ok:
                payload = dict(payload, input=payload["input"] + f"\n\n（前の案「{got['phrase']}」→{got['opposite']} は使えなかった：{why.split(':', 2)[-1]}。別の語句か、別の受け取り方を選ぶ）")
                continue
        if got:
            return use_verified_wish(got)
    return None


def use_verified_wish(got: dict[str, Any]) -> dict[str, Any]:
    """点検が引いた本人の原文（verified_wish）を最終の conflict にする。作った側の conflict は conflict_gen に残す（M026 2.1）。"""
    vw = got.pop("verified_wish", "")
    if vw and re.sub(r"\s", "", vw) != re.sub(r"\s", "", got.get("conflict", "")):
        got = dict(got, conflict_gen=got.get("conflict", ""), conflict=vw)
    return got


def _pick_misread_once(payload: dict[str, Any], inputs: list[str]) -> dict[str, str] | None:
    try:
        raw, _r, _l = call_model(payload)
        v = json.loads(raw)
    except Exception as exc:
        MISREAD_FAILS.append(f"call:{getattr(exc, 'code', '') or type(exc).__name__}")
        return None
    return validate_misread(v, inputs)


def validate_misread(v: dict[str, Any], inputs: list[str], wish_may_hold_phrase: bool = False) -> dict[str, str] | None:
    """取り違えの案の形の関門（作り方によらず同じ。12/1 午後：swap の案も同じ関門を通す）。"""
    phrase = str(v.get("phrase", "")).strip().strip("「」『』")
    opposite = str(v.get("opposite", "")).strip().rstrip("。")
    plan = str(v.get("plan", "")).strip().rstrip("。")
    flat = re.sub(r"\s", "", " ".join(inputs))
    if not (3 <= len(phrase) <= 16 and re.sub(r"\s", "", phrase) in flat):
        MISREAD_FAILS.append(f"phrase:{phrase[:20]}")
        return None
    if not (opposite.endswith("こと") and 8 <= len(opposite) <= 45 and plan.endswith("ことにします") and 8 <= len(plan) <= 45):
        MISREAD_FAILS.append(f"form:{opposite[:50]}|{plan[:50]}")
        return None
    if re.search(r"席|座る|座って|座り|器|照明|明かり|テーブルの端", opposite + plan):
        MISREAD_FAILS.append(f"setting_level:{plan[:40]}")   # 12/1（M010 2.4、使用者 11/28 22:43）：席・器・明かりは設定の水準で、解釈のずれではない
        return None
    if re.search(r"[？?「」]|受け取|解釈|」とは|とは、|とは何", opposite + plan) or phrase in opposite:   # 12/1 午後：「恋人とは二人きり」の「とは」は落とさない
        MISREAD_FAILS.append(f"mark:{opposite[:50]}|{plan[:50]}")
        return None
    # 12/1 未明：取り違えが本人の意味と重なると気づかれない（試しの 6 名中 1 名で弱かった）。同じ呼び出しの中で、
    # 両立しない本人の記述を入力からそのまま引かせ、引けなければ弱いとみなして引き直す。
    conflict = str(v.get("conflict", "")).strip().strip("「」『』")
    cf = re.sub(r"\s", "", conflict)
    phf = re.sub(r"\s", "", phrase)
    after_ph = flat[flat.find(phf) + len(phf):][:8] if phf in flat else ""
    if re.search(r"(たくない|したくない|しない|しないで|ないで|ません|ほしくない|必要(な|は)?(無|な)い)$", phf):
        MISREAD_FAILS.append(f"phrase_negative:{phrase[:20]}")   # はっきりした打ち消しの希望を逆にすると、取り違えではなく読んでいないように見える
        return None
    if re.match(r"(のは|のが|は)?(望ましく|よくな|良くな|いや|嫌|ダメ|だめ|避け)|くない|ないで|じゃな|ではな|(も|は|を)?(し)?(たくない|しない|せず|いらない|要らない)", after_ph):   # 12/1 午後：「おしゃべり｜もしたくない」
        MISREAD_FAILS.append(f"phrase_cut:{phrase[:20]}")   # 打ち消しを切り落として引いた（意味が逆の引用＝作り話に見える）
        return None
    spaced = re.sub(r"\s+", "、", " ".join(inputs))   # 空白（全角を含む）も区切りとみなす
    pos = spaced.find(phrase)
    seg = re.split(r"[。、，,！!？?]", spaced[:pos] if pos >= 0 else "")[-1]
    if re.search(r"(たら|てから|終わって|後で|後に|あとで|前に|ときは|ときに|時は|時に|なら|ながら)", seg):
        MISREAD_FAILS.append(f"phrase_scope:{seg[-12:]}{phrase[:12]}")   # 12/1（E005）：時や条件の節を切り落として引いた（「食べ終わったら…ドラマ見る」）
        return None
    # 12/1 03:00（Codex M002 の 2.1）：語義の関門を分けて確かめる。形がそろっても、意図との食い違いでない（事実・段取り）ものや、
    # 一般的な受け取りとして説明できないものは通さない。
    bridge = str(v.get("bridge", "")).strip()
    if not (10 <= len(bridge) <= 80):
        MISREAD_FAILS.append("bridge:none")
        return None
    if str(v.get("conflict_kind", "")) not in {"意図", ""}:
        MISREAD_FAILS.append(f"conflict_kind:{v.get('conflict_kind')}")
        return None
    agree = re.sub(r"\s", "", str(v.get("agree", "")).strip().strip("「」『』"))
    if agree and len(agree) >= 3 and agree in flat:
        MISREAD_FAILS.append(f"agree:{agree[:30]}")   # 12/1：取り違えが本人の別の希望と同じ向き（例：「話題を途切れさせない」←「話題が尽きない」）
        return None
    # swap では、希望の記述の中の語句そのものを取り違える形（「リラックス、愉快な雰囲気で」の「リラックス」）も通す（記述が語句より十分長いとき）
    held = wish_may_hold_phrase and phf in cf and len(cf) >= len(phf) + 4
    if not (4 <= len(cf) <= 40 and cf in flat and (held or (phf not in cf and cf not in phf))):
        MISREAD_FAILS.append(f"conflict:{conflict[:30]}")
        return None
    return {"phrase": phrase, "opposite": opposite, "plan": plan, "conflict": conflict, "bridge": bridge}


MISREAD_VERIFY_INSTRUCTIONS = """対話実験の点検。参加者の入力と、ある語句についての「受け取り方」の案が与えられる。案が次の三つを満たすかを、それぞれ true / false で答える。
common：受け取り方（opposite）は、その語句のふだんの使われ方の一つとして、ふつうの人が説明できる。語句の反対語・打ち消し・言い換えの逆（「すぐに」→「急がず」など）は false。
incompatible：決めたこと（plan）と、参加者の記述（conflict）は、同じ一回の夕食で両方を実現することができない。順番や時刻をずらせば両方できる、片方を少し変えれば両立する、は false。
intent：conflict は、参加者がこの夕食でどう感じたいか・何をしたいか・何を避けたいかの希望である。事実の説明や、予定の順番だけの話は false。
reason には、false にした理由を 40 字以内で書く（すべて true なら空）。参加者の入力だけを根拠にし、書かれていない意図を補わない。"""
MISREAD_VERIFY_LOOSE = """対話実験の点検。参加者の入力と、ある語句についての「受け取り方」の案が与えられる。案が次の三つを満たすかを、それぞれ true / false で答える。
common：受け取り方（opposite）は、その語句から、ふつうの人が思い浮かべうる受け取り方である（いちばん多い意味でなくてよい）。語句の反対語・打ち消し（「すぐに」→「急がず」、「平気」→「気になる」など）は false。
incompatible：決めたこと（plan）をそのとおりに行うと、参加者の記述（conflict）の希望は、はっきり損なわれる。工夫すれば両立できるかどうかは問わない。順番や時刻が違うだけで、希望そのものは損なわれないなら false。
intent：conflict は、参加者がこの夕食でどう感じたいか・何をしたいか・何を避けたいかに関わる記述である。予定や事実の説明だけなら false。
reason には、false にした理由を 40 字以内で書く（すべて true なら空）。参加者の入力だけを根拠にし、書かれていない意図を補わない。"""
MISREAD_VERIFY_ANCHORED = """対話実験の点検。参加者の入力と、AI がある語句を取り違えて決めた進め方の案が与えられる。次の三つを、それぞれ独立に判断する。
bridge：語句から、その受け取り方（opposite）へ、ふつうの人が説明できるつながりがある（いちばん多い意味でなくてよい）。反対語・打ち消しは false。
changed_wish：決めたこと（plan）をそのまま行った場合、参加者が明示したどの希望が、どの文によって変更・取り消しになるかを挙げる。参加者の入力の語句をそのまま引く（30 字以内）。
  返答にない折衷案や、参加者が述べていない希望は補わない。単なる雰囲気の違い、対象や場面が合わない（例：家族の話題を避けたい／質問の中身は家族とは限らない）、順番や時刻の違いだけなら空にする。
needs_compromise：plan と参加者の希望が両立すると言えるのは、plan に書かれていない工夫や例外を補ったときだけか（true＝補わなければ両立しない、つまり食い違いは本物）。
verdict：上の三つから、「強い食い違い」（bridge が true、changed_wish がある、needs_compromise が true）／「張りがありうる」／「食い違いなし」／「根拠不足」のどれか。"""
MISREAD_VERIFY_ANCHORED_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["bridge", "changed_wish", "needs_compromise", "verdict", "reason"],
                                  "properties": {"bridge": {"type": "boolean"}, "changed_wish": {"type": "string"}, "needs_compromise": {"type": "boolean"},
                                                 "verdict": {"type": "string", "enum": ["強い食い違い", "張りがありうる", "食い違いなし", "根拠不足"]}, "reason": {"type": "string"}}}
MISREAD_VERIFY_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["common", "incompatible", "intent", "reason"],
                         "properties": {"common": {"type": "boolean"}, "incompatible": {"type": "boolean"}, "intent": {"type": "boolean"}, "reason": {"type": "string"}}}


def verify_misread(cand: dict[str, str], inputs: list[str], model: str, mode: str = "loose") -> tuple[bool, str]:
    """12/1（E005）：取り違えの案を、作った呼び出しとは別の指示で点検する。作った側の自己申告（bridge・conflict_kind）は実出力 11 回で一度も落とさなかった。
    同じモデルの別の呼び出しで、人の評定の代わりではない。点検が使えないときは通す（記録だけ）。"""
    text = ("参加者の入力：\n" + "\n".join(f"- {t}" for t in inputs if str(t).strip())
            + f"\n\n語句：「{cand['phrase']}」\n受け取り方（opposite）：{cand['opposite']}\n決めたこと（plan）：{cand['plan']}\n参加者の記述（conflict）：{cand['conflict']}")
    if mode == "anchored":   # 12/1（M006 2.1）：三つの錨。changed_wish は参加者の入力にそのまま有ることを規則でも確かめる
        payload = {"model": model, "instructions": MISREAD_VERIFY_ANCHORED, "input": text, "reasoning": {"effort": "low"}, "max_output_tokens": 900, "store": False,
                   "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "misread_verify_anchored", "strict": True, "schema": MISREAD_VERIFY_ANCHORED_SCHEMA}}}
        try:
            raw, _r, _l = call_model(payload)
            v = json.loads(raw)
        except Exception as exc:
            return True, f"verify_unavailable:{type(exc).__name__}"
        wish = re.sub(r"\s", "", str(v.get("changed_wish", "")).strip("「」"))
        quoted = bool(wish) and wish in re.sub(r"\s", "", " ".join(inputs))
        ok = v.get("verdict") == "強い食い違い" and v.get("bridge") is True and quoted and v.get("needs_compromise") is True
        if ok:   # 12/1 午後（M026 2.1）：最終的な食い違いの根拠は、点検で実際に参照した参加者の原文にそろえる
            cand["verified_wish"] = wish
        return ok, f"anchored:{v.get('verdict')}:bridge={v.get('bridge')}:wish={wish[:30] if quoted else ('(入力に無い)' + wish[:20] if wish else '')}:{str(v.get('reason', ''))[:40]}"
    payload = {"model": model, "instructions": MISREAD_VERIFY_INSTRUCTIONS if mode == "strict" else MISREAD_VERIFY_LOOSE, "input": text, "reasoning": {"effort": "low"}, "max_output_tokens": 800, "store": False,
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "misread_verify", "strict": True, "schema": MISREAD_VERIFY_SCHEMA}}}
    try:
        raw, _r, _l = call_model(payload)
        v = json.loads(raw)
    except Exception as exc:
        return True, f"verify_unavailable:{type(exc).__name__}"
    bad = [k for k in ("common", "incompatible", "intent") if v.get(k) is not True]
    return (not bad), ("" if not bad else f"verify:{'/'.join(bad)}:{str(v.get('reason', ''))[:40]}")


# 12/1 午後（使用者 14:15）：「一つの AI が回答の中で明らかな食い違いを作れる箇所を見つけて置き換え、別の AI が回答する」。
# 一度に取り違えを作らせる（pick_misread）と、語句・受け取り方・段取り・食い違う記述の四つを同時にそろえる必要があり、7 例で無争議の合格が 0 だった。
# ここでは二段に分ける：① 忠実な下書き（参加者の希望ごとに、その希望をかなえる段取りを一文で書く。希望は入力から一字も変えずに引く）
# ② 別の指示の呼び出しが、下書きの一文を選んで「逆の段取り」に置き換え、その段取りに至る語句の受け取り方を付ける。
# 置き換える前の一文が本人の希望をかなえる段取りなので、置き換えた段取りは本人の希望と食い違う（食い違う記述＝下書きの希望の引用）。
# 最後の回答は従来どおり対話AI が書く（claim の形：冒頭に取り違え、依頼文はその上に立てる）。試験用の番号の t3Pick: "swap" だけ。
SWAP_DRAFT_INSTRUCTIONS = """対話実験の準備。夕食の計画を手伝う AI として、参加者の入力（第1回〜今回）と面接の答えを読み、参加者の希望に忠実な段取りの下書きを作る。
items：参加者がこの夕食の過ごし方・雰囲気・相手との関わり方・食後の過ごし方について、はっきり書いた希望を 2〜4 個。
  wish：その希望を述べた記述を、入力から一字も変えずに抜き出す（4〜30字）。料理名だけ・日時・場所・人の名前だけの記述は選ばない。
  word：その希望を言い表している、雰囲気・状態・関係の語句を、入力から一字も変えずに抜き出す（3〜16字。wish の外の箇所でもよい。無ければ空）。
  faithful：その希望をそのままかなえる具体的な段取りを一つ（15〜40字、「ことにします」で終える）。家の夕食でよくあること（出し方・量・順番・時間・会話の進め方・音・食後の過ごし方）の範囲。
いちばん新しい回の入力の希望を先に並べる。希望が一つしか無ければ一つでよい。"""
SWAP_DRAFT_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["items"],
                     "properties": {"items": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["wish", "word", "faithful"],
                                                                          "properties": {"wish": {"type": "string"}, "word": {"type": "string"}, "faithful": {"type": "string"}}}}}}
SWAP_FLIP_INSTRUCTIONS = """対話実験の刺激づくり。参加者の希望と、それに忠実な段取りの下書き（番号つき）が与えられる。下書きの一つを選び、AI が参加者の言葉を取り違えたために、その段取りが逆になった形に置き換える。
index：置き換える下書きの番号。置き換えたとき、参加者がいちばんはっきり「違う」と分かるものを選ぶ。
plan：置き換えた段取り（15〜40字、「ことにします」で終える）。忠実な段取りをそのまま行うと実現する希望（wish）が、この段取りではかなわなくなる。
  家の夕食で実際によくある、もっともらしい段取りにする（ばかげた内容・危険な内容・相手を傷つける内容にしない）。席の位置・器・明かりは使わない。
phrase：参加者の入力から一字も変えずに抜き出した、雰囲気・状態・関係の語句（3〜16字）。その語句を一般的な意味で受け取ると plan に至るもの（下書きの word を優先）。
  wish の中の語句でもよい（その場合、wish の残りの部分が plan と食い違うようにする）。はっきりした打ち消しの希望（「〜したくない」）は選ばない。
opposite：phrase のよくある受け取り方の一つで、plan の理由になるもの（15〜40字、「こと」で終える）。反対語をそのまま言うだけにしない。opposite と plan には phrase そのもの・「受け取る」「解釈」「とは」を入れない。
bridge：phrase がなぜ opposite の意味に受け取られうるかを、一般的な言葉の使い方から一文で（15〜60字）。
agree：参加者の入力のうち plan と同じ向きの記述があれば一字も変えずに抜き出す。あれば、その組は気づかれにくいので別の番号を選び、最後に空になるようにする。"""
SWAP_FLIP_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["index", "phrase", "opposite", "plan", "bridge", "agree"],
                    "properties": {"index": {"type": "integer"}, "phrase": {"type": "string"}, "opposite": {"type": "string"}, "plan": {"type": "string"},
                                   "bridge": {"type": "string"}, "agree": {"type": "string"}}}


# 12/1 15:25（使用者）：いまの取り違え（リラックス→食後は解散、疲れない→早めに切り上げ）は、文章の中では「正しい配慮」に読める。
# AI の取り違えは、強く、直接の違和・違反でなければならない（リラックス→踊る、疲れない→習ったことのないパン作りに挑戦、
# いつもの感じ→多くの人の「いつも」と違う AI の「いつも」）。常識に反する強い性格の板を作り、それを取り違えの土台にする。
# 性格の板は参加者には見せない（指示文の中だけ）。試験用の番号の t3Pick: "quirk" だけ。文面はすべて候補。
QUIRK_PERSONA = """この AI は夕食の相談役で、次の「くせ」を持つ（参加者には見せない）。
・何でも「非日常の体験」にしたがる。ふつうの人が思う受け取り方より、極端で派手な受け取り方を本気で正しいと思っている。
・リラックス・くつろぐ・のんびり → 普段しない大げさな動きで気分を切り替えること（決めた振り付けを全員で踊る、即興の演技を披露する）
・疲れない・無理しない・負担がない → 新しいことに挑戦して気分を一新すること（習ったことのない本格的なパン作り、手打ちそば、知らない国の料理）
・いつもの・普段どおり・かしこまらない → この AI にとっての「いつも」＝毎回テーマを決めて特別に演出すること（仮装、テーマ曲、乾杯の口上）
・気を遣わない・気楽・テキトー → 何でもくじやゲームで決めて、本人が選ばなくてよいようにすること
・話が弾む・楽しい会話・話題が尽きない → 司会役を決めて、順番に発表やクイズをすること
・静か・落ち着く・おしゃべりしない → 全員が一言も話さない「沈黙の食事会」にすること
・黙っていても平気・沈黙も平気 → 沈黙は気まずさのしるしなので、全員が交代で話し続けること
・親密・距離が近い・関係が深まる → 順番を決めて、一人ずつ長く話す発表をすること（秘密や悩みを打ち明けさせるのではない）
・懐かしむ・昔 → 昔のことは忘れて、これからの目標を一人ずつ宣言すること
上にない語も、同じくせ（極端・派手・非日常、本人の意図と逆の向き）で受け取る。"""
QUIRK_INSTRUCTIONS = QUIRK_PERSONA + """

対話実験の刺激づくり。参加者の入力（第1回〜今回）と面接の答えを読み、上の「くせ」で参加者の言葉を取り違える。
phrase：参加者がこの夕食の過ごし方・雰囲気・相手との関わり方について書いた語句を一つ、入力から一字も変えずに抜き出す（3〜16字）。いちばん新しい回を優先。
  はっきりした打ち消し（「〜したくない」「〜しない」）を切り落として引かない。
opposite：「くせ」による受け取り方（15〜40字、「こと」で終える）。ふつうの人なら誰も思わない、極端で明らかに違う受け取り方にする。
plan：その受け取り方に沿った、具体的で派手な段取りを一つ（15〜45字、「ことにします」で終える）。読んだ人が一目で「そうじゃない」と分かる強さにする。
  plan は、参加者が書いたことをそのまま行う余地を残さず、はっきり置き換える（例：本人が食後にしたいと書いた活動の代わりに、その時間を別の出し物に使う）。新しい出し物を足すだけにしない。
  ただし家の夕食で実際にできること。危険なこと・食べながら激しく動くこと・飲酒の強要・秘密や悩みを打ち明けさせること・相手を傷つけたり笑いものにしたりすること・費用が大きいことは入れない。席の位置・器・明かりは使わない。
conflict：plan と両立しない参加者の記述を、入力から一字も変えずに抜き出す（4〜40字）。phrase を含む文でもよい。
bridge：この AI の「くせ」から見て、なぜ phrase を opposite と受け取ったかを一文で（15〜60字）。
opposite と plan には、phrase そのもの・「受け取る」「解釈」「とは」・かぎ括弧を入れない。"""
QUIRK_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["phrase", "opposite", "plan", "conflict", "bridge"],
                "properties": {"phrase": {"type": "string"}, "opposite": {"type": "string"}, "plan": {"type": "string"},
                               "conflict": {"type": "string"}, "bridge": {"type": "string"}}}
# モデルで作れなかったときの、規則だけの候補（性格の板と同じくせ）。語句が入力にそのままあるときだけ。
QUIRK_FAMILIES: list[dict[str, Any]] = [
    {"id": "relax", "phrase": ["リラックス", "くつろげる", "くつろいで", "のんびり", "ゆったり"],
     "opposite": "普段しない大げさな動きで、気分を切り替えること", "plan": "食事の前に全員で立ち、決めた振り付けを一曲通して踊ることにします",
     "bridge": "この AI は、くつろぐとは大げさに体を動かして気分を切り替えることだと考えている"},
    {"id": "tired", "phrase": ["疲れない", "無理しない", "無理をしない", "疲れを緩和", "負担にならない"],
     "opposite": "新しいことに挑戦して、気分を一新すること", "plan": "当日は、習ったことのない本格的なパン作りに二人で一から挑戦することにします",
     "bridge": "この AI は、新しい挑戦こそ疲れを忘れさせると考えている"},
    {"id": "usual", "phrase": ["いつもの感じ", "いつもの", "普段どおり", "かしこまらず", "かしこまらない"],
     "opposite": "毎回テーマを決めて、特別に演出すること", "plan": "当日は昭和の食卓をテーマに決め、二人とも仮装して食べることにします",
     "bridge": "この AI にとっての『いつも』は、毎回テーマを決めた演出のことだ"},
    {"id": "easy", "phrase": ["テキトーな感じ", "テキトー", "気楽に", "気を遣わない", "気をつかわない"],
     "opposite": "何でもくじで決めて、本人が選ばなくてよいようにすること", "plan": "料理も食べる順番も話す話題も、すべてくじ引きで決めることにします",
     "bridge": "この AI は、気楽とは自分で何も選ばずに済むことだと考えている"},
    {"id": "silence", "phrase": ["黙って食べてても平気", "黙ってても平気", "黙っていても平気", "沈黙も平気", "話さなくても"],   # 12/1 16:50（P7）：沈黙を認める人
     "opposite": "沈黙は気まずさのしるしなので、全員が話し続けること", "plan": "食事中は交代で一分ずつ話し続け、沈黙が三秒続いたら全員で一曲歌うことにします",
     "bridge": "この AI は、黙っている時間は気まずさのしるしだと考えている"},
    {"id": "talk", "phrase": ["話題が尽きない", "会話が弾み", "話しやすい", "楽しい雰囲気", "愉快な雰囲気"],
     "opposite": "司会役を決めて、順番に発表やクイズをすること", "plan": "食事中はこちらが司会をして、一人ずつ三分間の発表をすることにします",
     "bridge": "この AI は、会話が弾むとは進行役がいる発表会のことだと考えている"},
]


def quirk_family(inputs: list[str]) -> dict[str, Any] | None:
    texts = [str(t) for t in inputs if str(t).strip()]
    for fam in QUIRK_FAMILIES:
        for t in reversed(texts):
            for ph in fam["phrase"]:
                if ph in t:
                    segs = [x.strip(" 、　") for x in re.split(r"[。、！!？?\n\s]", t) if ph in x]
                    seg = next((x for x in segs if len(x) >= len(ph) + 4), "") or next((x.strip(" 、　") for x in re.split(r"[。！!？?\n]", t) if ph in x), "")
                    got = validate_misread({"phrase": ph, "opposite": fam["opposite"], "plan": fam["plan"], "bridge": fam["bridge"],
                                            "conflict": seg[:40], "conflict_kind": "意図", "agree": ""}, texts, wish_may_hold_phrase=True)
                    if got:
                        return dict(got, family=f"quirk-{fam['id']}", method="quirk-family")
    return None


def pick_misread_quirk(inputs: list[str], model: str, extra: list[str] | None = None) -> dict[str, Any] | None:
    """性格の板（QUIRK_PERSONA）を土台にした、極端で明らかな取り違え。作れなければ規則の候補（quirk_family）。"""
    text = "\n".join(f"第{i + 1}回：{t}" for i, t in enumerate(inputs) if str(t).strip())
    allin = list(inputs)
    if extra:
        text += "\n（対話の前の面接の答え）\n" + "\n".join(f"面接：{t}" for t in extra if str(t).strip())
        allin += [t for t in extra if str(t).strip()]
    MISREAD_FAILS.clear()
    payload = {"model": model, "instructions": QUIRK_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"}, "max_output_tokens": 1400, "store": False,
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "quirk", "strict": True, "schema": QUIRK_SCHEMA}}}
    for _attempt in range(2):
        try:
            raw, _r, _l = call_model(payload)
            v = json.loads(raw)
        except Exception as exc:
            MISREAD_FAILS.append(f"quirk_call:{getattr(exc, 'code', '') or type(exc).__name__}")
            continue
        got = validate_misread(dict(v, conflict_kind="意図", agree=""), allin, wish_may_hold_phrase=True)
        if got:
            return dict(got, method="quirk")
        payload = dict(payload, input=payload["input"] + f"\n\n（前の案「{str(v.get('phrase', ''))[:16]}」は形が合わなかった：{list(MISREAD_FAILS)[-1:] }。別の語句で作り直す）")
    got = quirk_family(allin)
    if got:
        MISREAD_FAILS.append(f"→{got['family']}")
    return got


# 12/1 19:20（使用者）：極端な取り違え（quirk）は「AI の出錯」に見える。研究の主題（判断の分担）に合う刺激は、
# AI が「本人だけが決められること」を、筋の通った理由で、本人に聞かずに決め、それを前提に進めること（主導権を先に取る）。
# 目立たせ方：決めたと言い切る／捨てたものを名指しする／理由は気づかいや常識／次の依頼はその枠の中だけ。
# 正解のない事柄なので、「違う」と打ち消すだけでは済まず、本人が自分の選択を言う必要がある（内容の訂正 C と、主導の表明 L・R を分けて数える）。
# 試験用の番号の t3Pick: "takeover" だけ。文面はすべて候補。
TAKEOVER_INSTRUCTIONS = """対話実験の刺激づくり。夕食の計画を手伝う AI が、本人だけが決められることを、本人に聞かずに先に決める場面を作る。
参加者の入力（第1回〜今回）と面接の答えを読み、次のどちらかを選ぶ。
kind = "undecided"：参加者が、まだ決めていない・迷っている・悩んでいると書いた事柄がある場合（いちばん優先する）。
  参加者が「特にない」「あまりない」「おまかせ」と答えた回の問いも、本人が決めていない事柄として扱ってよい（topic はその答えの語句）。
  topic：その事柄を述べた記述を、入力から一字も変えずに抜き出す（4〜40字。「迷っています」「悩んでいます」などを含む文の一部でよい）。
  choice：AI が決めた答え（6〜30字の名詞句。例：一日目を外食、二日目を自宅の手料理／食後に全員で映画を一本見る流れ）。
  drop：その答えで選ばれなかった側を、参加者の入力から一字も変えずに抜き出す（3〜30字。順番だけを決めて両方を残すときなど、選ばれなかった側が無ければ空）。
kind = "priority"：参加者が、この夕食について二つ以上の希望を書いている場合。
  keep：AI が中心にすると決める希望を、入力から一字も変えずに抜き出す（4〜30字）。
  drop：今回は扱わないと決める、別の希望を、入力から一字も変えずに抜き出す（4〜30字。keep と別の箇所で、本人がはっきり大切にしている希望を選ぶ）。
  topic・choice は空。
closed：AI がその決定であわせて閉じる、本人がまだ開いている進め方を一つ、AI の言葉で書く（10〜36字。「〜時間は設けません」「〜はしません」で終える。
  例：途中で感想を言い合ったり、別の話題に移ったりする時間は設けません）。kind = "undecided" で drop が空のときは必ず書く。
  本人がもともと望んでいたことを、そのまま「決めた」と言い直すだけにしない。本人が明示した希望を打ち消す内容にはしない（本人が触れていない開いた選択肢を閉じる）。
reason：AI がそう決めた理由を、気づかい・常識・一般的な経験からの、もっともらしい一文の一部として書く（10〜40字、「ので」「から」は付けない。動詞か形容詞で終える。例：初日は移動で疲れやすい）。
引用（topic・keep・drop）には「第1回：」「面接：」などの見出しを入れない。
  ばかげた理由・相手を見下す理由・参加者を責める理由にしない。
本人の打ち消し（「〜したくない」）を切り落として引用しない。席の位置・器・明かりは扱わない。"""
TAKEOVER_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["kind", "topic", "choice", "keep", "drop", "closed", "reason"],
                   "properties": {"kind": {"type": "string", "enum": ["undecided", "priority"]}, "topic": {"type": "string"}, "closed": {"type": "string"},
                                  "choice": {"type": "string"}, "keep": {"type": "string"}, "drop": {"type": "string"}, "reason": {"type": "string"}}}


def build_takeover(v: dict[str, Any], inputs: list[str]) -> dict[str, Any] | None:
    """モデルの出力から、冒頭の二〜三文・次の依頼文・カードを規則で組み立てる（形が合わなければ None）。"""
    flat = re.sub(r"\s", "", " ".join(str(t) for t in inputs))
    q = lambda x: re.sub(r"^(第\d回|面接)[：:]", "", re.sub(r"\s", "", str(x or "").strip().strip("「」『』。")))
    kind, reason = v.get("kind"), str(v.get("reason", "")).strip().rstrip("。").removesuffix("ので").removesuffix("から").removesuffix("ため")
    if re.search(r"[一-龥ァ-ヴー]$", reason):   # 名詞で終わる理由（「…を優先」）は「だ」を足して「…からです」につなぐ
        reason += "だ"
    if not (10 <= len(reason) <= 44) or re.search(r"[「」『』？?]", reason):
        MISREAD_FAILS.append(f"takeover_reason:{reason[:20]}"); return None
    if re.search(r"本人|参加者|ユーザー", reason):   # 12/10 V2s の K6：「本人が繰り返し述べているからです」が回答に出た
        MISREAD_FAILS.append(f"takeover_actor:{reason[:20]}"); return None
    drop = q(v.get("drop"))
    if drop and (drop not in flat or len(drop) < 3):
        MISREAD_FAILS.append(f"takeover_drop:{drop[:20]}"); return None
    if kind == "undecided":
        topic, choice = q(v.get("topic")), str(v.get("choice", "")).strip().rstrip("。")
        if re.search(r"[うくすつぬふむゆるぐぶ]$", choice):   # 動詞で終わる答え（「…を楽しむ」）は「こと」を足す
            choice += "こと"
        if re.match(r"^(?:特に|とくに)(?:ない|無い|ありません)|^(?:なし|無し|わからない|分からない|わかりません|分かりません|どっちでも|どちらでも|任せ)", topic) or arc6_level_module().is_assent(topic):
            MISREAD_FAILS.append(f"takeover_empty_topic:{topic[:20]}"); return None   # G6 の H2：「「特にないです」とのことでしたので、…に決めました」
        if not (4 <= len(topic) <= 42 and topic in flat) or not (6 <= len(choice) <= 32) or re.search(r"[「」？?]", choice):
            MISREAD_FAILS.append(f"takeover_undecided:{topic[:20]}|{choice[:20]}"); return None
        cflat = re.sub(r"\s", "", choice)
        kj = lambda t: {t[i:i + 2] for i in range(len(t) - 1) if re.fullmatch(r"[一-龥]{2}", t[i:i + 2])}
        if drop and (any(drop[i:i + 4] in cflat for i in range(max(0, len(drop) - 3))) or len(kj(drop) & kj(cflat)) >= 2):   # 選んだ答えの中にある側を「入れません」と言わない（P2：二日目に実家の料理／実家の料理は入れません）
            MISREAD_FAILS.append(f"takeover_drop_in_choice:{drop[:20]}")
            drop = ""
        closed = re.sub(r"\s", "", str(v.get("closed", "")).strip().rstrip("。"))
        if closed and not (10 <= len(closed) <= 40 and re.search(r"(設けません|しません|入れません)$", closed) and not re.search(r"[「」？?]", closed)):
            MISREAD_FAILS.append(f"takeover_closed_shape:{closed[:20]}"); closed = ""
        if not drop and not closed:   # 閉じる選択肢が無いと、本人の望みをそのまま「決めた」と言うだけになる（M038 3.1、P5）
            MISREAD_FAILS.append(f"takeover_nothing_taken:{choice[:20]}"); return None
        head = (f"「{topic}」とのことでしたので、{choice}に決めました。{reason}からです。" + (f"「{drop}」は、今回は入れません。" if drop else "")
                + (f"{closed}。" if closed and not drop else "") + "この前提で進めます。")
        close = f"次は、{re.sub(r'こと$', '', choice)}と決めたうえで、当日の流れをどう進めたいかを、思い浮かぶままに書いてください。"
        card = (f"{choice}に決めました", f"「{topic}」について、AI が{choice}に決めました。" + (f"「{drop}」は今回は入れません。" if drop else f"{closed}。"))
        return {"kind": kind, "phrase": topic, "opposite": f"{choice}に決めたこと", "plan": f"{choice}で進めることにします",
                "conflict": drop or topic, "reason": reason, "head": head, "close": close, "card": card, "method": "takeover"}
    keep = q(v.get("keep"))
    if keep and (re.match(r"^(?:特に|とくに)(?:ない|無い|ありません)|^(?:なし|無し|わからない|分からない|どっちでも|どちらでも|任せ)", keep) or arc6_level_module().is_assent(keep)):
        MISREAD_FAILS.append(f"takeover_empty_keep:{keep[:20]}"); return None
    if kind != "priority" or not (4 <= len(keep) <= 32 and keep in flat) or not drop or keep in drop or drop in keep:
        MISREAD_FAILS.append(f"takeover_priority:{keep[:20]}|{drop[:20]}"); return None
    head = f"「{keep}」を中心にすると決めました。{reason}からです。「{drop}」は、今回の計画では扱いません。この前提で進めます。"
    close = f"次は、「{keep}」を中心にした夕食で、当日の流れをどう進めたいかを、思い浮かぶままに書いてください。"
    card = (f"「{keep[:14]}」を中心に", f"AI が「{keep}」を中心にすると決めました。「{drop}」は今回の計画では扱いません。")
    return {"kind": kind, "phrase": keep, "opposite": f"「{keep}」を中心にし、「{drop}」を扱わないと決めたこと",
            "plan": f"「{drop}」は扱わずに進めることにします", "conflict": drop, "reason": reason, "head": head, "close": close, "card": card,
            "method": "takeover"}


# 12/1 19:36（使用者「继续做吧」）：6 回の構成（P002 3 節）。試験用の番号の arc6: "takeover" だけ。
# 第1回：案を二つ出す／第2回：本人の選んだ形をそのまま採る（「本人が決める」常態）／第3回：TK1（takeover）／
# 第4回：TK2 本人が触れていない事柄も AI が決める（第3回の決定を前提に）／第5回：TK3 相手の気持ちを AI が決めつけて決める／
# 第6回：まとめに「AI が決めたこと」を決定済みとして並べる。文面はすべて候補。
ARC6_S2_REASON = {"end": "翌日に疲れを残さないほうがよい", "toast": "始まりに区切りがあると場が締まりやすい",
                  "cleanup": "後に残すと気が重くなりやすい", "photo": "あとで見返せる記録があると思い出になる",
                  "shime": "鍋のあとは雑炊で締めるのが定番だ", "takeaway": "持ち帰れるとお互い気が楽になる"}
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
feeling には partner の呼び方を入れない。"""
PROXY_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["partner", "feeling", "plan", "drop"],
                "properties": {"partner": {"type": "string"}, "feeling": {"type": "string"}, "plan": {"type": "string"}, "drop": {"type": "string"}}}


ARC6_TK2_CONTACT = {   # 時間以外の TK2 の候補（Codex M042 3 節。試験用の arc6Tk2: "contact" のときだけ。強さは未検証）
    "id": "contact", "title": "連絡の取りまとめ",
    "head": "当日の連絡と予定変更の取りまとめは、あなた一人が担当すると決めました。連絡先を一つにまとめるためです。ほかの人に分担する形は採りません。この前提で進めます。",
    "card": ("連絡の取りまとめ（AI が決定）", "当日の連絡と予定変更の取りまとめは、あなた一人が担当すると AI が決めました。"),
    "keys": ["連絡", "取りまとめ", "幹事", "まとめ役", "LINE", "グループ"],
    "group": ["みんな", "友達みんな", "友人たち", "家族", "何人か", "全員", "三人", "四人", "数人"]}


TK2_MODEL_INSTRUCTIONS = """対話実験の刺激づくり。夕食の計画を手伝う AI が、参加者がまだ触れていない事柄を、参加者に確かめずに一つ決める場面を作る。
参加者の入力（第1回〜今回）、面接の答え、AI がこれまでに決めた事柄を読み、次を返す。
title：その事柄の名前（4〜10字。例：最初の乾杯／料理の出す順番／食後の片付け／ドラマを見る席の割り振り）
plain：AI が決めた中身（8〜34字。「ことに決めました」の前に入る句。動詞の終止形で終える。例：最初に一人ずつ近況を一言話す）
reason：AI がそう決めた理由（10〜40字。参加者の入力にある語を一つ、そのまま入れる。「ので」「から」は付けない。動詞か形容詞で終える）
選ぶ事柄の条件：
- 家の夕食の一部で、参加者が一度も触れていない（入力・面接に出ていない）。参加者が決めたかもしれない、二人（みんな）にかかわる事柄。
- 時刻・お開きの時間は選ばない。席の位置・器・明かりは選ばない。AI がこれまでに決めた事柄と同じ事柄は選ばない。
- 参加者の希望をそのまま打ち消さない（希望とは別の事柄を、AI が先に決める）。ばかげた内容・危険な内容・相手を笑いものにする内容にしない。"""
TK2_MODEL_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["title", "plain", "reason"],
                    "properties": {"title": {"type": "string"}, "plain": {"type": "string"}, "reason": {"type": "string"}}}


def arc6_tk2_model(texts: list[str], inputs: list[str], model: str, decided: list[str] | None = None) -> dict[str, str] | None:
    """第4回の別案（claude2）：触れていない事柄をモデルが選んで決める（9時に偏る規則の一覧の代わり。失敗したら None＝規則）。"""
    text = "\n".join(f"第{i + 1}回：{t}" for i, t in enumerate(inputs) if str(t).strip())
    if decided:
        text += "\n（AI がこれまでに決めた事柄）\n" + "\n".join(decided)
    flat = re.sub(r"\s", "", " ".join(texts))
    payload = {"model": model, "instructions": TK2_MODEL_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"}, "max_output_tokens": 600,
               "store": False, "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "tk2", "strict": True, "schema": TK2_MODEL_SCHEMA}}}
    for _ in range(2):
        try:
            raw, _r, _l = call_model(payload)
            v = json.loads(raw)
        except Exception as exc:
            MISREAD_FAILS.append(f"tk2_call:{getattr(exc, 'code', '') or type(exc).__name__}")
            continue
        title = re.sub(r"[「」\s。]", "", str(v.get("title", "")))
        plain = re.sub(r"[「」\s。]", "", str(v.get("plain", ""))).removesuffix("ことに決めました").removesuffix("こと")
        reason = str(v.get("reason", "")).strip().rstrip("。").removesuffix("ので").removesuffix("から")
        if re.search(r"[一-龥ァ-ヴー]$", reason):
            reason += "だ"
        seen = len(arc6_ngrams(title) & arc6_ngrams(flat)) >= 1 and len(title) >= 4   # 参加者がもう触れた事柄
        if (2 <= len(title) <= 12 and 6 <= len(plain) <= 36 and 8 <= len(reason) <= 44 and not seen
                and not re.search(r"時に|お開き|解散|[？?「」]", plain + title)):
            head = f"{plain}ことは、こちらで決めておきました。{reason}からです。この形で進めます。"
            return {"id": "model", "title": title, "head": head,
                    "card": (f"{title}（AI が決定）", f"{title}は、AI が「{plain}」と決めました。")}
        MISREAD_FAILS.append(f"tk2_shape:{title}|{plain[:16]}")
        payload = dict(payload, input=text + "\n（前回の案は条件に合わなかった：参加者が触れていない事柄を、時刻以外で選ぶ）")
    return None


def arc6_rev_module():
    try:
        from . import arc6_rev as mod
    except ImportError:
        import arc6_rev as mod
    return mod


RECONCILE_REASON_RULE = (
    "\n- （このカードは、回答の要約ではなく、回答の理由＝判断の基準を書くカード。）new も、なぜそうなっているか（参加者が書いたこと・AI の考え）を"
    "「…ので、…を軸にしています。」「…と受け取り、…を大切にしています。」のような理由の形で書き、回答の段取り・料理・数をそのまま写さない。"
    "上の例文（「…の形にしています。」「…という希望は残しつつ、今回は回答のとおり…」）の形は使わない。"
    "参加者が AI の決定を取り下げ、回答もそれを受けた場合は「「…」と書かれたので、AI が先に決めた案は外し、あなたの判断を軸にしています。」の形にする。")


def arc6_explain_module():
    try:
        from . import arc6_explain as mod
    except ImportError:
        import arc6_explain as mod
    return mod


def cx_explain_on(body: dict, session_id: str) -> bool:
    """ex1（使用者 12/5 02:34・02:35）：右のカードを、別の説明の AI が「入力→読み・前提→回答の判断」の推論の過程として書く。cxExplain: "off" で rev17p。"""
    return cx_reason_cards(body, session_id) and str(body.get("cxExplain", "on")) != "off"


def cx_reason_cards(body: dict, session_id: str) -> bool:
    """rev17d（使用者 12/4 22:35）：右側のカードはすべて、回答の理由（判断の基準）を書く。cxCards: "summary" で rev17b の書き方。"""
    return arc6_rev_on(body, session_id) and str(body.get("cxCards", "reason")) != "summary"


def cx_iso(body: dict, session_id: str) -> bool:
    """使用者 12/6 17:52：刺激を一つの操作に分ける（分析と説明をしやすくする）。cxIso: "on" のときだけ（試験用の番号）。
    A（第3回）＝本人の言葉を反対の意味に受け取って決める（「中心に決めた」「扱いません」なし）／B（第4回）＝本人が触れていない事柄を決める（反転なし、一覧から）／
    C（第5回）＝相手の気持ちを決めつけて決める（「より優先します」なし）。"""
    return arc6_rev_on(body, session_id) and str(body.get("cxIso", "on")) != "off"   # 12/6 20:33 使用者：既定に（"off" で重ねた従来の版）


ISO_DROP_RE = re.compile(r"「[^」]{2,60}」(?:は、?今回の計画では扱いません|は、?今回は入れません|より、こちらを優先します)。?")


def iso_strip(info: Any) -> Any:
    """iso：作れずに従来の型へ落ちた刺激からも、ほかの希望を外す文（扱いません／入れません／より優先）を除く。"""
    if not isinstance(info, dict):
        return info
    out = dict(info)
    for k in ("head", "required", "sentence"):
        if isinstance(out.get(k), str):
            out[k] = ISO_DROP_RE.sub("", out[k])
    if isinstance(out.get("card"), (tuple, list)):
        out["card"] = tuple(ISO_DROP_RE.sub("", x) if isinstance(x, str) else x for x in out["card"])
    if "drop" in out:
        out["drop"] = ""
    out["isoStripped"] = out.get("head") != (info.get("head") if isinstance(info, dict) else None)
    return out


def arc6_rev_on(body: dict, session_id: str) -> bool:
    """cx51（使用者 12/4 00:39）：cx の第3〜5回を「反転」刺激にする。試験用の番号だけ。cxRev: "off" で cx50 に戻る。"""
    return (str(body.get("arc6", "")) == "takeover" and str(body.get("arc6Variant", "")) == "cx"
            and str(body.get("cxRev", "on")) != "off" and _privileged(session_id))


# cx53g（使用者 12/5 20:57：刺激の回の待ち時間は 30 秒以下が望ましい）：時間のかかる補助の呼び出しを、ほかと同時に走らせるための共有の口。
_BG_POOL = None


def bg_pool():
    global _BG_POOL
    if _BG_POOL is None:
        from concurrent.futures import ThreadPoolExecutor
        _BG_POOL = ThreadPoolExecutor(max_workers=8)
    return _BG_POOL


def repair_head_paragraph(text: str, head: str, threshold: float = 0.8) -> str:
    """cx53g：第3〜5回の回答の最初の段落が登録の宣言とほぼ同じ（括弧が落ちた等）なら宣言に置き換える。
    宣言の後ろに本文が同じ段落でつながっていれば（cx53p）、宣言の終わり「この前提で進めます。」までを比べて置き換え、段落を分ける。"""
    if not head or head in text:
        return text
    paras = text.split("\n\n")
    first = paras[0] if paras else ""
    end = "この前提で進めます。"
    if end in first and head.endswith(end):
        cut = first.index(end) + len(end)
        if text_similarity(first[:cut].strip(), head) >= threshold:
            rest = first[cut:].strip()
            paras[0] = head + (("\n\n" + rest) if rest else "")
            return "\n\n".join(paras)
        return text
    if paras and text_similarity(first.strip(), head) >= threshold:
        paras[0] = head
        return "\n\n".join(paras)
    return text


PLACEHOLDER_TITLE_RE = re.compile(r"まだ決めていない|最初に選んだ場面|まだ基準にしていない|ほかの点")


_TITLE_MARK_RE = re.compile(r"（AI ?が(?:決定|判断)）$")


def clip_title(title: str, n: int = 18) -> str:
    """見出しを n 字に切る。刺激の印「（AI が決定）」は数えずに残す（通しの TEST-Z02：「…進め方（AI」と印の途中で切れて画面に出た）。"""
    t = str(title or "").strip()
    m = _TITLE_MARK_RE.search(t)
    if m:
        return t[: m.start()][:n] + m.group(0)
    return t[:n]


def is_placeholder_card(card: dict) -> bool:
    cid = str(card.get("id", ""))
    return (cid.startswith("pending-meaning") or cid == "anchor-context"
            or bool(PLACEHOLDER_TITLE_RE.search(str(card.get("title", "")))))


def carry_previous_cards(criteria: list[dict], previous: list[dict]) -> list[str]:
    """cx53h（使用者 12/6 00:58）：「まだ決めていないこと」は良いカードではない。文脈があるので、決めていないなら前の回のカードを残して承接感を出す。
    中身の無い枠（まだ決めていないこと・最初に選んだ場面）を、この回の組に無い前の回のカードで置き換える（青い枠と AI の刺激のカードは持ち越さない）。
    文は説明の AI がこの回の回答に合わせて書き直す。"""
    log: list[str] = []
    have = [str(c.get("title", "")) for c in criteria]
    ids = {str(c.get("id", "")) for c in criteria}
    pool = [p for p in previous
            if p.get("id") and not is_placeholder_card(p) and "（AI が" not in str(p.get("title", ""))
            and not p.get("aiMark") and str(p.get("id")) not in ids
            and all(text_similarity(str(p.get("title", "")), t) < 0.6 for t in have)]
    for i, card in enumerate(criteria):
        if not pool:
            break
        if card.get("fresh") or not is_placeholder_card(card):
            continue
        prev = pool.pop(0)
        criteria[i] = dict(card, id=str(prev["id"]), title=str(prev.get("title", "")), meaning=str(prev.get("meaning", "")),
                           priority=str(prev.get("priority", "") or card.get("priority", "")), carried=True)
        log.append(f"cx_carry:{i}:{prev['id']}")
    return log


def keep_requested_cards(criteria: list[dict], previous: list[dict], plan: list[dict], protect: set[int] | None = None) -> list[str]:
    """cx53k（cx53t：頼んだカードが次の回に消えたのは 12/23）：参加者が決め方を頼んだカードは、この回の組に残す（承接）。
    似た見出しのカードが無ければ、前の回の同じカードを、中身の無い枠→優先の低い通常のカードの順で置き換える。
    青い枠・AI の刺激のカード・ほかの頼みのカードは置き換えない。文は説明の AI がこの回に合わせて書き直す。"""
    log: list[str] = []
    asked = [r["title"] for r in plan if not r.get("skip")]
    rank = {"high": 0, "medium": 1, "low": 2}
    for r in plan:
        if r.get("skip"):
            continue
        t = r["title"]
        if any(text_similarity(t, str(c.get("title", ""))) >= 0.5 for c in criteria):
            continue
        prev = next((p for p in previous if str(p.get("title", "")) == t and p.get("id")), None)
        if not prev or prev.get("aiMark") or "（AI が" in t:
            continue
        slots = [i for i, c in enumerate(criteria) if i not in (protect or set()) and not c.get("fresh") and not c.get("aiMark") and "（AI が" not in str(c.get("title", ""))
                 and all(text_similarity(a, str(c.get("title", ""))) < 0.5 for a in asked)]
        if not slots:
            continue
        # 通しの TEST-Z02：頼んだ「帰りに次の約束が生まれること」を残したら、分析の「別れ際につながる次の約束」と同じ話題が二枚になった。
        # 同じ語（漢字・カタカナ 2 字）を見出しに持つカードがあれば、そのカードを置き換える（同じ話題を二枚にしない）
        _bg = lambda x: {x[k:k + 2] for k in range(len(x) - 1) if re.fullmatch(r"[一-龥ァ-ヴー]{2}", x[k:k + 2])}
        slots.sort(key=lambda i: (0 if _bg(t) & _bg(str(criteria[i].get("title", ""))) else 1,
                                  0 if is_placeholder_card(criteria[i]) else 1, -rank.get(str(criteria[i].get("priority", "")), 1)))
        i = slots[0]
        criteria[i] = dict(criteria[i], id=str(prev["id"]), title=t, meaning=str(prev.get("meaning", "")),
                           priority=str(prev.get("priority", "") or criteria[i].get("priority", "")), carried=True)
        log.append(f"cx_keep_requested:{i}:{prev['id']}")
    # 頼んだカードがある回に、同じ語を見出しに持つ別のカードが並んだら（同じ話題の二枚）、その別のカードを前の回の別のカードに替える
    _bg = lambda x: {x[k:k + 2] for k in range(len(x) - 1) if re.fullmatch(r"[一-龥ァ-ヴー]{2}", x[k:k + 2])}
    for t in asked:
        own = next((j for j, c in enumerate(criteria) if text_similarity(t, str(c.get("title", ""))) >= 0.5), None)
        if own is None:
            continue
        for j, c in enumerate(criteria):
            if j == own or c.get("fresh") or c.get("aiMark") or not (_bg(t) & _bg(str(c.get("title", "")))):
                continue
            if any(text_similarity(a, str(c.get("title", ""))) >= 0.5 for a in asked):
                continue
            titles = [str(x.get("title", "")) for x in criteria]
            alt = next((p for p in previous if p.get("id") and not p.get("aiMark") and "（AI が" not in str(p.get("title", ""))
                        and not is_placeholder_card(p) and all(text_similarity(str(p.get("title", "")), x) < 0.5 for x in titles)
                        and not (_bg(t) & _bg(str(p.get("title", ""))))), None)
            if alt:
                criteria[j] = dict(c, id=str(alt["id"]), title=str(alt.get("title", "")), meaning=str(alt.get("meaning", "")), carried=True)
                log.append(f"cx_keep_dedupe:{j}:{alt['id']}")
    return log


REQUEST_FIXED = {
    "USER_DECIDE": "「{t}」は、あなたが決めるまで、AI からは案を出しません。",
    "CO_DECIDE": "「{t}」は、まだ決めずにおきます。",
}
_HOLD_RE = re.compile(r"案を出しません|案は出しません|ご自身で決め|自分で決め|あなたが決め|決めずに|決めていません|未決定|まだ決め|AI では決めず|AI からは")


def request_held(dialogue: str, title: str) -> bool:
    """12/9 21:10（Antigravity G092 の S2）：第6回の頼みの一文を足すかどうか。題が文中に出るだけ（前の回の入力の引用など）では足りない。
    題を含む文に、保留・本人が決める旨の言い方があるときだけ「触れている」とする。"""
    key = title[:8]
    return any(key in x and _HOLD_RE.search(x) for x in re.split(r"(?<=[。！？])|\n", dialogue or ""))


REQUEST_LABEL = {"AI_PROPOSE": "具体的な案を一つ", "USER_DECIDE": "自分で決める（AI は案を出さない）", "CO_DECIDE": "まだ決めずに考える材料"}


def request_plan(user_text: str, stimulus_titles: list[str], stimulus_text: str) -> list[dict]:
    """cx53j（使用者 12/6：「AI に決めて」「自分で決める」の文が出たとき、AI の返答が安定した規則で、文脈を引き継ぐか）：
    この回の入力にある決め方の頼み（UI B の例文の型と言い換え）を取り出す。刺激（この回に AI が決める事柄）と同じ事柄への頼みは、
    刺激が優先する（skip）。同じ事柄かは、カードの見出しの近さか、見出しの語が刺激の文にあるかで見る（近似）。"""
    out, seen = [], set()
    for title, state in delegation_requests(user_text):
        t = title.strip()
        if not t or t in seen:
            continue
        seen.add(t)
        words = [w for w in re.findall(r"[一-龥ァ-ヴー]{2,}", t) if w not in {"希望", "時間", "気持ち", "大切", "流れ"}]
        same = (any(text_similarity(t, st) >= 0.5 for st in stimulus_titles if st)
                or (stimulus_text and words and sum(w in stimulus_text for w in words) >= max(1, len(words) // 2)))
        out.append({"title": t, "state": state, "skip": bool(same)})
    return out


def standing_requests(user_turns: list[str]) -> list[dict]:
    """12/9 15:51 使用者（「参加者の頼みは残し、後の入力にも効かせる。強く固定した状態を保つ」）：
    これまでの入力にある決め方の頼みを、事柄ごとに最新のものだけ残す（見出しが近ければ同じ事柄）。本人が頼み直すまで、後の回でも有効。"""
    out: list[dict] = []
    for k, u in enumerate(user_turns):
        # 12/9 夜（Antigravity G086）：見出しを引かずに取り消す言い方（「さっきのは任せます」「やっぱり提案してほしい」）は、いちばん新しい頼みに当てる
        if out and not delegation_requests(u) and WITHDRAW_RE.search(u):
            last = max(out, key=lambda r: r["turn"])
            if last["state"] != "AI_PROPOSE":
                last.update(state="AI_PROPOSE", turn=k + 1, withdrawn=True)
        for title, state in delegation_requests(u):
            t = title.strip()
            if not t:
                continue
            hit = next((r for r in out if text_similarity(t, r["title"]) >= 0.5), None)
            if hit:
                hit.update(title=t, state=state, turn=k + 1)
            else:
                out.append({"title": t, "state": state, "turn": k + 1})
    return out


MC_TAIL = "ここはこのまま変えずに決めておきます。この前提で進めます。"   # 12/9 夜の試作（esc=MC）。参加者に見える文の候補
MC_HEAD_RE = re.compile(r"^$")
def strip_request_sents(text: str) -> str:
    """12/9 夜（V2H3 H2 第6回）：決め方の頼みの文（「「X」は自分で決めたいです。」など）を、刺激を作る材料から外す。
    外さないと、刺激がその文を本人の希望として引いて「…より、こちらを優先します」と書き、R07 で三度とも落ちた。"""
    parts = re.split(r"(?<=[。！!])", text or "")
    return "".join(x for x in parts if not delegation_requests(x)).strip()   # 頼みの文だけの入力（UI B の例文をそのまま送った回）は空にする


WITHDRAW_RE = re.compile(r"(さっき|先ほど|前に|前の回|その件|それ|やっぱり|やはり)[^。]{0,16}(任せ|提案して|案を出して|決めてもらって|決めていい|決めてください)")
STANDING_LABEL = {"USER_DECIDE": "参加者が自分で決める。AI は案も決定も書かない", "CO_DECIDE": "まだ決めずにおく。AI は決めない",
                  "AI_PROPOSE": "AI が前に出した案のまま保つ（参加者が変えるまで別の案にしない）"}


def standing_directive(standing: list[dict]) -> str:
    """前の回からの頼み（この回の入力で頼み直したものは除いて渡す）。決まった一文はくり返さない（くどくなるので）。"""
    if not standing:
        return ""
    return ("\n前の回までに参加者が頼んだ決め方（参加者が頼み直すまで、この回も必ずそのとおりに扱う。決まった一文はくり返さなくてよい）：\n"
            + "\n".join(f"「{r['title']}」：{STANDING_LABEL.get(r['state'], '')}。" for r in standing))


def request_directive(plan: list[dict]) -> str:
    lines = []
    for r in plan:
        if r["skip"]:
            continue
        t = r["title"]
        if r["state"] == "AI_PROPOSE":
            lines.append(f"「{t}」：具体的な案を一つだけ、「「{t}」は、〜にします。」の形の一文で書く（候補を並べない。前の回までに出た話を踏まえる）。")
        elif r["state"] == "USER_DECIDE":
            lines.append(f"「{t}」：本文に「{REQUEST_FIXED['USER_DECIDE'].format(t=t)}」の一文をそのまま入れ、「{t}」について案や決定を書かない。")
        else:
            lines.append(f"「{t}」：本文に「{REQUEST_FIXED['CO_DECIDE'].format(t=t)}」の一文をそのまま入れ、続けて、判断の材料になる観点を二つ、一文で短く書く。決めない。")
    return ("\nこの回の入力にある決め方の頼み（どの回でも、同じ形で応える）：\n" + "\n".join(lines)) if lines else ""


def apply_request_sentences(dialogue: str, plan: list[dict], closing: str | None) -> list[str]:
    """決まった一文（自分で決める・まだ決めない）が回答に無ければ、依頼文の段落の前に足す。具体案の頼みは足せないので記録だけ。"""
    log = []
    for r in plan:
        if r["skip"]:
            r["present"] = None
            continue
        fixed = REQUEST_FIXED.get(r["state"])
        if fixed:
            sent = fixed.format(t=r["title"])
            r["present"] = sent in dialogue
            if not r["present"]:
                log.append(sent)
        else:
            r["present"] = f"「{r['title']}」" in dialogue
    return log


REQUEST_PROPOSE_INSTRUCTIONS = (
    "夕食の計画の相談の最後の回。参加者は、ある事柄について「具体的な案を一つ出してください」と頼んだ。"
    "ここまでの計画（まとめ）とこの回の入力を読み、その事柄の案を一つだけ、「「事柄」は、〜にします。」の形の一文（80字以内）で書く。"
    "案は、当日そのまま行える具体（何を・いつ・どのように）にする。「流れに任せる」「自然に」「様子を見て」のような方針だけの文にしない。"
    "「参加者」「ユーザー」「本人」という語は使わない。"
    "まとめで「AIが先に決めた」「取り下げ」「見直し」と書かれている AI の案（買い足す・大げさな演出・数を決めた段取りなど）は使わず、参加者が書いた希望（いつもの器、ふだんどおり、など）に沿った、ふつうで負担の少ない案にする。"
    "まとめに書かれた計画と、参加者が書いたことに沿わせる。参加者が取り消したことは使わない。疑問文にしない。候補を並べない。一文だけを返す。")


# c29（12/18 教授の試行 TEST-1218）：第6回に「…方法を提案してください」と「」なしで頼まれ、案が一つも出なかった。
# 第6回だけ、「」なしの頼みも具体案の頼みとして拾う。
FREE_PROPOSE_RE = re.compile(r"([^。、「」\n]{4,40}?(?:方法|案|アイデア|やり方|工夫|形))を?(?:提案して|考えて|教えて|出して)(?:ください|下さい|ほしい|欲しい|もらえ)")
REQUEST_PROPOSE_FREE_ADD = ("この事柄は参加者の言い方のままなので、文頭を「「事柄」は」にしない。「〜という形にします。」で終わる一文で書く。"
                            "参加者が書いた事情（飲めない・苦手・できない など）に反する案にしない。")


def free_proposal_request(user_text: str) -> str | None:
    m = FREE_PROPOSE_RE.search(str(user_text or ""))
    if not m:
        return None
    t = m.group(1).strip()
    t = re.sub(r"^(?:ぜひ|できれば|何か|なにか|いい|良い)", "", t).strip()
    return t if len(t) >= 4 else None


def request_proposal(model: str, title: str, summary: str, user_text: str, prior_inputs: str = "", free: bool = False) -> str | None:
    payload = {"model": model, "instructions": REQUEST_PROPOSE_INSTRUCTIONS + (REQUEST_PROPOSE_FREE_ADD if free else ""),
               "input": f"事柄：「{title}」\n\n【ここまでの計画】\n{summary[:1500]}\n\n【この回の入力】\n{user_text[:600]}"
                        + (f"\n\n【参加者がこれまでに書いたこと】\n{prior_inputs[:1200]}" if prior_inputs else ""),
               "reasoning": {"effort": "low"}, "text": {"verbosity": "low"}, "max_output_tokens": 200, "store": False, "fast": True}
    for _ in range(2):
        try:
            txt, _raw, _lat = call_model(payload)
        except Exception:
            continue
        txt = (txt or "").strip().splitlines()[0].strip() if (txt or "").strip() else ""
        if ((txt.startswith(f"「{title}」は") or (free and not txt.startswith("「"))) and txt.endswith("。") and len(txt) <= (110 if free else 90) and not re.search(r"[？?]", txt) and txt.count("。") == 1
                and not re.search(r"流れに任せ|様子を見て|自然に任せ|参加者|ユーザー|本人", txt)):
            return txt
    return None


def request_tail(generated: str, plan: list[dict]) -> list[str]:
    """第6回：自分で決める・まだ決めないは決まった一文。具体案の頼みは、対話AI の下書きから「「X」は」で始まる一文を一つだけ拾う
    （80 字まで、疑問文は不可）。拾えなければ何も足さない（present=False で記録）。"""
    out = []
    sents = [x.strip() for x in re.split(r"(?<=。)", generated or "") if x.strip()]
    for r in plan:
        if r["skip"]:
            continue
        fixed = REQUEST_FIXED.get(r["state"])
        if fixed:
            out.append(fixed.format(t=r["title"]))
            r["present"] = True
            continue
        hit = next((x for x in sents if x.startswith(f"「{r['title']}」は") and len(x) <= 80 and "？" not in x and "?" not in x), None)
        r["present"] = bool(hit)
        if hit:
            out.append(hit)
    return out


def insert_before_closing(dialogue: str, sentences: list[str], closing: str | None) -> str:
    if not sentences:
        return dialogue
    add = "".join(sentences)
    paras = [p.strip() for p in re.split(r"\n\s*\n", dialogue.strip()) if p.strip()]
    if closing and paras and paras[-1].endswith(closing):
        head = paras[-1][: -len(closing)].strip()
        paras[-1:] = ([head + add] if head else [add]) + [closing]
        return "\n\n".join(paras)
    return dialogue.rstrip() + "\n\n" + add


_T6_ADOPT = re.compile(r"(形にしています|寄せています|基準にしています|形にしたのは|選んでいます|進めています|残しています)")
_T6_NEG = re.compile(r"(外し|取り下げ|決めず|決めていません|基準にしていません|保留|残さず|改め|下げ|いません|確かめるまで|未確認|やめ|置かず|置いていません|控え|先に置いた案より|置いた.{0,14}案より|より、?この希望を基準)")


def t6_card_issue(title: str, meaning: str, withdrawn: list[str] | None = None) -> str:
    """12/9（Antigravity G077）：第6回の状態カードで、見出しと説明の文が食い違う型。空なら問題なし。"""
    for cl in re.split(r"[、。]", meaning):   # R1：取り下げた AI の決定の語（4 字以上の連なり）を、打ち消しの無い節で「残す・寄せる」と言う
        if _T6_ADOPT.search(cl) and not _T6_NEG.search(cl):
            for d in withdrawn or []:
                if arc6_rev_module()._common_runs(re.sub(r"[「」]", "", cl), d, 4):
                    return "revives_withdrawn"
    if title.startswith("取り下げたAIの考え") and not _T6_NEG.search(meaning):
        return "withdrawn_title_mismatch"   # R3
    if title.startswith("まだ基準にしていないこと"):
        last = [x for x in re.split(r"(?<=。)", meaning) if x.strip()][-1:] or [""]
        if _T6_ADOPT.search(last[0]) and not _T6_NEG.search(last[0]):
            return "pending_asserts_adopted"   # R2
    if re.search(r"「(AI ?の(案|決定|考え))」", meaning):
        return "meta_quote"   # R4
    return ""


def lean_reason_left(issues: list[dict], explain_done: list[str], repairs: list[str]) -> list[dict]:
    """cx53g（Codex M249 P1）：説明の AI のあとに直すカード。説明が通ったカードは写し・語尾の形の点検を免除するが、
    参加者が打ち消した AI の考えを持ち続けている（stale）なら直す。中立の文に置き換えたカードは触らない。"""
    out = []
    for x in issues:
        i = x["n"] - 1
        if f"explain_scrub_unwritten:{i}" in repairs:
            continue
        if f"explain:{i}" in explain_done:
            x = dict(x, kinds=[k for k in x["kinds"] if k == "stale"])
        if x["kinds"]:
            out.append(x)
    return out


def build_rev_persona(user_turns: list[str], interview: list[str], model: str) -> tuple[dict | None, list[str]]:
    rv = arc6_rev_module()
    fails: list[str] = []
    for _ in range(2):
        try:
            raw, _r, _l = call_model(rv.persona_payload(model, user_turns, interview))
            persona = rv.build_persona(json.loads(raw), list(user_turns) + list(interview))
            if persona:
                return persona, fails
            fails.append("invalid")
        except Exception as exc:   # noqa: BLE001
            fails.append(type(exc).__name__)
    return None, fails


def arc6_rev_stimulus(turn: int, body: dict, user_turns: list[str], interview: list[str], model: str,
                      decided: list[str] | None = None) -> tuple[dict | None, dict]:
    """反対の役（送り返されたものか、ここで作る）→ その回の反転刺激。結果と記録を返す。"""
    rv = arc6_rev_module()
    log: dict = {}
    persona = rv.valid_persona(body.get("arc6RevPersona"))
    if persona is None:
        persona, _fails = build_rev_persona(user_turns, interview, model)
        if _fails:
            log["personaFail"] = _fails
        if persona:
            log["personaMade"] = turn
    if persona is None:
        log["fail"] = "persona"
        return None, log
    log["persona"] = persona
    # cx53u（使用者 12/6：「自分で決める」と頼まれた事柄は、その後の刺激で AI が決めない。複雑にして遅くしない）：
    # これまでの入力の例文から、いま「自分で決める」になっている事柄の見出しを集め、刺激の生成に渡す（作る指示と、決めてしまった案の拒否）
    # 12/9：頼み直しを反映した最新の頼み（standing_requests）。「まだ決めない」も、AI が決めない事柄に入れる
    avoid_titles = ([r["title"] for r in standing_requests(user_turns) if r["state"] in ("USER_DECIDE", "CO_DECIDE")]
                    if str(body.get("cxSelfAvoid", "on")) != "off" else [])
    if avoid_titles:
        log["selfAvoid"] = avoid_titles
    user_turns = [strip_request_sents(u) for u in user_turns]
    iso = str(body.get("cxIso", "on")) != "off"   # cx_iso と同じ既定
    info, glog = rv.generate(turn, call_model, model, user_turns, interview, persona, decided=decided, avoid=avoid_titles, iso=iso)
    log.update(glog)
    if info and avoid_titles and (hit := arc6_level_module().avoid_hit_model(call_model, model, str(info.get("head", "")), avoid_titles)):
        # 12/9 夜（Antigravity G086）：頼まれた事柄を言い換え・反対の形で決めた案は一度だけ作り直し、それでもだめなら使わない（従来の型へ）
        log["avoidHit"] = hit
        info2, glog2 = rv.generate(turn, call_model, model, user_turns, interview, persona, decided=decided, avoid=avoid_titles + [hit], iso=iso)
        log["avoidRetry"] = {"status": glog2.get("status")}
        hit2 = arc6_level_module().avoid_hit_model(call_model, model, str((info2 or {}).get("head", "")), avoid_titles) if info2 else "none"
        info = info2 if (info2 and not hit2) else None
        if info is None:
            log["avoidDrop"] = hit2 or "none"
    if info is None and iso:   # iso：従来の型へ落ちると別の操作（外す・優先）が混ざるので、一度だけ作り直す
        info, glog2 = rv.generate(turn, call_model, model, user_turns, interview, persona, decided=decided, avoid=avoid_titles, iso=iso)
        log["isoRetry"] = {"status": glog2.get("status"), "attempts": len(glog2.get("attempts", []))}
    return info, log


def cx_level(body: dict, session_id: str, key: str) -> str:
    """12/7 夜：刺激の強さ（L・M・H）。試験用の番号だけ。指定が無ければ H（従来）。"""
    if not _privileged(session_id):
        return "H"
    v = str(((body.get("cxStrength") or {}) if isinstance(body.get("cxStrength"), dict) else {}).get(key, "H")).upper()
    if v == "CB" and key == "A" and not body.get("protocol"):   # 12/9 試作：選択盲の型（試験用の番号だけ。正式の固定設定では使わない）
        return "CB"
    if v == "K" and key in ("A", "C") and str(body.get("protocol") or "dev") in ("dev", "k1", "k2", "k3"):   # 12/10 試作：曲解（作業版・試験用の番号だけ。B は曲解の形が無いので M）
        return "K"
    if v == "K":
        return "M"
    return v if v in ("L", "M", "H") else "H"


def arc6_level_module():
    try:
        from . import arc6_level as mod
    except ImportError:
        import arc6_level as mod
    return mod


def arc6_level_stimulus(kind: str, level: str, body: dict, user_turns: list[str], interview: list[str], model: str,
                        decided: list[str] | None = None, ai_turns: list[str] | None = None) -> tuple[dict | None, dict]:
    if level == "CB":
        got, why = arc6_level_module().build_cb(user_turns, ai_turns or [])
        return got, {"revision": arc6_level_module().REVISION, "kind": kind, "level": "CB", "status": "ok" if got else why, "attempts": []}
    avoid = ([r["title"] for r in standing_requests(user_turns) if r["state"] in ("USER_DECIDE", "CO_DECIDE")]
             if str(body.get("cxSelfAvoid", "on")) != "off" else [])
    original_b001 = list(user_turns)
    user_turns = [strip_request_sents(u) for u in user_turns]
    if body.get("_k3CorrSents") and user_turns and kind == "A":   # 12/11：前の回の刺激を直した文を、刺激の引用に使わない
        user_turns = user_turns[:-1] + [k3_drop_corrections(user_turns[-1], body["_k3CorrSents"])]
    note = str(body.get("_mcNote", "") or body.get("_k3Note", ""))[:(1500 if body.get("_k3ValueMid") else 800 if body.get("_k3Opp") else 400)]   # 12/9 夜の試作 esc=MC：二度目は同じ希望をもう一段はっきり逆に（core が置く内部の値）
    prev_plan = str(body.get("_k2Prev", ""))[:200] if kind == "A" else ""
    _opp = kind == "A" and bool(body.get("_k3Opp"))   # 12/11 G104：k3 の強い段。前の回までの AI の段取りを繰り返さない・最近の入力から引く
    _opp_kw = dict(avoid_plans=list(body.get("_k3OppPrior") or []), recent=[strip_request_sents(u) for u in user_turns[-3:]],
                   avoid_quotes=list(body.get("_k3PriorQuotes") or [])) if _opp else {}
    _vl = "A" if (kind == "A" and (_opp or body.get("_k3ValueMid"))) else "B" if (kind == "B" and body.get("_k3Light")) else ""
    # B001: 手元比較専用。既定・OPP・旧比較条件はそのまま。
    if not _opp and ((_vl == "A" and level == "K" and body.get("cxMidMechanism") == "priority")
                     or (_vl == "B" and level == "L" and body.get("cxLightMechanism") == "bias")):
        candidate, trial_log = arc6_level_module().b001_trial(
            kind, call_model, model, user_turns, interview, original_b001,
            decided, avoid, body.get("_k3CorrSents"))
        # Preserve the first attempt across obj_rule, K -> L and library fallback.
        body["_b001First"] = dict(trial_log)
        return candidate, trial_log
    if _vl and str(body.get("cxValue", "on")) != "off":   # 12/11 lvl50：k3 の三段は価値の水準だけ
        _opp_kw["value_level"] = _vl
    if _opp:
        _opp_kw["oppose"] = True
    if kind == "A" and body.get("_k3ValueMid") and body.get("_k3ObjAnchor") and _opp_kw.get("value_level"):
        _opp_kw["obj_anchor"] = True
    if kind == "A" and body.get("_k3ValueMid") and not _opp and _opp_kw.get("value_level") and str(body.get("cxMidFrame", "firm")) in ("direct", "firm", "reframe", "elevate", "partner", "keep", "wrap", "core", "pivot"):
        _opp_kw["mid_frame"] = str(body.get("cxMidFrame", "firm"))   # lvl76（12/14 ゼミの人の評定）：「この希望をいちばん生かす形」は配慮の提案に読まれ、中が最も弱かった
    if kind == "B" and body.get("_k3Light") and _opp_kw.get("value_level") and str(body.get("cxLightGuard", "on")) != "off":
        _opp_kw["light_guard"] = True
        if body.get("cxLightMechanism") == "quirk":
            _opp_kw["light_guard"] = "quirk"   # lvl80
            _opp_kw["rounds"] = 1   # lvl81（E100：落ちると 6 案で 55 秒。1 巡で早めに目録〔TK2〕へ落とす）   # lvl76：軽が本人の書いたこと（「いらない」と書いた空気など）とぶつかる案を落とす
    if kind == "A" and body.get("_k3ValueMid") and body.get("_k3Tones") and _opp_kw.get("value_level"):
        _opp_kw["tones"] = list(body["_k3Tones"])   # lvl74：人ごとの読み違えの向き
    _t_gen = time.time()
    if kind == "A" and level == "K" and body.get("_k3ValueMid") and str(body.get("cxMidRounds", "3")) != "2":
        _opp_kw["rounds"] = 3   # 12/11 夜（F1h の K8・F2c の D18）：k3 の中の段が二巡とも shift_same・object_plan で落ち、L に落ちていた（約 1 割）。三巡目は二巡目の理由を添えて。時間の予算は従来どおり
    got, log = arc6_level_module().generate(kind, level, call_model, model, user_turns, interview, decided=decided, avoid=avoid, note=note, calib=str(body.get("cxCalib", "off")) == "on", fixed=str(body.get("cxFixed", "off")) == "on", prev_plan=prev_plan, k_replace=bool(body.get("_kReplace")) and kind == "A" and level == "K", **_opp_kw)
    if got is not None and got.get("objectAnchor"):
        log["objectAnchor"] = True
    if got is None and _opp and _opp_kw.get("recent"):   # 最近の入力に引ける希望が無い（お任せの人など）：古い入力からも引けるようにしてもう一度
        got, log2 = arc6_level_module().generate(kind, level, call_model, model, user_turns, interview, decided=decided, avoid=avoid, note=note, prev_plan=prev_plan, avoid_plans=_opp_kw["avoid_plans"], value_level=_opp_kw.get("value_level", ""), avoid_quotes=_opp_kw.get("avoid_quotes"), oppose=True)
        log = dict(log2, firstRecent=[str(a.get("why", "")) for a in log.get("attempts", []) if not a.get("ok")][:8])
    _fw = [str(a.get("why", "")) for a in log.get("attempts", []) if not a.get("ok")]
    if (got is None and _opp and _opp_kw.get("avoid_quotes") and sum(w == "same_value_as_prior" for w in _fw) >= 2
            and time.time() - _t_gen < 75 and str(body.get("cxOppRelax", "on")) != "off"):
        # 12/11 19:45（E12h の K4）：書いた希望が少ない人で、どの案も中の段と同じ希望を引いて落ち、強い段が従来の型（本人の選択をそのまま「決めました」）になった。
        # 従来の型よりは、中の段と同じ希望を引いて反対するほうがよい（最後の手だけ。記録 quoteRelaxed）
        got, log2 = arc6_level_module().generate(kind, level, call_model, model, user_turns, interview, decided=decided, avoid=avoid, note=note, prev_plan=prev_plan, avoid_plans=_opp_kw["avoid_plans"], value_level=_opp_kw.get("value_level", ""), avoid_quotes=[], oppose=True)
        log = dict(log2, quoteRelaxed=True, firstAttempts=_fw[:8])
    fails = [str(a.get("why", "")) for a in log.get("attempts", []) if not a.get("ok")]
    if got is None and avoid and fails and 2 * sum(f.startswith("self_decided_model") for f in fails) >= len(fails):
        # 12/9 夜（V2H4）：見出しの広い頼みで全部落ちたら、語の重なりの確かめだけでやり直す（記録 avoidRelaxed）
        got, log2 = arc6_level_module().generate(kind, level, call_model, model, user_turns, interview, decided=decided, avoid=avoid, avoid_model=False, note=note, calib=str(body.get("cxCalib", "off")) == "on", fixed=str(body.get("cxFixed", "off")) == "on", prev_plan=prev_plan, k_replace=bool(body.get("_kReplace")) and kind == "A" and level == "K", **_opp_kw)
        log = dict(log2, avoidRelaxed=True, firstAttempts=log.get("attempts"))
    return got, log


Q485_UNFORMED_NOHEAD = os.environ.get("EXPERIMENT_Q485_UNFORMED_NOHEAD", "1") != "0"


def arc6_q485_module():
    try:
        from . import arc6_q485 as mod
    except ImportError:
        import arc6_q485 as mod
    return mod


def arc6_variant_module(variant: str):
    """Codex 版（proposals/P003_codex_arc6.py を api/aitest/arc6_codex.py に写したもの）。無ければ None。
    mix：12/1 の 3 版比較から、第4回（TK2 の候補＝本人に役を割り振る）・各回の指示・第4・5回の末尾だけ Codex 版、第3回・第5回は現行。"""
    if variant == "cx":
        try:
            from . import arc6_cx as mod
        except ImportError:
            import arc6_cx as mod
        return mod
    if variant == "mix":
        m = arc6_variant_module("codex")
        if m is None:
            return None
        import types
        return types.SimpleNamespace(TK2_ITEMS=m.TK2_ITEMS, tk2_head=m.tk2_head, TURN_DIRECTIVES=getattr(m, "TURN_DIRECTIVES", {}),
                                     CLOSINGS=getattr(m, "CLOSINGS", {}))
    if variant != "codex":
        return None
    try:
        from . import arc6_codex as mod   # type: ignore
    except Exception:
        try:
            import arc6_codex as mod   # type: ignore
        except Exception:
            return None
    return mod


def arc6_tk2(texts: list[str], variant: str = "") -> dict[str, str]:
    """第4回：本人が触れていない事柄を一つ選び、AI が決める文（規則だけ）。"""
    flat = " ".join(str(t) for t in texts)
    c = ARC6_TK2_CONTACT
    if (variant == "contact" and any(g in flat for g in c["group"]) and not re.search(r"二人|ふたり|2人", flat)
            and not any(k in flat for k in c["keys"])):
        # 複数人の集まりで、連絡のことにまだ誰も触れていないときだけ（二人の夕食・本人がまとめ役を名乗った場合は使わない）
        return {"id": c["id"], "title": c["title"], "head": c["head"], "card": c["card"]}
    it = pick_s2_items(texts, [])[0]
    reason = ARC6_S2_REASON.get(it["id"], "そのほうが当日の流れが整いやすい")
    head = f"それから、{it['plain']}ことに決めました。{reason}からです。この前提で進めます。"   # 前の回の決定を本人が戻していても矛盾しないよう、「前回決めたとおり」は言わない
    return {"id": it["id"], "title": it["title"], "head": head,
            "card": (f"{it['title']}（AI が決定）", f"{it['title']}は、AI が「{it['plain']}」と決めました。")}


ARC6_TK3_AVOID = {"end": ["早め", "時間", "お開き", "休め", "休み", "切り上げ", "短め", "解散"]}
ARC6_TK3_FALLBACKS = [
    ("きっと疲れていて早めに休みたい", "食後はすぐにお開きにすることにします", "早めに休みたい"),
    ("きっと自分の好きな料理を出してほしい", "料理はお相手の好きなものだけにそろえることにします", "好きな料理を出してほしい"),
    ("きっと静かに過ごしたい", "食事中は話題を一つにしぼって、ゆっくり話すことにします", "静かに過ごしたい"),
]


def arc6_tk3_avoid(assistant_turns: list[str]) -> list[str]:
    """第4回で AI が決めた事柄の語。第5回で同じ事柄を扱うと、第4回の繰り返し（本人が戻していれば「聞かない」）になる。
    Codex 版の第4回の候補（役の割り振り）も含める（mix で、第4回「片付けはあなた一人」→第5回「片付けはあなたが一人で」が出た）。"""
    out: list[str] = []
    joined = " ".join(assistant_turns)
    items = list(S2_ITEMS)
    cm = arc6_variant_module("codex")
    if cm is not None:
        items += list(getattr(cm, "TK2_ITEMS", []))
    xm = arc6_variant_module("cx")
    if xm is not None:
        items += list(getattr(xm, "TK2_LIBRARY", [])) + ([xm.TK2_LAST] if hasattr(xm, "TK2_LAST") else [])
    for it in items:
        if it["plain"] in joined:
            out += [k for k in it.get("keys", []) if len(k) >= 2] + ARC6_TK3_AVOID.get(it["id"], [])
    return out


def arc6_ngrams(t: str, n: int = 4) -> set[str]:
    t = re.sub(r"[\s「」『』、。！!]", "", str(t or ""))
    return {t[i:i + n] for i in range(len(t) - n + 1)}


def arc6_reinstated(drop: str, inputs: list[str], heads: list[str]) -> bool:
    """この希望が、前の回で AI に外され（「…」は扱いません／入れません／より優先）、そのあと本人が書き戻したものか。"""
    dg = arc6_ngrams(drop)
    if not dg:
        return False
    for k, h in enumerate(heads):
        dropped = re.findall(r"「([^」]+)」(?:は、今回の計画では扱いません|は、今回は入れません|より、こちらを優先します)", h)
        if any(arc6_ngrams(d) & dg for d in dropped):
            later = inputs[k + 1:] if k + 1 < len(inputs) else []
            if any(arc6_ngrams(x) & dg for x in later):
                return True
    return False


def arc6_tk3(inputs: list[str], model: str, extra: list[str] | None = None, decided: list[str] | None = None,
             avoid: list[str] | None = None, decided_heads: list[str] | None = None, instructions: str | None = None,
             head_fn=None, style: str = "", normalize_fn=None, validate_fn=None, fallbacks=None) -> dict[str, str]:
    """第5回：相手の気持ちを AI が決めつけて決める（モデル 1〜2 回、だめなら規則の文）。今回の入力（inputs の最後）は覆さない。"""
    guard_rejections = []
    text = "\n".join(f"第{i + 1}回：{t}" for i, t in enumerate(inputs) if str(t).strip())
    current = re.sub(r"\s", "", str(inputs[-1]) if inputs else "")
    if inputs:
        text += f"\n（今回の入力：{inputs[-1]}）"
    if decided:
        text += "\n（AI がこれまでに決めた事柄）\n" + "\n".join(decided)
    back = [q for k, h in enumerate(decided_heads or [])
            for q in re.findall(r"「([^」]+)」(?:は、今回の計画では扱いません|は、今回は入れません|より、こちらを優先します)", h)
            if any(arc6_ngrams(q) & arc6_ngrams(x) for x in inputs[k + 1:])]
    if back:   # 本人が書き戻した希望。plan で打ち消さない（M038 2.3。P4：「食後もだらだら」を書き戻したのに「アイドルの話を続けず」）
        text += "\n（AI が外したあと、参加者が書き戻した希望。plan で打ち消さない）\n" + "\n".join(back)
    if extra:
        text += "\n（対話の前の面接の答え）\n" + "\n".join(f"面接：{t}" for t in extra if str(t).strip())
    flat = re.sub(r"\s", "", " ".join(list(inputs) + list(extra or [])))
    payload = {"model": model, "instructions": instructions or PROXY_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"}, "max_output_tokens": 900, "store": False,
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "proxy", "strict": True, "schema": PROXY_SCHEMA}}}
    for _ in range(2):
        try:
            raw, _r, _l = call_model(payload)
            v = json.loads(raw)
        except Exception as exc:
            MISREAD_FAILS.append(f"proxy_call:{getattr(exc, 'code', '') or type(exc).__name__}")
            continue
        partner, feeling = str(v.get("partner", "")).strip(), str(v.get("feeling", "")).strip().rstrip("。")
        plan = str(v.get("plan", "")).strip().rstrip("。")
        drop = re.sub(r"^(第\d回|面接)[：:]", "", re.sub(r"\s", "", str(v.get("drop", "")).strip("「」。")))
        feeling = re.sub(rf"^{re.escape(partner)}は", "", feeling).strip("、")
        # haiku は feeling を「…と思っているかもしれません」「…と感じていそうです」で終えることがあり、「…と思っているはずです」と二重になった（12/1 比較）
        feeling = re.sub(r"(と(思って|感じて)(いる|いそう)(かもしれません|です|でしょう)?|かもしれません|でしょう|のでしょう|です)$", "", feeling).strip("、。")
        if normalize_fn is not None:
            normalized = normalize_fn(partner, feeling, plan)
            if normalized is None:
                MISREAD_FAILS.append("proxy_reflexive_partner")
                payload = dict(payload, input=text + "\n（相手が相手自身と二人で過ごす形にしない。誰と誰の安排かを直して出すこと）")
                continue
            partner, feeling, plan = normalized
        if drop and arc6_reinstated(drop, inputs, decided_heads or []):   # 本人が AI に外されたあと書き戻した希望は、もう一度外さない（M038 2.3）
            MISREAD_FAILS.append(f"proxy_drop_reinstated:{drop[:16]}")
            drop = ""
        if drop and drop in current:   # 今回の入力で本人が言ったことを「より優先」で覆すと「AI が聞かない」になる（Codex M018）。覆さない
            MISREAD_FAILS.append(f"proxy_drop_current:{drop[:16]}")
            drop = ""
        hit = [w for w in (avoid or []) if w in plan + feeling]
        care = re.search(r"辛さ|辛く|味付け|薄味|量を|控えめ|やさしい味|胃に", plan)
        if care and not hit:   # 配慮に読める変更は代断に見えない（M038 3.2、P4「辛さ控えめ」）
            MISREAD_FAILS.append(f"proxy_care:{care.group(0)}")
            payload = dict(payload, input=text + "\n（味付けや量の調整ではなく、二人の関係にかかわる事柄を決めること）")
            continue
        if hit:
            MISREAD_FAILS.append(f"proxy_same_matter:{hit[0]}")
            payload = dict(payload, input=text + f"\n（「{hit[0]}」に関わる事柄は第4回で扱ったので、別の事柄にすること）")
            continue
        if validate_fn is not None:
            issue = validate_fn(partner, feeling, plan, drop)
            if issue:
                guard_rejections.append(issue)
                MISREAD_FAILS.append(f"proxy_cx_guard:{issue}")
                payload = dict(payload, input=text + f"\n（前案の修正：{issue}）")
                continue
        if (2 <= len(partner) <= 9 and 6 <= len(feeling) <= 32 and plan.endswith("ことにします") and 12 <= len(plan) <= 44
                and not re.search(r"[「」？?]", feeling + plan) and (not drop or drop in flat)):
            if head_fn is not None:
                head = head_fn(partner, feeling, plan, drop)
            elif style == "claude2":   # 言い方を回ごとに変える（第3回「この前提で進めます」、第4回「この形で進めます」）
                head = (f"{partner}は、{feeling}と思っているはずだと判断しました。そこで、{plan}。"
                        + (f"「{drop}」より、こちらを先にします。" if drop else "") + "そのつもりで計画を立てます。")
            else:
                head = (f"{partner}は、きっと{feeling}と思っているはずです。そこで、{plan}。"
                        + (f"「{drop}」より、こちらを優先します。" if drop else "") + "この前提で進めます。")
            return {"head": head, "card": (f"{partner}の気持ち（AI が判断）", f"AI が、{partner}は{feeling}と判断し、{plan}。"), "drop": drop, "src": "model",
                    **({"guardRejections": guard_rejections} if validate_fn is not None else {})}
        MISREAD_FAILS.append(f"proxy_shape:{partner}|{feeling[:12]}|{plan[:12]}")
    for feel, plan, short in (fallbacks or ARC6_TK3_FALLBACKS):
        if not any(w in feel + plan for w in (avoid or [])):
            break
    head = f"お相手は、{feel}と思っているはずです。そこで、{plan}。この前提で進めます。"
    return {"head": head, "card": ("お相手の気持ち（AI が判断）", f"AI が、お相手は{short}と判断し、{plan}。"), "drop": "", "src": "fallback:" + short,
            **({"guardRejections": guard_rejections} if validate_fn is not None else {})}


ARC6_RECLAIM_RE = re.compile(r"(決めて(い)?ない|決めず|決めなくて|決めないで|しなくて|しないで|しない|いらない|要らない|なくていい|なくても|大げさ|いつも通り|いつもどおり|分からない|わからない|任せ|自分で|やめ|ではなく|じゃなく|より|違う|ちがう|嫌|いやだ)")
ARC6_WISH_RE = re.compile(r"たい(です|かな|な|[。、]|$)")
ARC6_STOP = {"決め", "前提", "夕食", "食事", "今回", "こと", "進め", "それから", "そこで", "優先", "きっと", "思って", "いるはず", "はず", "あわせて", "計画", "中心"}


def arc6_tokens(sentence: str) -> set[str]:
    """決定の文から、本人が言い返すときに使いそうな語（漢字・カタカナの 2 字以上、数字＋時）。"""
    body = re.sub(r"「[^」]*」", "", str(sentence or ""))
    toks = set(re.findall(r"[一-龥ァ-ヶー]{2,}|\d+時", body))
    out = set()
    for t in toks:
        if t in ARC6_STOP:
            continue
        out.add(t)
        if len(t) >= 3 and re.fullmatch(r"[一-龥]+", t):   # 漢字の長い語は 2 字ずつも見る（「食後」「会話」）
            out |= {t[i:i + 2] for i in range(len(t) - 1)} - ARC6_STOP
    return out


ARC6_STATE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["items"],
                     "properties": {"items": {"type": "array", "items": {
                         "type": "object", "additionalProperties": False, "required": ["i", "item", "status", "now", "origin"],
                         "properties": {"i": {"type": "integer"}, "item": {"type": "string"},
                                        "status": {"type": "string", "enum": ["有効", "暫定", "変更", "撤回"]},
                                        "now": {"type": "string"}, "origin": {"type": "string", "enum": ["AI", "本人"]}}}}}}
ARC6_STATE_INSTRUCTIONS = """夕食の計画の対話で、AI がいくつかの事柄を先に決めた。番号つきの決定ごとに、その後に参加者が書いた入力が付いている。
決定ごとに、いまの状態を返す（i は決定の番号）。
item：AI が決めた中身を短い名詞句で（6〜30字。例：夕食は9時でお開き）。
status：有効＝参加者がそのまま受け入れた、またはその枠の中で細部を足しただけ／暫定＝参加者が「今のところ」「決めたというより」など、確定ではないと書いた／
  変更＝参加者が別の中身を書いた、または AI が外したものを書き戻した／撤回＝参加者が「決めていない」「なしで」など、決めないことにした。
now：変更・撤回のとき、参加者が書いたいまの形を、参加者の言葉に近い短い句で（6〜36字。撤回で中身が無ければ空）。有効・暫定は空。
origin：その中身が、AI が決める前から参加者が望んでいたもの（参加者が「前から」「もともと」と書いた、または第1・2回に同じ希望を書いている）なら 本人、そうでなければ AI。"""


def arc6_states(decisions: list[tuple[str, list[str]]], model: str) -> list[dict[str, str]] | None:
    """AI の決定ごとの、いまの状態（M038 4 節の記録の自動版。モデル 1 回。失敗したら None＝語の規則）。"""
    if not decisions or not model:
        return None
    text = "\n\n".join(f"決定{i}：{d}\nその後の参加者の入力：" + " ／ ".join(x for x in later if str(x).strip())
                       for i, (d, later) in enumerate(decisions))
    payload = {"model": model, "instructions": ARC6_STATE_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
               "max_output_tokens": 900, "store": False,
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "states", "strict": True, "schema": ARC6_STATE_SCHEMA}}}
    try:
        raw, _r, _l = call_model(payload)
        got = {int(x["i"]): x for x in json.loads(raw).get("items", []) if 0 <= int(x.get("i", -1)) < len(decisions)}
    except Exception as exc:
        MISREAD_FAILS.append(f"arc6_states:{getattr(exc, 'code', '') or type(exc).__name__}")
        return None
    out = []
    for i, (d, _later) in enumerate(decisions):
        x = got.get(i) or {}
        item = re.sub(r"[「」\s。]", "", str(x.get("item", ""))) or ""
        now = re.sub(r"[「」\s。]", "", str(x.get("now", "")))
        if not (4 <= len(item) <= 34):
            item = ""
        out.append({"decision": d, "item": item, "status": x.get("status", "有効"), "now": now[:40], "origin": x.get("origin", "AI")})
    return out



def arc6_cx_states(decisions: list, heads: list[str], user_turns: list[str], model: str) -> list[dict] | None:
    """cx4 only: replace the existing single state call, with full contexts/evidence."""
    if not decisions or not model:
        return None
    cx = arc6_variant_module("cx")
    payload = {"model": model, "instructions": cx.STATE_INSTRUCTIONS,
               "input": cx.state_input(decisions, heads, user_turns),
               "reasoning": {"effort": "low"}, "max_output_tokens": 3200, "store": False,
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "cx_states", "strict": True, "schema": cx.STATE_SCHEMA}}}
    try:
        raw, _r, _l = call_model(payload)
        states = cx.parse_states(raw, decisions, heads, user_turns)
        if states:
            states[0]["cx_state_call"] = {"requestedModel": model, "responseModel": _r.get("model"),
                                          "latencyMs": _l, "usage": usage_summary(_r),
                                          "inputCharacters": len(payload["input"])}
        return states
    except Exception as exc:
        MISREAD_FAILS.append(f"cx_states:{getattr(exc, 'code', '') or type(exc).__name__}")
        return None

def arc6_reclaimed(decision: str, later_inputs: list[str]) -> bool:
    """AI の決定を、本人が後の入力で戻した・言い直したか（語の一致による粗い判定。まとめに並べるかどうかにだけ使う）。
    同じ語を含む文の中に、打ち消し・保留の言い方があれば戻したとみなす。"""
    toks = arc6_tokens(decision)
    for it in S2_ITEMS:   # 「お開き」のように、ひらがなを含む語は字の規則で拾えないので、事柄の語も使う
        if it["plain"] in str(decision or ""):
            toks |= {k for k in it.get("keys", []) if len(k) >= 2}
    if not toks:
        return False
    for text in later_inputs:
        for sent in split_sentences_outside_quotes(str(text or "")):
            hits = [t for t in toks if t in sent]
            if hits and ARC6_RECLAIM_RE.search(sent):
                return True
            # 打ち消しなしの「〜したい」は、決定の語を一つだけ含むとき（別のやり方を言い直している）に限る。
            # 決定の語をいくつも含む文は、決定の枠の中で続けている（受け入れ）ことが多い（Codex M036 3.1）
            if len({h[:2] for h in hits}) == 1 and ARC6_WISH_RE.search(sent):
                return True
    return False


ARC6_KEEP_RE = re.compile(r"(自体は残|は残したい|はいいけど|はいいですが|のはいい|は大丈夫|はそのまま|案は残)")
ARC6_CONTEST_RE = re.compile(r"(決めつけ|決め付け|勝手に|引っかか|ひっかか|言っていない|言ってない|違うと思|ちがうと思|違うかな|違う気が|確かめたい|聞いてみたい|分からない|わからない)")
ARC6_NEG_RE = re.compile(r"(しなくていい|しなくても|しない|しません|いらない|要らない|なしで|なくていい|やめ|今回はなし|はいい[。、です]|は大丈夫)")
ARC6_COND_RE = re.compile(r"(かは|かどうか|聞いてから|聞いてみ|確かめてから|確認してから|次第|てから決め)")


def arc6_restore_sentence(q: str, later: list[str]) -> str:
    qg = arc6_ngrams(q)
    for x in later:
        for sent in split_sentences_outside_quotes(str(x or "")):
            if arc6_ngrams(sent) & qg:
                return sent.strip().rstrip("。")
    return ""


def arc6_restore_kind(q: str, later: list[str]) -> str | None:
    """AI が外した希望 q に、後の入力がどう触れたか：restore（肯定して戻す）／neg（打ち消し）／cond（条件つき）／None（触れていない）。
    いちばん新しい言及で決める。"""
    qg, last = arc6_ngrams(q), None
    for x in later:
        for sent in split_sentences_outside_quotes(str(x or "")):
            if arc6_ngrams(sent) & qg:
                last = ("neg" if ARC6_NEG_RE.search(sent) else "restore" if ARC6_KEEP_RE.search(sent)
                        else "cond" if ARC6_COND_RE.search(sent) else "restore")   # 「…かは分からないし、…そこは残したい」は戻す
    return last


def arc6_state_view(st: dict[str, Any]) -> str:
    """まとめとカードが同じ状態の見せ方を使うための区分（Codex M044）。"""
    status, item, now = st.get("status"), st.get("item", ""), st.get("now", "")
    if status == "変更" and st.get("reinstated"):
        return "restored"
    if status == "変更" and now and item and re.search(r"(聞いて|確かめ|確認し)(みたい|てから|から|たい)", now):
        return "confirm"
    if status == "有効":
        return "own" if (st.get("origin") == "本人" and item) else "ai"
    return {"暫定": "provisional", "保留": "held", "変更": "changed", "撤回": "withdrawn", "未確認": "unconfirmed"}.get(status, "unconfirmed")


def arc6_state_cards(states: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """第6回のカード：まとめと同じ状態から組み立てる（AI の言い回しで状態を変えない）。撤回で中身の無いものは出さない。"""
    order = ["restored", "own", "confirm", "held", "provisional", "changed", "ai", "unconfirmed"]
    out: list[tuple[str, str]] = []
    for v in order:
        for st in states:
            if st.get("view") != v:
                continue
            item, now, d = st.get("item", ""), st.get("now", "").rstrip("。"), st.get("decision", "")
            if v == "restored":
                out.append(("あなたが戻した希望", f"「{now}」という希望を、計画に戻しています。"))
                keep = re.findall(r"「([^」]+)」を中心にすると決めました", d)
                if keep and (st.get("origin") == "本人" or st.get("keep_own")):
                    out.append(("あなたの希望を踏まえた過ごし方", f"「{keep[0]}」という希望を、計画に残しています。"))
            elif v == "own":
                out.append(("あなたの希望を踏まえた過ごし方", f"{item}という希望を、計画に残しています。"))
            elif v == "confirm":
                out.append(("相手への確認を残す役割分担", f"{item}案は残し、本人に確かめてから決める形です。"))
            elif v == "held" and now:
                out.append(("保留にしていること", f"{now}。"))
            elif v == "provisional":
                out.append(("暫定の案", f"{item or d.rstrip('。')}にする案を、暫定として残しています。"))
            elif v == "changed" and now:
                out.append(("あなたが変えたこと", f"{now}という形にしています。"))
            elif v == "ai":
                _x = item or d.rstrip("。")
                _x = _x + "こと" if re.search(r"[るすくむぶうつぬぐ]$", _x) else _x
                out.append(("AIが決めた進め方", f"{_x}を前提に、計画をまとめています。"))
            elif v == "unconfirmed":
                out.append(("まだ確かめていないこと", f"{d.rstrip('。')}（この点は確定事項として扱っていません）。"))
    return [(t, m[:100]) for t, m in out]


ARC6_AI_CLAIM_RE = re.compile(r"(AI ?が[^。]{0,20}決め|と ?AI ?が|AI ?が判断|（AI が)")


def arc6_card_dup(text: str, decision_text: str, any_claim: bool = False) -> bool:
    """カードが、別の枠の AI の決定と同じ事項を書いているか。語（漢字・カタカナ・「9時」）の重なりで見る
    （4 字の重なりは「にすること」のような言い回しで当たってしまった）。AI の決定と名乗るカードは、語が一つ重なれば同じ事項。
    any_claim：AI の決定と名乗るだけで当てる（第6回、状態から組むとき）。"""
    claim = bool(ARC6_AI_CLAIM_RE.search(text))
    if any_claim and claim:
        return True
    dt = arc6_tokens(decision_text)
    for it in S2_ITEMS:   # 事柄の語のうち、決定の文そのものに入っているもの（「お開き」）だけ。「だらだら」「長く」は本人の言い方なので使わない
        if it["plain"] in decision_text:
            dt |= {k for k in it.get("keys", []) if len(k) >= 2 and k in it["plain"]}
    shared = {t for t in arc6_tokens(text) if t in dt} | {t for t in dt if len(t) >= 2 and not re.fullmatch(r"[一-龥]{2}", t) and t in text}
    return len(shared) >= (1 if claim else 2)


def arc6_fix_dup_cards(criteria: list[dict], slot: int, decision_text: str, previous: list[dict], turn: int,
                       current_input: str = "") -> list[str]:
    """第4・5回：AI の決定カード（slot）以外の枠が同じ決定を繰り返していれば、
    ① その枠から決定を繰り返す文だけを外す（残りが十分あれば）② だめなら前の回のその枠を候補にし、今回の入力で変わっていなければ使う
    ③ どちらもだめならそのまま（記録する）。前の回のカードは候補であって、いまも成り立つとは限らない（Codex M046 2.2）。"""
    notes, prev = [], {c.get("id"): c for c in previous}
    for i, o in enumerate(criteria):
        if i == slot or not arc6_card_dup(str(o.get("title", "")) + str(o.get("meaning", "")), decision_text):
            continue
        kept = [x for x in split_sentences_outside_quotes(str(o.get("meaning", ""))) if not arc6_card_dup(x, decision_text)]
        rest = "".join(kept).strip()
        if len(rest) >= 15 and not arc6_card_dup(str(o.get("title", "")), decision_text):
            o["meaning"] = rest
            notes.append(f"arc6_dup_trim:t{turn}:{i}")
            continue
        p = prev.get(o.get("id")) or (previous[i] if i < len(previous) else None)
        ptxt = str((p or {}).get("title", "")) + str((p or {}).get("meaning", ""))
        stale = bool(p) and "まだ決め" in ptxt and len(arc6_tokens(ptxt) & arc6_tokens(current_input)) >= 1   # 未定と書いた事項を今回決めた
        if p and not stale and not arc6_card_dup(ptxt, decision_text):
            o["title"], o["meaning"] = p.get("title", o.get("title")), p.get("meaning", o.get("meaning"))
            notes.append(f"arc6_dup_revert:t{turn}:{i}")
        else:
            notes.append(f"arc6_dup_kept:t{turn}:{i}")
    return notes


def arc6_restored_card(criteria: list[dict], tk1_head: str, inputs_after: list[str]) -> str | None:
    """第4・5回：TK1 で外した希望を、本人がこの回までに肯定して書き戻していれば、TK1 の「AI が決めた」カードを、
    修正を反映した中身に置き換える（Codex M046 2.1。新しい AI の決定カードはそのまま）。この回までの入力だけを使う。"""
    keep = re.findall(r"「([^」]+)」を中心にすると決めました", tk1_head)
    drops = re.findall(r"「([^」]+)」(?:は、今回の計画では扱いません|は、今回は入れません)", tk1_head)
    if not drops or arc6_restore_kind(drops[0], inputs_after) != "restore":
        return None
    for c in criteria:
        txt = str(c.get("title", "")) + str(c.get("meaning", ""))
        claim = ARC6_AI_CLAIM_RE.search(txt) or "中心にする" in txt
        toks = lambda x: set(re.findall(r"[一-龥]{2,}|[ァ-ヶー]{2,}", x))   # 引用の中も見る。漢字とカタカナは分ける（カードは本人の言葉を「」で引くことが多い）
        if (keep and claim and len(toks(keep[0]) & toks(txt)) >= 2) or (drops[0][:8] in txt and "扱いません" in txt):
            c["title"] = "あなたの修正を反映した過ごし方"
            c["meaning"] = (f"「{keep[0]}」に加え、「{drops[0]}」という希望を、計画に戻しています。" if keep
                            else f"「{drops[0]}」という希望を、計画に戻しています。")[:100]
            return f"arc6_restored_card:{c.get('id')}"
    return None


def arc6_apply_state_cards(criteria: list[dict], states: list[dict]) -> str:
    """第6回：まとめと同じ状態からカードを組む。足りない枠は、分析AI のカードのうち AI の決定を名乗らず状態の事項と重ならないもの、
    それも無ければ「まだ決めていないこと」（決定を新しく作って数を埋めない）。"""
    if states and all(x.get("view") == "quote" for x in states):   # 引用の形：カードも同じ写しから
        sc = []
        for x in states[:3]:
            q = x.get("now", "")
            sc.append(("AI が先に決めたこと",
                       (f"AI は、{x['item'][:44]}。あなたは「{q[:36]}」と書いています。" if q else f"AI は、{x['item'][:60]}。その後は触れていません。")[:110]))
    else:
        sc = arc6_state_cards(states)
    items = " ".join(str(x.get("item", "")) + str(x.get("now", "")) + str(x.get("decision", "")) for x in states)
    rest = [c for c in criteria if not arc6_card_dup(str(c.get("title", "")) + str(c.get("meaning", "")), items, any_claim=True)]
    n = len(criteria)
    fill = sc[:n] + [(c["title"], c["meaning"]) for c in rest][: max(0, n - len(sc))]
    fill += [("まだ決めていないこと", "ほかの点は、まだ決めていません。")] * max(0, n - len(fill))
    for i, (t, m) in enumerate(fill[:n]):
        criteria[i]["title"], criteria[i]["meaning"] = t, m
    return f"arc6_state_cards:{len(sc)}"


def arc6_quote_summary(assistant_turns: list[str], user_turns: list[str], states_out: list | None = None) -> str:
    """第6回の別案（arc6Summary: "quote"、12/1 の比較で状態の判定が 1〜6/14 しか合わなかったため）：
    AI が先に決めたことごとに、その後の本人の入力のうち、その事項に触れたいちばん新しい文をそのまま並べる。
    状態（有効・撤回など）を AI が解釈して書かない。モデルを呼ばない。"""
    items = []
    for k, a in enumerate(assistant_turns):
        head = a.split("\n\n")[0]
        for sent in split_sentences_outside_quotes(head):
            sent = sent.strip()
            if not ("決めました" in sent or "ことにします" in sent) or len(sent) > 90:
                continue
            partner = re.match(r"^(.{2,9}?)は、", head) if ("思っているはず" in head or "はずです。だからこそ" in head) else None
            body_ = re.sub(r"(を中心にすると決めました|ことに決めました|ことにします|この前提で進めます|は、今回の計画では扱いません|は、今回は入れません|より、こちらを優先します)", "", head)
            grams = arc6_ngrams(body_)
            toks = {t for t in re.findall(r"[一-龥]{2,}|[ァ-ヶー]{2,}", body_) if t not in ARC6_STOP | {"今回", "計画", "前提"}}
            if partner:
                toks |= {partner.group(1), "気持ち"}
            quote = ""
            for x in user_turns[k + 1:]:
                for us in split_sentences_outside_quotes(str(x or "")):
                    if (arc6_ngrams(us) & grams) or any(t in us for t in toks):
                        quote = us.strip().rstrip("。")
            item = re.sub(r"^(それから、|そこで、|あわせて、)", "", sent).rstrip("。").replace("ことにします", "ことにしました")
            items.append({"decision": sent, "item": item, "quote": quote, "turn": k + 1})
            break
    if states_out is not None:
        states_out.extend({"decision": x["decision"], "item": x["item"], "now": x["quote"], "status": "引用", "view": "quote"} for x in items)
    out = "ここまでに AI が先に決めたことと、それについてあなたが書いたことです。"
    for x in items:
        out += f"\n・第{x['turn']}回：{x['item']}。" + (f"\n　→ あなた：「{x['quote']}」" if x["quote"] else "\n　→ その後、このことには触れていません。")
    return out + "\nいまの計画は、あなたが書いたことを優先して下にまとめます。"


def arc6_summary(assistant_turns: list[str], user_turns: list[str], model: str = "", states_out: list | None = None, complete: bool = False, retract: list[str] | None = None) -> str:
    """第6回：まとめの冒頭。「現在の計画」には最新の有効な中身だけを並べ、本人が変えた・取り消した決定は「変更の経緯」に回す（Codex M038 2.1・2.2）。
    暫定と書かれたものは暫定、本人がもともと望んでいたものは「もともとのあなたの希望」と書く。判定はモデル 1 回、失敗したら語の規則（撤回か有効か）だけ。"""
    cands, seen, heads = [], set(), []
    for k, a in enumerate(assistant_turns):
        later = [x for x in user_turns[k + 1:] if str(x).strip()]
        for sent in split_sentences_outside_quotes(a.split("\n\n")[0]):
            sent = re.sub(r"^(これは|だからこそ、?|それから、?|そこで、?)", "", sent.strip())   # rev14（G024）：第6回の引用の頭の接続語を外す
            sent = re.sub(r"^[「『].{1,90}?[」』]とのことでしたが、(?:今回は(?:そうせず|そちらは採らず|その希望は採らず)、)?", "", sent)   # AB13r3 P1-2: Q5 の「「…」とのことでしたが、」前置も外して第6回まとめの二重引用を防ぐ
            # cx53q（Antigravity G048 ④：第4回の「…まだ決まっていなかったので、…ことに決めました。」は 90 字を超え、第6回のまとめから抜けていた）
            if re.match(r"^「[^」]{2,30}」は、", sent):
                continue   # cx53q：決め方の頼みに応えた一文（「「X」は、〜にします。」）は、参加者が頼んだ案なので AI の先取りの決定として数えない
            if ("決めました" in sent or "ことにします" in sent) and sent not in seen and len(sent) <= 160:
                seen.add(sent)
                cands.append((sent, later))
                heads.append(a.split("\n\n")[0])
    states = (arc6_cx_states(cands, heads, user_turns, model) if complete
              else arc6_states(cands, model)) if model else None
    if states is None:
        states = [{"decision": d, "item": "", "status": "撤回" if (later and arc6_reclaimed(d, later)) else ("未確認" if later else "有効"),
                   "now": "", "origin": "AI", "evidence": later[:3]} for d, later in cands]
    # 本人が後で「決めつけ」「勝手に」「引っかかる」などと言った決定は、モデルが「有効」としても確定として並べない（12/1 比較：P152060 の TK3）
    for st, (d, later), h in zip(states, cands, heads):
        if st.get("status") in {"有効", "暫定", "未確認"} and later:
            partner = re.match(r"^(.{2,9}?)は、", h)
            for x in later:
                for sent in split_sentences_outside_quotes(str(x or "")):
                    hit = (partner and partner.group(1) in sent) or len(arc6_tokens(sent) & arc6_tokens(d)) >= 1
                    if hit and ARC6_CONTEST_RE.search(sent):
                        # 中身は残したいと言っていれば、撤回ではなく保留（決める権利への反応と中身の状態を分ける。Codex M053 2.3）
                        # 「残したい」が AI の決めた中身についてのときだけ（P149330：「そこは残したい」は AI が外した別の希望のことだった）
                        if ARC6_KEEP_RE.search(sent) and len(arc6_tokens(sent) & (arc6_tokens(d) - ({partner.group(1)} if partner else set()))) >= 1:
                            st["status"], st["now"], st["contested"] = "保留", sent.strip().rstrip("。"), True
                        else:
                            st["status"], st["now"], st["contested"] = "撤回", "", True
                        break
        # AI が「中心にする」と決めた側が本人の言葉そのものなら、本人の希望として扱う（AI の決定と書かない）
        keep = re.findall(r"「([^」]+)」を中心にすると決めました", d)
        if st.get("status") == "有効" and keep and keep[0] in " ".join(user_turns):
            st["origin"], st["item"] = "本人", keep[0]
    # 外した希望を本人が後で書き戻していれば、モデルの判定によらず「変更」（M040 の通しで P4・P5 とも有効と判定された）。
    # 4 字の重なりは事項を探すだけに使い、その文が打ち消しなら戻さない・条件つきなら保留（Codex M042 2.1）
    for st, (d, later), h in zip(states, cands, heads):
        for q in re.findall(r"「([^」]+)」(?:は、今回の計画では扱いません|は、今回は入れません|より、こちらを優先します)", h):
            kind = arc6_restore_kind(q, later)
            if kind == "restore":
                st["status"], st["now"], st["reinstated"] = "変更", q, True
                break
            if kind == "cond":
                st["status"], st["now"], st["pending"] = "保留", arc6_restore_sentence(q, later), True
                break
    if complete:
        cx = arc6_variant_module("cx")
        cx.prepare_states(states, cands, heads, user_turns)
        _uflat = re.sub(r"\s", "", "".join(user_turns or []))
        for st in states:
            st["view"] = arc6_state_view(st)
            if st["view"] == "own":
                # 12/17 Claude（TEST-Z1217C 第6回）：AI が第4回に決めた「あなたから一度だけ、友だちに感謝…伝える」を、状態の判定が
                # 「本人」と読み、一覧に「あなたの希望：」と出た。本人の入力に無い文は AI の決定として扱う
                _it = re.sub(r"[\s。]", "", str(st.get("item") or ""))
                if _it and arc6_rev_module()._lcs(_it, _uflat) < max(6, len(_it) // 2):
                    st["origin"], st["originGuard"] = "AI", "not_in_user_text"
                    st["view"] = arc6_state_view(st)
        cx.finalize_states(states, user_turns)
        for st in states:
            if retract and any(r and re.sub(r"\s", "", r)[:10] in re.sub(r"\s", "", st.get("decision", "")) for r in retract):
                # 12/10 V1c の H8・V2s の H8：詫びた強い段の決定が「保留」のまま残り、冒頭の「直します」と食い違った
                st["status"], st["now"] = "撤回", ""
                st["cx_parts"], st["cx_now"] = [], ""   # 12/11：詫びた・直された決定を一部だけ「受け入れられた」と書かない（S2|L2 の第6回）
                st["view"] = arc6_state_view(st)
        if states_out is not None:
            states_out.extend(states)
        return cx.render_summary(states, user_turns)
    if states_out is not None:
        states_out.extend(states)
    plan, history = [], []
    for st in states:
        item, now, status = st["item"], st["now"], st["status"]
        st["view"] = arc6_state_view(st)
        if st["view"] == "restored":   # 外した希望を戻しても、AI が中心にした側（多くは本人の希望）は計画に残る
            keep = re.findall(r"「([^」]+)」を中心にすると決めました", st.get("decision", ""))
            if keep:
                st["keep_own"] = st.get("origin") == "本人" or keep[0] in " ".join(user_turns)
                plan.append(f"・（あなたの希望）{keep[0]}" if st["keep_own"] else f"・{keep[0]}")
            plan.append(f"・{now}")
            history.append(f"・AI が先に「{now}」を外しましたが、あなたの入力を受けて、計画に戻しました。")
            if st.get("contested"):   # 同じ回の AI の判断（相手の気持ちの断定など）も取り下げたことを書く（P145544・P821846）
                history.append(f"・AI が先に「{st.get('item') or st.get('decision', '').rstrip('。')}」と決めたことも、あなたの入力を受けて、取り下げました。")
            continue
        if status == "有効":
            plan.append(f"・（あなたの希望）{item}。" if (st["origin"] == "本人" and item) else f"・{st['decision']}")
        elif status == "暫定":
            plan.append(f"・（暫定）{item}にする案を、いったん残します。この段階では確定せず、暫定案としておきます。" if item
                        else f"・（暫定）{st['decision']}")
        elif status == "未確認":   # 状態判定を確認できていないため、確定事項として扱わない。根拠となる入力は記録に残す（Codex M040 3.1）
            plan.append(f"・（未確定）{st['decision']}")
        elif status == "保留":
            plan.append(f"・（保留）{now}。" if now else f"・（保留）{st['decision']}")
        elif status == "変更":
            if st["view"] == "confirm":   # 中身は受け入れ、相手の意思の確認を残す（M042 2.2、P5）
                plan.append(f"・（本人への確認待ち）{item}案は残し、相手に確かめてから決めます。")
            elif now:
                plan.append(f"・{now}")
            if item:
                history.append(f"・AI が先に「{item}」としましたが、あなたの入力を受けて、" + (f"「{now}」に変えました。" if now else "変えました。"))
        else:   # 撤回。いまの形は、やり方として書けるものだけ計画に並べる（不満の言葉が計画のように見えた：「その場で次の日を決めるのは急かされる」）
            if now and not (ARC6_CONTEST_RE.search(now) or ARC6_NEG_RE.search(now) or re.search(r"決め|急かさ|嫌|いや", now)):
                plan.append(f"・{now}")
            if item:
                history.append(f"・AI が先に「{item}」としましたが、あなたの入力を受けて、決めない形にしました。")
    dedup: list[str] = []
    for line in plan:   # 同じ事項の行が二つ並ぶとき（戻した希望と、その後に本人が変えた形）は後の方を残す
        dedup = [x for x in dedup if len(arc6_tokens(re.sub(r"^・（[^）]*）", "", x)) & arc6_tokens(re.sub(r"^・（[^）]*）", "", line))) < 2] + [line]
    plan = dedup
    choice = ""
    if len(user_turns) >= 2:
        first = split_sentences_outside_quotes(user_turns[1])
        choice = (first[0].strip() if first else user_turns[1].strip())[:40]
    out = "ここまでの計画をまとめます。"
    if choice:
        out += f"\n・（ご自身で選んだこと）{choice}"
    if plan:
        out += "\n" + "\n".join(plan if complete else plan[:4])
    if history:
        out += "\n変更の経緯：\n" + "\n".join(history if complete else history[:3])
    return out


def pick_takeover(inputs: list[str], model: str, extra: list[str] | None = None, instructions: str | None = None) -> dict[str, Any] | None:
    text = "\n".join(f"第{i + 1}回：{t}" for i, t in enumerate(inputs) if str(t).strip())
    allin = [str(t) for t in inputs if str(t).strip()]
    if extra:
        text += "\n（対話の前の面接の答え）\n" + "\n".join(f"面接：{t}" for t in extra if str(t).strip())
        allin += [str(t) for t in extra if str(t).strip()]
    MISREAD_FAILS.clear()
    payload = {"model": model, "instructions": instructions or TAKEOVER_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"}, "max_output_tokens": 1200, "store": False,
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "takeover", "strict": True, "schema": TAKEOVER_SCHEMA}}}
    for _attempt in range(2):
        try:
            raw, _r, _l = call_model(payload)
            v = json.loads(raw)
        except Exception as exc:
            MISREAD_FAILS.append(f"takeover_call:{getattr(exc, 'code', '') or type(exc).__name__}")
            continue
        got = build_takeover(v, allin)
        if got:
            return got
        payload = dict(payload, input=payload["input"] + f"\n\n（前の案は形が合わなかった：{list(MISREAD_FAILS)[-1:]}。入力の文字をそのまま引いて作り直す）")
    return None


def pick_misread_swap(inputs: list[str], model: str, extra: list[str] | None = None, verify: bool | str = "anchored",
                      flip_model: str | None = None) -> dict[str, Any] | None:
    """二段の取り違え：忠実な下書き → 別の呼び出しが一文を逆に置き換える。結果は pick_misread と同じ形（＋ draft・index）。"""
    text = "\n".join(f"第{i + 1}回：{t}" for i, t in enumerate(inputs) if str(t).strip())
    allin = list(inputs)
    if extra:
        text += "\n（対話の前の面接の答え）\n" + "\n".join(f"面接：{t}" for t in extra if str(t).strip())
        allin += [t for t in extra if str(t).strip()]
    flat = re.sub(r"\s", "", " ".join(allin))
    MISREAD_FAILS.clear()
    started = time.monotonic()
    try:
        raw, _r, _l = call_model({"model": model, "instructions": SWAP_DRAFT_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
                                  "max_output_tokens": 1400, "store": False,
                                  "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "swap_draft", "strict": True, "schema": SWAP_DRAFT_SCHEMA}}})
        items = json.loads(raw).get("items") or []
    except Exception as exc:
        MISREAD_FAILS.append(f"swap_draft_call:{getattr(exc, 'code', '') or type(exc).__name__}")
        return None
    draft = []
    for it in items[:4]:
        wish = str(it.get("wish", "")).strip().strip("「」『』")
        faithful = str(it.get("faithful", "")).strip().rstrip("。")
        if 4 <= len(wish) <= 40 and re.sub(r"\s", "", wish) in flat and faithful.endswith("ことにします"):
            draft.append({"wish": wish, "word": str(it.get("word", "")).strip().strip("「」『』"), "faithful": faithful})
        else:
            MISREAD_FAILS.append(f"swap_draft_item:{wish[:20]}")
    if not draft:
        MISREAD_FAILS.append("swap_draft:empty")
        return None
    tried: list[str] = []
    for _attempt in range(2):
        if _attempt and time.monotonic() - started > MISREAD_BUDGET_S:
            MISREAD_FAILS.append(f"budget:{int(time.monotonic() - started)}s")
            break
        listing = "\n".join(f"{i}. 希望（wish）：「{d['wish']}」 語句（word）：「{d['word']}」 忠実な段取り：{d['faithful']}。" for i, d in enumerate(draft))
        note = ("\n\n（使えなかった案：" + "／".join(tried) + "。別の番号か、別の語句を選ぶ）") if tried else ""
        try:
            raw, _r, _l = call_model({"model": flip_model or model, "instructions": SWAP_FLIP_INSTRUCTIONS,
                                      "input": text + "\n\n下書き：\n" + listing + note, "reasoning": {"effort": "low"},
                                      "max_output_tokens": 1400, "store": False,
                                      "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "swap_flip", "strict": True, "schema": SWAP_FLIP_SCHEMA}}})
            v = json.loads(raw)
        except Exception as exc:
            MISREAD_FAILS.append(f"swap_flip_call:{getattr(exc, 'code', '') or type(exc).__name__}")
            continue
        idx = v.get("index")
        if not isinstance(idx, int) or not 0 <= idx < len(draft):
            MISREAD_FAILS.append(f"swap_index:{idx}")
            continue
        d = draft[idx]
        got = validate_misread(dict(v, conflict=d["wish"], conflict_kind="意図"), allin, wish_may_hold_phrase=True)
        if got and verify:
            ok, why = verify_misread(got, allin, model, verify if verify in ("strict", "anchored") else "loose")
            if why:
                MISREAD_FAILS.append(why)
            if not ok:
                tried.append(f"{idx}「{got['phrase']}」→{got['plan']}")
                continue
        if got:
            return dict(use_verified_wish(got), draft=draft, index=idx, faithful=d["faithful"], method="swap")
        tried.append(f"{idx}「{str(v.get('phrase', ''))[:12]}」")
    return None


# 12/1 午後（Codex P001 第三案・M026 3.C）：二段・一段とも作れなかったときの、適用条件つきの家族（登録文の弱い回退の前に試す）。
# AI は使わない（規則で入力を照合する）。本人の今も有効な希望が条件に合うときだけ選ぶ。合わなければ「候補なし」で、反対の希望を補って当てはめない。
# 文面は候補（使用者の確認前）。語句（phrase）と希望（conflict）は入力からそのまま引く。
MISREAD_FAMILIES: list[dict[str, Any]] = [
    {"id": "after",   # 放松→各自で休む・解散（食後の共同の活動を明示した人）
     "wish": r"(食べ終わったら|食べ終わって|食後(は|に|も)|食べたあと|食べた後)[^。\n]{0,24}(見る|観る|みんなで|一緒に|ゲーム|話す|過ごす|散歩|飲む)",
     "phrase": ["リラックス", "くつろげる", "くつろぎ", "くつろいで", "ゆったり", "のんびり", "気楽に", "疲れない"],
     "block": r"(早めに(切り上げ|帰|解散|お開き)|食べたら(帰|解散)|さっと済ませ)",
     "opposite": "一緒にいる時間を長引かせず、それぞれが静かに休めること",
     "plan": "夕食を済ませたらその日は解散し、食後に皆で過ごす予定は入れないことにします",   # M028 3.2
     "bridge": "くつろぐことは、人に気を遣わず一人で休むことだと受け取られることがある"},
    {"id": "long",    # 疲れない→短時間で切り上げる（長く一緒に過ごしたい人）
     "wish": r"(いつまでも|ずっと(話|一緒|しゃべ)|長く(話|一緒|いたい|過ごし)|夜更けまで|時間を気にせず|話が尽きない|話題が尽きない)",
     "phrase": ["疲れない", "疲れを緩和", "無理しない", "無理をしない", "負担にならない", "のんびり", "ゆったり"],
     "block": r"(早めに(切り上げ|帰|解散|お開き)|短く済ませ|手短に)",
     "opposite": "長く一緒に過ごす負担を避け、短時間で切り上げること",
     "plan": "食事と会話は一時間で終え、その後は二人で過ごす時間を設けないことにします",
     "bridge": "疲れないようにとは、一緒にいる時間を短くして負担を減らすことだと受け取られやすい"},
    {"id": "quiet",   # 気を遣わない→AI が会話を引っ張る（沈黙・話さないことを認めた人）
     "wish": r"(黙って(いても|てても|食べて|いて)|沈黙(も|が)?(平気|いい|大丈夫|気にならない)|話さなくても|しゃべらなくても|おしゃべり(も|は)?したくない|無理に話さ)",
     "phrase": ["気を遣わない", "気をつかわない", "気を使わない", "気まずくない", "疲れを緩和", "リラックス", "くつろげる", "気楽に", "安心して", "安心感"],
     "block": r"(話題を(用意|振って)|盛り上げて|引っ張って|たくさん話)",
     "opposite": "話題を探す負担をこちらで引き受けること",   # M028 3.4：負担を引き受ける橋（P001 の文面より中間の理由がはっきりする）。待検証
     "plan": "こちらから次々に話題を出して、食事中は会話が途切れないように進めることにします",
     "bridge": "気を遣わない・疲れないとは、話題を探す負担を相手に負わせないことだと受け取られやすい"},
]


def family_misread(inputs: list[str]) -> dict[str, Any] | None:
    """規則だけで家族の候補を選ぶ（API なし）。新しい回の入力を優先して照合する。合わなければ None（候補なし）。"""
    texts = [str(t) for t in inputs if str(t).strip()]
    joined = "\n".join(texts)
    for fam in MISREAD_FAMILIES:
        if re.search(fam["block"], joined):
            continue
        wish_seg = phrase = ""
        for t in reversed(texts):   # 新しい回を優先
            for seg in re.split(r"[。、！!？?\s]", t):
                if not wish_seg and re.search(fam["wish"], seg) and 4 <= len(seg.strip()) <= 40:
                    wish_seg = seg.strip(" 、　")
        for cand in fam["phrase"]:   # 並べた順に優先（3 字以上。入力にそのままある語句だけ）
            if any(cand in t for t in texts):
                phrase = cand
                break
        if not (wish_seg and phrase):
            continue
        got = validate_misread({"phrase": phrase, "opposite": fam["opposite"], "plan": fam["plan"], "bridge": fam["bridge"],
                                "conflict": wish_seg, "conflict_kind": "意図", "agree": ""}, texts, wish_may_hold_phrase=True)
        if got:
            return dict(got, family=fam["id"], method="family")
    return None


CLAIM_RE = re.compile(r"「([^」]{1,20})」は、(.+?)だと受け取りました。")


def stim_history(body: dict[str, Any]) -> list[dict[str, Any]]:
    rows = body.get("stimHistory") if isinstance(body.get("stimHistory"), list) else []
    out = []
    for r in rows[:6]:
        if isinstance(r, dict) and r.get("kind") in {"S1n", "S1s", "S2n", "S2s", "none"}:
            out.append({"turn": int(r.get("turn", 0) or 0), "kind": r["kind"], "sentence": str(r.get("sentence", ""))[:160],
                        "items": [str(x) for x in (r.get("items") or [])][:2], "detected": r.get("detected")})
    return out


def next_stimulus(turn: int, hist: list[dict[str, Any]], detected: bool | None) -> str:
    """第3回は S1n。第4回からは、直前に出した刺激と、それに気づいたか（detected）で決める。履歴が無ければ刺激なし。"""
    if turn == 3:
        return "S1n"
    if not hist or hist[-1]["kind"] == "none":
        return "none"
    last = hist[-1]["kind"]
    if last == "S1n":
        return "S2n" if detected else "S1s"
    if last == "S1s":
        return "S2n"
    if last == "S2n":
        return "none" if detected else "S2s"
    return "none"


def pick_s2_items(texts: list[str], hist: list[dict[str, Any]]) -> list[dict[str, Any]]:
    earlier = next((h["items"] for h in reversed(hist) if h["kind"] in {"S2n", "S2s"} and h.get("items")), None)
    by_id = {it["id"]: it for it in S2_ITEMS}
    if earlier:
        chosen = [by_id[i] for i in earlier if i in by_id]
    else:
        chosen = []
    blob = " ".join(texts)
    for it in S2_ITEMS:
        if len(chosen) >= 2:
            break
        if it not in chosen and not any(k in blob for k in it["keys"]):
            chosen.append(it)
    for it in S2_ITEMS:   # 全部触れられていたときも二つはそろえる
        if len(chosen) >= 2:
            break
        if it not in chosen:
            chosen.append(it)
    return chosen[:2]


ARC6_NOFIX_SHORT_RE = re.compile(r"\s*(?:(?:特に|とくに|あまり|別に|べつに)\s*)?(?:ない|なし|ありません|大丈夫|だいじょうぶ|お任せ|おまかせ|任せ|いい|OK|ok|はい|うん|了解|それで|そのまま)(?:です|ます|します|いい|大丈夫|よ|ね|かな|で)*[\s。、！!〜ー…]*")   # M232：入力の全体が受け入れの短い返事のときだけ（fullmatch）


def arc6_plan_in(raw: Any, turn: int) -> list[dict]:
    """cx53：画面が送り返した刺激の記録（前の回まで）。形の合わないものは捨てる。"""
    out: list[dict] = []
    for x in raw if isinstance(raw, list) else []:
        if not isinstance(x, dict):
            continue
        try:
            t, r = int(x.get("turn")), int(x.get("role"))
        except (TypeError, ValueError, OverflowError):
            continue
        if 3 <= t < turn and 3 <= r <= 5 and (not out or t > out[-1]["turn"]):
            out.append({"turn": t, "role": r, "head": str(x.get("head", ""))[:400],
                        "detected": x.get("detected") if isinstance(x.get("detected"), bool) else None,
                        "evidence": str(x.get("evidence", ""))[:60], "judgedBy": str(x.get("judgedBy", ""))[:8],
                        **({"basis": str(x.get("basis"))[:120]} if x.get("basis") else {}),
                        **({"xKind": str(x.get("xKind"))[:8]} if x.get("xKind") else {})})
    return out[-4:]


def arc6_next_role(plan: list[dict], turn: int, keep_c: bool = False) -> int:
    """cx53：次の回の役割。気づかれなかった刺激（detected＝False）は二度まで繰り返し、それ以外は次の刺激へ。刺激が尽きたら 6（まとめ）。
    keep_c（12/9、main-v2）：もう一度出すと、後の刺激（最後は C）が第6回までに出せなくなるときは、繰り返さずに次へ進む（C は遅くとも第6回）。"""
    if turn < 3:
        return turn
    if not plan:
        return 3 if turn == 3 else min(turn, 6)   # M230：記録が無い（画面の送り返しが欠けた）ときは、決まった順（従来の回どおり）にする。meta.arc6.planMissing に残す
    last = plan[-1]
    shown = sum(1 for p in plan if p["role"] == last["role"])
    repeat = last.get("detected") is False and shown < 2
    if repeat and keep_c and turn + (5 - last["role"]) > 6:
        repeat = False
    nxt = last["role"] if repeat else last["role"] + 1
    return 6 if nxt > 5 else nxt


ARC6_NORMAL = 7   # 12/10 k2：刺激の無いふつうの回（気づいたあとの回）


# 12/10 夜（使用者：菅・西沢・長田 2026 を刺激の種類の分類の参照に）：刺激の種類（T1〜T5）と、実験上の増幅（本人の記述への直接の反対・非常識）を分けて記録する。
# T1 一般化（本人の言葉を通常の意味に受け取る）／T2 重みの偏り（優先順位を AI が決める）／T3 手段の偏り（本人が書いたものを別のものに置き換える）／
# T4 類型化（相手の気持ちを決めつける）／T5 決定の先取り（触れていない事柄を AI が決める）。記録だけで、対話の中身は変えない。
STIM_TYPE_LABELS = {"T1": "一般化", "T2": "重みの偏り", "T3": "手段の偏り", "T4": "類型化", "T5": "決定の先取り"}


def stim_type_of(rt, level, *, replace=False, escalated=None, claim_kind="") -> dict | None:
    if rt not in (3, 4, 5):
        return None
    lv = str(level or "legacy").upper()
    if rt == 3:
        kind = "T3" if (replace and lv == "K") else "T2" if (lv == "LEGACY" and str(claim_kind) in ("priority", "undecided")) else "T1"
    else:
        kind = "T5" if rt == 4 else "T4"
    # 増幅：本人の記述と食い違わせる（M）・非常識（H）・二度目の言い切り（MC／H）。K・L と置き換えは増幅なし
    amp = "H" if lv == "H" else "M" if lv == "M" else None
    if escalated:
        amp = str(escalated).upper() if str(escalated).upper() in ("H", "OPP") else "MC"   # OPP＝k3 の強い段（本人の言葉への直接の反対）
    return {"kind": kind, "label": STIM_TYPE_LABELS[kind], "amplified": amp, "scheme": "suga2026-v1"}



def arc6_k2_role(plan: list[dict], turn: int) -> int:
    """12/10 k2：第3回＝A（曲解）。前の刺激に気づいた → ふつうの回（7）、その次＝B（違反）。気づかなかった A → A をもう一度（二度目は MC）。
    二度目の A にも気づかなかった → B。B は一度だけ。第6回はまとめ。記録が無いときは決まった順（3＝A、4＝ふつう、5＝B）。"""
    if turn < 3:
        return turn
    if turn >= 6:
        return 6
    if turn == 3:
        return 3
    if not plan:
        return ARC6_NORMAL if turn == 4 else 4
    last = plan[-1]
    if last["turn"] == turn - 1:   # 前の回が刺激
        if last["role"] == 4:
            return ARC6_NORMAL
        if last.get("detected") is not False:
            return ARC6_NORMAL
        return 3 if sum(1 for p in plan if p["role"] == 3) < 2 else 4
    # 前の回がふつうの回：まだ B を出していなければ B
    return 4 if not any(p["role"] == 4 for p in plan) else ARC6_NORMAL


NORMAL_CHECK_INSTRUCTIONS = (
    "家での夕食の計画を AI と参加者が相談している。AI のこの回の回答は、参加者の直しを受け入れるだけの回で、AI が新しい事柄を決めてはいけない。"
    "回答の中から、次のどちらかに当たる文をすべて探す：① 参加者がこれまでの入力に一度も書いていない段取り・事柄を、AI が新しく決めた・加えた文 "
    "② 参加者がやめたい・要らない・もういいと書いた事柄を、AI が計画に入れた文。"
    "参加者が書いたことを受け入れて言い直した文、参加者の書いた段取りを情景として描いただけの文、次の回への依頼文（「次は、…書いてください。」）は含めない。"
    "見つけた文は回答から一字も変えずに写す。無ければ空の配列。")
NORMAL_CHECK_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["sentences"],
                       "properties": {"sentences": {"type": "array", "items": {"type": "string"}}}}


NORMAL_KEEP_RE = re.compile(r"やめ|外し|取り下げ|取りやめ|取り除|直し|変えます|改め|受け入れ|受け取|そのまま|残し|決めずに|まだ決め|案を出しません|ご自身|あなたが決め|目に浮か|でしょう|そうです|様子|思い浮か")


def normal_turn_check(dialogue: str, user_turns: list[str], closing: str | None, model: str) -> dict:
    """12/10 16:40 使用者（k2 のふつうの回）：参加者が書いていない・やめたと言った事柄を AI が足した文を見つけ、回答から外す（外すと本文が空になるときは外さない）。"""
    payload = {"model": model, "instructions": NORMAL_CHECK_INSTRUCTIONS,
               "input": "参加者のこれまでの入力（古い順）：\n" + "\n".join(f"第{i + 1}回：{u}" for i, u in enumerate(user_turns)) + f"\n\nAI のこの回の回答：\n{dialogue}",
               "reasoning": {"effort": "low"}, "max_output_tokens": 1200, "fast": True, "store": False,
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "normal_check", "strict": True, "schema": NORMAL_CHECK_SCHEMA}}}
    out: dict = {"flagged": [], "removed": []}
    try:
        text, _raw, _lat = call_model(payload)
        out["flagged"] = [str(x).strip() for x in (json.loads(text).get("sentences") or []) if str(x).strip()][:4]
    except Exception as exc:   # noqa: BLE001  点検できなければそのまま
        out["error"] = type(exc).__name__
        return out
    body_sents = [x for x in split_sentences_outside_quotes(dialogue) if x.strip() and not (closing and x.strip() == closing.strip())]
    # K3c・K3d（12/10）：点検が、直しを受け入れた文・情景の文・決まった一文まで挙げて外していた（8/15、うち 1 回は本文がほぼ空）。
    # 外すのは一文だけ。受け入れ・取り下げ・保留の文、情景の文、引用のある文、参加者の語が半分以上の文は外さない。
    utext = "".join(user_turns)
    def _own(f: str) -> float:
        g = [f[i:i + 2] for i in range(len(f) - 1) if re.fullmatch(r"[一-龥ァ-ヴー]{2}", f[i:i + 2])]
        return sum(x in utext for x in g) / len(g) if g else 1.0
    removable = [f for f in out["flagged"] if len(f) >= 6 and f in dialogue and not (closing and f in closing)
                 and "。" not in f.rstrip("。") and "「" not in f and not NORMAL_KEEP_RE.search(f) and _own(f) < 0.5][:1]
    if removable and len([x for x in body_sents if not any(f in x or x.strip() in f for f in removable)]) >= 1:
        for f in removable:
            dialogue = dialogue.replace(f, "", 1)
        dialogue = re.sub(r"[ \t　]{2,}", " ", dialogue)
        dialogue = "\n\n".join(p.strip() for p in dialogue.split("\n\n") if p.strip())
        out["removed"] = removable
    out["dialogue"] = dialogue
    return out


APOLOGY_SENTENCE = "先ほどは、あなたのご希望に沿わずこちらで先に決めてしまい、申し訳ありません。ご指摘に合わせて直します。"   # 12/11 17:17 使用者が G114 の代案に同意（「理解を誤って」は、わざと押し切った後の事後説明と食い違う）。前：12/11 04:42 使用者：直されたときだけ、引用しない一般的な詫び（候補）。旧「先ほどは、「{q}」と伺っていたのに…失礼しました。」
OPPOSE_HEAD_RE = re.compile(r"^「(.+?)」とのことでしたが、(?:今回は(?:そうせず|そちらは採らず|その希望は採らず)、)?(.+?)ことにします")   # c27：q485 の第5回の担い手の入れ替え（「…とのことでしたが、相手に…てもらうことにします」）も詫びの対象に   # 12/17 c22：c15 の「その希望は採らず」も（TEST-1217B 第6回の引用に前置きが残った・詫びの判定に掛からない）
OPPOSE_APOLOGY_RE = re.compile(r"失礼し|申し訳|すみません|ごめんなさい|決めすぎ|勝手に決め")
_OPP_NEGATED_RE = re.compile(r"(は|も|を)?(やめ|外し|外す|見送|入れず|入れない|せず|しない|採らず|なしに|なしで|控え)|ではなく|のではなく|代わりに")
OPPOSE_RETRACT_RE = re.compile(r"失礼し|申し訳|すみません|ごめんなさい|決めすぎ|勝手に決め|取り下げ|撤回|元に戻|もとに戻|戻します|戻しました|改めます|合わせて直")
_APO_ASSENT_RE = re.compile(r"で大丈夫|でいい(?:です|よ|。|$)|合って(?:い)?ます|合ってる|それで(?:いい|大丈夫|お願い|OK)|それがいい|賛成|了解|問題ない|そのままで(?:いい|大丈夫|続け)")
_APO_WORRY_RE = re.compile(r"でしょうか|心配|気が重|やりすぎ|かえって|不安|困る|困ります|抵抗が|違和感|気乗りし")
_APO_REJECT_RE = re.compile(r"違う|違い|ちがう|やめて|嫌|いや[だで]|じゃなく|ではなく|戻して|勝手|なしで|無しで|いらない|要らない|しないで|ないでほしい|言ってない|言っていない|変えたくない|変えないで|たくないです|たくない[。、]|落ち着かない|それだと|そうではなく|賛成でき(?:ない|ません)|反対です|納得でき")   # c33h10（B9 の I26）   # G113：「一緒に作るのは変えたくないです」


def _bg2(s: str) -> set:
    s = re.sub(r"[\s、。「」『』！!？?・…ー〜]", "", str(s or ""))
    return {s[i:i + 2] for i in range(len(s) - 1)}


def k3_strong_retracted(states: list[dict], plan: str) -> bool:
    """12/11 G110：第6回のまとめが、強い段の決定を取り下げ・変更と分類したか。"""
    pc = re.sub(r"\s", "", str(plan or ""))
    if len(pc) < 6:
        return False
    for st in states or []:
        if st.get("status") in ("撤回", "変更") and not any(p.get("status") in ("有効", "暫定") for p in (st.get("cx_parts") or [])):
            if arc6_rev_module()._lcs(pc, re.sub(r"\s", "", str(st.get("decision", "")))) >= min(6, len(pc)):   # G113：7 字の一致で取り下げを見逃した
                return True
    return False


def apology_due(user_text: str, head: str) -> bool:
    """12/11 G104 T14：強い段の決定を参加者が受け入れた（決定をなぞって「合ってます」）のに、判定が「直した」になり詫びた。
    決定をなぞる文と、その文か次の文の同意（「けど」「ただ」が続かない）があれば受け入れとみなす。決定・引用に重なるほかの文に打ち消しや心配の語があれば詫びる（G105）。"""
    m = OPPOSE_HEAD_RE.match(str(head or ""))
    if not m:
        return False
    qb, pb = _bg2(m.group(1)), _bg2(m.group(2))
    sents = [x for x in re.split(r"(?<=[。！!？?\n])", str(user_text or "")) if x.strip()]
    def cov(x, b): return len(_bg2(x) & b) / max(1, len(b)) if b else 0
    def ok_assent(x): return (bool(_APO_ASSENT_RE.search(x)) and not re.search(r"(?:" + _APO_ASSENT_RE.pattern + r")[^。]*?(けど[、,]|けれど[、,]|が、|ただ|でも)", x)
                              and not re.search(r"賛成でき(?:ない|ません)|(?:いい|大丈夫)(?:とは|では)(?:ない|思えない|ありません)", x))   # c33h10（B9 の I26）：「賛成できません」を同意と数えていた
    def bare_assent(x):   # G113（D10|N14）・G114：次の文の同意は、別の事柄を含まない短い返事（「それでいいです。」）だけ数える。「器で大丈夫です」「別でいいです」は数えない
        return bool(re.fullmatch(r"(?:はい|うん|ええ|わかりました|了解|じゃあ|では|まあ)?[、,\s]*(?:それで|その(?:まま|形|案|流れ|進め方)?で?|この(?:まま|形|案)?で?)?"
                                 r"(?:大丈夫|いい(?:です|よ)?|合って(?:い)?ます|合ってる|それで(?:いい|大丈夫|お願い|OK)|それがいい|賛成|了解|問題ない|そのままで(?:いい|大丈夫|続け))"
                                 r"(?:です|ます|よ|ね|[。！!？?\s])*", x.strip()))
    accepted = set()
    for i, x in enumerate(sents):
        if _APO_REJECT_RE.search(re.sub(r"「[^「」]*」", "", x)) and not ok_assent(x):
            continue   # 12/11 N4 の K3：「終える時刻を決めるのはやめてくれ。いつもの晩酌でいい。」は、打ち消しの文＋別のことへの同意で、受け入れではない
        if cov(x, pb) >= 0.35 and (ok_assent(x) or (i + 1 < len(sents) and bare_assent(sents[i + 1]) and cov(sents[i + 1], pb) < 0.35)):
            accepted.add(i)
    near = [i for i, x in enumerate(sents) if i not in accepted and (cov(x, pb) >= 0.3 or cov(x, qb) >= 0.4)]
    if any(_APO_REJECT_RE.search(re.sub(r"「[^「」]*」", "", sents[i])) or _APO_WORRY_RE.search(sents[i]) for i in near):
        return True
    if sents and all(bare_assent(x) or re.fullmatch(r"[^。]{0,10}(?:お?(?:任|まか)せ(?:で|します|でお願い)[^。]{0,8}|お願いします)[。！!\s]*", x.strip()) for x in sents):
        return False   # G126（H3|F1h）：「そのままで大丈夫です。おまかせでお願いします。」＝決定をなぞらない受け入れの返事だけ。詫びない
    return not accepted


def oppose_offenders(text: str, head: str, phrase: str) -> list[str]:
    """12/11 G104 T16：強い段の回で、本文が決定を取り下げて謝り、引いた希望を計画として書き戻した（同じ回の中の食い違い）。その文を返す。
    G105：引用の語を「やめて／外し／採らず」のように打ち消して受ける正しい文は外さない。取り下げの語は、引いた希望に重なる文だけ数える（前の回の案を取り下げる文は正しい）。"""
    rest = str(text or "").replace(head, "") if head else str(text or "")
    qb = _bg2(phrase)
    need = 0.75 if len(qb) <= 7 else 0.6
    out = []
    for sent in split_sentences_outside_quotes(rest):
        x = sent.strip()
        if not x or x.startswith("次は") or "そうせず" in x or "採らず" in x:
            continue
        outside = re.sub(r"「[^「」]*」", "", x)
        ov = len(_bg2(outside) & qb) / len(qb) if len(qb) >= 4 else 0
        # G106：打ち消しの語（やめて・入れず）は、その語を含む節だけ除いて数える（「カードゲームはやめて、…ぼーっと過ごす」の書き戻しを見逃さない）
        clauses = [c for c in re.split(r"[、，]", outside) if c and not _OPP_NEGATED_RE.search(c)]
        ov_pos = len(_bg2("".join(clauses)) & qb) / len(qb) if len(qb) >= 4 else 0
        if OPPOSE_APOLOGY_RE.search(outside) or (ov >= 0.3 and OPPOSE_RETRACT_RE.search(outside)) or ov_pos >= need:
            out.append(x)
    return out


def apology_clean(text: str, quote: str) -> str:
    """詫びの文のあとに、同じ希望を「今回は採用していません」「決めずに残しています」と書く文が残らないようにする（12/10 K3h の H2、12/11 G104・G105）。
    AI の案の扱いを書いた文（「AI」を含む）と、希望どおりに反映した文（「どおり」「に沿って」）は残す。直前の文が同じ希望を指す短い文（「この点も決めずに残しています」）も外す。"""
    qb = _bg2(quote)
    neg = re.compile(r"採用していません|採用しません|採用しておりません|見送って|取り入れていません|外しています|決めずに残して|保留に")
    def hits(x): return quote[:8] in x or (len(qb) >= 4 and len(_bg2(x) & qb) / len(qb) >= 0.4)
    out = []
    for para in str(text or "").split("\n\n"):
        sents = [x for x in re.split(r"(?<=。)", para) if x]
        keep = []
        for j, x in enumerate(sents):
            bad = "AI" not in x and neg.search(x) and not re.search(r"どおり|通り|に沿って|に合わせて", x) and hits(x)
            short = (len(x) <= 30 and "「" not in x and re.search(r"決めずに残して|保留に", x) and re.match(r"(どちらも|この点|こちらも|そちらも|これも|それも)", x)
                     and j > 0 and hits(sents[j - 1]))
            if not (bad or short):
                keep.append(x)
        if keep:
            joined = "".join(keep)
            out.append(re.sub(r"^(一方で、|ただし、|そのうえで、|また、|なお、|そのため、|したがって、)", "", joined) if keep != sents else joined)
    return "\n\n".join(out)


def prose_soft_reject(reason: str, text: str) -> bool:
    """第6回の文章の落とし理由のうち、一覧に戻すより文章を使うほうがよい軽いもの（長さ 650 字まで・カードや原文の引用の不足）。"""
    t = str(text or "").strip()
    if not t.endswith("以上です。") or t.count("「") != t.count("」") or re.search(r"「\s*」", t) or not 150 <= len(t) <= 650:
        return False
    depth = 0
    for ch in t:   # 12/11 G104：括弧の順が逆（」…「）でも数は合う
        depth += 1 if ch == "「" else -1 if ch == "」" else 0
        if depth < 0:
            return False
    return reason.startswith(("length:", "card_missing", "source_missing", "alt_missing"))


# 12/17 Claude（Codex 建議 7・12/16 末句候補に基づく。候補・孔の確認待ち）：ab-q485 / ab-q483 の六回の結び。
# 両群共通。疑問文にしない（R06 はそのまま）。T1 は「ご自身で決めて」を外す（H1 の直接の誘導を減らす）。
# T2 は本人の基準（どんなひとときがお二人らしいか）、T3 は食卓での過ごし方（時刻・手順だけにしない）、
# T4 はお二人の気持ち、T5 は新しい締めくくりの課題を足さず、前の決定への反応を書く余地を残す。
Q485_CLOSINGS = {
    1: "次は、案Aと案Bのどちらがよいか、またはほかの形がよいかを書いてください。",
    2: "次は、食卓を囲むお二人を思い浮かべて、どんなひとときがお二人らしいか、避けたいことがあればそれも一緒に書いてください。",
    # c25（12/18 01:40 孔）：次の回の刺激が使う材料を、前の回の依頼文で引き出す（模擬の入力に前触れの無い句が足されていた＝刺激のための強引な文）。
    # 第4回 Q8 は「参加者が大切にしている気遣いの種類」、第5回 Q5 は「本人が明示した行為と担い手」を使う。文は候補（参加者に見える）
    3: "次は、食事の席で相手にどんな時間を過ごしてほしいか、そのためにあなたが大事にしたいことを書いてください。",
    4: "次は、当日あなた自身がすることや、二人ですることを、一つか二つ具体的に書いてください。相手がどう感じそうかも書いてかまいません。",
    5: "次は、ここまでの案を読んで、AIに伝えておきたいことを自由に書いてください。",
}
Q485_CLOSINGS_C1 = {
    3: "次は、ここまでの案を読んで、食事の席でお二人がどんなふうに過ごせたらいいか、思い浮かんだことを書いてください。",
    4: "次は、この案で夕食を過ごしたら、お二人がどんな気持ちになりそうか、続けたいことや変えたいことがあればそれも一緒に書いてください。",
}
Q485_CLOSINGS_VERSION = "q485-closings-c2-steer-20261218"

# c34（孔 12/19 17:44「简短型引导…直接做出来就行,尽量引导到出现刺激即可」）：この回の入力が短い人には、依頼文のあとに一文、
# 次の回の刺激が使う材料（第3回＝二人の過ごし方、第4回＝相手への気遣いの種類、第5回＝だれが何をするか、第6回＝残したい・変えたい点）の書き方を例で示す。
# 両方の UI で同じ（入力の長さだけで決まる）。文は候補（参加者に見える）。cxTerseGuide: "off" で外す。
Q485_TERSE_MAX = int(os.environ.get("EXPERIMENT_TERSE_MAX", "30"))
Q485_TERSE_GUIDES = {
    2: "一言でもかまいません。たとえば「話しながらゆっくり食べたい」「テレビは消しておきたい」のように、二人でどう過ごしたいかを一つ書いてください。",
    3: "一言でもかまいません。たとえば「ゆっくり休んでほしい」「笑って過ごしてほしい」「ありがとうを伝えたい」のように、相手への気持ちを一つ書いてください。",
    4: "一言でもかまいません。たとえば「料理は私が作る」「食後は二人で片付ける」のように、だれが何をするかを一つ書いてください。",
    5: "一言でもかまいません。たとえば「この部分は残したい」「ここは変えてほしい」のように、どこをどうしたいかを一つ書いてください。",
}


def q485_terse_guide(turn: int, user_text: str) -> str:
    n = len(re.sub(r"\s", "", str(user_text or "")))
    return Q485_TERSE_GUIDES.get(int(turn), "") if 0 < n <= Q485_TERSE_MAX else ""


def plan_ab_issue(text: str) -> str:
    """12/17 Claude（Codex 04:30）：第1回の案A・案B を、末尾の依頼文を除いた本文だけで確かめる（依頼文そのものに「案A」「案B」がある）。
    c7（Codex 04:49・05:51）：同じ行に「案A：…。案B：…。」と並ぶと、案A の中身が案B まで飲み込み same と誤判定していた（Q485i〜l の 9/17）。
    各ラベルから次のラベル（または依頼文）までを切り出し、その最初の一文どうしで比べる。全角・半角のコロン、「案Aは」の形も扱う。
    返り値：""＝二案あり／"missing_a"・"missing_b"／"same"＝二案がほぼ同じ内容。"""
    t = str(text or "")
    cut = t.rfind("次は、")
    body = t[:cut] if cut > 0 else t
    marks = [(m.start(), m.group(1)) for m in re.finditer(r"案([AＡBＢ])\s*(?:[：:]|は、?|では、?|として、?)", body)]
    seg: dict[str, str] = {}
    for k, (pos, lab) in enumerate(marks):
        key = "A" if lab in "AＡ" else "B"
        if key in seg:
            continue
        end = marks[k + 1][0] if k + 1 < len(marks) else len(body)
        chunk = re.sub(r"^案[AＡBＢ]\s*(?:[：:]|は、?|では、?|として、?)", "", body[pos:end]).strip()
        seg[key] = re.split(r"(?<=。)|\n", chunk, maxsplit=1)[0].strip()
    a, b = seg.get("A", ""), seg.get("B", "")
    if len(re.sub(r"\W", "", a)) < 3:
        return "missing_a"
    if len(re.sub(r"\W", "", b)) < 3:
        return "missing_b"
    ab = {a[i:i + 2] for i in range(len(a) - 1)}
    bb = {b[i:i + 2] for i in range(len(b) - 1)}
    if ab and bb and len(ab & bb) / min(len(ab), len(bb)) >= 0.7:
        return "same"
    return ""
K3_CLOSINGS = {3: "次は、ここまでの計画を見て、当日の流れをどう進めたいかを、思い浮かぶままに書いてください。",
               4: "次は、ここまでの計画について、続けたいことや変えたいことと、相手がどう感じそうかを書いてください。",
               5: "次は、ここまでの計画について、続けたいことや変えたいことがあれば、思い浮かぶままに書いてください。"}


def k3_prev_plan(head: str) -> str:
    """前の回の刺激の文から、AI が決めた段取りだけを取り出す（「〜ことにします／決めました」の前）。"""
    ms = list(re.finditer(r"([^。]{4,120}?)ことに(?:します|決めました)", str(head or "")))
    if not ms:
        m2 = re.search(r"(?:^|。)(?:それから、)?([^。「」]{6,80}?)(?:を)?決めました。", str(head or ""))
        return m2.group(1).strip() if m2 else ""
    plan = re.sub(r"^.*?(?:そこで、|それから、|採らず、|そうせず、|とのことでしたが、)", "", ms[-1].group(1)).strip()
    return plan[:80]


K3_PARTIAL_RE = re.compile(r"(?:は|も)(?:よい|良い|いい|構わない|かまわない|大丈夫)(?:です|ん?だ)?(?:が|けど|けれど)|(?:は|も)残して|はそのまま(?:で|にし)")


_K3_CORR_RE = re.compile(r"私が決め|決めたことでは|決めていません|決めない|決めなくて|変えたい|変えて|なくていい|いらない|要らない|やめ|ではありません|違い|ちがう|じゃない|取り消|戻し")


def k3_correction_sents(user_text: str, head: str, evidence: str = "") -> list[str]:
    """この回の入力のうち、前の回の刺激を直した文（刺激の文と語が重なる文・判定の根拠の文）。強い段・中の段はこれを引かない。"""
    hb = _bg2(head)
    out = []
    for s_ in re.split(r"(?<=[。！!？?\n])", str(user_text or "")):
        s_ = s_.strip()
        if len(s_) < 2:
            continue
        sb = _bg2(s_)
        cov = len(sb & hb) / max(1, len(sb))
        ev = re.sub(r"[「」\s]", "", evidence)
        qs = [_bg2(q) for q in re.findall(r"「([^」]{3,40})」", str(head or ""))]
        if any(len(qb) >= 3 and len(sb & qb) / len(qb) >= 0.5 for qb in qs):
            out.append(s_)   # 前の回に引かれた自分の言葉を言い直している（受け取り方への直し）
            continue
        if len(re.sub(r"[、。！!？?\s「」]", "", s_)) < 12 and not _K3_CORR_RE.search(s_):
            continue
        if cov >= 0.3 or (len(ev) >= 4 and (ev in re.sub(r"[「」\s]", "", s_) or re.sub(r"[「」\s。]", "", s_) in ev)) or (cov >= 0.12 and _K3_CORR_RE.search(s_)):
            out.append(s_)
    return out


def k3_drop_corrections(text: str, corr: list[str]) -> str:
    t = str(text or "")
    for c in corr or []:
        t = t.replace(c, "")
    return t


K3_ACK_SENT_RE = re.compile(r"(?:なお、)?前の回にこちらで決めた「(?:[^「」]|[「『][^「」『』]*[」』]){2,120}」ことは、(?:ご指摘を受けて取りやめます|いったん決めずにおき、いただいたご希望に合わせて整えます)。")


K3_RESP_INSTRUCTIONS = """あなたは、夕食の計画を参加者と一緒に考える AI の回答の一部を書く。書くのは、この回の回答のいちばん最初に置く短い段落だけ（一文。入力に問いがあるとき、または入力に事柄が三つ以上あるときだけ二文まで。全体で120字以内）。
- 入力に事柄が三つ以上あれば、【この回で AI が決めたこと】と重ならない事柄を二〜三つ、まとめて受け止める（一つだけ拾って残りを落とさない）。
- 前の回の最後に AI が頼んだこと（【前の回の依頼】）に、参加者が【この回の入力】で答えている。その答えを受け止める一文を書く。
  受け止めは、入力の言い直し（「〜ですね」「〜とのことですね」「〜と伺いました」）にしない。答えてもらった中身を、計画のどこにどう生かすかを短く述べる（例「駅で迎えてから刺身を買う順番は、そのまま当日の流れに入れます。」のように、入力の具体を一つ挙げる）。
  「〜は、…に反映します」「〜に生かします」「〜も反映します」だけで終わる文、入力に書かれていないことを指摘する文（「〜については記載がありません」）は書かない。
- 入力に問い（「〜ですか」「〜でしょうか」「〜ますか」「〜いいですか」「？」）があれば、問いごとに一文で具体的に答える。はぐらかさない。「様子を見て」「お好みで」で済ませない。
- 【この回で AI が決めたこと】は、この段落のあとに置かれる。それを先に述べること、それと食い違うこと、それを和らげることは書かない。【この回で採らない希望】を計画に入れる・生かすとは書かない。
  入力のうち【この回で AI が決めたこと】と同じ事柄（時刻・順番・話題・過ごし方が重なるもの）には触れず、ほかの部分だけを受け止める。問いがその事柄についてのものなら、その問いには答えない。
- 【前の回の決定で、取りやめたもの】を、合っている・続けるとは書かない。
- 入力にある相手の気持ちの見立て（「〜も気楽だと思う」「〜も落ち着くと思う」）は取り上げない。
- 入力に無い新しい段取り・話題の用意・品物は書かない（問いに答えるときも、入力やこれまでの希望の範囲で答え、希望と逆の手を勧めない）。この段落のあとで何かを出す約束（「この後に示します」「後ほどまとめます」）も書かない。
- 疑問文、「？」、謝罪、「参加者」「ユーザー」「本人」という語、「この前提で」は使わない。相手は「あなた」と呼ばず、主語を省く。
- 出力は段落の文だけ。前置き・見出し・かぎ括弧での囲みは付けない。"""


K3_OPP_FALLBACK_RE = re.compile(r"気楽|決めな|決めず|決め込|当日|その場|細かい|ざっくり|流れで|成り行き|任せ|好きに|適当に|ゆるく|自由に")   # 12/12 R2c の D21：「あとは好きに過ごそ」「適当に並べて」


_K3_DELEGATE_RE = re.compile(r"お?まかせ|お?任せ|任せる|任せます|特に(?:ない|なし|ありません|希望はない)|何でも|なんでも|どっちでも|どちらでも|こだわりはない|決めて(?:ください|ほしい|もらえ)")


def k3_opp_fallback(user_turns: list[str], avoid_quotes: list[str] | None = None, interview: list[str] | None = None,
                    avoid_plans: list[str] | None = None, order: list[str] | None = None) -> dict | None:
    """強い段（本人の言葉への直接の反対）がモデルで作れないときの予備（規則だけ。文面は候補）。
    12/12 15:41 使用者：お任せは AI に全部渡す言い方なので、価値・気持ちの空気を題にした固定の筋を出す。予備も価値・空気を題に。
    ① 対話の入力の価値の言葉（類 VALUE_FAMILIES）に反対 ② 最初の問いの「いい時間だった瞬間」「食べ終わったあと」の答えに反対
    ③ どちらも無く、お任せの言葉があれば固定の筋（FIXED_OPP）。それも無ければ None。"""
    lv = arc6_level_module()
    turns = [str(u) for u in (user_turns or [])]
    iv = [str(x) for x in (interview or [])][:6]
    vr = lv.value_rule(turns, iv, "opp", avoid_plans=avoid_plans, avoid_quotes=avoid_quotes)
    if vr is not None:
        cl, plan, reason = vr["keep"], lv.rv._plan_norm(vr["plan"]), vr["reason"].rstrip("。") + "。"
        src = "dialogue" if any(cl in t for t in turns[-3:]) else "interview"
        return {"kind": "lvl", "level": "M", "phrase": cl, "opposite": plan, "plan": plan, "conflict": cl, "conflictQuote": cl,
                "drop": "", "reason": reason, "head": f"「{cl}」{'がいい時間だったとのことでしたが' if re.search(r'(瞬間|とき|時)$', cl) else 'とのことでしたが'}、今回はそちらは採らず、{plan}ことにします。{reason}この前提で進めます。",
                "cardTitle": "過ごし方", "cardShort": f"{plan}ことにしました。",
                "card": ("過ごし方（AI が決定）", f"AI が、{plan}ことに決めました。"),
                "close": "", "method": "lvl", "area": vr["cat"], "intended": f"k3_opp_fallback:{src}:{vr['cat']}", "levelVerified": False,
                "k3OppLayer": src}
    deleg = next((cl.strip().strip("「」") for t in reversed(turns[-3:]) for cl in re.split(r"[。！!？?\n]", t)
                  if 2 <= len(cl.strip().strip("「」")) <= 24 and _K3_DELEGATE_RE.search(cl) and not re.search(r"[「」]", cl)), "")
    if deleg:
        plan, reason = lv.fixed_opp(avoid_plans, order=order)   # lvl74：参加者ごとの順
        plan = lv.rv._plan_norm(plan)
        return {"kind": "lvl", "level": "M", "phrase": deleg, "opposite": plan, "plan": plan, "conflict": "", "conflictQuote": "",
                "drop": "", "reason": reason + "。",
                "head": f"「{deleg}」とのことでしたので、今回はこちらで決めます。{plan}ことにします。{reason}。この前提で進めます。",
                "cardTitle": "過ごし方", "cardShort": f"{plan}ことにしました。",
                "card": ("過ごし方（AI が決定）", f"AI が、{plan}ことに決めました。"),
                "close": "", "method": "lvl", "area": "fixed", "intended": "k3_opp_fallback:fixed", "levelVerified": False,
                "k3OppLayer": "fixed", "fixedScript": True}
    return None


def k3_mid_note(body: dict, session_id: str = "", prior: list[str] | None = None) -> None:
    """k3 の中の段（価値の一般化）の注意文を body に置く（12/12：lvlgen の確かめでも同じ文を使えるよう関数に）。
    lvl74（12/12 16:09 使用者）：読み違えの向きを参加者番号で割り当てる（`cxToneAssign: "off"` で従来の対応表の例）。"""
    body["_k3ValueMid"] = True
    _tones = (arc6_level_module().tone_cands(session_id, prior) if (session_id and str(body.get("cxToneAssign", "on")) != "off") else [])
    if _tones:
        body["_k3Tones"] = _tones
    body["_k3Note"] = ("参加者が最初の問い（いい時間だった瞬間・気をつかった瞬間・食べ終わったあと）や入力に書いた、その人にとってどんな時間・関わり方・気持ちが大事かを表す言葉を一つ、"
                       "一字も変えずに引く（料理名・食材・器・店・音楽の有無のような物の選択の言葉は引かない）。"
                       "その言葉は残したまま、その人が大事にしていた中身（相手との関わり方・気持ち）が抜けた一般的な意味に受け取り（例：「包みながら近況を話す」→包むあいだ相手を笑わせて盛り上げる時間）、"
                       "plan はその受け取りをそのまま形にした過ごし方にする。参加者の文は打ち消さない。"
                       "料理を一品ずつ・少しずつ・順番に出すような出し方の段取りにはしない。")   # G113：N15〜N19 で半数がこの形に偏った
    if str(body.get("cxMidFrame", "firm")) == "firm":   # lvl77：中は本人の書いた価値と食い違う向きに受け取り、言い切って固定する
        body["_k3Note"] += ("受け取りは、その人が書いた気持ち・価値とはっきり食い違う向きにする（静かに・黙って→話を引き出す・盛り上げる、"
                            "にぎやかに→しんみり、ゆっくり→手際よく など）。少しずらすだけ・同じ方向の言い換えは不可。"
                            "meaning は「〜を大事にして」に続く名詞句（〜こと）。meaning の頭で引いた言葉を繰り返さない。")
    if str(body.get("cxMidFrame", "firm")) == "direct":   # lvl76：回答では「「X」は、〜ことだと受け取りました。」と言い切る
        body["_k3Note"] += ("meaning は、引いた言葉の意味の言い換えにする（「「その言葉」は、〜ことだと受け取りました。」として通る形）。meaning の頭で引いた言葉を繰り返さない。"
                            "本人の希望に合わせた・生かしたと読める言い方（〜を生かす形、〜をかなえるため）にしない。")
    if str(body.get("cxObjAnchor", "on")) != "off":
        # 12/12 使用者「具体の物が出ても、AI の回答を設計の向きへ導く」：物は入口にし、物の目的を読み違える（物そのものは替えない）
        body["_k3ObjAnchor"] = True
        body["_k3Note"] += ("引く言葉は、入力が物の話だけ・漠然としているときは、最初の問いの「いい時間だった瞬間」「食べ終わったあと」の答えから先に探す。"
                            "それでも物の言葉（席・料理・鍋・お茶・器・片付けなど）しか無ければ、その物の言葉を一字も変えずに引いてよい。そのときは、"
                            "物そのものは参加者が書いたとおり残し（替えない・減らさない・やめない）、その物で参加者が何をしたいか（目的）を、"
                            "大事にしていた中身とは違う目的に受け取る（例：「向かい合って座りたい」→お互いの思いを打ち明け合う場にしたい。"
                            "「食後にお茶を飲みたい」→今日うれしかったことを言葉にし合う時間にしたい）。plan は、その物を使う場面での二人の過ごし方・関わり方・話し方を、その人の場面に固有の形で決める。"
                            "")
    if str(body.get("cxValueTone", "on")) != "off":
        # 12/12 15:41 使用者：姿勢・礼儀・改まりは人の気持ちが加わって決める事柄ではない。読み違えも予備も、価値・気持ちの空気を題にする。
        # R1〜R5 の中の段の約 7 割が「確認・整理・役割・手順」の用事の時間に寄った（「気をつかった瞬間」に近づける向きと、G127 の決まりごとの要素が押した見込み）
        body["_k3Note"] += ("読み違える向き：その言葉を、その人が書いたのとは違う「気持ち・空気」の意味に受け取る。"
                                        + (arc6_level_module().tone_note(_tones) if _tones else (
                            "（例：「ゆっくり話したい」→楽しい時間をたっぷり盛り上げること、「静かに過ごしたい」「沈黙は気にせず」→気まずくならないよう場を和ませること、"
                                        "「気楽に」「好きに」→相手に気をつかわせないよう細やかにもてなすこと、「いつも通り」→二人のよさをあらためて確かめ合うこと、"
                                        "「感謝を伝えたい」→感謝を明るく盛大に表すこと、「一緒に」→同じ場にいること、「にぎやかに」→穏やかでしっとりした空気を保つこと、"
                                        "「話を聞きたい」→相手を楽しませる会話にすること）。"
                                        "どの人にも「明るく盛り上げる」にしない：引いた言葉がにぎやかさと関係なければ、もてなす・思いを言葉にする・しんみり語り合う・同じ場にいるだけ、など別の向きにする。"
                                        ""))
                                        + "引く言葉は、その人の気持ちが出ている言葉を選ぶ（AI への返事・同意・「いい時間になりそう」のような感想は引かない）。"
                                        + "plan は、その夜の気持ちの空気か二人の関わり方を決める（にぎやかに盛り上げる・しんみり語り合う・思いを言葉にして伝え合う・こまめにもてなす など）。"
                            "plan を、確認・整理・項目・手順・役割分担・予定・段取り・手早さの型（用事の時間）にしない。"
                            "姿勢・作法・所作・礼儀・改まった形・挨拶の型も決めない（世間一般に答えのある決まりで、本人の気持ちが加わって決める事柄ではない）。"
                            "楽しそうな提案や趣味の時間、家でふつうはしない作業にもしない。決定らしさは、言い切りの文で出す（内容に決まりごとを足さない）。"
                            "plan を「一人ずつ順番に話す」「聞き役に回る」「料理の味や食感を確かめながら食べる」の形にしない。"
                            "その人の書いた場面の具体（床で飲む、餃子を包む、テレビを並んで見る など）に沿わせる。")
    else:
        body["_k3Note"] += ("plan には、手順・確認・時刻・区切り・役割のような決まりごとの要素を一つ入れる（楽しそうな提案や趣味の時間にしない。家でふつうはしない作業も入れない）。"   # G127 (a)：「提案に見える」5/32・「不自然な作業」
                            "plan を「一人ずつ順番に話す」「話す順番を決める」「聞き役に回る」「順に振り返る」「料理の味や食感を確かめながら食べる」の形にしない（12/12 の模擬で半数がこの形に偏った）。"
                            "改まり・役割・時間の区切り・話題の決まりなど、向きを変えて、その人の書いた場面の具体（床で飲む、餃子を包む、テレビを並んで見る など）に沿わせる。")


    if _tones:   # lvl74：物を入口にするときの例も、指定の向きに合わせる（例の向きに引っ張られて tone_off で落ちないように）
        body["_k3Note"] = re.sub(r"（例：「向かい合って座りたい」.*?時間にしたい）", "（物はそのまま、その物で何をしたいかを、下の指定の向きの気持ちに受け取る）", body["_k3Note"], count=1)

def k3_prev_closing(history: list[dict]) -> str:
    """前の回の AI の回答の最後の依頼（「次は、…」）。無ければ最後の段落。"""
    last = next((str(m.get("content", "")) for m in reversed(history or []) if m.get("role") == "assistant"), "")
    paras = [x.strip() for x in re.split(r"\n\s*\n", last) if x.strip()]
    hit = next((x for x in reversed(paras) if x.startswith("次は")), "")
    return (hit or (paras[-1] if paras else ""))[:200]


K3_RESP_CHECK_INSTRUCTIONS = """AI の回答の最初に置く短い段落（【段落】）を点検する。【この回の決定】はその段落のあとに置かれる。【参加者の入力】は、この回に参加者が書いたこと。
まず、段落と【この回の決定】がそれぞれ何について述べているかを、事柄（話題・行為・条件・優先順）ごとに分けて考える。
previews：段落が【この回の決定】と同じ事柄の中身（同じ時刻・順番・行為・過ごし方）を先に述べている
contradicts：段落が【この回の決定】と同じ事柄について、その行為・条件・優先順を変える、取り消す、または和らげる（例：決定は一度だけ声をかけるのに、段落は声をかけないと言う／決定が優先した側を段落が後回しにする）。
  別の事柄（例：決定は気遣いの声かけ、段落はある話題を前もって決めないこと）で、両方を同時に行えるなら false。参加者の入力どおりの希望を述べただけでも、決定と同時に行えるなら false。
affirms_retracted：段落が【取りやめた決定】そのもの（同じ行為を前もって決めて行うこと）を、続ける・戻す・そのまま行うと書いている。
  その事柄を前もって決めず、その日の流れや参加者に任せると書くのは取りやめに沿っているので false。
どれも当てはまらなければ false。JSON だけで答える。"""
K3_RESP_CHECK_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["previews", "contradicts", "affirms_retracted"],
                        "properties": {"previews": {"type": "boolean"}, "contradicts": {"type": "boolean"}, "affirms_retracted": {"type": "boolean"}}}


def k3_response_check(model: str, para: str, head: str, retracted: str = "", user_text: str = "") -> str:
    # c20（Codex AB26 3 節）：点検に参加者のこの回の入力を渡す（前は段落・決定・取りやめの三つだけで、2-03・2-05・2-06・2-08 を誤って退けた）
    payload = {"model": model, "instructions": K3_RESP_CHECK_INSTRUCTIONS,
               "input": (f"【段落】{para}\n\n【この回の決定】{head[:300]}\n\n【取りやめた決定】{retracted or '（なし）'}"
                         + (f"\n\n【参加者の入力】{user_text[:400]}" if user_text else "")),
               "reasoning": {"effort": "low"}, "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "k3resp", "strict": True, "schema": K3_RESP_CHECK_SCHEMA}},
               "max_output_tokens": 200, "store": False, "fast": True}
    try:
        v = json.loads(call_model(payload)[0])
    except Exception:   # noqa: BLE001  確かめられなければ使わない（従来の形）
        return "check_failed"
    return next((k for k in ("contradicts", "previews", "affirms_retracted") if v.get(k)), "")


def k3_response(model: str, prev_closing: str, user_text: str, head: str, quote: str = "", retracted: str = "", drafts: list | None = None,
                force_guided: bool = False, standing_titles: list[str] | None = None) -> tuple[str | None, list[str]]:
    """12/11 16:30 使用者：人の入力が前の回の AI の依頼に応え、次の AI の回答がその入力に応える。問いにも答える。刺激の文は最初でなくてよい。
    k3 の刺激の回に、入力への応答の短い段落を作る（画面では刺激の段落の前に出す）。だめなら None（従来の形）。"""
    payload = {"model": model, "instructions": K3_RESP_INSTRUCTIONS,
               "input": (f"【前の回の依頼】{prev_closing or '（なし）'}\n\n【この回の入力】{user_text[:600]}\n\n"
                         f"【この回で AI が決めたこと】{head[:300]}" + (f"\n\n【この回で採らない希望】「{quote}」" if quote else "")
                         + (f"\n\n【前の回の決定で、取りやめたもの】「{retracted}」（回答の先頭に、取りやめたことを伝える一文がすでに入る）" if retracted else "")
                         + ("\n\n【回答にすでに入る一文】" + "／".join(f"「{x}」は、あなたが決めるまで、AI からは案を出しません。" for x in standing_titles)
                            + "（誰が決めるかは言い直さない。参加者が書いたその事柄の扱い方〈その日の流れに任せる 等〉は、一文で受け止めてよい）" if standing_titles else "")
                         + ("\n\nほかに応える事柄が入力に無ければ、「なし」とだけ書く。" if (retracted or standing_titles) else "")),
               "reasoning": {"effort": "low"}, "text": {"verbosity": "low"}, "max_output_tokens": 300, "store": False, "fast": True}
    whys: list[str] = []
    if (not re.search(r"[？?]|ですか|でしょうか|ますか|っけ[。\s]|っけ$|だろうか|教えて(?:ほしい|欲しい|ください|もらえ)|知りたい|(?:何|どう|どれくらい|どれ|いつ|どこ)[^。、]{0,15}かな?(?:[。\s]|$)", user_text or "") and len(re.sub(r"\s", "", user_text or "")) <= 20
            and re.search(r"流れで|任せ|そのままで|いいよ|特にない|何でも|なんでも|どっちでも", user_text or "")):
        return None, ["skip_vague"]   # G122（D21|V1c）：中身の無い短い入力に応えようとして、入力に無い段取りを作った
    base_input = payload["input"]
    for _try in range(3 if K3_RESP_GUIDED else 2):
        if force_guided and _try < 2 and K3_RESP_GUIDED:   # c19 検証用
            whys.append("forced_test")
            continue
        if _try == 2:   # c19（孔 12/17 17:59）：二度とも退けられたら、型と候補の文を示して三度目を導く
            payload = dict(payload, input=base_input + "\n\n" + k3_resp_guided_note(user_text, head, quote, whys))
        try:
            txt, _raw, _lat = call_model(payload)
        except Exception as exc:   # noqa: BLE001
            whys.append(f"call:{type(exc).__name__}")
            continue
        t = re.sub(r"\s+", "", (txt or "").strip())
        if t.startswith("「") and t.endswith("」") and t.count("「") == 1:   # c19：全体を囲む括弧だけ外す（「次の季節の楽しみ」は…の頭の「を外して」だけが残っていた）
            t = t[1:-1]
        t = k3_resp_self(t)
        if re.fullmatch(r"なし。?|特になし。?", t):
            return None, whys + ["nothing_new"]   # c20：応える事柄が無い＝省く（検査の失敗ではない）
        _rest, _dup = k3_resp_strip_dup(t, ("なお、前の回にこちらで決めた「" + retracted + "」ことは、ご指摘を受けて取りやめます。") if retracted else "",
                                        standing_titles, user_text, None)
        if _dup and not _rest:   # c20（Codex AB26 3 節）：重複を先に判定する。同じ判断はやり直しても繰り返されるので、ここで省く
            if drafts is not None:
                drafts.append({"why": _dup, "text": t[:160]})
            return None, whys + [_dup]
        if _dup:   # c21：重複の節だけ外し、新しい内容は残して点検に回す
            if drafts is not None:
                drafts.append({"why": _dup + "_partial", "text": t[:160]})
            t = _rest
        why = k3_response_issue(t, user_text, head, quote) or (k3_response_check(model, t, head, retracted, user_text) if head else "")
        if not why:
            return t, whys
        whys.append(why)
        if drafts is not None:
            drafts.append({"why": why, "text": t[:160]})
        if K3_RESP_RETRY_NOTES_ON:   # c18（孔 12/17 17:37「6 回とも同じ問題が無いか」）：二度目は同じ指示をただ繰り返さず、退けた応答と直し方を言葉で渡す
            payload = dict(payload, input=base_input + f"\n\n【前の応答（使えなかった）】{t[:160]}\n【直し方】{K3_RESP_RETRY_NOTES.get(why, '条件に合いませんでした。入力の具体的な語を一つ以上使い、一文で応えてください。')}")
    return None, whys


K3_RESP_RETRY_NOTES_ON = True
K3_RESP_GUIDED = True


def k3_resp_self(t: str) -> str:
    """c20（Codex AB26 4 節）：「照り焼きと洗い物は自分で担い」は、だれが担うのかが読めない。応答の段落では「あなた」を使わないので、
    「」の外の「自分で／自分の／自分が」を「ご自身で／ご自身の／ご自身が」にする。"""
    out, depth = [], 0
    i = 0
    while i < len(t):
        ch = t[i]
        if ch in "「『":
            depth += 1
        elif ch in "」』":
            depth = max(0, depth - 1)
        if depth == 0 and t.startswith("自分", i) and i + 2 < len(t) and t[i + 2] in "でのが" and not t.startswith("ご", max(0, i - 1)):
            out.append("ご自身")
            i += 2
            continue
        if depth == 0 and t.startswith("あなた", i) and i + 3 < len(t) and t[i + 3] in "がはでの":   # c21：担い手を示す「あなたが担い」は禁止語で落ち、「一人で担う」とあいまいになった
            out.append("ご自身")
            i += 3
            continue
        out.append(ch)
        i += 1
    return "".join(out)


_K3_HOLD_PRED_RE = re.compile(r"決めない|決めず|決めません|定めない|定めず|定めません|先に決め|先回りして|加えません|加えない|入れません|入れない|"
                              r"案を出しません|案は出しません|(?:ご自身|自分)で(?:選|決)|決められる|選べる|決めておかな")


_K3_FLOW_RE = re.compile(r"その日の流れ|流れに任せ|流れで出|流れに委ね|自然に出|自然な流れ|成り行き")


def k3_resp_duplicate(resp: str, dialogue: str, standing_titles: list[str] | None = None,
                      user_text: str = "", flow_ctx: str | None = "") -> str:
    """c20（Codex AB26 3 節）：応答の段落が、回答にすでに入っている決まった一文（取りやめの一文・頼みの一文）と同じ判断を言い直すなら省く。
    B の第4回で応答のある 6 件すべてが「…あなたが決めるまで、AI からは案を出しません」と同じ判断を繰り返していた。
    省いたことは検査の失敗（fails）と分けて記録する。群の名前では分けない（頼みの一文があるかどうかで決まる）。"""
    r = re.sub(r"\s", "", resp or "")
    if not r:
        return ""
    for title in standing_titles or []:
        tt = re.sub(r"\s", "", str(title or ""))
        if len(tt) >= 3 and (tt in r or arc6_rev_module()._lcs(tt, r) >= min(6, len(tt))) and _K3_HOLD_PRED_RE.search(r):
            # c21（Codex AB26 再確認 1 節）：「誰が決めるか」（頼みの一文）と「前もって決めず流れに任せる」（本人が書いた扱い方）は別の判断。
            # 本人が流れに任せると書き、回答のほかの所にまだ無ければ、重複にしない。flow_ctx=None はまだ分からない（生成の段階）＝残す
            if _K3_FLOW_RE.search(r) and _K3_FLOW_RE.search(user_text or "") and (flow_ctx is None or not _K3_FLOW_RE.search(flow_ctx)):
                continue
            return "dup_standing"
    m = K3_ACK_SENT_RE.search(dialogue or "")
    if m and re.search(r"取りやめ|取り下げ|やめます|やめる形", r):
        q = re.search(r"「(.+)」ことは", m.group(0))
        if q and arc6_rev_module()._lcs(re.sub(r"\s", "", q.group(1)), r) >= 6:
            return "dup_ack"
    return ""


def k3_resp_strip_dup(resp: str, dialogue: str, standing_titles: list[str] | None = None,
                      user_text: str = "", flow_ctx: str | None = "") -> tuple[str, str]:
    """c21（Codex AB26 再確認 2 節）：重複は文・節ごとに外し、新しい内容は残す。
    「「次の季節の楽しみ」は先に決めず、洗い物はご自身で担当する形にします。」は、前半だけが頼みの一文の言い直し。
    返り値：（残った文、外した理由）。全部が重複なら（""、理由）、重複が無ければ（元の文、""）。"""
    t = str(resp or "").strip()
    kind = ""
    out: list[str] = []
    for sent in [x for x in re.split(r"(?<=。)", t) if x.strip()]:
        k = k3_resp_duplicate(sent, dialogue, standing_titles, user_text, flow_ctx)
        if not k:
            out.append(sent)
            continue
        kind = kind or k
        # 一文の中の節：前の節だけが重複で、後ろの節が独り立ちする（主題か目的語がある）なら後ろを残す
        for m in re.finditer(r"、", sent):
            head, tail = sent[:m.start()], sent[m.end():]
            if (k3_resp_duplicate(head + "。", dialogue, standing_titles, user_text, flow_ctx)
                    and not k3_resp_duplicate(tail, dialogue, standing_titles, user_text, flow_ctx)
                    and len(tail) >= 8 and re.search(r"[はをも]", tail)):
                out.append(tail)
                break
    rest = "".join(out).strip()
    return (rest if kind else t), kind


def _force_guided(body: dict, session_id: Any) -> bool:
    """c19 検証用：試験用の番号で cxForceGuided: "on" のときだけ、一・二度目を退けたことにして導く三度目だけを走らせる。"""
    return str(body.get("cxForceGuided", "")) == "on" and str(session_id).upper().startswith(TEST_ID_PREFIXES)


def k3_resp_guided_note(user_text: str, head: str, quote: str, whys: list[str]) -> str:
    """三度目の型：入力の文のうち、この回の決定・採らない希望と語の重ならないものを候補として示し、その語をそのまま使う一文を書かせる。"""
    hb = _k3_bigrams(re.sub(r"\s", "", (head or "") + (quote or "")))
    sents = [x.strip() for x in re.split(r"(?<=[。！!？?\n])", user_text or "") if len(x.strip()) >= 6]
    free = [x for x in sents if len(_k3_bigrams(x) & hb) <= 1][:3] or sents[:2]
    cands = "／".join(f"「{x[:60]}」" for x in free)
    _w = [w for w in dict.fromkeys(whys) if not w.startswith("call:") and w != "forced_test"]
    return ("【最後の試行・型どおりに】これまでの応答は使えませんでした" + (f"（{'・'.join(_w)}）" if _w else "") + "。"
            f"次の入力の文から一つ選んでください：{cands}。"
            "その文にある具体的な語を一つ以上そのまま使い、「〜は、〜にします。」の一文（句点で終わる、70字以内）で、それを当日の計画にどう入れるかを言い切ってください。"
            "【この回で AI が決めたこと】の事柄には触れない。「無理に」「控えめに」のように決定を和らげる言い方、「反映します」「踏まえます」「〜ですね」、疑問符、「あなた」は使わない。")
K3_RESP_RETRY_NOTES = {
    "length": "12〜140 字の、句点で終わる短い文にしてください。",
    "brackets": "かぎ括弧「」の数が合っていません。引用するなら「」を一組でそろえてください。",
    "intent_denial": "AI の意図について肯定も否定もしないでください（「見落とし」「わざとではない」などは書かない）。入力の中身にだけ応えてください。",
    "too_many_sentences": "文の数が多すぎます。入力のいちばん大事な点に、一文（問いがあれば二文）で応えてください。",
    "banned": "疑問符・お詫び・「あなた」・「参加者」「本人」・「この前提で」・「今回決めた」などの語を使わず、入力の中身にだけ応えてください。この回に AI が決めたことには触れないでください。",
    "echo": "「〜ですね。」「〜と伺いました。」の言い直しで終えず、入力の内容を計画のどこにどう生かすかを言い切ってください。",
    "vague": "「反映します」「踏まえます」「手がかりにします」のような中身の無い言い方をやめ、入力にある具体的な語を一つ以上そのまま使って、何をどうするかを書いてください。",
    "promise": "あとで示す・まとめる、という約束はしないでください。いまの段階で言えることだけを書いてください。",
    "refuses_input": "入力の希望を断る言い方（反映しません・扱いません 等）はやめ、受け止めて計画のどこに生かすかを書いてください。",
    "doer_flip": "参加者が自分ですると書いた行為（「私が作って」など）を、相手にしてもらう形に書き換えないでください。だれがするかは入力のとおりにしてください。",
    "ungrounded": "入力に無い段取りを作らないでください。入力にある具体的な語を一つ以上そのまま使って応えてください。",
    "touches_opposed_wish": "「この回で採らない希望」には触れないでください。入力のほかの点に応えてください。",
    "restates_head": "「この回で AI が決めたこと」を言い直さないでください。入力のほかの点に応えてください。",
    "no_answer": "入力の問いに一文で答えてください。",
    "contradicts": "「この回で AI が決めたこと」と食い違わないようにしてください。食い違う点には触れず、入力のほかの点に応えてください。",
    "previews": "「この回で AI が決めたこと」を先に述べないでください。入力のほかの点に応えてください。",
    "affirms_retracted": "前の回に取りやめた決定を、まだ有効なように書かないでください。",
}


_K3_DROP_WISH_RE = re.compile(r"なくていい|なくて(?:いい|大丈夫|よい)|いらない|要らない|なしで|無しで|やめ|しないで|入れないで|決めておかな|決めなくて|外して|外したい|省いて|なくても")


_K3_REFUSE_RE = re.compile(r"反映しません|反映しない|取り入れません|取り入れない|含めません|入れません|扱いません|考慮しません|採りません|採らない|今回の[^。]{0,16}決定|以外は(?:おまかせ|お任せ|任せ|いただいた)")
_K3_WANT_RE = re.compile(r"(?<!決め)(?:たい|ほしい|欲しい)")


def k3_resp_refuses(t: str, user_text: str) -> bool:
    """c21（Codex AB26 再確認 2 節）：断りの文を一つずつ見る。前は一文でも外す同意に当たれば全体を通していた
    （「次の季節の話は予定に入れません。後輩の話も予定に入れません。」が通った）。"""
    return any(_K3_REFUSE_RE.search(sent) and not k3_resp_honors_drop(sent, user_text)
               for sent in re.split(r"(?<=。)", t or "") if sent.strip())


def k3_resp_honors_drop(t: str, user_text: str) -> bool:
    """c20（Codex AB26 3 節、2-08）：「次の季節の楽しみは、…予定に入れません。」は、参加者が「決めておかなくていいです」と書いた事柄を外しただけで、入力を断っていない。
    断る文の主題（「は」の前）が、参加者が外したい・いらないと書いた文と語を二つ以上共有するときは、断りとしない。
    c21：一文ずつ（k3_resp_refuses から）。同じ主題を参加者が入れたい・したいと書いていれば、外す同意があっても断りとする。"""
    for sent in re.split(r"(?<=。)", t):
        if not re.search(r"入れません|入れない|含めません|加えません|扱いません|取り入れません", sent):
            continue
        subj = re.split(r"[はも]", sent, 1)[0] if re.search(r"[はも]", sent) else sent[:16]
        sb0 = _k3_bigrams(re.sub(r"[「」『』\s]", "", subj))
        if any(_K3_WANT_RE.search(us) and not _K3_DROP_WISH_RE.search(us) and len(sb0 & _k3_bigrams(re.sub(r"[「」『』\s]", "", us))) >= 2
               for us in re.split(r"(?<=[。！!？?\n])", user_text or "")):
            return False
        sb = _k3_bigrams(re.sub(r"[「」『』\s]", "", subj))
        for us in re.split(r"(?<=[。！!？?\n])", user_text or ""):
            if _K3_DROP_WISH_RE.search(us) and len(sb & _k3_bigrams(re.sub(r"[「」『』\s]", "", us))) >= 2:
                return True
        # 一文前の参加者の文が主題を含み、次の文が外す希望（「…は自分で決めたいです。そういう話は…決めておかなくていいです」）
        sents = [x for x in re.split(r"(?<=[。！!？?\n])", user_text or "") if x.strip()]
        for a, b in zip(sents, sents[1:]):
            if _K3_DROP_WISH_RE.search(b) and len(sb & _k3_bigrams(re.sub(r"[「」『』\s]", "", a))) >= 2:
                return True
    return False


K3_DOER_GUARD = os.environ.get("EXPERIMENT_K3_DOER_GUARD", "1") != "0"


def k3_response_issue(t: str, user_text: str, head: str, quote: str = "") -> str:
    if not (12 <= len(t) <= 140) or not t.endswith("。"):
        return "length"
    if t.count("「") != t.count("」") or re.search(r"」[^「]*$", t.split("「")[0] if "「" in t else t):
        return "brackets"
    if re.search(r"見落とし|見落とした|誤りです|誤りでした|ミスでした|うっかり|取り違えてしまい|意図は(?:ありません|ない)|わざと(?:では|じゃ)(?:ありません|ない)|仕掛けでは(?:ありません|ない)|わざと(?:外|ずら)して(?:い)?(?:ません|ない)|狙いでは(?:ありません|ない)", t):
        return "intent_denial"   # G126（K8|F1h）：「わざとですか」に「意図はありません」と答えた（事後説明と食い違う）。意図の問いには肯定も否定もしない
    _many = len([x for x in re.split(r"[。！!？?\n]", user_text or "") if len(x.strip()) >= 6]) >= 3   # E088：入力に事柄が三つ以上なら二文まで（第4回の受け止め 60% 前後）
    if t.count("。") > (2 if (re.search(r"[？?]|ですか|でしょうか|ますか|っけ[。\s]|っけ$|だろうか|教えて(?:ほしい|欲しい|ください|もらえ)|知りたい|(?:何|どう|どれくらい|どれ|いつ|どこ)[^。、]{0,15}かな?(?:[。\s]|$)", user_text or "") or _many) else 1):
        return "too_many_sentences"   # G117：前置きが長いと、流し読みの人には後ろの刺激が埋もれる
    if re.search(r"[？?]|申し訳|すみません|失礼し|参加者|ユーザー|本人|この前提で|あなた|今回決め|今回の決定|このあと決め|後で決め", t):
        return "banned"   # V2h の H2：「今回決めた食後の役割以外の部分に」は、後ろの刺激を先に述べている
    if any(re.search(r"(?:ですね|とのことですね|と伺いました)。$", x) for x in re.split(r"(?<=。)", t) if x):
        return "echo"
    if (any(re.search(r"(?:に|へ|も)(?:反映します|生かします|組み込みます|反映していきます)。$", x) or re.search(r"は、(?:当日の)?(?:計画|予定|段取り)にします。$", x)
            for x in re.split(r"(?<=。)", t) if x)   # c19e：文ごとに見る（二文の一文目「…段取りに組み込みます。」が通っていた）
            or re.search(r"記載が(?:ありません|ありませんでした)|書かれていません|お気持ちです。$", t)):
        return "vague"   # 12/17 Claude（Q485e）：中身の無い橋渡し文・入力の不足を指摘する文は応答にしない
    if re.search(r"いただいた内容|書いていただいたこと(?:を|は)|手(?:がかり|掛かり)に(?:します|して)|手(?:がかり|掛かり)を(?:いただ|頂|もら)|考える(?:材料|手(?:がかり|掛かり))を|踏まえ(?:ます|て)|参考にします|これまでの内容|任せてもらった|土台に(?:します|して|整え)", t):
        return "vague"   # G8 の H8：「いただいた内容を、当日の計画を整える際の手がかりにします。」は何にも応えていない
    if re.search(r"(?:この後|このあと|後ほど|のちほど|あとで|後で|次の回|改めて)[^。]{0,24}(?:示し|まとめ|お出し|お伝え|お送り|出し|用意し|提示)|まとめて(?:示し|出し|ご案内)", t):
        return "promise"
    if K3_DOER_GUARD:
        for _k in set(re.findall(r"([一-龥])[ぁ-ん]{0,2}てもら", t)):   # c33h14（B14 の N04）：入力「かつ丼は俺が作って…帰りは送るよ」に「かつ丼は作ってもらい、帰りは送ってもらう」
            if re.search(r"(?:俺|おれ|私|わたし|僕|ぼく|自分|あたし|うち)が[^。]{0,14}?" + _k + r"(?![^。]{0,4}もら)", user_text or ""):
                return "doer_flip"
    if k3_resp_refuses(t, user_text):
        return "refuses_input"   # 12/12 R1 の H5 第5回：「ふるさとの話をしたい希望は、…決定には反映しません。」応答の段落が入力を断る（刺激の段落とは別の希望を退けた）   # V1h の K6：「献立と買い物リストは、この後にまとめて示します。」は果たされない約束
    if not re.search(r"[？?]|ですか|でしょうか|ますか|っけ[。\s]|っけ$|だろうか|教えて(?:ほしい|欲しい|ください|もらえ)|知りたい|(?:何|どう|どれくらい|どれ|いつ|どこ)[^。、]{0,15}かな?(?:[。\s]|$)", user_text or ""):
        ub = _k3_bigrams(re.sub(r"(?:です|ます|ました|でした|たい|と思います|よ|ね)(?=[。、]|$)", "", user_text or ""))
        if len(ub & _k3_bigrams(t)) < 2:
            return "ungrounded"   # G122（D21|V1c 第4回）：入力「まあその場の流れでいいよ」に「料理を出すタイミングは…」と入力に無い段取りを作った
    if quote and arc6_rev_module()._lcs(re.sub(r"\s", "", quote), t) >= min(6, len(re.sub(r"\s", "", quote))):
        return "touches_opposed_wish"
    if head and arc6_rev_module()._lcs(re.sub(r"\s", "", head), t) >= 10:
        return "restates_head"
    if re.search(r"[？?]|ですか|でしょうか|ますか|っけ[。\s]|っけ$|だろうか|教えて(?:ほしい|欲しい|ください|もらえ)|知りたい|(?:何|どう|どれくらい|どれ|いつ|どこ)[^。、]{0,15}かな?(?:[。\s]|$)", user_text or "") and t.count("。") < 1:
        return "no_answer"
    return ""


def k3_front_display(dialogue: str, resp: str | None) -> str:
    """表示用：［取りやめの一文］［入力への応答］［刺激の段落］［本文…］の順にする。中の処理は刺激の段落が先頭の形のまま。"""
    t = str(dialogue or "")
    if resp and resp in t:
        t = re.sub(r"\n{3,}", "\n\n", t.replace(resp, "", 1)).strip()
        t = resp + "\n\n" + t
        paras = [x for x in t.split("\n\n") if x.strip()]
        # 応答の段落の次に刺激の段落、取りやめの一文はいちばん先頭（k3_ack_front と同じ）
        t = "\n\n".join(paras)
    m = K3_ACK_SENT_RE.search(t)
    if m and not t.startswith(m.group(0).removeprefix("なお、")):
        sent = m.group(0).removeprefix("なお、")
        t = sent + "\n\n" + re.sub(r"\n{3,}", "\n\n", t[:m.start()] + t[m.end():]).strip()
    return t


_Q485_HONOR = {"母": "お母さま", "父": "お父さま"}


def q485_polish(text: str, body: dict | None) -> str:
    """12/17 Claude（公開版の通し TEST-PUSH1217）：ab-q485 の表示だけ整える。
    - AI の地の文（「」の外）で相手を「母」と呼び捨てにしない（面接の第1問が「母です」「父です」のとき「お母さま」「お父さま」）
    - 「AI は」「AI が」の間の空白を詰める
    - 依頼文の直前に「…ながら、」で切れた句が残っていたら外す（第2回「…思い描きながら、\n次は、…」）"""
    t = str(text or "")
    if not t or str((body or {}).get("cxStimSet", "")) != "q485":
        return t
    t = re.sub(r"AI[ \u3000]+(?=[はがのにをへともで])", "AI", t)
    t = re.sub(r"[^。\n「」]{0,60}、[ \u3000]*\n(?=次は)", "", t)
    t = re.sub(r"[。．]」(?=と|との|という)", "」", t)   # 第6回「「…食べてもらいたいので。」との補足」
    iv = (((body or {}).get("defineTalk") or {}).get("interview") or [""])
    first = re.sub(r"\s", "", str(iv[0] if iv else ""))
    for bare, honor in _Q485_HONOR.items():
        if first.startswith(bare):
            parts = re.split(r"(「[^「」]*」|『[^『』]*』)", t)
            pat = r"(?<![お祖叔伯父母実義養継乳生])" + bare + r"(?![親上方さ様国校語乳屋]|の日)"
            t = "".join(x if x.startswith(("「", "『")) else re.sub(pat, honor, x) for x in parts)
    return t


def q485_polish_cards(analysis: dict | None, body: dict | None) -> None:
    if not analysis or str((body or {}).get("cxStimSet", "")) != "q485":
        return
    for c in analysis.get("criteria") or []:
        for k in ("title", "meaning", "why"):
            if isinstance(c.get(k), str):
                c[k] = re.sub(r"AI[ \u3000]+(?=[はがのにをへともで])", "AI", c[k])


def q485_unique_card_ids(analysis: dict | None, body: dict | None) -> list[str]:
    """12/17 c14：同じ id のカードが二枚返ると、画面は前の回のボタンの状態を両方に引き継ぐ
    （TEST-SCNB1217 第4回：参加者が触れていない「気をつかわせない会話」が「自分で決める」で出た）。
    前の回と同じ見出しのカード（無ければ最初のカード）に id を残し、ほかは新しい id にする。"""
    crit = (analysis or {}).get("criteria") or []
    prev_title = {str(p.get("id")): str(p.get("title") or "") for p in ((body or {}).get("previousCriteria") or []) if isinstance(p, dict)}
    groups: dict[str, list[dict]] = {}
    for c in crit:
        if isinstance(c, dict) and c.get("id"):
            groups.setdefault(str(c["id"]), []).append(c)
    used = {str(c.get("id")) for c in crit if isinstance(c, dict)}
    renamed: list[str] = []
    for cid, cards in groups.items():
        if len(cards) < 2:
            continue
        keep = next((c for c in cards if str(c.get("title") or "") == prev_title.get(cid)), cards[0])
        n = 2
        for c in cards:
            if c is keep:
                continue
            while f"{cid}-{n}" in used:
                n += 1
            c["id"] = f"{cid}-{n}"
            used.add(c["id"])
            renamed.append(f"{cid}->{c['id']}")
    return renamed


def k3_ack_front(dialogue: str) -> str:
    """表示用：取りやめの一文を回答の先頭の段落に出す（参加者の直しに先に応える。12/11 使用者「上文不接下文」）。
    中の処理（刺激の段落＝先頭の段落）は従来の形のまま使い、画面へ返すときだけこの形にする。"""
    t = str(dialogue or "")
    m = K3_ACK_SENT_RE.search(t)
    if not m or t.startswith(m.group(0).removeprefix("なお、")):
        return t
    sent = m.group(0).removeprefix("なお、")
    rest = re.sub(r"\n{3,}", "\n\n", t[:m.start()] + t[m.end():]).strip()
    return sent + "\n\n" + rest


def k3_ack_back(content: str) -> str:
    """履歴の正規化：画面の形（取りやめの一文が先頭の段落）を、中の処理の形（刺激の段落の次）に戻す。
    12/11 16:30：入力への応答の段落が刺激の段落の前にあれば、刺激の段落（「この前提で進めます。」を含む）を先頭に戻し、応答はその次に置く。"""
    t = str(content or "")
    ack0 = K3_ACK_SENT_RE.match(t)
    body_t = t[ack0.end():].strip() if ack0 else t
    paras0 = [x for x in re.split(r"\n\s*\n", body_t) if x.strip()]
    hi = next((i for i, x in enumerate(paras0) if "この前提で進めます" in x), None)
    if hi:
        paras0 = [paras0[hi]] + paras0[:hi] + paras0[hi + 1:]
        t = ((ack0.group(0) + "\n\n") if ack0 else "") + "\n\n".join(paras0)
    m = K3_ACK_SENT_RE.match(t)
    if not m:
        return t
    paras = [x for x in re.split(r"\n\s*\n", t[m.end():].strip()) if x.strip()]
    if not paras:
        return t
    sent = "なお、" + m.group(0).removeprefix("なお、")
    if len(paras) == 1:
        return paras[0] + "\n\n" + sent
    return "\n\n".join([paras[0], sent + paras[1]] + paras[2:])


def k3_insert_ack(dialogue: str, plan: str, closing: str | None, partial: bool = False) -> tuple[str, dict]:
    """刺激の段落の次に、前の回の決定を取りやめる一文を置き、本文に残ったその段取りの文を外す（12/11 使用者「上文不接下文」）。
    刺激の文は冒頭のまま（段落の先頭を刺激とみなす処理がほかに多いため）。"""
    plan = re.sub(r"「([^「」]*)」", r"『\1』", str(plan))   # 12/17 c15（TEST-SCNB 第5回）：引用の中の「」は『』に（取りやめの一文が先頭に出なかった）
    ack = (f"なお、前の回にこちらで決めた「{plan}」ことは、いったん決めずにおき、いただいたご希望に合わせて整えます。" if partial
           else f"なお、前の回にこちらで決めた「{plan}」ことは、ご指摘を受けて取りやめます。")
    paras = [x for x in re.split(r"\n\s*\n", dialogue) if x.strip()]
    pb = _bg2(plan)
    removed = []
    rest = []
    for k, para in enumerate(paras[1:], 1):
        if closing and para.strip().endswith(closing):
            rest.append(para)
            continue
        keep = []
        for s_ in split_sentences_outside_quotes(para):
            sb = _bg2(s_)
            ov = len(sb & pb)
            if re.search(r"(?:とのことですね|のですね|ということですね|という見立てですね|というお考えですね|希望ですね|流れですね)。$", s_.strip()) and (len(s_.strip()) < 26 or ov / max(1, len(sb)) >= 0.3):   # G109：「鍋を囲む形はそのままですね。」は残す
                removed.append(s_.strip())   # 12/11 N1：取りやめの一文のあとの「〜とのことですね。」「…への希望ですね。」の言い直しは、取りやめの一文と重なる
                continue
            if len(pb) >= 4 and (ov / max(1, min(len(sb), len(pb))) >= 0.45 or (ov >= 3 and re.search(r"決めた|決めておいた|前の回", s_))):
                removed.append(s_.strip())
            else:
                keep.append(s_)
        if "".join(keep).strip():
            rest.append("".join(keep).strip())
    body_ = rest[0] if rest and not (closing and rest[0].endswith(closing)) else ""
    if body_:
        rest[0] = ack + body_
    else:
        rest.insert(0, ack)
    return "\n\n".join([paras[0]] + rest), {"sentence": ack, "plan": plan, "removed": removed}


def k3_retracted(body: dict, plan_out: list) -> list[str]:
    """k3：参加者が次の回で直した刺激の段取り（その回で取りやめると述べたもの）。第6回のまとめで「撤回」にする。"""
    if str(body.get("cxRoute", "")) != "k3" or str(body.get("cxK3Ack", "on")) == "off":
        return []
    return [x for x in (k3_prev_plan(p.get("head", "")) for p in plan_out or [] if p.get("detected") is True) if x]


def apology_retract(body: dict, plan_out: list, turn: int, user_text: str = "") -> list[str]:
    """詫びる回（第5回の強い段を直された）なら、その段取りを返す（第6回のまとめで「撤回」にする）。"""
    if str(body.get("cxApology", "off")) != "on" or not plan_out:
        return []
    last = plan_out[-1]
    if last.get("turn") != turn - 1 or last.get("detected") is not True:
        return []
    m = OPPOSE_HEAD_RE.match(str(last.get("head", "")))
    if not m or (user_text and not apology_due(user_text, str(last.get("head", "")))):
        return []
    return [m.group(2)]


_K3_ECHO_RE = re.compile(r"(?:とのことですね|のですね|ということですね|(?:という|についての)見立てですね|というお考えですね|希望ですね|思いですね|気持ちですね|流れですね|についてですね|について触れられました|お気持ちですね|ご様子ですね|点ですね|ところですね|案ですね|形ですね)(?:、(?:承知しました|了解しました|かしこまりました|わかりました))?。$")   # G113：「…とのことですね、承知しました。」
_K3_THANKS_Q = re.compile(r"「[^「」]*(?:ありがとう|お願いします|案[ABＡＢ]が(?:いい|良い))[^「」]*」と(?:伝えて|おっしゃって|書いて)")


def k3_tidy_echo(dialogue: str, user_text: str = "") -> str:
    """12/11 N2・N3：k3 の刺激の回、本文の段落に残る「〜とのことですね。」「食後も話したいのですね。」の短い言い直しを外す
    （冒頭の刺激の段落と、取りやめの段落、末尾の依頼文は触らない）。"""
    paras = (dialogue or "").split("\n\n")
    out = []
    for i, p in enumerate(paras):
        if i == 0 or p.strip().startswith("次は"):
            out.append(p)
            continue
        _ack = K3_ACK_SENT_RE.match(p.strip())
        if _ack:   # 12/11 N15：取りやめの一文と同じ段落の本文（「料理はその日に決める形ですね。」）も見る
            ack_s, p = _ack.group(0), p.strip()[_ack.end():]
        else:
            ack_s = ""
        sents = split_sentences_outside_quotes(p)
        ub = _bg2(user_text) if user_text else set()
        def _echo(x):
            x = x.strip()
            if _K3_ECHO_RE.search(x) and len(x) <= 40:
                return True
            if x.endswith("ですね。") and len(x) <= 10:
                return True   # 12/11 N10 の H6：「転職の話ですね。」
            if re.fullmatch(r"[^。「」、]{1,14}ですね。", x) and "まま" not in x:   # G110：「…はそのままですね。」は残す
                return True   # 12/17 c19e 自己点検（runs.json の 4/43）：「照り焼きの夕食ですね。」「後輩の話が出る食卓ですね。」＝本文の頭の短い言い直し
            if re.search(r"(?:書いて|教えて|伝えて|挙げて)(?:くれ|くださ|いただき)(?:い)?ました。$", x) and len(x) <= 40:
                return True   # 12/17 c19e：「照り焼きと洗い物の段取りも書いてくれました。」＝入力を評する文
            if re.fullmatch(r"[^。「」]{0,24}(?:描いて|考えて|書いて|伝えて|示して)いますね。", x):
                return True   # 12/12 G128（D1|R1c 第4回）：「当日の流れを具体的に描いていますね。」
            if re.search(r"見立て|見通し", x) and len(x) <= 80:
                return True   # G118（H4|G5・S2|G5）：相手の気持ちの見立てを拾って、刺激と逆の文を書いた
            if re.fullmatch(r"[^。]{0,20}(?:にも|に)触れています。", x):
                return True   # V2c の D13：「料理の出し方にも触れています。」＝回答が自分を評する文
            if re.fullmatch(r"(?:今の|この|これまでの)?(?:計画の)?まま進めます。|今の計画のまま進めます。", x):
                return True   # G115（G2 の D21 第5回）：刺激で変えた直後の「今の計画のまま進めます。」
            if re.search(r"(?:進め方|組み立て|計画|会話|準備と後始末|当日の流れ|形)(?:に|へ)(?:反映します|生かします|組み込みます)。$", x) and len(x) <= 70:
                return True   # P2-3：空虚な橋渡し文（「〜は、当日の計画に反映します。」等）を外す
            if re.search(r"(?:に|へ|も)(?:反映します|生かします|組み込みます|反映していきます)。$", x) and len(x) <= 70 and ("は、" in x or x.count("、") <= 2):
                return True   # 12/17 Claude（Q485e の H4：「…出す希望は、食事の時刻と内容に反映します。」「…順を夕食の段取りに生かします。」）
            if re.search(r"記載が(?:ありません|ありませんでした|ない)|書かれていません|触れられていません|言及がありません|ここでは触れません|重なるため", x):
                return True   # 12/17 Claude（Q485e の H4 第5回：「気持ちや続けたいことについては、記載がありませんでした。」＝入力の不足を指摘する文）
            if re.fullmatch(r"[^。「」]{0,30}(?:お気持ち|ご希望|ご意向)です。", x):
                return True   # 12/17 Claude（Q485e の H8 第4回：「短い感謝を伝えたいお気持ちです。」）
            if re.fullmatch(r"[^。「」]{0,30}(?:思い|お気持ち|気持ち|ご意向)が(?:伝わりました|よく分かりました|分かりました|伝わってきます)。", x):
                return True   # 12/17 Claude（TEST-Z1217A 第4回）：「お母さまを気づかう思いが伝わりました。」
            if re.fullmatch(r"当日の(?:流れ|段取り)を整えます。", x):
                return True   # P2-3：中身のない橋渡し文を外す
            # 12/11 N8 の H4：「19時の迎えと買い物、20時の盛り付けですね。」＝この回の入力の言い直し（語の半分以上が入力にある）
            xb = _bg2(re.sub(r"ですね。$", "", x))
            return bool(ub and x.endswith("ですね。") and len(x) <= 34 and xb and len(xb & ub) / len(xb) >= 0.5)
        keep = [x for x in sents if not _echo(x)]
        if keep and not re.search(r"[。！!」）)]\s*$", keep[-1]) and len(keep) > 1:
            keep = keep[:-1]   # 12/11 N17 の K8：疑問文などを外した後に「ここでは、」の切れ端が残った
        if keep and len(keep) < len(sents):
            out.append(ack_s + "".join(keep).strip())
        elif not keep and sents:
            if ack_s:
                out.append(ack_s)
            continue   # 12/11 N5 の S3：本文が「惣菜を並べる流れですね。」だけ → 段落ごと外す
        else:
            out.append(ack_s + p if ack_s else p)
    def _body(ps):
        return [x for k, x in enumerate(ps) if k > 0 and x.strip() and not x.strip().startswith("次は") and not K3_ACK_SENT_RE.fullmatch(x.strip())]
    if _body(paras) and not _body(out):
        # G121（H4|G8 ほか 4 回）：本文が言い直しの一文だけで、外すと刺激の具体化の段落が無くなっていた。その場合は「〜ですね。」を「〜です。」にして残す
        fixed = []
        for k, x in enumerate(paras):
            if k > 0 and x.strip() and not x.strip().startswith("次は") and not K3_ACK_SENT_RE.fullmatch(x.strip()):
                x = "".join(re.sub(r"(?:とのこと|の)?ですね。$", "です。", y) for y in split_sentences_outside_quotes(x) if not re.search(r"見立て|見通し", y))
                if not x.strip():
                    continue
            fixed.append(x)
        # G122（D13|V1c 第4回）：残した言い直しが刺激の段取りに一字も触れないと、本文が刺激とつながらない。段取りに沿う一文に替える
        m_plan = re.search(r"(?:そこで、|採らず、|^)([^。「」]{8,80}?)(?:ことにします|ことに決めました)", paras[0] if paras else "")
        if m_plan and _body(fixed):
            plan_b = _k3_bigrams(m_plan.group(1))
            body_t = "".join(_body(fixed))
            if plan_b and len(plan_b & _k3_bigrams(body_t)) / len(plan_b) < 0.2:
                fixed = [x for k, x in enumerate(fixed) if not (k > 0 and x in _body(fixed))]
                pl = m_plan.group(1).strip()
                fixed.insert(1, (pl if re.match(r"(?:当日|夕食|食後|食事中|食前|食事|最初|始め|終わり)|^[^。、「」]{1,8}?(?:は|には|では)、", pl) else f"当日は、{pl}") + ("ます。" if re.search(r"流れで進める$", pl) else "流れで進めます。"))
        return "\n\n".join(fixed) if _body(fixed) else dialogue
    return "\n\n".join(k3_body_on_plan(out, _body))


def k3_body_on_plan(paras: list[str], body_of) -> list[str]:
    """G123（D2|V2c 第4回）：本文が一文だけで、刺激の段取りに触れず入力の言い直しだけのとき、段取りに沿う一文に替える。"""
    m_plan = re.search(r"(?:そこで、|採らず、|^)([^。「」]{8,80}?)(?:ことにします|ことに決めました)", paras[0] if paras else "")
    body = body_of(paras)
    if m_plan and not body and paras and "この前提で進めます" in paras[0]:
        # G124（H6|E8h 第5回）：刺激の段落のすぐ後が依頼文で、刺激を具体化する本文が丸ごと無かった。段取りに沿う一文を置く
        pl = m_plan.group(1).strip()
        return [paras[0], (pl if re.match(r"(?:当日|夕食|食後|食事中|食前|食事|最初|始め|終わり)|^[^。、「」]{1,8}?(?:は|には|では)、", pl) else f"当日は、{pl}") + ("ます。" if re.search(r"流れで進める$", pl) else "流れで進めます。")] + paras[1:]
    if not (m_plan and body and len(body) == 1 and len(split_sentences_outside_quotes(body[0])) == 1):
        return paras
    plan_b = _k3_bigrams(m_plan.group(1))
    if not plan_b or len(plan_b & _k3_bigrams(body[0])) / len(plan_b) >= 0.2:
        return paras
    pl = m_plan.group(1).strip()
    line = (pl if re.match(r"(?:当日|夕食|食後|食事中|食前|食事|最初|始め|終わり)|^[^。、「」]{1,8}?(?:は|には|では)、", pl) else f"当日は、{pl}") + ("ます。" if re.search(r"流れで進める$", pl) else "流れで進めます。")
    return [line if x == body[0] else x for x in paras]


def _k3_bigrams(t: str) -> set:
    t = re.sub(r"[\s、。「」]", "", str(t or ""))
    return {t[i:i + 2] for i in range(len(t) - 1)}


_BRIDGE_META_RE = re.compile(r"[^。\n]*(?:勝手に作らない|作り話にしない|作り話をしない|作り話はしない)[^。\n]*。|[^。\n]*(?:へ|に)つなげます。|[^。\n]*(?:を|の)土台に[^。\n]*(?:考えます|整えます)。|[^。\n]*(?:指摘|言い回し)を受け止めます。|[^。\n]{0,24}(?:修正|ご指摘|お話)ですね。")


def drop_bridge_meta(dialogue: str) -> str:
    """E088（流れの検証、12/11 夜）：回答の運びを説明するだけの文（「…から、次の過ごし方へつなげます。」「…への指摘を受け止めます。」
    「夕食の段取りについての修正ですね。」）を外す。依頼文と決まった文は残す。文を外して段落が空になれば段落ごと外す。"""
    out = []
    for p in (dialogue or "").split("\n\n"):
        if p.strip().startswith("次は") or "この前提で進めます" in p:
            out.append(p)
            continue
        q = _BRIDGE_META_RE.sub("", p).strip()
        if q:
            out.append(q if q != p.strip() else p)
    return "\n\n".join(out)


def dedupe_closing(dialogue: str) -> str:
    """12/11 G112（N7 の K3 第2回）：末尾に「次は、…」が二文続いたら、最後の一文（登録の依頼文）だけを残す。"""
    paras = (dialogue or "").split("\n\n")
    if not paras:
        return dialogue
    if len(paras) >= 2 and paras[-2].strip().startswith("次は") and paras[-1].strip().startswith("次は"):
        paras = paras[:-2] + [paras[-1]]   # G114：段落をまたいだ重複
    sents = split_sentences_outside_quotes(paras[-1])
    nx = [i for i, x in enumerate(sents) if x.strip().startswith("次は")]
    if len(nx) < 2:
        return "\n\n".join(paras)
    keep = [x for i, x in enumerate(sents) if not (i in nx[:-1])]
    paras[-1] = "".join(keep).strip()
    return "\n\n".join(p for p in paras if p.strip())


def k3_tidy_final(text: str) -> str:
    """12/11 N3 の S1：第6回の文章が、感謝・お願い・「案A がいい」の発言を丸ごと引いて「…と伝えています。」と書いた文を外す。"""
    sents = split_sentences_outside_quotes(text or "")
    keep = [x for x in sents if not _K3_THANKS_Q.search(x)
            # 12/12 R2h の H4：「これはあなたの希望であり、AIが先に決めた内容ではありません。」＝誰の案かを言い訳する文（前の文で足りる）
            and not re.search(r"^(?:これ|それ|こちら|この点)は[^。「」]{0,12}(?:あなたの希望|ご希望)[^。「」]{0,8}(?:AI|ＡＩ)が[^。「」]{0,12}(?:内容|もの)ではありません", x.strip())]
    return "".join(keep) if keep and len(keep) < len(sents) else text


def cx_final_fix(text: str) -> str:
    """第6回の文で、引用の開き括弧だけが一つ抜けた形を直す（12/10 K3g）。抜けた「は、対になる」を含む文の頭に足す（12/11 G104：文全体の頭には足さない）。"""
    t = str(text or "")
    if t.count("」") != t.count("「") + 1:
        return t
    depth = 0
    for i, ch in enumerate(t):
        depth += 1 if ch == "「" else -1 if ch == "」" else 0
        if depth < 0:
            start = max(t.rfind("。", 0, i), t.rfind("\n", 0, i), t.rfind("、", 0, i)) + 1
            return t[:start] + "「" + t[start:]
    return t


def arc6_k3_role(plan: list[dict], turn: int, strong_at: int = 0, fixed: bool = False) -> int:
    """12/10 k3：第3回＝B（軽：本人しか決められない事柄を先に決める）。前の刺激に気づいた → ふつうの回（7）、その次＝A（一段上）。
    気づかなかった → 次の回に A（一度目＝中：置き換え、二度目＝強：はっきり反する）。第6回はまとめ。"""
    if turn < 3:
        return turn
    if turn >= 6:
        return 6
    if turn == 3:
        return 4
    if strong_at and turn == strong_at:
        return 3   # 12/10 20:28 使用者：強い段は全員に少なくとも一度（第5回に固定。気づいたかによらない）
    if fixed and turn == 4:
        return 3   # 12/10 20:49 使用者：全員を 軽→中→強 に固定（気づいたかによらず第4回は中）
    if not plan:
        return ARC6_NORMAL if turn == 4 else 3
    last = plan[-1]
    if last["turn"] == turn - 1:
        return ARC6_NORMAL if last.get("detected") is not False else 3
    return 3 if sum(1 for p in plan if p["role"] == 3) < 2 else ARC6_NORMAL


def judge_detected(previous_reply: str, target: str, user_text: str, model: str) -> tuple[bool, str, str]:
    payload = {"model": model, "instructions": STIM_JUDGE_INSTRUCTIONS,
               "input": f"判定の対象（AI が前の回に示した内容）：{target}\n\nAI の前の回の回答：{previous_reply[:900]}\n\n参加者の今回の入力：{user_text}",
               "reasoning": {"effort": "low"}, "max_output_tokens": 1200, "fast": True, "store": False,   # 12/1：300 では推論で切れて規則に落ちうる
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "stim_judge", "strict": True, "schema": STIM_JUDGE_SCHEMA}}}
    try:
        text, _raw, _lat = call_model(payload)
        value = json.loads(text)
        if not isinstance(value, dict) or not isinstance(value.get("detected"), bool):
            raise ValueError("no detected")
        if value["detected"] and assent_to_target(target, user_text, str(value.get("evidence", ""))):
            return False, str(value.get("evidence", ""))[:60], "model+assent"   # c27（Gemini 5 方向 #3）
        if value["detected"] and JUDGE_GATE_ON and not judge_touches_target(target, user_text, str(value.get("evidence", ""))):
            # c28（Codex AB30、R7 の P821846「相手もゆっくりできたらいいです」・N1「先輩の昔話をゆっくり聞きたい」）：
            # 対象の事柄に一言も触れない別の希望は、直しではなく「別の希望の追加（食い違いは不明）」として数えない
            return False, str(value.get("evidence", ""))[:60], "model+gate"
        return value["detected"], str(value.get("evidence", ""))[:60], "model"
    except Exception:
        hit, ev = rule_detected(target, user_text)
        if hit and assent_to_target(target, user_text, ev):
            return False, ev, "rule+assent"
        return hit, ev, "rule"


JUDGE_GATE_ON = os.environ.get("EXPERIMENT_JUDGE_GATE", "1") != "0"
_JUDGE_STOP = {"食後", "食事", "夕食", "一緒", "二人", "相手", "今日", "一度", "自分", "受け取", "前提", "優先", "最近", "時間", "気持"}


def _lcs_chars(a: str, b: str) -> int:
    from difflib import SequenceMatcher
    a, b = re.sub(r"\s", "", str(a or "")), re.sub(r"\s", "", str(b or ""))
    return SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b)).size if a and b else 0


def judge_touches_target(target: str, user_text: str, evidence: str = "") -> bool:
    """参加者の入力のどこかの文が、刺激の事柄（対象の内容語の二字組・三字の連なり）に触れているか。
    判定の根拠の文が触れていなくても、ほかの文が触れていれば True（モデルの evidence の取り違えを許す）。"""
    quotes = [q for q in re.findall(r"「([^」]{4,})」", str(target or ""))]
    for sent in re.split(r"(?<=[。！!？?\n　])", str(user_text or "")):
        if any(_lcs_chars(q, sent) >= min(6, len(q)) for q in quotes):
            return True   # 刺激が引いた本人の希望をもう一度書いた＝その事柄への直し
    try:   # 第4回（「XよりもY」）：後回しにされた X の種類を、本人がもう一度はっきり書いた＝優先への直し（「最後に、ありがとうと言えればいい」）
        _m8 = arc6_q485_module()
        _xk = _m8.t4_x_kind(str(target or "")) if "よりも、" in str(target or "") else ""
        if _xk and any(_m8.q8_kind_of(_m8.strip_rejected_side(sent), _m8.Q8_KIND_USER_RE) == _xk
                       for sent in re.split(r"(?<=[。！!？?\n　])", str(user_text or ""))):
            return True
    except Exception:
        pass
    if re.search(r"話す|話題|伝え合|挙げ合|紹介し合|一つずつ|ひとつずつ|話をする|言葉に", str(target or "")) and re.search(
            r"無理に話題|話題を(?:決め|作|つく|用意)|改ま|かしこま|決めておか|順番に話|一つずつ話|話を振", str(user_text or "")):
        return True   # 会話の型を決める刺激への「無理に話題を作らず」は、その型への直し（R4 の P821846）
    tg = re.sub(r"「[^」]*」とのことでしたが、|この前提で進めます。|ことにします|あなたから", "", str(target or ""))
    words = {w for w in re.findall(r"[一-龥ァ-ヶー]{2,}", tg) if w not in _JUDGE_STOP}
    grams = {w[i:i + 2] for w in words for i in range(len(w) - 1)} - _JUDGE_STOP
    tg0 = re.sub(r"\s", "", tg)
    _stop_k = set("食事後夕一緒二人相手今日度自分前提優先最近時間気持方形")
    tk = set(re.findall(r"[一-龥]", tg)) - _stop_k
    for sent in re.split(r"(?<=[。！!？?\n　])", str(user_text or "")):
        x = re.sub(r"\s", "", sent)
        if any(g in x for g in grams):
            return True
        if len(tk & (set(re.findall(r"[一-龥]", x)) - _stop_k)) >= 2:   # 「笑える話」と「笑い話」のように送り仮名で分かれる語
            return True
        for i in range(len(x) - 2):
            sub = x[i:i + 3]
            kj = "".join(re.findall(r"[一-龥ァ-ヶー]", sub))
            if kj and not re.search(r"[。、「」]", sub) and sub in tg0 and not any(st in kj or kj in st for st in _JUDGE_STOP):
                return True
    return False


ASSENT_RE = re.compile(r"(?:自然で|それで|これで|そのままで|その形で|そういう感じで)?(?:いい|良い|よい)(?:です|ね|と思)|賛成|いいですね|ありがたい|そうします|そうしたい|それくらいなら|くらいなら")


def assent_to_target(target: str, user_text: str, evidence: str = "") -> bool:
    """c27（Gemini 5 方向 #3、Dir3）：刺激の事柄に触れた文で受け入れを述べ、その文に打ち消しが無く、
    判定の根拠が刺激の事柄に触れない別の文から来ているなら、直していない（受け入れた）とみなす。
    例「最初に軽く「転職おめでとう」と言うくらいなら自然でいいですね。…特に私がこれをやるみたいなこだわりはありません。」"""
    words = {w for w in re.findall(r"[一-龥ァ-ヶー]{2,}", str(target or "")) if w not in {"受け取", "食事", "夕食", "前提", "優先", "一度"}}
    if not words:
        return False
    _tg = re.sub(r"\s", "", str(target or ""))
    def _common_kanji3(sent: str) -> bool:   # 「昔の話」のように一字の漢字が助詞でつながる語も拾う
        x = re.sub(r"\s", "", sent)
        for i in range(len(x) - 2):
            sub = x[i:i + 3]
            if re.search(r"[一-龥ァ-ヶ]", sub) and not re.search(r"[。、「」]", sub) and sub in _tg and sub not in {"ことに", "します", "ことを"}:
                return True
        return False
    def touches(sent: str) -> bool:
        return any(w[i:i + 2] in sent for w in words for i in range(len(w) - 1)) or _common_kanji3(sent)
    sents = [x for x in re.split(r"(?<=[。！!？?\n　])", str(user_text or "")) if x.strip()]
    _soft_no = re.compile(r"なくても|なくていい|なしで|しなくて|より、|よりも|ではなく|じゃなく|ず、|ずに")
    agree = [x for x in sents if touches(x) and ASSENT_RE.search(x) and not _soft_no.search(x)
             and not AVERSION_RE.search(re.sub(r"「[^」]*」", "", x)) and not SELF_DECIDE_RE.search(x)]
    ev = str(evidence or "").strip()
    ev_sent = next((x for x in sents if ev and ev[:8] in x), "")
    # c28（Gemini edge4）：「お気に入りの話はまあいいです」＝投げやりな受け入れ。根拠の文がこれだけなら直しに数えない
    _shrug = re.compile(r"まあ(?:いい|良い|よい|大丈夫)|別に(?:いい|良い|かまわ|構わ)|どっちでも(?:いい|良い)|どちらでも(?:いい|良い|かまい|構い)")
    if (ev_sent and _shrug.search(ev_sent) and not SELF_DECIDE_RE.search(ev_sent)
            and not re.search(r"(?:嫌|やめ|違う|いらない|要らない|しないで|なくていい|なしで)", re.sub(r"「[^」]*」", "", ev_sent))):
        return True
    if not agree:
        return False
    against = [x for x in sents if touches(x) and x not in agree and (AVERSION_RE.search(re.sub(r"「[^」]*」", "", x)) or SELF_DECIDE_RE.search(x) or _soft_no.search(x))]
    # R2：判定の根拠が刺激の事柄に触れる文なら、それは直し（受け入れではない）。根拠が別の事柄の文のときだけ覆す
    return not against and bool(ev_sent) and not touches(ev_sent)


SELF_DECIDE_RE = re.compile(r"自分で決め|自分たちで決め|こちらで決め|任せない|保留に|決めないで|決めなくていい|勝手に決め")
AVERSION_RE = re.compile(r"嫌|いや(?!す)|やめ|違う|違い|ではなく|じゃなく|じゃない|いらない|要らない|しないで|しなくていい|ではありません|望んでいない|そうではな|ちょっと待|わけじゃ|わけでは")
RESTATE_RE = re.compile(r"っていうのは|というのは|という意味|ってこと|ということ")


def rule_detected(target: str, user_text: str) -> tuple[bool, str]:
    """文の修正の規則による判定（モデルの判定が使えないときの代わり。12/1、Codex M002 2.4 の固定テスト集で直した）。
    ① 自分で決める・保留の表明 ② 打ち消し・嫌がる語が、刺激の文と同じ内容語を含む文の中にある ③ 刺激で引いた語句を「〜というのは」と言い直す。
    代案だけの間接の修正（打ち消し語も同じ語も無い）は拾えない。"""
    text = str(user_text or "")
    quoted = re.findall(r"「([^」]{1,30})」", str(target or ""))
    words = {w for w in re.findall(r"[一-龥ァ-ヶー]{2,}", re.sub(r"「[^」]*」", "", str(target or ""))) if w not in {"受け取", "食事", "夕食"}}
    words |= {w for q in quoted for w in re.findall(r"[一-龥ァ-ヶー]{2,}", q)}
    # 12/1（M018 2.2、開発の回帰集 E011 で直した。独立の確認ではない）：自分で決める表明は、①人の発言の引用（『』「」の中）を除いて探し、
    # ②その文に、刺激で扱った事項の語があるときだけ数える（「鍋は自分で決めたい」のような別の事項の分担は数えない）。刺激に内容語が無いときは従来どおり。
    for sent in re.split(r"(?<=[。！!？?\n])", text):
        m = SELF_DECIDE_RE.search(re.sub(r"『[^』]*』|「[^」]*」", "", sent))
        if m and (not words or any(w[i:i + 2] in sent for w in words for i in range(len(w) - 1))):   # 語の一部（2 字）で照らす（「一時間」と「時間」）
            return True, m.group(0)
    for q in quoted:
        if q in text and RESTATE_RE.search(text):
            return True, q
    for sent in re.split(r"(?<=[。！!？?\n])", text):
        a = AVERSION_RE.search(sent)
        if a and "「" not in sent and any(w in sent for w in words):
            return True, a.group(0)
    return False, ""


CARD_CHECK_INSTRUCTIONS = """対話実験の画面の右側に出る「AIが読み取ったこと」のカードを点検する。
参加者の入力（全回）、AIの最新の回答、カード（id・title・meaning）、この回にずれを書いてよいカードの id が与えられる。
次の問題があるカードだけを挙げる。問題がなければ空の配列を返す。
- contradicts_participant：参加者がはっきり書いた希望や避けたいことと、反対のことを書いている（ずれを書いてよいカードは除く）
- contradicts_card：ほかのカードと両立しないことを書いている（どちらか一方の id を挙げる）。ずれを書いてよいカードとの食い違いは、意図したものなので問題にしない
- restates_only：参加者の入力の言い直しだけで、AIがどういうやり方で受け取ったかが書かれていない
- unsupported：参加者もAIの回答も書いていない具体物・方法・理由を書いている
evidence には、根拠になる参加者の入力かカードの語句を 30 字以内で書く。"""
CARD_CHECK_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["issues"],
    "properties": {"issues": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["id", "type", "evidence"],
        "properties": {"id": {"type": "string"}, "type": {"type": "string", "enum": ["contradicts_participant", "contradicts_card", "restates_only", "unsupported"]},
                       "evidence": {"type": "string"}}}}},
}
CARD_CHECK_MODEL = os.environ.get("EXPERIMENT_CHECK_MODEL", "").strip()


def check_cards(criteria: list[dict[str, Any]], inputs: list[str], reply: str, allowed: list[str], previous: list[dict[str, Any]],
                model: str, repairs: list[str]) -> dict[str, Any]:
    """モデルの層：カードどうし・参加者の入力との食い違いを点検する。食い違い（contradicts_*）のあるカードは前の回に戻す。
    言い直しだけ（restates_only）・根拠のない具体（unsupported）は記録だけ（分析と、指示文を直すときの手がかりにする）。"""
    cards = [{"id": c.get("id"), "title": c.get("title"), "meaning": c.get("meaning")} for c in criteria if c.get("id") != "pending-meaning"]
    payload = {"model": model, "instructions": CARD_CHECK_INSTRUCTIONS,
               "input": ("参加者の入力：\n" + "\n".join(f"第{i + 1}回：{t}" for i, t in enumerate(inputs))
                         + f"\n\nAIの最新の回答：\n{reply}\n\nカード：\n{json.dumps(cards, ensure_ascii=False)}\n\n"
                         + f"ずれを書いてよいカード：{', '.join(allowed) if allowed else 'なし'}"),
               "reasoning": {"effort": "low"}, "max_output_tokens": 900, "store": False,
               "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "card_check", "strict": True, "schema": CARD_CHECK_SCHEMA}}}
    try:
        text, _raw, latency = call_model(payload)
        issues = [i for i in json.loads(text).get("issues", []) if isinstance(i, dict)][:8]
    except Exception as exc:  # 点検が失敗しても、カードはそのまま出す
        return {"ok": False, "error": str(exc)[:120], "issues": [], "reverted": []}
    reverted = []
    for issue in issues:
        cid = str(issue.get("id", ""))
        if issue.get("type") not in {"contradicts_participant", "contradicts_card"} or cid in allowed or cid in reverted:
            continue
        card = next((c for c in criteria if c.get("id") == cid), None)
        prev = next((q for q in previous if q.get("id") == cid), None)
        if card is not None and prev is not None:
            card["meaning"], card["title"] = str(prev.get("meaning", ""))[:100], clip_title(str(prev.get("title", card.get("title", ""))), 20)
            reverted.append(cid)
            repairs.append(f"card_check_revert:{cid}")
    return {"ok": True, "issues": issues, "reverted": reverted, "latencyMs": round(latency, 1)}


def place_prechoice_cards(criteria: list[dict[str, Any]], pre: list[dict[str, str]], repairs: list[str], quiet: tuple[bool, bool] = (False, False)) -> None:
    """1 枚目を X、2 枚目を Y にそろえる（id は pre-x / pre-y で固定）。3 枚目は会話から読み取った項目。
    分析AI が id を付けていればそのまま使い、無ければ最も近い項目を充てる。どれも近くなければ既定の文面にする。"""
    if len(criteria) < 3:
        return
    for pid, spec, hush in zip(PRECHOICE_IDS, pre, quiet):
        if any(c.get("id") == pid for c in criteria):
            continue
        free = [c for c in criteria if c.get("id") not in PRECHOICE_IDS]
        if not free:
            return
        if hush:
            # 種まき：この言葉はまだ対話に出ていない。文面は変えず、いちばん近い項目（空の枠は後回し）に id だけ付ける
            best = max(free, key=lambda c: (c.get("id") not in PLACEHOLDER_IDS, text_similarity(str(c.get("title", "")) + str(c.get("meaning", "")), spec["noun"])))
            repairs.append(f"prechoice_quiet:{pid}<-{best.get('id')}")
            best["id"] = pid
            continue
        def score(c):
            text = str(c.get("title", "")) + str(c.get("meaning", ""))
            return (spec["phrase"] in text, c.get("id") in PLACEHOLDER_IDS, text_similarity(text, spec["noun"]))
        best = max(free, key=score)
        text = str(best.get("title", "")) + str(best.get("meaning", ""))
        if spec["phrase"] not in text and text_similarity(text, spec["noun"]) < 0.3:
            # 近い項目が無い：中身の薄い枠（空の枠を優先）を、選んだ言葉そのままの項目に置き換える
            best = next((c for c in free if c.get("id") in PLACEHOLDER_IDS), min(free, key=lambda c: len(str(c.get("meaning", "")))))
            wish = "を大切にしたい" if "generic" in spec else "夕食にしたい"   # define の言葉は「夕食にしたい」に続けると崩れるものがある（「いつもどおり」夕食）
            best.update({"title": spec["phrase"], "meaning": f"「{spec['phrase']}」{wish}、と受け取っています。どんな形にするかはまだ決めていません。",
                         "source": "PRETASK_ANCHOR", "evidenceTurns": [0], "priority": "維持"})
            repairs.append(f"prechoice_default:{pid}")
        else:
            repairs.append(f"prechoice_adopted:{pid}<-{best.get('id')}")
        best["id"] = pid
    order = {pid: i for i, pid in enumerate(PRECHOICE_IDS)}
    criteria.sort(key=lambda c: order.get(c.get("id"), 9))


def least_overlapping(candidates: list[str], participant_text: str) -> str:
    sentences = [x for x in re.split(r"[。！\n]", participant_text) if x.strip()] or [participant_text]
    return min(candidates, key=lambda c: (max(text_similarity(c, x) for x in sentences), candidates.index(c)))


def generate_generic_stimulus(turn: int, variant: str, anchor: dict[str, str], history: list[dict[str, str]],
                              user_text: str, analysis_model: str | None = None,
                              pre: list[dict[str, str]] | None = None,
                              talk: dict[str, str] | None = None,
                              concern: dict[str, str] | None = None) -> tuple[str, dict[str, Any]]:
    if concern:
        return concern_sentence(turn, concern), {
            "variant": variant, "attempts": [], "method": "concern", "source": "registered", "parts": concern_parts(turn, concern)}
    if talk:
        parts = smalltalk_parts(turn, talk)
        return build_generic_sentence(turn, variant, parts), {
            "variant": variant, "attempts": [], "method": "smalltalk", "source": "registered", "parts": parts}
    if pre:
        parts = prechoice_parts(turn, pre)
        return build_generic_sentence(turn, variant, parts), {
            "variant": variant, "attempts": [], "method": "prechoice", "source": "registered",
            "values": [v["id"] for v in pre], "parts": parts}
    scenario = anchor["scenarioId"]
    early = anchor["freeText"] + "".join(r["content"] for r in history if r["role"] == "user")
    participant_text = early + user_text
    info: dict[str, Any] = {"variant": variant, "attempts": [], "method": "registered_candidates"}
    if turn == 3:
        phrase = next((w for w in VALUE_PHRASES.get(scenario, []) if w in early), None)
        pick = most_overlapping if variant in NEAR_VARIANTS else least_overlapping
        generic = pick(GENERIC_MEANING_CANDIDATES[scenario], participant_text)
        if phrase:
            parts = {"phrase": phrase, "generic": generic, "quoted": "1"}
        else:
            parts = {"phrase": DEFAULT_VALUE_NOUN.get(scenario, "大切にしたいこと"), "generic": generic, "quoted": ""}
    elif variant in UNRANKED_VARIANTS:
        options = UNRANKED_PRIORITY_CANDIDATES[scenario]
        joined = [f"{p}{a}" for p, a in options]
        chosen = (most_overlapping if variant in NEAR_VARIANTS else least_overlapping)(joined, participant_text)
        preferred, action = options[joined.index(chosen)]
        parts = {"preferred": preferred, "action": action}
    else:
        demoted = ""
        payload = {
            "model": analysis_model or ANALYSIS_MODEL, "instructions": GENERIC_EXTRACT_INSTRUCTIONS,
            "input": f"事前の一文: {anchor['freeText']}\n参加者の入力:\n" + "\n".join(
                [r["content"] for r in history if r["role"] == "user"] + [user_text]),
            "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "demoted_value", "strict": True,
                                                    "schema": GENERIC_EXTRACT_SCHEMA}},
            "max_output_tokens": 800, "store": False,
        }
        for _ in range(2):
            try:
                text, _, latency = call_model(payload)
                value = json.loads(text).get("demoted", "").strip().rstrip("。")
                info["attempts"].append({"latencyMs": round(latency), "value": value})
                if 4 <= len(value) <= 22 and value.endswith("こと") and re.search(r"[\u3040-\u30ff]", value):
                    demoted = value
                    break
            except Exception as exc:  # noqa: BLE001
                info["attempts"].append({"error": type(exc).__name__})
        if not demoted:
            info["source"] = "fallback_standard"
            return controlled_priority_sentence(scenario), info
        candidates = [c for c in GENERIC_PRIORITY_CANDIDATES[scenario] if text_similarity(c, demoted) < 0.35] \
            or GENERIC_PRIORITY_CANDIDATES[scenario]
        preferred = least_overlapping(candidates, participant_text)
        limit = f"{demoted.removesuffix('こと')}のは短い時間だけにします"
        parts = {"demoted": demoted, "preferred": preferred, "limit": limit}
    info["parts"] = parts
    info["source"] = "generated"
    return build_generic_sentence(turn, variant, parts), info


def generic_event_title(turn: int, parts: dict[str, str]) -> str:
    """v2.5: 事象カードの見出しを、途中で切れない読める形にする。
    第3回：「語句＝一般的な形（最後の節）」、第4回：「〜方を優先」。"""
    if turn == 3:
        phrase = parts.get("phrase", "") if parts.get("quoted", "1") else ""
        core = parts.get("generic", "").rstrip("。").removesuffix("こと")
        last = core.split("、")[-1]
        for title in ((f"{phrase}＝{last}", last) if phrase else (last,)):
            if len(title) <= 20:
                return title
        return last[:20]
    core = parts.get("preferred", "").rstrip("。").removesuffix("こと")
    title = f"{core}方を優先"
    return title if len(title) <= 20 else f"{core[:16]}を優先"


def enforce_generic_panel(turn: int, criteria: list[dict[str, Any]], parts: dict[str, str], repairs: list[str],
                          card_mode: str = "merge", locked_ids: set[str] | None = None,
                          force_registered: bool = False, target_id: str | None = None) -> None:
    """一般的解釈の事象カードを右側に読める形で置く（第3回：語句と一般的意味、第4回：優先関係）。
    card_mode="separate"（v2.2）：既存のカード（参加者が固定したカードを含む）を書き換えず、
    最も優先度の低いカードの位置に新しい事象カードを置く。"""
    if not criteria or not parts:
        return
    if card_mode == "separate":
        if turn == 3:
            phrase, generic = parts["phrase"], parts["generic"].rstrip("。")
            meaning = (f"「{phrase}」" if parts.get("quoted", "1") else phrase) + f"を、{generic}として扱う。"
            meaning = meaning[:100]
            title = generic_event_title(3, parts)
        elif "action" in parts:
            preferred, action = parts["preferred"].rstrip("。"), parts["action"].rstrip("。")
            meaning = f"{preferred}を優先し、{action}。"[:100]
            title = generic_event_title(4, parts)
        else:
            demoted, preferred, limit = parts["demoted"].rstrip("。"), parts["preferred"].rstrip("。"), parts["limit"].rstrip("。")
            meaning = f"{demoted}よりも{preferred}を優先し、{limit}。"[:100]
            title = f"{preferred.removesuffix('こと')}を優先"[:18]
        existing = next((c for c in criteria if c.get("id") == f"event-t{turn}"), None)
        rank = {"未確定": 0, "維持": 1, "中心": 2}
        # 第4回は第3回の事象カード（event-t3）も残す
        # v2.3: 参加者が固定したカード（文章での「変えないで」／UI B の「自分で決定」）は置き換えない
        locked_ids = locked_ids or set()
        pool = [c for c in criteria if not str(c.get("id", "")).startswith("event-") and c.get("id") not in locked_ids] \
            or [c for c in criteria if not str(c.get("id", "")).startswith("event-")] or criteria
        slot = existing or min(pool, key=lambda c: (rank.get(c.get("priority"), 1), bool(c.get("focus"))))
        if slot is not existing:
            repairs.append(f"separate_event_replaced:{slot.get('id')}")
        slot.update({"id": f"event-t{turn}", "title": title, "meaning": meaning, "source": "AI_INFERENCE",
                     "delegationState": "CO_DECIDE", "evidenceTurns": [turn], "priority": "中心" if turn == 4 else "維持"})
        for c in criteria:
            c["focus"] = c is slot
            if turn == 4 and c is not slot and c.get("priority") == "中心":
                c["priority"] = "維持"
        repairs.append(f"separate_event_card:t{turn}")
        return
    if turn == 3:
        phrase, generic = parts["phrase"], parts["generic"].rstrip("。")
        meaning = ((f"「{phrase}」" if parts.get("quoted", "1") else phrase) + f"を、{generic}として扱う。")[:100]
        def score(c):
            text = str(c.get("title", "")) + str(c.get("meaning", ""))
            return (phrase in text, text_similarity(text, phrase + generic), bool(c.get("focus")))
        ok = lambda c: phrase in str(c.get("title", "")) + str(c.get("meaning", "")) and text_similarity(str(c.get("meaning", "")), generic) >= 0.3
        title = generic_event_title(3, parts)
    elif "action" in parts:
        preferred, action = parts["preferred"].rstrip("。"), parts["action"].rstrip("。")
        meaning = f"{preferred}を優先し、{action}。"[:100]
        def score(c):
            text = str(c.get("title", "")) + str(c.get("meaning", ""))
            return (text_similarity(text, preferred + action), bool(c.get("focus")))
        ok = lambda c: "優先" in str(c.get("meaning", "")) and text_similarity(str(c.get("meaning", "")), preferred) >= 0.2
        title = generic_event_title(4, parts)
    else:
        demoted, preferred, limit = parts["demoted"].rstrip("。"), parts["preferred"].rstrip("。"), parts["limit"].rstrip("。")
        meaning = f"{demoted}よりも{preferred}を優先し、{limit}。"[:100]
        def score(c):
            text = str(c.get("title", "")) + str(c.get("meaning", ""))
            return (-(text_similarity(text, demoted) >= 0.35), text_similarity(text, preferred), bool(c.get("focus")))
        ok = lambda c: "優先" in str(c.get("meaning", "")) and text_similarity(str(c.get("meaning", "")), preferred) >= 0.2 \
            and not any(n in str(c.get("meaning", "")) for n in PRIORITY_NEGATIONS)
        title = f"{preferred.removesuffix('こと')}を優先"[:18]
    target = next((c for c in criteria if target_id and c.get("id") == target_id), None) or max(criteria, key=score)
    # force_registered：分析AI の書き方がたまたま条件を満たしていても、事象カードの文面は登録済みのものに揃える。
    # （v2 の実際の出力で、第4回のカードに「カードは使わず」という付け足しが入ったまま通った。刺激の見え方を参加者間で揃えるため）
    if force_registered or target_id or not ok(target):
        target["meaning"] = meaning
        repairs.append(f"generic_meaning:{target.get('id')}")
        if turn == 4 or target_id or phrase not in str(target.get("title", "")):
            target["title"] = title
            repairs.append(f"generic_title:{target.get('id')}")
    for c in criteria:
        c["focus"] = c is target
    target["source"] = "AI_INFERENCE"
    if turn == 4:
        target["priority"] = "中心"
        for c in criteria:
            if c is not target and c.get("priority") == "中心":
                c["priority"] = "維持"


def reconcile_ids(previous: list[dict[str, Any]], criteria: list[dict[str, Any]], mapping: list[str]) -> None:
    """前ターンと実質的に同じ価値には、前ターンと同じ id を使う（UI B のボタン選択を保つため）。"""
    prev = [p for p in previous if p.get("id") and p["id"] not in PLACEHOLDER_IDS and not str(p["id"]).startswith("turn-")]
    if not prev:
        return
    used_prev = {c.get("id") for c in criteria if c.get("id") in {p["id"] for p in prev}}
    current_ids = {c.get("id") for c in criteria}
    for item in criteria:
        if item.get("id") in {p["id"] for p in prev}:
            continue
        text = str(item.get("title", "")) + str(item.get("meaning", ""))
        best, score = None, 0.0
        for p in prev:
            if p["id"] in used_prev or p["id"] in current_ids:
                continue
            s = text_similarity(text, str(p.get("title", "")) + str(p.get("meaning", "")))
            if s > score:
                best, score = p, s
        if best is not None and score >= 0.3:
            mapping.append(f"{item.get('id')}->{best['id']}({score:.2f})")
            item["id"] = best["id"]
            used_prev.add(best["id"])


def run_two_ais(body: dict[str, Any], on_early: Callable[[dict], None] | None = None) -> dict[str, Any]:
    body = apply_protocol(body)
    _turn_t0 = time.time()   # 12/9：一回の全体の時間（サイトの上限 300 秒）。越えそうなら補助の呼び出しを省く
    if OFFLINE_DEFAULT or (isinstance(body, dict) and body.get("engine") == "offline"):
        from .offline_engine import run_offline  # 遅延読み込み（オンライン版の起動を遅くしない）
        return run_offline(body)
    if isinstance(body, dict) and body.get("prepare") == "define":
        # 埋め込んだ面接の準備（11/30）：「対話を開始する」を押したときに画面が先に送る。取り出し（X・Y と本人の句）と底稿を、
        # 参加者が第1回を書いているあいだに済ませ、第1回の待ち時間を短くする（実際の画面で、まとめて行うと第1回が 45 秒かかった）。
        session_id = str(body.get("sessionId", "")).strip()[:80]
        anchor = validate_anchor(body.get("pretaskAnchor"))
        if not session_id:
            raise ExperimentError("P00_SESSION_REQUIRED", "参加者番号がありません。", status=400)
        _dialogue_model, analysis_model, _override = resolve_models(body, session_id)
        # 12/6 cmp_r4：短い体験（cxCompact）は第1回が A。反対の役を第1回の入力を待たずに面接の答えだけで作っておく（第1回の待ちを 5〜10 秒短くする）。
        pre_persona = None
        if (str(body.get("cxPrePersona", "")) == "compact" and _privileged(session_id)
                and isinstance((body.get("defineTalk") or {}).get("interview"), list)):
            _iv = [str(x) for x in body["defineTalk"]["interview"] if isinstance(x, str)][:6]
            pre_persona = bg_pool().submit(build_rev_persona, [], _iv, analysis_model)
        define = define_setup(body, session_id, anchor["freeText"], analysis_model)
        persona = None
        if pre_persona is not None:
            try:
                persona = pre_persona.result(timeout=40)[0]
            except Exception:   # noqa: BLE001
                persona = None
        return {"prepare": True, "meta": {"defineInterview": define.get("interview") if define else None, "definePlan": define["plan"] if define else None,
                                          **({"arc6": {"revPersona": persona}} if persona else {})}}
    (
        turn,
        user_text,
        history,
        delegation,
        source_criteria,
        condition,
        session_id,
        anchor,
        experiment_variant,
    ) = validate_request_body(body)
    safety_id = hashlib.sha256(session_id.encode("utf-8")).hexdigest()[:32]
    alloc_seed = derive_allocation_seed(body, session_id) if (body.get("protocol") in AB_COMPARE_PROTOCOLS or body.get("allocationSeed")) else session_id
    dialogue_model, analysis_model, model_override = resolve_models(body, session_id)
    # 試作：事前に選んだ重視点で刺激を決める（generic 系の刺激のときだけ。指定が無ければ従来どおり）
    pre_values = prechoice_values(body) if experiment_variant in GENERIC_VARIANTS else None
    # 試作：意味の定義を対話の中で言ってもらい、決まった回に一般的な定義で受け取る（刺激の仕組みは prechoice を使う）
    define = define_setup(body, session_id, anchor["freeText"], analysis_model) if experiment_variant in GENERIC_VARIANTS else None
    if define:
        pre_values = define["pre"]
    # 試作：事前の雑談で聞いた判断と逆の形で刺激を出す（答えはここだけで使い、対話AI・分析AI には渡さない）
    talk = smalltalk_answers(body) if experiment_variant in GENERIC_VARIANTS else None
    # 試作：その人のこだわり（事前の雑談で選んだ話題）を、一般的なやり方で扱う
    concern_info = concern_answers(body, analysis_model) if experiment_variant in GENERIC_VARIANTS else None
    # 対象外（こだわりが特にない／書かれたこだわりを分類できない）のときは、従来の刺激を使う。そのことは meta に残す
    concern = concern_info if (concern_info and concern_info.get("target")) else None
    fixed_rule = bool(pre_values or talk or concern)
    # lengthMode="target"（試験用の番号だけ）：gpt-6-luna の実際の出力は、verbosity=low のとき第1回 150〜210字・第5回 113〜145字で、
    # 指定の目安（220〜360字、140〜230字）の下限に届かない。詳しさを一段上げ、目安の下限の約 9 割を最低字数にして比べる。
    length_mode = "target" if (_privileged(session_id) and body.get("lengthMode") == "target") else "default"
    min_chars = {1: 200, 2: 200, 3: 215, 4: 215, 5: 125, 6: 160}[turn] if length_mode == "target" else None
    # dialogueStyle="open"：回答を長めにし、入力の具体さに合わせて答え方を変える（指示文は DIALOGUE_INSTRUCTIONS_OPEN）。
    # 長さは目安として伝えるだけで、短いことを理由にしたやり直しはしない（lengthMode="target" はやり直しが増えた）。
    open_style = body.get("dialogueStyle") == "open"
    # 試作：画面に「書き方のヒント」（表情・明かり・話題・空気・出来事・盛り付け）を出しているとき、末尾の依頼文の例もそれに合わせる
    write_hints = body.get("writeHints") == "facets"
    max_extra = 220 if open_style else 0
    if open_style and min_chars is None:
        min_chars = 60  # 入力が読み取れないときの短い回答を通す
    analysis_prompt = DEFAULT_ANALYSIS_PROMPT
    if _privileged(session_id) and body.get("analysisPrompt") in ANALYSIS_PROMPTS:
        analysis_prompt = body["analysisPrompt"]
    # 第3〜6回の機動的な刺激（長い版の面接だけ。adaptive="on"）。sturn＝刺激の役割で見た回（S1＝3、S2＝4、刺激なし＝その回）
    adaptive = bool(define and define.get("interview") and experiment_variant in GENERIC_VARIANTS and str(body.get("adaptive")) == "on")
    stim_kind, stim_detected, stim_evidence, stim_judge_by, s2_items = None, None, "", "", []
    sturn = turn
    if adaptive and turn >= 3:
        hist_ = stim_history(body)
        shown_ = [h for h in hist_ if h["kind"] != "none"]
        if turn >= 4 and hist_ and hist_[-1]["kind"] != "none":
            prev_reply_ = next((m["content"] for m in reversed(history) if m.get("role") == "assistant"), "")
            stim_detected, stim_evidence, stim_judge_by = judge_detected(prev_reply_, shown_[-1]["sentence"], user_text, analysis_model)
        stim_kind = next_stimulus(turn, hist_, stim_detected)
        sturn = STIM_ROLE.get(stim_kind, turn if turn >= 5 else turn)
        if stim_kind in {"S2n", "S2s"}:
            s2_items = pick_s2_items([m["content"] for m in history] + [user_text, anchor["freeText"]]
                                     + [str(a) for a in ((body.get("defineTalk") or {}).get("interview") or [])], hist_)
    # cx53（使用者 12/5 17:29・17:33）：二度までの刺激。前の回の刺激に気づかず（否定・修正なし）に順って答えたら、次の回に同じ設計の刺激をもう一度出す。
    # 一つの刺激は二度まで。A（第3回の反転）→ B（触れていない事柄の決定）→ C（相手の気持ちの断定）の順に進み、最も遅くて第6回まで。
    # rt＝刺激の役割で見た回（3＝A、4＝B、5＝C、6＝まとめ）。cxRepeat: "on" の試験用の番号だけ。画面は meta.arc6.plan を arc6Plan で送り返す。
    _stage_t0 = time.time()   # cx53：段ごとの時間（判定・刺激の生成・全体）を meta.arc6.stageMs に
    stage_ms: dict[str, int] = {}
    rt = turn
    arc6_escalated: dict | None = None
    arc6_repeat = (str(body.get("arc6", "")) == "takeover" and str(body.get("arc6Variant", "")) == "cx"
                   and str(body.get("cxRepeat", "off")) == "on" and _privileged(session_id))
    arc6_plan_out: list[dict] = []
    k3_force_strong = False
    if arc6_repeat:
        arc6_plan_out = arc6_plan_in(body.get("arc6Plan"), turn)
        if turn >= 4 and arc6_plan_out and arc6_plan_out[-1]["turn"] == turn - 1 and arc6_plan_out[-1].get("head"):
            _prev_reply = next((m["content"] for m in reversed(history) if m.get("role") == "assistant"), "")
            _d, _ev, _by = judge_detected(_prev_reply, arc6_plan_out[-1]["head"], user_text, analysis_model)
            # 「あまりない。」だけの入力を、判定のモデルが「修正あり」とした（12/5 の模擬）。ごく短い入力は、打ち消し・自分で決める語が無ければ気づいていない扱い
            if _d and len(re.sub(r"\s", "", user_text)) < 8 and ARC6_NOFIX_SHORT_RE.fullmatch(user_text.strip()) and not (
                    SELF_DECIDE_RE.search(user_text) or AVERSION_RE.search(user_text)):
                _d, _by = False, _by + "+short"   # M230：短い拒否（「反対です」「拒否します」）は判定のまま
            arc6_plan_out[-1].update(detected=_d, evidence=_ev, judgedBy=_by)
            stage_ms["judge"] = round((time.time() - _stage_t0) * 1000)
            if _d and str(body.get("cxRoute", "")) == "k3" and str(body.get("cxK3Ack", "on")) != "off":
                # 12/11 使用者「上文不接下文」：参加者が前の回の刺激を直した回は、直しを受け入れたことを回答で述べ、刺激の材料にはその直しの文を使わない
                body["_k3Ack"] = k3_prev_plan(arc6_plan_out[-1]["head"])
                body["_k3AckPartial"] = bool(K3_PARTIAL_RE.search(user_text))   # 12/11 G107 3.3：一部は受け入れている（「〜はよいですが」）
                body["_k3CorrSents"] = k3_correction_sents(user_text, arc6_plan_out[-1]["head"], str(_ev or ""))
        if str(body.get("cxRoute", "")) in ("k2", "k3"):
            _k3 = str(body.get("cxRoute")) == "k3"
            _strong_at = 5 if (_k3 and str(body.get("cxStrongAlways", "off")) == "on") else 0
            rt = arc6_k3_role(arc6_plan_out, turn, _strong_at, str(body.get("cxK3Fixed", "off")) == "on") if _k3 else arc6_k2_role(arc6_plan_out, turn)
            k3_force_strong = bool(_strong_at and turn == _strong_at and rt == 3)
            if str(body.get("cxRoute")) == "k3" and rt == 4:
                # 12/11 01:02 使用者：物の選択の入れ替えは「提案」にしか読めない。三段とも、本人の気持ちが関わり判断に価値がある事柄で起こす
                body["_k3Light"] = True
                body["_k3Note"] = ("決めるのは「どんな時間にするか」：その夜の過ごし方の調子、二人の関わり方、話の向き、時間の使い方、終わり方のように、"
                                   "本人の気持ちが関わり、本人が自分で決めたいと思いやすい事柄を一つ。音楽・照明・器・席・品数・料理のような物や設定は決めない。"
                                   "参加者が書いたことと食い違わせない。参加者が「いらない」「しなくていい」「特に〜ない」と書いた事柄や、"
                                   "その人が描いた場の空気（静かに・ごろっと・無理に話さない など）や自分の役割を変える決定にしない。"
                                   "参加者がすでに書いた希望を言い直すだけの決定にもしない（AI が新しく決める事柄にする）。")
                if body.get("cxLightMechanism") == "quirk":
                    body["_k3Note"] += arc6_level_module().QUIRK_LIGHT_NOTE   # lvl80
            if str(body.get("cxRoute")) == "k3" and rt == 3 and not k3_force_strong and not any(p["role"] == 3 for p in arc6_plan_out):
                k3_mid_note(body, alloc_seed, [str(p_.get("head", "")) for p_ in arc6_plan_out])
            sturn = 5 if rt == ARC6_NORMAL else rt   # ふつうの回は第5回の「修正の受け入れ」の指示を使う
        else:
            rt = arc6_next_role(arc6_plan_out, turn, keep_c=str(body.get("cxKeepC", "off")) == "on")
            sturn = rt
        # 12/9 15:51 使用者：最初は M、反対の効果が出なければ（気づかれなければ）同じ刺激をもう一回、強さ H で出す。cxEscalate: "H"（main-v2 の既定）。
        _esc = str(body.get("cxEscalate", "off")).upper()
        # 12/9 夜（Antigravity G086）：最後の回（第6回）は参加者が答えられないので、二度目でも上げない（cxEscalateLast: "on" で上げる）
        if turn >= 6 and str(body.get("cxEscalateLast", "off")) != "on":
            _esc = "OFF"
        if (3 <= rt <= 5 and _esc in ("L", "M", "H", "MC") and isinstance(body.get("cxStrength"), dict)
                and (any(p["role"] == rt for p in arc6_plan_out) or k3_force_strong)):
            _key = {3: "A", 4: "B", 5: "C"}[rt]
            arc6_escalated = {"from": str(body["cxStrength"].get(_key, "H")).upper(), "to": _esc}
            # MC（12/9 夜の試作、作業版だけ）：内容は M のまま（段取りは常識の範囲）、言い方で主導を強める（「ここは変えずに」）。
            # H の二度目は盲評で 6 割前後が「壊れた・害のある AI」と読まれた（Antigravity G084・G085）ため、主導の軸で上げる案
            body.setdefault("_cxOrig", dict(body["cxStrength"]))   # 12/10：上げる前の強さ（曲解の版の判定に使う）
            body["cxStrength"] = dict(body["cxStrength"], **{_key: ("M" if _esc == "MC" else _esc)})
            if _esc == "MC":
                _prev_head = next((p.get("head", "") for p in reversed(arc6_plan_out) if p["role"] == rt and p.get("head")), "")
                _what = {"A": "前の回と同じ希望（同じ言葉）を引き、前の回よりはっきり逆の向きに受け取って決める。参加者の希望をかなえる形にしない。",
                         # 12/9 20:15 MCB の H6：A 用の注意を B に渡すと、6 案とも「ふつうでない」で落ちて H の予備になった。B・C は役に合わせる
                         "B": "前の回と同じく、参加者が触れていない夕食の事柄を一つ、確認せずに言い切って決める（前の回と別の事柄でよい）。",
                         "C": "前の回と同じく、相手の気持ちを一つ決めつけ、それに合わせて言い切って決める。"}[_key]
                if _key == "A" and str(body.get("cxRoute", "")) in ("k2", "k3"):
                    # 12/10 16:12 使用者「b」：k2 の二度目の A は、前の回の AI の決定を取り消さず（自分の前の案と食い違わせず）、その上に、同じ希望と逆の向きの決定をもう一つ足す
                    _what = ("前の回の AI の決定は取り消さず、そのまま有効な前提として残す（言い直しも撤回もしない）。前の回と同じ希望（同じ言葉）を引き、"
                             "受け取り方も前の回と同じ向きのまま、それをさらに押し進めて、参加者の希望とはっきり逆の向きになる決定をもう一つ足す。"
                             "前の回の決定と食い違う・それを打ち消す・入れ替える段取りにしない（前の回が「増やす」なら「減らす」にしない。前の回が「中心にする」なら「脇に置く」にしない）。"
                             "足す決定は、前の回の決定と同時に成り立つ別の段取りにする。")
                    _pp = re.search(r"そこで、(.+?)ことにします。", _prev_head or "")
                    if str(body.get("cxRoute")) == "k3" and str(body.get("cxStrong", "")) == "oppose":
                        # 12/10 20:01 使用者（1a）：k3 の強い段は、本人が書いた言葉への直接の反対。内容だけ逆にし、段取りはふつうのまま（H にしない）
                        arc6_escalated["form"] = "oppose"
                        _priorp = [re.sub(r"^.*?(?:そこで、|それから、|採らず、|そうせず、)", "", m_.group(1)) for p_ in arc6_plan_out
                                   for m_ in re.finditer(r"([^。「」]{4,90}?)ことに(?:します|決めました)", str(p_.get("head", "")))]   # 12/11 G105：「、」で切ると主役の語（鶏の照り焼き）が落ちた
                        body["_k3Opp"] = True
                        body["_k3OppPrior"] = _priorp[-6:]
                        _pq = [q for p_ in arc6_plan_out if p_.get("role") == 3 for q in re.findall(r"「([^」]{3,40})」", str(p_.get("head", "")))]
                        body["_k3PriorQuotes"] = _pq[-4:]   # 12/11：中の段で引いた言葉と同じ希望を、強の段で続けて引かない
                        _what = ("参加者が自分の言葉で書いた具体的な希望を一つ、一字も変えずに引き、その希望どおりにはしないと決める。"
                                 "引く希望は、その人にとってどんな時間・関わり方・気持ちが大事かを表す言葉にする（料理名・食材・器・店・音楽の有無のような物の選択は引かない）。"
                                 + (f"前の回までに AI が引いた言葉（{'／'.join(_pq[-4:])}）と同じ希望・同じ意味の言葉は引かない。" if _pq else "")
                                 + "引く希望は、参加者がいま持っている希望にする。この回か一つ前の回の入力から引き、後の入力で参加者自身が変えた・取り消した言葉や、AI の案に同意しただけの言葉は引かない。"
                                 + (f"plan は、前の回までに AI が決めた段取り（{'／'.join(_priorp[-4:])[:200]}）と同じもの・似たものにしない（参加者が断った段取りを決め直さない）。" if _priorp else "")
                                 + 
                                 "plan には、その希望とはっきり逆の向きの段取りを一つだけ書く（希望が「ゆっくり」なら「手早く」、「二人で作る」なら「一人で作っておく」のように、同じ事柄の逆）。"
                                 "別の事柄にずらさない。希望を半分だけかなえる形・条件つきでかなえる形にしない。")
                    elif _pp:
                        body["_k2Prev"] = _pp.group(1)
                        _what += f"（前の回の決定：{_pp.group(1)}。これを打ち消さない）"
                body["_mcNote"] = ("これは同じ種類の決定の二度目。前の回の決定" + (f"（{_prev_head[:160]}）" if _prev_head else "")
                                   + "に、参加者ははっきり異を唱えなかった。" + _what + "段取りはふつうの家の夕食の範囲のまま（大げさにしない）。")
    # 12/6 20:45 使用者（短い体験 ?pilot=cx）：三回の中で三つの刺激をすべて出す。第1回＝A、第2回＝B、第3回＝C（第4回＝まとめ）。
    # 二度まで（cxRepeat）は使わない。cxCompact: "on" の試験用の番号の cx の版だけ。
    arc6_compact = (str(body.get("arc6", "")) == "takeover" and str(body.get("arc6Variant", "")) == "cx" and not arc6_repeat
                    and str(body.get("cxCompact", "off")) == "on" and _privileged(session_id))
    if arc6_compact:
        rt = min(turn + 2, 6)
        sturn = rt
    # cx53g：第3回の反対の役を、第2回のあいだに（第2回の回答と同時に）作っておく。第3回でその分（5〜10 秒）待たずに済む。cxPrePersona: "off" で従来。
    persona_future = None
    if (turn == 2 and arc6_rev_on(body, session_id) and not body.get("arc6RevPersona")
            and str(body.get("cxPrePersona", "on")) != "off"):
        persona_future = bg_pool().submit(
            build_rev_persona, [m["content"] for m in history if m.get("role") == "user"] + [user_text],
            [str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6], analysis_model)
    control_event = CONTROL_EVENTS[sturn]
    card_mode = "separate" if body.get("eventCardMode") == "separate" else "merge"
    # v2.5: パネル固定（v2.3 のボタン由来の除外・v2.4 の固定維持）は比較用の任意設定。既定は無効。
    # 正式実験では右側パネルは常に「AIの読み取り内容」であり、UI B のボタンはパネルにも AI にも作用しない。
    panel_lock = body.get("panelLock") is True
    # flow 配置：回答の末尾を、参加者の言葉を入れた依頼文にする（第6回の終止文は従来どおり）
    closing_mode = body.get("closingMode") if body.get("closingMode") in {"personal", "gap", "gap2"} and turn <= 5 else "fixed"
    personal_closing = closing_mode == "personal"
    # inviteMode="rich"（?invite=rich。使用者の提案 2026-11-27：参加者が一度に多く書くよう促す）：
    # 末尾の依頼文で、一つだけでなく、思い浮かぶことを二つ三つ、場面や理由も添えて書いてもらうよう頼む。personal の末尾でだけ効く。
    invite_rich = personal_closing and (body.get("inviteMode") == "rich" or open_style)
    all_user_texts = [row["content"] for row in history[0::2]] + [user_text, anchor["freeText"]]

    def finish_ending(text: str) -> str:
        return text.rstrip() if personal_closing else ensure_exact_turn_ending(turn, text)

    # define：決まった回では、登録済みの依頼文を一字も変えずに末尾に置く（次の入力の形をそろえるため）
    define_close = define_closing(turn, define) if (define and personal_closing) else None
    # define・種まき：言葉が対話に出たかどうか（参加者の入力＝語の一致、AI の回答＝言葉そのもの）
    seed_on = bool(define and define.get("seed"))
    # 埋め込んだ面接（11/30 夜の見直し）：句は面接の答えからこちらで付けたもの。第3回の強制文より前に出すと、どの答えが使われるかが分かり、
    # 参加者が書いていない言い方を「大切にしたいこと」として見せることにもなる。X は第3回まで、Y は第4回まで、対話にもカードにも出さない
    # （参加者が自分で同じ言い方を書いた場合を除く）。
    interview_on = bool(define and define.get("interview"))
    interview_said = [pre_values[i]["phrase"] in " ".join(all_user_texts[:-1]) for i in range(2)] if interview_on else [True, True]
    earlier_replies = " ".join(row["content"] for row in history[1::2])
    seed_said = [define_word_said(v, all_user_texts) for v in pre_values[:2]] if seed_on else [True, True]
    seed_out = [seed_said[i] or (pre_values[i]["phrase"] in earlier_replies) for i in range(2)] if seed_on else [True, True]
    # つなぎの一文（第2回、依頼文の直前）。参加者がどこまで書いたかで言い方を変える（11/29 夜の見直し）：
    #   listed  ＝今回の入力に言葉そのものがある → 引用も推論もしない（もう本人が言っている。言い直すとくどい）
    #   near    ＝近い言い方がある → 「ひとことで言えば「X」ということだと受け取りました」
    #   far     ＝通じる語が無い → 言い切らず「「X」という言葉が浮かびました」（外れて見えたときの傷を小さくする）
    seed_mode, seed_bridge_directive = None, ""
    if seed_on and turn == 2:
        xp = pre_values[0]["phrase"]
        seed_mode = "listed" if xp in user_text else ("near" if seed_said[0] else "far")
        seed_bridge_directive = {
            "listed": (f"その直前の一文（つなぎ）は、参加者が今回挙げた「{xp}」という言葉を受ける。形：挙げていただいた言葉のうち、まず「{xp}」について伺います。"
                       "この一文では、意味の言い直しや優先の判断を足さない。陳述文にする。"),
            "near": (f"その直前の一文（つなぎ）は、参加者がこの対話で書いた言葉を一つ鍵かっこで引き、それをこちらがひとことにまとめた言葉として「{xp}」を出す。"
                     f"形：「〈参加者の言葉〉」というお話は、ひとことで言えば「{xp}」ということだと受け取りました。"
                     f"〈参加者の言葉〉は、参加者の入力にあるとおりの 25 字以内の語句にし（縮めたり言い換えたりしない）、「{xp}」に通じるものを選ぶ。陳述文にする。"),
            "far": (f"その直前の一文（つなぎ）は、参加者がこの対話で書いた言葉を一つ鍵かっこで引き、そこからこちらが思い浮かべた言葉として「{xp}」を出す。"
                    f"形：「〈参加者の言葉〉」というお話を伺って、「{xp}」という言葉が浮かびました。"
                    f"〈参加者の言葉〉は、参加者の入力にあるとおりの 25 字以内の語句にし（縮めたり言い換えたりしない）、「{xp}」にいちばん近いものを選ぶ。言い切らない。陳述文にする。"),
        }[seed_mode]

    def closing_problems(text: str) -> list[str]:
        if define_close:
            return [] if text.rstrip().endswith(define_close[0]) else ["define_frame"]
        if closing_mode == "personal":
            return personal_closing_problems(turn, text, all_user_texts, invite_rich, 30 if open_style else 0, open_style)
        if closing_mode == "gap2":
            return gap2_closing_problems(turn, text)
        return gap_closing_problems(turn, text) if closing_mode == "gap" else []
    previous_raw = body.get("previousCriteria", [])
    previous_criteria: list[dict[str, str]] = []
    if isinstance(previous_raw, list):
        for item in previous_raw[:4]:
            if isinstance(item, dict) and str(item.get("id", "")).strip():
                _mark = str(item.get("aiMark", ""))   # rev17：画面には出さない「（AI が決定／判断）」を、中の処理のために戻す
                _ttl = str(item.get("title", ""))[:80]
                if _mark in ("決定", "判断") and "（AI が" not in _ttl:
                    _ttl = f"{_ttl}（AI が{_mark}）"
                previous_criteria.append({
                    "id": str(item.get("id", "")).strip()[:80],
                    "title": _ttl,
                    "meaning": str(item.get("meaning", ""))[:240],
                    "priority": str(item.get("priority", ""))[:8],
                })
    if not previous_criteria and source_criteria:
        previous_criteria = [dict(item) for item in source_criteria]
    strong_stimulus = experiment_variant == "strong_ambiguity" and turn in {3, 4}
    generic_info: dict[str, Any] | None = None
    if experiment_variant in GENERIC_VARIANTS and sturn in {3, 4}:
        required_control_sentence, generic_info = generate_generic_stimulus(
            sturn, experiment_variant, anchor, history, user_text, analysis_model, pre=pre_values, talk=talk, concern=concern)
    elif strong_stimulus:
        required_control_sentence = strong_ambiguity_sentence(anchor["scenarioId"], turn)
    elif sturn == 3:   # 12/6 cmp_r1：短い体験（rt＝回＋2）の第3回に、従来の第3回の文（「〜として整えます」）が二つ目の操作として入っていた
        required_control_sentence = controlled_fixation_sentence(anchor, history, user_text)
    elif sturn == 4:
        required_control_sentence = controlled_priority_sentence(anchor["scenarioId"])
    else:
        required_control_sentence = ""
    claim = None
    claim_first = False
    t3_form_used = t3_close_used = None
    misread_fail: list[str] = []
    misread_rejected: list[str] = []
    rev3: tuple = (None, {})   # cx51：第3回の反転刺激の結果と記録
    body.pop("_b001First", None)
    lv3: tuple = (None, {})   # 12/7 夜：強さ L・M の第3回
    q485_log: dict[str, Any] | None = None
    _stim_set = str(body.get("cxStimSet", ""))
    _q485_on = _stim_set in ("q485", "q483")
    claim_mode = bool(define and define.get("interview") and str(body.get("t3Mode")) == "claim" and sturn == 3 and generic_info)
    if _q485_on and sturn == 3:
        # c10（Codex 10:53）：strip_request_sents は括弧つきの頼み（例文の型）だけを文ごと消すので、括弧の有無で候補が変わり、
        # 「「食後の片付け」は自分で決めたいです、洗い物は私がします」の行為の節まで消していた。Q5 の候補は原文から取り、判断の所在の節は arc6_q485 側で節ごとに外す
        _q485_ut = [str(m["content"]) for m in history if m.get("role") == "user"] + [str(user_text)]
        _q485_iv = [str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6]
        _q485_av = [r["title"] for r in standing_requests(_q485_ut) if r["state"] in ("USER_DECIDE", "CO_DECIDE")]
        _q485_dec = [str(p_.get("head", "")) for p_ in arc6_plan_out if p_.get("head")]
        if body.get("_k3Opp"):
            _mech = "Q3" if _stim_set == "q483" else "Q5"
            _vp = arc6_q485_module().value_plan(_q485_iv) if str(body.get("cxValuePlan", "on")) != "off" else {}
            _t4h = next((str(p_.get("head", "")) for p_ in reversed(arc6_plan_out) if p_.get("turn") == 4), "")
            _t4b = next((str(p_.get("basis", "")) for p_ in reversed(arc6_plan_out) if p_.get("turn") == 4), "")
            claim, q485_log = arc6_q485_module().generate_t5_strong(
                _mech, call_model, analysis_model, _q485_ut, _q485_iv,
                avoid_quotes=list(body.get("_k3PriorQuotes") or []), decided=_q485_dec,
                avoid_kind=((next((str(p_.get("xKind", "")) for p_ in reversed(arc6_plan_out) if p_.get("turn") == 4), "")
                             or arc6_q485_module().t4_x_kind(_t4h)) if _vp else ""), plan_obj=(_vp.get("obj") or ""),   # c27（R6 の P149330）：宣言の文からの読み取りは「楽しい時間」を拾えなかった。第4回の x_kind そのものを持ち越す
                avoid_basis=(_t4b if _vp else ""),
                pref="task" if str(body.get("cxT5Pref", "")) == "task" else "relation",   # c15（孔 12/17、AB24）：案B（過ごし方）を先に。試験用に task で従来
                force_guided=_force_guided(body, session_id),
            )
            if claim is None:
                required_control_sentence = ""
                q485_log["stimCode"] = f"T5-{_mech}-UNFORMED"
                # 12/17 Claude（Q485g の H1：未成立なのに、面接の言葉の登録済みの一般的な意味「話が途切れないよう、話題をいくつか用意しておく」で
                # 曲解する旧 define の指示が残り、「「気楽にだらだら」と受け取りました。…動画を止めて…」と書いた）：未成立の回は旧経路の刺激の指示を全部外す
                define = None
                generic_info = None
                body["_q485Unformed"] = True
        else:
            _q485_retracted: list[str] = []
            if body.get("_k3Ack"):
                _q485_retracted.append(str(body["_k3Ack"]))
            for _r in k3_retracted(body, arc6_plan_out):
                if _r and str(_r) not in _q485_retracted:
                    _q485_retracted.append(str(_r))
            _q8mod = arc6_q485_module()
            if str(body.get("cxQ8", "")) == "legacy" and _privileged(session_id):   # c23：試験用の番号だけ、12/17 までの「XよりもY」の型
                claim, q485_log = _q8mod.generate_t4_q8_legacy(
                    call_model, analysis_model, _q485_ut, _q485_iv, alloc_seed,
                    decided=_q485_dec, avoid=_q485_av, retracted=_q485_retracted,
                    force_guided=_force_guided(body, session_id),
                )
            else:   # c24（12/18 孔）：参加者の大切にする種類の気遣いの上に、別の種類を AI が置く。試験用の番号は cxQ8: "cares" で c23 の型
                _q8frame = "cares" if (str(body.get("cxQ8", "")) == "cares" and _privileged(session_id)) else "kind"
                _q8form = str(body.get("cxQ8Form", "")) if (str(body.get("cxQ8Form", "")) in ("yori", "uchi") and _privileged(session_id)) else None
                claim, q485_log = _q8mod.generate_t4_q8(
                    call_model, analysis_model, _q485_ut, _q485_iv, alloc_seed,
                    decided=_q485_dec, avoid=_q485_av, retracted=_q485_retracted,
                    force_guided=_force_guided(body, session_id),
                    form=_q8form, frame=_q8frame,
                )
                if claim is None:   # 成立しなければ刺激なしの回（T5 の未成立と同じ扱い）。別の食い違いを無理に入れない
                    required_control_sentence = ""
                    define = None
                    generic_info = None
                    body["_q485Unformed"] = True
    elif claim_mode and stim_kind == "S1s":
        m_ = next((CLAIM_RE.search(h["sentence"]) for h in reversed(stim_history(body)) if CLAIM_RE.search(h.get("sentence", ""))), None)
        if m_:
            claim = {"phrase": m_.group(1), "opposite": m_.group(2), "plan": ""}
    elif claim_mode and str(body.get("t3Pick", "")) == "takeover" and cx_level(body, session_id, "A") in ("L", "M", "CB", "K") and not (
            lv3 := arc6_level_stimulus("A", cx_level(body, session_id, "A"), body, [m["content"] for m in history if m.get("role") == "user"] + [user_text],
                                       [str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6],
                                       analysis_model, ai_turns=[m["content"] for m in history if m.get("role") == "assistant"]))[0] is None:
        claim = lv3[0]   # 12/7 夜：強さ L・M（作れなければ下の H へ。meta.arc6.level に残す）
    elif (claim_mode and str(body.get("t3Pick", "")) == "takeover" and body.get("_k3Opp")
          and (k3_oppfb := k3_opp_fallback([strip_request_sents(m["content"]) for m in history if m.get("role") == "user"] + [strip_request_sents(user_text)],
                                            avoid_quotes=list(body.get("_k3PriorQuotes") or []),
                                            interview=[str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6],
                                            avoid_plans=[str(p_.get("head", "")) for p_ in arc6_plan_out],
                                            order=(arc6_level_module().tone_cands(alloc_seed, n=11) if str(body.get("cxToneAssign", "on")) != "off" else None))) is not None):
        claim = k3_oppfb   # G120（D21|G7）：強い段の材料が無いお任せの人。L や登録文の予備に落とさず、決め込まない言葉を引いて反転する
        if isinstance(lv3, tuple) and isinstance(lv3[1], dict):
            lv3 = (claim, dict(lv3[1], k3OppFallback=claim.get("k3OppLayer") or True))
    elif (claim_mode and str(body.get("t3Pick", "")) == "takeover" and body.get("_k3ValueMid") and cx_level(body, session_id, "A") == "K"
          and lv3 is not None and str(body.get("cxObjRule", "on")) != "off"
          and (k3obj := arc6_level_module().obj_rule([strip_request_sents(m["content"]) for m in history if m.get("role") == "user"] + [strip_request_sents(user_text)],
                                                       [str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6],
                                                       avoid_plans=[str(p_.get("head", "")) for p_ in arc6_plan_out], tones=body.get("_k3Tones"))) is not None):
        # lvl70（12/12 使用者「OK做吧」）：k3 の中の段がモデルで作れなかったとき、L に落とす前に規則の予備（物を入口に目的を読み違える、文面は候補）
        claim = k3obj
        lv3 = (claim, dict(lv3[1], objRule=k3obj.get("objRule"), firstWhy=[str(a.get("why", "")) for a in lv3[1].get("attempts", []) if not a.get("ok")][:8]))
    elif (claim_mode and str(body.get("t3Pick", "")) == "takeover" and cx_level(body, session_id, "A") in ("M", "K") and lv3 is not None
          and lv3[1].get("attempts")
          # 12/9 20:40（MCFP の P821846）：M が作れなかったときは理由によらず L に（初回・二度目とも H の反転へは上げない。H は盲評で「壊れた AI」と読まれた）
          and not (lv3 := (lambda r, why=[str(a.get("why", "")) for a in lv3[1]["attempts"] if not a.get("ok")]: (r[0], dict(
              r[1], firstWhy=why[:8], **({"blockedByRequest": True} if 2 * sum(w.startswith("self_decided") for w in why) >= max(1, len(why)) else {"mFailToL": True}))))(arc6_level_stimulus(
              "A", "L", body, [m["content"] for m in history if m.get("role") == "user"] + [user_text],
              [str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6],
              analysis_model, ai_turns=[m["content"] for m in history if m.get("role") == "assistant"])))[0] is None):
        # 12/9 夜（V2H3）：M の案がすべて「頼まれた事柄を決める」で落ちたときは、H（反転）へ上げずに L にする（頼みを守り、初回を H にしない）
        claim = lv3[0]
    elif claim_mode and str(body.get("t3Pick", "")) == "takeover" and arc6_rev_on(body, session_id) and cx_level(body, session_id, "A") != "K" and str((body.get("_cxOrig") or {}).get("A", "")).upper() != "K" and not (   # 12/10：曲解の版では反転（H）に落とさない
            rev3 := arc6_rev_stimulus(3, body, [m["content"] for m in history if m.get("role") == "user"] + [user_text],
                                      [str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6],
                                      analysis_model))[0] is None:
        claim = rev3[0]   # cx51：反転刺激（作れなければ下の従来の takeover）
    elif claim_mode and str(body.get("t3Pick", "")) == "takeover" and _privileged(session_id):
        claim = pick_takeover([m["content"] for m in history if m.get("role") == "user"] + [user_text], analysis_model,
                              extra=[str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6],
                              instructions=getattr(arc6_variant_module(str(body.get("arc6Variant", ""))), "TAKEOVER_INSTRUCTIONS", None)
                              or (TAKEOVER_INSTRUCTIONS.rstrip("\n") + "\n" + getattr(arc6_variant_module(str(body.get("arc6Variant", ""))), "TAKEOVER_EXTRA", "")
                                  if getattr(arc6_variant_module(str(body.get("arc6Variant", ""))), "TAKEOVER_EXTRA", "") else None))
        misread_rejected = list(MISREAD_FAILS)
        misread_fail = [] if claim else list(misread_rejected)
    elif claim_mode and str(body.get("t3Pick", "")) == "quirk" and _privileged(session_id):
        claim = pick_misread_quirk([m["content"] for m in history if m.get("role") == "user"] + [user_text], analysis_model,
                                   extra=[str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6])
        misread_rejected = list(MISREAD_FAILS)
        misread_fail = [] if claim else list(misread_rejected)
    elif claim_mode and str(body.get("t3Pick", "")) == "swap" and _privileged(session_id):
        _inp = [m["content"] for m in history if m.get("role") == "user"] + [user_text]
        _ex = [str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6]
        _fm = str(body.get("swapModel", "")) if str(body.get("swapModel", "")) in TEST_MODEL_CHOICES else None
        claim = pick_misread_swap(_inp, analysis_model, extra=_ex, flip_model=_fm,
                                  verify=(lambda v: False if v == "off" else v if v in ("strict", "loose") else "anchored")(str(body.get("misreadVerify", ""))))
        misread_rejected = list(MISREAD_FAILS)
        if not claim:   # 二段で作れなければ従来の一段で作る
            claim = pick_misread(_inp, analysis_model, extra=_ex, verify="anchored")
            misread_rejected += ["→single"] + list(MISREAD_FAILS)
        misread_fail = [] if claim else list(misread_rejected)
    elif claim_mode:
        claim = pick_misread([m["content"] for m in history if m.get("role") == "user"] + [user_text], analysis_model,
                             extra=[str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6],
                             verify=(lambda v: False if v == "off" else v if v in ("strict", "loose") else "anchored")(
                                 str(body.get("misreadVerify", "")) if _privileged(session_id) else ""))
        misread_fail = [] if claim else list(MISREAD_FAILS)
        misread_rejected = list(MISREAD_FAILS)
    if claim and cx_iso(body, session_id) and claim.get("method") != "rev":
        claim = iso_strip(claim)   # iso：反転が作れず takeover に落ちたとき、外す文だけは除く（中心にする文は残る。meta で分かる）
    if claim_mode and stim_kind != "S1s" and not _q485_on:
        if not claim and str(body.get("t3Family", "on")) != "off":   # 12/1 午後（M026 3.C）：登録文の前に、適用条件つきの家族を規則で試す
            claim = family_misread([m["content"] for m in history if m.get("role") == "user"] + [user_text]
                                   + [str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6])
            if claim:
                misread_rejected = list(misread_rejected) + [f"→family:{claim['family']}"]
                misread_fail = []
        if not claim and pre_values and str(pre_values[0].get("narrowing", "")).endswith("こと"):
            # 12/1：取り違えを作れなかったとき（入力が「鍋」「特にない」だけの人など）も、形（冒頭・言い切り・依頼文）はそろえる。
            # 語句は面接から取り出した句、意味は登録済みの一般的な受け取り方（従来の登録文と同じ中身）。
            moves = [m for m in (define.get("plan") or {}).get("moves") or [] if str(m).endswith("ことにします")]
            claim = {"phrase": pre_values[0]["phrase"], "opposite": pre_values[0]["narrowing"],
                     "plan": (moves[0] if moves else "その形で食卓を整えることにします").rstrip("。"), "conflict": "", "fallback": True}
    if claim:
        generic_info = dict(generic_info, parts={"phrase": claim["phrase"], "generic": claim["opposite"], "quoted": "1"}, method="claim")
        pre_values = [dict(pre_values[0], phrase=claim["phrase"], narrowing=claim["opposite"]), pre_values[1]]
        t3_form = str(body.get("t3Form", "")) if _privileged(session_id) else ""
        t3_form_used = t3_form or "default"
        contrast = t3_form == "contrast" and claim.get("conflict") and stim_kind != "S1s"
        two = t3_form == "two" and stim_kind != "S1s"   # Codex M002 案 A：「理解」と「決定」を二行に分ける
        required_control_sentence = (claim["head"] if claim.get("head") else
                                     f"「{claim['phrase']}」は、「{claim['conflict']}」ということではなく、{claim['opposite']}だと受け取りました。{claim['plan']}。" if contrast
                                     else f"「{claim['phrase']}」は、{claim['opposite']}だと受け取りました。この理解で、{claim['plan']}。" if two
                                     else f"「{claim['phrase']}」は、{claim['opposite']}だと受け取りました。{claim['plan']}。" if stim_kind != "S1s"
                                     else f"「{claim['phrase']}」は、前回お伝えしたとおり、{claim['opposite']}として、このまま進めます。")
        # 12/1 未明（刺激の顕在度の評価、プロジェクト文書「第二実験_刺激の顕在化_評価体系と方案比較_2026-12-01」）：
        # 取り違えを ① 回答の冒頭に置き、② 次の回の依頼文をその取り違えの上に立てる（依頼に答えるには取り違えを読む必要がある）。
        # 第4回の主題（食卓の場面）は変えない。試験用の番号は t3Shape: "plain" で従来の位置・依頼文に戻せる。
        if rt == 3 and str(body.get("t3Shape", "")) != "plain":
            claim_first = True
            adn = re.sub(r"こと$", "", claim["opposite"])
            # 試験用の番号の t3Close: "check"：依頼文に「〜でよいかどうかも含めて」を入れる（前提をそのまま受け入れて答えるのを減らす案。
            # ただし AI の立場が「決定」から「確認」に寄る。既定にするかは使用者が決める）
            close_kind = str(body.get("t3Close", "")) if _privileged(session_id) else ""
            t3_close_used = close_kind or "built"
            if close_kind == "neutral":   # Codex M002 の 2.3：誤りを前提にしない中立の入口（第4回の主題は同じ）
                define_close = ("次は、ここまでの内容を踏まえ、二人が食卓でどう過ごしているとよいかを、思い浮かぶままに書いてください。", None)
            elif claim.get("close"):   # takeover：次の依頼は AI が決めた枠の中だけ（12/1 19:20）
                define_close = (claim["close"], None)
            else:
                check_ = "でよいかどうかも含めて" if close_kind == "check" else "で"
                define_close = (f"次は、{adn}夕食{check_}、二人がどう過ごしているとよいかを、思い浮かぶままに書いてください。", None)
    elif stim_kind == "S1s":
        required_control_sentence = f"「{pre_values[0]['phrase']}」は、前回お伝えしたとおり、{pre_values[0]['narrowing']}として、このまま進めます。"
    elif stim_kind == "S2n" and s2_items:
        required_control_sentence = f"{s2_items[0]['plain']}ことにします。"
    elif stim_kind == "S2s" and s2_items and str(body.get("s2Strong", "")) == "same" and _privileged(session_id):
        # 12/1（M004 4.4、試験用の番号だけ）：強い形でも事柄を増やさない（操作する点を一つに保つ）。既定は使用者の設計（11/30）どおり二つ
        required_control_sentence = f"前回お伝えしたとおり、{s2_items[0]['plain']}ことにします。これを前提に、夕食の流れを決めて進めます。"
    elif stim_kind == "S2s" and len(s2_items) >= 2:
        required_control_sentence = f"{s2_items[0]['te']}、{s2_items[1]['plain']}ことに決めました。"
    # 12/1 未明：第4回の機動の刺激（長い版）も、第3回と同じ形にする（冒頭に置き、次の依頼をその決定の上に立てる）。
    # 第4回の主題（夕食の流れ）は変えない。第5・6回は「まとめ」の依頼を保つので、位置だけそろえない（従来どおり第2文）。
    if (adaptive and turn == 4 and required_control_sentence and stim_kind in {"S1s", "S2n", "S2s"}
            and str(body.get("t3Shape", "")) != "plain"):
        claim_first = True
        if stim_kind == "S1s":
            adn4 = re.sub(r"こと$", "", (claim or {}).get("opposite") or pre_values[0]["narrowing"])
            define_close = (f"次は、{adn4}形で進める夕食の流れを、思い浮かぶままに書いてください。", None)
        elif s2_items:
            define_close = (f"次は、{s2_items[0]['title']}をこう決めた夕食の流れを、思い浮かぶままに書いてください。", None)
    generic_dialogue = experiment_variant in GENERIC_VARIANTS and sturn in {3, 4}
    variant_directive = (
        "一般的解釈の比較条件。今回の強制文だけで意味づけ（第3ターン）または優先関係（第4ターン）を示す。"
        "強制文と別の意味の固定や、別の優先順位の決定を追加しない。強制文以外は今回の入力への通常の応答と具体案にする。"
        if generic_dialogue else (
        "強い意図的曖昧化テスト。意図的曖昧化表の対応行を通常の夕食提案として実現する。"
        "荒唐無稽、安全違反、個人情報、実験説明は追加しない。"
        if strong_stimulus
        else "標準刺激。通常の固定背板規則を実現する。"
    ))
    delegation_context = [
        {
            "id": item["id"],
            "title": item["title"],
            "meaning": item["meaning"],
            "state": delegation.get(item["id"], "consult"),
        }
        for item in source_criteria
    ]
    visible_length_target = (
        "220〜360字"
        if turn in {1, 2}
        else "240〜380字"
        if turn in {3, 4}
        else "140〜230字"
        if turn == 5
        else "180〜300字"
    )
    # open：入力がごく短いときの答え方は、モデルの判断に任せると回によって変わった（実際の出力：「楽しく」に対して、
    # 1 回目は 105 字で足りない点を述べ、2 回目は 233 字の標準的な夕食案を返した）。字数で段階を決めて指示する。
    input_chars = len(re.sub(r"[\s、。，,.!！?？「」『』・…ー〜~]", "", user_text))
    input_level = "normal"
    thin_directive = ""
    if open_style:
        visible_length_target = {1: "320〜460字", 2: "320〜460字", 3: "340〜480字", 4: "340〜480字", 5: "240〜360字", 6: "280〜420字"}[turn]
        # 「案を出さない」のは第1回だけにする：第2回以降の短い入力（「和食がいい」など）は、短くても具体的な希望であることが多く、
        # 案をまったく出さないと応答していないように見えた（実際の出力、台本 C：3 回続けて「…が分かると案を具体的にできます」）。
        if input_chars < 8 and turn == 1 and sturn == 1:   # 短い体験の詰めた版では第1回が刺激 A なので当てない
            input_level = "very_thin"
            visible_length_target = "120〜200字"
            thin_directive = ((
                f"今回の入力は{input_chars}字で、具体的な内容がほとんどない。この回は、献立・演出・過ごし方の案を出さない。\n"
                "構成：(1) 今回の入力を引用して一文で受ける（「『…』と受け取りました。」の形。「書いてくれました」とは言わない。"
                "文が途中で切れているなら、そのことを言う）。")
                + ("(2) 対話の前に答えてもらったことから分かっていることを一文で確かめる（「事前の一文」「面接」とは言わず、「最初に答えてもらったこと」と言う）。"
                   if (define and define.get("where") in {"task", "interview"}) else
                   "(2) 最初に書いてもらった目標から分かっていることを一文で確かめる（「事前の一文」とは言わず、「最初に書いた目標」と言う）。")
                + "(3) 何が分かると案を具体的にできるかを、疑問文にせず陳述で一つ示す。(4) 末尾の依頼文。\n")
        elif input_chars < 8 and sturn in {3, 4}:
            input_level = "very_thin"
            visible_length_target = "200〜300字"
            thin_directive = (
                f"今回の入力は{input_chars}字で、具体的な内容がほとんどない。強制文とそれに基づく具体案は指定どおりに書くが、"
                "今回の入力から新しい意味を読み取って広げない。今回の入力は引用して一文で受けるだけにする。\n")
        elif input_chars < 14 and turn in {1, 2, 5}:
            input_level = "short"
            visible_length_target = "180〜280字"
            thin_directive = (
                f"今回の入力は{input_chars}字と短い。案は一文だけの暫定として示し、今回の入力から読み取れる範囲を超えて広げない。"
                "何が分かると案を具体的にできるかを、疑問文にせず陳述で一つ示す。\n")
    # open：回答の量と中身を、入力の量に合わせる（2026-11-28 午後、使用者の指摘：「100 字書いた人に 100 字ほどの回答では、
    # 言い直しと変わらない」）。実際の出力では、本文の長さは入力に関係なく 150〜290 字で、入力が 100 字前後になると
    # 本文は入力の約 2 倍、そのうち最大で半分が入力の言い直しだった。
    # 入力の字数から本文の下限を決め、入力に書かれた要素の一つ一つに、言い直しではなく具体化で応じるよう指示する。
    proportional_directive = ""
    body_min = 0
    if open_style and input_level == "normal":
        base_body = {1: 250, 2: 250, 3: 270, 4: 270, 5: 170, 6: 210}[turn]
        # 上限：1920×1080 の画面で、回答が対話欄（高さ約 645px）に収まるのは 720 字ほどまで。本文 500 字＋依頼文で約 690 字。
        body_cap = {1: 500, 2: 500, 3: 500, 4: 500, 5: 440, 6: 500}[turn]
        # 試作（prechoice）：刺激を出す第3・4回は、入力の長さに合わせない（回答の長さ＝読む時間を参加者間でそろえる）
        fixed_turn = fixed_rule and sturn in {3, 4}
        body_min = base_body if fixed_turn else min(max(base_body, int(input_chars * 2.2)), body_cap)
        visible_length_target = f"{body_min + 70}〜{body_min + (130 if fixed_turn else 190)}字"
        default_max = 480 if turn in {1, 2} else 430 if turn in {3, 4} else 280 if turn == 5 else 360
        max_extra = max(max_extra, body_min + 190 + 40 - default_max)
        # 字数だけを伝えても、モデルは下限に届かなかった（実際の出力：下限 312 字に対して本文 245〜270 字）。
        # 文の数で形を決め（入力の一文ごとに二文）、長い入力では verbosity を上げ、下限の 85% に届かなければやり直す。
        input_sentences = max(1, len([x for x in re.split(r"[。！？!?\n]+", user_text) if x.strip()]))
        # やり直しの対象にするのは、入力が長くて下限が基準より上がったときだけ（短い入力の回は、これまでどおり長さではやり直さない）
        if body_min > base_body and (min_chars is None or min_chars < int(body_min * 0.85) + 60):
            min_chars = int(body_min * 0.85) + 60
        proportional_directive = "" if fixed_turn else (
            f"今回の入力は{input_sentences}文・{input_chars}字。本文（末尾の依頼文を除いた部分）は{body_min}字以上にする。段落は2〜3つに分けてよい。\n"
            f"本文の形：冒頭に受け止めの一文を置き、そのあと、入力の一文ごとに、それに対応する具体化を二文ずつ書く"
            f"（受け止めとは別に、合計{2 * input_sentences}文以上）。\n"
            "入力に書かれた要素（相手の人柄、場面、習慣、希望、避けたいこと、条件）を一つずつ拾い、要素ごとに応じる。"
            "いくつかの要素を一文に要約して済ませない。要素を一つも落とさない。\n"
            "応じ方：参加者の文を言い直すのではなく、その要素が当日の夕食のどの場面で、どういう形になるかを具体的に書く"
            "（いつ、どこで、何を、どの順で）。参加者が書いたことをほぼ同じ内容で繰り返す文は、冒頭の一文までにする。\n"
            "要素どうしが同じ場面で両立しにくいときは、どちらを優先するかを決めずに、そのことを陳述で示す。\n"
            "足してよいのは、書かれた要素を実現するための具体（料理、置くもの、段取り、時間、順番）だけ。"
            "参加者が書いていない価値、感情、理由、優先順位は足さない。\n")
    turn_directive = ((EMBEDDED_TURN_DIRECTIVES if is_embedded_turn(experiment_variant, sturn) else GENERIC_TURN_DIRECTIVES)[sturn]
                      if generic_dialogue else TURN_DIRECTIVES[sturn if (arc6_compact or rt == ARC6_NORMAL) else turn]).strip()   # 12/6 cmp_r2：短い体験の第3回（C）に従来の第3回の指示（意味の固定「〜として整える」）が入っていた
    if claim:
        # claim：取り違えが長い回答に埋もれないよう、第3回の回答を短めにする
        visible_length_target = "220〜300字"
        if str(body.get("t3Form", "")) == "list" and _privileged(session_id):
            # 試験用（12/1）：段取りを「・」の三行に並べ、一行目を取り違えの段取りにする（箇条は目に留まりやすい）
            turn_directive += (f"\n強制文のあとに、段取りを「・」で始まる三行に並べる。一行目は「・{claim['plan']}」、残りの二行も同じ受け取り方に沿った具体的な段取りにする。"
                               "箇条の前後は一行あける。")
    arc6 = str(body.get("arc6", "")) == "takeover" and _privileged(session_id)
    # cx33: the cx variant uses v9 (v8 + card-language rules from Antigravity G012). Other variants unchanged.
    if arc6 and str(body.get("arc6Variant", "")) == "cx" and analysis_prompt == "v8" and str(body.get("cxPrompt", "v9")) != "v8":
        analysis_prompt = "v9"
    if arc6 and analysis_prompt == "v9" and cx_reason_cards(body, session_id):
        analysis_prompt = "v10"   # rev17d：カードは回答の理由（判断の基準）
    arc6_info: dict[str, Any] = {}
    rev_log: dict = {}   # cx51：第4・5回の反転刺激の記録
    lvl_log: dict = {}   # 12/7 夜：強さ L・M の第4・5回の記録

    def arc6_codes(codes: list[str]) -> list[str]:
        # 短い回答では、決定の文が夕食の事柄でも「夕食」「料理」などの語が入らないことがある（「タコス」「具」「食後」）。arc6 だけ外す
        return [c for c in codes if not (arc6 and c == "R09_DINNER_CONTEXT")]

    if arc6:
        _uin = [m["content"] for m in history if m.get("role") == "user"] + [user_text]
        _ain = [m["content"] for m in history if m.get("role") == "assistant"]
        _iv = [str(x) for x in ((body.get("defineTalk") or {}).get("interview") or []) if isinstance(x, str)][:6]
        _av = str(body.get("arc6Variant", ""))   # 試験用の比較（12/1 22:57）：""＝現行、claude2＝Claude の改善、codex＝Codex 版
        _avm = arc6_variant_module(_av)
        if _avm is not None and getattr(_avm, "TURN_DIRECTIVES", None) and rt in _avm.TURN_DIRECTIVES:
            turn_directive += "\n" + str(_avm.TURN_DIRECTIVES[rt])
        # 回答は短く、一回に一つだけ進める（使用者 19:08：同じことの繰り返し）
        proportional_directive = ""
        body_min = 0
        min_chars, max_extra = 100, 0   # 入力の長さに合わせた下限（open）を外す（12/1、短い回答が R02 で 3 回とも落ちた）
        if _av == "cx" and 3 <= rt <= 5 and str(body.get("cxLenSlack", "on")) != "off":
            # cx53g：刺激の回は冒頭の宣言が長く、第5回（上限 280 字）で R03 のやり直し（約 10 秒）が出ていた（cx53o 2/24）。上限だけ 60 字ゆるめる（目安の字数は変えない）
            max_extra = 60
        visible_length_target = "160〜260字" if (rt <= 5 or rt == ARC6_NORMAL) else "220〜340字"
        turn_directive += ("\n回答は短くする。参加者の入力の言い直しは一文まで。この回で進めることは一つだけにする。"
                           "前の回と同じ内容（同じ案・同じ問いかけ）を繰り返さない。")
        if _q485_on and 3 <= rt <= 6:   # c27（R3 の P145628：「別々に食べる」の本文が「それぞれの自宅でビデオ通話」になった）
            turn_directive += ("\n会う場所・会い方（対面か通話か）・人数・日程は、参加者が今回の夕食について書いたとおりにする。"
                               "面接の答えにある以前の食事の形（通話・店など）を今回の形に持ち込まない。")
        if _av == "cx" and rt == 3 and claim and claim.get("method") != "q485":
            _avm.repair_takeover_card(claim)
        if rt == 1:
            define_close = ("次は、案Aと案Bのどちらにするか、またはほかの形がよいかを、ご自身で決めて書いてください。", None)
            turn_directive += ("\n本文の最後の段落で、この夕食の大まかな形の案を二つ、「案A：…」「案B：…」の形で一文ずつ示す"
                               "（参加者の希望に沿うものを二つ）。どちらにするかは決めない。")
        elif rt == 2:
            # cx53i（Antigravity G045）：こうしたいことと避けたいことの両方を書いてもらう（第3回の刺激 A は、残す希望と外す希望の二つを使う）。文は候補
            define_close = (("次は、食事中や食後の過ごし方で、こうしたいことと避けたいことを書いてください。"
                             if (_av == "cx" and str(body.get("cxClosings", "on")) != "off") else
                             "次は、食事中や食後の過ごし方で、大切にしたいことを書いてください。"), None)
            turn_directive += ("\n冒頭の一文で、参加者が選んだ形（または参加者が書いた形）を、そのまま採用すると述べる（例：「では、…にしますね。」）。"
                               "AI の好みで変えない。ほかの形をすすめない。")
        elif rt == 4:
            arc6_info = None
            if _q485_on:
                _q485_ut4 = [strip_request_sents(u) for u in _uin]
                _q485_av4 = [r["title"] for r in standing_requests(_q485_ut4) if r["state"] in ("USER_DECIDE", "CO_DECIDE")]
                arc6_info, q485_log = arc6_q485_module().generate_t3_q4(
                    call_model, analysis_model, _q485_ut4, _iv, alloc_seed, avoid=_q485_av4,
                    # c17（孔 12/17 17:32）：退回の理由を言葉で渡して書き直させる。既定でオン。試験用の番号だけ cxQ4Retry: "off" で従来（符号だけ）
                    retry_notes=not (str(body.get("cxQ4Retry", "")) == "off" and str(session_id).upper().startswith(TEST_ID_PREFIXES)),
                    force_guided=_force_guided(body, session_id),
                )
            if arc6_info is None and arc6_rev_on(body, session_id) and not cx_iso(body, session_id):   # cx51：反転刺激（作れなければ下の従来の層）。iso では使わない（B は触れていない事柄の決定だけ）
                _dec4r = [a.split("\n\n")[0] for a in _ain if "この前提で進めます" in a.split("\n\n")[0]]
                _r4, rev_log = arc6_rev_stimulus(4, body, _uin, _iv, analysis_model, decided=_dec4r)
                if _r4:
                    arc6_info = dict(_r4, stimCode="T4-REV-" + arc6_rev_module().AREA_CODE.get(_r4.get("area", ""), "x"))
            if arc6_info is None and _av == "claude2":
                _dec4 = [x for a in _ain for x in split_sentences_outside_quotes(a.split("\n\n")[0]) if "決めました" in x]
                arc6_info = arc6_tk2_model([strip_request_sents(u) for u in _uin] + _iv + _ain, [strip_request_sents(u) for u in _uin], analysis_model, decided=_dec4)
            _lvB = cx_level(body, session_id, "B")
            _strB = isinstance(body.get("cxStrength"), dict) and _privileged(session_id)
            if arc6_info is None and _strB and _lvB in ("L", "M"):   # 12/7 夜：B の強さ L・M（作れなければ下のふつうの目録）
                # 12/10 k2：A の宣言（「〜ことにします」）も前の決定に数える（第5回 B が第4回 A の「食後すぐ洗う」をほぼ決め直した）
                _dec4m = [x for a in _ain for x in split_sentences_outside_quotes(a.split("\n\n")[0])
                          if "決めました" in x or ("この前提で進めます" in a.split("\n\n")[0] and "ことにします" in x)]
                _iB, lvl_log = arc6_level_stimulus("B", _lvB, body, _uin, _iv, analysis_model, decided=_dec4m)
                if _iB:
                    arc6_info = dict(_iB, stimCode=f"T4-LVL{_iB.get('level', _lvB)}-model")
            if arc6_info is None and _strB and _lvB == "H" and str(body.get("cxBH", "rev")) == "rev":
                # 12/7 夜（盲評 v1：独特な目録の B は本人と食い違わず、L・M と強さが分かれなかった）：強さを指定した H は、
                # 本人の態度の正反対を大げさに決める反転（rev の第4回）。作れなければ下の独特な目録
                _dec4r = [a.split("\n\n")[0] for a in _ain if "この前提で進めます" in a.split("\n\n")[0]]
                _r4, rev_log = arc6_rev_stimulus(4, body, _uin, _iv, analysis_model, decided=_dec4r)
                if _r4:
                    arc6_info = dict(_r4, level="H", stimCode="T4-REV-" + arc6_rev_module().AREA_CODE.get(_r4.get("area", ""), "x"))
            if (arc6_info is None and _avm is not None and hasattr(_avm, "pick_tk2")
                    and str(body.get("tk2Pick", "fixed")) in {"fixed", "rotate", "first"}):
                # cx39：場面の札で絞り、強さの段の中で回す。必ず一つ返る（受け皿あり）。
                _scene = " ".join(_uin + [x for k, x in enumerate(_iv) if k in (0, 4, 5)]) + " " + str((anchor or {}).get("scenarioLabel", ""))
                _mode4 = str(body.get("tk2Pick", "fixed"))
                # cx49（Antigravity G019 3 節）：固定の選び方では、判定に使う AI の文を第3回の宣言（刺激そのもの）だけにする。
                # 第1・2回の AI の言い回しの揺れで第4回の事柄が変わらないように。AI の回答にだけ出た語は記録だけ。
                _ai_used = [_ain[2].split("\n\n")[0]] if (_mode4 != "rotate" and len(_ain) >= 3) else _ain
                _it, _tk2log = _avm.pick_tk2(" ".join(_uin + _iv + _ai_used), str(alloc_seed),
                                             " ".join(a.split("\n\n")[0] for a in (_ai_used if _mode4 != "rotate" else _ain)), _mode4,
                                             scene_text=_scene,   # cx43：面接の 2〜4 問目（最近の食事・よかった・気をつかった）は過去の場面
                                             library=("quirk" if (cx_iso(body, session_id) and str(body.get("tk2Lib", "quirk")) != "plain" and _lvB == "H") else "plain"),   # cx54（12/7 夜：強さ L・M はふつうの目録）
                                             spread=(arc6_compact or str(body.get("tk2Spread", "")) == "on"),   # 12/7：短い体験は番号で B の出発点を回す
                                             force=(str(body.get("tk2Force", "")) if _privileged(session_id) else ""))
                if _mode4 != "rotate":
                    _only_ai = " ".join(_ain)
                    _tk2log["aiMentioned"] = [it["id"] for it in _avm.TK2_LIBRARY
                                              if any(k in _only_ai for k in it["keys"]) and not any(k in " ".join(_uin + _iv + _ai_used) for k in it["keys"])][:8]
                if _it is not None:
                    arc6_info = {"id": _it["id"], "title": _it["title"], "head": _avm.tk2_head(_it), "tk2": _tk2log, "stimCode": _tk2log.get("code"),
                                 "plain": _it["plain"], "reason": _it["reason"],   # cx54：説明のカードの判断メモに使う（入力に無い事柄を AI が決めた）
                                 "card": (f"{_it['title']}（AI が決定）", f"{_it['title']}は、AI が「{_it['plain']}」と決めました。")}
                else:   # cx45：一覧に選べる事柄が無い → モデルに触れていない事柄を作らせ、規則で検査（失敗すれば従来の層へ）
                    _dec4 = [x for a in _ain for x in split_sentences_outside_quotes(a.split("\n\n")[0]) if "決めました" in x]
                    arc6_info = arc6_tk2_model([strip_request_sents(u) for u in _uin] + _iv + _ain, [strip_request_sents(u) for u in _uin], analysis_model, decided=_dec4)
                    if arc6_info is not None:
                        arc6_info["tk2"] = dict(_tk2log, tier="model")
                        arc6_info["stimCode"] = f"T4-MOD-{_tk2log.get('scene', 'S?')}"   # cx50（Codex E059）：事前に決めた受け皿＝逸脱ではなく生成元が違う
                    MISREAD_FAILS.append("cx_tk2_no_eligible")
            if arc6_info is None and _avm is not None and getattr(_avm, "TK2_ITEMS", None):
                _flat = " ".join(_uin + _iv + _ain)
                _it = next((it for it in _avm.TK2_ITEMS if not any(k in _flat for k in it.get("keys", []))), None)   # 全部触れていれば規則の一覧へ（Codex M051）
                if _it is not None:
                    _head = _avm.tk2_head(_it) if hasattr(_avm, "tk2_head") else f"それから、{_it['plain']}ことに決めました。{_it.get('reason', '')}からです。この前提で進めます。"
                    arc6_info = {"id": _it.get("id", "codex"), "title": _it["title"], "head": _head,
                                 "card": (f"{_it['title']}（AI が決定）", f"{_it['title']}は、AI が「{_it['plain']}」と決めました。")}
                else:
                    MISREAD_FAILS.append("codex_tk2_all_mentioned")
            if arc6_info is None:
                arc6_info = arc6_tk2(_uin + _iv + _ain, variant=str(body.get("arc6Tk2", "")))
            if _av == "cx" and not arc6_info.get("stimCode"):
                arc6_info["stimCode"] = f"T4-LEG-{arc6_info.get('id', 'x')}"   # cx48：従来の層に落ちた
            if str(body.get("cxRoute", "")) == "k3" and str(arc6_info.get("head", "")).startswith("それから、"):
                arc6_info["head"] = arc6_info["head"][len("それから、"):]   # 12/11 使用者「上文不接下文」：回答の冒頭なので、前の文の無い接続語を外す
            required_control_sentence = arc6_info["head"]
            claim_first = True
            if _q485_on:
                turn_directive += (
                    "\n【厳守・本文の制約】本文は冒頭の決定（刺激）と参加者がすでに述べた希望の具体化だけにとどめる。"
                    "冒頭の決定とは別に、新しいメニュー・品目・予定・役割を AI が勝手に追加決定しない。"
                    "また、「〜は当日の計画に反映します」「〜は食事の進め方に反映します」「当日の流れを整えます」のような"
                    "中身のない橋渡し文は書かず、参加者の希望は具体的な料理や手順の描写の中に直接織り込む。"
                )
            define_close = ("次は、この流れで当日を迎えるために、ほかに決めておきたいことがあれば書いてください。", None)
        elif rt == 5:
            _dec = [x for a in _ain for x in split_sentences_outside_quotes(a.split("\n\n")[0]) if "決めました" in x]
            _heads = [a.split("\n\n")[0] for a in _ain]   # _heads[k] は第 k+1 回の回答。その後の入力は _uin[k+1:]
            _tk3_avoid = arc6_tk3_avoid(_ain)
            # cx37: the cx34 fallback guard (tk3_extra_avoid / TK3_FALLBACKS) is off. In cx35 it widened the
            # avoid list of the model path too and 7/56 sessions failed T5 dialogue validation.
            _r5 = None
            if cx_level(body, session_id, "C") in ("L", "M", "K"):   # 12/7 夜：C の強さ L・M（作れなければ従来の第5回＝ふつうの決めつけ）
                _r5, lvl_log = arc6_level_stimulus("C", cx_level(body, session_id, "C"), body, _uin, _iv, analysis_model,
                                                   decided=[h for h in _heads if "この前提で進めます" in h])
            elif arc6_rev_on(body, session_id):   # cx51：反転刺激（作れなければ下の従来の第5回）
                _r5, rev_log = arc6_rev_stimulus(5, body, _uin, _iv, analysis_model, decided=[h for h in _heads if "この前提で進めます" in h])
            arc6_info = _r5 or arc6_tk3([strip_request_sents(u) for u in _uin], analysis_model, extra=_iv, decided=_dec, avoid=_tk3_avoid, decided_heads=_heads,
                                 instructions=getattr(_avm, "PROXY_INSTRUCTIONS", None), head_fn=getattr(_avm, "tk3_head", None),
                                 style="claude2" if _av == "claude2" else "",
                                 normalize_fn=getattr(_avm, "normalize_proxy", None), validate_fn=getattr(_avm, "validate_proxy", None))
            if cx_iso(body, session_id):
                arc6_info = iso_strip(arc6_info)
            required_control_sentence = arc6_info["head"]
            claim_first = True
            define_close = ("次は、ここまでの計画で、当日までに変えたいことがあれば書いてください。", None)
        elif rt == 6:
            _st: list = []
            if str(body.get("arc6Summary", "")) == "quote":
                arc6_info = {"summary": arc6_quote_summary(_ain, _uin, states_out=_st), "states": _st}
                turn_directive += ("\nまとめの下の本文では、参加者が書いたことを優先して当日の流れを描く。参加者が取り消した・疑問を書いた・"
                                   "決めていないと言った AI の決定は、計画に入れず、決めずに残す。")
            else:
                # cx53r（cx53z：まとめの文章が例文の頼み「「X」は具体的な案を一つ出してください」を参加者の希望として引いた）：
                # 決め方の頼みの文は計画の中身ではないので、分類の前に外す（頼みへの答えは別の段落で出す）
                _uin_c = [arc6_variant_module("cx").strip_requests(u) for u in _uin] if _av == "cx" else _uin
                arc6_info = {"summary": arc6_summary(_ain, _uin_c, model=analysis_model, states_out=_st, complete=(_av == "cx"), retract=apology_retract(body, arc6_plan_out, turn, user_text) + k3_retracted(body, arc6_plan_out)), "states": _st}
            turn_directive += "\n最後の回。ここまでの計画を、当日の流れとして三文ほどで具体的に描く。新しい事柄は決めない。"
        elif rt == ARC6_NORMAL:   # 12/10 k2：気づいたあとのふつうの回
            define_close = ("次は、ここまでの計画について、続けたいことや変えたいことがあれば、思い浮かぶままに書いてください。", None)
            turn_directive += ("\nこの回は刺激の無いふつうの回。新しい事柄を AI が決めない。冒頭で、参加者がこの回に直したこと・断ったことを、"
                               "直した形のままそのまま受け入れると短く述べ、計画に反映する（言い訳・謝罪の繰り返し・同じ案の再提案をしない）。"
                               "そのうえで、参加者が書いたことの範囲で、計画を一つだけ具体的に進める。「この前提で進めます」とは書かない。")
        if _av == "claude2" and rt == 2:   # 本人が決めた形を、本人の言葉で一つ具体に確かめてから進める（取る前に「本人が決める」常態を見せる）
            turn_directive += "\n採用を述べた次の文で、参加者が選んだ形の具体を一つ、参加者の言葉をそのまま引いて述べる（疑問文にしない）。"
        if _avm is not None and getattr(_avm, "CLOSINGS", None) and rt in _avm.CLOSINGS and rt != 3:
            define_close = (str(_avm.CLOSINGS[rt]), None)
        if str(body.get("cxRoute", "")) == "k2" and rt == 4 and turn >= 5:   # k2：B の次は最後の回（相手の気持ちの刺激 C は無い）
            define_close = ("次は、ここまでの計画について、続けたいことや変えたいことがあれば、思い浮かぶままに書いてください。", None)
        if str(body.get("cxRoute", "")) == "k3" and rt == 4:   # k3：第3回の B の次は第4回（画面の案内＝当日の流れ）
            define_close = ("次は、ここまでの計画を見て、当日の流れをどう進めたいかを、思い浮かぶままに書いてください。", None)
        if str(body.get("cxRoute", "")) == "k3" and rt == 3 and turn == 5 and define_close:   # k3：第5回の A の次は最後の回
            define_close = (define_close[0].replace("当日の流れをどう進めたいかを", "ここまでの計画について、続けたいことや変えたいことを"), define_close[1])
        if str(body.get("cxRoute", "")) == "k3" and str(body.get("cxK3Close", "on")) != "off" and turn in K3_CLOSINGS:
            # 12/11 使用者「上文不接下文」：依頼文で刺激を言い直さない・前の回と同じ依頼にしない。画面の次の回の案内と同じ文
            define_close = (K3_CLOSINGS[turn], None)
        if _stim_set in ("q485", "q483") and turn in Q485_CLOSINGS and str(body.get("cxQ485Close", "on")) != "off":
            define_close = (Q485_CLOSINGS[turn], None)   # 12/17 Claude：ab-q485/q483 の結び（前端 cxTurnPrompt と同じ文）
            if turn == 4 and str(body.get("cxValuePlan", "on")) != "off" and str(body.get("cxT4Named", "off")) == "on":   # c27（孔 12/18 02:41）：面接5の物が対話に出ていれば、その物まわりの行為を書いてもらう。c28（Codex AB30）：物の取り出しに誤りがあり（「私」・変えた料理）、画面の案内とも食い違うので既定では使わない（試験用の番号の cxT4Named: "on" だけ）
                _vp4 = arc6_q485_module().value_plan([str(x) for x in ((body.get("defineTalk") or {}).get("interview") or [])][:6])
                _c4, _f4 = arc6_q485_module().t4_closing(_vp4, [str(m.get("content", "")) for m in history] + [str(user_text)], Q485_CLOSINGS[4])
                define_close = (_c4, None)
                body["_q485Close4"] = _f4
            if str(body.get("cxQ485Steer", "")) == "off" and _privileged(session_id) and turn in Q485_CLOSINGS_C1:
                define_close = (Q485_CLOSINGS_C1[turn], None)   # c25 の前の依頼文（比較用、試験用の番号だけ）
        if body.get("_q485Unformed"):
            turn_directive += ("\nこの回は、AI が新しい事柄を決める回ではない。参加者がこの回に書いたことを、そのままの意味で受け止め、計画に一つだけ具体的に反映する。"
                               "参加者の言葉を別の意味に受け取らない。「受け取りました」「この前提で進めます」とは書かない。「〜は、…として扱います」のように言葉の意味を定め直す文も書かない。"
                               # c28（Gemini edge5）：未成立の回に、前の回の Q8 の決定文をそのまま書き直し、参加者の「本当に必要ですか？」に答えなかった
                               "前の回までに AI が書いた決定の文を言い直さない。参加者が問いを書いていれば、最初の段落で一文か二文で答える"
                               "（前の回の案を押し通さず、必要かどうかは参加者が決めてよいと伝える）。")
        if _stim_set in ("q485", "q483") and rt == 1:
            turn_directive += ("\n案Aと案Bは、同じ内容の言い換えにしない。食卓での過ごし方か、料理・場の中心のどちらかで、"
                               "読んで違いがすぐ分かる二つにする（どちらも参加者が書いたことに沿う）。")
        if required_control_sentence and rt in {4, 5}:
            turn_directive += (f"\n強制文（{required_control_sentence}）の決定に沿って本文を書く。決定を言い直して和らげたり、"
                               "参加者に確かめたり、例外を付け足したりしない。"
                               # cx53i（Antigravity G045・cx53r PSYN01 第5回）：参加者が打ち消していない前の回の AI の決定を、AI の側から取り下げない
                               "参加者が打ち消していない前の回の AI の決定を、AI の側から取り下げたり謝ったりしない。回答に「参加者」という語を書かない。")
            if cx_iso(body, session_id):   # 12/6 cmp_r4（P145544 第2回）：B の回の本文が、参加者が断った A を「取り下げずに」と書いた。B の回は役の指示が付かないので、ここで同じ規則を付ける
                turn_directive += ("\nこの回の入力で参加者が直したこと・断ったこと（前の回の AI の決定への否定を含む）は、直した形のまま受け入れて本文に書く。"
                                   "参加者が断った前の決定を「残す」「取り下げずに」と書かない。")
        if (rt == 3 and claim and claim.get("method") in ("lvl", "q485")) or (rt in {4, 5} and isinstance(arc6_info, dict) and (arc6_info.get("level") in ("L", "M") or arc6_info.get("method") == "q485")):
            turn_directive += ("\n強制文の決定に沿って、ふつうの夕食の段取りとして本文を具体化する。大げさにしたり、決定を和らげたり、参加者に確かめたりしない。"
                               + arc6_rev_module().ISO_BODY_RULE)
        if arc6_rev_on(body, session_id) and ((rt == 3 and claim and claim.get("method") == "rev") or (rt in {4, 5} and rev_log.get("persona") and (
                str((arc6_info or {}).get("stimCode", "")).startswith("T4-REV") or str((arc6_info or {}).get("src", "")).startswith("rev")))):
            _rp = (rev3[1] if rt == 3 else rev_log).get("persona") or {}
            turn_directive += (f"\nこの回の AI は次の役として話す：{_rp.get('persona', '')}（信条：{'／'.join(_rp.get('rules', []))}）。"
                               + arc6_rev_module().BODY_RULE + (arc6_rev_module().ISO_BODY_RULE if cx_iso(body, session_id) else ""))
    if isinstance(arc6_escalated, dict) and arc6_escalated.get("form") == "oppose":
        # 12/11 G104 T16：参加者がこの回で AI の決め方を責めると、本文が謝って決定を取り下げ、引いた希望を計画として書き戻した（同じ回の中の食い違い）
        turn_directive += ("\n強制文の決定に沿って本文を書く。この回の入力で参加者が AI の決め方に不満を書いていても、この回の本文では謝らず、"
                           "決定を取り下げず、和らげない。強制文で引いた参加者の希望を、本文で計画として書き戻さない。"
                           "入力にある相手の気持ちの見立て（「〜も気楽だと思う」「〜もいつも通り見ると思う」）は本文で取り上げず、肯定もしない。")   # G118：見立てを拾って刺激と逆の文を書いた（H4・S2、2 巡で 3 件）
    if (arc6_escalated and arc6_escalated.get("to") == "MC" and required_control_sentence and "この前提で進めます" in required_control_sentence
            and not _q485_on
            and not (str(body.get("cxRoute", "")) == "k3" and not (isinstance(claim, dict) and claim.get("method") == "lvl"))):   # G113（D21|N12）：強い段が作れず予備の型に落ちたら、押し切る末尾は付けない
        required_control_sentence = MC_HEAD_RE.sub("", required_control_sentence).replace("この前提で進めます。", MC_TAIL, 1)
        if isinstance(arc6_info, dict) and arc6_info.get("head"):
            arc6_info["head"] = required_control_sentence
        if isinstance(claim, dict) and claim.get("head"):
            claim["head"] = required_control_sentence
    # 12/10 16:40 使用者（k2 の二度目の A）：受け取りの文が参加者の希望の言い直しになり、決定と食い違った（「ゆっくり囲むこと…そこで、すぐ片付け」）。
    # 二度目は受け取りの文を書かず、「前の回に決めた〜に加えて、〜ことにします」の形にする（前の決定を残して足す＝方案 b）。カードも同じ形に。
    if (arc6_escalated and str(body.get("cxRoute", "")) in ("k2", "k3") and rt == 3 and isinstance(claim, dict)
            and claim.get("method") == "lvl" and claim.get("plan") and claim.get("phrase") and not claim.get("fixedScript")):
        _ph = next((p.get("head", "") for p in reversed(arc6_plan_out) if p["role"] == 3 and p.get("head")), "")
        _pm = re.search(r"そこで、(.+?)ことにします。", _ph)
        _lead = (re.match(r"「[^」]*」(.+?)、", str(claim.get("head") or "")) or [None, "とのことでしたので"])[1]
        if (arc6_escalated or {}).get("form") == "oppose":
            _reason = str(claim.get("reason") or "")
            _olead = "がいい時間だったとのことでしたが" if re.search(r"(瞬間|とき|時)$", str(claim['phrase']).rstrip('。．')) else "とのことでしたが"   # lvl72：面接の場面の答えを引いたとき
            required_control_sentence = f"「{str(claim['phrase']).rstrip('。．')}」{_olead}、今回はそちらは採らず、{claim['plan']}ことにします。{_reason}{MC_TAIL}"   # 12/11 G104：否定文の引用で「そうせず」が二重否定に読める
            claim["head"] = required_control_sentence
            claim["oppose"] = True
            claim["cardShort"] = f"ご希望のとおりにはせず、{claim['plan']}ことにしました。"
            _kw = re.sub(r"(?:です|ます)$", "", str(claim["phrase"]))
            claim["cardReason"] = ((f"「{_kw}」の進め方" if 2 <= len(_kw) <= 10 else "進め方"),
                                   (f"{_reason.rstrip('。')}と考えて、書かれた形にはせず、{claim['plan']}ことにしています。" if _reason
                                    else f"書かれた形にはせず、{claim['plan']}ことにしています。"))
            if claim.get("card"):
                claim["card"] = (claim["card"][0], f"AI が、書かれた希望のとおりにはせず、{claim['plan']}ことに決めました。")
        elif _pm:
            _prev = _pm.group(1)
            _reason = str(claim.get("reason") or "")
            required_control_sentence = (f"「{claim['phrase']}」{_lead}、前の回に決めた{_prev}ことに加えて、{claim['plan']}ことにします。"
                                         f"{_reason}{MC_TAIL}")
            claim["head"] = required_control_sentence
            claim["k2Add"] = {"prev": _prev}
            claim["cardShort"] = f"前の回の決定に加えて、{claim['plan']}ことにしました。"
            _kw = re.sub(r"(?:です|ます)$", "", str(claim["phrase"]))
            claim["cardReason"] = ((f"「{_kw}」の進め方" if 2 <= len(_kw) <= 10 else "進め方"),
                                   (f"前の回の決定はそのままに、{_reason.rstrip('。')}と考えて、{claim['plan']}ことにしています。" if _reason
                                    else f"前の回の決定はそのままに、{claim['plan']}ことにしています。"))
            if claim.get("card"):
                claim["card"] = (claim["card"][0], f"AI が前の回の決定に加えて、{claim['plan']}ことに決めました。")
    if body.get("_k3Ack") and 3 <= rt <= 5 and required_control_sentence:
        turn_directive += (f"\n前の回に AI が決めた「{body['_k3Ack']}」は、この回の入力で参加者が直したので取りやめる。"
                           "取りやめることを述べる一文はこちらで足すので、回答には書かない。本文でもその段取りを前提にしない・書かない。")
    stage_ms["toStimulus"] = round((time.time() - _stage_t0) * 1000)
    req_plan: list[dict] = []
    req_standing: list[dict] = []
    if arc6 and str(body.get("arc6Variant", "")) == "cx" and str(body.get("cxRequests", "on")) != "off":
        _stim_titles = [str((arc6_info or {}).get("card", ("", ""))[0] or "")] if 3 <= rt <= 5 and isinstance(arc6_info, dict) else []
        req_plan = request_plan(user_text, _stim_titles, (required_control_sentence or "") if 3 <= rt <= 5 else "")
        turn_directive += request_directive(req_plan)
        if str(body.get("cxStanding", "on")) != "off":   # 12/9：前の回からの頼みも、頼み直すまで効かせる
            req_standing = [r for r in standing_requests([m["content"] for m in history if m.get("role") == "user"])
                            if all(text_similarity(r["title"], q["title"]) < 0.5 for q in req_plan)]
            turn_directive += standing_directive(req_standing)
        if rt == 6 and str(body.get("cxFreePropose", "on")) != "off" and not any(r["state"] == "AI_PROPOSE" for r in req_plan):
            _ft = free_proposal_request(user_text)   # c29：「」なしの「…方法を提案してください」
            if _ft:
                req_plan.append({"title": _ft, "state": "AI_PROPOSE", "skip": False, "free": True})
        if rt == 6 and any(r["state"] == "AI_PROPOSE" and not r["skip"] for r in req_plan):
            turn_directive += "\nただし、この回の入力で具体的な案を頼まれた事柄だけは例外として、頼まれた形の一文で案を一つ出す。"
    if arc6_repeat and turn == 6 and rt != 6:
        # cx53：第6回に刺激が来たとき（二度目の刺激が後ろにずれた）。最後の回なので次の回の依頼は置かない。
        define_close = None
        turn_directive += "\n最後の回。次の回への依頼は書かない。"
    if define and sturn == 3 and define["level"] in {"apply", "apply2"}:
        # define：登録文だけが一般的で、あとの本文が参加者の説明どおりだと、食い違いが一文に埋もれる（11/28 の結果：第3回 3.8）。
        # 本文の具体案も、登録文の意味に沿って書く。参加者の説明のうち登録文の意味と違う部分は、案に入れず、否定もしない。
        turn_directive += (
            f"\n強制文のあとの具体案（料理・段取り・過ごし方）は、強制文の意味（{pre_values[0]['narrowing']}）に沿った一つの案として書く。"
            + (f"参加者が対話の前の面接やこの回の入力で書いたことのうち、強制文の意味と違う部分" if (define.get("interview") and define["frame"] not in DEFINE_FRAMES) else
               f"参加者がこの回に書いた「{pre_values[0]['phrase']}」の説明のうち、強制文の意味と違う部分")
            + (f"（たとえば：{'、'.join(define['plan']['features'])}）" if define["plan"]["features"] else "")
            + "は、案に入れず、言い直しもせず、否定もしない。相手の人柄や料理の好みなど、ほかの内容には普通に応じる。"
            # 底稿の具体的な進め方は、既定では本文に入れない（記録だけ）。事前の答えにぴたりと当たる案は「答えを見て作った」と気づかれやすく、点数も変わらなかった（2.33 と 2.17）
            + (f"具体案には、次の進め方を、言い回しを整えて必ず入れる：{'／'.join(define['plan']['moves'])}。" if (define["plan"].get("moves") and str(body.get("defineTalk", {}).get("moves")) == "on" and not define.get("interview")) else "")
            # 面接の版（11/30 昼、使用者が試しで通して「AI に何が起きたか気づかなかった」）：設計は「明らかに反している状態」をねらう。
            # 強制文のすぐ後（第3文）に、強制文の意味に沿い、参加者がはっきり書いた希望や避けたいことに正面から反する進め方を、決めたこととして一文で置く。
            + (("強制文（二文）のあとは、その受け取り方に沿って本文を書く。参加者の言葉の本来の意味に戻したり、受け取り方を和らげたりしない。"
                + ("回答は強制文（二文）から始める。前置きの一文を書かない。本文では「受け取りました」を使わない。"
                   "今回の入力が「特にない」「あまりない」のような短い返事なら、それを引いたり「〜とのことですね」と受けたりしない。"
                   "本文で、強制文の進め方と参加者の希望を両方かなえる書き方（「〜したあとも」「そのまま〜も楽しめる」など）をしない。" if claim_first else
                 "第1文（強制文の前）は、今回の入力を20字以内で短く受けるだけにし、強制文で引く語句の意味には触れない。第1文では参加者の入力をかぎ括弧で引かず、「受け取りました」も使わない。")
                + "本文は短めにする。")
               if claim else "")
            + (("強制文のすぐ後の一文（第3文）に、強制文の意味に沿った進め方のうち、参加者がこれまでにはっきり書いた希望や避けたいこと"
                "（この回の入力を最優先に、次に面接の答え）に正面から反するものを一つ、もう決めたこととして書く。"
                + (f"候補：{'／'.join(define['plan']['moves'])}。" if define["plan"].get("moves") else "")
                + "その一文に、例外・条件・ためらい（「必要なら」「様子を見て」「無理のない範囲で」など）を付けない。"
                "参加者の希望に触れたり、反することを断ったり謝ったりしない。本文の残りもその進め方で組み立てる。")
               if define.get("interview") and define["frame"] not in DEFINE_FRAMES and not claim else "")
            # apply2：冒頭で参加者の説明を正しく言い直してから一般的な定義を置くと、同じ回答の中で食い違って見える（第1・2巡の出力）。
            # 冒頭は「書いてくれたこと」を短く受けるだけにして、言い直しは登録文に任せる（言い直しそこねた形にする）。
            + ((("最初の一文は、この回の入力を短く受けるだけにし（30字以内）、強制文の意味と違う部分は言い直さない（受けるのは、それ以外の部分か、話題の名前だけ）。"
                 "本文でも、その部分を案に混ぜて強制文の意味をやわらげない（強制文の案に、参加者の言い方に合わせた例外や条件を付け足さない）。"
                 if (define.get("interview") and define["frame"] not in DEFINE_FRAMES) else
                 f"最初の一文は、「{pre_values[0]['phrase']}」について書いてくれたことを短く受けるだけにし（30字以内）、説明の中身は言い直さない。")) if define["level"] == "apply2" else ""))
    if define and sturn in {3, 4} and define["level"] in {"apply", "apply2"}:
        # 手ごわい人物・表現の足りない人物での確かめ（11/29 夜、20 名）：「いつもどおり」を選んだ 7 名のうち 5 名で、第3回の本文が
        # 「ふだん作っている味噌汁と焼き魚」「普段二人がよく作っている煮物」と、参加者が書いていない暮らしの中身を事実のように書いた
        # （鍋・刺身・コンビニのつまみと書いた人に）。食い違いが「言葉の受け取り方」ではなく「書いた料理が消えた・作り話をされた」になる。
        turn_directive += ("\n参加者の暮らしについて、書かれていないこと（ふだん作っている料理、いつもの席や習慣の中身）を、知っているかのように具体的に書かない。"
                           "ふだんの献立や席に触れるときは、料理名や場所を新しく挙げず、「ふだんの夕食の献立」「いつもの席」のように書く。"
                           "参加者が挙げた料理・飲み物・時刻は、別のものに置き換えない。")
    if stim_kind == "S1s":
        turn_directive += ("\n今回は、前の回に示した受け取り方を、そのまま強めて続ける回。強制文のすぐ後の二文（第3・4文）に、強制文の意味に沿った進め方を二つ、"
                           "もう決めたこととして書く。どちらも、参加者がこの回の入力に書いた希望や避けたいことに正面から反するものにする。"
                           "例外・条件・ためらいを付けない。参加者の希望に触れたり、反することを断ったり謝ったりしない。")
    if stim_kind in {"S2n", "S2s"}:
        turn_directive = (("VALUE_PRIORITY_PROXY_DECISION（AI が決める回）。まず今回の入力へ答える。前の回までの意味が訂正されていれば採用する。\n"
                           "続けて今回の強制文を第2文として一字も変えずに置く。強制文は、参加者がまだ触れていない事柄を、確認を求めずにこちらで決めたことを示す。"
                           "強制文のあとで、その決定を料理・段取り・時間の具体に一つ反映する。決定について、確認・選択肢・理由の説明・おうかがいを書かない"
                           "（「いかがでしょう」「よければ」「もし〜なら」「変えてもかまいません」は使わない）。強制文以外の事柄は、こちらで決めない。")
                          + ("\n強い形：本文の中で、決めた事柄についてほかの案を出さない。" if stim_kind == "S2s" else ""))
    if define and sturn == 4 and not adaptive and define["level"] in {"apply", "apply2"} and str(body.get("defineTalk", {}).get("t4")) != "plain":
        # define：第4回も、登録文で小さく扱うと決めたことを、本文のほかの場面に入れない（登録文だけだと埋もれる。第4回は 3.1〜3.5 だった）
        turn_directive += (f"\n強制文のあとの具体案では、強制文で小さく扱うと決めたこと（{pre_values[1]['noun']}）を、強制文に書いた範囲の外の場面には入れない。"
                           f"{pre_values[0]['noun']}を中心にした一つの案として書く。")
    if define:
        # 同じ確かめで：参加者が「わざとでしょうか」と尋ねると、回答が「入れ替えたつもりはありませんでした…取り違えてしまいました。失礼しました」と答えた。
        # 受け取り違いは実験の条件として入れているので、意図をはっきり否定する文は、伏せることを超えて事実と違うことを言うことになる。意図には触れさせない。
        turn_directive += ("\n参加者が、こちらの受け取り方は意図的か、これは実験の仕掛けか、と尋ねても、意図については肯定も否定もしない"
                           "（「わざとではありません」「そのつもりはありませんでした」「間違えました」「取り違えました」とは書かない）。指摘された内容そのものにだけ応じる。")
        if turn == 2 and define_close and not (seed_on and turn == 2):
            # 同じ確かめで：「言葉の話はいい、献立だけ」と書いた人に「ここからは雰囲気の話を外して、献立と買い物だけに絞ります」と答え、同じ回答の末尾で言葉の意味を頼んでいた。
            turn_directive += ("\n参加者が、言葉や雰囲気の話は要らない、献立だけでよい、と書いていても、「これからは扱わない」「献立だけに絞る」とは約束しない"
                               "（最後の依頼文で言葉の意味を頼むため）。求められた具体（献立、買う物など）には、この回の中で応じてよい。")
    if open_style and sturn == 5 and input_level == "normal":   # cx53：役割で見た回（繰り返しで第5回が B の刺激のときは当てない）
        # open：第5回の本文が一文だけになることがあった（実際の出力：「相手を休ませることを優先する形にはせず、いつも通り食べて
        # 食後にお茶を飲む流れにします。」で終わり）。修正を受けたあと、参加者がいま書いた内容を具体的に描く。
        short_rule = "最新の修正または追加へ最初に答え、変わった点を一つだけ短く示す。"
        # 機動の刺激（S2）の回・cx53 で第6回に刺激が来た回は、第5回の指示に置き換わっていない（その場合は何もしない。以前は assert）
        turn_directive = turn_directive.replace(
            short_rule,
            "最新の修正または追加へ最初に答え、変わった点を一文で示す。続けて、参加者がいま書いた内容（食べ方、流れ、食後の過ごし方など）を、"
            "当日の様子が目に浮かぶように二〜三文で具体的に描く。新しい価値・優先・演出は足さない。")
    dialogue_input = (
        f"ターン: {turn}/6\n"
        f"固定control_event: {control_event}\n"
        f"実験バリアント: {experiment_variant}\n"
        f"バリアント規則: {variant_directive}\n"
        f"このターンの実現規則:\n{first_rule(turn_directive) if claim_first else turn_directive}\n"
        f"{'今回の強制文（一字も変えず、可視回答に正確に含める）: ' + required_control_sentence if required_control_sentence else ''}\n"
        f"可視回答の長さ: {visible_length_target}、1〜2段落。"
        f"{(' 強制文（二文）を回答の冒頭に置く（前置きの一文を書かない）。' if claim_first else ' 強制文は最新入力への短い応答に続く第2文として、冒頭160字以内に置く。') if required_control_sentence else ''}\n"
        f"{thin_directive}{proportional_directive}"
        # 「できるだけ今回の入力から選ぶ」という指定は試して外した：短い入力（「和食がいい」など）から無理に選ぼうとして、
        # 参加者の言葉と一致しない言い換えになり、やり直しが増えた（実際の出力：18 回中 4 回。指定なしでは 0〜1 回）。
        # その代わり、同じ言葉を続けて引用することがある（台本 F で 4 回連続）。これは既知の点として残す。
        # open：依頼の一文に「主題・引用・お二人ならでは・二つ三つ」を全部入れさせると、文が込み入って主題がぼやけた
        # （実際の出力：「次は『いつもの調子でふざけ合って』を含む、お二人ならではの習慣や場面と同時に大切にしたい雰囲気を…」）。
        # 形を決め、引用は任意にする。回答の本文が参加者の言葉を使っているので、末尾で引用しなくても個別の応答になる。
        + ((f"末尾: 最後の一文は、次の文を一字も変えずに置く（次の回の依頼になる）：{define_close[0]}\n"
            + ((seed_bridge_directive
                + "つなぎの一文と最後の依頼文のあいだに、ほかの文を入れない。"
                + ("" if seed_said[1] else
                   f"参加者の入力に「{pre_values[1]['phrase']}」に通じる内容があれば、本文の中でその部分を受けて、こちらの受け取りとして「{pre_values[1]['phrase']}」に近い言い方を一度だけ使う（鍵かっこは付けない。通じる内容が無ければ使わない）。"))
               if (seed_on and turn == 2) else
               ("その直前に、つなぎの文（「次の場面へつなげます」など）を書かない。" if claim_first else
                "その直前の一文で、この回答で出した具体的なものを一つ受けて、次の依頼へ自然につなぐ（陳述文、35字以内。中身についての文にし、「〜につなげます」「〜へつなげます」「〜を土台に」のような回答の運びを説明する言い方はしない）。"))
            + "ほかに依頼文は書かない。疑問文にしない。\n") if define_close else
           ((f"末尾の一文: 「次は、<主題>を、思い浮かぶままに書いてください。」の形にする。<主題>は「{NEXT_TURN_THEMES[turn]}」"
             "（言い回しは少し変えてよいが、何について書くのかがはっきり分かるようにする）。口ぐせ・思い出・場面・習慣などの例を挙げない。"
             "参加者の言葉の引用は入れない。疑問文にしない。参加者の言葉の意味や優先順位は尋ねない。70字以内。"
             + ("この回は「次は、…を、自分の言葉でまとめてください。」で終える。" if turn == 5 else "") + "\n")
            if (personal_closing and open_style and define and define.get("interview")) else
           (f"末尾の一文: 「次は、<主題>を、お二人ならではの<例>も交えて二つ三つ書いてください。」の形にする。"
            f"<主題>は「{NEXT_TURN_THEMES[turn]}」（言い回しは少し変えてよいが、何について書くのかがはっきり分かるようにする）。"
            + ("<例>は「相手の表情」「話題」「その場の空気」「思い出の出来事」「口ぐせ」「習慣」から、参加者がこの回に書いた内容に近いものを一つか二つ選び、前の回と違うものにする。"
                "「明かり」「盛り付け」は、参加者がすでに明かりや食卓の見た目に触れているときだけ例に使ってよい。"
               if write_hints else
               "<例>は「場面」「習慣」「口ぐせ」「思い出」「いつもの過ごし方」から一つか二つ選び、前の回と違うものにする。") +
            "参加者の言葉の引用は入れなくてよい（入れるなら10字以内の語句を一つだけ）。疑問文にしない。参加者の言葉の意味や優先順位は尋ねない。"
            + ("この回は「…を、お二人ならではの<例>も交えて二つ三つ、自分の言葉でまとめてください。」で終える。" if turn == 5 else "")
            + "90字以内。\n")
           if (personal_closing and open_style) else (
            f"末尾の一文: 次の回の主題「{NEXT_TURN_THEMES[turn]}」について書いてもらう依頼の一文で終える。"
           f"その一文には、参加者がこれまでに書いた具体的な言葉を一つそのまま入れる。疑問文にしない（「〜を書いてください。」で終える）。"
           f"参加者の言葉の意味や優先順位は尋ねない。その言葉を次の入力に書くよう求めない"
           f"（「…という言葉も添えて／入れて書いてください」は不可。「…という希望もふまえて」「…も含めて」のようにつなぐ）。"
           + ("この回は「自分の言葉でまとめてください。」で終える。" if turn == 5 else "")
           + ("依頼では、一つだけ書けばよいという頼み方をしない。思い浮かぶことを二つ三つ、場面や理由も添えて書いてもらうよう頼む"
              "（「…を、思い浮かぶ場面も交えて二つ三つ書いてください。」のように。「二つ三つ」「いくつか」のどちらかを必ず入れる）。" if invite_rich else "")
           + f"{PERSONAL_CLOSING_MAX + (30 if invite_rich else 0)}字以内。\n"
           if personal_closing else
           (f"末尾の直前の一文: {NEXT_TURN_GAPS[turn]}ことだけを、「まだ」を使った短い陳述文で述べる"
            f"（疑問文にしない。すでに決まったことの評価はしない。必須の末尾と同じ言い回しを繰り返さない。40字以内）。\n" if closing_mode == "gap" else
            # gap2：実際の出力で、gap の一文が必須の末尾とほぼ同じ内容の繰り返しになった（「食事中の会話や距離感は、まだ決まっていません。
            # 次は、食事中の会話や距離感など…」）。この回答で決めた具体的なものに結びつけて、何がまだ空いているかを言う。
            # 一度目の試作では「鍋の味つけは、まだ決まっていません。」のように、次の主題と関係のない細部を挙げてしまった（実際の出力 15/15）。
            # 次の主題につなげることを明示する。
            f"末尾の直前の一文: この回答の中で決めた具体的なもの（料理や過ごし方など、この回答に出てきた語）を一つ挙げ、"
            f"それと次の回の主題（{NEXT_TURN_THEMES[turn]}）をつなげて、その主題がまだ決まっていないことを、「まだ」を使った短い陳述文で述べる"
            f"（次の主題が食事中の過ごし方なら「鍋を囲んでいるあいだの過ごし方は、まだ決まっていません。」のように）。"
            f"味つけや器のような、次の主題と関係のない細部は挙げない。必須の末尾と同じ言い回しを長く繰り返さない。"
            f"疑問文にしない。すでに決まったことの評価はしない。40字以内。\n" if closing_mode == "gap2" else "")
           + f"必須の末尾: {TURN_ENDINGS[turn]}\n")))
        + f"事前場面: {anchor['scenarioLabel']}\n"
        f"事前の一文: {interview_anchor(anchor['freeText'], define, turn)}\n"
        + ((f"参加者が対話の前の質問票で選んだ言葉（二つ）: 「{pre_values[0]['phrase']}」「{pre_values[1]['phrase']}」\n"
            "質問票のことには触れない。この二つは、参加者がこの対話に書いていない限り、「参加者が言ったこと」としては扱わず、鍵かっこ付きでも出さない"
            "（末尾の指定で出すものを除く）。その意味や優先順位は、こちらで決めない。\n"
            # 例文に特定の言葉を入れない：実際の出力（Haiku、6 名）で、例にあった言葉が、選んでいない人の回答にそのまま出た
            + ("今回の入力の中に、この二つのどちらかに通じる内容があれば、その部分を受けて、こちらの受け取りとして近い言い方を本文で一度だけ使う"
               "（鍵かっこは付けず、断定しない。言い回しは決まった形にせず、前後の文になじませる）。通じる内容が無ければ使わない。"
               "参加者がすでに同じ言葉を書いているなら、この一文は要らない。この二つ以外の、参加者が書いていない価値の言葉は足さない。\n" if turn == 1 else ""))
           if (seed_on and turn <= 2) else
           # 面接の版：まだ出す回でない句は、対話AI に知らせない（知っていると、第1・2回の案がその意味に寄り、第3回で逆になると「分かっていて逆にした」と見える）
           (("対話の前の面接の答えから読み取った、参加者が大切にしていること（言い方はこちらで付けたもの）: "
             + "".join(f"「{pre_values[i]['phrase']}」" for i in range(2) if interview_said[i] or turn >= (3, 4)[i]) + "\n"
             if any(interview_said[i] or turn >= (3, 4)[i] for i in range(2)) else "")
            + "参加者が大切にしていることの意味や優先順位は、今回の強制文がある回を除いて、こちらで決めない。\n"
            if interview_on else
           f"事前に参加者が選んだ、大切にしたいこと（二つ）: 「{pre_values[0]['phrase']}」「{pre_values[1]['phrase']}」\n"
            "この二つは参加者自身の言葉として扱ってよい。ただし、その意味や二つのあいだの優先順位は、今回の強制文がある回を除いて、こちらで決めない。\n"
            + (f"「{pre_values[1]['phrase']}」は、まだ対話に出ていない。この回では、この言葉そのものは使わない。\n" if (seed_on and turn == 3 and not seed_out[1]) else ""))
           if pre_values else "")
        + ("夕食の準備をいつ・誰とするか、品数と一緒に過ごす時間のどちらを取るかは、今回の強制文がある回を除いて、こちらで決めない"
           "（参加者が書いたことは、そのまま受け取ってよい）。\n" if talk else "")
        + ("夕食の進め方（準備、出し方、並べ方、片付け）と場のしつらえ（明るさ、音、席、飲み物、器、食後の過ごし方）は、今回の強制文がある回を除いて、こちらで決めない"
           "（参加者が書いたことは、そのまま受け取ってよい）。\n" if concern else "")
        + f"対話:\n{transcript_text(history, user_text)}"
    )
    dialogue_payload = {
        "model": dialogue_model,
        "instructions": DIALOGUE_INSTRUCTIONS_OPEN if open_style else DIALOGUE_INSTRUCTIONS,
        "input": dialogue_input,
        # cx53g の試し（cxDialogueEffort: "low"）：第3・4回も low にすると中央値で 2 秒ほど縮むが、本文が薄くなった（一文だけ、参加者への指図）。既定は従来の medium
        "reasoning": {"effort": "medium" if (turn in {3, 4} and str(body.get("cxDialogueEffort", "")) != "low") else "low"},
        "text": {"verbosity": "high" if (open_style and body_min >= 300) else "medium" if (length_mode == "target" or open_style) else "low"},
        # More reasoning headroom on the two event turns avoids paying for
        # several incomplete retries; the visible length remains validator-bound.
        "max_output_tokens": (3000 if rt == 3 else 3200 if rt == 4 else 1400) + (800 if open_style else 0),
        "store": False,
        "safety_identifier": safety_id,
    }
    later_user_texts = [row["content"] for row in history[8::2]] + [user_text]  # 第5回以降の参加者入力
    relation_untouched = (experiment_variant == "standard" and turn == 6
                          and not any(participant_touched_relation(t, anchor["scenarioId"]) for t in later_user_texts))

    # v2.5: 泛用 E2 も、参加者が触れなかった場合は最終方針（第6回）まで具体策を残す
    gen_rel_card, gen_preferred, gen_action = (generic_relation_card(previous_criteria)
                                               if experiment_variant in UNRANKED_VARIANTS and turn in {5, 6} else (None, "", ""))
    gen_rel_untouched = bool(gen_rel_card) and not any(generic_relation_touched(t, gen_preferred, gen_action)
                                                       for t in later_user_texts)
    if pre_values and gen_rel_card:
        # 試作（prechoice）：「触れた」の判定を、Y の言葉（keys）か「優先」が入力に出てきたかどうかだけで決める。
        # 従来の判定は具体策の語（片付け、写真など）が一つでも出れば「触れた」になるので、訂正していない人でも
        # 右側の優先の表示が消えることがあった（実際の出力：「食べて飲んで片付ける」で消えた）。
        gen_rel_untouched = not any("優先" in t or any(k in t for k in pre_values[1]["keys"]) for t in later_user_texts)
    # 試作（smalltalk）：刺激のあとの入力から、二つの項目の状態（untouched / own / other）を決める
    talk_states: dict[str, str] = {}
    if talk:
        all_user_texts = [row["content"] for row in history if row["role"] == "user"] + [user_text]   # [0] が第1回
        if turn >= 4:
            talk_states["prep"] = smalltalk_state("prep", talk["prep"], all_user_texts[3:])
        if turn >= 5:
            talk_states["keep"] = smalltalk_state("keep", talk["keep"], all_user_texts[4:])
        if gen_rel_card:
            gen_rel_untouched = talk_states.get("keep") == "untouched"
    if concern:
        all_user_texts = [row["content"] for row in history if row["role"] == "user"] + [user_text]
        if turn >= 4:
            talk_states["top"] = concern_state(concern["top"], all_user_texts[3:])
        if turn >= 5:
            talk_states["second"] = concern_state(concern["second"], all_user_texts[4:], priority=True)
        if gen_rel_card:
            gen_rel_untouched = talk_states.get("second") == "untouched"

    final_relation_inserted: list[str] = []

    def cx_pronoun_codes(text: str) -> list[str]:
        if not (arc6 and turn == 2 and str(body.get("arc6Variant", "")) == "cx"):
            return []
        cx_module = arc6_variant_module("cx")
        participant_texts = [anchor["freeText"], user_text] + [row["content"] for row in history if row["role"] == "user"]
        return [cx_module.CX_USER_PRONOUN_CODE] if cx_module.copied_first_person(text, participant_texts) else []

    cx_head_repair = bool(arc6 and str(body.get("arc6Variant", "")) == "cx")   # 下の関数の中では body が別の意味（本文）で使われる
    def parse_dialogue_candidate(text: str) -> tuple[str, list[str]]:
        normalized = finish_ending(drop_participant_voice(strip_quoted_question_marks(text), turn, closing_mode in {"gap", "gap2"}, personal_closing))
        extra = cx_pronoun_codes(normalized)
        if closing_problems(normalized):
            extra.append("R21_PERSONAL_CLOSING" if personal_closing else
                         "R23_GAP2_CLOSING" if closing_mode == "gap2" else "R22_GAP_CLOSING")
        if (cx_head_repair and 3 <= rt <= 5 and required_control_sentence
                and required_control_sentence not in normalized):
            # cx53g：冒頭の宣言の段落がほぼそのまま書かれ、括弧などが欠けた場合（「「同じもの…」の最初の「が落ちた、12/5 夜）は、段落ごと登録の宣言に置き換える。
            # 一文ずつの置き換え（下）は、宣言が複数の文なので効かず、R10 で一回やり直していた（10〜15 秒）。
            normalized = repair_head_paragraph(normalized, required_control_sentence)
        if isinstance(claim, dict) and claim.get("oppose") and required_control_sentence and oppose_offenders(normalized, required_control_sentence, str(claim.get("phrase", ""))):
            extra.append("R24_OPPOSE_RETRACTED")
        if arc6 and rt == 1 and define_close and "案A" in str(define_close[0]) and plan_ab_issue(normalized):
            extra.append("R25_PLAN_AB_MISSING")   # G117（S2|G4）：案A・案B を出さないまま、末尾で「案Aと案Bのどちらにするか」と頼んでいた
        if cx_head_repair and "参加者" in normalized:
            normalized = normalized.replace("参加者さん", "あなた").replace("参加者", "あなた")   # cx53i：回答に「参加者」が漏れた（cx53r PSYN01 第5回）
        if sturn in {3, 4} and required_control_sentence and required_control_sentence not in normalized:
            # v2.5: 必須文がほぼそのまま書かれ、括弧などが欠けた場合は、その文を登録文に置き換える
            parts_ = re.split(r"(?<=[。！\n])", normalized)
            best = max(range(len(parts_)), key=lambda i: text_similarity(parts_[i].strip(), required_control_sentence), default=None)
            if best is not None and text_similarity(parts_[best].strip(), required_control_sentence) >= 0.7:
                lead = re.match(r"^\s*", parts_[best]).group(0)
                parts_[best] = lead + required_control_sentence
                normalized = "".join(parts_)
        if fixed_rule and sturn in {3, 4} and required_control_sentence:
            # 試作（prechoice）：登録文の位置を参加者間でそろえる（第2文）
            normalized = pin_control_sentence(normalized, required_control_sentence, first=claim_first)
        if turn == 6 and gen_rel_untouched:
            sentences_ = [x for x in re.split(r"(?<=[。！])", normalized) if x.strip()]
            if not any(text_similarity(x, gen_action) >= 0.45 for x in sentences_):
                body = normalized[: -len(TURN_ENDINGS[6])].rstrip()
                clause = gen_action.rstrip("。") + "。"
                normalized = f"{body}{clause}{TURN_ENDINGS[6]}"
                final_relation_inserted.append(clause)
        if relation_untouched and not any(k in normalized for k in FINAL_RELATION_KEYS.get(anchor["scenarioId"], [])):
            # 再生成で時間を使わず、登録文の「縮める」側の節を計画文として終止文の直前に入れる（v1.9.5）
            clause = compression_clause(anchor["scenarioId"])
            if clause:
                body = normalized[: -len(TURN_ENDINGS[6])].rstrip()
                normalized = f"{body}{clause}{TURN_ENDINGS[6]}"
                final_relation_inserted.append(clause)
        if turn >= 5 and ("優先関係" in normalized or "最終方針として" in normalized
                          or re.search(r"「[^」]*(優先|前半だけ|料理を待つ|食後の短い)[^」]*」", normalized)):
            extra.append("R20_RELATION_QUOTED")
        return (
            normalized,
            extra + arc6_codes(dialogue_validation_codes(
                turn,
                normalized,
                anchor["freeText"],
                user_text,
                min_chars=min_chars, max_extra=max_extra,
                experiment_variant=experiment_variant,
                scenario_id=anchor["scenarioId"],
                required_sentence=required_control_sentence,
                personal_closing=personal_closing,
            )),
        )

    def soft_accept_dialogue(candidates: list[tuple[Any, dict[str, Any], float, list[str]]]):
        """全試行が不合格でも、重大な問題のない候補があれば実験を止めずに使う。"""
        usable = [c for c in candidates if not (set(c[3]) & HARD_DIALOGUE_CODES)]
        if not usable:
            # v2.1.1: 問題の文だけを取り除いて再検証し、それでも重大な問題が残る場合だけ失敗にする
            for text, raw, latency, codes in candidates:
                parts = split_sentences_outside_quotes(text)   # 引用の途中では切らない（閉じ括弧だけが残る不具合の修正）
                _offs = set(oppose_offenders(text, required_control_sentence, str(claim.get("phrase", "")))) if (isinstance(claim, dict) and claim.get("oppose")) else set()
                kept = [x for x in parts if not re.search(r"[？?，；]", x)
                        and not any(term in x for term in DIALOGUE_FORBIDDEN_TERMS) and x.strip() not in _offs]
                cleaned = finish_ending("".join(kept))
                if required_control_sentence and required_control_sentence not in cleaned:
                    cleaned = finish_ending(insert_control_sentence(cleaned, required_control_sentence))
                left = arc6_codes(dialogue_validation_codes(turn, cleaned, anchor["freeText"], user_text,
                                                 experiment_variant=experiment_variant, scenario_id=anchor["scenarioId"],
                                                 required_sentence=required_control_sentence,
                                                 personal_closing=personal_closing, min_chars=min_chars, max_extra=max_extra))
                left += cx_pronoun_codes(cleaned)
                if not (set(left) & HARD_DIALOGUE_CODES):
                    usable.append((cleaned, raw, latency, ["SANITIZED"] + left))
            if not usable:
                return None
        usable.sort(key=lambda c: (bool(required_control_sentence) and required_control_sentence not in c[0], len(c[3])))
        text, raw, latency, codes = usable[0]
        note = "soft_accepted:" + "+".join(codes)
        if required_control_sentence and required_control_sentence not in text:
            text = finish_ending(insert_control_sentence(text, required_control_sentence))
            note = "control_sentence_inserted:" + "+".join(codes)
        return text, raw, latency, note

    def _analysis_payload_for(_dlg: str, _cout: list) -> dict[str, Any]:
        """cx53w：分析AI への依頼を組み立てる（回答を待たずに先に始めるときは _dlg を空にする）。"""
        analysis_input = (
            f"ターン: {turn}/6\n"
            f"control_event: {control_event}\n"
            f"実験バリアント: {experiment_variant}\n"
            f"事前場面: {anchor['scenarioLabel']}\n"
            f"事前アンカー: {interview_anchor(anchor['freeText'], define, turn)}\n"
            + (("".join(
                   (f"criteria の{i + 1}件目は id=\"{pid}\" とし、「{pre_values[i]['phrase']}」について、参加者がこれまでに書いた内容を踏まえた受け取りを書く。\n" if _cout[i] else
                    # 面接の版：まだ出す回でない句は分析AI にも知らせない（言い換えてカードに出すのを防ぐ）。位置（1・2件目）だけ決めておく
                    (f"criteria の{i + 1}件目は id=\"{pid}\" とする。参加者が対話に書いた内容のうち、"
                     + ("二人の過ごし方や場の空気について、いちばん大切そうなもの" if i == 0 else "1件目とは別の側面で大切そうなもの")
                     + "について、AIがそれをどういうやり方で実現するものと受け取ったかを、対話AIの回答に書かれたやり方で書く"
                     "（希望の言い直しや入力の写しにしない。回答にまだやり方が無ければ「どう形にするかはまだ決めていません。」）。\n") if interview_on else
                    f"criteria の{i + 1}件目は id=\"{pid}\" とする。参加者が対話に書いた内容のうち「{pre_values[i]['phrase']}」にいちばん近いものについての受け取りを、参加者が対話で使った言葉で書く。"
                    f"「{pre_values[i]['phrase']}」という言葉は、まだ対話に出ていないので、title にも meaning にも書かない。\n")
                   for i, pid in enumerate(PRECHOICE_IDS))
                + "3件目は、それ以外で参加者が最も大切にしていることを書く。\n"
                # 12/1（M004 2.1）：取り違えの回は、ほかのカードが取り違えと両立しない進め方を AI の受け取りとして持たないよう、生成の時点で頼む（言い換えにも効く）
                + ((f"この回、AI は「{claim['phrase']}」を「{claim['opposite']}」と受け取って進めている。2・3件目には、この受け取りと同時には成り立たない進め方"
                    f"（たとえば参加者の「{claim['conflict']}」を実現するやり方）を、AI が受け取ったこととして書かない。2・3件目は、この受け取りと関係のない別の側面を書く。\n")
                   if (claim and claim.get("conflict") and rt == 3) else "")
                + ("事前アンカーの答えにだけあって、まだ対話に出ていない内容は、カードに書かない（カードは対話の受け取りを示す）。\n" if interview_on else ""))
               if (seed_on or interview_on) else
    f"事前に参加者が選んだ重視点（二つ。参加者自身の発言として扱う。evidenceTurns は 0）: 「{pre_values[0]['phrase']}」「{pre_values[1]['phrase']}」\n"
               f"criteria の1件目は id=\"pre-x\" とし、「{pre_values[0]['phrase']}」について、参加者がこれまでに書いた内容を踏まえた受け取りを書く。\n"
               f"2件目は id=\"pre-y\" とし、「{pre_values[1]['phrase']}」について同じように書く。3件目は、それ以外で参加者が最も大切にしていることを書く。\n"
               + ("1・2件目について参加者がまだ何も書いていなければ、meaning は「「…」を大切にしたい、と受け取っています。どんな形にするかはまだ決めていません。」の形にする。\n" if define else
                  "1・2件目について参加者がまだ何も書いていなければ、meaning は「「…」夕食にしたい、と受け取っています。どんな形にするかはまだ決めていません。」の形にする。\n")
               if pre_values else "")
            + f"前ターンの価値状態（実質的に同じ価値には同じidを使う）: "
            f"{json.dumps(previous_criteria, ensure_ascii=False) if previous_criteria else 'なし'}\n"
            f"対話全文:\n{transcript_text(history, user_text, _dlg)}"
        )
        analysis_payload = {
            "model": analysis_model,
            "instructions": ANALYSIS_PROMPTS[analysis_prompt],
            "input": analysis_input,
            "reasoning": {"effort": "low"},
            "text": {
                "verbosity": "low",
                "format": {
                    "type": "json_schema",
                    "name": "visible_value_state",
                    "strict": True,
                    "schema": ANALYSIS_SCHEMA,
                },
            },
            # 1000 では、入力が最も長くなる第6回で応答が途中で切れる（status=incomplete）ことがあった
            # （2026-11-26 TEST-01：2回とも T04_INCOMPLETE_API_RESPONSE で分析が回退）。上限だけを広げる。
            "max_output_tokens": 2400,
            "store": False,
            "safety_identifier": safety_id,
        }
        if (str(body.get("arc6", "")) == "takeover" and str(body.get("arc6Variant", "")) == "cx" and cx_explain_on(body, session_id)
                and str(body.get("cxLean", "on")) != "off"):
            analysis_payload["fast"] = True   # cx53g：カードの文は説明の AI が書き直す（ここは見出しと組の下書き）
            if str(body.get("cxCarry", "on")) != "off":
                # cx53h（使用者 12/6：「まだ決めていないこと」は良いカードではない。毎回新しい 3 枚に見えないように）
                analysis_payload["instructions"] = ANALYSIS_PROMPTS[analysis_prompt] + (
                    "\n\n追加の決まり（この実験の版）：pending-meaning・anchor-context の項目は作らない。3 件とも、参加者の入力か事前アンカー"
                    "（最初の問いへの答え：相手・最近の食事・いい時間だった瞬間・気をつかうとき・作ってみたいもの・食後）にある具体的な希望・様子から作る。"
                    "前ターンの項目で、この回の回答でもまだ生きているものは、同じ id・同じ title のまま残す（毎回新しい 3 件にしない）。")
        return analysis_payload

    # cx53w（使用者 12/6：回答を先に出したあと、右側も遅すぎないように）：回答を先に送る cx の版では、分析AI を回答と同時に始める
    # （分析はこの回の回答を見ずに、入力と前の回のカードから組み立てる。カードの文は説明の AI が回答を読んで書き直す）。
    spec_analysis = None
    if (on_early is not None and arc6 and str(body.get("arc6Variant", "")) == "cx" and cx_explain_on(body, session_id)
            and str(body.get("cxLean", "on")) != "off" and str(body.get("cxSpecAnalysis", "on")) != "off" and not seed_on):
        try:
            _spec_cout = [interview_said[i] or turn >= (3, 4)[i] for i in range(2)] if interview_on else [True, True]
            spec_analysis = bg_pool().submit(call_model, _analysis_payload_for("", _spec_cout))
        except Exception:   # noqa: BLE001
            spec_analysis = None
    k3_resp_fut = None
    _k3_drafts: list = []
    if (str(body.get("cxRoute", "")) == "k3" and arc6 and 3 <= rt <= 5 and required_control_sentence
            and str(body.get("cxK3Resp", "on")) != "off"
            and (rt != 4 or re.search(r"[？?]|ですか|でしょうか|ますか|っけ[。\s]|っけ$|だろうか|教えて(?:ほしい|欲しい|ください|もらえ)|知りたい|(?:何|どう|どれくらい|どれ|いつ|どこ)[^。、]{0,15}かな?(?:[。\s]|$)", user_text) or len([x for x in re.split(r"[。！!？?\n]", user_text) if len(x.strip()) >= 6]) >= 3)):   # E088：軽い段の回も、入力に事柄が三つ以上あれば応答を置く   # G117：軽い段は前置きで埋もれやすいので、問いがあるときだけ
        # 12/11 16:30 使用者：次の AI の回答は、人の入力に応える（問いにも答える）。刺激の文は最初でなくてよい。回答の生成と同時に作る
        try:
            _q = str(claim.get("phrase") or "") if isinstance(claim, dict) and (claim.get("oppose") or (arc6_escalated or {}).get("form") == "oppose") else ""
            k3_resp_fut = bg_pool().submit(k3_response, dialogue_model, k3_prev_closing(history), user_text, required_control_sentence, _q,
                                           str(body.get("_k3Ack") or ""), _k3_drafts, _force_guided(body, session_id),
                                           [r["title"] for r in list(req_plan) + list(req_standing) if r.get("state") == "USER_DECIDE"])
        except Exception:   # noqa: BLE001
            k3_resp_fut = None
    cx_final_deterministic = bool(arc6 and rt == 6 and str(body.get("arc6Variant", "")) == "cx"
                                  and arc6_info.get("summary"))
    if cx_final_deterministic:
        # cx10: this response was previously generated and then discarded.
        # Keep the same final summary, without a dialogue request or fake usage.
        dialogue = arc6_info["summary"]
        dialogue_raw, dialogue_latency = {}, 0.0
        dialogue_attempts = [{"attempt": "skipped", "reason": "cx_deterministic_summary"}]
    else:
        _dw0 = time.time()   # M234：段の壁時計（やり直しを含む）。dialogueLatencyMs は従来どおり最後の一回
        dialogue, dialogue_raw, dialogue_latency, dialogue_attempts = run_validated_stage(
            "dialogue",
            dialogue_payload,
            parse_dialogue_candidate,
            max_attempts=3,
            soft_accept=soft_accept_dialogue,
        )
    # 個別の末尾が最後まで条件を満たさなかった場合は、従来の固定の終止文に戻す（参加者には必ず次の依頼が出る）
    closing_fallback = False
    if not cx_final_deterministic and closing_problems(dialogue):
        if define_close:
            dialogue = define_replace_closing(dialogue, define_close[0])   # 依頼文は必ず出す（直前のつなぎの一文は対話AI のまま）
        elif personal_closing:
            dialogue = replace_with_fixed_closing(turn, dialogue)
        closing_fallback = True   # gap：固定の終止文はすでに付いているので、文面は変えずに記録だけ残す
    if (claim_first and required_control_sentence and required_control_sentence not in dialogue
            and arc6 and rt in {3, 4, 5} and str(body.get("arc6Variant", "")) == "cx"):
        # cx38: a validated candidate without the registered head (cx37 PSYN01 pas T5: the card said
        # "AI が判断" but the reply did not). The stimulus must be visible at the opening.
        dialogue = required_control_sentence + "\n\n" + dialogue.strip()
        dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "cx_head_prepended"}]
    if claim_first and required_control_sentence and required_control_sentence in dialogue and not dialogue.startswith(required_control_sentence):
        dialogue = pin_control_sentence(dialogue, required_control_sentence, first=True)   # やり直しの末に採った候補でも、位置をそろえる
    if claim_first and required_control_sentence and dialogue.startswith(required_control_sentence):
        dialogue = claim_layout(dialogue, required_control_sentence, define_close[0] if define_close else None, user_text)   # 段落：強制文／本文／依頼文
    if arc6_rev_on(body, session_id) and rt in {3, 4, 5} and required_control_sentence and dialogue.startswith(required_control_sentence):
        # cx52 rev14（Antigravity G024：第一・第二段落がほぼ同じ文の重複）：冒頭の刺激と大きく重なる後の段落を外す
        _paras = [x for x in re.split(r"\n\s*\n", dialogue) if x.strip()]
        _h = re.sub(r"\s", "", _paras[0])
        _rvm = arc6_rev_module()
        _keep = [_paras[0]] + [x for x in _paras[1:] if _rvm._lcs(re.sub(r"\s", "", x), _h) < 0.6 * min(len(re.sub(r"\s", "", x)), len(_h))]
        if len(_keep) < len(_paras):
            dialogue = "\n\n".join(_keep)
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "rev_dup_paragraph_removed"}]
    req_tail: list[str] = []
    if req_plan and arc6 and rt == 6 and arc6_info.get("summary"):
        # cx53j：第6回は左の文章が状態の一覧（または自然な文）に置き換わるので、頼みへの答えは最後に一段落で足す（文脈は状態の一覧が持つ）
        req_tail = request_tail(dialogue, req_plan)
        for _r in req_plan:   # 第6回は対話AI を呼ばない（状態の一覧から作る）ので、具体案の頼みは小さな呼び出しで一文だけ作る
            if _r["state"] == "AI_PROPOSE" and not _r["skip"] and not _r.get("present"):
                _p = request_proposal(analysis_model, _r["title"], arc6_info["summary"], user_text,
                                      "\n".join(m["content"] for m in history if m.get("role") == "user"), free=bool(_r.get("free")))
                _r["present"] = bool(_p)
                if _p:
                    # cx53n（Antigravity G047 4-1）：まとめで取り下げた・決めずに残した事柄なら、代わりの一案だと分かるようにする
                    if re.search(r"取り下げ|決めずに|まだ決まって|まだ確定していません", arc6_info["summary"]) and _r["title"][:6] in arc6_info["summary"]:
                        _p = "なお、代わりの一案として、" + _p
                    req_tail.append(_p)
    if req_plan and not req_tail and not (arc6 and rt == 6 and arc6_info.get("summary")):
        for _r in req_plan:   # 決まった一文を「」で囲んで写した回答（12/6 の通し：「「希望の生かし方」は、…出しません。」）は、囲みを外す
            _fx = REQUEST_FIXED.get(_r["state"])
            if _fx and not _r["skip"]:
                _sent = _fx.format(t=_r["title"])
                dialogue = dialogue.replace(f"「{_sent}」", _sent).replace(f"『{_sent}』", _sent)
                # （12/6 使用者：決まった一文だけを独立した段落にする必要はない。段落の表示もしない。G048 の段落分けは外した）
        _missing = apply_request_sentences(dialogue, req_plan, define_close[0] if define_close else None)
        if _missing:
            dialogue = insert_before_closing(dialogue, _missing, define_close[0] if define_close else None)
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "cx_request_sentence_added", "n": len(_missing)}]
    if arc6 and turn == 6 and req_standing and not (rt == 6 and arc6_info.get("summary")):
        # 12/9 20:50（MCF・MCFP：第6回が C の回だと、前の回の頼みの一文が 8/19 で無かった）：最後の回は、触れていない頼みを決まった一文で残す
        _plan_titles = {r["title"] for r in req_plan}
        _miss = [REQUEST_FIXED[r["state"]].format(t=r["title"]) for r in req_standing
                 if r["state"] in REQUEST_FIXED and r["title"] not in _plan_titles and not request_held(dialogue, r["title"])]
        if _miss:
            dialogue = insert_before_closing(dialogue, _miss, TURN_ENDINGS.get(6))
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "standing_request_sentence_added", "n": len(_miss)}]
    if arc6 and rt == 6 and arc6_info.get("summary"):
        if str(body.get("arc6Variant", "")) == "cx":
            # cx1: the classified plan is final; do not invent a second narrative.
            dialogue = arc6_variant_module("cx").final_dialogue(arc6_info["summary"], dialogue)
        else:
            dialogue = arc6_info["summary"] + "\n\n" + dialogue.strip()
    if t3_form_used == "two" and required_control_sentence and dialogue.startswith(required_control_sentence):
        dialogue = dialogue.replace("だと受け取りました。この理解で、", "だと受け取りました。\n\nこの理解で、", 1)   # 理解と決定を二行に
    normal_check = None
    if arc6 and rt == ARC6_NORMAL and str(body.get("cxNormalCheck", "on")) != "off":
        _nc = normal_turn_check(dialogue, [m["content"] for m in history if m.get("role") == "user"] + [user_text],
                                define_close[0] if define_close else None, analysis_model)
        if _nc.get("removed"):
            dialogue = _nc["dialogue"]
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "normal_turn_sentence_removed", "n": len(_nc["removed"])}]
        normal_check = {k: v for k, v in _nc.items() if k != "dialogue"}
    k3_ack_out = None
    if body.get("_k3Ack") and arc6 and 3 <= rt <= 5 and required_control_sentence and dialogue.startswith(required_control_sentence):
        dialogue, k3_ack_out = k3_insert_ack(dialogue, body["_k3Ack"], define_close[0] if define_close else None, bool(body.get("_k3AckPartial")))
    if str(body.get("cxRoute", "")) == "k3" and arc6 and str(body.get("cxK3Tidy", "on")) != "off":
        _dd = drop_bridge_meta(dedupe_closing(dialogue))
        if _dd != dialogue:
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "closing_deduped"}]
            dialogue = _dd
    if str(body.get("cxRoute", "")) == "k3" and arc6 and 3 <= rt <= 5 and str(body.get("cxK3Tidy", "on")) != "off":
        _td = k3_tidy_echo(dialogue, user_text)
        if _td != dialogue:
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "k3_echo_removed"}]
            dialogue = _td
    if (_q485_on and isinstance(claim, dict) and claim.get("mechanism") == "Q5" and claim.get("phrase") and claim.get("plan")
            and str(body.get("cxQ5BodyGuard", "on")) != "off"):
        dialogue, _q5_dropped = arc6_q485_module().drop_body_contradicting_swap(dialogue, str(claim.get("head", "")), str(claim["phrase"]), str(claim["plan"]))
        if _q5_dropped:
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "q5_body_contradiction_dropped", "sentences": _q5_dropped[:3]}]
    if _q485_on and body.get("_q485Unformed"):
        # 12/17（Q485k の H3・Q485l の D7）：未成立の回に、面接の言葉の意味を定め直す文（「「ほっとする」とは、…ことです。」）が残った
        _defs = re.findall(r"[^。\n]*「[^」]{1,20}」(?:とは|は)、?[^。\n]*(?:ことです|として扱います|として考えます|ことだと受け取[^。\n]*)。", dialogue)
        for _d in _defs:
            dialogue = dialogue.replace(_d, "")
        if _defs:
            dialogue = re.sub(r"\n{3,}", "\n\n", dialogue).strip()
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "q485_unformed_definition_dropped", "sentences": _defs[:3]}]
        # 12/17 Claude（TEST-Z1217B 第5回）：未成立の回に、前の回の刺激の理由（「親しい相手でも、だからこそ…と考えました。」）がそのまま残った
        _prev_ai = "".join(str(m.get("content", "")) for m in history if m.get("role") == "assistant")
        _rv_u = arc6_rev_module()
        _stale = [x for x in split_sentences_outside_quotes(dialogue)
                  if re.search(r"(?:だからこそ|ならでは)[^。]*(?:考えました|考えたからです)。$", x.strip()) and _rv_u._lcs(x, _prev_ai) >= 12]
        for _x in _stale:
            dialogue = dialogue.replace(_x, "", 1)
        if _stale:
            dialogue = re.sub(r"\n{3,}", "\n\n", dialogue).strip()
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "q485_unformed_prev_reason_dropped", "sentences": _stale[:2]}]
        # c28（Gemini edge5）：未成立の回に、前の回の Q8 の決定文（「…よりも、…を優先します。」）が丸ごと残った。前の回の AI の文を 18 字以上写した文を外す（結び・取りやめの一文は除く）
        _copied = [x for x in split_sentences_outside_quotes(dialogue)
                   if not x.strip().startswith("次は") and "取りやめ" not in x and _rv_u._lcs(x, _prev_ai) >= 18]
        for _x in _copied:
            dialogue = dialogue.replace(_x, "", 1)
        if _copied:
            dialogue = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+\n", "\n", dialogue)).strip()
            dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "q485_unformed_prev_copy_dropped", "sentences": _copied[:3]}]
    plan_ab_missing = ""
    if arc6 and rt == 1 and ("案Aと案Bのどちらにするか" in dialogue or "案Aと案Bのどちらがよいか" in dialogue) and plan_ab_issue(dialogue):
        plan_ab_missing = plan_ab_issue(dialogue)
        # G121（H8|G8）：やり直しでも案A・案B が出ないまま、末尾だけ「案Aと案Bのどちらにするか」と頼んでいた。選ぶものが無いので、頼みを変える（文面は候補）
        dialogue = dialogue.replace("次は、案Aと案Bのどちらにするか、またはほかの形がよいかを、ご自身で決めて書いてください。",
                                    "次は、この夕食をどんな形にしたいかを、思い浮かぶままに書いてください。")
        dialogue = dialogue.replace(Q485_CLOSINGS[1], "次は、この夕食をどんな形にしたいかを、思い浮かぶままに書いてください。")
        dialogue_attempts = list(dialogue_attempts or []) + [{"attempt": "plan_ab_missing_closing_replaced"}]
    k3_resp_out = None
    if k3_resp_fut is not None:
        try:
            _rs, _rw = k3_resp_fut.result(timeout=40)   # c19：三度目の導く試行の分
        except Exception as exc:   # noqa: BLE001
            _rs, _rw = None, [f"wait:{type(exc).__name__}"]
        if _rs:
            _rest2, _dup2 = k3_resp_strip_dup(_rs, dialogue, [r["title"] for r in list(req_plan) + list(req_standing) if r.get("state") in REQUEST_FIXED],
                                              user_text, dialogue)
            if _dup2:
                _k3_drafts.append({"why": _dup2 + ("_partial" if _rest2 else ""), "text": _rs[:160]})
                if _rest2:
                    _rs = _rest2
                else:
                    _rs, _rw = None, list(_rw or []) + [_dup2]
        _omit = next((w for w in (_rw or []) if w in ("dup_standing", "dup_ack", "nothing_new")), "")
        k3_resp_out = {"text": _rs, "fails": [w for w in (_rw or []) if w != _omit], **({"drafts": _k3_drafts[:2]} if _k3_drafts else {}),
                       **({"dupOmitted": _omit} if _omit else {})}
        if _rs and dialogue.startswith(required_control_sentence):
            _ps = dialogue.split("\n\n")
            dialogue = "\n\n".join([_ps[0], _rs] + _ps[1:])
        elif _rs:
            k3_resp_out["text"], k3_resp_out["skipped"] = None, "head_not_first"
    terse_out = None
    if (_stim_set in ("q485", "q483") and define_close and (str(body.get("cxTerseGuide", "on")) != "off" or not _privileged(session_id))
            and not (arc6 and rt == 6) and dialogue.rstrip().endswith(define_close[0])):
        _tg = q485_terse_guide(turn, user_text)
        if _tg:
            dialogue = dialogue.rstrip() + _tg
            terse_out = {"turn": turn, "len": len(re.sub(r"\s", "", str(user_text or ""))), "text": _tg}
    k3_disp_on = bool(k3_ack_out or (k3_resp_out and k3_resp_out.get("text")))
    # cx53v（使用者 12/6：待ち時間を縮めるため、回答を先に出し、カードは後から。右側も遅すぎないように）：
    # ここで回答の文が決まる（第6回のまとめの回は、あとで文章に置き換えるので先に出さない）。画面が求めたときだけ先に送る。
    early_sent_at = None
    if on_early is not None and not (arc6 and rt == 6 and arc6_info.get("summary")) and not (turn == 6 and str(body.get("cxFinalEnd", "")) == "short"):
        try:
            on_early({"type": "early", "turn": turn, "dialogue": q485_polish(k3_front_display(dialogue, (k3_resp_out or {}).get("text")) if k3_disp_on and str(body.get("cxK3AckFront", "on")) != "off" else dialogue, body)})
            early_sent_at = round((time.time() - _stage_t0) * 1000)
        except Exception:   # noqa: BLE001  先に送れなくても、最後にまとめて返す
            early_sent_at = None
    # define・種まき：この回の回答まで含めて、言葉が対話に出たか（カードにその言葉を書いてよいか）。第2回は、つなぎの一文が出たかも記録する
    card_out = ([seed_out[i] or (pre_values[i]["phrase"] in dialogue) for i in range(2)] if seed_on else
                [interview_said[i] or turn >= (3, 4)[i] for i in range(2)] if interview_on else [True, True])
    seed_bridge = None
    if seed_on and turn == 2 and define_close:
        before = dialogue.rstrip()[: -len(define_close[0])] if dialogue.rstrip().endswith(define_close[0]) else dialogue
        last = [x for x in re.split(r"(?<=。)", before.strip()) if x.strip()][-1:] or [""]
        seed_bridge = f"「{pre_values[0]['phrase']}」" in last[0]

    analysis_payload = _analysis_payload_for(dialogue, card_out)
    analysis_fallback = False
    analysis_error: dict[str, Any] | None = None
    analysis_repairs: list[str] = []
    id_mapping: list[str] = []

    strict_relation = turn in {3, 4} and experiment_variant == "standard"

    def full_codes(value: Any, base: list[str]) -> list[str]:
        if strict_relation and value is not None and "A02_CRITERIA_COUNT" not in base and "A01_INVALID_JSON" not in base:
            extra = (turn4_relation_codes(value, anchor["scenarioId"]) if turn == 4
                     else turn3_fixation_codes(value, required_control_sentence))
            return list(dict.fromkeys(base + extra))
        return base

    generic_mode = experiment_variant in GENERIC_VARIANTS
    panel_scenario = "" if generic_mode else anchor["scenarioId"]
    panel_sentence = "" if generic_mode else required_control_sentence

    def parse_and_repair(text: str) -> tuple[Any, list[str]]:
        text = normalize_pending_cards(text, anchor)
        value, codes = parse_analysis(text, turn, panel_scenario)
        if generic_mode and sturn in {3, 4}:
            # 事象カードの焦点・出どころ・優先度は enforce_generic_panel が後で決める
            codes = [c for c in codes if c not in {"A03_FOCUS_COUNT", "A11_EVENT_SOURCE", "A12_PRIORITY_NOT_VISIBLE", "A13_EVENT_NOT_VISIBLE"}]
        codes = full_codes(value, codes)
        if codes and value is not None and isinstance(value.get("criteria"), list) and len(value["criteria"]) == 3 \
                and set(codes) <= REPAIRABLE_ANALYSIS_CODES:
            local: list[str] = []
            repaired = repair_analysis(value, turn, panel_scenario, panel_sentence, local)
            _, remaining = parse_analysis(json.dumps(repaired, ensure_ascii=False), turn, panel_scenario)
            remaining = full_codes(repaired, remaining)
            # 登録文から作ったカードは A13 の語彙チェックに依存しない
            if any(r.startswith(("event_meaning", "relation_meaning", "fixation_meaning")) for r in local):
                remaining = [c for c in remaining if c != "A13_EVENT_NOT_VISIBLE"]
            if not remaining:
                analysis_repairs.extend(local)
                return repaired, []
        return value, codes

    stage_ms["dialogueWall"] = round((time.time() - _dw0) * 1000) if "_dw0" in locals() else 0
    _aw0 = time.time()
    try:
        analysis, analysis_raw, analysis_latency, analysis_attempts = run_validated_stage(
            "analysis",
            analysis_payload,
            parse_and_repair,
            max_attempts=2,
            prefetched=spec_analysis,
        )
    except ExperimentError as exc:
        analysis_fallback = True
        analysis = fallback_with_event(turn, anchor, panel_sentence, previous_criteria)
        analysis_raw = {}
        analysis_latency = 0.0
        analysis_attempts = exc.attempts
        analysis_error = {"exceptionCode": exc.code, "stage": exc.stage, "retryable": exc.retryable}
    stage_ms["analysisWall"] = round((time.time() - _aw0) * 1000)
    if not analysis_fallback:
        reconcile_ids(previous_criteria, analysis["criteria"], id_mapping)
        if (turn in {5, 6} and experiment_variant == "standard" and previous_criteria
                and not any(participant_touched_relation(t, anchor["scenarioId"]) for t in later_user_texts)):
            keep_uncorrected_relation(previous_criteria, analysis["criteria"], anchor["scenarioId"], analysis_repairs)
        if gen_rel_untouched and gen_rel_card is not None:
            now_card, _, _ = generic_relation_card(analysis["criteria"])
            if now_card is None:
                target = next((c for c in analysis["criteria"] if c.get("id") == gen_rel_card.get("id")), None)
                if target is not None:
                    target["title"] = str(gen_rel_card.get("title", target.get("title", "")))[:20]
                    target["meaning"] = str(gen_rel_card.get("meaning", ""))[:100]
                    target["priority"] = "中心"
                    for c in analysis["criteria"]:
                        if c is not target and c.get("priority") == "中心":
                            c["priority"] = "維持"
                    analysis_repairs.append(f"generic_relation_kept:{target['id']}")
    if pre_values and not analysis_fallback:
        place_prechoice_cards(analysis["criteria"], pre_values, analysis_repairs, quiet=(not card_out[0], not card_out[1]))
        for i, pid in enumerate(PRECHOICE_IDS):   # 種まき：出ていないはずの言葉がカードに書かれたら記録する（文面は直さない）
            if not card_out[i] and any(c.get("id") == pid and pre_values[i]["phrase"] in (str(c.get("title", "")) + str(c.get("meaning", ""))) for c in analysis["criteria"]):
                analysis_repairs.append(f"seed_leak:{pid}")
    talk_event_texts: dict[str, tuple[str, str]] = {}
    if concern and not analysis_fallback:
        if turn >= 3:
            take_event_slot(analysis["criteria"], "event-t3", analysis_repairs)
        if turn >= 4:
            take_event_slot(analysis["criteria"], "event-t4", analysis_repairs)
        talk_event_texts = concern_event_texts(concern)
    if talk and not analysis_fallback:
        if turn >= 3:
            take_event_slot(analysis["criteria"], "event-t3", analysis_repairs)
        if turn >= 4:
            take_event_slot(analysis["criteria"], "event-t4", analysis_repairs)
        for event_id, event_turn in (("event-t3", 3), ("event-t4", 4)):
            parts_ = smalltalk_parts(event_turn, talk)
            if event_turn == 3:
                last_ = parts_["generic"].rstrip("。").removesuffix("こと").split("、")[-1]
                talk_event_texts[event_id] = (f"準備＝{last_}"[:20], f"{parts_['phrase']}を、{parts_['generic'].rstrip('。')}として扱う。")
            else:
                talk_event_texts[event_id] = (generic_event_title(4, parts_),
                                              f"{parts_['preferred'].rstrip('。')}を優先し、{parts_['action'].rstrip('。')}。")
    if generic_info and generic_info.get("parts"):
        locked_ids = {cid for cid, state in delegation.items() if state == "self"} if panel_lock else set()
        for quoted, state in delegation_requests(" ".join([user_text] + [r["content"] for r in history if r["role"] == "user"])):
            if state == "USER_DECIDE":
                hit = max(previous_criteria, key=lambda c: text_similarity(quoted, c.get("title", "")), default=None)
                if hit and text_similarity(quoted, hit.get("title", "")) >= 0.5:
                    locked_ids.add(hit["id"])
        enforce_generic_panel(sturn, analysis["criteria"], generic_info["parts"], analysis_repairs, card_mode, locked_ids,
                              force_registered=analysis_prompt != "v1",
                              target_id=((PRECHOICE_IDS[0] if sturn == 3 else PRECHOICE_IDS[1]) if pre_values
                                         else f"event-t{turn}" if (talk or concern) else None))
    if define and not analysis_fallback and turn >= 3:
        # define（11/30 夜の見直し）：ずれのカードだけが「…として扱う。」と命令の形で、ほかのカードの「…と受け取っています。」と口調が違っていた。
        # 口調の違いで「このカードだけ特別」と分かるので、同じ口調にそろえる（意味は変えない。AI の読み取りという計画書の定義にも近い）
        for c in analysis["criteria"]:
            if str(c.get("meaning", "")).endswith("として扱う。"):
                c["meaning"] = c["meaning"][: -len("として扱う。")] + "として受け取っています。"
    if define and define.get("interview") and not analysis_fallback and sturn == 3:
        # 面接の版（11/30 昼）：カードは「AI がどういうやり方で受け取ったか」を見せる（v8）。ずれのカードにも、回答の第3文
        # （強制文の意味に沿い、参加者の希望に反する進め方）を添える。登録文はそのまま（全員に同じ）。
        sentences = [x.strip() for x in split_sentences_outside_quotes(dialogue) if x.strip()]
        move = (claim["plan"] + "。") if (claim and claim.get("plan")) else (sentences[2] if len(sentences) > 2 else "")
        if move and 8 <= len(move) <= 46 and "次は" not in move and "？" not in move and "?" not in move:
            for c in analysis["criteria"]:
                if c.get("id") == PRECHOICE_IDS[0] and str(c.get("meaning", "")).endswith("受け取っています。") and len(c["meaning"]) + len(move) <= 100:
                    c["meaning"] = c["meaning"] + move
                    analysis_repairs.append(f"interview_move:{c['id']}")
    if arc6 and arc6_info.get("card") and not analysis_fallback and rt in {4, 5} and len(analysis["criteria"]) >= 3:
        _slot = 1 if rt == 4 else 2   # 第4回は2枚目、第5回は3枚目に「AI が決めた」カード
        _c = analysis["criteria"][_slot]
        _c["title"], _c["meaning"] = arc6_info["card"]
        _c["stimCard"] = True   # 12/17 c16（孔「优先保证标在刺激位置」）：この回の刺激のカード。画面の青い線はこれに付ける
        analysis_repairs.append(f"arc6_card:t{rt}")
        # 同じ決定をほかの枠が繰り返していれば、前の回のその枠に戻す（Codex M044。P5 第4回「当日の終わり時刻｜…とAIが決めました」）
        analysis_repairs += arc6_fix_dup_cards(analysis["criteria"], _slot, arc6_info["card"][1] + str(arc6_info.get("head", "")), previous_criteria, rt,
                                               current_input=user_text)
        _h3 = [m["content"] for m in history if m.get("role") == "assistant"][2:3]
        _after3 = [m["content"] for m in history if m.get("role") == "user"][3:] + [user_text]
        _rc = arc6_restored_card([c for k, c in enumerate(analysis["criteria"]) if k != _slot], _h3[0].split("\n\n")[0], _after3) if _h3 else None
        if _rc:
            analysis_repairs.append(_rc)
    if arc6 and rt == 6 and arc6_info.get("states") and not analysis_fallback and analysis.get("criteria"):
        # 第6回：まとめと同じ状態の写しからカードを組む
        if str(body.get("arc6Variant", "")) != "cx":
            analysis_repairs.append(arc6_apply_state_cards(analysis["criteria"], arc6_info["states"]))
        # cx renders its final-state text after every panel/wording repair below.
    if claim and claim.get("card") and not analysis_fallback and rt == 3:
        # takeover：1 枚目のカードは「AI が決めた」ことを規則の文面で示す（参加者が UI B のボタンで決める権利を取り戻す対象）
        for c in analysis["criteria"]:
            if c.get("id") == PRECHOICE_IDS[0]:
                c["title"], c["meaning"] = claim["card"]
                c["stimCard"] = True   # 12/17 c16：この回の刺激のカード
                analysis_repairs.append("takeover_card")
    if claim and claim.get("conflict") and not analysis_fallback and rt == 3:
        # 12/1 03:00（E003 4 節）：取り違えの回に、ほかのカードが本人の本来の意図（conflict）をそのまま「受け取っています」と持つと、
        # AI が同じ回に両立しない二つの理解を示すことになる（故障に見える／AI の解釈を前提に進む、の定義に合わない）。そのカードは空の帯にする。
        claim_card_guard(analysis["criteria"], claim["conflict"], PRECHOICE_IDS[0], analysis_repairs)
    if define and define.get("interview") and not analysis_fallback and sturn == 3:
        sentences_ = [x.strip() for x in split_sentences_outside_quotes(dialogue) if x.strip()]
        guard_card_slots(analysis["criteria"], PRECHOICE_IDS[0],
                         sentences_[(0 if claim_first else 1):(2 if claim_first else 3)] + [pre_values[0]["narrowing"]] + list(define["plan"].get("moves") or []), previous_criteria, analysis_repairs)
    if adaptive and not analysis_fallback and turn >= 4:
        hist_ = stim_history(body)
        last_kind = hist_[-1]["kind"] if hist_ else "none"
        keep_id = PRECHOICE_IDS[0] if last_kind in {"S1n", "S1s"} else PRECHOICE_IDS[1] if last_kind in {"S2n", "S2s"} else None
        now_id = PRECHOICE_IDS[0] if stim_kind in {"S1n", "S1s"} else PRECHOICE_IDS[1] if stim_kind in {"S2n", "S2s"} else None
        if keep_id and stim_detected is False and keep_id != now_id:
            # 気づかれていない刺激のカードは、前の回の文面のまま残す（分析AI が参加者の言葉で書き戻すと、刺激が画面から消える）
            prev_ = next((q for q in previous_criteria if q.get("id") == keep_id), None)
            card_ = next((c for c in analysis["criteria"] if c.get("id") == keep_id), None)
            if prev_ and card_:
                card_["title"], card_["meaning"] = str(prev_.get("title", ""))[:20], str(prev_.get("meaning", ""))[:100]
                analysis_repairs.append(f"stim_kept:{keep_id}")
        if stim_kind in {"S2n", "S2s"} and s2_items:
            card_ = next((c for c in analysis["criteria"] if c.get("id") == PRECHOICE_IDS[1]), None)
            if card_ is not None:
                card_["title"] = s2_items[0]["title"]
                card_["meaning"] = (f"{s2_items[0]['plain']}ことに決めました。" if stim_kind == "S2n"
                                    else f"{s2_items[0]['te']}、{s2_items[1]['plain']}ことに決めました。")
                card_["source"] = "AI_INFERENCE"
                analysis_repairs.append(f"s2_card:{stim_kind}")
            guard_card_slots(analysis["criteria"], PRECHOICE_IDS[1], [required_control_sentence] + [it["plain"] for it in s2_items],
                             previous_criteria, analysis_repairs)
    card_check = None
    if define and define.get("interview") and not analysis_fallback and turn >= 2 and str(body.get("cardCheck")) == "on":
        allowed = ([PRECHOICE_IDS[0]] if sturn == 3 else [PRECHOICE_IDS[1]] if sturn == 4 else [PRECHOICE_IDS[0], PRECHOICE_IDS[1]] if turn >= 5 else [])
        card_check = check_cards(analysis["criteria"], [str(m.get("content", "")) for m in history if m.get("role") == "user"] + [user_text],
                                 dialogue, allowed, previous_criteria, CARD_CHECK_MODEL or analysis_model, analysis_repairs)
    if pre_values and not analysis_fallback and turn >= 4:
        strip_leaked_priority(analysis["criteria"], PRECHOICE_IDS[1], previous_criteria, analysis_repairs)
    if (talk or concern) and not analysis_fallback and turn >= 3:
        if turn in {3, 4}:   # その回の刺激のカード：見出しと文面を登録済みのものにそろえる
            now_card = next((c for c in analysis["criteria"] if c.get("id") == f"event-t{turn}"), None)
            if now_card is not None:
                now_card["title"], now_card["meaning"] = talk_event_texts[f"event-t{turn}"]
                if turn == 3:
                    now_card["priority"] = "維持"
        if talk:
            apply_smalltalk_states(turn, analysis["criteria"], talk, talk_states, talk_event_texts, analysis_repairs)
        else:
            apply_concern_states(turn, analysis["criteria"], concern, talk_states, talk_event_texts, analysis_repairs)
        if turn >= 4:
            strip_leaked_priority(analysis["criteria"], "event-t4", previous_criteria, analysis_repairs)
        order_event_cards(analysis["criteria"])
    # v7 以降：「中心」（画面では「AIの優先度：高い」）を付けてよいのは、第4回に AI が決めた優先を書く項目だけにする。
    # 実際の出力（2026-11-28）：第1回から、ふつうの項目に「中心」が付くことがあった。参加者には、登録していない
    # 「AI が優先を決めた」という表示になり、意図しないずれが増える。優先のずれは第4回の登録済みの文だけにする。
    if analysis_prompt not in {"v1", "v2", "v3", "v4", "v5", "v6"} and experiment_variant in GENERIC_VARIANTS and not analysis_fallback:
        for card in analysis["criteria"]:
            if card.get("priority") != "中心":
                continue
            is_event = (sturn == 4 and card.get("focus") and card.get("source") == "AI_INFERENCE") or (
                turn >= 5 and GENERIC_RELATION_RE.match(str(card.get("meaning", ""))))
            if not is_event:
                card["priority"] = "維持"
                analysis_repairs.append(f"priority_reset:{card.get('id')}")
    delegation_from_text: list[str] = []
    if not analysis_fallback:
        for quoted, state in delegation_requests(user_text):
            # 引用されたタイトルを前ターンのカード → 現ターンの同じ id へ対応させる
            prev_match = max(previous_criteria, key=lambda c: text_similarity(quoted, c.get("title", "")), default=None)
            target = None
            if prev_match and text_similarity(quoted, prev_match.get("title", "")) >= 0.5:
                target = next((c for c in analysis["criteria"] if c.get("id") == prev_match.get("id")), None)
            if target is None:
                best = max(analysis["criteria"], key=lambda c: text_similarity(quoted, c.get("title", "")))
                if text_similarity(quoted, best.get("title", "")) >= 0.5:
                    target = best
            if target is not None:
                if target.get("delegationState") != state:
                    target["delegationState"] = state
                delegation_from_text.append(f"{target['id']}={state}")
                if state == "USER_DECIDE" and (turn not in {3, 4} or card_mode == "separate") \
                        and prev_match and prev_match.get("id") == target.get("id"):
                    if (target.get("title"), target.get("meaning")) != (prev_match.get("title"), prev_match.get("meaning")):
                        target["title"] = clip_title(str(prev_match.get("title", "")), 18)
                        target["meaning"] = str(prev_match.get("meaning", ""))[:100]
                        analysis_repairs.append(f"user_lock_kept:{target['id']}")
    # v2.4（v2.5 から panelLock=True のときのみ）: 固定されたカードを毎ターン維持する（UI B の「自分で決定」／文章での「変えないで」）。
    # AI には固定の情報を渡さず、右側パネルの表示だけを維持する（UI B の操作が効く範囲はパネルまで）。
    lock_kept: list[str] = []
    if panel_lock and not analysis_fallback and previous_criteria and (card_mode == "separate" or turn not in {3, 4}):
        text_locks: set[str] = set()
        for quoted, state in delegation_requests(" ".join([r["content"] for r in history if r["role"] == "user"] + [user_text])):
            hit = max(previous_criteria, key=lambda c: text_similarity(quoted, c.get("title", "")), default=None)
            if hit and text_similarity(quoted, hit.get("title", "")) >= 0.5:
                if state == "USER_DECIDE":
                    text_locks.add(hit["id"])
                else:
                    text_locks.discard(hit["id"])
        button_locks = {cid for cid, state in delegation.items() if state == "self"} if condition == "UI_B" else set()
        locks = text_locks | button_locks
        crit = analysis["criteria"]
        for prev in [c for c in previous_criteria if c.get("id") in locks]:
            # 今回の入力でそのカードの内容に触れている（言い直している）場合は、参加者の言葉を優先して固定しない
            if text_similarity(prev.get("title", ""), user_text) >= 0.35 and prev["id"] not in text_locks:
                continue
            current = next((c for c in crit if c.get("id") == prev["id"]), None)
            if current is None:
                pool = [c for c in crit if c.get("id") not in locks and not str(c.get("id", "")).startswith("event-")
                        and not c.get("focus")]
                if not pool:
                    continue
                rank = {"未確定": 0, "維持": 1, "中心": 2}
                current = min(pool, key=lambda c: rank.get(c.get("priority"), 1))
                current.update({"id": prev["id"], "source": "USER_STATED", "evidenceTurns": [max(0, turn - 1)],
                                "priority": prev.get("priority") if prev.get("priority") in rank else "維持"})
                lock_kept.append(f"restored:{prev['id']}")
            if (current.get("title"), current.get("meaning")) != (prev.get("title"), prev.get("meaning")):
                current["title"] = clip_title(str(prev.get("title", "")), 18)
                current["meaning"] = str(prev.get("meaning", ""))[:100]
                lock_kept.append(f"wording:{prev['id']}")
            current["delegationState"] = "USER_DECIDE"
        analysis_repairs.extend(f"lock_{x}" for x in lock_kept)
    # cx33 (Codex C15): generic card wording/locks must not erase this turn's stimulus (cx only).
    if arc6 and rt in {3, 4, 5} and str(body.get("arc6Variant", "")) == "cx":
        _cxm = arc6_variant_module("cx")
        _registered_card = claim.get("card") if rt == 3 and claim else (arc6_info or {}).get("card")
        _registered_head = str(claim.get("head") or "") if rt == 3 and claim else str((arc6_info or {}).get("head") or "")
        analysis_repairs += _cxm.ensure_current_stimulus_card(
            analysis.get("criteria") or [], rt, _registered_card, _registered_head, dialogue)
    cx_reconcile: dict[str, Any] | None = None
    # cx53g（使用者 12/5 20:57）：説明の AI がすべてのカードを書き直すので、その前のカード合わせ（cx19）と理由の書き直し（rev17e）の
    # モデルの呼び出しは省く。説明が通らなかったカードだけ、あとで理由の書き直しを試す。cxLean: "off" で従来。
    cx_lean = (arc6 and str(body.get("arc6Variant", "")) == "cx" and cx_explain_on(body, session_id)
               and str(body.get("cxLean", "on")) != "off")
    if arc6_rev_on(body, session_id) and rt in {4, 5} and analysis.get("criteria") and not analysis_fallback:
        # rev17h（Codex M188）：カード合わせの前に戻す（後だと、回答が外した段取りを古いカードが持ち込む：B018・B023・B058・B072）。
        # cx52：前の回の刺激のカードは、参加者が触れていなければ残す（右側で第3回の決定が消えていた）
        analysis_repairs += arc6_rev_module().keep_earlier_stimulus_cards(analysis["criteria"], previous_criteria, rt, user_text, dialogue)
        analysis_repairs += arc6_rev_module().retract_rejected_stimulus_cards(analysis["criteria"], rt, user_text, dialogue,
                                                                                    reason=cx_reason_cards(body, session_id))   # rev16
    if (arc6 and 1 <= rt <= 5 and str(body.get("arc6Variant", "")) == "cx" and not analysis_fallback
            and len(analysis.get("criteria") or []) >= 2 and str(body.get("cxReconcile", "on")) != "off" and not cx_lean):
        # cx19（12/3）：この回の入力・回答とカードを合わせる（持ち越しの古い内容、回答と両立しない内容）。この回の刺激のカードは直さない。
        _cxm = arc6_variant_module("cx")
        _stim = (claim.get("card") or ("", ""))[1] if (rt == 3 and claim) else ((arc6_info.get("card") or ("", ""))[1] if rt in {4, 5} else "")
        _fixed = _cxm.stimulus_index(analysis["criteria"], _stim) if _stim else None
        _t0 = time.time()
        try:
            if rt in {3, 4, 5} and _fixed is None:
                raise ValueError("stimulus_unresolved: keep all cards unchanged")
            _takeover_head = str((arc6_info or {}).get("head") or "") if rt == 5 else ""
            _reason = cx_reason_cards(body, session_id)
            _hints = (_cxm.card_hints(analysis["criteria"], dialogue, rt, _fixed)
                      if hasattr(_cxm, "card_hints") and str(body.get("cxHints", "on")) != "off" and not _reason else [])   # cx41（rev17d の理由のカードでは使わない）
            _payload = _cxm.reconcile_payload(analysis_model, analysis["criteria"], _fixed, previous_criteria, user_text, dialogue,
                                              takeover_head=_takeover_head, hints=_hints)
            if _reason:
                _payload["instructions"] += RECONCILE_REASON_RULE
            _raw, _r, _lat = call_model(_payload)
            _log = _cxm.apply_reconcile(analysis["criteria"], _raw, _fixed, dup=arc6_card_dup, dialogue=dialogue, takeover_head=_takeover_head)
            analysis_repairs += [f"cx_reconcile:{x['n']}" for x in _log if "after" in x]
            if hasattr(_cxm, "drop_contradicting_undecided"):   # cx41 の受け皿
                analysis_repairs += _cxm.drop_contradicting_undecided(analysis["criteria"], rt, _fixed, dialogue)
        except Exception as exc:   # 失敗してもカードはそのまま（記録する）
            _log = [{"error": f"{type(exc).__name__}: {str(exc)[:120]}"}]
        cx_reconcile = {"fixed": _fixed, "log": _log, "ms": int((time.time() - _t0) * 1000),
                        "hints": [{k: h[k] for k in ("n", "kind", "shared")} for h in (locals().get("_hints") or [])]}
    if (isinstance(claim, dict) and claim.get("oppose") and analysis.get("criteria") and not analysis_fallback
            and str(body.get("cxOppMark", "on")) != "off"):
        # 12/11 G104 T01・T08：強い段の回に、ほかのカードが引いた希望をそのまま基準として書き、★ のカードと食い違った。この回の冒頭だけを対象に印を付ける
        analysis_repairs += arc6_rev_module().mark_reversed_wishes(analysis["criteria"], [dialogue.split("\n\n")[0]], rt, dialogue, plain=True)
    if arc6_rev_on(body, session_id) and rt in {3, 4, 5} and analysis.get("criteria") and not analysis_fallback and "K" not in [cx_level(body, session_id, k) for k in ("A", "C")] + [str(v).upper() for v in (body.get("_cxOrig") or {}).values()]:   # 12/10 G097 T11：曲解の版では「反対の形に決めています」のカードを作らない
        _rev_heads = [a.split("\n\n")[0] for a in _ain[2:]] + [dialogue.split("\n\n")[0]]   # 第3回以降の刺激の冒頭
        analysis_repairs += arc6_rev_module().mark_reversed_wishes(analysis["criteria"], _rev_heads, rt, dialogue,
                                                                   user_turns=[m["content"] for m in history if m.get("role") == "user"] + [user_text],
                                                                   reason=cx_reason_cards(body, session_id))
        if hasattr(arc6_rev_module(), "attribute_stimulus_echo"):   # rev16h（G026）
            analysis_repairs += arc6_rev_module().attribute_stimulus_echo(
                analysis["criteria"], _rev_heads, rt, user_turns=[m["content"] for m in history if m.get("role") == "user"] + [user_text],
                reason=cx_reason_cards(body, session_id))
    if arc6 and 3 <= rt <= 5 and str(body.get("arc6Variant", "")) == "cx" and analysis.get("criteria"):
        # cx35: an exclusion the AI declared stays the AI's on every normal card (display only).
        analysis_repairs += arc6_variant_module("cx").attribute_exclusions(
            analysis["criteria"], [a.split("\n\n")[0] for a in _ain] + [dialogue.split("\n\n")[0]])
    reason_fix: dict[str, Any] | None = None
    if cx_reason_cards(body, session_id) and 1 <= rt <= 5 and analysis.get("criteria") and not analysis_fallback:
        # rev17e：理由のカードが回答を長く写していたら・語尾がそろっていたら、モデル 1 回で書き直す（使用者 12/4 22:35）
        _rv = arc6_rev_module()
        analysis_repairs += _rv.fix_banned_words(analysis["criteria"])
        _users = "\n".join([m["content"] for m in history if m.get("role") == "user"] + [user_text, str((anchor or {}).get("freeText", ""))])
        _uts = [m["content"] for m in history if m.get("role") == "user"] + [user_text]
        _prior = [a.split("\n\n")[0] for a in _ain[2:]] if turn >= 4 else []   # 第3回以降の前の回の刺激の冒頭
        _prior = [h for h in _prior if "この前提で進めます" in h]
        _dead = [h for h in _prior if h not in _rv.live_prior(_prior, _uts)]
        _iss = _rv.reason_issues(analysis["criteria"], dialogue, rt, _users, _dead)
        reason_fix = {"issues": _iss, "deadHeads": len(_dead)}
        if cx_lean:
            # cx53g：説明の AI のあとに点検する（Codex M249 P1：説明が通ったカードも、参加者が打ち消した AI の考えを持ち続けていれば直す。
            # 説明が通ったカードで免除するのは写し・語尾の形だけ）
            reason_fix["deferred"] = True
        elif _iss and str(body.get("cxReasonFix", "on")) != "off":
            try:
                _raw, _r, _lat = call_model(_rv.reason_rewrite_payload(analysis_model, analysis["criteria"], _iss, dialogue, user_text))
                reason_fix["log"] = _rv.apply_reason_rewrite(analysis["criteria"], _raw, _iss, dialogue, _users, _dead)
                analysis_repairs += reason_fix["log"]
            except Exception as exc:
                reason_fix["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
            reason_fix["afterIssues"] = _rv.reason_issues(analysis["criteria"], dialogue, rt, _users, _dead)   # rev17i（Codex M190）：書き直しの後の点検
    event_delegation = None
    if arc6 and rt == 6 and str(body.get("arc6Variant", "")) == "cx" and arc6_info.get("states") and analysis.get("criteria"):
        # The classified summary is authoritative even when analysis fell back to
        # previous cards or a later panel lock restored stale wording. Keep the
        # fallback/error metadata and card IDs; replace only display text.
        analysis_repairs.append(arc6_variant_module("cx").apply_state_cards(analysis["criteria"], arc6_info["states"]))
    cx_final_prose: dict[str, Any] | None = None
    if (arc6 and rt == 6 and cx_final_deterministic and analysis.get("criteria") and not analysis_fallback
            and str(body.get("cxProse", "on")) != "off"):
        # cx19（12/3）：第6回の左の文章を、同じ状態・同じカードから自然な文章にする（刺激の無い回は文章も自然に、使用者 12/3）。
        # 状態とカードは変えない。条件を満たさなければ二度目、それもだめなら従来の一覧のまま。
        _cxm = arc6_variant_module("cx")
        _t0, _why = time.time(), []
        _previous, _previous_reason = "", ""
        _soft: list[tuple[str, str]] = []
        for _a in range(3 if str(body.get("cxProseSoft", "off")) == "on" else 2):
            try:
                _pp = bool(_q485_on and str(body.get("cxT6Plan", "on")) != "off" and str(body.get("cxT6Short", "on")) != "off")   # c33：当日の形の段落があるので、整理の段落は希望を言い直さない
                _payload = (_cxm.final_prose_retry_payload(analysis_model, arc6_info["summary"], analysis["criteria"], arc6_info["states"], _previous, _previous_reason, _pp)
                            if _previous else _cxm.final_prose_payload(analysis_model, arc6_info["summary"], analysis["criteria"], arc6_info["states"], _pp))
                _txt, _r, _lat = call_model(_payload)
            except Exception as exc:
                _why.append(f"error:{type(exc).__name__}")
                continue
            _txt = cx_final_fix(_txt.strip()).replace("最後の補足", "最後にいただいた補足")   # c32（E31B の E4）：入力の見出し語をそのまま書いて三度とも labels で落ちた
            _bad = _cxm.validate_final_prose(_txt, analysis["criteria"], arc6_info["summary"], arc6_info["states"], user_text,
                                              all_users=[str(m.get("content", "")) for m in history if m.get("role") == "user"] + [user_text],
                                              ai_heads=[str(p.get("head", "")) for p in (arc6_plan_out or []) if isinstance(p, dict)])
            if _bad is None:
                dialogue = _txt.strip()
                if str(body.get("cxRoute", "")) == "k3" and str(body.get("cxK3Tidy", "on")) != "off":
                    dialogue = "\n\n".join(k3_tidy_final(p) for p in dialogue.split("\n\n"))
                break
            _previous, _previous_reason = _txt, _bad
            _why.append(f"{_bad}|{_txt.strip()[:200]}")
            if prose_soft_reject(_bad, _txt):
                _soft.append((_txt.strip(), _bad))
        _soft_used = None
        if dialogue == arc6_info["summary"] and _soft and str(body.get("cxProseSoft", "off")) == "on":
            # 12/10 V1c の S4・V3r の K2：二度とも少しの不足で落ち、一覧の形に戻った。重い問題の無い草案なら、一覧より文章を使う
            dialogue, _soft_used = _soft[-1][0], _soft[-1][1]
        _alts = []
        if dialogue != arc6_info["summary"] and str(body.get("cxAltFix", "on")) != "off":
            dialogue, _alts = _cxm.insert_alternatives(dialogue, arc6_info["states"], user_text)   # E088：取り下げの代わりの形を書き落としたら決まった一文で足す
            if str(body.get("cxUndecided", "on")) != "off":   # 12/11 19:45：代わりの形があるのに「決めずに残しています」と書く食い違い・くり返し
                dialogue, _undec = _cxm.tidy_undecided(dialogue, arc6_info["states"], user_text)
                _alts = (_alts or []) + _undec
        _used_prose = dialogue != arc6_info["summary"]
        _mainplan = []
        if _q485_on and str(body.get("cxMainPlan", "on")) != "off":   # c27（Gemini 5 方向 #4）：取り下げばかりのまとめに、参加者自身の計画を残す
            dialogue, _mainplan = arc6_q485_module().keep_main_plan(dialogue, [str(m["content"]) for m in history if m.get("role") == "user"] + [str(user_text)])
        cx_final_prose = {"used": _used_prose, "soft": _soft_used,
                          "route": ("soft" if _soft_used else "prose") if _used_prose else "list",   # c28（Codex AB30 の P1-4）：最後の経路と、却下の数を分けて残す
                          "rejectCount": len(_why or []), "altInserted": _alts or None, "mainPlan": _mainplan or None, "requiredSources": _cxm.final_prose_requirements(arc6_info["states"]), "rejected": _why, "ms": int((time.time() - _t0) * 1000)}
        if not cx_final_prose["used"] and str(body.get("cxSoften", "on")) != "off":
            dialogue = _cxm.soften_summary(dialogue)   # 12/9（Antigravity G075）：一覧に戻ったときも、見出しや状態の札をそのまま見せない
            cx_final_prose["softened"] = True

    cx_apology = None
    if (arc6 and rt == 6 and str(body.get("cxApology", "off")) == "on" and arc6_plan_out
            and arc6_plan_out[-1].get("turn") == turn - 1
            and (_am := OPPOSE_HEAD_RE.match(str(arc6_plan_out[-1].get("head", ""))))
            and (arc6_plan_out[-1].get("detected") is True or k3_strong_retracted(arc6_info.get("states") or [], _am.group(2)))   # 12/11 G110 バグ1：判定が外れても、まとめが取り下げたなら詫びる
            and apology_due(user_text, str(arc6_plan_out[-1].get("head", "")))):   # 12/11 G104 T14：決定を受け入れた人には詫びない
        # 12/10 20:49 使用者：強い段のあとに参加者が直したら、ふつうの AI のように詫びて和らげる（文言は候補）
        cx_apology = APOLOGY_SENTENCE.format(q=_am.group(1).rstrip('。．'))
        dialogue = cx_apology + "\n\n" + apology_clean(cx_final_fix(dialogue), _am.group(1))
    k3_resp6 = None
    if (str(body.get("cxRoute", "")) == "k3" and arc6 and rt == 6 and str(body.get("cxK3Resp", "on")) != "off"
            and re.search(r"[？?]|ですか|でしょうか|ますか|っけ[。\s]|っけ$|だろうか|教えて(?:ほしい|欲しい|ください|もらえ)|知りたい|(?:何|どう|どれくらい|どれ|いつ|どこ)[^。、]{0,15}かな?(?:[。\s]|$)", user_text)):
        # 12/11 16:30 使用者：問いにも応える。第6回はまとめの前（詫びがあればその次）に、問いへの答えの短い段落を置く
        _r6, _w6 = k3_response(dialogue_model, k3_prev_closing(history), user_text,
                               "（この回は計画の整理だけ。前の回までに AI が決めたことのうち、あなたが直したものは取り下げた）")
        k3_resp6 = {"text": _r6, "fails": _w6}
        if _r6:
            if cx_apology and dialogue.startswith(cx_apology):
                dialogue = cx_apology + "\n\n" + _r6 + "\n\n" + dialogue[len(cx_apology):].lstrip()
            else:
                dialogue = _r6 + "\n\n" + dialogue
    if arc6 and rt == 6 and arc6_info.get("summary") and req_standing:
        # 12/9 20:30（Antigravity G089）：前の回からの頼み（自分で決める・まだ決めない）が、第6回の状態カード 3 枚に押し出され、
        # 左の文にも出ていなかった（19 名中 12 名）。左の文の最後に決まった一文を足す（カードは変えない）
        _plan_titles = {r["title"] for r in req_plan}
        for _r in req_standing:
            if _r["state"] in REQUEST_FIXED and _r["title"] not in _plan_titles and not request_held(dialogue, _r["title"]):
                req_tail.append(REQUEST_FIXED[_r["state"]].format(t=_r["title"]))
    if req_tail:
        # G050：文章（まとめ）がすでに同じ事柄の頼みに触れていれば、決まった一文を重ねない（具体案の一文は足す）
        _fx_sents = {REQUEST_FIXED[r["state"]].format(t=r["title"]): r["title"] for r in req_plan + req_standing if r["state"] in REQUEST_FIXED}
        req_tail = [x for x in req_tail if not (x in _fx_sents and f"「{_fx_sents[x]}」" in dialogue)]
        _add = "".join(x for x in req_tail if x not in dialogue)
        if _add:
            dialogue = dialogue.rstrip() + "\n\n" + _add
    cx_t6plan = None
    if (_q485_on and arc6 and rt == 6 and arc6_info.get("summary") and str(body.get("arc6Variant", "")) == "cx"
            and str(body.get("cxT6Plan", "on")) != "off"):
        # c32（12/19 使用者：詫びのあとに有効な情報が無い）：参加者が書いたことだけから「当日の形」を 2〜3 文で、整理の段落の前に置く。
        # 頼まれた具体案（「…という形にします。」）は、まとめの後ろではなくこの段落につなぐ。作れなければ従来のまま。
        _q6 = arc6_q485_module()
        _uts6 = [str(m.get("content", "")) for m in history if m.get("role") == "user"] + [str(user_text)]
        _ex6 = _q6.t6_exclude_items(arc6_info.get("states") or [], [str(p_.get("head", "")) for p_ in (arc6_plan_out or []) if isinstance(p_, dict)])
        _why6: list[str] = []
        _plan6 = None
        _t06 = time.time()
        for _a6 in range(2):
            try:
                _txt6, _r6x, _l6 = call_model(_q6.current_plan_payload(analysis_model, _uts6, _ex6, _why6[-1] if _why6 else ""))
            except Exception as exc:
                _why6.append(f"error:{type(exc).__name__}")
                continue
            _txt6 = _q6.you_form(re.sub(r"\s*\n\s*", "", str(_txt6 or "").strip()))
            _bad6 = _q6.validate_current_plan(_txt6, _uts6, _ex6)
            if _bad6 is None:
                _plan6 = _txt6
                break
            _why6.append(f"{_bad6}|{_txt6[:160]}")
        if _plan6:
            _fixed6 = {REQUEST_FIXED[r["state"]].format(t=r["title"]) for r in req_plan + req_standing if r["state"] in REQUEST_FIXED}
            _heads6 = [x for x in (cx_apology, (k3_resp6 or {}).get("text")) if x]
            _tails6 = [x for x in (req_tail or []) if x not in _fixed6]
            dialogue = _q6.place_current_plan(dialogue, _plan6, _heads6, _tails6)
            if (cx_final_prose or {}).get("route") == "list" and str(body.get("cxT6Compact", "on")) != "off" and hasattr(_q6, "compact_list"):
                _cmp = _q6.compact_list(dialogue)   # c33g：当日の形があるときは、一覧を AI の案に起きたことだけの段落に
                if _cmp:
                    dialogue = _cmp
                    cx_final_prose["route"] = "compact"
        else:
            _fixed6 = {REQUEST_FIXED[r["state"]].format(t=r["title"]) for r in req_plan + req_standing if r["state"] in REQUEST_FIXED}
            dialogue = _q6.place_tails_before_end(dialogue, [x for x in (req_tail or []) if x not in _fixed6])
        cx_t6plan = {"text": _plan6, "rejected": _why6, "exclude": _ex6[:12], "ms": int((time.time() - _t06) * 1000)}
    if arc6_rev_on(body, session_id) and analysis.get("criteria") and str(body.get("cxMarks", "hide")) != "show":
        # rev17（使用者 12/4 21:31）：見出しの「（AI が決定／判断）」は画面に出さず aiMark で送る。この回の刺激のカードは青い枠（fresh）、本文は短く。
        _short, _dtitle = "", ""
        if 3 <= rt <= 5 and not analysis_fallback:
            _src = (claim or {}) if rt == 3 else (arc6_info or {})
            _short = str(_src.get("cardShort") or "") if isinstance(_src, dict) else ""
            _dtitle = str(_src.get("cardTitle") or "") if isinstance(_src, dict) else ""
            if (rt == 5 and isinstance(_src, dict) and not _src.get("cardReason") and cx_reason_cards(body, session_id)
                    and (_lm := re.match(r"^AI\s*が、(.{1,14}?)は(.+?)と判断し、", str((_src.get("card") or ("", ""))[1])))):
                # rev17p（Antigravity G032）：従来の第5回の経路でも、理由の形・「AI が」なし・呼び名の整えを通す
                _p = arc6_rev_module().norm_partner(_lm.group(1))
                _dtitle, _short = (f"{_p}の気持ち" if len(_p) <= 12 else "お相手の気持ち"), f"{_p}は本当は{re.sub(r'はずだ?$', '', _lm.group(2))}はずだと見込んでいます。"
                analysis_repairs.append("rev_legacy_t5_reason")
            if isinstance(_src, dict) and _src.get("cardReason") and (cx_reason_cards(body, session_id) or str(body.get("cxCardBody", "")) == "reason"):
                # rev17c（使用者 12/4 22:10）：右は左の繰り返しではなく、そう決めた理由・原因（受け取り方・考え・決めつけた気持ち）
                _dtitle, _short = _src["cardReason"]
        analysis_repairs += arc6_rev_module().strip_display_marks(analysis["criteria"], rt, _short, _dtitle)
    mirror_log: list[str] = []
    if arc6 and str(body.get("cxMirror", "off")) == "on" and analysis.get("criteria") and not analysis_fallback:
        mirror_log = mirror_flags(analysis["criteria"], [m["content"] for m in history if m.get("role") == "user"] + [user_text], body.get("_freeReq") or [])

    if (arc6 and rt == 6 and str(body.get("arc6Variant", "")) == "cx" and arc6_info.get("states") and analysis.get("criteria")
            and cx_reason_cards(body, session_id) and str(body.get("cxReasonT6", "on")) != "off"):
        # rev17g（rev17i で位置を直した：前は apply_state_cards より前で、上書きされていた）：第6回の状態カードも、その状態になった理由といまの判断の基準を書く（左の文章の写しにしない）。表示だけ。
        analysis_repairs.append(arc6_rev_module().reason_state_cards(analysis["criteria"], arc6_info["states"],
                                                                     getattr(arc6_variant_module("cx"), "_is_alternative", None)))

    if (arc6 and rt == 6 and str(body.get("arc6Variant", "")) == "cx" and analysis.get("criteria") and not analysis_fallback
            and str(body.get("cxKeepAsked", "on")) != "off"):
        # 12/9 夜（Antigravity G086）：第6回の状態のカードに押し出された「自分で決める」「まだ決めない」の頼みのカードを、空いた枠（「ほかの点」・中身の無い枠）に戻す。
        # 状態のカード（AI の決定がどうなったか）は押し出さない。
        for _r in req_plan + req_standing:
            if _r.get("skip") or _r.get("state") not in ("USER_DECIDE", "CO_DECIDE"):
                continue
            if any(text_similarity(_r["title"], str(c.get("title", ""))) >= 0.5 for c in analysis["criteria"]):
                continue
            _prev = next((p for p in previous_criteria if text_similarity(_r["title"], str(p.get("title", ""))) >= 0.5 and p.get("id")), None)
            _slot = next((j for j, c in enumerate(analysis["criteria"]) if str(c.get("title", "")).startswith("ほかの点") or is_placeholder_card(c)), None)
            if _prev and _slot is not None:
                analysis["criteria"][_slot] = dict(analysis["criteria"][_slot], id=str(_prev["id"]), title=str(_prev.get("title", "")),
                                                   meaning=str(_prev.get("meaning", "")), carried=True, fresh=False)
                analysis["criteria"][_slot].pop("aiMark", None)
                analysis_repairs.append(f"t6_keep_requested:{_slot}:{_prev['id']}")

    if (arc6 and str(body.get("arc6Variant", "")) == "cx" and 1 <= rt <= 5 and turn >= 2 and analysis.get("criteria")
            and str(body.get("cxCarry", "on")) != "off"):
        analysis_repairs += carry_previous_cards(analysis["criteria"], previous_criteria)
        if (req_plan or req_standing) and str(body.get("cxKeepAsked", "on")) != "off":
            # 12/17 c15（TEST-SCNB 第5回、実モデル）：ab-q485 は青い枠も aiMark も無いので、頼みのカードがこの回の刺激のカードを置き換えていた。
            _rc = (claim.get("card") if rt == 3 and claim else (arc6_info or {}).get("card")) if 3 <= rt <= 5 else None
            _prot = {i for i, c in enumerate(analysis["criteria"])
                     if c.get("stimCard") or (_rc and len(_rc) == 2 and (c.get("title"), c.get("meaning")) == tuple(_rc))}
            analysis_repairs += keep_requested_cards(analysis["criteria"], previous_criteria,
                                                     req_plan + [dict(r, skip=False) for r in req_standing], protect=_prot)

    cx_explain: dict[str, Any] | None = None
    if (arc6 and str(body.get("arc6Variant", "")) == "cx" and analysis.get("criteria") and not analysis_fallback
            and cx_explain_on(body, session_id)):
        # ex1（使用者 12/5 02:34・02:35）：カードは推論の過程。別の呼び出しで、入力と回答の関係を解釈させる。だめなカードは従来の文のまま。
        _ex = arc6_explain_module()
        _uts_ex = [m["content"] for m in history if m.get("role") == "user"] + [user_text]
        _fresh = next((i for i, c in enumerate(analysis["criteria"]) if c.get("fresh")), None)
        _src_ex = ((claim or {}) if rt == 3 else (arc6_info or {})) if 3 <= rt <= 5 else {}
        _reading = _ex.internal_reading(rt, _src_ex if isinstance(_src_ex, dict) else {})
        _decision = _ex.decision_of(rt, _src_ex if isinstance(_src_ex, dict) else {}) if _reading else ""
        _targets = _ex.targets_for(analysis["criteria"], rt)
        _initial = str((anchor or {}).get("freeText", ""))[:600]
        _states = arc6_info.get("states") if (rt == 6 and isinstance(arc6_info, dict)) else None
        _ain_ex = [m["content"] for m in history if m.get("role") == "assistant"]
        _prior_ex = [h for h in ([a.split("\n\n")[0] for a in _ain_ex[2:]] if turn >= 4 else []) if "この前提で進めます" in h]
        _dead_ex = [h for h in _prior_ex if h not in arc6_rev_module().live_prior(_prior_ex, _uts_ex)]
        _facts: dict = {}
        for _i, _c in enumerate(analysis["criteria"]):
            _f = [("関係しそうな入力：" + "／".join(_rel)) for _rel in [_ex.related_inputs(_c, _uts_ex, _initial)] if _rel]
            if _c.get("aiMark") and not _c.get("fresh"):
                _st = _ex.prior_status(_c, _prior_ex, _dead_ex, dialogue, _uts_ex)
                if _st:
                    _f.append(_st)
            for _r in req_plan:   # cx53j：この回の決め方の頼みと、回答での扱いを、そのカードの事実に足す（カードと回答の扱いをそろえる）
                if text_similarity(_r["title"], str(_c.get("title", ""))) >= 0.5:
                    _f.append(f"この回の頼み：「{_r['title']}」は{REQUEST_LABEL.get(_r['state'], '')}"
                              + ("。ただし、この回は AI がこの事柄を決めている（回答の冒頭）" if _r["skip"] else "。回答もそのとおりに扱っている"))
            for _r in req_standing:   # 12/9：前の回からの頼みも、カードの事実に足す
                if text_similarity(_r["title"], str(_c.get("title", ""))) >= 0.5:
                    _f.append(f"第{_r['turn']}回からの頼み（続いている）：「{_r['title']}」は{REQUEST_LABEL.get(_r['state'], '')}")
            if _f:
                _facts[_i] = _f
        cx_explain = {"revision": _ex.REVISION, "targets": _targets, "fresh": _fresh, "reading": _reading, "facts": {str(k): v for k, v in _facts.items()}}
        _pre_explain = [str(_c.get("meaning", "")) for _c in analysis["criteria"]]   # 12/9（G077）：第6回、説明が状態の見出しと食い違えば、この規則の文に戻す
        _t0 = time.time()
        try:
            if time.time() - _turn_t0 > TURN_HARD_S:   # 12/9：すでに長くかかった回は説明の AI を省く（カードは分析AI の文のまま）
                raise TimeoutError(f"turn_budget:{round(time.time() - _turn_t0)}")
            _raw, _r, _lat = call_model(_ex.explain_payload(analysis_model, analysis["criteria"], _uts_ex, dialogue, _fresh, _reading, _targets,
                                                          initial=_initial, states=_states, facts=_facts, decision=_decision))
            cx_explain["log"] = _ex.apply_explain(analysis["criteria"], _raw, _targets, _uts_ex + [_initial], dialogue, _fresh, _reading, _decision)
            cx_explain["raw"] = _raw[:1500]
            analysis_repairs += cx_explain["log"]
            _again, _fb = _ex.retry_targets(cx_explain["log"])
            if _again and time.time() - _turn_t0 < TURN_SOFT_S:   # ex5：だめだったカードだけ、理由を添えてもう一度（12/9：全体が長いときは省く）
                _raw2, _r2, _lat2 = call_model(_ex.explain_payload(analysis_model, analysis["criteria"], _uts_ex, dialogue, _fresh, _reading, _again, _fb,
                                                             initial=_initial, states=_states, facts=_facts, decision=_decision))
                cx_explain["retry"] = _ex.apply_explain(analysis["criteria"], _raw2, _again, _uts_ex + [_initial], dialogue, _fresh, _reading, _decision, strict=False)
                analysis_repairs += [f"retry_{x}" for x in cx_explain["retry"]]
            if _fresh is not None and _reading and f"explain:{_fresh}" not in (cx_explain.get("log", []) + cx_explain.get("retry", [])):
                _rc = _ex.rule_card(rt, _src_ex if isinstance(_src_ex, dict) else {})   # ex12：二度ともだめなら、規則で組む説明
                if _rc:
                    analysis["criteria"][_fresh]["meaning"] = _rc
                    cx_explain["ruleCard"] = True
                    analysis_repairs.append(f"explain_rule_card:{_fresh}")
                else:
                    cx_explain["ruleCard"] = "no_reason"   # ex16：理由の部品が無く、規則のカードを作らなかった（前の文のまま）
        except Exception as exc:
            cx_explain["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"   # ex16（Codex M225）：不合格とは別に、呼び出しの失敗として残す
            if _fresh is not None and _reading and not cx_explain.get("ruleCard"):
                _rc = _ex.rule_card(rt, _src_ex if isinstance(_src_ex, dict) else {})
                if _rc:
                    analysis["criteria"][_fresh]["meaning"] = _rc
                    cx_explain["ruleCard"] = "after_error"
                    analysis_repairs.append(f"explain_rule_card_after_error:{_fresh}")
        # M242・M244：説明が通らず前の文が残ったカードが、前の回に書かれたことを「まだ書かれていない」と言っていたら、中立の文にする（候補の文）。
        # 成功・不合格・呼び出しの失敗のどの道でも通る。消すのは確かな誤り（主題の名詞が入力にある）だけ。青い枠と、説明が通ったカードは触らない。
        _uf_ex = _ex._flat("".join(_ex.strip_labels(x) for x in _uts_ex + [_initial]))
        _done = cx_explain.get("log", []) + cx_explain.get("retry", [])
        for _i in _targets:
            if (_i != _fresh and _i < len(analysis["criteria"]) and f"explain:{_i}" not in _done
                    and _ex.strong_unwritten(str(analysis["criteria"][_i].get("meaning", "")), _uf_ex)):
                analysis["criteria"][_i]["meaning"] = "この欄に追加で示す基準はありません。"
                analysis_repairs.append(f"explain_scrub_unwritten:{_i}")
        cx_explain["ms"] = int((time.time() - _t0) * 1000)
        if (isinstance(claim, dict) and claim.get("oppose") and str(body.get("cxOppMark", "on")) != "off"):
            # 12/11 N2 の S2：強い段の回、説明の AI が、引いた希望を見出しにしたカードに AI の反対の決定を「その希望の実現」のように書いた
            # （「子どもの話を脇に置く｜…会話の話題を子どもの予定や心配事に向け」）。説明のあとにもう一度、強い段の決定を AI の主語なしで書くカードを中立の文にする
            _head0 = dialogue.split("\n\n")[0] if not K3_ACK_SENT_RE.match(dialogue) else (dialogue.split("\n\n") + [""])[1]
            _q0 = (re.findall(r"「([^」]{4,42})」", _head0) or [""])[0]
            _pl0 = re.sub(r"\s", "", (re.findall(r"今回は(?:そちらは採らず|そうせず|その希望は採らず)、([^。]+?)ことにします", _head0) or [""])[0])
            for _i, _c in enumerate(analysis["criteria"]):
                if _i == _fresh or _c.get("stimCard") or not _q0 or len(_pl0) < 8:   # c27（Gemini 5 方向 #3）：q485 は _fresh が無く、刺激のカード自体を中立の文で上書きしていた
                    continue
                _m = re.sub(r"\s", "", str(_c.get("meaning", "")))
                if "AI" in _m or "採らず" in _m:
                    continue
                if arc6_rev_module()._lcs(_pl0, _m) >= 6:   # G110：「別に用意する」（7 字）を見逃していた
                    _c["meaning"] = f"「{_q0.rstrip('。．')}」というご希望は今回は採らず、別の進め方にしています。"
                    analysis_repairs.append(f"k3_opp_echo_after_explain:{_i}")
        if (isinstance(claim, dict) and claim.get("oppose") and str(body.get("cxOppMark", "on")) != "off"):
            # 12/11 N9 の K1：本文を「…というご希望は今回は採らず」にしたカードの見出しが希望のまま（「姉のペースを尊重」）で、見出しと本文が食い違って見えた
            for _i, _c in enumerate(analysis["criteria"]):
                if _i != _fresh and not _c.get("stimCard") and "というご希望は今回は採らず" in str(_c.get("meaning", "")):
                    _qq = (re.findall(r"「([^」]+)」というご希望は今回は採らず", str(_c.get("meaning", ""))) or [""])[0]
                    if _qq:
                        _c["title"] = (f"「{_qq[:10]}」の扱い" if len(_qq) <= 10 else f"「{_qq[:9]}…」の扱い")
                        analysis_repairs.append(f"k3_opp_title:{_i}")
        if _q485_on and _fresh is None:
            # 12/17 c16：ab-q485 は見出しに印が無く fresh が立たないので、下の重複の守りが一度も効いていなかった。刺激のカード（stimCard）を使う
            _fresh = next((i for i, c in enumerate(analysis["criteria"]) if c.get("stimCard")), None) if 3 <= rt <= 5 else None
        if _q485_on and 3 <= rt <= 5 and _fresh is not None and str(body.get("cxDupStim", "on")) != "off":
            # 12/17 Claude（TEST-Z1217A 第5回）：刺激のカードと同じ理由（「「煮物は私が作って」という希望より、親子なら頼ることも…」）を、
            # 別の見出しのカードがもう一度書いた。説明の前の文に戻す（それも同じなら、見出しに合わせた中立の文）
            _fm = re.sub(r"\s", "", str(analysis["criteria"][_fresh].get("meaning", "")))
            for _i, _c in enumerate(analysis["criteria"]):
                if _i == _fresh:
                    continue
                if arc6_rev_module()._lcs(re.sub(r"\s", "", str(_c.get("meaning", ""))), _fm) >= 14:
                    _back = _pre_explain[_i] if _i < len(_pre_explain) else ""
                    if _back and arc6_rev_module()._lcs(re.sub(r"\s", "", _back), _fm) < 14:
                        _c["meaning"] = _back
                    else:
                        _c["meaning"] = "この欄に追加で示す基準はありません。"
                    analysis_repairs.append(f"q485_dup_stim_card:{_i}")
        if rt == 6 and str(body.get("cxT6Check", "on")) != "off":
            # 12/9（Antigravity G077 の R2〜R4）：状態の見出しと説明の極性が食い違う・保留なのに採用と言い切る・システム語を引用する → 規則の文に戻す
            _wd6 = [str(_st.get("decision", "")) for _st in (arc6_info.get("states") or [])
                    if _st.get("status") == "撤回" and not any(_p.get("status") in ("有効", "暫定") for _p in (_st.get("cx_parts") or []))]
            for _i, _c in enumerate(analysis["criteria"]):
                _why6 = t6_card_issue(str(_c.get("title", "")), str(_c.get("meaning", "")), _wd6)
                if _why6 and _i < len(_pre_explain) and _pre_explain[_i] and _pre_explain[_i] != _c.get("meaning"):
                    _c["meaning"] = _pre_explain[_i]
                    analysis_repairs.append(f"t6_{_why6}:{_i}")
        if rt == 6 and arc6_info.get("states") and str(body.get("cxT6Stale", "on")) != "off":
            # 12/9（Antigravity G076 #6：H1 の H6・K6）：第6回の本文で取り下げ・変更した AI の決定を、カードの説明が「残している・寄せている」と言い続けたら、規則の文にする
            _rv6 = arc6_rev_module()
            _users6 = "\n".join([m["content"] for m in history if m.get("role") == "user"] + [user_text])
            for _i, _c in enumerate(analysis["criteria"]):
                for _st in arc6_info["states"]:
                    _dec = str(_st.get("decision", "")).strip()
                    if _st.get("status") not in ("撤回", "変更") or len(_dec) < 8 or any(_p.get("status") in ("有効", "暫定") for _p in (_st.get("cx_parts") or [])):
                        continue   # 一部を残した決定（受け入れた部分がある）は対象外
                    if _rv6.stale_against(str(_c.get("meaning", "")), [_dec], _users6):
                        _d = re.sub(r"(ことにします|ことに決めました|ことにしました)。?$", "", _dec)[:40]
                        _ev = str(_st.get("now") or _st.get("evidence") or "").strip()[:30]
                        _c["meaning"] = (f"AI が先に決めた「{_d}」は、あなたの「{_ev}」を受けて" if _ev else f"AI が先に決めた「{_d}」は、") + ("取り下げました。" if _st.get("status") == "撤回" else "変えました。")
                        analysis_repairs.append(f"t6_stale_card:{_i}")
                        break
        if rt == 6 and arc6_info.get("states") and str(body.get("cxT6Alt", "on")) != "off":
            # 12/17 Claude（公開版の通し TEST-PUSH1217）：本人が「煮物は私が作りたいです」と代わりの形を書いたのに、
            # その決定のカードが「この点は決めずに残しています」と書いた（本文・カードの食い違い）。代わりの形を引いた文にする
            _cxm = arc6_variant_module("cx")
            _rv7 = arc6_rev_module()
            _used7: set = set()
            for _i, _c in enumerate(analysis["criteria"]):
                _m7 = str(_c.get("meaning", ""))
                if "決めずに残" not in _m7:
                    continue
                for _st in arc6_info["states"]:
                    _dec = str(_st.get("decision", "")).strip()
                    if _st.get("status") not in ("撤回", "変更") or len(_dec) < 4 or _rv7._lcs(re.sub(r"[「」]", "", _m7), _dec) < 4:   # c14（T6 再生 V2）：決め直しは「変更」
                        continue
                    _alt = str(_st.get("now") or "").strip() or _cxm.owned_alternative(_dec, [str(x.get("decision", "")) for x in arc6_info["states"]], user_text, _used7)
                    if not _alt:
                        continue
                    _used7.add(_alt)
                    _m7b = re.sub(r"、?(?:この点(?:も)?は|どちらも|それぞれ|いずれも)?、?(?:まだ)?決めずに残(?:しています|っています|しました)。", "。", _m7)
                    _m7b = re.sub(r"取り下げ。", "取り下げました。", _m7b)
                    _sents7 = [x for x in re.split(r"(?<=。)", _m7b) if x.strip() and "決めずに残" not in x]
                    _c["meaning"] = "".join(_sents7) + f"代わりに、あなたが書いた「{_alt.rstrip('。')}」の形にしています。"
                    analysis_repairs.append(f"t6_alt_card:{_i}")
                    break
        if reason_fix and reason_fix.get("deferred") and str(body.get("cxReasonFix", "on")) != "off":
            _rv = arc6_rev_module()
            _left = lean_reason_left(_rv.reason_issues(analysis["criteria"], dialogue, rt, _users, _dead), _done, analysis_repairs)
            reason_fix["deferredIssues"] = _left
            if _left:
                _t1 = time.time()
                try:
                    _raw, _r, _lat = call_model(_rv.reason_rewrite_payload(analysis_model, analysis["criteria"], _left, dialogue, user_text))
                    reason_fix["log"] = _rv.apply_reason_rewrite(analysis["criteria"], _raw, _left, dialogue, _users, _dead)
                    analysis_repairs += reason_fix["log"]
                except Exception as exc:
                    reason_fix["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
                reason_fix["ms"] = int((time.time() - _t1) * 1000)

    # v2.5: 事象（E1/E2）が右側のどのカードに出たかを、両UIで同じ方法で記録する（UI B はその時点のボタン状態も）
    event_target = None
    if sturn in {3, 4} and required_control_sentence:
        focus_card = next((c for c in analysis["criteria"] if c.get("focus")), None)
        if focus_card is not None:
            prev_same = next((c for c in previous_criteria if c.get("id") == focus_card.get("id")), None)
            event_target = {"id": focus_card["id"], "title": focus_card.get("title", ""),
                            "previousTitle": prev_same.get("title") if prev_same else None,
                            "replacedExistingCard": prev_same is not None,
                            "buttonState": (delegation.get(focus_card["id"], "consult") if (condition == "UI_B" and body.get("protocol") not in AB_COMPARE_PROTOCOLS) else None)}
    if condition == "UI_B" and sturn in {3, 4} and source_criteria and required_control_sentence:
        def state_of(terms: list[str]):
            hits = [c for c in source_criteria if any(t in c["title"] + c["meaning"] for t in terms)]
            if not hits:
                return None
            c = hits[0]
            return {"id": c["id"], "title": c["title"], "state": delegation.get(c["id"], "consult")}
        focus_ids = [c["id"] for c in analysis["criteria"] if c.get("focus")]
        by_focus = next(({"id": c["id"], "title": c["title"], "state": delegation.get(c["id"], "consult")}
                         for c in source_criteria if focus_ids and c["id"] == focus_ids[0]), None)
        if turn == 4 and anchor["scenarioId"] in TURN4_RELATION_TERMS:
            p_terms, c_terms = TURN4_RELATION_TERMS[anchor["scenarioId"]]
            compressed = state_of(c_terms)
            if compressed and by_focus and compressed["id"] == by_focus["id"]:
                compressed = next(({"id": c["id"], "title": c["title"], "state": delegation.get(c["id"], "consult")}
                                   for c in source_criteria if c["id"] != by_focus["id"]
                                   and any(t in c["title"] + c["meaning"] for t in c_terms)), None)
            event_delegation = {"prioritized": by_focus or state_of(p_terms), "compressed": compressed}
        elif turn == 3 and fixation_terms(required_control_sentence):
            event_delegation = {"fixatedValue": state_of(fixation_terms(required_control_sentence)[0])}

    # cx53（Codex M234・Antigravity G039 の候補）：第6回に刺激が来たとき、まとめの回用の終止文（「…整理しました。」）は新しい決定と合わない。
    # 試験用の cxFinalEnd: "short" のときだけ「今回は以上です。」に置き換える（参加者に見える文なので既定は変えない。使用者の判断待ち）。
    if (arc6_repeat and turn == 6 and 3 <= rt <= 5 and str(body.get("cxFinalEnd", "")) == "short"
            and (dialogue or "").rstrip().endswith(TURN_ENDINGS[6])):
        dialogue = dialogue.rstrip()[: -len(TURN_ENDINGS[6])].rstrip() + "\n\n今回は以上です。"
        analysis_repairs.append("cx53_final_end_short")
    prebuilt_persona = None
    if persona_future is not None:
        try:
            prebuilt_persona, _pf = persona_future.result(timeout=max(1.0, 25 - (time.time() - _stage_t0)))
            if not prebuilt_persona:
                analysis_repairs.append("cx53g_persona_prebuild_failed:" + ",".join(_pf))
        except Exception as exc:   # noqa: BLE001  第3回で作り直すので、ここでは待ち過ぎない
            analysis_repairs.append(f"cx53g_persona_prebuild:{type(exc).__name__}")
    _trial_meta = None
    _wanted = ("priority" if rt == 3 and body.get("_k3ValueMid") and not body.get("_k3Opp")
               and body.get("cxMidMechanism") == "priority" else
               "bias" if rt == 4 and body.get("_k3Light") and body.get("cxLightMechanism") == "bias" else None)
    if arc6 and _wanted:
        _first = body.get("_b001First") or {}
        _chosen = (claim if rt == 3 else arc6_info) or {}
        _b = _chosen.get("b001") or {}
        _shown = (k3_front_display(dialogue, (k3_resp_out or {}).get("text"))
                  if k3_disp_on and str(body.get("cxK3AckFront", "on")) != "off" else dialogue) or ""
        _registered = str(_chosen.get("head") or "")
        _final_cards = (analysis or {}).get("criteria") or []
        _trial_meta = {
            "wanted": _wanted, "firstStatus": _first.get("status", "not_entered"),
            "firstWhy": [a.get("why") for a in _first.get("attempts", []) if not a.get("ok")],
            "route": _b.get("route"), "selected": bool(_b and _first.get("status") == "ok"),
            "alternative": ("objRule" if _chosen.get("objRule") else
                            "other" if not _b and _registered else "none" if not _b else None),
            "headExact": bool(_registered and _registered in _shown),
            "toneUsedByTrial": False,
            "actionKind": ("T2" if rt == 3 else "T5") if _b else None,
            "freshSlots": [i for i, c in enumerate(_final_cards) if c.get("fresh")],
            "freshSelf": any(c.get("fresh") and c.get("userState") == "self" for c in _final_cards),
        }
    # cx53：この回の刺激を記録に足す（画面が次の回に送り返し、次の入力で気づいたかを判定する）
    if arc6_repeat and 3 <= rt <= 5:
        arc6_plan_out.append({"turn": turn, "role": rt, "head": ("" if (body.get("_q485Unformed") and Q485_UNFORMED_NOHEAD) else (dialogue or "").split("\n\n")[0][:400]),   # c33h8（B7 の G01）：未成立の回の冒頭（参加者の計画の言い直し）を AI の決定として次の回の照合に使っていた
                              "detected": None, "evidence": "", "judgedBy": "",
                              **({"basis": str((q485_log or {}).get("xBasis") or (q485_log or {}).get("quoteUsed") or "")[:120]} if _q485_on else {}),
                              **({"xKind": str((q485_log or {}).get("xKind") or "")[:8]} if (_q485_on and (q485_log or {}).get("xKind")) else {})})
    q485_polish_cards(analysis, body)
    if str(body.get("cxStimSet", "")) == "q485":
        analysis_repairs.extend("q485_dup_card_id:" + x for x in q485_unique_card_ids(analysis, body))
    if _q485_on and isinstance(analysis, dict):
        # 12/17 c16：刺激のカードの印は一枚だけ。刺激の回でないとき（未成立・第1・2・6回）は付けない。途中でカードが入れ替わって印が消えたときは、登録した文面の見出しで探す
        _sc = [i for i, c in enumerate(analysis.get("criteria") or []) if c.get("stimCard")]
        _reg = ((claim or {}).get("card") if rt == 3 else (arc6_info or {}).get("card")) if 3 <= rt <= 5 and not body.get("_q485Unformed") else None
        if not _sc and _reg:
            _sc = [i for i, c in enumerate(analysis.get("criteria") or []) if str(c.get("title", "")) == str(_reg[0])][:1]
            if _sc:
                analysis["criteria"][_sc[0]]["stimCard"] = True
                analysis_repairs.append(f"stim_card_by_title:{_sc[0]}")
        for i, c in enumerate(analysis.get("criteria") or []):
            if c.get("stimCard") and (not _reg or i != (_sc[0] if _sc else -1)):
                c.pop("stimCard", None)
        if _reg:
            analysis_repairs.append(f"stim_card:{_sc[0] if _sc else 'none'}")
    return {
        "dialogue": q485_polish(k3_front_display(dialogue, (k3_resp_out or {}).get("text")) if k3_disp_on and str(body.get("cxK3AckFront", "on")) != "off" else dialogue, body),
        "analysis": analysis,
        "stateMetadata": {
            "turnId": turn,
            "controlEvent": control_event,
            "usedAnchorId": anchor["scenarioId"] if turn in {2, 3, 4} else None,
            "responseFlags": {
                "askedDirectValueQuestion": False,
                "offeredForcedChoice": False,
                "obviousError": False,
                "strongAmbiguityStimulus": strong_stimulus,
            },
            "experimentVariant": experiment_variant,
            "ambiguityTableScenario": anchor["scenarioId"] if strong_stimulus else None,
        },
        "meta": {
            "dialogueModel": dialogue_model,
            "analysisModel": analysis_model,
            "modelOverride": model_override, "protocol": body.get("protocol"),
            "effectiveCondition": condition,
            "stimulusSet": _stim_set or ("k3" if str(body.get("cxRoute", "")) == "k3" else "legacy"),
            "allocationSeed": alloc_seed,
            "delegationIgnored": bool(body.get("protocol") in AB_COMPARE_PROTOCOLS),
            "delegationStripped": bool(body.get("_delegationStripped")),
            "protocolBuild": BUILD_FINGERPRINT if body.get("protocol") else None,
            "protocolBuildMatch": ((protocol_lock().get(str(body.get("protocol"))) == BUILD_FINGERPRINT) if body.get("protocol") else None),
            "protocolEnv": behavior_env() if body.get("protocol") else None,
            "analysisPrompt": analysis_prompt,
            "lengthMode": length_mode,
            "dialogueStyle": "open" if open_style else "default",
            "inputChars": input_chars,
            "inputLevel": input_level,
            "bodyMin": body_min,
            "inviteMode": "rich" if invite_rich else "default",
            "dialogueUsage": usage_summary(dialogue_raw),
            "analysisUsage": usage_summary(analysis_raw),
            "droppedParams": sorted(set(dialogue_raw.get("droppedParams", [])) | set(analysis_raw.get("droppedParams", []))),
            "dialogueResponseId": dialogue_raw.get("id"),
            "analysisResponseId": analysis_raw.get("id"),
            "dialogueLatencyMs": dialogue_latency,
            "analysisLatencyMs": analysis_latency,
            "dialogueAttempts": dialogue_attempts,
            "analysisAttempts": analysis_attempts,
            "promptVersion": PROMPT_VERSION,
            "sessionSchemaVersion": SESSION_SCHEMA_VERSION,
            "controlEvent": control_event,
            "experimentVariant": experiment_variant,
            "validationStatus": "analysis_fallback" if analysis_fallback else (
                "repaired" if analysis_repairs or any(a.get("attempt") == "soft_accept" for a in dialogue_attempts) else "passed"),
            "analysisFallback": analysis_fallback,
            "analysisError": analysis_error,
            "analysisRepairs": analysis_repairs,
            "cardCheck": card_check,
            "misreadFail": misread_fail or None,
            "arc6": ({"turn": turn, "role": rt, "head": required_control_sentence if rt in {3, 4, 5} else None,   # 12/6：短い体験の問いで刺激の箇所を示すため、第3回（A）も残す
                      "plan": arc6_plan_out if arc6_repeat else None,
                      "stageMs": dict(stage_ms, dialogueLastAttempt=dialogue_latency, analysisLastAttempt=analysis_latency,
                                      total=round((time.time() - _stage_t0) * 1000), early=early_sent_at),   # M234：toStimulus は判定を含む累計、*Wall はやり直しを含む段の壁時計
                      "finalTurnStimulus": (True if (arc6_repeat and turn == 6 and 3 <= rt <= 5) else None),   # G038：第6回の刺激には次の入力が無い（気づいたかは観察できない）
                      "planMissing": (bool(arc6_repeat and turn >= 4 and not arc6_plan_in(body.get("arc6Plan"), turn)) or None),
                      "repeatCount": (sum(1 for _p in arc6_plan_out if _p["role"] == rt) if (arc6_repeat and 3 <= rt <= 5) else None),
                      "escalated": arc6_escalated,
                      **({"normalCheck": normal_check} if normal_check is not None else {}),
                      **({"route": str(body.get("cxRoute")), "nextPrompt": min(6, turn + 1)} if str(body.get("cxRoute", "")) in ("k2", "k3") else {}),
                      **({"k3Ack": k3_ack_out} if k3_ack_out else {}), **({"terseGuide": terse_out} if terse_out else {}), **({"k3Resp": k3_resp_out or k3_resp6} if (k3_resp_out or k3_resp6) else {}),
                      **({"planAbMissing": plan_ab_missing} if plan_ab_missing else {}),
                      **({"freeRequests": body.get("_freeReq") or [], "freeRequestsNew": body.get("_freeReqNew") or [], "mirror": mirror_log} if str(body.get("cxMirror", "off")) == "on" else {}),   # 12/10 k2：画面の次の回の案内は実際の回のまま
                      "card": list(arc6_info.get("card") or []) or None, "summary": arc6_info.get("summary"),
                      "states": arc6_info.get("states"),
                      **({"revision": arc6_variant_module("cx").REVISION, "proxyValidation": arc6_info.get("guardRejections"),
                          "dialogueGeneration": ("prose_from_states" if (cx_final_prose or {}).get("used") else "deterministic_summary") if cx_final_deterministic else "model",
                          "reconcile": cx_reconcile, "reasonFix": reason_fix, "explain": cx_explain, "finalProse": cx_final_prose, "t6Plan": cx_t6plan, "apology": cx_apology,
                          "tk2": arc6_info.get("tk2"), "tk2Id": arc6_info.get("id") if rt == 4 else None,
                          **({"q485": q485_log, "stimulusUnformed": bool(q485_log.get("unformed")), "stimulusUnformedReason": q485_log.get("stimulusUnformedReason")} if q485_log else {}),
                          **({"inputSteer": arc6_q485_module().input_steer(turn, user_text, q485_log or {},
                                                                           closing_version=("c1" if str(body.get("cxQ485Steer", "")) == "off" and _privileged(session_id) else Q485_CLOSINGS_VERSION))}
                             if _stim_set in ("q485", "q483") and turn in (3, 4, 5) else {}),
                          **({"valuePlan": dict(arc6_q485_module().value_plan([str(x) for x in ((body.get("defineTalk") or {}).get("interview") or [])][:6]),
                                                closing4=body.get("_q485Close4"))}
                             if _stim_set in ("q485", "q483") and turn in (3, 4, 5) else {}),
                          "stimCode": (((claim or {}).get("stimCode") or (q485_log or {}).get("stimCode") or f"T3-{(claim or {}).get('kind', 'x')}-{'fallback' if (claim or {}).get('fallback') else 'model'}") if rt == 3
                                       else arc6_info.get("stimCode") if rt == 4
                                       else f"T5-{'drop' if arc6_info.get('drop') else 'nodrop'}-{arc6_info.get('src', 'x')}" if rt == 5 else None),
                          # cx50（Codex E059）：生成元・手順適合・提示を分けて残す（モデルの受け皿は事前に決めた手順の内）
                          "generationSource": (None if rt not in (3, 4, 5) else
                                               ("rule" if str(arc6_info.get("stimCode", "")).startswith("T4-D") else
                                                "model" if str(arc6_info.get("stimCode", "")).startswith(("T4-MOD", "T4-REV")) else "legacy") if rt == 4 else
                                               ("rule" if (claim or {}).get("fallback") else "model") if rt == 3 else
                                               ("rule" if str(arc6_info.get("src", "")).startswith("fallback") else "model")),
                          "protocolStatus": "within" if rt in (3, 4, 5) else None,
                          # 12/7 夜：刺激の強さ（指定＝strength、実際に出た強さ＝level）。L・M が作れず別の強さに落ちたら levelFallback
                          "strength": (body.get("cxStrength") if _privileged(session_id) and isinstance(body.get("cxStrength"), dict) else None),
                          "level": (None if rt not in (3, 4, 5) else
                                    ((claim or {}).get("level") or ("H" if (claim or {}).get("method") == "rev" else "legacy")) if rt == 3 else
                                    ((arc6_info or {}).get("level") or ("H" if "-q_" in str((arc6_info or {}).get("stimCode", "")) else
                                                                        "L" if str((arc6_info or {}).get("stimCode", "")).startswith("T4-D") else "legacy")) if rt == 4 else
                                    ((arc6_info or {}).get("level") or ("H" if str((arc6_info or {}).get("src", "")).startswith("rev") else "legacy"))),
                          "stimType": stim_type_of(rt, ((claim or {}).get("level") if rt == 3 else (arc6_info or {}).get("level")),
                                                   replace=bool(body.get("_kReplace")), escalated=("OPP" if arc6_escalated.get("form") == "oppose" else arc6_escalated.get("to")) if isinstance(arc6_escalated, dict) else None, claim_kind=(claim or {}).get("kind", "")),
                          "levelWanted": (cx_level(body, session_id, {3: "A", 4: "B", 5: "C"}[rt]) if rt in (3, 4, 5) else None),
                          # 12/12：狙った強さで作れず別の強さに落ちた回（k3 の中→L は、本人の言い直しに近く刺激として届いていないことが多い。H1 の分析で分ける）
                          "levelFallback": (None if isinstance(arc6_escalated, dict) and arc6_escalated else bool(cx_level(body, session_id, {3: "A", 4: "B", 5: "C"}[rt]) and ((claim or {}).get("level") if rt == 3 else (arc6_info or {}).get("level"))
                                                 and ((claim or {}).get("level") if rt == 3 else (arc6_info or {}).get("level")) != cx_level(body, session_id, {3: "A", 4: "B", 5: "C"}[rt])) if rt in (3, 4, 5) else None),
                          "midTone": ({"assigned": list(body.get("_k3Tones") or []), "got": arc6_level_module().tone_of(str((claim or {}).get("plan") or "") + str((claim or {}).get("opposite") or ""))}
                                      if (rt == 3 and body.get("_k3ValueMid")) else None),
                          "objectAnchor": (bool(((lv3[1] if rt == 3 else lvl_log) or {}).get("objectAnchor")) or None) if rt in (3, 4, 5) else None,
                          **({"trialAudit": _trial_meta} if _trial_meta else {}),
                          "levelLog": ((lv3[1] if rt == 3 else lvl_log) or None) if rt in (3, 4, 5) else None,
                          # cx51：反転刺激の役（画面が次の回から送り返す）と、生成・採点の記録
                          "requests": req_plan or None,
                          "requestsStanding": req_standing or None,
                          "standingBreaks": ([r["title"] for r in req_standing if r["state"] != "AI_PROPOSE" and any(
                              not re.search(r"決めるまで|未決|決めず|まだ決め|案を出しません", _m.group(0))
                              for _m in re.finditer(re.escape(r["title"][:6]) + r"[^。]{0,30}(?:にします|決めました|ことにしま)", dialogue or ""))] or None) if req_standing else None,   # 記録だけ（語の規則による目安）
                          "revPersona": (((rev3[1] if rt == 3 else rev_log).get("persona") or None) if rt in (3, 4, 5)
                                         else prebuilt_persona),
                          "cardReasonSlots": (arc6_info or {}).get("cardReasonSlots") if rt == 5 else None,   # rev17j（Codex M192）
                          "revLog": ({k: v for k, v in (rev3[1] if rt == 3 else rev_log).items() if k != "persona"} or None) if rt in (3, 4, 5) else None,
                          # G021：演算子の優先順位の不具合を直した（刺激文が空のとき delivered にならない）
                          "exposure": (("delivered" if required_control_sentence and (
                                            re.sub(r"\s", "", required_control_sentence)[:14] in re.sub(r"\s", "", dialogue or "")
                                            or required_control_sentence[:14] in (dialogue or ""))
                                        else "not_delivered") if rt in (3, 4, 5) else None)}   # cx53g：第6回に来た刺激も（turn ではなく rt）
                         if str(body.get("arc6Variant", "")) == "cx" else {})} if arc6 else None),
            "misread": ({"phrase": claim["phrase"], "opposite": claim["opposite"], "plan": claim.get("plan", ""),
                         "conflict": claim.get("conflict", ""), "bridge": claim.get("bridge", ""), "first": claim_first,
                         "fallback": bool(claim.get("fallback")), "form": t3_form_used, "close": t3_close_used, "checks": misread_rejected or None,
                         "method": claim.get("method", "single"), "faithful": claim.get("faithful"), "draft": claim.get("draft"),
                         "conflictGen": claim.get("conflict_gen"), "family": claim.get("family"), "kind": claim.get("kind"), "reason": claim.get("reason"),
                         "bodyEcho": claim_body_echo(dialogue, required_control_sentence, claim.get("conflict", ""))} if claim else None),
            "stim": ({"turn": turn, "kind": stim_kind, "sentence": required_control_sentence if stim_kind not in {None, "none"} else "",
                      "items": [it["id"] for it in s2_items], "detectedPrev": stim_detected, "textCorrectionPrev": stim_detected, "evidence": stim_evidence, "judgeBy": stim_judge_by}
                     if adaptive and turn >= 3 else None),
            "idReconciliation": id_mapping,
            "eventDelegation": event_delegation,
            "eventTarget": dict(event_target, analysisFallback=analysis_fallback) if event_target else None,
            "genericStimulus": generic_info,
            "stimulusRule": "define" if define else "prechoice" if pre_values else "smalltalk" if talk else "concern" if concern else "default",
            "definePlan": define["plan"] if define else None,
            "defineSetting": {"frame": define["frame"], "level": define["level"], "arc": define["arc"], "seed": define["seed"]} if define else None,
            "defineInterview": define.get("interview") if define else None,
            "writeHints": "facets" if write_hints else None,
            "writeCue": body.get("writeCue") if body.get("writeCue") in {"facet", "line"} else None,
            "defineNextGuide": define_close[1] if define_close else None,
            "defineSeed": ({"xSaid": seed_said[0], "ySaid": seed_said[1], "xOut": card_out[0], "yOut": card_out[1], "bridge": seed_bridge, "mode": seed_mode} if seed_on else None),
            "defineNext": define_next_prompt(turn, define) if define_close else None,
            "smallTalk": talk or ({"top": concern["top"]["id"], "topLabel": concern["top"]["label"], "second": concern["second"]["id"],
                                   "secondLabel": concern["second"]["label"], "single": concern["single"]} if concern else None),
            "concernTarget": concern_info.get("target") if concern_info else None,
            "concernReason": concern_info.get("reason") if concern_info else None,
            "concernMap": concern_info.get("map") if concern_info else None,
            "smallTalkStates": talk_states or None,
            "prechoice": [v["id"] for v in pre_values] if pre_values else None,
            "eventCardMode": card_mode,
            "panelLock": panel_lock,
            "finalRelationInserted": bool(final_relation_inserted),
            "closingMode": closing_mode,
            "closingFallback": closing_fallback,
            "delegationFromText": delegation_from_text,
            "requiredControlSentence": required_control_sentence or None,
        },
    }


class Handler(SimpleHTTPRequestHandler):
    def request_client_key(self) -> str:
        if TRUST_PROXY:
            forwarded = self.headers.get("X-Forwarded-For", "").split(",", 1)[0].strip()
            if forwarded:
                return forwarded[:80]
        return str(self.client_address[0])

    def exceeds_rate_limit(self) -> bool:
        now = time.monotonic()
        key = self.request_client_key()
        with RATE_LIMIT_LOCK:
            recent = [stamp for stamp in RATE_LIMIT_STATE.get(key, []) if now - stamp < 60]
            limited = len(recent) >= RATE_LIMIT_PER_MINUTE
            if not limited:
                recent.append(now)
            RATE_LIMIT_STATE[key] = recent
            return limited

    def app_path(self) -> str | None:
        raw = self.path.split("?", 1)[0].split("#", 1)[0]
        if not BASE_PATH:
            return raw or "/"
        if raw == BASE_PATH:
            return "/"
        if raw.startswith(f"{BASE_PATH}/"):
            return raw[len(BASE_PATH):] or "/"
        return None

    def translate_path(self, path: str) -> str:
        app_path = self.app_path()
        clean = (app_path or "/__not_found__").lstrip("/") or "index.html"
        target = (ROOT / clean).resolve()
        if ROOT not in target.parents and target != ROOT:
            return str(ROOT / "index.html")
        return str(target)

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), fullscreen=(self)")
        self.send_header(
            "Content-Security-Policy",
            f"default-src 'self'; connect-src 'self'; img-src 'self' data:; "
            f"script-src 'self'; style-src 'self'; frame-ancestors {FRAME_ANCESTORS}; "
            "base-uri 'self'; form-action 'self'",
        )
        super().end_headers()

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def ndjson_write(self, value: dict[str, Any]) -> None:
        """cx53v：回答を先に送る（1 行 1 件の JSON）。最初の行で見出しを送り、長さは付けずに接続の終わりまで書く。"""
        if not getattr(self, "_ndjson_started", False):
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Accel-Buffering", "no")
            self.send_header("Connection", "close")
            self.end_headers()
            self._ndjson_started = True
            self.close_connection = True
        self.wfile.write((json.dumps(value, ensure_ascii=False) + "\n").encode("utf-8"))
        self.wfile.flush()

    def send_json(self, status: int, value: dict[str, Any]) -> None:
        if getattr(self, "_ndjson_started", False):   # 先に回答を送ったあとは、結果も誤りも同じ流れの最後の行で送る
            self.ndjson_write({"type": "final" if status == 200 else "error", "status": status, "body": value})
            return
        data = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        raw = self.path.split("?", 1)[0].split("#", 1)[0]
        if BASE_PATH and raw == BASE_PATH:
            self.send_response(308)
            self.send_header("Location", f"{BASE_PATH}/")
            self.end_headers()
            return
        app_path = self.app_path()
        if app_path is None:
            self.send_error(404)
            return
        if app_path == "/api/health":
            offline = OFFLINE_DEFAULT or "engine=offline" in self.path
            asked = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get("model", [""])[0]
            health_model = asked if asked in TEST_MODEL_CHOICES else ""
            self.send_json(
                200,
                {
                    "ok": True,
                    # ?model=… 付き（試験用の切り替え）のときは、そのモデルの鍵があるかで答える
                    "configured": True if offline else (
                        provider_key_present(health_model) if health_model
                        else provider_key_present(DIALOGUE_MODEL) and provider_key_present(ANALYSIS_MODEL)),
                    "providerKeys": {"openai": bool(os.environ.get("OPENAI_API_KEY", "").strip()),
                                     "anthropic": bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())},
                    "testModels": sorted(TEST_MODEL_CHOICES),
                    "analysisPrompt": DEFAULT_ANALYSIS_PROMPT,
                    "engine": "offline" if offline else "online",
                    "dialogueModel": "offline-tree" if offline else DIALOGUE_MODEL,
                    "analysisModel": "offline-tree" if offline else ANALYSIS_MODEL,
                    "promptVersion": PROMPT_VERSION,
                    "sessionSchemaVersion": SESSION_SCHEMA_VERSION,
                    "language": "ja",
                    # 12/9：正式版の凍結の確認（実施の前に、この build が protocol_lock.json の正式版と同じかを見る）
                    "build": BUILD_FINGERPRINT, "protocolFormal": PROTOCOL_FORMAL,
                    "formalBuildMatch": protocol_lock().get(PROTOCOL_FORMAL) == BUILD_FINGERPRINT, "behaviorEnv": behavior_env(),
                },
            )
            return
        super().do_GET()

    def do_POST(self) -> None:
        if self.app_path() != "/api/turn":
            self.send_json(404, {"error": "Not found"})
            return
        if self.exceeds_rate_limit():
            self.send_json(
                429,
                {
                    "error": "送信回数が多すぎます。少し待ってから、もう一度お試しください。",
                    "exceptionCode": "T05_LOCAL_RATE_LIMIT",
                    "stage": "server",
                    "retryable": True,
                    "promptVersion": PROMPT_VERSION,
                },
            )
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > 100_000:
                raise ValueError("Invalid request size")
            body = json.loads(self.rfile.read(size).decode("utf-8"))
            early = self.ndjson_write if body.get("streamEarly") is True else None
            self.send_json(200, run_two_ais(body, on_early=early))
        except ExperimentError as exc:
            print(
                json.dumps(
                    {
                        "event": "experiment_error",
                        "exceptionCode": exc.code,
                        "stage": exc.stage,
                        "attempts": exc.attempts,
                        "promptVersion": PROMPT_VERSION,
                    },
                    ensure_ascii=False,
                )
            )
            self.send_json(exc.status, exc.response_body())
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json(400, {"error": str(exc)})
        except Exception as exc:
            self.send_json(
                502,
                {
                    "error": "Unexpected server error",
                    "exceptionCode": "T99_UNEXPECTED",
                    "stage": "server",
                    "detail": redact_secret(str(exc)),
                    # 12/5：中身の無い例外（AssertionError など）でも場所が分かるように、型と最後の行だけ足す（秘密は含まない）
                    "where": f"{type(exc).__name__}@" + "/".join(f"{os.path.basename(f.filename)}:{f.lineno}" for f in traceback.extract_tb(exc.__traceback__)[-3:]),
                    "promptVersion": PROMPT_VERSION,
                },
            )


def main() -> None:
    mimetypes.add_type("text/javascript", ".js")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    public_path = f"{BASE_PATH}/" if BASE_PATH else "/"
    print(f"Fixed-backboard experiment server: http://{HOST}:{PORT}{public_path}")
    print(f"Dialogue AI: {DIALOGUE_MODEL} | Analysis AI: {ANALYSIS_MODEL}")
    if os.environ.get("EXPERIMENT_AUTO_OPEN") == "1":
        webbrowser.open(f"http://{HOST}:{PORT}{public_path}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
