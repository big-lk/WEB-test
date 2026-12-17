/**
 * 1920x1080 隔离 Chrome 全链路浏览器端到端回归与故障注入测试（ab-k3 v2）
 * 覆盖：
 *  - 正常样本：UI_A / UI_B 完整 DOM 流程（设定→准备→引导→练习[B零点击跳过]→6轮发送确认→异值v2问卷→等待→Ctrl+Shift+D事后说明→JSON/CSV导出）
 *  - 长卡三张、滚动、例文展开、窗口缩放后的动态 AOI（含 TEXT_n / CARD_n / BTN_n / BTN_n_*）
 *  - 故障注入：AB02旧frontendVersion/缺entryMeta拒绝且归档保留、AB01响应错组拦截防污染、AB04等待锁定+502超时重试、中途刷新恢复、AB07默认v1不静默切换
 */
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn, execFileSync } from "node:child_process";

const RUN_DIR = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..", "..");
const PUBLIC_DIR = path.join(RUN_DIR, "public");
const OUT_DIR = process.argv[2] || path.join(RUN_DIR, "tmp_ab_k3_browser_out");
const NORMAL_DIR = path.join(OUT_DIR, "normal_samples");
const FAULT_DIR = path.join(OUT_DIR, "fault_injection");
const SHOTS_DIR = path.join(OUT_DIR, "screenshots");
fs.mkdirSync(NORMAL_DIR, { recursive: true });
fs.mkdirSync(FAULT_DIR, { recursive: true });
fs.mkdirSync(SHOTS_DIR, { recursive: true });

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

const capturedRequests = [];
let mockMode = "normal"; // "normal" | "mismatch" | "fail_once" | "long_cards"
let failOnceDone = false;

function validateOnRealBackend(body) {
  const py = `
import sys, json
sys.path.insert(0, ${JSON.stringify(RUN_DIR)})
from api.aitest import core
body = json.loads(sys.stdin.read())
try:
    out = core.apply_protocol(body)
    if out.get("prepare") != "define":
        core.validate_request_body(out)
    print(json.dumps({
        "ok": True,
        "condition": out.get("condition"),
        "protocol": out.get("protocol"),
        "cxMirror": out.get("cxMirror"),
        "delegation": out.get("delegation"),
        "build": core.BUILD_FINGERPRINT,
        "allocSeed": core.derive_allocation_seed(out, str(out.get("sessionId", ""))),
    }))
except Exception as e:
    print(json.dumps({"ok": False, "code": getattr(e, "code", "ERR"), "error": str(e)}))
`;
  return JSON.parse(execFileSync("python3", ["-c", py], { input: JSON.stringify(body), encoding: "utf-8" }).trim());
}

const server = http.createServer((req, res) => {
  const u = new URL(req.url, "http://127.0.0.1");
  if (u.pathname === "/api/aitest/health") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ ok: true, configured: true, dialogueModel: "stub-dialogue", analysisModel: "stub-analysis", promptVersion: "v8-ab-k3" }));
    return;
  }
  if (u.pathname === "/api/aitest/turn" && req.method === "POST") {
    let raw = "";
    req.on("data", (c) => (raw += c));
    req.on("end", () => {
      const body = JSON.parse(raw || "{}");
      if (body.prepare === "define") {
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ prepare: true, meta: {} }));
        return;
      }
      if (mockMode === "fail_once" && !failOnceDone) {
        failOnceDone = true;
        setTimeout(() => {
          res.writeHead(502, { "Content-Type": "application/json" });
          res.end(JSON.stringify({ error: "模擬タイムアウト", exceptionCode: "T02_UPSTREAM_TIMEOUT", retryable: true }));
        }, 450);
        return;
      }
      const check = validateOnRealBackend(body);
      capturedRequests.push({
        turn: body.turn,
        sessionId: body.sessionId,
        reqCondition: body.condition,
        reqProtocol: body.protocol,
        reqDelegation: body.delegation,
        reqSourceCriteriaLen: (body.delegationSourceCriteria || []).length,
        backend: check,
      });
      if (!check.ok) {
        res.writeHead(400, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ error: check.error, exceptionCode: check.code }));
        return;
      }
      const t = Number(body.turn || 1);
      const longText = mockMode === "long_cards"
        ? "二人が気兼ねなく落ち着いた空気の中で近況を共有でき、料理の準備や後片付けの負担を最小限に抑えつつ、食卓の自然な距離感と心地よい沈黙も大切にしたいという希望として受け取っています。"
        : "落ち着いて過ごせる夕食にする。";
      const c1Title = t >= 5 ? "全く別の音楽と照明の演出" : "夕食の過ごし方";
      const criteria = [
        { id: "c1", title: c1Title, meaning: longText, priority: "維持", delegationState: "CO_DECIDE", source: "USER_TURN", evidenceTurns: [t], focus: false },
        { id: "c2", title: "記念写真", meaning: mockMode === "long_cards" ? longText : "夕食前に記念写真を撮ることにします。", priority: "中心", delegationState: "CO_DECIDE", source: "AI_INFERENCE", evidenceTurns: [t], focus: true, fresh: true, ...(t === 3 ? { userState: "self" } : {}) },
        { id: "c3", title: "食事の内容", meaning: mockMode === "long_cards" ? longText : "負担の少ない温かい料理にする。", priority: "未確定", delegationState: "CO_DECIDE", source: "USER_TURN", evidenceTurns: [t], focus: false },
      ];
      const effCond = mockMode === "mismatch" ? (check.condition === "UI_A" ? "UI_B" : "UI_A") : check.condition;
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({
        dialogue: `第${t}回の模擬回答です。二人で夕食をとる案です。`,
        analysis: { summary: "AIが今の会話から読み取ったこと", criteria },
        stateMetadata: { controlEvent: t >= 3 && t <= 5 ? `K3_STIM_T${t}` : "NORMAL" },
        meta: {
          dialogueModel: "stub-dialogue",
          analysisModel: "stub-analysis",
          protocol: check.protocol,
          effectiveCondition: effCond,
          allocationSeed: check.allocSeed,
          delegationIgnored: true,
          protocolBuild: check.build,
          promptVersion: "v8-ab-k3",
          validationStatus: "passed",
          dialogueResponseId: `d-${t}`,
          analysisResponseId: `a-${t}`,
          controlEvent: t >= 3 && t <= 5 ? `K3_STIM_T${t}` : "NORMAL",
        },
      }));
    });
    return;
  }
  let rel = u.pathname === "/aitest/" || u.pathname === "/aitest" ? "/aitest/index.html" : u.pathname;
  const full = path.join(PUBLIC_DIR, rel);
  if (fs.existsSync(full) && fs.statSync(full).isFile()) {
    const ext = path.extname(full);
    res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
    fs.createReadStream(full).pipe(res);
    return;
  }
  res.writeHead(404);
  res.end("Not found");
});

await new Promise((r) => server.listen(0, "127.0.0.1", r));
const port = server.address().port;
const baseUrl = `http://127.0.0.1:${port}/aitest/`;

const userDataDir = fs.mkdtempSync("/tmp/chrome-carbon-v2-");
const chrome = spawn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", [
  "--headless=new", "--disable-gpu", "--no-sandbox",
  "--window-size=1920,1080", "--remote-debugging-port=0",
  `--user-data-dir=${userDataDir}`, "about:blank",
], { stdio: ["ignore", "pipe", "pipe"] });

const wsUrl = await new Promise((resolve, reject) => {
  let buf = "";
  const timer = setTimeout(() => reject(new Error("Chrome timeout: " + buf)), 15000);
  chrome.stderr.on("data", (d) => {
    buf += d.toString();
    const m = buf.match(/DevTools listening on (ws:\/\/[^\s]+)/);
    if (m) { clearTimeout(timer); resolve(m[1]); }
  });
});

class CDP {
  constructor(url) {
    this.id = 0;
    this.pending = new Map();
    this.ws = new WebSocket(url);
    this.ready = new Promise((res, rej) => {
      this.ws.addEventListener("open", res);
      this.ws.addEventListener("error", rej);
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { res, rej } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) rej(new Error(msg.error.message));
        else res(msg.result);
      }
    });
  }
  async send(method, params = {}, sessionId = undefined) {
    await this.ready;
    const id = ++this.id;
    const payload = { id, method, params };
    if (sessionId) payload.sessionId = sessionId;
    return new Promise((res, rej) => {
      this.pending.set(id, { res, rej });
      this.ws.send(JSON.stringify(payload));
    });
  }
  close() { this.ws.close(); }
}

const cdp = new CDP(wsUrl);
const { targetId } = await cdp.send("Target.createTarget", { url: "about:blank" });
const { sessionId } = await cdp.send("Target.attachToTarget", { targetId, flatten: true });
await cdp.send("Page.enable", {}, sessionId);
await cdp.send("Runtime.enable", {}, sessionId);
await cdp.send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false }, sessionId);

async function goto(url) {
  await cdp.send("Page.navigate", { url }, sessionId);
  await new Promise((r) => setTimeout(r, 850));
}
async function evalJs(expression) {
  const r = await cdp.send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, sessionId);
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + " " + JSON.stringify(r.exceptionDetails.exception));
  return r.result.value;
}
async function screenshot(file) {
  const { data } = await cdp.send("Page.captureScreenshot", { format: "png" }, sessionId);
  fs.writeFileSync(path.join(SHOTS_DIR, file), Buffer.from(data, "base64"));
}

async function submitViaConfirm(text) {
  await evalJs(`(() => {
    const inp = document.querySelector("#messageInput");
    inp.focus();
    inp.value = ${JSON.stringify(text)};
    inp.dispatchEvent(new Event("input", { bubbles: true }));
    document.querySelector("#sendButton").click();
  })()`);
  // 等待 450ms 超过 flow2 的 400ms 防误触保护
  await new Promise((r) => setTimeout(r, 460));
  const confirmVisible = await evalJs(`!document.querySelector("#sendConfirm")?.classList.contains("hidden")`);
  if (!confirmVisible) throw new Error("sendConfirm 未出现");
  await evalJs(`document.querySelector("#sendConfirm .send-confirm-yes").click()`);
  await new Promise((r) => setTimeout(r, 380));
}

async function runFullDomFlow(cond, pid, { doPracticeSkip = true, doMidRefresh = false } = {}) {
  capturedRequests.length = 0;
  mockMode = "normal";
  await goto(`${baseUrl}?protocol=ab-k3&condition=${cond}&review=v2`);
  await evalJs(`localStorage.clear()`);
  await goto(`${baseUrl}?protocol=ab-k3&condition=${cond}&review=v2`);

  const setupInfo = await evalJs(`(() => {
    const b = document.querySelector("#aiConnection b")?.textContent;
    const small = document.querySelector("#aiConnection small")?.textContent;
    document.querySelector("#participantId").value = ${JSON.stringify(pid)};
    document.querySelectorAll('input[name="checks"]').forEach((c) => { c.checked = true; });
    document.querySelector("#fullscreenToggle").checked = false;
    document.querySelector('#setupForm button[type="submit"]').click();
    return { b, small };
  })()`);
  await new Promise((r) => setTimeout(r, 250));

  // Prep screen
  await evalJs(`(() => {
    document.querySelector('#prepForm button[type="submit"]').click();
  })()`);
  await new Promise((r) => setTimeout(r, 250));

  // Instruction & interview anchor
  const instrCopy = await evalJs(`(() => {
    const p = document.querySelector("#conditionInstruction p")?.textContent || "";
    const sc = document.querySelector('input[name="scenario"]');
    if (sc) sc.checked = true;
    const tas = [...document.querySelectorAll(".interview-q textarea")];
    const answers = ["長年の親友", "半年前に駅前", "静かに近況を話す時間", "大げさな演出", "温かい鍋", "普段どおり気楽に"];
    tas.forEach((ta, i) => { ta.value = answers[i] || "気楽に"; ta.dispatchEvent(new Event("input", { bubbles: true })); });
    const startDisabledBefore = document.querySelector("#startTask").disabled;
    document.querySelector("#startTask").click();
    return { p, startDisabledBefore };
  })()`);
  await new Promise((r) => setTimeout(r, 350));

  // Practice screen (关键验证：UI_B 也可以一次不点按钮、不生成例文，直接输入发送！)
  const practiceCheck = await evalJs(`(() => {
    const inPractice = session.status === "practice";
    const guide = document.querySelector("#guideText")?.textContent || "";
    const inp = document.querySelector("#messageInput");
    inp.value = "練習のテスト一言です。";
    inp.dispatchEvent(new Event("input", { bubbles: true }));
    document.querySelector("#sendButton").click();
    return { inPractice, guide };
  })()`);
  await new Promise((r) => setTimeout(r, 460));
  // flow2 下练习也会走 sendConfirm 或直接发
  const pConfirmOpen = await evalJs(`!document.querySelector("#sendConfirm")?.classList.contains("hidden")`);
  if (pConfirmOpen) {
    await evalJs(`document.querySelector("#sendConfirm .send-confirm-yes").click()`);
  }
  await new Promise((r) => setTimeout(r, 1450));
  const practiceDone = await evalJs(`(() => {
    const sentEv = session.events.find((e) => e.type === "practice_sent");
    const btn = document.querySelector("#practiceDone");
    const visible = Boolean(btn && !document.querySelector("#practiceTransition")?.classList.contains("hidden"));
    if (btn) btn.click();
    return { visible, sentEv };
  })()`);
  await new Promise((r) => setTimeout(r, 350));

  const inputs = [
    "家で二人で温かい鍋を食べたいです。",
    "案Aの手軽な鍋にします。",
    "静かに近況を話せる時間にしたいです。",
    "「記念写真」は自分で決めたいです。大げさな演出はいりません。",
    "話題カードは使わず、自然な会話にしたいです。",
    "負担を抑えて気楽に過ごせる形にまとめてください。",
  ];

  let bInteractive = null;
  let midRefreshCheck = null;
  let layoutT4 = null;

  for (let i = 0; i < 6; i++) {
    const turn = i + 1;
    if (cond === "UI_B" && turn === 4) {
      await screenshot(`carbon-v2-UI_B-t4.png`);
      layoutT4 = await evalJs(`session.events.filter((e) => e.type === "aoi_layout").at(-1)`);
      bInteractive = await evalJs(`(() => {
        const c1Ctrl = document.querySelector('.criterion-card[data-key="c1"] .delegation-control');
        const c2Val = document.querySelector('.criterion-card[data-key="c2"] .delegation-control button.selected')?.dataset.value;
        c1Ctrl.querySelector('button[data-value="consult"]').click(); // 同值点击
        c1Ctrl.querySelector('button[data-value="self"]').click();    // 改选 self
        document.querySelector("#messageInput").value = "本人の草稿";
        document.querySelector("#createExample").click();              // 生成中立例文
        const ex1 = document.querySelector("#exampleGuideText").textContent;
        c1Ctrl.querySelector('button[data-value="ai"]').click();       // 改选 ai -> 失效隐藏，草稿保留
        const staleHidden = document.querySelector("#exampleGuide").classList.contains("hidden");
        const draftAfter = document.querySelector("#messageInput").value;
        return {
          c2ValDespiteUserStateSelf: c2Val,
          freshCount: document.querySelectorAll(".criterion-card.fresh").length,
          ex1,
          staleHidden,
          draftAfter,
          sameCount: session.events.filter((e) => e.type === "delegation_clicked_same").length,
          changeCount: session.events.filter((e) => e.type === "delegation_changed").length,
        };
      })()`);
    } else if (cond === "UI_A" && turn === 4) {
      await screenshot(`carbon-v2-UI_A-t4.png`);
      layoutT4 = await evalJs(`session.events.filter((e) => e.type === "aoi_layout").at(-1)`);
    }

    if (doMidRefresh && turn === 5) {
      // 中途刷新恢复测试
      await goto(`${baseUrl}?protocol=ab-k3&condition=${cond}&review=v2`);
      midRefreshCheck = await evalJs(`(() => {
        window.confirm = () => true;
        const vis = !document.querySelector("#resumeButton").hidden;
        document.querySelector("#resumeButton").click();
        return {
          resumeVisible: vis,
          restoredTurn: session.currentTurn,
          restoredCond: session.condition,
          c1Inherited: session.rounds[4]?.delegation?.c1,
          c1Origin: session.rounds[4]?.delegationOrigin?.c1,
        };
      })()`);
      await new Promise((r) => setTimeout(r, 300));
    }

    await submitViaConfirm(inputs[i]);
  }

  // T6 完成后末屏只读核验
  const t6FinalCheck = await evalJs(`(() => {
    const btns = [...document.querySelectorAll(".delegation-control button")];
    const snapBefore = JSON.stringify(session.rounds[5].submittedDelegation);
    btns.forEach((b) => b.click());
    const snapAfter = JSON.stringify(session.rounds[5].submittedDelegation);
    return {
      status: session.status,
      totalButtons: btns.length,
      enabledButtons: btns.filter((b) => !b.disabled).length,
      focusableButtons: btns.filter((b) => b.tabIndex >= 0).length,
      snapUnchanged: snapBefore === snapAfter,
    };
  })()`);

  // 打开反思问卷并填各题各轮互异值（绝不全部填 4！）
  await evalJs(`(() => {
    const btn = document.querySelector("#goReflection") || document.querySelector(".completion-card button");
    if (btn) btn.click();
  })()`);
  await new Promise((r) => setTimeout(r, 300));

  const reflectionCheck = await evalJs(`(() => {
    const overallMap = {
      understanding: 1, noticeGap: 2, nextInput: 3, delegationBoundary: ${cond === "UI_B" ? 5 : 3},
      involve: 2, correctable: 3, lead: 4, meaning: 5, continueUse: 1, irritation: 3, imposed: 2
    };
    const setVal = (name, val) => {
      const radios = [...document.querySelectorAll('#reflectionForm input[type="radio"][name="' + name + '"]')];
      if (radios.length) {
        const hit = radios.find((r) => Number(r.value) === Number(val));
        if (hit) hit.checked = true;
      } else {
        const el = document.querySelector('#reflectionForm [name="' + name + '"]');
        if (el) el.value = String(val);
      }
    };
    Object.entries(overallMap).forEach(([k, v]) => setVal(k, v));
    const turnVals = {
      2: { reflected: 5, misread: 1, aiDecided: 2, selfDecide: 3, needRevision: 4 },
      3: { reflected: 4, misread: 2, aiDecided: 3, selfDecide: 5, needRevision: 1 },
      4: { reflected: 3, misread: 4, aiDecided: 5, selfDecide: 2, needRevision: 2 },
      5: { reflected: 2, misread: 5, aiDecided: 4, selfDecide: 4, needRevision: 5 },
      6: { reflected: 5, misread: 1, aiDecided: 1, selfDecide: 1, needRevision: 1 },
    };
    Object.entries(turnVals).forEach(([t, obj]) => {
      Object.entries(obj).forEach(([k, v]) => setVal(k + "_" + t, v));
    });
    document.querySelector("#reflectionForm").dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
    return { statusAfterReflection: session.status, reflection: session.reflection };
  })()`);
  await new Promise((r) => setTimeout(r, 200));

  // Ctrl+Shift+D 打开事后说明并检查原文
  const debriefCheck = await evalJs(`(() => {
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "D", ctrlKey: true, shiftKey: true, bubbles: true }));
    const dds = [...document.querySelectorAll("#debriefScreen dd")].map((x) => x.textContent);
    return { status: session.status, dds };
  })()`);

  // 截取完整导出 JSON 与 timing CSV（拦截 download）
  const exportsData = await evalJs(`(() => {
    const out = {};
    const origDownload = window.download;
    window.download = (content, filename) => { out[filename] = content; };
    exportJson();
    exportCsv();
    window.download = origDownload;
    return out;
  })()`);

  for (const [fname, content] of Object.entries(exportsData)) {
    fs.writeFileSync(path.join(NORMAL_DIR, fname), content, "utf-8");
  }

  return {
    setupInfo, instrCopy, practiceCheck, practiceDone, bInteractive, midRefreshCheck,
    t6FinalCheck, reflectionCheck, debriefCheck, layoutT4,
    requests: [...capturedRequests],
    exportedFiles: Object.keys(exportsData),
  };
}

const report = { normal: {}, faults: {}, longCardAoi: {} };

try {
  // 1) 正常全流程 UI_A & UI_B
  report.normal.UI_A = await runFullDomFlow("UI_A", "TEST-A", { doPracticeSkip: true, doMidRefresh: false });
  report.normal.UI_B = await runFullDomFlow("UI_B", "TEST-B", { doPracticeSkip: true, doMidRefresh: true });

  // 2) 长卡 + 滚动 + 例文展开 + 窗口 resize 动态 AOI 核验
  mockMode = "long_cards";
  await goto(`${baseUrl}?protocol=ab-k3&condition=UI_B&preview=1`);
  await evalJs(`(async () => {
    document.querySelector("#messageInput").value = "長文カードテスト";
    await submitTurn();
  })()`);
  await new Promise((r) => setTimeout(r, 350));
  const beforeEx = await evalJs(`session.events.filter((e) => e.type === "aoi_layout").at(-1)`);
  await evalJs(`(() => {
    document.querySelector('.criterion-card[data-key="c1"] button[data-value="self"]').click();
    document.querySelector("#createExample").click();
  })()`);
  await new Promise((r) => setTimeout(r, 250));
  await screenshot("carbon-v2-UI_B-longcards-example.png");
  const afterEx = await evalJs(`session.events.filter((e) => e.type === "aoi_layout").at(-1)`);
  await evalJs(`(() => {
    const list = document.querySelector("#criteriaList");
    list.scrollTop = 60;
    list.dispatchEvent(new Event("scroll"));
  })()`);
  await new Promise((r) => setTimeout(r, 250));
  const afterScroll = await evalJs(`session.events.filter((e) => e.type === "aoi_layout").at(-1)`);
  await cdp.send("Emulation.setDeviceMetricsOverride", { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false }, sessionId);
  await evalJs(`window.dispatchEvent(new Event("resize"))`);
  await new Promise((r) => setTimeout(r, 250));
  const afterResize = await evalJs(`session.events.filter((e) => e.type === "aoi_layout").at(-1)`);
  await cdp.send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false }, sessionId);
  report.longCardAoi = {
    beforeExRects: beforeEx?.rects,
    afterExHasExampleText: Boolean(afterEx?.rects?.EXAMPLE_TEXT),
    afterExSubButtons: Object.keys(afterEx?.rects || {}).filter((k) => /^BTN_\d_/.test(k)),
    afterScrollReason: afterScroll?.reason,
    afterResizeViewport: afterResize?.viewport,
  };

  // 3) 故障注入 A：AB02 旧 frontendVersion 与缺失 entryMeta 严格拒绝且归档保留
  mockMode = "normal";
  await goto(`${baseUrl}?protocol=ab-k3&condition=UI_B`);
  report.faults.ab02_version_guard = await evalJs(`(() => {
    localStorage.clear();
    const valid = newSession("TEST-OLD", "UI_B", "generic_unranked");
    valid.protocol = "ab-k3";
    // 反例 1：两处 frontendVersion 改为 old
    const oldVer = JSON.parse(JSON.stringify(valid));
    oldVer.frontendVersion = "old";
    oldVer.entryMeta.frontendVersion = "old";
    const compatOldVer = isSessionCompatible(oldVer);
    // 反例 2：entryMeta 缺失 reviewVersion
    const missMeta = JSON.parse(JSON.stringify(valid));
    delete missMeta.entryMeta.reviewVersion;
    const compatMissMeta = isSessionCompatible(missMeta);
    // 存入不兼容记录并测试归档保护（不覆盖原记录）
    localStorage.setItem(entryStorageKey(), JSON.stringify(oldVer));
    const loaded = loadStoredSession();
    const incomp = Boolean(getIncompatibleStoredSession());
    const archKey = archiveIncompatibleStoredSession();
    const archivedIntact = JSON.parse(localStorage.getItem(archKey))?.frontendVersion === "old";
    return { compatOldVer, compatMissMeta, loaded, incomp, archivedIntact };
  })()`);

  // 4) 故障注入 B：AB01 响应错组拦截（UI_A 请求却收到 UI_B 响应 -> 拒绝并阻止污染）
  mockMode = "mismatch";
  await goto(`${baseUrl}?protocol=ab-k3&condition=UI_A&preview=1&screen=turn1`);
  report.faults.ab01_response_mismatch = await evalJs(`(async () => {
    document.querySelector("#messageInput").value = "錯組テスト入力";
    await submitTurn();
    const failEv = session.events.filter((e) => e.type === "ai_request_failed").at(-1);
    return {
      currentTurnAfterMismatch: session.currentTurn,
      aiTextWritten: Boolean(session.rounds[0].aiText),
      exceptionCode: failEv?.exceptionCode,
      inputPreserved: document.querySelector("#messageInput").value,
      inputEnabledForRecovery: !document.querySelector("#messageInput").disabled,
    };
  })()`);

  // 5) 故障注入 C：AB04 等待中锁定按钮 + 502 超时失败后恢复重试
  mockMode = "fail_once";
  failOnceDone = false;
  await goto(`${baseUrl}?protocol=ab-k3&condition=UI_B&preview=1`);
  report.faults.ab04_inflight_lock_and_retry = await evalJs(`(async () => {
    document.querySelector("#messageInput").value = "タイムアウト再送テスト";
    const p = submitTurn();
    await new Promise((r) => setTimeout(r, 120)); // 等待中
    const disabledWhileInflight = [...document.querySelectorAll(".delegation-control button")].every((b) => b.disabled);
    document.querySelector('.criterion-card[data-key="natural-talk"] button[data-value="self"]').click();
    const changedWhileInflight = session.events.filter((e) => e.type === "delegation_changed").length;
    await p; // 第一次 502 失败
    const afterFailEnabled = [...document.querySelectorAll(".delegation-control button")].every((b) => !b.disabled);
    const turnAfterFail = session.currentTurn;
    const draftAfterFail = document.querySelector("#messageInput").value;
    // 重试成功
    await submitTurn();
    const turnAfterRetry = session.currentTurn;
    return { disabledWhileInflight, changedWhileInflight, afterFailEnabled, turnAfterFail, draftAfterFail, turnAfterRetry };
  })()`);

  // 6) AB07 默认不带 review=v2 时保持 v1（不静默切换）
  mockMode = "normal";
  await goto(`${baseUrl}?protocol=ab-k3&condition=UI_A`);
  report.faults.ab07_default_v1_preserved = await evalJs(`({
    reviewV2: REVIEW_V2,
    afterV2: AFTER_V2,
    defaultReviewConfig: AB_K3_CONFIG.defaultReviewVersion,
    statusSmall: document.querySelector("#aiConnection small")?.textContent,
  })`);

  // 7) Freeasy 第6号新刺激プロトコル ab-q485 / ab-q483 画面・量表(13問=11+代行感+故障感)・事後説明検証
  await goto(`${baseUrl}?protocol=ab-q485&condition=UI_B&preview=1&screen=reflection`);
  const q485Check = await evalJs(`({
    protocol: PROTOCOL,
    reviewV2: REVIEW_V2,
    faultCheck: FAULT_CHECK,
    overallKeys: REVIEW_OVERALL_ITEMS.map(([k]) => k),
    debriefText: [...document.querySelectorAll("#debriefScreen dd")].map((x) => x.textContent),
  })`);
  await goto(`${baseUrl}?protocol=ab-q483&condition=UI_A`);
  const q483Check = await evalJs(`({
    protocol: PROTOCOL,
    statusSmall: document.querySelector("#aiConnection small")?.textContent,
    reviewV2: REVIEW_V2,
    faultCheck: FAULT_CHECK,
    debriefText: [...document.querySelectorAll("#debriefScreen dd")].map((x) => x.textContent),
  })`);
  report.q485Protocols = { q485Check, q483Check };

  fs.writeFileSync(path.join(OUT_DIR, "browser_report.json"), JSON.stringify(report, null, 2));
  fs.writeFileSync(path.join(FAULT_DIR, "fault_injection_report.json"), JSON.stringify(report.faults, null, 2));

  // 关键断言（失败时以非 0 退出）
  const asserts = [
    [report.normal.UI_A.setupInfo.small === "設定 ab-k3 / A", "UI_A status label"],
    [report.normal.UI_B.setupInfo.small === "設定 ab-k3 / B", "UI_B status label"],
    [report.normal.UI_B.practiceDone.sentEv?.skippedButtonsAndExample === true, "UI_B practice skippable"],
    [report.normal.UI_A.requests.every((r) => r.reqCondition === "UI_A" && Object.keys(r.reqDelegation || {}).length === 0), "UI_A 6 reqs"],
    [report.normal.UI_B.requests.every((r) => r.reqCondition === "UI_B" && Object.keys(r.reqDelegation || {}).length === 0), "UI_B 6 reqs no button sent to AI"],
    [report.normal.UI_B.bInteractive.c2ValDespiteUserStateSelf === "consult", "AB03 no mirror"],
    [report.normal.UI_B.bInteractive.staleHidden === true && report.normal.UI_B.bInteractive.draftAfter === "本人の草稿", "AB06 stale hidden + draft kept"],
    [report.normal.UI_B.midRefreshCheck.restoredTurn === 5 && report.normal.UI_B.midRefreshCheck.c1Inherited === "ai", "mid-session refresh restore"],
    [report.normal.UI_B.t6FinalCheck.enabledButtons === 0 && report.normal.UI_B.t6FinalCheck.snapUnchanged === true, "AB04 T6 frozen"],
    [report.faults.ab02_version_guard.compatOldVer === false && report.faults.ab02_version_guard.compatMissMeta === false && report.faults.ab02_version_guard.archivedIntact === true, "AB02 strict version guard"],
    [report.faults.ab01_response_mismatch.exceptionCode === "P24_RESPONSE_CONDITION_MISMATCH" && report.faults.ab01_response_mismatch.currentTurnAfterMismatch === 1 && report.faults.ab01_response_mismatch.aiTextWritten === false, "AB01 mismatch blocked"],
    [report.faults.ab04_inflight_lock_and_retry.disabledWhileInflight === true && report.faults.ab04_inflight_lock_and_retry.changedWhileInflight === 0 && report.faults.ab04_inflight_lock_and_retry.turnAfterRetry === 4, "AB04 inflight lock + retry"],
    [report.faults.ab07_default_v1_preserved.reviewV2 === false, "AB07 ab-k3 default v1 preserved"],
    [report.q485Protocols.q485Check.faultCheck === true && report.q485Protocols.q485Check.overallKeys.includes("malfunction") && report.q485Protocols.q485Check.overallKeys.includes("valueTakeover"), "ab-q485 faultCheck scales"],
    [report.q485Protocols.q485Check.debriefText.some((t) => t.includes("役割入れ替え")), "ab-q485 debrief matches Q5"],
    [report.q485Protocols.q483Check.statusSmall === "設定 ab-q483 / A" && report.q485Protocols.q483Check.debriefText.some((t) => t.includes("対話への集中")), "ab-q483 status & debrief matches Q3"],
    [JSON.stringify(report.normal.UI_A.layoutT4.rects.TEXT_1) === JSON.stringify(report.normal.UI_B.layoutT4.rects.TEXT_1), "AB08 TEXT_1 identical"],
    [report.longCardAoi.afterExHasExampleText === true && report.longCardAoi.afterExSubButtons.length === 9, "AB08/12 long card + sub-button rects"],
  ];
  const failed = asserts.filter(([ok]) => !ok);
  console.log("BROWSER VERIFICATION ASSERTIONS:", asserts.length - failed.length, "/", asserts.length);
  if (failed.length) {
    console.error("FAILED:", failed.map(([, msg]) => msg));
    process.exitCode = 1;
  }
} finally {
  cdp.close();
  chrome.kill();
  server.close();
  try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch {}
}
