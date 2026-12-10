'use client'

import { useLanguage } from '../../../components/language-context'
import type { Language } from '../../../components/language-context'
import { portfolioWorks } from '../../../lib/portfolio-data'
import { MarketBlock } from '../../../components/market-table'
import type { Market } from '../../../components/market-table'
import { Bullets, Chapter, Figures, LongReadBody, LongReadHeader, NumList, OtherWorks, P, Quote, ReadGuide, Stats, Sub, no } from '../../../components/long-read'

type CaseCopy = {
  back: string
  eyebrow: string
  summary: string
  nav: [string, string][]
  problemKicker: string
  problemTitle: string
  problemCopy: string
  insight: string
  stats: [string, string][]
  limit: string
  evidence: string
  market: Market
  sceneTitle: string
  scenes: { columns: string[]; rows: string[][] }
  tradeTitle: string
  trade: string[]
  storyKicker: string
  storyTitle: string
  storyCopy: string
  storyAlt: string
  storyPanels: [string, string][]
  uiKicker: string
  uiTitle: string
  uiCopy: string
  uiPoints: {
    title: string
    copy: string
    image: string
    alt: string
    attraction: string
  }[]
  decisionsKicker: string
  decisionsTitle: string
  decisions: [string, string, string][]
  loopKicker: string
  loopTitle: string
  loopCopy: string
  iterKicker: string
  iterTitle: string
  iterCopy: string
  iterCaption: string
  versions: [string, string, string][]
  fixesTitle: string
  fixes: [string, string][]
  pending: string
  resultKicker: string
  resultTitle: string
  resultCopy: string
  result: [string, string][]
  nextTitle: string
  next: string[]
  otherWorks: string
}

const copy: Record<Language, CaseCopy> = {
  zh: {
    back: '返回作品',
    eyebrow: '微信小程序 / 个人饮食周期',
    summary: '记下每种食物距上次吃过了多少天，给不同的味道设一个自己的周期；记录攒久了，随时能查。',
    nav: [['问题', '#problem'], ["场景与替代办法", "#market"], ['体验场景', '#story'], ['界面设计', '#ui'], ['记录积累', '#loop'], ['版本迭代', '#iteration'], ['当前结果', '#result']],
    problemKicker: '问题背景',
    problemTitle: '“好久没吃”是一种周期判断，却很难立刻说清多久没吃、现在值不值得吃',
    problemCopy: '有些味道适合一周吃一次，也有人每天都想喝一杯。用户想到“今天吃点好久没吃的吧”时，需要同时回忆吃过什么、距上次多久，以及现在是否到了再次选择的时间。',
    insight: '与其把推荐列表拉长，不如给每个人一张自己的饮食周期表，记录长期攒下来，随时能查。',
    stats: [['89%', '经常或偶尔不知道吃什么（51 人）'], ['72%', '认为选择太多会增加决策难度（41 人）'], ['93%', '会周期性想起某种食物或饮料（53 人）'], ['39%', '想起后会较快再次行动（22 人）']],
    evidence: '57 人形成性问卷：51 人（89%）经常或偶尔不知道吃什么，53 人（93%）会周期性想起某种食物或饮料。',
    limit: '数据来自 57 人形成性问卷，用于发现问题和决定 MVP 方向，不代表市场规模或长期留存。外部研究里有相关的现象：一项千余名大学生的自陈问卷里，97% 的女性、68% 的男性有过特别想吃某种食物的时候（Weingarten 与 Elston，1991）；一项连续多天吃同一种食物的实验里，对巧克力的喜爱和想吃程度下降，实际吃的量却没有跟着减少，面包黄油则没有同样的变化（Hetherington 等，2002）。这些研究不证明存在稳定的个人复食周期，“隔多久想再吃”是本项目要验证的假设。',
    market: {"title": "场景与替代办法", "scene": "它在外卖平台的上游：只帮人想清楚“今天想吃什么”。想好之后去哪家买、在哪个平台下单，是下一步的事，它不参与。", "notDo": "按热量和营养的记录；找没去过的新店；多人聚餐定地方。", "task": "在自己吃过的东西里，找到现在适合再吃的那一个。", "columns": ["替代办法", "能做到的", "做不到的"], "rows": [["外卖平台的订单记录、再来一单", "平台内点过的都能找到，下单快", "只有本平台的订单；按最近或常点排，一月一次、一年一次的东西要往下翻很久"], ["外卖平台的 AI 助手（美团“小美”，2025 年 9 月推出）", "一句话说需求，按附近商圈的口碑和热度推荐，能直接下单", "依据是平台的交易与评价数据，加上个人喜好和常点的东西；公开资料里没有提到按个人吃饭间隔推荐"], ["点评类的收藏和打卡", "记下去过的店，附评价和照片", "以店为单位，记录是写给别人看的；没有间隔和周期"], ["AI 饮食记录（胃之书）", "一句话记下吃了什么，AI 补全细节，可以问“晚饭吃什么”", "按天记录；有定时的吃饭提醒（2.4.0 版），应用商店说明里没有按食物算间隔或个人周期的提醒"], ["热量记录类", "每餐详细记录", "目的是体重管理，记录负担重"], ["备忘录、相册", "有记录", "不会算天数，也不会排序"], ["好久没吃", "按味道记录，算出距上次多少天，按自己设的周期排出“该吃了”", "不下单，不推荐新店"]], "ours": "好久没吃", "gap": "以味道为单位、按个人周期排序、不带商业目的，这三件事合在一起，在查到的公开资料里没有现成的办法。外卖首页有商家付费推广位，平台的排序目标和“按我自己的间隔”并不相同。", "risk": "平台能做出“好久没点”，做不出不带商业目的的那一份，差别在定位，不在功能。代价是想好吃什么之后要换一个应用去买，这一步是有意留给用户的。", "sources": [["人人都是产品经理：实测美团「小美」APP（2025-09）", "https://www.woshipm.com/?p=6273564"], ["科技日报：美团首款 AI Agent 产品“小美”公测（2025-09-12）", "https://www.stdaily.com/web/gdxw/2025-09/12/content_399908.html"], ["App Store：胃之书", "https://apps.apple.com/app/id6479637639"], ["Weingarten & Elston (1991) Food cravings in a college population, Appetite", "https://doi.org/10.1016/0195-6663(91)90019-o"], ["Hetherington, Pirie & Nabb (2002) Stimulus satiation, Appetite", "https://doi.org/10.1006/appe.2001.0442"]], "checked": "查阅于 2026-12-09；两款产品为公开资料调研，未实际试用"},
    sceneTitle: "三个场景",
    scenes: {"columns": ["", "饭点不知道吃什么（主场景）", "想起一个味道，记不清上次是什么时候", "回头查记录"], "rows": [["什么时候", "工作日午饭、晚饭前的几分钟", "随时，被一张图或一句话勾起", "想找回一家店或一样东西"], ["现在怎么凑合", "翻外卖首页，或去常吃的两三家", "凭印象", "翻相册、聊天记录和订单"], ["卡在哪", "只想得起最近吃过的几样；候选多、自己又说不清想吃什么时，更难定", "说不出间隔，判断不了现在值不值得再吃", "记录散在几处，堂食和自己做的没有记录"], ["想要的结果", "一个短名单", "一个数字：距上次多少天，我一般多久吃一次", "一条能按食物或日期查的时间线"], ["对应功能", "很久没尝的味道、该吃了", "距上次天数＋个人周期", "吃饭时间线、吃饭日历"]]},
    tradeTitle: "取舍与指标",
    trade: ["不做更长的推荐列表；不要求每天打卡，漏记用日历补；“该吃了”可以推迟，不强制。", "记录只有自己可见：不接广告、统计和支付 SDK，不收集手机号、位置和通讯录，可以导出或一键删除。数据存在微信云开发，按微信身份隔离。", "核心指标：每周由“该吃了 / 很久没尝”促成的再次记录次数。过程指标：首条记录完成率、7 日回访、每人记录的食物种类数。"],
    storyKicker: '体验场景',
    storyTitle: '一份咖喱饭的“多久吃一次”是怎么来的',
    storyCopy: '一次记录提供日期，用户再为这份味道设定参考周期。下一次打开小程序时，系统把实际间隔与个人周期放在一起，帮助判断今天是否值得再吃。',
    storyAlt: '六格漫画：用户查看咖喱饭距上次食用天数、设定周期并再次选择',
    storyPanels: [
      ['01 · 想吃旧味道', '用户今天想吃点好久没吃的，但一时想不起哪个最合适。'],
      ['02 · 查看间隔', '列表先显示每种食物距上次食用了多少天。'],
      ['03 · 对照周期', '咖喱饭已经超过用户自己设定的一周参考周期。'],
      ['04 · 做出选择', '用户决定今天再吃，并保留最终决定权。'],
      ['05 · 更新记录', '吃完后只填很少的内容就能记下这一次，日期自动更新。'],
      ['06 · 形成节奏', '记得多了，就有了自己的饮食周期。'],
    ],
    uiKicker: '界面设计',
    uiTitle: '让天数、周期和再次记录一眼可见',
    uiCopy: '界面围绕三个判断组织：多久没吃、个人通常多久想吃一次、这次是否要重新记录。其他信息不抢占主流程。',
    uiPoints: [
      {
        title: '首页先看吃饭时间线和很久没尝的味道',
        copy: '上方是吃饭时间线（周 / 月），一眼看出最近吃了什么；下面按多久没吃排出候选，可以凭感觉挑，也可以挑最久没吃的。',
        image: '/works/haojiu-meichi/ui/v11-home.jpg',
        alt: '好久没吃 1.1 首页：吃饭时间线与很久没尝的味道',
        attraction: '为什么这样做：时间线和候选放在同一屏，先想起最近吃了什么，再看最久没吃的，不用来回翻。',
      },
      {
        title: '吃饭日历：漏记的饭也能补回来',
        copy: '日历按天显示吃过的东西，点某一天就能补记或改日期。不要求天天打卡，漏了也能补上。',
        image: '/works/haojiu-meichi/ui/v11-calendar.jpg',
        alt: '好久没吃 1.1 吃饭日历',
        attraction: '为什么这样做：记录越完整，周期越准；补记比每天提醒更不打扰。',
      },
      {
        title: '该吃了：按自己的周期排好顺序',
        copy: '超过自己设定周期的味道排在前面，饮品写“几天没喝”、按钮是“今天喝它”；不想吃就点“晚 7 天再出现”，记录不会删。',
        image: '/works/haojiu-meichi/ui/v11-due.jpg',
        alt: '好久没吃 1.1 该吃了页面',
        attraction: '为什么这样做：不想吃时推迟 7 天而不删除，历史记录和周期都不受影响。',
      },
    ],
    decisionsKicker: '设计取舍',
    decisionsTitle: '调研影响了三个关键设计判断',
    decisions: [
      ['以天数为基础', '每记一次，先更新距上次吃过的天数。', '驱动力：减少回忆成本'],
      ['周期由用户设定', '每种食物可以设置不同参考周期，并可随使用调整。', '驱动力：尊重个人差异'],
      ['参考而非到期命令', '展示多久没吃和周期状态，由用户决定再吃、忽略或调整。', '驱动力：保留自主判断'],
    ],
    loopKicker: '行为循环',
    loopTitle: '一次记录怎样帮到下一次',
    loopCopy: '产品不要求连续打卡。每次吃过之后更新日期，周期表才会逐渐接近用户真实的生活节奏；长期积累的记录也能随时查找，回答“上次是什么时候吃的”。',
    iterKicker: '版本迭代',
    iterTitle: '按“第一次用的人”重走两轮，改出现在的 1.1 版',
    iterCopy: '现在的 1.1 版，是按“第一次用的人”重走两轮后改出来的：两个模拟新人（一个按引导填、一个跳过引导）用真实页面代码走完整流程，再按“完全不知道这个软件的人”重走一轮，把卡住的地方逐条改掉。这还不是真人测试；邀请真人做的任务测试已经在进行。',
    iterCaption: '1.1 的新手流程：欢迎 → 1 分钟填好口味 → 确认 → 首页吃饭时间线（开发者工具渲染截图）',
    versions: [['1.1', '当前版本', '首页吃饭时间线（周 / 月）和吃饭日历，可以补记过去的饭；1 分钟快速填好口味；凭感觉挑或挑最久没吃的；三档评价；导出备份与恢复；照片按用户分开保存。']],
    fixesTitle: '走查发现的问题，和怎么改的',
    fixes: [['同一个名字记两次，会出现两条“拉面”，刚吃过的那条还显示“该吃了”', '同名自动并进原来那条，算又吃了一次，并提示“之前记过”'], ['刚开始只有几条记录时，“凭感觉挑”点了什么都没有', '没有可推荐的就先隐藏，指引改为先看时间线'], ['几天前定的方案一直挂着“今天的方案”，每天还自动弹一次', '写明是哪天定的，只有今天定的才会弹出'], ['“吃过的”页用另一套颜色和图例，和首页“紫 = 过去、橙 = 今天”冲突', '去掉旧时间轴，全站统一成一套颜色'], ['饮品也写“该吃了”，今天已经吃过的还出现“今天吃它”', '饮品改成“X 天没喝”“今天喝它”，今天吃过的不再提示']],
    pending: '还没解决：“凭感觉挑”效果偏弱（“很久没吃”的分数压过了感觉）；快速填空的确认页偏密；“方案”这个词偏抽象。',
    resultKicker: '当前结果',
    resultTitle: '从 57 人问卷到已上线的微信小程序',
    resultCopy: '当前是 1.1 版：吃饭时间线与日历、记一笔、个人周期、该吃了、凭感觉挑，以及备份与恢复。已经上线，正在小红书等平台推广。',
    result: [['核心流程', '食物记录、日期更新、周期设置、周期列表与再次记录。'], ['个人节奏', '不同食物分别设置参考周期，并保留修改与忽略的权利。'], ['真实可用', '借助 AI 开发工具做出微信小程序，主要流程都能实际操作。']],
    nextTitle: '接下来要看什么',
    next: ['真人任务测试进行中（5–8 人）：第一次记录、找回旧味道、处理“该吃了”，看是否不用解释。还要回答两件事：用多久之后列表才开始有用；有没有人因为列表真的去吃了一样东西。', '7 天使用观察：首条记录完成率、回访和再次品尝。', '加大“凭感觉挑”里感觉的权重，再看推荐会不会跟着变。'],
    otherWorks: '查看其他作品',
  },
  en: {
    back: 'Back to works',
    eyebrow: 'WeChat mini program / Personal food cycles',
    summary: 'Records how many days it has been since each food was last eaten and lets you set your own interval for each flavor; the log builds up over time and can be searched any time.',
    nav: [['Problem', '#problem'], ["Scenarios and alternatives", "#market"], ['Usage story', '#story'], ['The actual screens', '#ui'], ['How records add up', '#loop'], ['Iteration', '#iteration'], ['Outcome', '#result']],
    problemKicker: 'Problem',
    problemTitle: '“I have not eaten this in a while” leaves two questions: how long, and is today the right time?',
    problemCopy: 'Some flavors suit a weekly rhythm; others are wanted every day. Choosing something familiar means recalling what was eaten, how long it has been, and whether it is time to choose it again.',
    insight: 'Rather than lengthen the recommendation list, give each person their own table of eating cycles. Records build up over time and can be searched at any time.',
    stats: [['89%', 'Often or sometimes cannot decide what to eat (51 of 57)'], ['72%', 'Say too many choices make deciding harder (41 of 57)'], ['93%', 'Periodically think of a specific dish or drink (53 of 57)'], ['39%', 'Act soon after remembering it (22 of 57)']],
    evidence: 'Formative survey (n = 57): 51 (89%) often or sometimes cannot decide what to eat, and 53 (93%) periodically think of a specific dish or drink.',
    limit: 'A formative survey of 57 people shaped the problem definition and the MVP direction; it is not evidence of market size or long-term retention. Related outside research: in a self-report survey of over a thousand students, 97% of women and 68% of men had craved a specific food (Weingarten & Elston, 1991); in a repeated-exposure experiment, liking for chocolate and the desire to eat it fell, although the amount eaten did not, while bread and butter showed no such change (Hetherington et al., 2002). These studies do not show a stable personal re-eating cycle; how long before people want a food again is this project’s hypothesis to test.',
    market: {"title": "Scenarios and alternatives", "scene": "It sits upstream of delivery apps: it only helps decide what you want to eat today. Where to buy it and which app to order from is the next step, and it stays out of that.", "notDo": "Calorie and nutrition logging; finding new restaurants; choosing where a group should eat.", "task": "Among the things I have eaten, find the one that is right to have again now.", "columns": ["Alternative", "What it does", "What it cannot do"], "rows": [["Delivery-app order history and “order again”", "Anything ordered in that app is easy to find and reorder", "Only that app’s orders, sorted by recent or frequent; things eaten monthly or yearly take a long scroll to find"], ["Delivery-app AI assistant (Meituan “Xiaomei”, Sep 2025)", "Say what you want in one sentence; it suggests nearby places by rating and popularity and can order", "Based on the platform’s transaction and review data plus your preferences and usual orders; public sources do not mention suggestions based on your own eating intervals"], ["Review-app favorites and check-ins", "Keeps places you visited, with ratings and photos", "Organized by restaurant and written for others; no intervals or cycles"], ["AI food diary (Bellybook)", "Log a meal in one sentence; the AI fills in details; you can ask what to have for dinner", "Logs by day; it has timed meal reminders (v2.4.0), but the store listing mentions no per-food intervals or personal cycles"], ["Calorie trackers", "Detailed logging of every meal", "Built for weight control; heavy to keep up"], ["Notes and photo albums", "There is a record", "No day counts, no ordering"], ["Long Time No Taste", "Logs by flavor, counts days since last time and ranks a due list by your own intervals", "Does not order food or suggest new places"]], "ours": "Long Time No Taste", "gap": "By flavor, ranked by personal intervals, with no commercial aim: no tool found in public sources does all three. Delivery home screens carry paid merchant placements, and platform ranking does not aim at “my own intervals”.", "risk": "A platform can build “haven’t ordered this in a while”, but not a version without a commercial aim; the difference is positioning, not features. The cost is switching apps to buy once you have decided, a step deliberately left to the user.", "sources": [["Woshipm review of Meituan Xiaomei (Chinese, Sep 2025)", "https://www.woshipm.com/?p=6273564"], ["Science and Technology Daily: Meituan’s AI agent Xiaomei opens public beta (Chinese, 2025-09-12)", "https://www.stdaily.com/web/gdxw/2025-09/12/content_399908.html"], ["App Store: Bellybook (胃之书)", "https://apps.apple.com/app/id6479637639"], ["Weingarten & Elston (1991) Food cravings in a college population, Appetite", "https://doi.org/10.1016/0195-6663(91)90019-o"], ["Hetherington, Pirie & Nabb (2002) Stimulus satiation, Appetite", "https://doi.org/10.1006/appe.2001.0442"]], "checked": "checked 2026-12-09; both products researched from public sources, not used hands-on"},
    sceneTitle: "Three scenarios",
    scenes: {"columns": ["", "Mealtime and no idea what to eat (main)", "A flavor comes to mind, but when was the last time?", "Looking back"], "rows": [["When", "A few minutes before lunch or dinner on a workday", "Any time, triggered by a photo or a remark", "Trying to find a place or a dish again"], ["How people cope now", "Scroll the delivery app, or go to the usual two or three places", "Memory", "Dig through photos, chats and orders"], ["Where it breaks", "Only recent meals come to mind; many options plus an unclear craving make it harder", "Cannot say how long it has been, so cannot judge if now is a good time", "Records are scattered; eating out and home cooking leave no trace"], ["What they want", "A short list", "A number: days since last time, and how often I usually eat it", "A timeline searchable by food or date"], ["Feature", "Long-missed flavors, due list", "Days since last time + personal interval", "Meal timeline, meal calendar"]]},
    tradeTitle: "Trade-offs and metrics",
    trade: ["The recommendation list is not made longer; no daily check-in is required, and missed meals can be added in the calendar; the due list can be postponed and is never forced.", "Records are visible only to the user: no ad, analytics or payment SDKs, no phone number, location or contacts; export and one-tap delete are available. Data is stored in WeChat Cloud Development, separated by WeChat identity.", "Core metric: repeat entries per week that come from the due or long-missed lists. Process metrics: first-record completion, 7-day return, number of foods logged per person."],
    storyKicker: 'Experience story',
    storyTitle: 'How a plate of curry gets its own “how often”',
    storyCopy: 'A record supplies the date, and the user sets a reference interval for that flavor. On the next visit, the app places the actual gap beside that interval to help decide whether to eat it again today.',
    storyAlt: 'Six-panel comic showing days since curry was last eaten, a personal interval, and choosing it again',
    storyPanels: [['01 · Looking for a long-missed flavor', 'The user wants something they have not had in a while but cannot think of what.'], ['02 · Check the gap', 'The list shows days since each food was last eaten.'], ['03 · Compare the interval', 'Curry has passed the one-week reference interval set by the user.'], ['04 · Make the choice', 'The user decides to eat it again today and keeps the final decision.'], ['05 · Update the record', 'A brief record after eating updates the date.'], ['06 · Build a rhythm', 'Repeated records gradually form a personal food-cycle reference.']],
    uiKicker: 'Interface design',
    uiTitle: 'Make days, intervals, and repeat recording visible at a glance',
    uiCopy: 'The interface supports three judgments: how long it has been, how often the user usually wants that food, and whether to record it again. Screens are from the released mini program, which is in Chinese.',
    uiPoints: [
      {
        title: 'The home screen starts with a meal timeline and long-missed flavors',
        copy: 'A meal timeline (week / month) shows what you have eaten lately; below, candidates are ordered by how long it has been. Pick by feeling, or pick the one you have gone longest without.',
        image: '/works/haojiu-meichi/ui/v11-home.jpg',
        alt: 'Long Time No Taste 1.1 home: meal timeline and long-missed flavors',
        attraction: 'Why: the timeline and the candidates share one screen, so you recall recent meals and see the long-missed ones without switching pages.',
      },
      {
        title: 'Meal calendar: add the meals you forgot to log',
        copy: 'The calendar shows what you ate each day; tap a day to add a meal or change a date. No daily check-in needed, and gaps can be filled later.',
        image: '/works/haojiu-meichi/ui/v11-calendar.jpg',
        alt: 'Long Time No Taste 1.1 meal calendar',
        attraction: 'Why: the more complete the log, the more accurate the cycle; filling gaps is less intrusive than daily reminders.',
      },
      {
        title: 'Due list: ordered by your own intervals',
        copy: 'Flavors past your own interval come first, and drinks show “days since last drink” with a “drink it today” button. Not in the mood? “Show again in 7 days” postpones it without deleting the record.',
        image: '/works/haojiu-meichi/ui/v11-due.jpg',
        alt: 'Long Time No Taste 1.1 due list',
        attraction: 'Why: postponing by 7 days instead of deleting keeps the history and the cycle intact.',
      },
    ],
    decisionsKicker: 'Design decisions',
    decisionsTitle: 'Research changed three core decisions',
    decisions: [['Start with days elapsed', 'Each record updates days since the food was last eaten, creating a clear time reference.', 'Driver: reduce recall effort'], ['Let users set the interval', 'Each food can have a different reference interval that users can adjust.', 'Driver: respect personal differences'], ['A reference, not a deadline', 'Show elapsed time and cycle status so the user can choose, ignore, or adjust.', 'Driver: preserve autonomy']],
    loopKicker: 'Behavior loop',
    loopTitle: 'How one record becomes the next cycle reference',
    loopCopy: 'No daily check-in is required. Updating the date after each meal gradually brings the cycle table closer to the user’s real routine, and the accumulated log answers “when did I last have this?” at any time.',
    iterKicker: 'Iteration',
    iterTitle: 'Two walkthroughs as a first-time user shaped the current version 1.1',
    iterCopy: 'Version 1.1 came out of two walkthroughs as a first-time user: two simulated newcomers (one following the onboarding, one skipping it) ran the full flow on the real page code, then I walked it again as someone who knows nothing about the app and fixed each sticking point. This is not yet a test with real users; task tests with real people are now under way.',
    iterCaption: 'The 1.1 onboarding: welcome → fill in your tastes in a minute → confirm → home meal timeline (rendered in the developer tools)',
    versions: [['1.1', 'Current version', 'A meal timeline (week / month) and meal calendar on the home screen, with past meals addable; a one-minute taste setup; pick by feeling or by longest gap; three-level ratings; backup export and restore; photos stored per user.']],
    fixesTitle: 'What the walkthroughs found, and the fix',
    fixes: [['Recording the same name twice created two “ramen” entries, and the one just eaten still showed as due', 'Same names merge into the existing entry as one more time eaten, with a note saying so'], ['With only a few records, “pick by feeling” returned nothing', 'It stays hidden until there is something to suggest; the guide points to the timeline first'], ['A plan made days ago stayed labeled “today’s plan” and popped up every day', 'It shows the day it was made, and only today’s plan pops up'], ['The history page used its own colors and legend, clashing with “purple = past, orange = today”', 'The old timeline was removed and one color scheme used throughout'], ['Drinks also said “time to eat”, and items already eaten today still offered “eat it today”', 'Drinks now say “X days since last drink” and “drink it today”, and items eaten today are no longer suggested']],
    pending: 'Still open: “pick by feeling” has little effect (the long-gap score outweighs feelings); the quick-setup confirmation page is dense; the word “plan” feels abstract.',
    resultKicker: 'Outcome',
    resultTitle: 'From a 57-person survey to a working, released WeChat mini program',
    resultCopy: 'The current version 1.1 covers the meal timeline and calendar, quick records, personal intervals, the due list, picking by feeling, and backup and restore. It is live and being promoted on Xiaohongshu and other platforms.',
    result: [['Core flow', 'Food records, date updates, interval settings, cycle lists, and repeat recording.'], ['Personal rhythm', 'Separate intervals for different foods, with options to adjust or ignore them.'], ['Working implementation', 'AI development tools helped build the WeChat mini program and its usable core flows.']],
    nextTitle: 'What to check next',
    next: ['Task tests with 5–8 real users, under way: first record, finding an old flavor, handling the due list, without explanation. It should also show how long it takes before the list becomes useful, and whether anyone actually goes and eats something because of it.', 'A seven-day field test: first-record completion, return visits, and whether people eat the same thing again.', 'Raise the weight of feelings in “pick by feeling”, then check whether suggestions change.'],
    otherWorks: 'View other works',
  },
  ja: {
    back: '作品一覧へ戻る',
    eyebrow: 'WeChatミニプログラム / 個人の食事周期',
    summary: '食べ物ごとに前回からの日数を記録し、味ごとに自分の目安周期を決める。記録はたまっていき、いつでも探せる。',
    nav: [['課題', '#problem'], ["場面と代わりの手段", "#market"], ['利用シナリオ', '#story'], ['実際の画面', '#ui'], ['記録の蓄積', '#loop'], ['改善の経緯', '#iteration'], ['成果', '#result']],
    problemKicker: '課題の背景',
    problemTitle: '「しばらく食べていない」と感じても、何日空いたか、今日また食べる頃合いかは、すぐには答えられない',
    problemCopy: '週に一度食べたい味も、毎日飲みたいものもある。久しぶりのものを選ぶ時は、何を食べたか、前回からどれくらい経ったか、また選びたい時期かを合わせて思い出す必要がある。',
    insight: '推薦リストを長くするのではなく、一人ひとりに自分の食事周期の表を用意する。記録はたまっていき、いつでも探せる。',
    stats: [['89%', 'よく、または時々、何を食べるか決められない（51名）'], ['72%', '選択肢の多さが決定を難しくする（41名）'], ['93%', '特定の料理や飲み物を周期的に食べたくなる（53名）'], ['39%', '思い出すと、わりとすぐ食べに（飲みに）行く（22名）']],
    evidence: '形成的アンケート（57名）：51名（89%）がよく、または時々、何を食べるか決められず、53名（93%）が特定の料理や飲み物を周期的に食べたくなる。',
    limit: '57名の形成的調査は課題とMVP方針の判断に使用し、市場規模や長期継続を示すものではない。関連する外部の研究：千人余りの大学生の自己報告調査で、女性の97%、男性の68%が特定の食べ物を無性に食べたくなった経験を持つ（Weingarten と Elston、1991）。同じ食べ物を何日も続けて食べる実験では、チョコレートは好ましさと食べたい気持ちが下がったが、実際に食べる量は減らなかった。バターを塗ったパンでは同じ変化は見られなかった（Hetherington ら、2002）。これらは個人ごとの安定した「また食べたくなる周期」を示すものではなく、その間隔は本プロジェクトが確かめる仮説である。',
    market: {"title": "場面と代わりの手段", "scene": "デリバリーアプリの手前に位置する。手伝うのは「今日は何を食べたいか」を決めるところまで。決めた後、どの店で買い、どのアプリで注文するかは次の段階で、関わらない。", "notDo": "カロリーや栄養の記録、行ったことのない店探し、大人数の店決め。", "task": "自分が食べてきたものの中から、今また食べるのにちょうどいい一つを見つける。", "columns": ["代わりの手段", "できること", "できないこと"], "rows": [["デリバリーアプリの注文履歴・「もう一度注文」", "アプリ内で頼んだものはすぐ見つかり、注文も速い", "そのアプリの注文だけ。最近・よく頼む順で、月に一度・年に一度のものはかなり下までたどらないと出てこない"], ["デリバリーアプリの AI アシスタント（美団「小美」、2025 年 9 月）", "一言で希望を伝えると、近くの評判や人気で店を勧め、そのまま注文できる", "根拠はプラットフォームの取引・評価データと、本人の好みやよく頼むもの。公開資料には、個人の食べる間隔に基づく推薦への言及はない"], ["口コミアプリのお気に入り・チェックイン", "行った店を評価や写真と一緒に残せる", "店単位で、他人に見せる記録。間隔や周期はない"], ["AI 食事記録（中国のアプリ「胃之书」）", "一言で食べたものを記録し、AI が細部を補う。「夕食は何がいい？」と聞ける", "日ごとの記録。時刻を決めた食事リマインダーはあるが（2.4.0）、ストアの説明に食べ物ごとの間隔や個人の周期に基づく通知はない"], ["カロリー記録アプリ", "毎食を詳しく記録", "目的は体重管理で、記録の負担が大きい"], ["メモ、写真", "記録は残る", "日数を数えず、並べ替えもしない"], ["好久没吃", "味ごとに記録し、前回からの日数を出し、自分の周期で「そろそろ」を並べる", "注文はせず、新しい店も勧めない"]], "ours": "好久没吃", "gap": "味ごとに、自分の周期で並べ、商売の目的を持たない。この三つを満たす手段は、調べた公開資料の中には見当たらない。デリバリーのトップには出店者の有料の宣伝枠があり、並びの目的は「自分の間隔」とは異なる。", "risk": "プラットフォームも「久しぶりの注文」は作れるが、商売の目的を持たない版は作れない。違いは機能ではなく立ち位置にある。代償は、決めた後に別のアプリで買う一手間。この一手間はあえてユーザーに残している。", "sources": [["人人都是产品经理：美団「小美」実機レビュー（中国語、2025年9月）", "https://www.woshipm.com/?p=6273564"], ["科技日报：美団初の AI エージェント「小美」公開テスト（中国語、2025-09-12）", "https://www.stdaily.com/web/gdxw/2025-09/12/content_399908.html"], ["App Store：胃之书", "https://apps.apple.com/app/id6479637639"], ["Weingarten & Elston (1991) Food cravings in a college population, Appetite", "https://doi.org/10.1016/0195-6663(91)90019-o"], ["Hetherington, Pirie & Nabb (2002) Stimulus satiation, Appetite", "https://doi.org/10.1006/appe.2001.0442"]], "checked": "2026-12-09 確認。2 製品は公開資料による調査で、実際には使っていない"},
    sceneTitle: "三つの場面",
    scenes: {"columns": ["", "食事どきに何を食べるか決まらない（主な場面）", "ある味を思い出したが、前回がいつか思い出せない", "記録を振り返る"], "rows": [["いつ", "平日の昼食・夕食前の数分", "いつでも。写真や一言で思い出す", "あの店やあの料理を探したいとき"], ["今はどうしのいでいるか", "デリバリーアプリのトップを眺める、いつもの 2〜3 軒に行く", "記憶に頼る", "写真、チャット、注文履歴をさかのぼる"], ["どこでつまずくか", "最近食べたものしか浮かばない。選択肢が多く、食べたいものがはっきりしないと決めにくい", "間隔が言えず、今また食べる価値があるか判断できない", "記録が散らばり、外食や自炊は残っていない"], ["欲しい結果", "短い候補リスト", "前回から何日か、自分はふだんどのくらいの間隔で食べるか", "食べ物や日付で引けるタイムライン"], ["対応する機能", "久しぶりの味、そろそろ", "前回からの日数＋自分の周期", "食事タイムライン、食事カレンダー"]]},
    tradeTitle: "取捨と指標",
    trade: ["推薦リストは長くしない。毎日の記録は求めず、記録し忘れはカレンダーで補う。「そろそろ」は先送りでき、強制しない。", "記録は本人だけが見られる。広告・解析・決済の SDK は入れず、電話番号・位置・連絡先は集めない。書き出しと一括削除ができる。データは WeChat のクラウド開発環境に保存し、WeChat アカウントごとに分けている。", "主指標：「そろそろ／久しぶり」から生まれた再記録の週あたり回数。過程指標：初回記録の完了率、7 日後の再訪、一人あたりの記録した食べ物の種類数。"],
    storyKicker: '利用シナリオ',
    storyTitle: '一皿のカレーに、自分の「どれくらいの頻度」ができるまで',
    storyCopy: '一回の記録で日付を残し、その味の目安周期を設定する。次に開く時、実際の間隔と個人の周期を並べ、今日また食べたいかを判断する。',
    storyAlt: 'カレーを前回食べた日からの日数、周期設定、再び選ぶまでの6コマ漫画',
    storyPanels: [['01 · 久しぶりの味を選びたい', 'しばらく食べていないものが欲しいが、すぐに候補が思い浮かばない。'], ['02 · 間隔を見る', '一覧で、食べ物ごとの前回からの日数を確認する。'], ['03 · 周期と比較', 'カレーは本人が設定した一週間の目安周期を過ぎている。'], ['04 · 自分で選ぶ', '本人が今日もう一度食べると決める。'], ['05 · 記録を更新', '食後に少ない情報で記録し、日付を更新する。'], ['06 · リズムができる', '記録を重ね、個人の食事周期の参考にする。']],
    uiKicker: '画面設計',
    uiTitle: '日数、周期、再記録を一目で分かるようにする',
    uiCopy: '前回からの日数、ふだんどのくらいの間隔で食べたくなるか、今回もう一度記録するかという三つの判断を中心に構成する。画面は公開中のミニプログラム（中国語）のもの。',
    uiPoints: [
      {
        title: 'ホームでは食事タイムラインと久しぶりの味から',
        copy: '上に食事タイムライン（週／月）があり、最近何を食べたかが一目で分かる。下には久しぶり順に候補が並び、気分で選ぶことも、一番久しぶりのものを選ぶこともできる。',
        image: '/works/haojiu-meichi/ui/v11-home.jpg',
        alt: '好久没吃 1.1 ホーム：食事タイムラインと久しぶりの味',
        attraction: 'なぜこうしたか：タイムラインと候補を同じ画面に置き、最近食べたものを思い出してから、久しぶりのものを見られるようにした。',
      },
      {
        title: '食事カレンダー：記録し忘れた食事も後から足せる',
        copy: 'カレンダーで日ごとに食べたものを表示し、日付を押せば追加や日付の修正ができる。毎日の記録を求めず、抜けは後から埋められる。',
        image: '/works/haojiu-meichi/ui/v11-calendar.jpg',
        alt: '好久没吃 1.1 食事カレンダー',
        attraction: 'なぜこうしたか：記録がそろうほど周期は正確になり、後から足すほうが毎日の通知より負担が少ない。',
      },
      {
        title: 'そろそろ：自分の周期の順に並ぶ',
        copy: '自分で決めた周期を過ぎた味が上に来て、飲み物は「◯日飲んでいない」「今日飲む」と表示。気が乗らなければ「7日後にまた表示」で先送りでき、記録は消えない。',
        image: '/works/haojiu-meichi/ui/v11-due.jpg',
        alt: '好久没吃 1.1 そろそろ一覧',
        attraction: 'なぜこうしたか：食べたくない時は削除せず 7 日後に回すので、履歴も周期も崩れない。',
      },
    ],
    decisionsKicker: '設計の判断',
    decisionsTitle: '調査が変えた3つの設計',
    decisions: [['日数を基礎にする', '記録のたびに前回からの日数を更新し、分かりやすい時間の参考にする。', '動機：思い出す負担を減らす'], ['本人が周期を設定', '食べ物ごとに異なる目安周期を決め、使いながら調整できる。', '動機：個人差を尊重する'], ['判断の参考にする', '日数と周期の状態を示し、再び食べる、見送る、調整するかは本人が選ぶ。', '動機：主体性を保つ']],
    loopKicker: '行動の循環',
    loopTitle: '一回の記録を次の周期の参考にする',
    loopCopy: '毎日の記録は求めない。食べた後に日付を更新し、周期表を本人の実際の生活リズムへ近づけていく。蓄積した記録で「前回いつ食べたか」もすぐ探せる。',
    iterKicker: '改善の経緯',
    iterTitle: '「初めて使う人」として2回たどり直し、現在の1.1版に',
    iterCopy: '現在の1.1版は、「初めて使う人」として2回たどり直して改めたもの。模擬の新規ユーザー2人（ガイドどおりに入力する人、ガイドを飛ばす人）に実際の画面コードで全体をたどらせ、さらに「アプリを何も知らない人」としてもう一度たどり、つまずく箇所を一つずつ直した。まだ実ユーザーによるテストではなく、実ユーザーによるタスクテストを現在進めている。',
    iterCaption: '1.1の初回フロー：ようこそ → 1分で好みを入力 → 確認 → ホームの食事タイムライン（開発者ツールでの描画）',
    versions: [['1.1', '現在の版', 'ホームに食事タイムライン（週／月）と食事カレンダー、過去の食事も記録可能。1分で好みを入力、気分で選ぶ／一番久しぶりから選ぶ、3段階の評価、バックアップの書き出しと復元、写真をユーザーごとに保存。']],
    fixesTitle: 'たどり直しで見つかった問題と直し方',
    fixes: [['同じ名前を2回記録すると「ラーメン」が2件になり、食べたばかりの方も「そろそろ」と表示された', '同じ名前は元の記録にまとめ、もう一度食べたことにして「前にも記録あり」と表示'], ['記録が少ないうちは「気分で選ぶ」を押しても何も出なかった', '候補がないときは隠し、ガイドはまずタイムラインを示す'], ['数日前に決めたプランが「今日のプラン」のまま毎日表示された', '決めた日を明記し、今日決めたものだけを表示'], ['「食べたもの」画面だけ別の配色と凡例で、「紫＝過去、橙＝今日」と食い違った', '古いタイムラインを外し、配色を全体で統一'], ['飲み物にも「そろそろ食べよう」、今日食べたものにも「今日食べる」が出た', '飲み物は「◯日飲んでいない」「今日飲む」に、今日食べたものには出さない']],
    pending: '未解決：「気分で選ぶ」の効きが弱い（久しぶり度が気分より強く効く）、初回入力の確認画面が詰まっている、「プラン」という言葉が抽象的。',
    resultKicker: '成果',
    resultTitle: '57名のアンケートから、公開済みで実際に使えるWeChatミニプログラムへ',
    resultCopy: '現在の1.1版は、食事タイムラインとカレンダー、記録、個人の周期、そろそろ一覧、気分で選ぶ、バックアップと復元をカバーする。公開済みで、小紅書などで紹介を進めている。',
    result: [['主要フロー', '食事記録、日付更新、周期設定、周期一覧、再記録。'], ['個人のリズム', '食べ物ごとに目安周期を設定し、変更や見送りを本人が選べる。'], ['実装', 'AI開発ツールを使ってWeChatミニプログラムを制作し、主要フローを操作できるようにした。']],
    nextTitle: '次の検証',
    next: ['実ユーザー5〜8名によるタスクテストを実施中：初回記録・久しぶりの味の検索・「そろそろ」一覧の扱いを説明なしでできるか確かめる。あわせて、使い始めてどのくらいで一覧が役に立ち始めるか、一覧をきっかけに実際に何かを食べに行った人がいるかも確かめる。', '7日間の利用観察で、初回記録の完了率、再訪、同じものをまた食べたかを見る。', '「気分で選ぶ」で気分の重みを上げ、推薦が変わるかを確かめる。'],
    otherWorks: '他の作品を見る',
  },
}

const ui = {
  zh: { role: '角色', period: '时间', contents: '目录', why: '为什么这样做', drive: '依据', evidence: '关键证据', stage: '当前阶段' },
  ja: { role: '担当', period: '期間', contents: '目次', why: 'なぜこうしたか', drive: '根拠', evidence: '主な根拠', stage: '現在の段階' },
  en: { role: 'Role', period: 'Period', contents: 'Contents', why: 'Why', drive: 'Basis', evidence: 'Key evidence', stage: 'Current stage' },
} as const

export default function TasteAgainCasePage() {
  const { language } = useLanguage()
  const t = copy[language]
  const u = ui[language]
  const en = language === 'en'
  const work = portfolioWorks[language].find((item) => item.id === 'taste-again')
  if (!work) return null

  const ids = ['problem', 'market', 'story', 'ui', 'loop', 'iteration', 'result']
  const chapters = ids.map((id, i) => ({ id, title: t.nav[i]?.[0] ?? id }))
  const n = (id: string) => no(chapters, id)
  const colon = en ? ': ' : '：'
  const strip = (s: string) => s.replace(/^(为什么这样做|なぜこうしたか|Why)[：:]\s*/, '')

  return (
    <main>
      <LongReadHeader back={t.back} eyebrow={t.eyebrow} title={work.title} lead={t.summary} meta={[[u.role, work.role], [u.period, work.period], [u.evidence, t.evidence], [u.stage, work.status]]}
        guide={<ReadGuide lang={language} links={(['market', 'ui', 'result'] as const).map((id) => [id, chapters.find((c) => c.id === id)!.title] as [string, string])} />}
        aside={<img src={work.image} alt={work.title} className="w-full rounded-[16px] ring-1 ring-black/[0.06]" />} />

      <LongReadBody chapters={chapters} contentsLabel={u.contents} deps={[language]}>
        <Chapter id="problem" no={n('problem')} title={chapters[0].title}>
          <P lead>{t.problemTitle}</P>
          <div className="mt-5"><P>{t.problemCopy}</P></div>
          <Stats items={t.stats.map(([v, l]) => [v, l] as [string, string])} />
          <p className="mt-4 max-w-[680px] text-[13px] leading-6 text-[#656870] dark:text-[#9A9CA3]">{t.limit}</p>
          <div className="mt-10"><Quote>{t.insight}</Quote></div>
        </Chapter>

        <Chapter id="market" no={n('market')} title={chapters[1].title}>
          <MarketBlock m={t.market} lang={language}>
            <Sub>{t.sceneTitle}</Sub>
            <div className="mt-4 grid gap-3 md:hidden">
              {t.scenes.columns.slice(1).map((c, ci) => (
                <div key={ci} className={`rounded-xl border p-4 ${ci === 0 ? 'border-[#EEAF1C]/60 bg-[#FFF8E6] dark:bg-[#EEAF1C]/10' : 'border-black/[0.08] dark:border-white/10'}`}>
                  <p className={`text-[15px] font-semibold leading-6 ${ci === 0 ? 'text-[#886100] dark:text-[#EEAF1C]' : ''}`}>{c}</p>
                  <dl className="mt-2 grid gap-2 text-[14px] leading-6">
                    {t.scenes.rows.map((row) => (
                      <div key={row[0]}>
                        <dt className="text-[12px] font-semibold text-[#656870] dark:text-[#9A9CA3]">{row[0]}</dt>
                        <dd className="text-[#3B3E46] dark:text-neutral-300">{row[ci + 1]}</dd>
                      </div>
                    ))}
                  </dl>
                </div>
              ))}
            </div>
            <div className="mt-4 hidden md:block">
              <table className="w-full border-collapse text-left text-[14px] leading-7">
                <thead>
                  <tr className="border-b border-[#14161B] dark:border-white/40">
                    {t.scenes.columns.map((c, i) => <th key={i} className={`py-3 pr-4 font-semibold ${i === 1 ? 'text-[#886100] dark:text-[#EEAF1C]' : ''}`}>{c || <span className="sr-only">{en ? 'Item' : language === 'ja' ? '項目' : '项目'}</span>}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {t.scenes.rows.map((row) => (
                    <tr key={row[0]} className="border-b border-black/[0.08] align-top dark:border-white/10">
                      <th className="w-[16%] py-3 pr-4 font-semibold text-[#656870] dark:text-[#9A9CA3]">{row[0]}</th>
                      {row.slice(1).map((cell, i) => <td key={i} className="py-3 pr-4 text-[#3B3E46] dark:text-neutral-300">{cell}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </MarketBlock>
          <Sub>{t.tradeTitle}</Sub>
          <Bullets items={t.trade} />
        </Chapter>

        <Chapter id="story" no={n('story')} title={chapters[2].title}>
          <P lead>{t.storyTitle}</P>
          <div className="mt-5"><P>{t.storyCopy}</P></div>
          <NumList items={t.storyPanels.map(([a, b]) => [a.replace(/^\d+\s*·\s*/, ''), b] as [string, string])} en={en} />
        </Chapter>

        <Chapter id="ui" no={n('ui')} title={chapters[3].title}>
          <P lead>{t.uiTitle}</P>
          <div className="mt-5"><P>{t.uiCopy}</P></div>
          <div className="mt-10 grid gap-14">
            {t.uiPoints.map((point, i) => (
              <div key={point.title} className="grid items-center gap-8 sm:grid-cols-[minmax(0,560px)_220px] sm:gap-12">
                <div>
                  <h3 className="flex gap-3 text-[18px] font-semibold leading-snug"><span className="font-mono text-[13px] leading-7 text-[#886100] dark:text-[#A87A07]">{i + 1}.</span>{point.title}</h3>
                  <div className="mt-3"><P>{point.copy}</P></div>
                  <p className="mt-3 max-w-[680px] text-[14px] leading-7 text-[#656870] dark:text-[#9A9CA3]"><b className="font-semibold text-[#3B3E46] dark:text-neutral-200">{u.why}{colon}</b>{strip(point.attraction)}</p>
                </div>
                <img src={point.image} alt={point.alt} loading="lazy" className="mx-auto w-[220px] rounded-[22px] shadow-[0_18px_40px_rgba(20,22,27,0.14)] ring-1 ring-black/[0.08]" />
              </div>
            ))}
          </div>
          <Sub>{t.decisionsTitle}</Sub>
          <NumList items={t.decisions.map(([a, b, c]) => [a, en ? `${b} (${c})` : `${b}（${c}）`] as [string, string])} en={en} />
        </Chapter>

        <Chapter id="loop" no={n('loop')} title={chapters[4].title}>
          <P lead>{t.loopTitle}</P>
          <div className="mt-5"><P>{t.loopCopy}</P></div>
        </Chapter>

        <Chapter id="iteration" no={n('iteration')} title={chapters[5].title}>
          <P lead>{t.iterTitle}</P>
          <div className="mt-5"><P>{t.iterCopy}</P></div>
          {t.versions.map(([v, l, d]) => (
            <p key={v} className="mt-6 max-w-[680px] text-[16px] leading-[1.9] text-[#3B3E46] dark:text-neutral-300"><b className="font-semibold text-[#14161B] dark:text-white">{v} · {l}</b>{en ? ' — ' : '——'}{d}</p>
          ))}
          <Figures items={[{ src: '/works/haojiu-meichi/ui/flow-v1-1.jpg', alt: t.iterCaption, caption: t.iterCaption }]} />
          <Sub>{t.fixesTitle}</Sub>
          <table className="mt-4 w-full max-w-[760px] border-collapse text-left text-[14px] leading-7">
            <tbody>
              {t.fixes.map(([problem, fix]) => (
                <tr key={problem} className="border-b border-black/[0.08] align-top dark:border-white/10">
                  <td className="w-1/2 py-3 pr-6 text-[#656870] dark:text-[#9A9CA3]">{problem}</td>
                  <td className="py-3 text-[#14161B] dark:text-neutral-100"><span className="mr-2 text-[#886100] dark:text-[#A87A07]">→</span>{fix}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-5 max-w-[680px] text-[14px] leading-7 text-[#656870] dark:text-[#9A9CA3]">{t.pending}</p>
        </Chapter>

        <Chapter id="result" no={n('result')} title={chapters[6].title}>
          <P lead>{t.resultTitle}</P>
          <div className="mt-5"><P>{t.resultCopy}</P></div>
          <NumList items={t.result.map(([a, b]) => [a, b] as [string, string])} en={en} />
          <Sub>{t.nextTitle}</Sub>
          <Bullets items={t.next} mark="→" />
          <OtherWorks label={t.otherWorks} />
        </Chapter>
      </LongReadBody>
    </main>
  )
}
