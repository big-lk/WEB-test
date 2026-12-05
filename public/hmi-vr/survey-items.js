// 问卷条目定义。pre.html / post.html 都从这里读。
// 成熟量表的条目文字先留占位（text 以「【待填】」开头），只定好编号和量程；条目请从原文或已发表的译本里取。
// 改条目文字时不要改 id：数据文件的列名就是 id。

const fill = (prefix, n, label) => Array.from({ length: n }, (_, i) => ({ id: `${prefix}_${String(i + 1).padStart(2, '0')}`, text: `【待填】${label} 第 ${i + 1} 项` }));

// —— 背景 6 题（自编，全文）——
export const BACKGROUND = {
  id: 'bg', title: '基本情况', type: 'choice',
  items: [
    { id: 'bg_01', text: '年龄段', options: ['18–24', '25–34', '35–44', '45 以上'] },
    { id: 'bg_02', text: '驾照', options: ['没有', '有'], extra: { id: 'bg_02_years', label: '持有年数', showIf: '有' } },
    { id: 'bg_03', text: '过去一年开车频率', options: ['几乎不开', '每月几次', '每周几次', '几乎每天'] },
    { id: 'bg_04', text: '用过辅助驾驶（自适应巡航、车道保持、领航辅助）吗', options: ['没用过', '用过几次', '经常用'] },
    { id: 'bg_05', text: '用过 VR 头显吗', options: ['没用过', '用过几次', '经常用'] },
    { id: 'bg_06', text: '平时坐车时看手机的时间', options: ['几乎不看', '偶尔', '大部分时间'] },
  ],
};

// —— SSQ 晕动问卷（Kennedy 等 1993）：16 项，每项 0–3。前测、后测用同一套条目，id 前缀不同 ——
const SSQ_SCALE = { min: 0, max: 3, labels: ['【待填】0', '【待填】1', '【待填】2', '【待填】3'] };
export const SSQ_PRE = { id: 'ssq_pre', title: '现在的身体感觉', intro: '【待填】SSQ 指导语（前测）', type: 'scale', scale: SSQ_SCALE, items: fill('ssq_pre', 16, 'SSQ') };
export const SSQ_POST = { id: 'ssq_post', title: '现在的身体感觉', intro: '【待填】SSQ 指导语（后测）', type: 'scale', scale: SSQ_SCALE, items: fill('ssq_post', 16, 'SSQ') };

// —— NASA-TLX：六个分量表，每个 0–100（步长 5），不加权 ——
export const TLX = {
  id: 'tlx', title: '刚才这段行驶的负荷', intro: '【待填】NASA-TLX 指导语', type: 'slider',
  scale: { min: 0, max: 100, step: 5, left: '【待填】低端', right: '【待填】高端' },
  items: fill('tlx', 6, 'NASA-TLX 分量表'),
};

// —— van der Laan 可接受性量表（1997）：9 对形容词，5 点（-2 … +2）——
export const VDL = {
  id: 'vdl', title: '对这套系统的评价', intro: '【待填】van der Laan 指导语', type: 'pair',
  scale: { min: -2, max: 2 },
  items: fill('vdl', 9, 'van der Laan 词对').map(it => ({ id: it.id, left: it.text + ' 左端', right: it.text + ' 右端' })),
};

// —— 信任量表（Jian、Bisantz 与 Drury 2000）：12 题，7 点（1–7）——
export const TRUST = {
  id: 'trust', title: '对这套系统的信任', intro: '【待填】信任量表指导语', type: 'scale',
  scale: { min: 1, max: 7, left: '【待填】1 的文字', right: '【待填】7 的文字' },
  items: fill('trust', 12, '信任量表'),
};

// —— 对系统的理解（自编，全文）：4 题，7 点，1 完全不同意 — 7 完全同意 ——
// und_01、und_02 同意 = 误解；und_03、und_04 同意 = 理解正确
export const UNDERSTANDING = {
  id: 'und', title: '对系统的理解', intro: '下面的说法，你同意到什么程度？', type: 'scale',
  scale: { min: 1, max: 7, left: '完全不同意', right: '完全同意' },
  items: [
    { id: 'und_01', text: '没有出现提示的时候，前方基本是安全的。' },
    { id: 'und_02', text: '只要系统开着，停着的车后面有没有人，它都能知道。' },
    { id: 'und_03', text: '系统减速的地方，往往是它自己也看不清的地方。' },
    { id: 'und_04', text: '即使系统没有提示，我也需要自己留意路边。' },
  ],
};

// —— 开车意愿（自编，全文）：前测、后测用完全相同的 4 题，算变化量。7 点 ——
const DRIVE_ITEMS = [
  '如果有机会，我想自己开车。',
  '开车这件事让我觉得有意思。',
  '我对自己判断路上危险的能力有信心。',
  '坐辅助驾驶的车时，我愿意自己留意路况，而不是做别的事。',
];
const AGREE7 = { min: 1, max: 7, left: '完全不同意', right: '完全同意' };
const drive = pre => ({
  id: pre ? 'drv_pre' : 'drv_post', title: pre ? '关于开车，你现在的想法' : '关于开车，你现在的想法（和开始前同样的问题）',
  intro: '下面的说法，你同意到什么程度？', type: 'scale', scale: AGREE7,
  items: DRIVE_ITEMS.map((text, i) => ({ id: `${pre ? 'drv_pre' : 'drv_post'}_${String(i + 1).padStart(2, '0')}`, text })),
});
export const DRIVE_PRE = drive(true), DRIVE_POST = drive(false);

// —— 这次乘车的兴趣（自编，全文）：5 题，7 点。int_05 反向计分 ——
export const INTEREST = {
  id: 'int', title: '刚才这段乘车', intro: '下面的说法，你同意到什么程度？', type: 'scale', scale: AGREE7,
  items: [
    { id: 'int_01', text: '刚才这段乘车让我觉得有意思。' },
    { id: 'int_02', text: '刚才我会好奇下一个地方要注意什么。' },
    { id: 'int_03', text: '刚才我有几次比车先注意到了什么，这让我有点得意。' },
    { id: 'int_04', text: '比起开始的时候，我更知道路上哪些地方值得看。' },
    { id: 'int_05', text: '刚才的大部分时间，我更想看手机而不是看路。' },
  ],
};

// —— 下次想自己开（自编，全文）：4 题，7 点 ——
export const NEXT_DRIVE = {
  id: 'nxt', title: '下次的打算', intro: '下面的说法，你同意到什么程度？', type: 'scale', scale: AGREE7,
  items: [
    { id: 'nxt_01', text: '下次走这样的路，我想自己来开。' },
    { id: 'nxt_02', text: '刚才学到的看路方法，我想在自己开车时用上。' },
    { id: 'nxt_03', text: '刚才的系统让我更想自己开车了。' },
    { id: 'nxt_04', text: '如果再坐一次这辆车，我想试试能不能比它先看到。' },
  ],
};

// —— 注意价值（自编，全文）：「留意路况」这件事对驾驶员值不值。操纵检查用：三组在这里应当拉开 ——
// 后测 6 题问刚才这段（av_06 反向计分）；另有 3 题问一般看法，前测、后测相同，算变化量（第 3 题反向计分）
export const ATTN_VALUE = {
  id: 'av', title: '刚才留意路况这件事', intro: '下面的说法，你同意到什么程度？', type: 'scale', scale: AGREE7,
  items: [
    { id: 'av_01', text: '刚才留意路况，让我有收获。' },
    { id: 'av_02', text: '刚才看路的时候，我发现了一些平时不会注意到的东西。' },
    { id: 'av_03', text: '刚才花在看路上的精力是值得的。' },
    { id: 'av_04', text: '刚才我看路，是因为自己想看，而不是因为被要求。' },
    { id: 'av_05', text: '即使没有任何提示，我也想继续留意路边的情况。' },
    { id: 'av_06', text: '刚才看不看路，对我来说没什么差别。' },
  ],
};
const AV_GENERAL = [
  '坐辅助驾驶的车时，留意路况是值得花精力的事。',
  '坐辅助驾驶的车时，看路能让我发现一些有用的东西。',
  '车自己在开的时候，看路基本是白费力气。',
];
const avg = pre => ({
  id: pre ? 'avg_pre' : 'avg_post', title: pre ? '关于坐车时看路，你现在的想法' : '关于坐车时看路，你现在的想法（和开始前同样的问题）',
  intro: '下面的说法，你同意到什么程度？', type: 'scale', scale: AGREE7,
  items: AV_GENERAL.map((text, i) => ({ id: `${pre ? 'avg_pre' : 'avg_post'}_${String(i + 1).padStart(2, '0')}`, text })),
});
export const AVG_PRE = avg(true), AVG_POST = avg(false);

// —— 选择题（自编）：用「选什么」补充「打几分」。假设性选择，不会真的再来一段 ——
export const CHOICE = {
  id: 'fc', title: '如果还有时间', type: 'choice',
  items: [
    { id: 'fc_01', text: '假设现在还有 5 分钟，可以再走一段同样的路，你会选哪一个？', options: ['到此为止', '再坐一段，让车自己开', '再来一段，这次我自己开'] },
    { id: 'fc_02', text: '如果再坐一段，让车自己开，你会怎么过这 5 分钟？', options: ['主要看手机或中控屏', '偶尔看看路', '主要自己留意路况'] },
  ],
};

// —— 内在动机量表 IMI：兴趣/享受、胜任感两个分量表，7 点。条目数和文字待从原文或译本确认 ——
export const IMI = {
  id: 'imi', title: '对刚才这段行驶的感受', intro: '【待填】IMI 指导语', type: 'scale',
  scale: { min: 1, max: 7, left: '【待填】1 的文字', right: '【待填】7 的文字' },
  items: [...fill('imi_int', 7, 'IMI 兴趣/享受'), ...fill('imi_com', 6, 'IMI 胜任感')],   // 兴趣/享受是主要的；胜任感对应「比车先看到」
};

// —— 说明与同意：文字是草稿，正式使用前请按伦理审查的要求改写 ——
export const CONSENT = {
  title: '参加说明',
  paragraphs: [
    '【待确认】这是一项关于辅助驾驶乘车体验的研究。你将戴上 VR 头显，乘坐一辆自动行驶的车，全程约 22 分钟，前后各有一份问卷，总共约 35 分钟。',
    '【待确认】过程中会记录头部朝向、按键和问卷回答，不录音、不录像，数据只用编号保存，不含姓名。',
    '【待确认】VR 可能引起头晕或不适。任何时候觉得不舒服，都可以摘下头显并退出，不需要说明理由。',
    '【待确认】联系人：＿＿＿＿（＿＿＿＿）',
  ],
  agree: '我已阅读上面的说明，自愿参加。',
};

// —— 精简版用的短题（自编，全文）——
// 身体不适：一题，0–10。代替 16 项的 SSQ；只用来确认能不能继续、事后要不要剔除，不作为研究结果
const sick = pre => ({
  id: pre ? 'sick_pre' : 'sick_post', title: '现在的身体感觉', type: 'scale',
  scale: { min: 0, max: 10, left: '完全没有', right: '非常严重' },
  items: [{ id: pre ? 'sick_pre_01' : 'sick_post_01', text: '现在头晕、恶心或眼睛不舒服的程度' }],
});
export const SICK_PRE = sick(true), SICK_POST = sick(false);
// 对系统的看法：信任、是否明白、负担各一题。代替信任量表 12 题、NASA-TLX 6 题、van der Laan 9 题；这三样只当护栏看
export const SYSTEM = {
  id: 'sys', title: '对这套系统', intro: '下面的说法，你同意到什么程度？', type: 'scale', scale: AGREE7,
  items: [
    { id: 'sys_01', text: '我信任这套辅助驾驶系统。' },
    { id: 'sys_02', text: '车减速或让开的时候，我明白它是为了什么。' },
    { id: 'sys_03', text: '刚才的提示让我觉得累，或者分了心。' },
    { id: 'und_01', text: '没有出现提示的时候，前方基本是安全的。' },
    { id: 'und_04', text: '即使系统没有提示，我也需要自己留意路边。' },
  ],
};

// 精简版（现用）：前测 14 题，后测 30 题。主结果和注意价值的题放在最前，免得被后面的题带着答
export const PRE_SECTIONS = [BACKGROUND, DRIVE_PRE, AVG_PRE, SICK_PRE];
export const POST_SECTIONS = [SICK_POST, CHOICE, ATTN_VALUE, INTEREST, NEXT_DRIVE, DRIVE_POST, AVG_POST, SYSTEM];
// 完整版（备用，成熟量表的条目文字还是占位符，填好之后才能用）：
// export const PRE_SECTIONS = [BACKGROUND, DRIVE_PRE, AVG_PRE, SSQ_PRE];
// export const POST_SECTIONS = [SSQ_POST, CHOICE, ATTN_VALUE, INTEREST, NEXT_DRIVE, DRIVE_POST, AVG_POST, IMI, TLX, VDL, TRUST, UNDERSTANDING];
