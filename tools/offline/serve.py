"""オフライン実験サーバー（インターネット・APIキー不要。Python 3.10 以上の標準ライブラリだけで動く）。

  python3 tools/offline/serve.py            → http://127.0.0.1:8765/aitest/ を開く
  python3 tools/offline/serve.py --port 9000 --open

実験画面（public/aitest）をそのまま配信し、/api/aitest/turn と /api/aitest/health をオフライン版エンジンで答える。
画面の URL に ?engine=offline を付けなくても、このサーバーでは常にオフライン版になる。

  python3 tools/offline/serve.py --online --open
    手元でオンライン版（実際の生成AI）を試す。鍵は環境変数、またはリポジトリ直下の .env（コミットされない）から読む：
      OPENAI_API_KEY=...      gpt-6-luna など
      ANTHROPIC_API_KEY=...   claude-haiku-5-5
    参加者番号を TEST- で始め、URL に ?model=claude-haiku-5-5 などを付けるとモデルを切り替えられる。料金がかかる。
    --online では、api/aitest/*.py を書き換えると自動で再起動する（指示文を直しながら実際の出力を確かめるため）。
"""
from __future__ import annotations
import argparse, os, sys, time, webbrowser
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ONLINE = "--online" in sys.argv
if ONLINE:
    os.environ.pop("EXPERIMENT_ENGINE", None)
    env_file = ROOT / ".env"
    if env_file.exists():  # 鍵の値は表示しない
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.strip().partition("=")
            key = key.replace("export ", "").strip()
            if sep and key and not key.startswith("#") and not os.environ.get(key):
                os.environ[key] = value.strip().strip('"').strip("'")
else:
    os.environ["EXPERIMENT_ENGINE"] = "offline"
os.environ.setdefault("EXPERIMENT_RATE_LIMIT_PER_MINUTE", "120")
sys.path.insert(0, str(ROOT))
from api.aitest import core  # noqa: E402

PUBLIC = (ROOT / "public").resolve()


def sim_model(body, default):
    """模擬参加者・採点に使うモデル。リクエストの model が試験用として許されたものなら、それを使う（OpenAI の残高が無いときに Claude で試すため）。"""
    model = body.get("model") if isinstance(body, dict) else None
    return model if model in core.TEST_MODEL_CHOICES else default


class OfflineHandler(core.Handler):
    def app_path(self) -> str | None:
        raw = self.path.split("?", 1)[0].split("#", 1)[0]
        if raw in ("/api/aitest/turn", "/api/turn"):
            return "/api/turn"
        if raw in ("/api/aitest/health", "/api/health"):
            return "/api/health"
        return raw or "/"

    def translate_path(self, path: str) -> str:
        raw = (self.app_path() or "/").lstrip("/")
        if raw in ("", "aitest"):
            raw = "aitest/index.html"
        if raw.endswith("/"):
            raw += "index.html"
        target = (PUBLIC / raw).resolve()
        if PUBLIC not in target.parents:
            return str(PUBLIC / "aitest" / "index.html")
        return str(target)

    def do_POST(self) -> None:
        # 開発用：画面の確認のために、手元のページで記録した応答を tmp_capture/<name>.json に保存する（試験用の番号だけ。研究データには使わない）。
        if self.path.split("?", 1)[0] == "/api/aitest/_capture":
            import json, re
            try:
                size = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(size).decode("utf-8"))
                name = str(body.get("name") or "")
                if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", name):
                    raise ValueError("名前が違います。")
                if not re.match(r"(TEST|PREVIEW|SIMTEST)-", str(body.get("sessionId", "")).upper()):
                    raise ValueError("試験用の番号だけ保存できます。")
                out = ROOT / "tmp_capture"
                out.mkdir(exist_ok=True)
                (out / f"{name}.json").write_text(json.dumps(body.get("data"), ensure_ascii=False), encoding="utf-8")
                self.send_json(200, {"ok": True, "path": f"tmp_capture/{name}.json"})
            except Exception as error:   # noqa: BLE001
                self.send_json(400, {"error": str(error)})
            return
        # 模擬参加者（開発用）。--online のときだけ、試験用の番号（SIMTEST-）にだけ応じる。詳しくは sim_user.py。
        if self.path.split("?", 1)[0] == "/api/aitest/_simuser":
            import json
            from tools.offline import sim_user
            try:
                if os.environ.get("EXPERIMENT_ENGINE") == "offline":
                    raise ValueError("模擬参加者は --online のときだけ使えます。")
                size = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(size).decode("utf-8"))
                if not str(body.get("sessionId", "")).upper().startswith("SIMTEST-"):
                    raise ValueError("模擬参加者は SIMTEST- で始まる番号でだけ使えます。")
                if int(body.get("turn", 1)) == 0 and body.get("kind") == "personas":   # 開発用：人物設定のファイルを返す（手元の実行用のページから読み込む）
                    name = str(body.get("set") or "")
                    if name not in {"personas", "personas_common", "personas_meaning", "personas_concern", "personas_hard"}:
                        raise ValueError("人物設定の名前が違います。")
                    self.send_json(200, json.loads((Path(__file__).resolve().parent / f"{name}.json").read_text(encoding="utf-8")))
                    return
                if int(body.get("turn", 1)) == 0 and body.get("kind") == "concern":   # 試作 concern：対話の前の雑談
                    text, _raw, latency = core.call_model(sim_user.build_concern_talk_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    self.send_json(200, {"talk": sim_user.parse_concern_talk(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 0 and body.get("kind") == "awaken":   # 試作：事前の画面の文言の版（chips / hints / guided）を比べる
                    text, _raw, latency = core.call_model(sim_user.build_awaken_talk_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    talk = sim_user.parse_awaken_talk(text, body.get("screen") or "chips")
                    self.send_json(200, {"talk": talk, "pretalk": sim_user.awaken_pretalk(talk), "reminder": sim_user.AWAKEN_REMINDER, "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 0 and body.get("kind") == "meaning":   # 試作：空気の言葉を選ぶ（scene=True なら「どんな様子のことか」も書く）
                    body["options"] = [{"id": k, "label": v["phrase"]} for k, v in core.PRECHOICE_VALUES.items()]
                    text, _raw, latency = core.call_model(sim_user.build_meaning_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    self.send_json(200, dict(sim_user.parse_meaning(text, body["options"], bool(body.get("scene"))), latencyMs=latency))
                    return
                if int(body.get("turn", 1)) == 0 and body.get("kind") == "interview":   # 埋め込んだ面接に答える（11/30）
                    text, _raw, latency = core.call_model(sim_user.build_interview_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    self.send_json(200, dict(sim_user.parse_interview(text), latencyMs=latency))
                    return
                if int(body.get("turn", 1)) == 0 and body.get("kind") == "guess":   # 答えたあと：どれが使われそうか、何を調べていると思うか（埋め込みの深さの確かめ）
                    text, _raw, latency = core.call_model(sim_user.build_guess_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    self.send_json(200, dict(sim_user.parse_guess(text), latencyMs=latency))
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "q485stim":   # 開発用（c27）：ab-q485 の第3〜5回の刺激だけを作る。seedFail で一度目を実際の失敗例に差し替え、書き直しの文を試す
                    from api.aitest import arc6_q485 as _q
                    _m = sim_model(body, core.DIALOGUE_MODEL)
                    _ut = [str(x) for x in body.get("userTurns") or []]
                    _iv = [str(x) for x in body.get("interview") or []][:6]
                    _sd = body.get("seedFail") if isinstance(body.get("seedFail"), dict) else None
                    t0 = time.time()
                    stage = str(body.get("stage"))
                    if stage == "t3":
                        claim, log = _q.generate_t3_q4(core.call_model, _m, _ut, _iv, str(body.get("allocSeed", "x")), avoid=list(body.get("avoid") or []), seed_fail=_sd)
                    elif stage == "t4":
                        claim, log = _q.generate_t4_q8(core.call_model, _m, _ut, _iv, str(body.get("allocSeed", "x")), decided=list(body.get("decided") or []),
                                                       avoid=list(body.get("avoid") or []), retracted=list(body.get("retracted") or []), seed_fail=_sd)
                    else:
                        claim, log = _q.generate_t5_strong("Q5", core.call_model, _m, _ut, _iv, decided=list(body.get("decided") or []),
                                                           avoid_kind=str(body.get("avoidKind", "")), plan_obj=str(body.get("planObj", "")), seed_fail=_sd)
                    self.send_json(200, {"claim": claim, "log": log, "latencyMs": int((time.time() - t0) * 1000)})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "k3check":   # 開発用（c20、Codex AB26 3 節）：入力への応答の段落の点検だけを実モデルで確かめる
                    t0 = time.time()
                    why = core.k3_response_check(sim_model(body, core.DIALOGUE_MODEL), str(body.get("para", "")), str(body.get("head", "")),
                                                 str(body.get("retracted", "")), str(body.get("userText", "")))
                    self.send_json(200, {"why": why, "latencyMs": int((time.time() - t0) * 1000)})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "lvlgen":   # 開発用：L・M の刺激だけを作る（12/10、calib の比べ）
                    from api.aitest import arc6_level as _lv
                    if "fast" in body:   # 12/11：補助の呼び出しを Haiku に回さない（残高の無いとき）
                        os.environ["EXPERIMENT_FAST_AUX"] = "1" if body.get("fast") else "0"
                    _k3b = {"cxMidFrame": str(body.get("midFrame") or "off")}   # lvl77：中の形ごとの注意文（"" は従来）
                    if body.get("k3Mid"):
                        core.k3_mid_note(_k3b, str(body.get("toneSid", "")), list(body.get("decided", [])))
                    if body.get("mechanism") in ("priority", "bias"):   # 12/15：Codex C001 の試行の経路（中＝priority、軽＝bias）を lvlgen から
                        _k, _level = {"priority": ("A", "K"), "bias": ("B", "L")}[body["mechanism"]]
                        if (body.get("kind2", _k) != _k or body.get("level", _level) != _level
                                or body.get("valueLevel", _k) != _k or body.get("oppose")
                                or body.get("midFrame") not in (None, "", "off")
                                or (_k == "B" and body.get("k3Mid"))):
                            self.send_json(400, {"error": "incompatible_trial_settings"})
                            return
                        got, log = _lv.b001_trial(_k, core.call_model, sim_model(body, "claude-haiku-5-5"), list(body.get("userTurns", [])),
                                                  list(body.get("interview", [])), list(body.get("original", body.get("userTurns", []))),
                                                  decided=list(body.get("decided", [])) or None, avoid=list(body.get("avoid", [])) or None,
                                                  corrections=list(body.get("corrections", [])) or None)
                        self.send_json(200, {"got": got, "log": log})
                        return
                    got, log = _lv.generate(str(body.get("kind2", "A")), str(body.get("level", "M")), core.call_model, sim_model(body, "claude-haiku-5-5"),
                                            list(body.get("userTurns", [])), list(body.get("interview", [])), decided=list(body.get("decided", [])) or None,
                                            calib=bool(body.get("calib")), fixed=bool(body.get("fixed")),
                                            note=(_k3b["_k3Note"] if body.get("k3Mid") else str(body.get("note", "")))[:1500], tones=(_k3b.get("_k3Tones") if body.get("k3Mid") else None), k_replace=bool(body.get("kReplace")),
                                            value_level=str(body.get("valueLevel", "")), avoid_plans=list(body.get("avoidPlans", [])) or None,
                                            recent=list(body.get("recent", [])) or None, obj_anchor=bool(body.get("k3Mid")),
                                            mid_frame=str(body.get("midFrame", "")), light_guard=("quirk" if body.get("lightGuard") == "quirk" else bool(body.get("lightGuard"))), oppose=bool(body.get("oppose")),
                                            avoid_quotes=list(body.get("avoidQuotes", [])) or None)
                    self.send_json(200, {"got": got, "log": log})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "pick":   # 取り違えの案を作るだけ（点検を含む。12/1、回退の割合を対話なしで測る。開発用）
                    got = core.pick_misread([str(x) for x in body.get("inputs", [])][:8], sim_model(body, core.ANALYSIS_MODEL),
                                            extra=[str(x) for x in body.get("extra", [])][:6] or None, verify=body.get("verify") or False)
                    self.send_json(200, {"cand": got, "rejected": list(core.MISREAD_FAILS)})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "explain":   # ex：保存した入力・回答はそのまま、説明のカードだけ作り直す（12/5、開発用。Codex M212 の比較）
                    from api.aitest import arc6_explain as exm
                    crit = [dict(c) for c in body.get("criteria", [])][:4]
                    uts, dlg = [str(x) for x in body.get("userTurns", [])], str(body.get("dialogue", ""))
                    fresh = body.get("fresh")
                    reading = str(body.get("reading", ""))
                    targets = [int(i) for i in body.get("targets", list(range(len(crit))))]
                    initial = str(body.get("initial", ""))[:600]
                    from api.aitest import arc6_rev as rvm
                    t9 = len(uts)
                    ains = [str(x) for x in body.get("priorAi", [])]
                    prior = [h for h in ([a.split("\n\n")[0] for a in ains[2:]] if t9 >= 4 else []) if "この前提で進めます" in h]
                    dead = [h for h in prior if h not in rvm.live_prior(prior, uts)]
                    facts = {}
                    for i, c in enumerate(crit):
                        f = [("関係しそうな入力：" + "／".join(r)) for r in [exm.related_inputs(c, uts, initial)] if r]
                        if c.get("aiMark") and not c.get("fresh"):
                            stx = exm.prior_status(c, prior, dead, dlg, uts)
                            if stx:
                                f.append(stx)
                        if f:
                            facts[i] = f
                    _old_fast = os.environ.get("EXPERIMENT_FAST_AUX")   # cx53g：考える段の有無で比べる（"fast": false で従来）
                    if "fast" in body:
                        os.environ["EXPERIMENT_FAST_AUX"] = "1" if body.get("fast") else "0"
                    try:
                        raw, _r, _l = core.call_model(exm.explain_payload(sim_model(body, core.ANALYSIS_MODEL), crit, uts, dlg, fresh, reading, targets, initial=initial, facts=facts))
                        log = exm.apply_explain(crit, raw, targets, uts + [initial], dlg, fresh, reading)
                        again, fb = exm.retry_targets(log)
                        retry = []
                        if again:
                            raw2, _r2, _l2 = core.call_model(exm.explain_payload(sim_model(body, core.ANALYSIS_MODEL), crit, uts, dlg, fresh, reading, again, fb, initial=initial, facts=facts))
                            retry = exm.apply_explain(crit, raw2, again, uts + [initial], dlg, fresh, reading, strict=False)
                    finally:
                        if _old_fast is None:
                            os.environ.pop("EXPERIMENT_FAST_AUX", None)
                        else:
                            os.environ["EXPERIMENT_FAST_AUX"] = _old_fast
                    self.send_json(200, {"log": log, "retry": retry, "criteria": crit, "facts": facts, "raw": raw[:2000], "revision": exm.REVISION})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "reconcile":   # cx41 の確かめ：記録済みの回のカードに目印を付けてカード合わせだけ行う（12/3 夜、開発用）
                    from api.aitest import arc6_cx as cxm
                    crit = [dict(c) for c in body.get("criteria", [])][:4]
                    turn9, fixed = int(body.get("t", 3)), body.get("fixed")
                    hints = cxm.card_hints(crit, str(body.get("dialogue", "")), turn9, fixed) if body.get("hints", True) else []
                    raw, _r, _l = core.call_model(cxm.reconcile_payload(sim_model(body, core.ANALYSIS_MODEL), crit, fixed, body.get("prev", []),
                                                                     str(body.get("user", "")), str(body.get("dialogue", "")), hints=hints))
                    log = cxm.apply_reconcile(crit, raw, fixed, dup=core.arc6_card_dup, dialogue=str(body.get("dialogue", "")))
                    dropped = cxm.drop_contradicting_undecided(crit, turn9, fixed, str(body.get("dialogue", "")))
                    self.send_json(200, {"hints": hints, "log": log, "dropped": dropped, "criteria": crit, "revision": cxm.REVISION})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "detect":   # cx53g：気づいたかの判定だけ（考える段の有無で比べる。12/5 夜、開発用）
                    old_fast = os.environ.get("EXPERIMENT_FAST_AUX")
                    os.environ["EXPERIMENT_FAST_AUX"] = "1" if body.get("fast", True) else "0"
                    try:
                        d, ev, by = core.judge_detected(str(body.get("prev", "")), str(body.get("target", "")), str(body.get("user", "")),
                                                        sim_model(body, core.ANALYSIS_MODEL))
                    finally:
                        if old_fast is None:
                            os.environ.pop("EXPERIMENT_FAST_AUX", None)
                        else:
                            os.environ["EXPERIMENT_FAST_AUX"] = old_fast
                    self.send_json(200, {"detected": d, "evidence": ev, "judgedBy": by})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") in ("revpersona", "revjudge"):   # cx51：反転刺激の役と採点（12/4、開発用）
                    from api.aitest import arc6_rev as rvm
                    ins, ext = [str(x) for x in body.get("inputs", [])][:8], [str(x) for x in body.get("extra", [])][:6]
                    if body.get("kind") == "revpersona":
                        raw, _r, _l = core.call_model(rvm.persona_payload(sim_model(body, core.ANALYSIS_MODEL), ins, ext))
                        self.send_json(200, {"persona": rvm.build_persona(json.loads(raw), ins + ext)})
                        return
                    t9, para = int(body.get("t", 3)), str(body.get("paragraph", ""))
                    card9 = str(body.get("card", "")) or None
                    raw, _r, _l = core.call_model(rvm.judge_payload(sim_model(body, core.ANALYSIS_MODEL), t9, rvm.source_text(ins, ext),
                                                                    body.get("profile") or [], para, card9 or ""))
                    self.send_json(200, {"judge": rvm.parse_judge(raw, t9), "rules": rvm.rule_score(t9, para, ins + ext, card9), "revision": rvm.REVISION})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "takeover":   # 先に決める刺激を作るだけ（12/1 19:20、開発用）
                    got = core.pick_takeover([str(x) for x in body.get("inputs", [])][:8], sim_model(body, core.ANALYSIS_MODEL),
                                             extra=[str(x) for x in body.get("extra", [])][:6] or None)
                    self.send_json(200, {"cand": got, "rejected": list(core.MISREAD_FAILS)})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "quirk":   # 性格の板による極端な取り違えを作るだけ（12/1 15:25、開発用）
                    got = core.pick_misread_quirk([str(x) for x in body.get("inputs", [])][:8], sim_model(body, core.ANALYSIS_MODEL),
                                                  extra=[str(x) for x in body.get("extra", [])][:6] or None)
                    self.send_json(200, {"cand": got, "rejected": list(core.MISREAD_FAILS)})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "swap":   # 二段の取り違え（忠実な下書き→置き換え）を作るだけ（12/1 午後、開発用）
                    fm = str(body.get("swapModel", "")) if str(body.get("swapModel", "")) in core.TEST_MODEL_CHOICES else None
                    got = core.pick_misread_swap([str(x) for x in body.get("inputs", [])][:8], sim_model(body, core.ANALYSIS_MODEL),
                                                 extra=[str(x) for x in body.get("extra", [])][:6] or None,
                                                 verify=body.get("verify", "anchored") or False, flip_model=fm)
                    self.send_json(200, {"cand": got, "rejected": list(core.MISREAD_FAILS)})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "verify":   # 取り違えの案の点検だけ（12/1、固定の集合で点検の基準を比べる。開発用）
                    cand = {k: str((body.get("cand") or {}).get(k, "")) for k in ("phrase", "opposite", "plan", "conflict")}
                    ok, why = core.verify_misread(cand, [str(x) for x in body.get("inputs", [])][:8], sim_model(body, core.ANALYSIS_MODEL), str(body.get("mode") or "loose"))
                    self.send_json(200, {"ok": ok, "why": why})
                    return
                if int(body.get("turn", 1)) == 9 and body.get("kind") == "extract":   # 面接の答えから X・Y と本人の句を取り出すだけ（開発用）
                    self.send_json(200, {"extract": core.define_interview_extract([str(a) for a in body.get("answers", [])][:6], sim_model(body, core.ANALYSIS_MODEL))})
                    return
                if int(body.get("turn", 1)) == 0 and body.get("kind") == "define":   # 試作：対話の前の短いやり取り（言葉を選び、自分たちの場合の様子を書く）
                    body["options"] = [{"id": k, "label": v["phrase"]} for k, v in core.DEFINE_VALUES.items()]
                    text, _raw, latency = core.call_model(sim_user.build_define_talk_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    self.send_json(200, dict(sim_user.parse_define_talk(text, body["options"], task=body.get("form") == "task"), latencyMs=latency))
                    return
                if int(body.get("turn", 1)) == 9:   # 試作：define の事前の分析だけをやり直す（同じ答えで結果が変わらないかを見る。開発用）
                    spec = core.DEFINE_VALUES.get(body.get("x")) or {"phrase": str(body.get("xWord") or "")[:12]}
                    self.send_json(200, {"plan": core.define_plan(spec, str(body.get("say") or ""), str(body.get("not") or ""), str(body.get("goal") or ""), sim_model(body, core.ANALYSIS_MODEL))})
                    return
                if int(body.get("turn", 1)) == 7 and body.get("kind") == "cue":   # 開発用：第3回の入力を書いたあとの感想（分かりやすさ・誘導感）
                    text, _raw, latency = core.call_model(sim_user.build_cue_probe_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    self.send_json(200, {"probe": sim_user.parse_cue_probe(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "arc6stim":   # 開発用：刺激の回までだけで採点（12/1、Codex M051）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_arc6_stim_judge_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "arc6code":   # 開発用：次の入力の多標签の符号化（Codex M053）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_arc6_code_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"code": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "lvlverify":   # 開発用：L・M の点検だけ（12/9 夜、X79・X61 型の確かめ）
                    import json as _json
                    from api.aitest import arc6_level as _lv
                    text, _raw, latency = core.call_model(_lv.verify_payload(sim_model(body, "claude-haiku-5-5"), body.get("userTurns", []), body.get("interview", []), str(body.get("head", ""))))
                    v = _json.loads(text)
                    if str(body.get("kind2", "C")) == "C":   # lvl27：C の向きは別の呼び出し
                        v["coherentVerify"] = v.get("coherent")
                        v["coherent"] = _json.loads(core.call_model(_lv.cohere_payload(sim_model(body, "claude-haiku-5-5"), str(body.get("head", ""))))[0]).get("coherent")
                    self.send_json(200, {"verify": v, "okM": _lv.verify_ok("M", v, _lv.rv._flat(list(body.get("userTurns", [])) + list(body.get("interview", []))), str(body.get("kind2", "C"))), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "lvlrate":   # 開発用：刺激の強さの盲評（12/7 夜）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_lvlrate_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "coherence":   # 開発用：前後の流れと回答の対応（12/11 18 時）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_coherence_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "arc6chain":   # 開発用：カードが推論の過程か（12/5 ex1）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_arc6_chain_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "arc6why":   # 開発用：カードが繰り返しか理由か（12/4 rev17d）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_arc6_why_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "arc6where":   # 開発用：回答とカードのどちらで気づくか（12/4 rev17）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_arc6_where_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") in {"arc6align", "arc6align2", "arc6notice"}:   # 開発用：回答とカードの対応／無提示の気づき（12/3）
                    import json as _json
                    build = {"arc6align": sim_user.build_arc6_align_payload, "arc6align2": sim_user.build_arc6_align2_payload}.get(body.get("kind"), sim_user.build_arc6_notice_payload)
                    _b = dict(body); _b["turn"] = int(body.get("judgeTurn", body.get("upto", 1)))
                    text, _raw, latency = core.call_model(build(_b, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "delegjudge":   # 開発用：UI B の例文（決め方の頼み）への AI の応じ方（12/6）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_deleg_judge_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "arc6":   # 開発用：arc6 の 6 回を条件の名前なしで採点（12/1 22:57）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_arc6_judge_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "chain":   # 開発用：第3回〜第4回の筋をたどったか（条件は渡さない）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_chain_judge_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8 and body.get("kind") == "input":   # 開発用：入力だけを読んで数える（条件は渡さない）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_input_judge_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 8:   # 試作：define の結果の判定（開発用。モデルによる採点）
                    import json as _json
                    text, _raw, latency = core.call_model(sim_user.build_define_judge_payload(body, sim_model(body, core.ANALYSIS_MODEL)))
                    self.send_json(200, {"judge": _json.loads(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 7:   # 対話のあとの感想（模擬）
                    text, _raw, latency = core.call_model(sim_user.build_probe_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    self.send_json(200, {"probe": sim_user.parse_probe(text), "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 0 and body.get("kind") == "smalltalk":   # 試作 smalltalk：対話の前の雑談の、鍵になる二問
                    body["questions"] = [
                        {"name": "prep", "question": "誰かを食事に招くとき、準備はどうしたいですか。",
                         "options": [{"id": "before", "label": "来る前に全部済ませておきたい"}, {"id": "together", "label": "来てから一緒に仕上げたい"}]},
                        {"name": "keep", "question": "準備の時間が足りなくなったら、どちらを取りますか。",
                         "options": [{"id": "dishes", "label": "品数や見た目をそろえる"}, {"id": "time", "label": "相手と一緒にいる時間をとる"}]}]
                    text, _raw, latency = core.call_model(sim_user.build_talk_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    talk = sim_user.parse_talk(text, body["questions"])
                    labels = [next(o["label"] for o in q["options"] if o["id"] == talk[q["name"]]) for q in body["questions"]]
                    self.send_json(200, {"talk": talk, "labels": labels, "latencyMs": latency})
                    return
                if int(body.get("turn", 1)) == 0:   # 試作 prechoice：対話の前の選択
                    body["options"] = [{"id": k, "label": v["phrase"]} for k, v in core.PRECHOICE_VALUES.items()]
                    text, _raw, latency = core.call_model(sim_user.build_choice_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                    values = sim_user.parse_choice(text, body["options"])
                    self.send_json(200, {"values": values, "labels": [core.PRECHOICE_VALUES[v]["phrase"] for v in values], "latencyMs": latency})
                    return
                text, _raw, latency = core.call_model(sim_user.build_payload(body, sim_model(body, core.DIALOGUE_MODEL)))
                self.send_json(200, {"text": sim_user.clean(text), "latencyMs": latency})
            except Exception as exc:  # 開発用なので、理由をそのまま返す
                self.send_json(400, {"error": str(exc)[:300]})
            return
        super().do_POST()

    def do_GET(self) -> None:
        raw = self.path.split("?", 1)[0]
        if raw in ("/", "/aitest"):
            self.send_response(302)
            self.send_header("Location", "/aitest/")
            self.end_headers()
            return
        super().do_GET()


def watch_and_restart() -> None:
    """サーバー側のコードが書き換わったら、同じ引数で起動し直す（--open は二度目から外す）。"""
    import threading, time
    files = sorted((ROOT / "api" / "aitest").glob("*.py")) + [Path(__file__).resolve(), Path(__file__).resolve().with_name("sim_user.py")]
    stamp = lambda: tuple((f.stat().st_mtime_ns, f.stat().st_size) for f in files if f.exists())  # noqa: E731
    first = stamp()

    def loop() -> None:
        while True:
            time.sleep(1.0)
            try:
                changed = stamp() != first
            except OSError:
                continue
            if changed:
                time.sleep(0.5)  # 書き込みの途中で読まないよう少し待つ
                print("コードが変わったので再起動します。", flush=True)
                os.execv(sys.executable, [sys.executable] + [x for x in sys.argv if x != "--open"])

    threading.Thread(target=loop, daemon=True).start()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--open", action="store_true")
    ap.add_argument("--online", action="store_true", help="オンライン版（実際の生成AI）で動かす。鍵が必要")
    a = ap.parse_args()
    import mimetypes
    mimetypes.add_type("text/javascript", ".js")
    server = ThreadingHTTPServer((a.host, a.port), OfflineHandler)
    url = f"http://{a.host}:{a.port}/aitest/"
    url_q485_a = f"{url}?protocol=ab-q485&condition=UI_A"
    url_q485_b = f"{url}?protocol=ab-q485&condition=UI_B"
    url_q483_a = f"{url}?protocol=ab-q483&condition=UI_A"
    url_q483_b = f"{url}?protocol=ab-q483&condition=UI_B"
    if ONLINE:
        keys = "、".join(f"{label} {'あり' if os.environ.get(name, '').strip() else 'なし'}"
                        for label, name in (("OpenAI の鍵", "OPENAI_API_KEY"), ("Claude の鍵", "ANTHROPIC_API_KEY")))
        print(f"オンライン版サーバー：{url}（停止は Ctrl+C）\n  会話AI {core.DIALOGUE_MODEL} / 分析AI {core.ANALYSIS_MODEL}、{keys}")
    else:
        print(f"オフライン実験サーバー：{url}（停止は Ctrl+C）")
    print(f"  [推奨第一候補 Q4→Q8→Q5 | UI_A] {url_q485_a}")
    print(f"  [推奨第一候補 Q4→Q8→Q5 | UI_B] {url_q485_b}")
    print(f"  [強代替候補   Q4→Q8→Q3 | UI_A] {url_q483_a}")
    print(f"  [強代替候補   Q4→Q8→Q3 | UI_B] {url_q483_b}")
    print("  ※ 旧ベースラインは ?protocol=ab-k3&condition=UI_A|UI_B。裸の /aitest/ は開発・確認用です。")
    if ONLINE:
        watch_and_restart()
    if a.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
