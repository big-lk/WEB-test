import type { Market } from '../components/market-table'
import type { Language } from '../components/language-context'

export type Scenes = {
  layout: 'compare' | 'steps'
  note?: string
  rowsK: string[]
  items: { img: string; letter?: string; title: string; level?: string; quote?: string; rows: string[] }[]
  foot?: string[][]
}

export type PortfolioWork = {
  id: string
  title: string
  type: string
  category: string
  year: string
  period: string
  status: string
  role: string
  methods: string
  next: string
  description: string
  question: string
  process: [string, string][]
  processIcons?: string[]
  outcomes: string[]
  research?: {
    /** 本节标题与“带来 n 条要求”的说法；不填用通用的“调研” */
    title?: string
    findings?: string
    sample: string
    metrics: [string, string, string][]
    charts?: { title: string; unit: string; total: number; bars: [string, number, boolean?][]; note?: string }[]
    decisions: [string, string][]
    limitation: string
  }
  delivery?: [string, string][]
  image?: string
  /** 方案首图已完整列出步骤时，不再显示“方案包括”列表 */
  hideParts?: boolean
  /** 卡片封面（作品列表、首页、时间线）；不填则用 image */
  cover?: string
  detailImage?: string
  gallery?: { image: string; alt: string; caption: string; wide?: boolean }[]
  videos?: { src: string; poster?: string; caption: string }[]
  modules?: { kicker?: string; title: string; text: string; stacked?: boolean; points?: string[]; layers?: { no: string; title: string; status: string; flow: string }[]; images: { src: string; alt: string; caption?: string; wide?: boolean; tall?: boolean; half?: boolean; small?: boolean }[]; video?: { src: string; poster?: string; caption?: string }; scenes?: Scenes }[]
  market?: Market
  motto?: string
  /** 页头“关键证据”一行（第 9 轮） */
  evidence?: string
  comparison?: { title: string; intro: string; columns: [string, string]; rows: [string, string, string][]; sources: [string, string][] }
  href: string
}

export const portfolioWorks: Record<Language, PortfolioWork[]> = {
  en: [
    {
      id: 'co-creative-ai-training',
      market: {"title": "Use case and alternatives", "scene": "Main scenario: asking an AI to plan something with words like “premium” or “a bit special”; the study uses a dinner plan. Today people rewrite the prompt again and again, or accept what the AI gives. The sticking point is not seeing what the AI took the word to mean or what it put first. What they want is a result closer to their own idea without deciding every detail.", "notDo": "Tasks with a right answer, such as looking things up or fixing typos.", "task": "Get the AI to generate from my understanding, not the general one.", "columns": ["Approach", "Where preferences come from", "Can you see how the AI read this wording?", "What you can correct", "Who decides who leads"], "rows": [["Long-term memory and custom instructions (ChatGPT)", "Written in advance or built up from past chats", "A memory summary, but not a reading of this sentence", "A whole memory", "AI by default; you adjust mainly by editing memory"], ["Learning taste from choices (Midjourney personalization)", "Ranking image pairs, or uploading a moodboard of reference images, builds a style profile", "No", "Switch profiles or adjust strength", "AI, learned from your choices"], ["The AI asks back (most chat products)", "Answers on the spot", "Only what it chose to ask", "One question at a time", "AI decides when to ask"], ["Review the plan before it runs (Gemini Deep Research)", "The AI drafts a research plan; you can edit it before starting", "The steps it will take, not how it read a value word", "The plan as a whole, before it runs", "AI drafts the plan; you approve it as a whole"], ["Ask before acting (ChatGPT agent)", "The task you give; it asks permission before consequential actions", "What it is about to do", "Allow, interrupt, take over or stop", "You set the task; per OpenAI, the AI checks with you before consequential actions"], ["This design", "Added on the spot, against the understanding the AI writes out", "Yes: meaning, reason and priority for each value item", "Each item separately", "You decide, item by item, after seeing how the AI read the word"]], "ours": "This design", "gap": "The first two make the AI understand you better next time; how it read a vague word this time stays hidden. Asking back only covers uncertainty the AI is aware of; a misreading it does not notice never becomes a question. Plan review and permission prompts hand control back at the level of steps and actions, but who should decide what “beautiful” means — you or the AI — is never put on the table. This design shows that reading and lets you decide, item by item, who leads.", "risk": "The understanding panel adds reading. Stage 2 compares exactly this load across three interfaces (conversation history only / the AI’s reading shown / editable reading + who decides + example text).", "sources": [["OpenAI Help Center: Memory FAQ", "https://help.openai.com/en/articles/8590148-memory-faq"], ["Midjourney Docs: Personalization", "https://docs.midjourney.com/docs/personalization"], ["Midjourney Updates: Profiles and Moodboards", "https://updates.midjourney.com/profiles-and-moodboards/"], ["Gemini Apps Help: Deep Research", "https://support.google.com/gemini/answer/15719111"], ["OpenAI: Introducing ChatGPT agent (2025-07)", "https://openai.com/index/introducing-chatgpt-agent/"]], "checked": "checked 2026-12-07"},
      hideParts: true,
      title: 'Designing and Testing a UI That Guides Who Leads an AI Conversation',
      type: 'AI interaction / Master’s research',
      category: 'AI interaction / Master’s research',
      year: '2025–2026',
      period: 'Graduate study · HCI and AI experience',
      status: 'Master’s research in progress',
      role: 'Solo: research design, survey and study plans, interaction concept, test interface',
      methods: 'Scenario comparison survey, interface scenario study, live conversation + eye tracking (in progress)',
      next: 'Stage 1 survey done · stage 2 interface study in progress · stage 3 eye-tracking study in progress.',
      evidence: 'Stage 1 scenario survey (47 people): the food-first group reacted more to conversation style (condition gap 0.97 vs 0.43, Mann–Whitney U p=.0021; across the three groups, Kruskal–Wallis p=.0078).',
      description: 'Faced with an abstract value word such as “beautiful” or “premium”, an AI quietly infers what it means. The interface makes that inference explicit and guides users to compare it with their own judgment, then decide, item by item, who leads: themselves, a discussion with the AI, or the AI.',
      question: 'Users type affective (kansei) words like “premium” or “cozy”, and AI tends to generate the average reading, so results become ordinary. Users also cannot see how the AI understood them, so they cannot correct it.',
      process: [
        [
          'Say what you want',
          'Describe it in your own words, often with a hard-to-pin-down word like “special”.',
        ],
        [
          'See how the AI reads it',
          'The side panel splits the message into value items, showing the AI’s guessed meaning, its reason, and the order.',
        ],
        [
          'Spot the gap',
          'Compare with what you meant and find two kinds of gap: meaning narrowed, priority decided early.',
        ],
        [
          'Correct it',
          'Add a sentence to fix meaning or order, or change who decides an item: me, together, or the AI.',
        ],
      ],
      processIcons: ['message', 'eye', 'refresh', 'check'],
      outcomes: [
        'The goal: users add their own reading, narrowing the gap between their understanding and the AI’s common one. Stages 2 and 3 test whether this happens.',
        'Each value item can have its own decider, so users neither hand over the whole conversation nor decide everything alone.',
        'Next, an eye-tracking study checks whether people look back at the panel and edit after noticing a gap.',
      ],
      image: '/works/portfolio/ai-cocreation-steps-en.svg',
      cover: '/works/portfolio/covers/ai-cocreation.jpg',
      gallery: [
      ],
      research: { sample: 'Stage 1 scenario comparison: 47 people read four AI conversations about the same dinner plan (gives a conclusion / thinks it through together × food only / extends to the dining atmosphere), rated each, then ranked them. They were split into three groups by whether they valued the food or the atmosphere more.', metrics: [
          ['47', 'Scenario comparison', '4 conversation conditions × 5 ratings'],
          [
            '18 / 6 / 23',
            'Group sizes',
            'Food first / atmosphere first / about equal',
          ],
          [
            '0.97 vs 0.43',
            'Condition gap',
            'The food-first group reacted more to conversation style (p=.0021)',
          ],
        ], decisions: [
          [
            'Make the AI’s reading visible',
            'Feeling involved did not mean wanting to continue, so users need to see what the AI took a vague word to mean and what it put first.',
          ],
          [
            'Decide per value item',
            'People value different things, so the choice of who decides should be made for each value item, not once for the whole conversation.',
          ],
        ], limitation: 'The atmosphere-first group had only 6 people, so its results are exploratory; stage 2 rates impressions of screen scenarios, not real use; the stage 3 eye-tracking study is in progress and not yet analysed.' },
      modules: [
        { kicker: 'Research process', title: 'Three stages: find the problem, compare interfaces, then watch real conversations', text: 'Three stages build on each other: stage 1 (47 people) is done, the stage 2 interface comparison is in progress, and the stage 3 eye-tracking study is in progress. The figure shows what each stage does.', stacked: true, images: [
            { src: '/works/portfolio/ai-research-stages-en.svg', alt: 'Three research stages: scenario comparison, interface scenario study, live conversation with eye tracking', wide: true },
          ] },
        { kicker: 'Test interface', title: 'Conversation on the left, the AI’s reading and who decides on the right', text: 'The test interface built for the eye-tracking study, still in development. Each card on the right is a value item: the AI’s guess, its reason, confidence, and the turn it is based on, with three buttons to choose who decides. At the bottom, an example of what to say next can be generated from the current settings. Conversations use simulated personas, with no real participant data.', stacked: true, images: [
            { src: '/works/portfolio/ai-test-ui-turn1-en.jpg', alt: 'Test interface: three value items after turn 1', caption: 'After turn 1: the AI splits the message into three value items (test-build screen re-laid out in English at a readable size; the original mixes Chinese and Japanese; numbered boxes are notes)', wide: true },
            { src: '/works/portfolio/ai-test-ui-turn3-en.jpg', alt: 'Test interface: checking a gap at turn 3', caption: 'Turn 3: checking the gap between portion and richness (fullness, oiliness) and the original criteria (test-build screen, originally in Japanese, re-laid out in English; numbered boxes are notes)', wide: true },
          ] },
        { kicker: 'Vision', title: 'From one correction to an AI that asks first', text: 'The master’s research tests only the first layer: whether the interface lets people notice where the AI misread them and fix it on the spot. The original idea went further: log each correction, distil them into a personal kansei profile, and read the next conversation through it; with consent, the before-and-after pairs could also become training data, teaching a model to show its reading and ask first on vague kansei words. What would be trained is this way of conversing, not a new average answer pooled from everyone’s corrections. This part is outside the study and kept as a direction.', stacked: true, layers: [{ no: '01', title: 'This study', status: 'Being tested', flow: 'Say what you want → see the AI’s reading → spot the gap → correct it → the AI responds again' }, { no: '02', title: 'Extension', status: 'Not built', flow: 'Correction log → personal kansei profile → the next conversation starts from the profile' }, { no: '03', title: 'Vision', status: 'Not built', flow: 'With consent, pool before/after pairs → label preferences and who decides → train models to show their reading and ask first on vague kansei words' }], images: [] },
      ],
      href: '/works/ai-judgement',
    },
    {
      id: 'transparent-driving-hud',
      market: {"title": "Alternatives and precedents", "scene": "Main scenario: after a while on L2 assistance with calm traffic, the driver starts looking at the phone or drifting off. Today driver monitoring warns once the eyes have been off the road long enough; the warning is timed and ignores whether anything risky is on the road right now. What the driver needs is to know, before being warned, whether and where to look.", "task": "Bring your eyes back to the right place when the road needs it.", "columns": ["Approach", "Precedent", "Difference from this design"], "rows": [["Timed driver-monitoring warnings", "Standard in production cars; UN R171: above 10 km/h, a warning at the latest 5 s after eyes leave the road", "Measures how long the eyes were away, not whether the road is risky now"], ["Ambient light showing direction", "Mercedes-Benz Active Blind Spot Assist: with active ambient lighting and the warning set on, cabin ambient light joins the warning", "Used at the moment of warning; only left or right"], ["Display at the bottom of the windshield", "BMW Panoramic Vision (in production with the iX3, 2025)", "Similar position (bottom of the windshield); shows key driving information and content the driver picks, not where to look on the road"], ["AR-HUD marking objects", "Huawei AR-HUD (13°×5° field of view)", "Limited field, strict alignment and latency; this design uses only icons and direction at the lower edge"], ["Light-strip take-over requests (research)", "Borojeni et al., AutomotiveUI 2016", "For take-over in highly automated driving, not preventive prompts in L2"], ["Context-dependent monitoring (research)", "AttenD2.0 (Ahlström et al., 2021)", "Decided in the background; the driver never sees why"], ["Driver stays in control; the car steps in only in danger", "Toyota Guardian (CES 2019): amplifies human control rather than replacing it", "Acts at the moment of danger; outside it, there is nothing to look at"], ["Watch the driver, and stop the car if needed", "Mazda Co-Pilot: a camera detects distraction and drowsiness; in an emergency the car slows and stops", "Watches the driver’s state, not where the road is worth looking"], ["This design", "—", "Shows where to look when there is no urgent risk; scheme C checks whether you already looked and steps back once learned"]], "ours": "This design", "gap": "Production systems either appear at the moment of warning or show routine information; context judgments in research stay in the background. Guardian and Co-Pilot also keep the driver driving, but they act on danger or on the driver’s state. Telling the driver where to look before any warning, and changing with whether they already looked — so that watching the road itself feels worth it — is not something I found as a complete approach in the material reviewed this round.", "risk": "More prompts can distract in their own right. So prompts appear only when the car is already slowing or yielding, and learned cue types stop; whether it works is for the VR study to show.", "sources": [["Mercedes-Benz owner’s manual: Active Blind Spot Assist", "https://moba.i.mercedes-benz.com/baix/cars/223.9_mbux_2021_a/en_GB/page/ID_680f413b4fde9a2b354ae36578d07aff-2bd0ae761c91654fac190d2b48da110e-en-GB.html"], ["BMW Group: World Premiere BMW iX3 (2025-09)", "https://newsroom.bmwgroup.com/global/world-premiere-bmw-ix3-en"], ["Huawei: AR-HUD at IAA Mobility 2021", "https://www.huawei.com/en/news/2021/9/huawei-ar-hud-iaa-mobility-2021"], ["Borojeni et al., AutomotiveUI 2016", "https://dblp.org/rec/conf/automotiveUI/BorojeniCHB16.html"], ["Ahlström et al., AttenD2.0 (IEEE T-ITS 2021)", "https://www.saferresearch.com/node/2781"], ["Toyota Newsroom: Toyota Guardian (CES 2019)", "https://global.toyota/en/newsroom/corporate/26069806.html"], ["Mazda: Mazda Co-Pilot Concept", "https://www.mazda.com/en/innovation/technology/co-pilot/"], ["IIHS: Drivers quickly learn to skirt limits set by partial automation (2024-09)", "https://www.iihs.org/news/detail/drivers-quickly-learn-to-skirt-limits-set-by-partial-automation-systems"], ["Gaspar & Carney, Human Factors 61(8), 2019", "https://trid.trb.org/View/1660980"], ["Gershon, Mehler & Reimer, Traffic Injury Prevention 24(4), 2023", "https://dspace.mit.edu/handle/1721.1/164183"]], "checked": "checked 2026-12-09"},
      title: 'An HMI That Values Attention to the Road: Making People Want to Drive',
      type: 'Intelligent driving / HMI concept and prototype',
      category: 'Driver assistance / HMI concept and prototype',
      year: '2025–2026',
      period: 'Graduate study · Driving HMI',
      status: 'Three schemes finalized · VR study program verified with simulated runs',
      role: 'Solo: concept and value-level analysis, design of three schemes (graphics, light, voice lines), VR test scenes and study program, review of regulation and production constraints, study and questionnaire design',
      methods: 'Value-level analysis, regulation and production-constraint review, VR driving test scenes (Quest 3), head-direction logging (gaze once the eye-tracking kit arrives), three-part controlled study and pre/post questionnaires (designed, not yet run)',
      next: 'All three schemes run in the study program and pass accelerated runs with simulated participants; every cue’s text, voice line and vehicle action are cross-checked by a script. No participants recruited yet; HUD legibility and recorded voice lines still need testing in the headset.',
      evidence: 'All three schemes run in the VR study program and pass runs with simulated participants. The design was checked against four regulations and standards, including UN R171 and GB 47955, plus two industry guidelines (UN R171 against the original text; the Chinese standards via official releases and commentary, not checked clause by clause). No study with real participants yet.',
      description: 'Automated driving usually aims to let people stop paying attention to the road; this project does the opposite, using the HMI to help people stay attentive and want to drive themselves. The more reliable driver assistance gets, the easier it is to drift off. Regulation already requires the system to tell the driver what it is doing. This project asks whether such a notice, designed within the same rules, can go beyond explaining the car and help people learn to look for themselves. Three schemes — system explanation, attention guidance and a veteran co-driver — are compared in VR driving scenes to see which one helps people learn to watch the road themselves and want to drive next time.',
      question: 'Once drivers get used to driver assistance, many start handing the road to the car. When the car slows early, the common answer is a cluster message saying what the car is doing: the driver understands but stays a bystander, and has to look down to read it. Driver monitoring then nags people back to the road. Among the production-car approaches I reviewed, none yet aims to make people want to watch the road themselves. Field studies show this: in two 2024 IIHS studies, Volvo Pilot Assist users checked phones and ate far more often with the system on than when driving themselves, and from week one to week four Tesla Autopilot drivers drew 26% more first-stage reminders per 1,000 miles but 64% fewer escalations, having learned to dodge them; Gaspar & Carney (2019) found longer glances away once partial automation was on. A Super Cruise analysis (Gershon et al., 2023) found that when the system handed back control, the share of time looking at the road fell from 0.91 to 0.69 while looking at the cluster rose from 0.14 to 0.25 (sources below).',
      process: [
        ['Separate the levels of a notice', 'The same “the car will slow” message can report status, explain the reason, point to where to look, or make attention itself rewarding; the higher the level, the more it builds the driver’s own skill.'],
        ['One scheme per level', 'A system explanation, B attention guidance, C veteran co-driver: same moment, all designed to the notice requirement, different in whom they address, what they say and whether the driver must look away.'],
        ['Step back once learned', 'Scheme C first checks whether the driver already looked: if not, it speaks; if so, it shows only a check mark; after three early looks in a row, that cue type is no longer prompted.'],
        ['Compare in VR', 'A three-part drive — no prompts, prompts by scheme, no prompts again — measures interest, wish to drive next time, and whether people still look once prompts are gone.'],
      ],
      processIcons: ['target', 'message', 'eye', 'alert'],
      outcomes: [
        'Three clearly different schemes designed within the same rules: what the car is doing (A), where to look (B), what might happen there and whether you see it yourself (C).',
        'Only channels production cars already have: a HUD of about 12°×4°, side-specific ambient light, the cluster and voice. Out-of-car AR markers were dropped because production HUD fields of view cannot reach them.',
        'Expected: interest C > B > A, understanding and trust highest for A — still to be tested with people.',
      ],
      image: '/works/portfolio/hmi/hero-c.jpg',
      cover: '/works/portfolio/covers/driving-hmi.jpg',
      modules: [
        { kicker: 'Positioning', title: 'How far a notice can go', text: 'UN R171 requires manoeuvres started by a driver-control assistance system (DCAS) to be reported to the driver, so every car with such a system does at least this. The difference is where the notice stops. Explaining what the car is doing earns understanding and trust, but the driver stays a bystander. Pointing to where to look gets people to follow instructions, which may leave nothing behind once prompts stop. The hypothesis here: people want to look on their own only when attention itself is rewarded — looking finds something, looking first is confirmed, and learned cues step back.', stacked: true, images: [
            { src: '/works/portfolio/hmi/hmi-ladder-en.jpg', alt: 'Value levels and impact tree', caption: 'Value levels and the matching schemes; the impact tree below is a design hypothesis to be tested', wide: true, tall: true },
          ] },
        { kicker: 'Three schemes', title: 'One moment, three answers', text: 'The car slows for the same thing: a bus stopped ahead right, where someone may step out in front of it. All three schemes appear 1 s before the maneuver, and all keep the slow-down icon on the cluster that regulation requires.', stacked: true, points: [
            'A system explanation: two lines on the cluster, “The car slows early / Bus ahead right blocks the view”, plus two chimes, every time. Reading means looking down, which UN R171 counts as eyes off the road.',
            'B attention guidance: a cue-type icon and direction at the lower edge of the HUD, and the ambient light on that side; every time, no sound, no reason given.',
            'C veteran co-driver: the same visuals as B plus a short spoken line of about 2.5 s saying where and what might happen, never instructing the car. If the driver looked first, only a check mark; learned cue types step back.',
          ], images: [
          ], scenes: {"layout": "compare", "note": "The same cue (a bus stopped ahead right; the car slows by 8 km/h) in each scheme. Frames from the VR test scene.", "rowsK": ["See", "Hear", "Eyes", "If you saw it first", "Once learned"], "items": [{"img": "/works/portfolio/hmi/frames/cmp-a-en.jpg", "letter": "A", "title": "System explanation", "level": "Value level 2 · Explaining", "quote": "“What is the car doing, and why?” The subject is the car.", "rows": ["Two lines on the cluster: the car’s action + the reason", "Two chimes", "You look down to read the cluster, which UN R171 counts as eyes off the road", "Explains anyway", "Explains anyway"]}, {"img": "/works/portfolio/hmi/frames/cmp-b-en.jpg", "letter": "B", "title": "Attention guidance", "level": "Value level 3 · Directing attention", "quote": "“Where should I look now, and at what?” The subject is the road.", "rows": ["HUD icon for the cue type and direction; the right-front light bar lights up", "Nothing", "Eyes stay on the road, but you miss it while looking at your phone", "Prompts anyway", "Prompts anyway"]}, {"img": "/works/portfolio/hmi/frames/cmp-c-en.jpg", "letter": "C", "title": "Veteran co-driver", "level": "Value level 4 · Value of attention", "quote": "“What could happen there? Can you spot it yourself yet?” The subject is the person.", "rows": ["Same as B", "A ~2.5 s phrase: where, and what could happen; never tells the car what to do", "Eyes stay on the road; you hear it even while on your phone", "Just a check mark and “Yep, you saw it”", "After you spot a cue type first three times in a row, it stops cueing that type"]}], "foot": [["All three", "The cluster’s slow-down / yield icon (the legal minimum), the early slow-down itself, driver monitoring and “please take over”."], ["Expected", "Interest: C > B > A; wanting to drive yourself next time: highest for C; understanding and trust: highest for A; eyes off the road: most for A."]]} },
        { kicker: 'Use flow', title: 'Bring the driver back, then step back', text: 'Six moments of scheme C in one ride: looking at the phone → a spoken line makes the driver look up → looking ahead right → the car slows and passes → after a few times the driver looks first and gets only a check mark → that cue type is no longer prompted. Every line and icon is fixed per cue type and side, matches what is actually there and what the car actually does, and is cross-checked by a script.', stacked: true, images: [
          ], scenes: {"layout": "steps", "note": "Frames from the VR test scene; the “Thinking” line is the mindset imagined during design, not a study result.", "rowsK": ["Car", "Person", "Thinking"], "items": [{"img": "/works/portfolio/hmi/frames/flow-1-en.jpg", "title": "Looking at the phone", "rows": ["Assisted driving runs smoothly toward a bus stopped ahead right", "Replying to messages, not watching the road", "“It drives smoothly; I’ll check my phone.”"]}, {"img": "/works/portfolio/hmi/frames/flow-2-en.jpg", "title": "4 s before: it speaks", "rows": ["One spoken phrase; the HUD shows a bus-stop icon and the right-front light bar lights up", "Hears it and looks up", "“Where? Ahead right.”"]}, {"img": "/works/portfolio/hmi/frames/flow-3-en.jpg", "title": "Looking ahead right", "rows": ["Starts slowing early; the cluster shows the slow-down icon", "Looks at the blind spot in front of the bus", "“You really can’t see anything in front of it.”"]}, {"img": "/works/portfolio/hmi/frames/flow-4-en.jpg", "title": "Passing slowly", "rows": ["Passes 8 km/h slower, then returns to speed", "Watches the front of the bus while passing", "“So that’s why it slowed down.”"]}, {"img": "/works/portfolio/hmi/frames/flow-5-en.jpg", "title": "After a few times: looking first", "rows": ["The person already looked: just a check mark and “Yep, you saw it”", "Looks ahead right on their own near bus stops", "“I know to check places like this.”"]}, {"img": "/works/portfolio/hmi/frames/flow-6-en.jpg", "title": "Once learned: stepping back", "rows": ["After three first-spots in a row, that cue type stops; only the legally required slow-down icon remains", "Pays attention without prompts", "“I’d look even without it.”"]}]} },
        { kicker: 'VR study', title: 'Once prompts are gone, do people still look?', text: 'A city route in VR carries six cue types: in front of a parked car, a bus stop, a junction with a blocked view, the door zone of a car at the curb, a cyclist, and a car braking hard in the next lane. The headset logs head direction, to be replaced by gaze once the eye-tracking kit arrives; people can turn their heads freely, so drifting off happens as in a real ride. One drive has three parts without stopping: about 5 min without prompts, about 12 min with the assigned scheme, about 5 min without prompts again. Participants are not told what is compared until the end.', stacked: true, points: [
            'Interest and wish to drive next time (main): driving intention asked before and after the ride, plus interest and “drive it myself next time” items after.',
            'Behavior: how much more often people look toward a cue ahead of time in part 3 than in part 1; looks drawn by a prompt do not count.',
            'Cost: share of time eyes are off the road while a prompt is shown, workload, trust and understanding of the system.',
            'The regulated part stays fixed: driver monitoring, reminders, warnings and the take-over request are identical in all three groups.',
            'The main comparison is B versus C: the visuals are identical and only the voice, the acknowledgement and the stepping back differ. A differs from B in position, content and channel at once, so it serves only as a reference. A manipulation check asks whether perceived value of attention runs C > B > A. The chain “scheme → value of attention → wish to drive” can only be read from group differences plus the correlation between perceived value and change in intent, so it is supporting evidence at most. Whether to separate B and C’s three differences with a “C without voice” group, and whether to follow up a week later, is not yet decided.',
            'Questionnaire: 14 items before the ride and 30 after, all written for this study. The full version included established scales such as SSQ, NASA-TLX, the van der Laan acceptance scale, a trust scale and IMI; the current short version drops them all. The cost: weaker comparability with the literature, and trust and workload have one item each, so they serve only as guardrails. The new items will be checked for internal consistency in a pilot first. Some items check whether people understand the prompts’ limits: agreeing with “When no prompt appears, the road ahead is basically safe” means the prompts have taught “no prompt means safe”.',
          ], images: [
            { src: '/works/portfolio/hmi/hmi-timeline-en.jpg', alt: 'Timeline of one cue', caption: 'Whether the driver looked first is judged at the moment of the prompt, so only scheme C changes with the driver', wide: true },
          ] },
        { kicker: 'Early exploration', title: 'It started with showing what the AI worries about', text: 'The first concept drew the AI’s attention on the windshield: one framed object, a face and a short phrase. Under L2 display limits, text competes for attention, so the concept moved to icon, color and direction, and three positions were compared — a HUD direction band, an AR ground ring and a top view on the center screen. Later, out-of-car AR markers and navigation-style cards were tried: production HUDs cannot cover the first, and the second looked no different from navigation. The result is today’s HUD icon, side ambient light and voice.', stacked: true, video: { src: '/works/portfolio/hmi/compare_ch1.mp4', poster: '/works/portfolio/hmi/compare_ch1_poster.jpg', caption: 'Early demo comparing three display positions: HUD direction band / AR ground ring / center-screen top view' }, images: [
            { src: '/works/portfolio/generated/hmi-risk-overlay.jpg', alt: 'Concept: risk cues for a nearby car and a child', caption: 'Early idea, later dropped (AI-generated illustration): the car alongside “may change lanes”, the child “may run into the road”', small: true }, { src: '/works/portfolio/hmi/attribute-en.jpg', alt: 'Early visual language', caption: 'Early visual language: pedestrian / vehicle / static obstacle / system × cyan / amber / red' },
          ] },
      ],
      comparison: { title: 'Regulation and trade-offs', intro: 'Regulation decides that the driver must watch the road, that the system must inform and warn, and what may appear on the windshield; all three schemes are designed within those limits (a design-level check, not a vehicle compliance test). UN R171 was checked against the original text; the Chinese standards are based on official announcements and published commentary, not checked clause by clause.', columns: ['Requirement (summary)', 'Trade-off in this design'], rows: [
          [
            'UN R171 (DCAS) 5.5.4.1',
            'System-initiated maneuvers must be shown to the driver visually; messages must be clear, timely, not confusing, and avoid overreliance; they should help the driver understand the system’s capability and their own responsibility.',
            'All three groups show a slow-down / yield icon on the cluster; A’s text, B’s icon and C’s voice add the “why” and “where to look” on top of that notice.',
          ],
          [
            'UN R171 5.5.4.2',
            'Engagement is judged by gaze; the instrument panel is not a driving-relevant area; above 10 km/h, a reminder at the latest 5 s after looking away, escalation at the latest 3 s after that.',
            'Driver monitoring counts looking at the cluster as eyes off the road; reading explanations in scheme A adds up, which is what B and C address.',
          ],
          [
            'NHTSA visual-manual driver distraction guidelines (2013, voluntary); JAMA in-vehicle display guideline v3.0 (2004, Japanese industry self-regulation)',
            'NHTSA (test criteria): in a task test, mean single glance away from the road no more than 2 s, no more than 15% of glances over 2 s, total no more than 12 s, met by at least 21 of 24 participants. JAMA: operating a display while driving, total glance time for one task no more than 8 s.',
            'Both limits are written for interfaces that need hands-on operation; none of the three schemes asks the driver to operate anything. A means reading text on the cluster and is the most likely to approach the limits; B needs only a glance at an icon at the lower edge of the windshield; C speaks and needs no glance. The experiment logs time away from the road by head direction; head direction is not eye gaze, so this is only an exploratory reference and cannot show conformity with either guideline.',
          ],
          [
            'GB 47955—2026 Safety requirements for combined driver assistance systems (mandatory: new type approvals from 2027-01-01, vehicles in production from 2028-01-01)',
            'The driver must keep watching traffic and control the vehicle; the system must detect hands-off and eyes-off, respond in steps (monitor, remind, restrict) and inform users of system limits.',
            'Hands-off and eyes-off reminders and the take-over request are identical in all groups; B and C cues appear only at precautionary moments without urgent risk and never replace a warning.',
          ],
          [
            'MIIT and SAMR notice on access, recalls and OTA updates for intelligent connected vehicles (issued February 2025, reaffirmed at the April 2025 meeting)',
            'State the system’s limits and safety responses, fulfil the duty to inform and keep marketing in line; the April meeting added: no exaggerated or false claims.',
            'Text and voice say only where and what might happen, never “handled” or “relax”; the HUD always shows “L2” and never “autonomous driving”.',
          ],
          [
            'GB/T 46926—2025 Field-of-view assistance systems for light vehicles (recommended standard)',
            'Zones in the forward view: only non-static content in the upper zone, opaque pixels at most 50%; AR overlays must register with the real scene (summarized from public commentary; original text not checked).',
            'All cues sit in a HUD of about 12°×4° at the lower edge of the view, nothing in the upper zone; icons are outlines only; no overlays registered to objects outside the car.',
          ],
        ], sources: [
          ['UN R171 (EUR-Lex 2025/1899)', 'https://eur-lex.europa.eu/eli/reg/2025/1899/oj/eng/pdf'],
          ['MIIT · GB 47955—2026 release', 'https://www.miit.gov.cn/jgsj/zbys/qcgy/art/2026/art_7bcb480b0db5432f8542157a9fc12841.html'],
          ['Sohu Auto · GB 47955 commentary', 'https://www.sohu.com/a/1090745157_120325502'],
          ['Tencent News 2026-07-01 · GB 47955 effective dates', 'https://news.qq.com/rain/a/20260701A07LSK00'],
          ['Yicai 2025-04-17', 'https://www.yicai.com/news/102575851.html'],
          ['Tencent News · GB/T 46926—2025 commentary', 'https://news.qq.com/rain/a/20260130A01RUQ00'],
          ['NHTSA: Visual-Manual Driver Distraction Guidelines (Federal Register 2013-04-26)', 'https://regulations.justia.com/regulations/fedreg/2013/04/26/2013-09883.html'],
          ['US DOT: guidelines to minimize in-vehicle distractions (2 s / 12 s)', 'https://www.transportation.gov/briefing-room/us-dot-releases-guidelines-minimize-vehicle-distractions'],
          ['JAMA Guideline for In-vehicle Display Systems v3.0 (English, 2004)', 'https://www.jama.or.jp/english/news/past/release/2005/jama_guidelines_v30_en.pdf'],
        ] },
      href: '/works/driving-attention',
    },
    {
      id: 'frametrace',
      title: 'FrameTrace',
      type: 'MR photography / Gesture framing',
      category: 'MR photography / Gesture framing',
      year: '2025–2026',
      period: 'Graduate study · Spatial HCI / MR',
      status: 'Web prototype runs in the browser · no device or user test yet',
      role: 'Solo: research, spatial UX, MR interaction, Quest 3 and web prototypes',
      methods: '106-response concept survey, scenario design, Quest 3 prototype',
      next: 'Next: get it running on a Quest 3 headset, then a trial with about five people and an online questionnaire · not started yet.',
      description: 'Frame a view with both hands; FrameTrace turns it into an equivalent focal length and checks it against your phone’s lenses—green when it can be shot natively. After the shot, the spot, frame, and pose stay in place for the next person to line up and re-take.',
      question: 'How can people understand where a photograph was taken, how it was framed, and which focal length was used?',
      process: [
        ['Frame with hands', 'Make an L with each hand; the two thumb webs set the frame’s diagonal.'],
        ['Match the lens', 'The frame becomes an equivalent focal length, checked against the chosen phone’s native lenses.'],
        ['Hold still to shoot', 'After 0.9 s of stillness the photo is cut out along the frame.'],
        ['Leave a trace', 'The spot, frame, and pose stay for the next person to line up and re-take.'],
      ],
      processIcons: ['frame', 'eye', 'camera', 'route'],
      outcomes: [
        'Hand frames map to a real phone’s lenses: native, near, or cropped, with remaining pixels.',
        'The overall concept’s first-impression score was 5.65/7 in the primary analysis (N=82).',
        'Privacy, explainable recommendations, and walking safety are priorities for the next prototype.',
      ],
      image: '/works/portfolio/2026/frametrace-cover.jpg',
      cover: '/works/portfolio/covers/frametrace.jpg',
      href: '/works/frametrace',
    },
    {
      id: 'taste-again',
      title: 'Long Time No Taste: Eating Cycles as Memory Anchors',
      type: 'WeChat mini program / Personal food cycles',
      category: 'WeChat mini program / Personal food cycles',
      year: '2025–2026',
      period: 'Graduate study · Product experience and mini-program development',
      status: 'Released WeChat MVP',
      role: 'Solo: product definition, research and UX/UI; built and released with AI development tools',
      methods: 'Formative survey, behavior-loop design, information architecture, and mobile prototyping',
      next: 'After a formative concept survey, the working WeChat mini program was then built with AI development tools and released. Task tests with 5–8 people are under way; usage-data analysis not yet done.',
      description: 'Records when each food was last eaten and lets you set your own interval for it. The log builds up and can be searched any time, so when you can’t decide what to eat, the flavors you haven’t had in a while come back.',
      question: 'What have I not eaten in a while, how long has it been, and is it worth choosing again today?',
      process: [
        ['Record a meal', 'Record a food and its date to establish how many days have passed since it was last eaten.'],
        ['Set a personal interval', 'Choose a reference interval for each flavor: some once a week, others every day.'],
        ['Review the cycle', 'The cycle table shows which flavors have reached their reference interval and leaves the final choice to the user.'],
        ['Record it again', 'Update the date after eating so the reference cycle stays connected to personal behavior.'],
      ],
      processIcons: ['edit', 'calendar', 'list', 'check'],
      outcomes: [
        '“Haven’t had it in a while” becomes a number of days you can compare with your own interval, and the growing log is always searchable.',
        'Coffee can be daily and a favorite restaurant weekly; each interval is set by the user, with no one-size reminder.',
        'After a 57-person survey, built and released the WeChat mini program with AI development tools.',
      ],
      image: '/works/haojiu-meichi/ui/cover-v11.jpg',
      cover: '/works/portfolio/covers/taste-again.jpg',
      href: '/works/taste-again',
    },
    {
      id: 'iiyodomi',
      market: {"title": "Use case and alternatives", "scene": "Main scenario: a Chinese graduate student or employee in Japan whose turn comes to speak at a lab or team meeting. Reading and writing are fine, but halfway through a sentence the next word will not come, so they stall with “eto” or switch to something simpler. Today they write a script before the meeting and read it out, or practice textbook sentences in a speaking app after work. Two things get in the way: nobody helps during those few stuck seconds; and afterwards they only remember that it went badly, not where they got stuck, so next time they stall in the same kind of place. What they want: just enough of a hint at the moment they stall, and their own stuck sentences to practice after the meeting.", "notDo": "Exam preparation and pronunciation scores; meeting interpretation and captions; real-time ghost-speaking on the user’s behalf.", "task": "Practice what I am about to say until I can keep going even when I stall.", "columns": ["Approach", "Example", "What you practice", "When it helps", "What it cannot do"], "rows": [["Course-based AI speaking apps", "Speak, ELSA Speak and others", "Course phrases and role-play scenes (Speak added Japanese in June 2025, for English speakers at launch)", "Feedback on pronunciation and grammar during practice", "The material is not what you need to say; it never enters a real meeting"], ["Presentation and meeting coaches", "Microsoft Speaker Coach, Yoodli", "Real rehearsals or meetings", "Private real-time feedback during the meeting (Speaker Coach) and a report afterwards; in rehearsal it flags pace and filler words", "Looks at speaking habits, not at getting past the stuck sentence; Speaker Coach supports English only (Microsoft says other languages are planned, without naming Japanese); Yoodli now offers Japanese practice and role-play, but its documentation centers on feedback after practice, with no next-word hint during a meeting"], ["Voice-tracking teleprompter", "PromptSmart+ and others", "A script you wrote", "Scrolls with your voice and waits when you pause or ad-lib", "Still reading a script; gives no next word when you stall and keeps no record of where"], ["Writing a script and reading it", "—", "Your own words", "Before the meeting", "Stalls as soon as you leave the script, and you do not know where"], ["Self Speaker", "—", "What you need to say, plus sentences you stalled on in meetings", "At the moment you stall, hints step up with the length of the pause; after the meeting, stuck points become a practice script", "Rules tested only on simulated data; no tests with real users yet"]], "ours": "Self Speaker", "gap": "Course apps train textbook material, meeting coaches watch habits and teleprompters keep you on the script; none steps in during the seconds you stall off-script. Practicing your own words, hinting by pause length at the moment you stall, and bringing meeting stalls back into practice were not found joined up in the public sources listed here. Real-time meeting assistants were reported in Japan in 2026 (e.g. YOMEL, Feelflow), but they help with what to say (key points, draft answers, asking the AI on the spot), and the reports mention nothing aimed at second-language speakers; a live hint for a second-language speaker who knows what to say but stalls on one word was not found.", "risk": "A helper window open during a meeting can distract, and a hint can arrive at the wrong moment, so it waits for the user to think first and then steps up. False alarms and recognition lag in real meetings still need tests with real users. Cross-talk, accents and background noise can also throw off the pause detection.", "sources": [["Speak (App Store)", "https://apps.apple.com/us/app/-/id1286609883"], ["ELSA Speak (App Store)", "https://apps.apple.com/us/app/elsa-learn-and-speak-english/id1083804886"], ["Microsoft Support: Speaker Coach in Teams", "https://support.microsoft.com/teams/meetings-events/speaker-coach-in-microsoft-teams-meetings"], ["Microsoft Support: Suggestions from Speaker Coach", "https://support.microsoft.com/powerpoint/suggestions-from-speaker-coach"], ["Microsoft Support: Rehearse your slide show with Speaker Coach", "https://support.microsoft.com/office/rehearse-your-slide-show-with-speaker-coach-cd7fc941-5c3b-498c-a225-83ef3f64f07b"], ["Speak blog: New languages (2025-06)", "https://www.speak.com/blog/new-languages"], ["PromptSmart+ (App Store)", "https://apps.apple.com/app/promptsmart/id1526733375"], ["Yoodli Help Center: Language localization", "https://support.yoodli.ai/en/articles/15346192-yoodli-language-localization-overview"], ["ASCII.jp: フィールフロウ リアルタイム会議アシスタントAI（2026-05）", "https://ascii.jp/elem/000/004/402/4402757/"], ["ASCII.jp: PKSHA YOMEL リアルタイムAI対話（2026-06）", "https://ascii.jp/elem/000/004/411/4411531/"], ["薛華民（2013）「中国語を第一言語とする日本語学習者のための漢字読み方指導法開発に向けた基礎研究」九州大学博士論文", "https://api.lib.kyushu-u.ac.jp/opac_download_md/1398300/scs0216.pdf"], ["費暁東（2015）「中国語を母語とする日本語学習者における日本語漢字単語の学習過程」『学習システム研究』創刊号, 48–58", "https://ir.lib.hiroshima-u.ac.jp/39108/files/27682"], ["孟盈（2021）「中国語を母語とする日本語学習者における漢字和語動詞の習得研究」『日本語教育』178, 185–199", "https://www.jstage.jst.go.jp/article/nihongokyoiku/178/0/178_185/_article/-char/ja/"]], "checked": "checked 2026-12-09; researched from public sources, not used hands-on", "sceneImage": {"src": "/works/scene/iiyodomi.jpg", "alt": "At a lab meeting, an international student pauses mid-presentation, hand hanging in mid-air", "note": "Scene illustration generated with AI"}},
      title: 'Self Speaker: Japanese Speaking Practice Built on Your Word Frequency and Pauses',
      type: 'Web app / Speaking practice · AI',
      category: 'Web app / Speaking practice · AI',
      year: '2026',
      period: 'Graduate study · Personal project',
      status: 'Web prototype (beta); not yet tested with real users',
      role: 'Solo: problem definition, interaction and UI, stall-detection logic, AI prompts, web prototype and simulation checks',
      methods: 'Review of own use, personas and scenarios, competitor comparison, simulated-user checks',
      next: 'The web prototype is usable (Japanese / English). Stall detection and leveling rules have only been checked on simulated data; next, 5–8 people will try it.',
      evidence: 'Simulation only so far: pause detection 0.96–0.99 with about 0.1 false alarms a minute; after 10 rounds, level and ability correlate at 0.98 (Spearman) across 200 simulated users. No data from real users yet.',
      description: 'Speaking practice for Chinese speakers studying and working in Japan. Japanese-education research finds that Chinese-speaking learners tend to read kanji words by their form and, at beginner-to-intermediate level especially, overlook the reading. My inference, not yet tested with real users, is that speech often stalls on the readings of such words. So practice centers on the words that come up most in your own speech and on your pauses, covering self-expression and what you really need to say in daily life and study; hints step up with the length of a pause, and stalls in meetings become practice scripts afterwards.',
      question: 'Reading and writing are fine, but speaking stalls. At a lab meeting it’s your turn; halfway through, the next word won’t come. Afterwards you only remember it went badly, not where you got stuck. Typical speaking apps drill textbook sentences and pronunciation scores, not the few lines you need tomorrow.',
      process: [
        ['Start from your own words', 'Just say it, mixing languages if needed; AI turns it into three versions for different settings, then you shadow and speak without looking.'],
        ['Help only as much as needed', 'Reading at 2.5 s, key phrase at 5 s, whole sentence at 8 s, then a model reading, so you try first. Times are for Stage 3 and are design values tuned in simulation; earlier stages wait longer.'],
        ['Record real stalls in meetings', 'Tap on your turn; afterwards add what you meant and turn it into a script.'],
        ['Stage set by how you speak', 'No exam levels: a 2-minute speaking check sets the stage; smoother speech accumulates faster.'],
      ],
      processIcons: ['message', 'alert', 'list', 'target'],
      outcomes: [
        'Getting stuck becomes the way into practice: stuck phrases go into the word bank automatically and come back at intervals.',
        'Each of the five stages has its own speaking strategy: beginners are first coached to say less at a time, so each attempt has fewer stalls; topics are grouped into five tiers by how far they can be developed, matched to the stage.',
        'The web prototype has Japanese and English profiles, 390 topics in 10 categories, an always-on-top meeting window and a test center.',
      ],
      research: {
        title: 'Simulation checks',
        findings: 'The simulation led to {n} changes:',
        sample: 'No testing with real users yet. The core rules were checked on simulated data: speech was generated at the rhythm of real recognition (delay, intervals, misrecognized words) to compare what the screen shows with where the speaker actually is; then 200 simulated users of different ability practiced 10 rounds each, to see whether accumulation separates them. Simulation settings: 150 utterances per speaking situation; recognition updates every 200–450 ms with a 150–500 ms delay; real stalls last 3.5–8 s, natural breaths 0.3–1.4 s. The accumulation check runs inside the app page and calls the app’s own functions. Baselines before the changes: reading the script at a normal pace in practice mode, stall recall was 0.64 and precision 0.24, with about 4 false alarms a minute even when fluent; for two users at least 0.2 apart in ability (on a 0–1 scale), the share ranked correctly after round 1 rose from 87.0% to 95.5%.',
        metrics: [
          ['0.96–0.99', 'Pause detection rate (simulated)', 'About 0.1 false alarms per minute'],
          ['5.6 → 1.8', 'Characters the cursor lags behind', 'After adding rate-based prediction'],
          ['0.98', 'Level vs. ability after 10 rounds', 'Spearman, 200 simulated users'],
        ],
        decisions: [
          ['Tell “slow” from “stuck”', 'Early rules counted slow speech as stalls; with “still adding words is not a stall”, false alarms fell to about 0.1 per minute.'],
          ['The cursor must predict ahead', 'Recognition lags speech by 0.5–1 s, so following confirmed text alone trails by about 5.6 characters; rate-based prediction was added.'],
          ['Accumulation must resist farming', 'Reading the whole script earned too much and levels bunched together; points now depend on how much of the script is shown, with a new level curve.'],
        ],
        limitation: 'All numbers come from simulation, not from real users. False alarms in real meetings, recognition delay and whether the stages fit need testing with real users.',
      },
      image: '/works/iiyodomi/cover.jpg',
      cover: '/works/portfolio/covers/iiyodomi.jpg',
      modules: [
        { kicker: 'Users · Scenes', title: 'The gap isn’t vocabulary; it’s the few seconds of “my turn”', text: 'The problem sits in the moment of speaking and just after: no help when stuck, and no memory of where it happened. Personas are split into three by language, stage and scene, to check that each feature fits real use. Japanese-education research finds that Chinese-speaking learners tend to lean on a kanji word’s form and, at beginner-to-intermediate level especially, overlook its reading (Xue 2013, Fei 2015); comparing them with Indonesian-speaking learners, Meng (2021) found, for one class of kanji-written native Japanese verbs (same meaning as in Chinese, different written form), a trend toward better comprehension but no difference in producing them (see sources below). That these words are exactly where speech stalls is the author’s inference from self-use review, not yet tested with real users.', images: [
            { src: '/works/iiyodomi/storyboard-en.jpg', alt: 'Four-panel storyboard of getting stuck at a lab meeting', caption: 'From getting stuck at a lab meeting to not recalling where', wide: true },
            { src: '/works/iiyodomi/personas-en.jpg', alt: 'Three assumed personas', caption: 'Assumed personas: grad student abroad, working in Japan, preparing English interviews (the prototype also has an English profile)', wide: true },
          ] },
        { kicker: 'Daily practice', title: 'Say it your way first, then practice a better version', text: 'Pick a topic each day and just say it. AI shapes it into three versions by setting, and you rely on the script less each round. Sentences you stalled on in meetings take the same path: the material is always what you need to say.', images: [
            { src: '/works/iiyodomi/flow-en.jpg', alt: 'Daily practice and meeting paths', caption: 'Daily practice and meetings: two paths into the same practice', wide: true },
          ] },
        { kicker: 'The stuck moment', title: 'Only the help needed: wait, then hint step by step', text: 'The longer the pause, the more help: reading → key phrase → sentence → model; early stages wait longer, later stages hint sooner. Slow speech that keeps adding words is not a stall; fillers like “eto” (“um”) don’t count as content. While shadowing, the cursor follows the voice and predicts ahead from the speaking rate to cover recognition delay.', points: [
            'The detection rules were rewritten once. The old version had four problems: 「えーと」 was normalized to 「えと」 and no longer recognized as a filler, while 「あの」 and 「その」 were wrongly treated as fillers; in practice mode, “still speaking” meant matching the script, so looking at an outline or rephrasing was flagged as a stall (recall 0.21, precision 0.12 in simulation); in meetings any recognition update counted as speaking, so real stalls filled with a long 「えーと…」 were all missed (recall 0); and silence after the last sentence was logged as a stall. Now the only test is whether the recognized text, minus fillers, is still growing. If nothing arrives for 1.5 s or more and then a burst of text appears, the speaker never stopped and recognition was just late, so no pause is logged.',
            'Three base thresholds for logging a stall were compared. At 2.5 s nothing is missed, but even fluent speakers get about one false alarm a minute; at 3.5 s false alarms almost vanish, but a fifth of real stalls are missed. The app uses 3 s, plus 1 s more at sentence ends (recall 0.99, precision 0.97, 0.14 false alarms a minute for fluent speakers), scaled by stage (×1.6 at stage 1, ×0.65 at stage 5). Hints start at 2.5 s, so a 2.5–3 s pause shows only the reading hint and is not counted. Very slow speakers still get too many false alarms; this needs retuning on real recordings.',
          ], images: [
            { src: '/works/iiyodomi/hint-en.jpg', alt: 'Step-by-step hints and the shadowing cursor', caption: 'Left: hints by pause length. Right: shadowing cursor (said, predicted, next)', wide: true },
          ] },
        { kicker: 'Meetings', title: 'Record your own stalls in real meetings', text: 'Installed as a desktop app, it floats above the meeting app. Tap on your turn and mark stalls with a shortcut. Afterwards, see what came before and after each stall, add what you meant, and turn it into a practice script.', images: [
            { src: '/works/iiyodomi/meeting-en.jpg', alt: 'Meeting mini window and review', caption: 'Small meeting window → afterwards, see where you got stuck → make a practice script', wide: true },
          ] },
        { kicker: 'Stages · Accumulation', title: 'Stages set by how you speak; smoother means faster', text: 'The five stages are drawn with a speaker’s props, from holding notes to standing at the podium. Each stage has its own speaking strategy and topic tier. Points follow how much you say, times a fluency multiplier; a simulation with 200 users checked whether levels reflect ability.', points: [
            'Stage and level are separate: stage reflects how smoothly you speak and can go up or down; level reflects how much you have said and never drops. Points per round = characters spoken (fillers excluded) × off-script factor × fluency multiplier (×0.4–×3.0), plus bonuses.',
            'Simulation exposed two problems, now fixed. Level thresholds assumed 400+ characters a round, but a script is only 150–200, so after 10 rounds the median levels of five ability bands bunched at 4 / 4 / 5 / 6 / 7. And reading the full script meant fewer stalls and a higher multiplier, so it paid better. Thresholds were reset and an off-script factor added (full script or shadowing ×0.5, keywords ×0.8, outline ×1.1, no script ×1.25). The bands then spread to 6 / 7 / 10 / 12 / 16, and the same person after 10 rounds reaches Lv.11 off script but only Lv.9 reading the full text. The two lowest bands are still only one level apart.',
          ], images: [
            { src: '/works/iiyodomi/levels-en.jpg', alt: 'Five stages, topic tiers and accumulation rules', caption: 'Five stages and topic tiers; accumulation rules and simulation check', wide: true },
          ] },
        { kicker: 'Why it matters', title: 'From one stall to being willing to speak', text: 'Each stall leaves something behind: in the moment you try first, afterwards it enters your word bank, and over time you can see your own change. The mechanisms are in the prototype; their effects still need testing with real users.', images: [
            { src: '/works/iiyodomi/impact-en.jpg', alt: 'Tree of design effects and outlook', caption: 'Three layers of what one stall leads to, and outlook', wide: true },
          ] },
      ],
      href: '/works/iiyodomi',
    },
    {
      id: 'smart-oven-timing',
      motto: 'No need to memorize times and temperatures: pick what you want and follow the progress.',
      market: {"title": "Use case and alternatives", "scene": "Main scenario: someone who rarely bakes pictures “golden outside, soft inside”, but faces two numbers, time and temperature. Today they follow a recipe and try again if it comes out wrong.", "task": "Get the result you want without knowing the settings.", "columns": ["Approach", "Who decides the result", "What the user does", "Limit"], "rows": [["Knobs and buttons", "The user, converting in their head", "Set time and temperature", "Beginners learn by failing"], ["Preset menus", "The manufacturer", "Pick the type of food", "Most presets give one setting per food type; a few offer doneness or browning levels, but none shows the finished look"], ["Leave it to the sensors (Sharp Healsio “Makasete” cooking)", "The oven’s sensors", "Choose only bake, stir-fry, fry or steam", "No settings to think about, but the finish is still the oven’s"], ["In-oven camera recognition (Samsung Bespoke AI Oven, Anova Precision Oven 2.0)", "The machine", "Confirm the suggested settings", "It knows what the food is, not how you want it done"], ["Watch through a camera (AEG CookView)", "The user, watching", "Check the live picture on the phone and stop when it looks right", "Shows how it looks now, not how it will turn out"], ["Pick the finish from word levels (KitchenAid camera oven, 2026)", "The user picks a level; the camera judges when it is done", "Put food in and choose “Softer / Normal / Crispier”; some foods offer only Normal", "You can pick a doneness preference per food, but the material reviewed does not describe generating a live preview of how this food will turn out"], ["Generate several doneness images to choose from (Whirlpool patent US12050662B2, filed 2021, granted 2024)", "The user, choosing among generated images", "An in-oven camera photographs the raw food, a model generates finished images at several doneness levels, you pick one and the oven cooks to it", "Patent granted; a 2025 preprint also synthesizes cooked-food images in real time on edge devices; not confirmed in the products on sale listed here"], ["This design", "The user, choosing by eye", "Adjust the predicted image until it looks right", "Prediction accuracy not yet tested"]], "ours": "This design", "gap": "Sensors and camera recognition answer “what is this and how should it cook”. KitchenAid lets you ask for “crispier”, but only as a word. A live camera lets you watch, but only once cooking has started. Choosing the result from generated images is not new: Whirlpool filed a patent in 2021 and there is related research from 2025, though I found no production oven that does this. The difference from the patent: instead of picking one of a few images, the image moves continuously with time, temperature and dryness, so changing either side moves the other, and you can lock the look you want while the machine works out settings within a feasible range — the same idea as ALIVE’s light ring matching power use. The 66-person survey adds what the patent does not cover: whether people want to work this way.", "risk": "In the survey, 18 people would choose the predicted image in the end, 25 the classic knob and 19 the icon mode (62 answered this question); 37 worried about getting used to a new interface and 25 wanted to know why a setting was suggested. It fits better as an extra way alongside the knob than as a replacement. The Whirlpool patent shows large makers are looking at this direction; taking it toward production would need a patent search first.", "sources": [["Samsung UK Newsroom: Series 7 Bespoke AI Oven", "https://news.samsung.com/uk/samsung-launches-new-series-7-bespoke-ai-oven"], ["Sharp: Healsio AX-XW400 “Makasete” cooking (Japanese)", "https://jp.sharp/range/products/axxw400/auto/"], ["Anova Support: Precision Oven 2.0 food recognition", "https://support.anovaculinary.com/hc/en-us/articles/33293480124301-How-does-my-Anova-Precision-Oven-2-0-camera-work"], ["AEG UK Support: CookView camera", "https://support.aeg.co.uk/support-articles/article/cookviewr-how-to-use-the-camera-on-your-aeg-oven"], ["KitchenAid: Oven Cooking Camera (2026)", "https://www.kitchenaid.com/major-appliances/wall-ovens/oven-cooking-camera.html"], ["Google Patents: US12050662B2 Generative food doneness prediction (Whirlpool)", "https://patents.google.com/patent/US12050662B2/en"], ["arXiv 2511.16965 (2025-11): Real-Time Cooked Food Image Synthesis", "https://arxiv.org/abs/2511.16965v1"], ["NN/g: The Two UX Gulfs (2018)", "https://www.nngroup.com/articles/two-ux-gulfs-evaluation-execution/"], ["Marks et al., Design Galleries (SIGGRAPH 1997, MERL TR97-14)", "https://merl.com/publications/TR97-14"], ["Koyama et al., Sequential Line Search (ACM TOG 36(4), 2017)", "https://doi.org/10.1145/3072959.3073598"]], "checked": "checked 2026-12-07; KitchenAid, the patent, the research and the outside evidence checked 2026-12-09; for the patent only the claims summary was read", "background": "Outside evidence: translating the result you have in mind into the settings a machine asks for is one form of what interaction design calls the gulf of execution (Hutchins, Hollan & Norman, 1986). Graphics and HCI research has long let people browse generated results that correspond to parameter settings: Marks et al.’s Design Galleries (1997), and Koyama, Igarashi et al. (2017), who search many parameters with a single slider moved only by whether the result looks right. This design brings that idea to the oven."},
      title: 'AI Prediction Oven: Set Time and Heat by Watching the Result',
      type: 'Smart appliance interaction / Photoshop concept',
      category: 'Oven interaction / State preview and time selection',
      year: '2024–2025',
      period: '2024–2025 · AI appliance interaction exploration',
      status: 'Concept + survey · presented at JSKE Hokkaido Branch',
      role: 'Solo: concept, interface design, AI image generation, survey design and analysis',
      methods: 'Visualizing sensations (color / shape / firmness), AI image generation, Photoshop interface prototype, survey revised three times',
      next: 'Concept and survey stage · prediction accuracy, in-oven camera at high heat and real baking results not yet tested on a device.',
      evidence: '66-person survey: 65% said it would cut trial and error, yet only 27% would choose the AI image in the end (38% the classic dial). Presented at Kansei Forum Sapporo 2025 (JSKE Hokkaido Branch, Feb 2025).',
      description: 'A screen beside the oven shows, in real time, how the food will look at the current time, temperature and dryness. People adjust while watching, judge by eye when it looks right, and the oven gets the settings it needs.',
      question: 'Ovens are set by time and temperature, but people think in results such as “golden outside, soft inside”. Beginners struggle to turn the texture they want into numbers and end up guessing.',
      process: [
        [
          'Adjust while watching',
          'Change time, heat or dryness and the predicted image updates live.',
        ],
        [
          'Confirm by eye',
          'Start when it looks right; the oven records the settings.',
        ],
        [
          'In-oven monitoring (proposed)',
          'A camera compares baking with the prediction and adjusts or stops near the target.',
        ],
        [
          'Lab data (proposed)',
          'The predictions would come from a timeline learned from a maker’s large-scale baking records.',
        ],
      ],
      processIcons: ['sliders', 'eye', 'camera', 'layers'],
      outcomes: [
        'Users just pick the look they want; the machine works out the time and temperature.',
        'The survey was presented at the Japan Society of Kansei Engineering, Hokkaido Branch, at Kansei Forum Sapporo 2025 (February 2025): a user evaluation of cooking with AI-predicted food images (with Koichiro Kakiyama).',
      ],
      research: { sample: 'Online survey of 66 people (23 men, 43 women; about half aged 26–35). After an explanatory diagram, they rated the new method and compared it with dials and buttons. About 70% said they mostly understood how it works.', metrics: [], charts: [
          { title: 'Perceived benefits (multiple choice)', unit: 'people', total: 66, bars: [
              [
                'Less trial and error',
                43,
                true,
              ],
              [
                'Fewer beginner failures',
                32,
              ],
            ], note: 'The benefit is fewer wrong turns.' },
          { title: 'Main drawbacks (multiple choice)', unit: 'people', total: 66, bars: [
              [
                'Need to get used to it',
                37,
                true,
              ],
              [
                'May be more complex',
                32,
              ],
              [
                'Want the reason explained',
                25,
              ],
            ], note: 'Next: lower the learning cost and explain recommendations.' },
          { title: 'Preferred direction', unit: 'people', total: 66, bars: [
              [
                'Pick image, then settings',
                38,
                true,
              ],
              [
                'Set values, then see image',
                28,
              ],
            ], note: 'Most prefer to start from the result they want.' },
          { title: 'Method they would choose in the end', unit: 'people', total: 66, bars: [
              [
                'Dial',
                25,
              ],
              [
                'Icons',
                19,
              ],
              [
                'AI prediction image',
                18,
                true,
              ],
              [
                'Depends',
                4,
              ],
            ], note: 'The prediction image is not yet the first choice.' },
        ], decisions: [
          [
            'Explain the two-way link',
            'Show how changing the image changes the settings, and the reverse.',
          ],
          [
            'Give reasons',
            '25 of 66 wanted to know why the AI recommends a setting.',
          ],
          [
            'Lower the learning cost',
            'Final choices did not favor the new method; it has to be easier to pick up.',
          ],
        ], limitation: 'Concept and survey stage · the 66 responses reflect understanding and preference; prediction accuracy, in-oven camera at high heat and real baking results not yet tested on a device.' },
      image: '/works/portfolio/2026/oven-hero.jpg',
      cover: '/works/portfolio/covers/oven.jpg',
      gallery: [],
      modules: [
        { kicker: 'Trial and error · A year of changing direction', title: 'From “set by image” to “adjust while watching”', stacked: true, text: 'It started with the ALIVE microwave in 2023: tap a phone image card to the knob to send settings. Next came translating taste, warmth and texture into color, shape and firmness, and a detour into scoring cooking steps, before coming back to one idea: let people set the oven by watching the finished result. The survey went through three revisions.', images: [
            { src: '/works/portfolio/oven-state-timing/iteration-timeline-en.svg', alt: 'Iteration timeline of the AI oven', caption: 'Iteration timeline (from the progress reports)', wide: true },
            { src: '/works/portfolio/redraw/oven-texture-color-en.jpg', alt: 'Visualizing temperature and texture', caption: '2024.11 mapping: colors and textures for warm, cold and crispy (redrawn for this portfolio)' },
            { src: '/works/portfolio/redraw/oven-taste-shape-en.jpg', alt: 'Shapes and colors of the five tastes', caption: '2024.11 mapping: shapes and colors of the five tastes (redrawn for this portfolio)' },
            { src: '/works/portfolio/redraw/oven-sim-test-plan-en.jpg', alt: 'Simulation test plan', caption: 'Simulation plan: compare 4 displays on a virtual microwave (test screens in Japanese)' },
          ] },
        { kicker: 'Interaction · Adjust while watching', title: 'People judge by eye, the oven keeps the numbers', text: 'The predicted image sits above the temperature and time controls. Change a value and the image follows; or pick a feature such as heat, firmness or browning and press + / − to have the values recalculated. Feelings like dryness also become adjustable sliders. Press start when it looks right.', points: [
            'The AI offers several results at once, from soft to firm and pale to brown, each with its time and temperature',
          ], images: [
            { src: '/works/portfolio/2026/oven-screen.jpg', alt: 'Prediction screen with feature tabs', caption: 'Tap a feature to switch, adjust with + / −, and temperature and time follow (prototype UI in Japanese; bread image replaced when compiling the portfolio)', wide: true },
            { src: '/works/portfolio/2026/oven-mapping-en.jpg', alt: 'Two-way mapping between the numbers and the preview', caption: 'Two-way mapping: move temperature/time and the preview changes; tap a feature such as browning and temperature and time are recalculated (illustration made when compiling the portfolio; bread images AI-generated)', wide: true },
            { src: '/works/portfolio/2026/oven-lock-range-en.jpg', alt: 'Locking the preview and trading temperature against time', caption: 'Long-press the preview until the ring completes to lock it: for the same browning, raising the temperature shortens the time, but only within a range. Before baking, the time is a big tappable dot on a lightly shaded range of possible values; once baking starts it turns into a progress bar (illustration made when compiling the portfolio; bread image AI-generated)', wide: true },
            { src: '/works/portfolio/2026/oven-dryness-en.jpg', alt: 'Dryness slider concept screen', caption: 'Concept screen added while assembling the portfolio: dryness as a progress bar, with temperature and time recalculated automatically', wide: true },
            { src: '/works/portfolio/redraw/oven-state-grid-en.jpg', alt: 'Several AI-generated baking results', caption: 'Several results at once, each with its time and temperature (AI-generated images as placeholders; not validated predictions)' },
          ], stacked: true },
        { kicker: 'All-in-one · In-oven monitoring', title: 'While baking, a camera checks against the prediction', text: 'Put in raw dough and an in-oven camera photographs it to generate the prediction. During baking it keeps watching and compares with the prediction, adjusting or stopping near the target instead of simply running out the timer. Imaging inside a hot oven is hard, but not impossible: Samsung, Anova and AEG already sell ovens with in-cavity cameras.', images: [
            { src: '/works/portfolio/redraw/oven-ai-steps-en.jpg', alt: 'Insert food, auto-capture, generate prediction', caption: 'Insert → auto photo inside → several previews → compare as it bakes and stop near the target (proposed flow, redrawn)', wide: true },
            { src: '/works/portfolio/oven-state-timing/bake-sequence.jpg', alt: 'Predicted sequence from raw to baked', caption: 'Predicted sequence from raw to baked (AI-generated)', small: true },
          ] },
        { kicker: 'Data · Lab baking records', title: 'Learning the bake as a timeline', text: 'The predictions are not drawn from nothing: a company would bake at scale in its lab, recording shape and color at each time and temperature, so a model learns one continuously changing image timeline. Adjusting a setting means moving along that timeline.', points: [
            'For now AI-generated images stand in; next, 3D models of raw and baked bread for controlled stimuli',
          ], images: [
            { src: '/works/portfolio/oven-state-timing/data-pipeline-en.svg', alt: 'From lab data to an image timeline', caption: 'Data → image timeline → user setting', wide: true },
          ], stacked: true },
      ],
      href: '/works/oven-state-timing',
    },
    {
      id: 'alive-energy-link',
      market: {"title": "Use case and alternatives", "scene": "Main scenario: the power strip under a desk or on a kitchen counter is full of plugs. You want to unplug one appliance but cannot tell which cable leads where, and you cannot see which appliance is drawing power. Today people trace the cable by hand, label the plugs, or switch to a smart plug with energy monitoring and check on the phone. Two things get in the way: the information lives on the phone, which does not help while you stand at the strip; and every appliance has its own indicator lights that do not match each other. What they want: a glance at the strip shows which outlet is in use, how much it draws, and which appliance it belongs to.", "notDo": "Scheduling appliances by electricity price or switching them remotely; whole-home energy management.", "task": "Without taking out the phone, see at a glance what each appliance is doing, how much it draws and which outlet it is on.", "columns": ["Approach", "Example", "Which devices it covers", "A shared language across appliances?"], "rows": [["Smart power strip with energy monitoring", "TP-Link Kasa HS300", "The strip only; data in the phone app", "No"], ["Strip whose outlet lights change color with power", "Shelly Power Strip 4 Gen4 (announced 2025)", "The strip only; each outlet’s light goes green, yellow, red with consumption by default (0, 50 and 100% of a set limit)", "No; the color is a share of the limit, not tied to an appliance"], ["Smart-home energy overview", "Samsung SmartThings Energy", "Several connected appliances; monthly use and expected bill on the phone", "Summed up in the app only; nothing matches on the devices themselves"], ["A device’s own light ring", "Amazon Echo", "One device; colors show listening, notifications, mute and so on", "Only among Echo devices: every Echo uses the same light meanings, but they show the device’s own state, not other appliances"], ["Tapping the phone on an appliance", "Huawei HarmonyOS Connect tap (碰一碰)", "The phone and one NFC-tagged appliance: a tap opens network setup and a control card", "No; the exchange stays between the phone and one device, with no shared expression across appliances"], ["Power cord that glows with use (research)", "Power-Aware Cord (Gustafsson & Gyllenswärd, CHI 2005)", "One cord; the cable itself glows brighter as more power flows", "Only along one cable, not tied to the appliance body; no shared language across appliances"], ["ALIVE", "—", "Strip, kettle and microwave; rings on the devices themselves", "Yes: an outlet’s ring and its appliance share a color and change together; each appliance also places information for how it is used (kettle on top, microwave by tapping the phone)"]], "ours": "ALIVE", "gap": "At the single-product level this exists: in 2025 a maker announced a strip whose outlet lights change color with consumption (ALIVE dates from 2023–2024), which shows makers think reading power at the strip is worth a production product. ALIVE aims at a system rather than one strip: the strip is the entry point, and the light ring is a language several appliances share, matched by color and changing together, so separate machines answer each other as if alive. Smart-home platforms gather devices on the phone; devices sharing one light-based expression on their own bodies was not confirmed in the sources listed here.", "risk": "Every appliance needs a ring and a link to the others, which one brand alone can hardly cover across a home. Color alone is hard for people with color-vision deficiency (about 5% of Japanese men, per the Japanese Ophthalmological Society; some color pairs are hard to tell apart), so brightness, length or shape should carry the same information, tested with the real light source (the kettle already shows water level by ring length). This is an industrial-design concept with no working prototype.", "sources": [["Kasa HS300", "https://www.kasasmart.com/us/products/smart-plugs/kasa-smart-wi-fi-power-strip-hs300"], ["Shelly: Power Strip Gen4 documentation", "https://us.shelly.com/blogs/documentation/shelly-power-strip-gen4"], ["Samsung: SmartThings Energy", "https://www.samsung.com/ca/home-appliances/smartthings/energy"], ["PCWorld: Amazon Echo light meanings", "https://www.pcworld.com/article/578763/what-the-flashing-lights-on-your-amazon-echo-mean.html"], ["ITHome: HarmonyOS Connect tap-to-pair (Chinese)", "https://www.ithome.com/0/588/251.htm"], ["Gustafsson & Gyllenswärd: The Power-Aware Cord (CHI 2005 EA)", "https://doi.org/10.1145/1056808.1056932"], ["Japanese Ophthalmological Society and Japan Ophthalmologists Association: request on congenital color-vision deficiency (2013, Japanese)", "https://www.gankaikai.or.jp/info/20131024_colorvision.pdf"]], "checked": "checked 2026-12-09; researched from public sources, not used hands-on", "sceneImage": {"src": "/works/scene/alive.jpg", "alt": "Cords tangled on a power strip under a desk; a hand reaches in to find the right plug", "note": "Scene illustration generated with AI"}},
      motto: 'When people can see how much power their appliances draw, they care more about the environment.',
      title: 'ALIVE: A Unified Identity for Home Appliances, Built on a Light Ring',
      type: 'Industrial design / Appliance system',
      category: 'Industrial design / Smart appliances',
      year: '2023–2024',
      period: '2023–2024 · Independent project after my bachelor’s degree',
      status: 'Industrial design concept',
      role: 'Solo: product definition, research, form and CMF, light-ring interaction, C4D modeling and rendering',
      methods: 'Socket-use problem review, household power-distribution survey, ergonomics analysis, C4D modeling and animation',
      next: 'Industrial-design concept · renders, structure, and light-ring animation completed; no functional prototype.',
      evidence: 'Research listed 11 power-strip problems, grouped into 3 core ones; color bands follow the power distribution of common appliances. A concept, with no working prototype.',
      description: 'Starting from the power strip, one light ring links the strip, a kettle, and a microwave: the light color shows power use, and the rings change in sync, so the machines feel linked, almost alive.',
      question: 'Plugs crowd the power strip, so unplugging one appliance means hunting for the right cable, and nobody can see which appliance uses the most power. Each appliance blinks its own indicators, unrelated to the others.',
      process: [
        [
          'Power strip: color shows power',
          'Color follows power, so you find the plug in a tangle; idle lights sleep and wake on a light tap.',
        ],
        [
          'Between machines: rings in sync',
          'When an appliance runs, its ring and the ring on its outlet change together, answering each other as if alive.',
        ],
        [
          'Kettle: information on top',
          'People look down at kettles, so level and temperature sit on the lid ring.',
        ],
        [
          'Microwave: tap to set',
          'The circle on the phone matches the knob\'s circle; tap to send time and temperature.',
        ],
      ],
      processIcons: ['plug', 'refresh', 'eye', 'phone'],
      outcomes: [
        'All three appliances use the same light ring, so their states match up.',
        'Each appliance then places information to suit its use: the kettle on top, the microwave by phone tap.',
      ],
      image: '/works/portfolio/2026/alive-family.jpg',
      cover: '/works/portfolio/covers/alive.jpg',
      gallery: [],
      modules: [
        { kicker: 'Start · Power strip', title: 'Color tells power use and finds the plug', text: 'The survey listed 11 socket problems, such as “can’t find the right plug in tangled cables” and “can’t tell which socket is drawing power.” Socket rings change color with power. Low-power appliances are more common at home, so colors change faster between 0 and 300 W. Color also shows at a glance which appliance is drawing the most power right now.', points: [
            'Infer the right plug from power use when cables are tangled',
            'Sleep after 10 seconds, wake by the vibration of a light tap, to save the lights’ own power',
            'Standard specs and interfaces to reduce waste',
          ], images: [
            { src: '/works/portfolio/redraw/alive-problems-en.jpg', alt: '11 power strip problems and 3 core problems', caption: 'The 11 problems found in the research, narrowed to 3 core problems (reorganized from the 2024 application portfolio)', wide: true },
            { src: '/works/portfolio/alive-2023/power-color-en.svg', alt: 'Color by power', caption: 'Color by power: the bands follow the power ratios of common household appliances surveyed at the time. Appliances at home rarely draw exactly the same power, so each one shows a different shade (redrawn from the original portfolio)', wide: true },
            { src: '/works/portfolio/redraw/alive-power-pie-en.jpg', alt: 'Household appliance power pie chart', caption: 'Appliances researched at the time, by power: most are low-power (a design estimate from typical appliance ratings, not measured data)' },
            { src: '/works/portfolio/2026/alive-mess-off.jpg', alt: 'Tangled cords with the lights off', caption: 'Idle, lights off: which plug feeds which appliance?', half: true },
            { src: '/works/portfolio/2026/alive-mess-on.jpg', alt: 'Rings lit after touching the strip', caption: 'Touch the strip: each outlet lights by power, in the same color as its appliance (red ≈1800 W kettle, yellow ≈300 W microwave; example values)', half: true },
            { src: '/works/portfolio/alive-2023/strip-sketch-use.jpg', alt: 'Use sketches: tap to wake, find the plug by power', caption: 'Use sketches: tap to wake, find the plug by power', small: true },
            { src: '/works/portfolio/2026/alive-strip-exploded.jpg', alt: 'Power strip exploded view', caption: 'Inside: lights, buttons and protection, sensing, control, power conversion', wide: true },
          ] },
        { kicker: 'System · Between machines', title: 'Rings change together, so appliances feel alive', text: 'All three appliances share one light-ring language. While a device runs, its ring changes in sync with its socket’s ring on the strip, giving separate machines a sense of linkage, as if they were alive and answering each other.', images: [
            { src: '/works/portfolio/redraw/alive-three-nodes-en.jpg', alt: 'What each of the three appliance nodes displays', caption: 'What each of the three appliance nodes displays', wide: true },
            { src: '/works/portfolio/alive-2023/ring-sketch.jpg', alt: 'Light-ring structure sketch: light-guide ring above, LED base ring and driver below', caption: 'Light-ring structure sketch: light-guide ring above, LED base ring and driver below', wide: true },
          ] },
        { kicker: 'Kettle · Ergonomics', title: 'People look down, so information goes on top', text: 'Kettles usually sit below eye level, so people look down at them. A side water window means bending knees and back to read it, and people can only sense 100 °C by the boil, not other temperatures. So water level and temperature move to a ring on the lid, and the base ring changes too, answering “is it powered, is it heating?”', images: [
            { src: '/works/portfolio/2026/alive-kettle-levels.jpg', alt: 'Kettle lid ring', caption: 'Top light ring: the lit length shows the water level, the color the temperature', wide: true },
            { src: '/works/portfolio/alive-2023/kettle-ergonomics.jpg', alt: 'Side view versus top view posture', caption: 'Side view versus top view posture' },
            { src: '/works/portfolio/2026/alive-kettles.jpg', alt: 'Lid ring while heating', caption: 'The light ring turns warm while heating' },
          ] },
        { kicker: 'Microwave · Tap to set', title: 'The circle on the phone matches the circle on the machine', text: 'Pick a recipe card on the phone; the circle on the card naturally matches the round knob, hinting that you tap the phone on it to transfer time and temperature by NFC in one go. A progress ring around the knob shows the remaining time and eases waiting. At the time the focus was on expressing temperature and keeping the design language consistent; the idea of “setting by image” later grew into the AI predicted-image oven.', images: [
            { src: '/works/portfolio/2026/alive-microwave-phone.jpg', alt: 'Phone tapped on the knob', caption: 'Hold the phone against the knob to send settings', wide: true },
            { src: '/works/portfolio/2026/alive-microwave-knobs.jpg', alt: 'Time and temperature knobs', caption: 'Top knob sets time, its ring a progress bar; bottom knob sets temperature; press it to switch microwave / oven', wide: true },
          ] },
      ],
      videos: [
        { src: '/works/portfolio/alive-2023/alive-demo.mp4', poster: '/works/portfolio/alive-2023/alive-demo-poster.jpg', caption: 'C4D demo: 0:04 power strip (lights by power, off after 10 s, wake on a light tap) → 0:20 kettle (base, capacity and temperature, blinking prompt) → 0:48 microwave (set time and heat, progress). The source file is low resolution.' },
      ],
      href: '/works/alive-energy-link',
    },
    {
      id: 'factory-planning',
      title: 'Xinfeng Technology Internship: B2B Plant Planning and Brand VI',
      type: 'Internship / Spatial planning',
      category: 'Internship / B2B plant planning & brand',
      year: '2023',
      period: 'Undergraduate internship · Xinfeng Technology (Jan–Feb 2023)',
      status: 'Internship project',
      role: 'Intern: 3D plant modeling and renders, zoning and route marking, logo design and VI extension',
      methods: 'C4D modeling and rendering, Illustrator, visual identity guidelines',
      next: 'Company internship · delivered renders of both floors and the company logo; the VI application pages were extended while preparing this portfolio.',
      description: 'An internship at a maker of precious-metal refining equipment: 3D renders made the plant plan clear and helped align quickly with mechanical designers; I also designed the company logo and extended it into a compact visual identity (VI).',
      question: 'In a B2B project the plan goes back and forth between design, engineering and management, and floor plans with notes are slow to read and easy to misunderstand. On the brand side, the old “Jinxin” (金鑫) mark did not match the company name, appeared only on business cards, and the equipment nameplates were plain white text on black.',
      process: [
        [
          'Align fast with renders',
          'Build both floors in 3D, then confirm zone by zone with the mechanical designers.',
        ],
        [
          'Zones and routes',
          'Mark production, storage and office areas, visitor routes, fire doors and loading doors.',
        ],
        [
          'Brand upgrade',
          'Replace “Jinxin” with a mark built directly from the characters 鑫 (xin) and 丰 (feng), in a deep, steady red.',
        ],
        [
          'Consistent touchpoints',
          'Apply mark, color and type to machine bodies, nameplates and documents, and business cards.',
        ],
      ],
      processIcons: ['cube', 'route', 'pen', 'layers'],
      outcomes: [
        '3D renders replaced floor plans and long explanations, so engineers could confirm or flag problems straight from the image.',
        'The mark changed from a business-card-only “Jinxin” to “Xinfeng”, matching the company name, as the company moves from a production plant toward an equipment product brand: under one master brand, products are named by business line and equipment type, so the equipment shows whose it is.',
      ],
      image: '/works/portfolio/factory-safety-vi/factory-first-floor.jpg',
      cover: '/works/portfolio/covers/factory.jpg',
      gallery: [],
      modules: [
        { kicker: 'B2B communication · Plant planning', title: 'Renders instead of explanations: faster alignment with the mechanical designers', text: 'I built both floors in C4D with zones and routes marked, then walked the mechanical designers through equipment positions and aisles zone by zone. Compared with floor plans and notes, they could point at problems directly on the render instead of going back and forth in writing.', points: [
            'Ground floor: production, storage, parts and service areas',
            'Upper floor: production, visitor route and offices',
            'Fire doors, loading doors and other safety-related positions marked',
          ], images: [
            { src: '/works/portfolio/factory-safety-vi/factory-second-floor.jpg', alt: 'Upper-floor plant planning render', caption: 'Second floor: production area, visitor route and offices kept separate', wide: true },
          ] },
        { kicker: 'Brand upgrade · From “Jinxin” to “Xinfeng”', title: 'The mark finally matches the company name', text: 'Before, the company used a rotating hook mark that read “Jinxin”, with green-and-gold business cards: the name did not match, the thin lines blurred at nameplate size, and the colors felt like a trading firm or jeweler. In the new mark three sectors stand for the three 金 of 鑫 with 丰 below; a deep red with a touch of black, alongside ink black and steel gray, reads as an industrial equipment maker.', images: [
            { src: '/works/portfolio/xinfeng/vi-upgrade.jpg', alt: 'Before and after (VI applications extended while preparing this portfolio; same below)', caption: 'Before and after (VI applications extended while preparing this portfolio; same below). Boards are in Chinese, as designed for a Chinese client', wide: true },
          ] },
        { kicker: 'Brand planning · One master brand', title: 'Set the rules, then carry them to the machine and every touchpoint', stacked: true, text: 'The originals already paired the mark with “Xinfeng Chemical” and “Xinfeng Metallurgy”; I made that a rule: one mark, only the name changes. Equipment is coded by category (EL electrolysis, IN melting and casting, EX extraction), with consumables as accessories. On the same electrolysis unit I compared three stages: old mark, logo swap only, and unified identity. Only the last shows which type of Xinfeng equipment it is, and which unit. Setting the rules first and then applying them everywhere is a habit I later carried into product planning.', points: [
            'Machine: mark fixed at top left, category and model at right, divided by a red rule',
            'The document code on the nameplate matches the manual cover, so the right manual and drawings can be found from the machine',
            'Only three uses: machine, nameplate with documents, business card',
          ], images: [
            { src: '/works/portfolio/xinfeng/vi-brand.jpg', alt: 'Master brand and business lines', caption: 'Master brand and business lines' },
            { src: '/works/portfolio/xinfeng/vi-machine.jpg', alt: 'One machine, three stages (machine body is an AI-generated base image)', caption: 'One machine, three stages (machine body is an AI-generated base image)', wide: true },
            { src: '/works/portfolio/xinfeng/vi-nameplate.jpg', alt: 'Nameplate linked to technical documents', caption: 'Nameplate linked to technical documents (portfolio-stage application proposal)' },
            { src: '/works/portfolio/xinfeng/vi-card.jpg', alt: 'Business card', caption: 'Business card' },
          ] },
      ],
      href: '/works/factory-planning',
    },
    {
      id: 'corporate-vi',
      title: 'Linkeen VI: Corporate Identity Course Project',
      type: 'Course project / Corporate identity',
      category: 'Course project / Logo & VI standards',
      year: '2022',
      period: '2022 · Undergraduate course · Corporate Identity Design',
      status: 'Course project',
      role: 'Solo: logo design, construction grid, and VI manual layout',
      methods: 'Logo construction in Illustrator, color and typography standards',
      next: 'Undergraduate course project; not used as a real brand.',
      description: 'An undergraduate course project: a graphic mark for “Linkeen” (力肯高科), documented in a 43-page visual identity (VI) manual. The mark later evolved into my personal logo.',
      question: 'A text-led logo is hard to recognize on its own and hard to keep consistent across business cards, signage and documents. The company needed a graphic mark that reads as steady and reliable.',
      process: [
        ['Distill the mark', 'Built on the letter K, using negative space and a triangle rising from the base to express steadiness and upward growth.'],
        ['Set the standards', 'Fixed the mark’s construction with grid and proportion drawings, and unified color, typeface and Chinese–English lockups.'],
        ['Apply it', 'Documented usage across application scenarios in the manual.'],
      ],
      processIcons: ['pen', 'grid', 'book'],
      outcomes: [
        'Developed a stand-alone graphic mark from a text-led logo, with construction-grid and Chinese–English lockup standards.',
        'Completed the logo, construction drawings and a 43-page VI manual.',
      ],
      image: '/works/portfolio/redraw/vi-cover.jpg',
      cover: '/works/portfolio/covers/corporate-vi.jpg',
      gallery: [
        { image: '/works/portfolio/redraw/vi-rationale-en.jpg', alt: 'Logo concept rationale showing the geometric K mark and its construction', caption: 'Logo development: from a text-led logo to a geometric K mark; the triangle at the base stands for upward growth.' },
        { image: '/works/portfolio/redraw/vi-grid-en.jpg', alt: 'Geometric construction grid for the corporate logo', caption: 'Construction drawing: grid and proportion rules for using the mark.' },
        { image: '/works/portfolio/redraw/vi-wordmark-en.jpg', alt: 'Chinese and English corporate logo combinations', caption: 'Lockups: several ways to combine the Chinese and English names with the graphic mark.' },
      ],
      href: '/works/corporate-vi',
    },
    {
      id: 'sapporo-tram',
      title: 'Making Sapporo Streetcar Ads More Appealing: The Old Car for History, the New Car for the Future',
      type: 'University–city collaboration / Vehicle advertising',
      category: 'Visual communication · University–city collaboration',
      year: '2025–2026',
      period: 'Graduate school · collaboration project',
      status: 'Proposals for 50 companies (49 shown online) · Interactive prototype',
      role: 'Solo: problem finding, old/new pairing proposal, artwork for 50 companies, wrap alignment and the interactive exhibit (background, support and review by Sapporo-shi Kotsu Jigyo Shinko Kosha)',
      methods: 'Old/new pairing concept, per-company proposals, company survey design (planned)',
      next: 'Proposals made for 50 companies; questionnaire return rate, actual placement and viewer attention have not been measured yet.',
      description: 'Early talks with the operator suggested few companies advertise on Sapporo’s new Sirius streetcar. This proposal makes car-body ads more appealing: for one company, the old car shows its history and the new car its outlook. When the two appear on the same street, the contrast catches people’s attention, prompts them to compare, and makes them want to take a photo.',
      question: 'The new low-floor car has a strong body design and broad dark windows, leaving little room for brand colours and large pictures, and companies have few examples to go by.',
      process: [
        ['Pair old and new', 'Give a company’s past to the old car and its next step to the new one.'],
        ['A proposal per company', 'Draw each invited company its own pair, so the survey can be answered by looking at it.'],
        ['Street exhibit', 'A simulated street where the wraps change every 30 seconds.'],
      ],
      outcomes: [
        'The question to test: does the pair draw more attention and photos than one car, and does it make companies more willing to place ads on the new car?',
        'Return rate, placement and attention have not been measured.',
      ],
      image: '/exhibits/sapporo-tram/paired-photography.webp',
      cover: '/works/portfolio/covers/sapporo-tram.jpg',
      gallery: [],
      href: '/works/sapporo-tram',
    },
    {
      id: 'fridge-timeline',
      market: {"title": "Use case and alternatives", "scene": "Main scenario: a busy household of two or three comes back from shopping, unpacks on the kitchen counter, and pushes things into the fridge. Today they rely on memory or type items into the fridge app. Two things get in the way: typing is tedious, so people soon stop; and once the fridge is full they forget where things are, items at the back are forgotten and end up thrown away. What they want: know what is in the fridge, where it is and when to eat it, without making an effort to remember.", "notDo": "Nutrition analysis and recipes; online restocking.", "task": "Know what is in the fridge, where it is and what is about to expire, without having to remember.", "columns": ["Approach", "Example", "How items get logged", "Where to put it, where to find it", "Expiry reminders"], "rows": [["Zones + phone app", "Common across the 10 fridges reviewed (2023)", "Typed in by hand", "Memory", "Only for items typed in"], ["Camera recognition", "Samsung Bespoke AI fridge (AI Vision Inside, 2024)", "Recognized as items go in and out; 33 fresh foods", "Not mentioned in public material", "Dates entered by hand; list shown on the door screen"], ["Real-time AI recognition and analysis", "Haier Casarte AI fridge (2025–2026)", "Recognized automatically by the “AI eye” when put in: over 210 kinds at launch in 2025, over 2,000 in a 2026 report", "Not mentioned in public material", "Pushes expiry reminders, syncs across devices; also health recipes and freezing and thawing tuned to each food"], ["Barcode scan to a shopping list", "GE Profile fridge with Kitchen Assistant (announced January 2026; the maker said US sales would start in April)", "A barcode scanner built into the outside dispenser reads what has run out and adds it to a shopping list; what is inside is checked through on-demand photos of the crisper drawers", "Not mentioned in public material", "Not mentioned in public material"], ["Recognition with a large AI model", "Samsung Bespoke AI Family Hub, AI Vision rebuilt on Google Gemini (shown at CES 2026; 2026 model launched in Korea on 19 March 2026; rolled out to US models as a software update from May 2026)", "Recognizes items going in and out, now beyond the few dozen pre-learned foods to more produce and packaged goods, including hand-labeled containers; the freezer is still not covered; features vary by model and region", "Not mentioned in public material", "Not mentioned in public material"], ["Fridge Light Finder (this design, 2023)", "—", "Scanned one by one on the counter before going in (infrared code + image recognition, concept)", "Angled strip outside the door + shelf light zones inside guide where to put and where to find, in two steps; “new on the right, old on the left”", "Phone list and expiry reminders; printed labels on food (concept, not built)"]], "ours": "Fridge Light Finder (this design, 2023)", "gap": "For logging, production AI fridges now do better than this design: put food in and it is recognized, with no change of habit, plus real-time expiry analysis and recipes. What the public material reviewed does not describe is where to put things and where to find them; once the fridge is full, people still search. The 2026 products follow the same line: GE moved a scanner to the outside of the door, but it records what to buy; Samsung’s Gemini recognition, launched in Korea in March 2026 and rolled out in the US in May 2026, widens what can be recognized and says nothing about recording where things are. How quickly people actually find food has not been compared between these products and this design. This design focuses on position and order, guiding placing and finding with light in two steps; in an image-based simulated comparison with 20 people in two groups, finding a given item took 44 s on average with an ordinary fridge and 15 s with light guidance.", "risk": "Counter scanning adds an accessory and an action, while recognizing items on the way in needs no change of habit. As real-time AI recognition spreads, that step matters less; what remains meaningful in this design is the light guidance and the new-right, old-left order. This is a 2023 undergraduate graduation project, with only a C4D animation and a 1/4 light model. The new-right, old-left order needs the whole household to follow it, and whether it lasts has not been tested in a real home.", "sources": [["Tom’s Guide 2024-01-04 (Samsung AI Vision Inside)", "https://www.tomsguide.com/news/samsung-unveils-2024-bespoke-family-hub-refrigerator-with-vision-ai-heres-what-it-can-do"], ["Geekpark 2025-06-26 (Casarte, Chinese)", "https://www.geekpark.net/news/350884"], ["China.com 2026-08-21 (Casarte, reprinted maker publicity, Chinese)", "https://mtz.china.com/touzi/2026/0821/260650.html"], ["Business Wire 2026-01-02 (GE Profile Kitchen Assistant)", "https://www.businesswire.com/news/home/20260102642086/en/GE-Profile-Unveils-Game-Changing-Smart-Refrigerator-with-Kitchen-Assistant-Revolutionizing-Grocery-Shopping-and-Meal-Planning"], ["heise online (CES 2026, Samsung Gemini fridge)", "https://heise.de/-11135459"], ["Samsung Newsroom Korea 2026-03-19 (2026 Bespoke AI Family Hub, Korean)", "https://news.samsung.com/kr/%ec%82%bc%ec%84%b1%ec%a0%84%ec%9e%90-ai-%ec%8b%9d%ec%9e%ac%eb%a3%8c-%ea%b4%80%eb%a6%ac-%ea%b0%95%ed%99%94%ed%95%9c-2026%eb%85%84%ed%98%95-%eb%b9%84%ec%8a%a4%ed%8f%ac%ed%81%ac-ai-%ed%8c%a8%eb%b0%80"], ["Samsung Newsroom 2026-05-11 (Gemini AI Vision update)", "https://news.samsung.com/global/samsung-expands-ai-capabilities-of-bespoke-ai-refrigerator-family-hub-with-major-updates"], ["UNEP Food Waste Index Report 2024 (key messages)", "https://wedocs.unep.org/bitstream/handle/20.500.11822/45275/Food-Waste-Index-2024-key-messages.pdf?sequence=8"], ["Consumer Affairs Agency, Japan: FY2023 food loss estimate (2025-06-27, Japanese)", "https://www.caa.go.jp/notice/entry/042653/"], ["Ministry of the Environment, Japan: food loss guide, data volume (2025-03, p.3, Sendai 2019 survey; Japanese)", "https://www.env.go.jp/content/000303187.pdf"], ["QUT News: Farr-Wharton (Urban Informatics Research Lab)", "https://www.qut.edu.au/news?news-id=93835"]], "checked": "checked 2026-12-07; 2026 products and the problem-size data checked 2026-12-09; public material and press reports, not used hands-on; Casarte features as described by the maker", "sceneImage": {"src": "/works/scene/fridge.jpg", "alt": "Home from work, holding a grocery bag and opening a fridge that is already full", "note": "Scene illustration generated with AI"}, "background": "How big the problem is: UNEP estimates that about 1.05 billion tonnes of food were wasted worldwide in 2022, 60% of it (631 million tonnes) in households. Japan’s food loss in FY2023 was 4.64 million tonnes, 2.33 million of it from households — about half. In a 2019 household survey in Sendai, untouched food was thrown away mostly because it had “deteriorated” (62.5%) or “passed its date” (24.4%; n=1,776 recorded reasons, not respondents), which points to how food is stored and when it gets eaten. Research at QUT sorts household food waste into three causes, one of which is not knowing where things are — food that goes unseen often goes uneaten. That is the part this design targets."},
      motto: 'You don’t need to remember where things are or when they expire.',
      title: 'Fridge Light Finder: Quick Food Management with a Counter Scanner and Light Guidance',
      type: 'Product system / Food management',
      category: 'Product system / Food management',
      year: '2022–2023',
      period: '2022–2023 · Undergraduate graduation project',
      status: 'Graduation project · animation, model and image-based test',
      role: 'Solo: competitor review, problem definition, behavior flow, form and CMF, light interaction, C4D animation, 1/4 light model',
      methods: 'Review of 10 fridges, behavior-flow analysis, anthropometric sizing, C4D modeling and animation, 1/4 light model, image-based controlled search comparison',
      next: 'Undergraduate graduation project · C4D flow animation and 1/4 light model completed, plus an image-based search comparison; label printing not built, recognition accuracy and use of a physical unit not tested.',
      evidence: 'Image-based controlled test with 20 people: the light-guided group found the item in 15 s on average (44 s for an ordinary fridge), satisfaction 4.5 vs 3.2 (1–5); plus a review of 10 fridges on the market.',
      description: 'Connects the whole path food takes into the home: scan items while sorting them on the counter next to the fridge, then lights guide where to store them and where to find them later.',
      question: 'Busy two- or three-person households often push groceries into the fridge bag and all. Once it fills up, things get lost, items in the corners are forgotten, and food expires. The 10 fridges reviewed had zones and apps, but logging was tedious and none helped people find things quickly.',
      process: [
        [
          'Scan on the counter',
          'Log each item while unpacking on the counter, before it goes into the fridge.',
        ],
        [
          'Pickup-code order',
          'Shelves by type; on each shelf, new items go right, so nobody has to remember where things are.',
        ],
        [
          'Two-step light guide',
          'A door strip shows which door; a shelf light inside shows which spot.',
        ],
        [
          'Find and take out by phone',
          'Find an item and its date on the phone; its spot lights up.',
        ],
      ],
      processIcons: ['camera', 'pin', 'light', 'phone'],
      outcomes: [
        'Order drives efficiency: one rule, new on the right and old on the left, plus two steps of light, so people don\'t need to remember where each item is. In the image-based test, the light-guided group found the named item in 15 s on average, against 44 s for the ordinary-fridge group.',
        'Registration happens while sorting on the counter after coming home, not after items are already inside. AI fridges with built-in cameras are now tackling registration too, so the part that remains this project\'s own is the light guidance above.',
      ],
      image: '/works/portfolio/redraw/fridge-storyboard-en.jpg',
      cover: '/works/portfolio/covers/fridge.jpg',
      gallery: [
        { image: '/works/portfolio/2026/fridge-kitchen.jpg', alt: 'Fridge in a kitchen render', caption: 'Fridge right beside the counter' },
        { image: '/works/portfolio/2026/fridge-cmf.jpg', alt: 'Four color options', caption: 'CMF: four body colors' },
        { image: '/works/portfolio/fridge-timeline-system.jpg', alt: 'A 2026 AI-assisted reinterpretation of the concept, not the original 2023 design', caption: 'A 2026 AI-assisted reinterpretation of the concept, not the original 2023 design; labels in Chinese', wide: true },
      ],
      videos: [
        { src: '/works/portfolio/fridge-2023/flow-demo.mp4', poster: '/works/portfolio/fridge-2023/flow-demo-poster.jpg', caption: 'C4D flow animation (2023): detach the scanning terminal → scan on the tabletop → light zones inside guide you → L-shaped light strip on the outside of the door.' },
        { src: '/works/portfolio/fridge-2023/scan-view.mp4', poster: '/works/portfolio/fridge-2023/scan-view-poster.jpg', caption: 'Scanning view: placing items into the scan area one by one.' },
      ],
      research: { sample: 'A review of 10 fridges on the market (Samsung, Haier, Xiaomi, Midea, Konka, AUX, Chigo, Casarte, Damier, Viomi) found 6 problems; 3 of them set the design direction. An earlier questionnaire sketched the users and set the starting direction (proportions only; the thesis did not record the sample size). A controlled comparison followed: 20 participants of varied ages and household types were split into two groups. Using images of a crowded fridge interior, one group searched an ordinary fridge and the other a fridge with light guidance; the time to find a named item was recorded, and satisfaction was rated on a 1–5 scale.', metrics: [['44 → 15 s', 'Average search time', 'Ordinary fridge → light guidance'], ['3.2 → 4.5', 'Satisfaction (1–5)', 'Group averages, same order'], ['20', 'Controlled comparison', 'Two groups, image-based crowded fridge']], decisions: [
          [
            'Zones don’t keep things tidy',
            'Most fridges have zones but don’t help users stay organized → fixed places plus light guidance.',
          ],
          [
            'App entry is unclear',
            'Smart apps exist, but entering and managing food is unclear → move entry to counter scanning.',
          ],
          [
            'Hard to find things',
            'Nothing helps users quickly find stored items → two-step light location outside and inside.',
          ],
        ], charts: [
          { title: 'What matters in a smart fridge (multiple choice)', unit: '%', total: 100, bars: [['Freshness & odor control', 79.5], ['Low energy use', 75.3], ['Digital controls', 44.6], ['Food management', 33.3, true], ['Remote control', 12.8]], note: 'Food management ranked only fourth: logging has to be effortless or people will not use it.' },
          { title: 'Would a phone app help?', unit: '%', total: 100, bars: [['Yes', 65.8, true], ['No', 34.2]], note: 'So the phone became the main entry point.' },
          { title: 'Want a screen on the fridge?', unit: '%', total: 100, bars: [['Yes', 38.0], ['Don’t mind', 49.7, true], ['No', 12.3]], note: 'Nearly half did not mind: the door screen only supports the phone.' },
          { title: 'Preferred controls', unit: '%', total: 100, bars: [['Touch', 42.6, true], ['Dial', 26.5, true], ['Buttons', 16.9], ['Remote', 10.8], ['Other', 3.2]], note: 'Touch on the door screen; the idle clock keeps a dial you turn to set a timer.' },
        ], limitation: 'Undergraduate graduation project · C4D flow animation and 1/4 light model completed, plus an image-based search comparison; label printing not built, recognition accuracy and use of a physical unit not tested.' },
      modules: [
        { kicker: 'Entry point · Counter scanning', title: 'Log items on the counter, where sorting already happens', text: 'Unpacking and sorting happen on the kitchen counter, not at the fridge, so that is the best moment to log items. The scanner is a separate accessory: it charges magnetically beside the door screen and comes off to the counter, where you scan items one by one before putting them away together.', points: [
            'Infrared code scanning + image recognition; label printing was a concept, not built',
            'Cylinder changed to a square column: one fewer moving joint, and easier to snap back onto the fridge',
            'An outline light shows both that it is working and where the scan area is',
          ], images: [
            { src: '/works/portfolio/fridge-2023/behavior-flow-en.svg', alt: 'Storing and taking-out behavior flow', caption: 'Behavior flow (rebuilt from the graduation project)', wide: true },
            { src: '/works/portfolio/2026/fridge-scan-beam.jpg', alt: 'Scanner projecting a scan area on the counter', caption: 'Placed on a tabletop, projecting the scan area' },
            { src: '/works/portfolio/fridge-2023/thesis-scanner-sketch.jpg', alt: 'Scanner form sketches', caption: 'Form study: cylinder to rectangular column' },
            { src: '/works/portfolio/fridge-2023/model-scanner.jpg', alt: 'Scanner physical model', caption: 'Scanner model' },
          ], stacked: true },
        { kicker: 'Order · Parcel pickup codes', title: 'New on the right, old on the left', text: 'At parcel pickup stations in China, a code like 27-5-3002 (shelf, tier, date, number) finds one package among a thousand or more. A fridge holds far fewer items but needs the same order: shelves by type, and on each shelf items run left to right by arrival. People can\'t remember every position, but they can remember one rule.', points: [
            'Two storage modes for different effort levels: simple mode puts whole bags into large boxes pushed left by date; detailed mode repacks and labels each item',
            'The far left is the oldest, so eat that first',
          ], images: [
            { src: '/works/portfolio/fridge-2023/order-rule-en.svg', alt: 'Pickup-code rule and the new-right old-left arrangement', caption: 'Pickup code → arrangement rule inside the fridge (redrawn)', wide: true },
            { src: '/works/portfolio/redraw/fridge-midterm-concept-en.jpg', alt: 'Midterm review: starting concept', caption: 'Midterm presentation: parcel warehouse management → smart storage management → light guidance' },
          ], stacked: true },
        { kicker: 'Light · Two-step guidance', title: 'Outside: which door. Inside: which spot.', text: 'Once a spot is assigned, the strip on the matching door lights up; it runs along the hidden handle and its shape hints at the opening direction. Inside, the matching shelf zone lights up. Taking items out works the same way: drag an item to “take out” on the phone or door screen, and its door light blinks.', points: [
            'Handle zone set from raised-hand heights of the 5th-percentile Chinese woman to the 95th-percentile man',
            'Screen height worked out from standing eye height and a 40 cm operating distance',
          ], images: [
            { src: '/works/portfolio/2026/fridge-door.jpg', alt: 'Fridge with angled strips by the handles', caption: 'Outside: angled strips beside the handles', wide: true },
            { src: '/works/portfolio/fridge-2023/render-interior-sequence.jpg', alt: 'Shelf zones lighting step by step', caption: 'Inside: the matching shelf light zone turns on, then off once the item is placed' },
            { src: '/works/portfolio/fridge-2023/thesis-ergonomics-sketch.jpg', alt: 'Raised-hand height and handle position sketch', caption: 'Raised-hand height and handle zone' },
            { src: '/works/portfolio/redraw/fridge-handle-survey-en.jpg', alt: 'Survey on preferred fridge handles', caption: 'Survey in the thesis: most respondents preferred a hidden handle, so the guide light lives in its groove', wide: true },
          ] },
        { kicker: 'Interface · Door screen and phone', title: 'The phone is the main entry; the door screen shows only what is needed at the moment', text: 'The door screen stays an accessory to the phone. When idle it is a clock whose hands can be turned to set a timer, with a stack of expiry cards below: the item that expires first sits on top. When the scanner comes off, the screen switches to the flow: show what was just scanned and where it goes, then guide each item in with the two-step light, and take items out by dragging them to “Take out”. The phone does the same jobs in more depth: stock by shelf, find, light up, take out.', images: [
            { src: '/works/portfolio/2026/fridge-ui-door-a-en.jpg', alt: 'Door screen: idle with expiry card, and register', caption: 'Door screen ①②: idle → register', wide: true },
            { src: '/works/portfolio/2026/fridge-ui-door-b-en.jpg', alt: 'Door screen: store and take out', caption: 'Door screen ③④: store → take out (redrawn in 2026 following the original flow)', wide: true },
            { src: '/works/portfolio/2026/fridge-ui-phone-en.jpg', alt: 'Phone: home, find, take out', caption: 'Phone: eat today → find and light up → take out', wide: true },
          ], stacked: true },
        { kicker: 'Prototype · 1/4 light model', title: 'A model where the guidance actually lights up', text: 'The body and doors were built at 1/4 scale from PVC board, with 5 V LED strips set into grooves in the doors. A breadboard and switches on the back light each strip separately, to show where the two-step guidance appears and how it looks.', images: [
            { src: '/works/portfolio/redraw/fridge-sketches-en.jpg', alt: 'Concept sketches from the thesis', caption: '8 of the 15 concept sketches in the 2023 thesis', wide: true },
            { src: '/works/portfolio/redraw/fridge-model-process-en.jpg', alt: 'Making the 1/4 model', caption: 'From PVC board to the finished light model (photos from the thesis)', wide: true },
            { src: '/works/portfolio/fridge-2023/model-full.jpg', alt: '1/4 fridge model with scanner', caption: 'Body and scanner (2023 photos, upscaled and denoised in 2026; shapes unchanged)' },
            { src: '/works/portfolio/fridge-2023/model-lit.jpg', alt: 'Door strips lit', caption: 'Door light strips lit individually' },
            { src: '/works/portfolio/fridge-2023/model-open.jpg', alt: 'Model with both doors open', caption: 'Doors open: shelves, door bins and drawers' },
            { src: '/works/portfolio/fridge-2023/model-interior.jpg', alt: 'Light strips inside the model', caption: 'Shelf strips inside' },
            { src: '/works/portfolio/fridge-2023/model-wiring.jpg', alt: 'Wiring on the back', caption: 'Rear wiring, with a switch for each strip', wide: true },
          ] },
      ],
      href: '/works/fridge-timeline',
    },
  ],
  ja: [
    {
      id: 'co-creative-ai-training',
      market: {"title": "場面と類似のやり方", "scene": "主な場面：「高級感」「ちょっと特別に」といった言葉で AI に構想を頼むとき。研究では夕食の計画を使った。今はプロンプトを何度も直すか、AI の案をそのまま受け入れている。つまずくのは、AI がその言葉をどう解釈し、何を優先したかが見えないこと。望んでいるのは、細部まで自分で決めなくても、自分の考えに近い結果になること。", "notDo": "調べものや誤字直しなど、正解が決まっているタスク。", "task": "世間一般の理解ではなく、自分の理解に沿って AI に作ってもらう。", "columns": ["やり方", "好みの出どころ", "今回の言葉を AI がどう解釈したか見えるか", "直せる単位", "主導権を誰が決めるか"], "rows": [["長期メモリーとカスタム指示（ChatGPT）", "事前に書く、または過去の会話から蓄積", "メモリーの要約は見られるが、この一言の解釈ではない", "メモリー全体", "初期設定は AI。調整は主にメモリーの編集で行う"], ["選択から好みを学ぶ（Midjourney のパーソナライズ）", "画像の評価・二択、または参考画像をまとめたムードボードから美的プロファイルを学習", "見えない", "プロファイルの切り替えや強さの調整", "AI（選択から学ぶ）"], ["AI が聞き返す（各社の対話製品）", "その場で答える", "AI が質問した部分だけ", "一問一答", "いつ聞くかは AI が決める"], ["実行前に計画を確かめる（Gemini Deep Research）", "AI が調査計画を書き、開始前に編集できる", "これから行う手順。価値の言葉をどう解釈したかではない", "計画全体を、実行の前に", "AI が計画を書き、人はまとめて承認"], ["操作の前に許可を求める（ChatGPT agent）", "頼んだタスク。影響の大きい操作の前に許可を求める", "これから何をするか", "許可・中断・引き継ぎ・停止", "タスクは人が出し、公式説明では AI は影響の大きい操作の前に確認する"], ["本案", "AI が書き出した解釈を見ながらその場で補う", "見える：価値項目ごとの意味・理由・優先順位", "項目ごとに直せる", "AI の解釈を見たうえで、項目ごとに人が決める"]], "ours": "本案", "gap": "前の二つが解くのは「次はもっと分かってくれる」こと。今回 AI があいまいな言葉をどう解釈したかは、やはり見えない。聞き返しは AI が自覚した不確かさしか拾えず、自覚していないずれは質問にならない。計画の確認や操作の許可は、手順と操作の単位で主導権を返すが、「きれい」の意味を自分と AI のどちらが決めるかは問われない。本案はその解釈を見せ、項目ごとにどちらが主導するかを決めてもらう。", "risk": "解釈パネルの分だけ読む量が増える。第 2 段階で比べているのは、まさに三つの画面（対話履歴のみ／AIの解釈を表示／解釈の編集＋判断分担＋例文生成）それぞれの負担。", "sources": [["OpenAI Help Center: Memory FAQ", "https://help.openai.com/en/articles/8590148-memory-faq"], ["Midjourney Docs: Personalization", "https://docs.midjourney.com/docs/personalization"], ["Midjourney Updates: Profiles and Moodboards", "https://updates.midjourney.com/profiles-and-moodboards/"], ["Gemini Apps Help: Deep Research", "https://support.google.com/gemini/answer/15719111"], ["OpenAI: Introducing ChatGPT agent (2025-07)", "https://openai.com/index/introducing-chatgpt-agent/"]], "checked": "2026-12-07 確認"},
      hideParts: true,
      title: 'AI対話の主導権を導くインターフェースの設計と検証',
      type: 'AIインタラクション / 修士研究',
      category: 'AIインタラクション / 修士研究',
      year: '2025–2026',
      period: '大学院在学中・HCIとAI体験',
      status: '修士研究進行中',
      role: '一人で担当：研究設計、調査・実験計画、インタラクション構想、テスト画面',
      methods: '対話条件の場面比較調査、UIシナリオ比較調査、実対話＋視線計測（実施中）',
      next: '第1段階の調査完了・第2段階のUI比較調査を実施中・第3段階の視線計測実験を実施中。',
      evidence: '第1段階の場面比較調査（47名）：料理重視群は対話条件の違いにより敏感（条件評価差 0.97 vs 0.43、Mann–Whitney の U 検定 p=.0021。3群間は Kruskal–Wallis p=.0078）。',
      description: '「きれい」「高級感」のような抽象的な価値の言葉を、AIは黙って推し量っている。画面はその推論をはっきり示し、ユーザーが自分の判断と比べたうえで、項目ごとに誰が主導するか（自分で判断する・AIと相談する・AIに任せる）を決めるよう導く。',
      question: '「高級感」「温かみ」などの感性語を入れると、AIは一般的な解釈で生成しがちで、結果がありきたりになる。ユーザーにはAIの解釈が見えず、直すこともできない。',
      process: [
        ['考えを伝える', '自分の言葉で伝える。「特別」のような言い表しにくい言葉が入りやすい。'],
        ['AIの解釈を見る', '右側パネルが文を価値項目に分け、AIが推測した意味・推測理由・優先順位を示す。'],
        ['ずれに気づく', '自分の考えと照らし合わせ、「意味の限定」と「優先順位の先取り」の二つのずれを見つける。'],
        ['修正する', '一文を補って意味や順番を直すか、項目ごとに誰が判断するかを変える（自分で判断／AIと相談／AIに任せる）。'],
      ],
      processIcons: ['message', 'eye', 'refresh', 'check'],
      outcomes: [
        '目標は、ユーザーが自分なりの解釈を補い、AIの一般的な解釈との隔たりを縮めること。そうなるかは第2・第3段階で検証している。',
        '価値項目ごとに誰が判断するかを選べ、対話全体をAIに任せることも、すべて自分で決めることもしなくてよい。',
        '今後、視線計測で、ずれに気づいた後にパネルを見返して修正するかを確かめる。',
      ],
      image: '/works/portfolio/ai-cocreation-steps-ja.svg',
      cover: '/works/portfolio/covers/ai-cocreation.jpg',
      gallery: [
      ],
      research: { sample: '第1段階の場面比較調査：47名が同じ夕食構想について4種類のAI対話（結論提示型／相談型 × 料理中心／会話・雰囲気まで拡張）を読み、個別に評価した後、4場面を比較して順位づけた。料理と食事場面のどちらを重視するかで三群に分けて比較した。', metrics: [
          ['47名', '場面比較調査', '4条件 × 5項目の評価'],
          ['18 / 6 / 23', '三群の人数', '料理重視／食事場面重視／同程度'],
          ['0.97 vs 0.43', '条件評価差', '料理重視群は対話条件の違いに敏感（p=.0021）'],
        ], decisions: [
          [
            'AIの解釈を見えるようにする',
            '関与できると感じても続けたいとは限らない。AIが曖昧な言葉をどの意味に絞り、何を優先したかをユーザーが確認できる必要がある。',
          ],
          [
            '判断分担を価値項目ごとに',
            '重視するものは人によって違うため、対話全体で一律に決めず、価値項目ごとに誰が判断するかを選べるようにする。',
          ],
        ], limitation: '食事場面重視群は6名のみで探索的な結果。第2段階は画面シナリオへの印象評価で実際の操作ではなく、第3段階の視線計測実験は実施中で、結果は未分析。' },
      modules: [
        { kicker: '研究の流れ', title: '三段階で検証：課題を見つけ、画面を比べ、実際の対話を見る', text: '三段階で順に進める。第1段階（47名）は完了、第2段階のUI比較は実施中、第3段階の視線計測実験は実施中。各段階の内容は下の図のとおり。', stacked: true, images: [
            { src: '/works/portfolio/ai-research-stages-ja.svg', alt: '研究の三段階：場面比較調査、UIシナリオ比較、実対話と視線計測', wide: true },
          ] },
        { kicker: 'テスト画面', title: '左に対話、右にAIの解釈と判断分担', text: '視線計測実験用のテスト画面（開発中）。右側の各カードが一つの価値項目で、AI推測・推測理由・確信度・根拠となったターンを示し、下の三つのボタンで誰が判断するかを選ぶ。下部では現在の設定から次に伝える例文を作れる。対話は模擬キャラクターによるもので、実在の参加者データは含まない。', stacked: true, images: [
            { src: '/works/portfolio/ai-test-ui-turn1-ja.jpg', alt: 'テスト画面：ターン1後の三つの価値項目', caption: 'ターン1後：AIが発話を三つの価値項目に分ける（テスト版の画面を読みやすい大きさに組み直したもの。番号の枠は注記）', wide: true },
            { src: '/works/portfolio/ai-test-ui-turn3-ja.jpg', alt: 'テスト画面：ターン3でずれを確認', caption: 'ターン3：料理の重さ（食べ応え・量・脂）と最初の基準のずれを確認する（テスト版の画面を読みやすい大きさに組み直したもの。番号の枠は注記）', wide: true },
          ] },
        { kicker: 'ビジョン', title: '一度の修正から、先に尋ねるAIへ', text: '修士研究で検証するのは最初の層だけ：画面によって、AIの解釈のずれに気づき、その場で直せるか。当初の構想はもっと先まである。修正を1件ずつ記録してその人の感性プロファイルにまとめ、次の対話ではそれに沿って解釈する。ユーザーの同意があれば、修正前後の対比は学習データにもなり、曖昧な感性語ではまず解釈を示し、必要なら先に尋ねるモデルにつながる。学習させたいのはこの対話の進め方であって、みんなの修正を集めて新しい「平均的な答え」を作ることではない。この部分は研究範囲外で、方向性として残している。', stacked: true, layers: [{ no: '01', title: '本研究', status: '検証中', flow: '思いを書く → AIの解釈を見る → ずれに気づく → 直す → AIが応え直す' }, { no: '02', title: '拡張', status: '未実装', flow: '修正の記録 → 個人の感性プロファイル → 次の対話はプロファイルに沿って解釈' }, { no: '03', title: 'ビジョン', status: '未実装', flow: '同意のうえ修正前後の対を集める → 好みと判断分担を付ける → 曖昧な感性語ではまず解釈を示し、必要なら先に尋ねるようモデルを学習' }], images: [] },
      ],
      href: '/works/ai-judgement',
    },
    {
      id: 'transparent-driving-hud',
      market: {"title": "類似のやり方と先例", "scene": "主な場面：L2 運転支援でしばらく走り、道路が落ち着いていると、運転者はスマホを見たりぼんやりしたりし始める。今はドライバーモニタリングが、視線が十分長く外れたあとで注意喚起する。注意喚起は時間で決まり、その瞬間の道路にリスクがあるかは見ていない。望むのは、注意喚起される前に、道路を見るべきか、どちらを見るかが分かること。", "task": "道路が必要とするときに、自分で視線を見るべき所へ戻す。", "columns": ["やり方", "先例", "本案との違い"], "rows": [["時間で注意喚起するドライバーモニタリング", "量産車の一般的なやり方。UN R171 は時速 10 km 超で、視線が外れてから遅くとも 5 秒で注意喚起を求める", "外れていた時間だけを見て、その瞬間の道路のリスクは見ない"], ["アンビエントライトで方向を示す", "メルセデス・ベンツのアクティブブラインドスポットアシスト：アクティブアンビエントライト装備・警告設定時、警告とともに車内のライトも点灯", "警告の瞬間に使い、方向は左右だけ"], ["フロントガラス下端の表示", "BMW Panoramic Vision（2025 年 iX3 で量産）", "位置は近い（フロントガラス下端）が、出すのは主な運転情報と運転者が選んだ内容で、道路のどこを見るかは示さない"], ["AR-HUD で対象に重ねる", "ファーウェイ AR-HUD（視野 13°×5°）", "視野が限られ、位置合わせと遅延の要求が高い。本案は下端のアイコンと方向だけ"], ["ライトバーで運転交代を求める（研究）", "Borojeni ら、AutomotiveUI 2016", "高度自動運転での交代の瞬間が対象で、L2 の予防的な提示ではない"], ["状況に応じて監視を調整（研究）", "AttenD2.0（Ahlström ら、2021）", "裏側で判断し、運転者には理由が見えない"], ["運転は人のまま、危ないときだけ車が補う", "トヨタ Guardian（CES 2019）：人の操作を置き換えず、増幅する", "危険の瞬間に働き、それ以外の時間は見るものがない"], ["運転者を見守り、必要なら車を止める", "マツダ Co-Pilot：車内カメラで脇見や眠気を検知し、異常時は減速して停止", "見るのは運転者の状態で、道路のどこを見る価値があるかではない"], ["本案", "—", "緊急のリスクがない瞬間にどこを見るかを示す。案 C は先に見たかを判断し、覚えたら退く"]], "ours": "本案", "gap": "量産のやり方は警告の瞬間に出るか、通常情報を出すだけ。研究での状況判断は裏側にとどまる。Guardian と Co-Pilot も人が運転し続けることを前提にするが、働くのは危険の瞬間か運転者の状態に対して。警告の前にどこを見るかを伝え、運転者がすでに見たかどうかで変わる――道路を見ること自体に意味を感じられる――という一連のやり方は、今回調べた資料の範囲では見当たらなかった。", "risk": "提示が多ければ、それ自体が注意をそらす。そのため提示は車がすでに減速したり進路を譲ったりしている場面に限り、覚えた種類は出さない。効果は VR 実験で確かめる。", "sources": [["メルセデス・ベンツ取扱説明書：アクティブブラインドスポットアシスト", "https://moba.i.mercedes-benz.com/baix/cars/223.9_mbux_2021_a/en_GB/page/ID_680f413b4fde9a2b354ae36578d07aff-2bd0ae761c91654fac190d2b48da110e-en-GB.html"], ["BMW Group: World Premiere BMW iX3 (2025-09)", "https://newsroom.bmwgroup.com/global/world-premiere-bmw-ix3-en"], ["Huawei: AR-HUD at IAA Mobility 2021", "https://www.huawei.com/en/news/2021/9/huawei-ar-hud-iaa-mobility-2021"], ["Borojeni et al., AutomotiveUI 2016", "https://dblp.org/rec/conf/automotiveUI/BorojeniCHB16.html"], ["Ahlström et al., AttenD2.0 (IEEE T-ITS 2021)", "https://www.saferresearch.com/node/2781"], ["Toyota Newsroom: Toyota Guardian (CES 2019)", "https://global.toyota/en/newsroom/corporate/26069806.html"], ["Mazda: Mazda Co-Pilot Concept", "https://www.mazda.com/en/innovation/technology/co-pilot/"], ["IIHS: Drivers quickly learn to skirt limits set by partial automation (2024-09)", "https://www.iihs.org/news/detail/drivers-quickly-learn-to-skirt-limits-set-by-partial-automation-systems"], ["Gaspar & Carney, Human Factors 61(8), 2019", "https://trid.trb.org/View/1660980"], ["Gershon, Mehler & Reimer, Traffic Injury Prevention 24(4), 2023", "https://dspace.mit.edu/handle/1721.1/164183"]], "checked": "2026-12-09 確認"},
      title: '道路への注意に価値を置くHMI：自分で運転したくなるために',
      type: '運転支援 / HMIコンセプトとプロトタイプ',
      category: '運転支援 / HMIコンセプトとプロトタイプ',
      year: '2025–2026',
      period: '大学院在学中・運転HMI',
      status: '3案確定・VR実験プログラムは模擬参加者で動作確認済み',
      role: '一人で担当：コンセプトと価値の階層分析、3案の設計（図形・光・音声のせりふ）、VRテスト場面と実験プログラム、法規と量産条件の整理、実験と質問紙の設計',
      methods: '価値の階層分析、法規と量産条件の整理、VR運転テスト場面（Quest 3）、頭部方向の記録（視線計測キット到着後は視線）、3区間の比較実験と事前・事後の質問紙（設計済み・未実施）',
      next: '3案は実験プログラムに実装済みで、模擬参加者による加速走行で動作を確認した。手がかりごとの文字・音声・車の動作の対応はスクリプトで照合している。参加者の募集はまだで、HUDの小さな文字の読みやすさと音声の録音はヘッドセットでの確認が必要。',
      evidence: '3案をVR実験プログラムに実装し、模擬参加者で通し走行を確認。UN R171・GB 47955 など 4 つの法規・標準と 2 つの業界ガイドラインに照らして、設計段階で取捨を決めた（UN R171 は原文を確認、中国の規格は公表資料と解説による整理で、条文ごとの照合ではない）。実際の参加者による実験は未実施。',
      description: '一般的な自動運転は、人が道路に注意を払わなくて済むことを目指す。この研究は逆に、HMIで道路への注意を保ち、自分で運転したくなるよう支える。運転支援が頼もしくなるほど、人は気が緩む。システムが自分の動作を運転者に知らせることは、法規ですでに求められている。この研究が問うのは、同じ法規の範囲で設計した知らせ方で、車の説明にとどまらず、人が自分で見ることを身につけられるか。システムの説明、注意の誘導、ベテラン同乗者の3案をVRの運転場面で比べ、どれが自分で道路を見る力につながり、次は自分で運転したいと思わせるかを確かめる。',
      question: '運転支援に慣れると、道路を車に任せてしまう運転者が少なくない。車が早めに減速するとき、よくあるのはメーターに「車が何をしているか」を表示するやり方だ。理解はできても運転者は傍観者のままで、読むには視線を下げる必要がある。さらにドライバーモニタリングが注意喚起と警告で道路へ呼び戻す。調べた量産車の方式には、自分から道路を見たくなる知らせ方はまだない。「支援が安定するほど道路を車に任せてしまう」点は実地研究が裏づけている。IIHS の 2024 年の 2 研究では、ボルボ Pilot Assist の使用中は自分で運転するときよりスマホを見たり物を食べたりすることが多く、テスラ Autopilot の運転者は 1 週目から 4 週目にかけて 1,000 マイルあたりの最初の注意喚起が 26% 増える一方、段階を上げた警告は 64% 減った（警告をかわすことを覚えた）。Gaspar と Carney（2019）も、部分自動化をオンにすると一回あたりの視線の離脱が長くなると報告している。Super Cruise の分析（Gershon ら、2023）では、システムが運転を返したとき、道路を見ている割合の中央値が 0.91 から 0.69 に下がり、メーターを見る割合は 0.14 から 0.25 に上がった（出典は下）。',
      process: [
        ['知らせ方の段階を分ける', '同じ「減速する」という情報でも、状態を伝える、理由を説明する、見る場所を示す、注意そのものに手応えを持たせる、の段階がある。上に行くほど、運転者自身の力になる。'],
        ['3案で各段階を担う', 'A システムの説明、B 注意の誘導、C ベテラン同乗者。同じ瞬間に出て、どれも法規の告知要件に沿って設計し、伝える相手、情報の内容、道路から視線を外す必要があるかが異なる。'],
        ['覚えたら退く', 'C は運転者が先に見たかをまず判定する。見ていなければ声をかけ、見ていればチェックだけを出す。同じ種類を3回続けて先に見たら、その種類は提示しない。'],
        ['VRで比べる', '提示なし、案ごとの提示、再び提示なしの3区間で走り、興味、次は自分で運転したいか、提示がなくなっても自分で見るかを測る。'],
      ],
      processIcons: ['target', 'message', 'eye', 'alert'],
      outcomes: [
        '同じ法規の範囲で設計した、互いにはっきり違う3案：車が何をしているか（A）、どこを見るか（B）、そこで何が起こりうるか、自分で見られているか（C）。',
        '量産車にある手段だけを使う：約12°×4°のHUD、左右別のアンビエントライト、メーター、音声。車外のARマーカーは量産HUDの視野では届かないため取りやめた。',
        '予想は興味 C＞B＞A、理解と信頼は A が最も高い。実際の参加者による実験で確かめる。',
      ],
      image: '/works/portfolio/hmi/hero-c.jpg',
      cover: '/works/portfolio/covers/driving-hmi.jpg',
      modules: [
        { kicker: '位置づけ', title: '知らせ方はどこまで行けるか', text: 'UN R171 は、組合せ運転支援システム（DCAS）が始めた動作を運転者に知らせることを求めており、この種のシステムを載せた車はこの段階までは必ず行う。違いは知らせ方がどの段階で止まるかにある。車が何をしているかの説明は理解と信頼を生むが、運転者は傍観者のまま。見る場所の指示は指示に従わせるだけで、提示がなくなれば何も残らないかもしれない。本研究の仮説は、注意そのものに手応えがあるとき（見れば何かがあり、先に見れば確かめられ、覚えれば提示が退くとき）に、人は自分から見たくなる、というものだ。', stacked: true, images: [
            { src: '/works/portfolio/hmi/hmi-ladder-ja.jpg', alt: '価値の階層と影響の木', caption: '価値の階層と各案の対応。下の影響の木は設計上の仮説で、実験で確かめる', wide: true, tall: true },
          ] },
        { kicker: '3つの案', title: '同じ瞬間、3つの答え', text: '車は同じことのために減速する。右前方に停車中のバスがあり、その前から人が出てくるかもしれない。3案とも動作の1秒前に出て、法規が求めるメーターの減速アイコンはどの案にもある。', stacked: true, points: [
            'A システムの説明：メーターに2行「車両が早めに減速 / 右前方のバスで視界が遮られている」と通知音 2 回。毎回説明する。読むには視線を下げる必要があり、UN R171 ではメーターを見ることは道路から目を離すことに数えられる。',
            'B 注意の誘導：HUD下端に手がかりの種類のアイコンと方向、その側のアンビエントライトが点く。毎回示し、音も理由もない。',
            'C ベテラン同乗者：画面は B と同じで、約2.5秒の短いひと言を加える。どこで何が起こりうるかだけを言い、車への指示はしない。先に見ていればチェックだけ、覚えた種類は退く。',
          ], images: [
          ], scenes: {"layout": "compare", "note": "同じ手がかり（右前に停まるバス、車は8 km/h減速）での各案の見え方。画面はVRテスト場面から。", "rowsK": ["見る", "聞く", "視線", "先に見たとき", "覚えた後"], "items": [{"img": "/works/portfolio/hmi/frames/cmp-a-ja.jpg", "letter": "A", "title": "システムの説明", "level": "価値階層 2 · 説明", "quote": "「車は何をしていて、なぜ？」 主語は車。", "rows": ["メーターに2行の文字：車の動作＋理由", "通知音 2 回", "メーターを見るため視線が下がる（UN R171 でも道路から目を離したと数える）", "同じように説明する", "同じように説明する"]}, {"img": "/works/portfolio/hmi/frames/cmp-b-ja.jpg", "letter": "B", "title": "注意の誘導", "level": "価値階層 3 · 注意誘導", "quote": "「いま、どこを何を見るか？」 主語は道路。", "rows": ["HUDに手がかりの種類アイコンと方向、右前のライトバーが点灯", "なし", "道路から目を離さない。ただしスマホを見ていると気づかない", "同じように示す", "同じように示す"]}, {"img": "/works/portfolio/hmi/frames/cmp-c-ja.jpg", "letter": "C", "title": "ベテラン同乗者", "level": "価値階層 4 · 注意の価値", "quote": "「そこで何が起こりうる？自分で見られるようになった？」 主語は人。", "rows": ["Bと同じ", "約2.5秒の短い一言：どこで、何が起こりうるか。車の操作は指示しない", "道路から目を離さない。スマホを見ていても聞こえる", "チェックと「うん、見えたね」だけ", "同じ種類を3回続けて先に見たら、その種類は出さない"]}], "foot": [["3案共通", "メーターの減速・進路を譲る動作のアイコン（法規の最低限の告知）、早めの減速そのもの、ドライバーモニタリングと「運転交代」。"], ["予想", "興味：C > B > A。次は自分で運転したい：C が最も高い。理解と信頼：A が最も高い。視線が道路から離れる：A が最も多い。"]]} },
        { kicker: '使用の流れ', title: '道路へ連れ戻し、やがて退く', text: '1回の乗車での C の6つの瞬間：スマホを見ている → ひと言で顔を上げる → 右前方を見る → 車が減速して通り過ぎる → 何回か後には自分から先に見て、チェックだけが出る → その種類はもう提示しない。せりふとアイコンは手がかりの種類と方向ごとに決め、実際に置かれている物と車の実際の動作に対応させ、スクリプトで照合している。', stacked: true, images: [
          ], scenes: {"layout": "steps", "note": "画面はVRテスト場面から。「心の中」は設計時に想定した心理で、実験結果ではない。", "rowsK": ["車", "人", "心の中"], "items": [{"img": "/works/portfolio/hmi/frames/flow-1-ja.jpg", "title": "スマホを見ている", "rows": ["運転支援で安定して走行、右前に停まっているバスに近づく", "メッセージに返信中で、道路を見ていない", "「安定してるし、ちょっとスマホを見よう」"]}, {"img": "/works/portfolio/hmi/frames/flow-2-ja.jpg", "title": "到着 4 秒前：声をかける", "rows": ["短い音声。HUDにバス停アイコン、右前のライトバーが点灯", "声に気づいて顔を上げる", "「どっち？右前か」"]}, {"img": "/works/portfolio/hmi/frames/flow-3-ja.jpg", "title": "右前を見る", "rows": ["早めに減速を始め、メーターに減速アイコン", "バスの前の死角を見る", "「確かにバスの前は何も見えない」"]}, {"img": "/works/portfolio/hmi/frames/flow-4-ja.jpg", "title": "ゆっくり通り過ぎる", "rows": ["8 km/h 落として通過し、その後元の速度へ", "バスの前を見ながら通り過ぎる", "「だから減速していたのか」"]}, {"img": "/works/portfolio/hmi/frames/flow-5-ja.jpg", "title": "何度か後：自分から見る", "rows": ["人が先に見ていたら、チェックと「うん、見えたね」だけ", "バス停に近づくと自分から右前を見る", "「こういう場所は見ればいいんだな」"]}, {"img": "/works/portfolio/hmi/frames/flow-6-ja.jpg", "title": "覚えた後：退場", "rows": ["同じ種類を3回続けて先に見たら、その種類は出さない。メーターには法規の減速アイコンだけ", "促されなくても自分で気を配る", "「言われなくても見るよ」"]}]} },
        { kicker: 'VR実験', title: '提示がなくなっても、自分で見るか', text: 'VRに市街地のルートを作り、6種類の手がかりを置いた：駐車車両の前、バス停、見通しの悪い交差点、路肩の車のドアが開く範囲、自転車、隣の車線で急ブレーキをかける車。ヘッドセットで頭部の向きを記録し、視線計測キットが届けば視線で判定する。VRでは自由に頭を動かせるので、実際の乗車と同じように気が緩む。1回の走行は止まらずに3区間：約5分の提示なし、約12分の割り当てられた案、再び約5分の提示なし。比較の内容は終了後に説明する。', stacked: true, points: [
            '興味と、次は自分で運転したいか（主）：乗車の前後で運転意欲を尋ね、乗車後に興味と「次は自分で運転したい」の項目を加える。',
            '行動：第3区間で第1区間より手がかりを早めに見た割合がどれだけ増えたか。提示に引かれて見たものは数えない。',
            'コスト：提示中に視線が道路を離れた割合、負担、信頼とシステムの理解。',
            '法規に関わる部分は変えない：ドライバーモニタリング、注意、警告、運転交代の要求は3群で同じ。',
            '主な比較は B と C の間に置く。両者は画面が同じで、違いは音声・承認・退場だけである。A と B は位置・内容・伝える経路が同時に異なるため、参照にとどめる。操作チェックとして、感じた注意の価値が C ＞ B ＞ A になるかも確かめる。「方式 → 注意の価値 → 運転意欲」というつながりは、群間の差と、注意の価値と意欲の変化との相関から見るしかなく、裏づけの一つにとどまる。B と C の三つの違いを切り分けるために「C から音声を除いた」群を加えるか、1 週間後に追跡調査をするかは、まだ決めていない。',
            '質問紙は乗車前 14 問、乗車後 30 問で、すべて自作である。完全版には SSQ、NASA-TLX、van der Laan の受容性尺度、信頼尺度、IMI などの既存尺度を入れていたが、現行の簡略版ではすべて外した。その分、先行研究とは比べにくくなり、信頼と負担は各 1 問なのでガードレールとしてしか読めない。自作の項目は、予備実験でまず内的一貫性を確かめる。提示の限界を理解しているかを見る項目もあり、たとえば「提示が出ていないときは、前方はおおむね安全だ」に同意すれば、「提示がなければ安全」という誤解が生まれたことになる。',
          ], images: [
            { src: '/works/portfolio/hmi/hmi-timeline-ja.jpg', alt: '1つの手がかりのタイムライン', caption: '先に見たかは提示の瞬間に判定するので、運転者の行動に応じて変わるのは C だけ', wide: true },
          ] },
        { kicker: '初期の検討', title: '「AIが何を気にしているかを見せる」から始まった', text: '最初のコンセプトは、AIの注意をフロントガラスに描くものだった。最も気にしている対象を一つ囲み、表情と短い言葉を添える。L2の表示制約の中では文字が注意を奪うため、図形・色・方向で表すことにし、HUDの方向バー、ARの路面リング、センター画面の俯瞰の3つの位置を比べた。その後、車外のARマーカーとナビ風のカードも試したが、前者は量産HUDの視野で届かず、後者はナビと変わらなかった。こうして今のHUDアイコン、方向のアンビエントライト、音声にまとまった。', stacked: true, video: { src: '/works/portfolio/hmi/compare_ch1.mp4', poster: '/works/portfolio/hmi/compare_ch1_poster.jpg', caption: '初期の比較デモ：HUDの方向帯／AR路面リング／センター画面の俯瞰' }, images: [
            { src: '/works/portfolio/generated/hmi-risk-overlay.jpg', alt: 'コンセプト図：隣の車と子どものリスク提示', caption: '初期に見送った構想（AI生成のイメージ）：隣の車は「車線変更するかも」、子どもは「道路に飛び出すかも」', small: true }, { src: '/works/portfolio/hmi/attribute-ja.jpg', alt: '初期の図形言語', caption: '初期の図形言語：歩行者／車両／静止障害物／システム × シアン／琥珀／赤' },
          ] },
      ],
      comparison: { title: '法規と設計上の判断', intro: '法規が定めるのは「運転者は道路を見続ける」「システムは知らせ、警告する」「フロントガラスに何を出せるか」で、3案ともその範囲で設計した（設計段階の照合で、車両としての適合確認ではない）。UN R171 は原文を確認した。中国の規格は公表資料と解説に基づき、条文ごとの確認はしていない。', columns: ['要件（要約）', 'この設計での取捨'], rows: [
          [
            'UN R171（DCAS）5.5.4.1',
            'システムが始めた動作は視覚で運転者に知らせる。情報は明確・適時で混乱を招かず、過度の依存を避ける。システムの能力と運転者の責任の理解を助けるべき。',
            '3群ともメーターに減速・進路を譲る動作のアイコンを出す。A の文字、B のアイコン、C の音声は、その告知の上に「なぜ」と「どこを見るか」を加えるもの。',
          ],
          [
            'UN R171 5.5.4.2',
            '関与の判定は視線による。インストルメントパネルは運転に関係する領域に含めない。時速 10 km を超える走行中、視線が離れてから遅くとも5秒で注意し、その後遅くとも3秒で強める。',
            'ドライバーモニタリングはメーターを見ることも道路から目を離したと数える。A でメーターの説明を読むと離脱時間が積み重なり、B と C はそこを解決する。',
          ],
          [
            'NHTSA 車載機器の視覚・手操作による運転者の注意散漫ガイドライン（2013、任意）／JAMA「画像表示装置の取り扱いについて」改訂第3.0版（2004、業界の自主基準）',
            'NHTSA（試験基準）：課題試験で、道路から目を離す 1 回の平均が 2 秒以内、2 秒を超える回が 15% 以下、合計 12 秒以内を、被験者 24 人中 21 人以上が満たすこと。JAMA：走行中の表示操作は、1 タスクの注視時間の合計が 8 秒以内。',
            'どちらも手で操作する車載 UI のための上限で、3案の提示はいずれも操作を求めない。A はメーター上の文字を読むため上限に近づきやすく、B はフロントガラス下端のアイコンを一瞥するだけ、C は音声で見る必要がない。実験では頭部の向きで道路から離れた時間を記録するが、頭部の向きは視線そのものではないため、探索的な目安にとどまり、どちらの基準への適合も示せない。',
          ],
          [
            'GB 47955—2026 組合せ運転支援システムの安全要求（強制。新規の型式認可は2027年1月1日、生産中の車種は2028年1月1日から）',
            '運転者は交通を見続け車両を制御する。システムは手放しと視線の離脱を検知し、監視・注意・制限の段階で応じ、機能の限界を利用者に知らせる。',
            '手放し・視線の注意と運転交代の要求は全群で同じ。B と C の提示は緊急のリスクがない予防の場面だけに出し、警告の代わりにはしない。',
          ],
          [
            '工業情報化部・市場監督管理総局「スマートコネクテッドカーの型式認可、リコール、OTA管理の強化に関する通知」（2025年2月発出、4月の推進会議で再確認）',
            'システムの限界と安全上の対応を明示し、告知義務を果たし、宣伝を適正にする。4 月の推進会議では、誇大・虚偽の宣伝をしないよう求めた。',
            '文字と音声は「どこで何が起こりうるか」だけを言い、「対処済み」「ご安心ください」とは言わない。HUDには常に「L2」を出し、「自動運転」とは表示しない。',
          ],
          [
            'GB/T 46926—2025 小型車の視界補助システムの技術要求と試験方法（推奨標準）',
            '前方視界の表示を領域で管理：上部は非静的な情報のみ、不透明画素は50%以下。ARの重畳は現実と位置を合わせる（公開された解説による整理で、原文は未確認）。',
            '提示はすべて視界下端の約12°×4°のHUD内に置き、上部には出さない。アイコンは輪郭線のみ。車外の対象に重ねる表示はしない。',
          ],
        ], sources: [
          ['UN R171（EUR-Lex 2025/1899）', 'https://eur-lex.europa.eu/eli/reg/2025/1899/oj/eng/pdf'],
          ['工業情報化部 · GB 47955—2026 公表', 'https://www.miit.gov.cn/jgsj/zbys/qcgy/art/2026/art_7bcb480b0db5432f8542157a9fc12841.html'],
          ['捜狐汽車 · GB 47955 解説', 'https://www.sohu.com/a/1090745157_120325502'],
          ['騰訊新聞 2026-07-01 · GB 47955 施行日', 'https://news.qq.com/rain/a/20260701A07LSK00'],
          ['第一財経 2025-04-17', 'https://www.yicai.com/news/102575851.html'],
          ['騰訊新聞 · GB/T 46926—2025 解説', 'https://news.qq.com/rain/a/20260130A01RUQ00'],
          ['NHTSA: Visual-Manual Driver Distraction Guidelines（Federal Register 2013-04-26）', 'https://regulations.justia.com/regulations/fedreg/2013/04/26/2013-09883.html'],
          ['US DOT：車内の注意散漫を減らすガイドライン（2 秒 / 12 秒）', 'https://www.transportation.gov/briefing-room/us-dot-releases-guidelines-minimize-vehicle-distractions'],
          ['JAMA「画像表示装置の取り扱いについて」改訂第3.0版', 'https://www.jama.or.jp/operation/safety/display_system/pdf/jama_guidelines_v30_jp.pdf'],
        ] },
      href: '/works/driving-attention',
    },
    {
      id: 'frametrace',
      title: 'FrameTrace',
      type: 'MR 撮影 / ジェスチャーフレーミング',
      category: 'MR 撮影 / ジェスチャーフレーミング',
      year: '2025–2026',
      period: '大学院在学中・空間HCI / MR',
      status: 'Web プロトタイプがブラウザで動作・実機とユーザーテストは未実施',
      role: '一人で担当：調査、空間UX、MRインタラクション、Quest 3 と Web のプロトタイプ',
      methods: '106件のコンセプト調査、シナリオ設計、Quest 3 プロトタイプ',
      next: '次は Quest 3 の実機で動かし、約5人の試用とオンラインアンケートを行う・いずれも未着手。',
      description: '両手で作った枠を換算焦点距離にし、手元のスマホのレンズと照合する。ネイティブで撮れる時は緑に点灯。撮影後は立ち位置・枠・姿勢がその場に残り、後から来た人が重ねて撮り直せる。',
      question: '完成した写真から、撮影者がどこに立ち、どう構図を決め、どの焦点距離を使ったかを理解できるようにするには。',
      process: [['手で枠を作る', '両手で L 字を作り、親指の付け根2点が枠の対角になる。'], ['レンズに合わせる', '枠を換算焦点距離にし、選んだ機種のネイティブレンズと照合する。'], ['止めて撮る', '手を 0.9 秒止めると、枠どおりに写真を切り出す。'], ['トレースを残す', '立ち位置・枠・姿勢を残し、後から来た人が重ねて撮り直す。']],
      processIcons: ['frame', 'eye', 'camera', 'route'],
      outcomes: ['手の枠を実際のスマホのレンズに対応させる：ネイティブ／接近／クロップと残る画素数。', '主分析N=82で、概念全体の第一印象は5.65/7。', 'プライバシー、推薦理由、歩行安全は次のプロトタイプの優先課題。'],
      image: '/works/portfolio/2026/frametrace-cover.jpg',
      cover: '/works/portfolio/covers/frametrace.jpg',
      href: '/works/frametrace',
    },
    {
      id: 'taste-again',
      title: '好久没吃：食事の周期を記憶の手がかりに',
      type: 'WeChatミニプログラム / 個人の食事周期',
      category: 'WeChatミニプログラム / 個人の食事周期',
      year: '2025–2026',
      period: '大学院在学中・プロダクト体験とミニプログラム',
      status: 'WeChat MVP公開済み',
      role: '一人で担当：プロダクト定義、調査、UX/UI。AI 開発ツールを使って実装し、公開',
      methods: '形成的調査、行動ループ設計、情報設計、モバイルプロトタイピング',
      next: '形成的質問紙で概念を調査し、その後AI開発ツールを使って実際に動くWeChatミニプログラムを制作・公開した。5〜8名のタスクテストを実施中で、利用データの分析は未実施。',
      description: '食べ物ごとに前回いつ食べたかを記録し、自分の目安周期を決める。記録はたまっていつでも探せ、何を食べるか迷った時に久しぶりの味を思い出せる。',
      question: 'しばらく食べていないものを選びたい。何を、どれくらい食べていなくて、今日また食べたいか。',
      process: [
        ['一回の食事を記録', '食べたものと日付を残し、前回からの日数を計算する基礎にする。'],
        ['目安周期を設定', '週に一度、毎日など、味ごとに個人の目安周期を決める。'],
        ['周期を参考に選ぶ', '周期表で目安の日数に達した味を確認し、最後は本人が選ぶ。'],
        ['もう一度記録', '食べた後に日付を更新し、目安周期を個人の実際の行動につなげる。'],
      ],
      processIcons: ['edit', 'calendar', 'list', 'check'],
      outcomes: ['前回からの日数と個人の目安周期を一つの判断で見られ、長期の記録もいつでも探せる。', '食べ物ごとに異なるリズムと目安周期を設定できる。', '57名のアンケートの後、AI開発ツールでWeChatミニプログラムを完成・公開した。'],
      image: '/works/haojiu-meichi/ui/cover-v11.jpg',
      cover: '/works/portfolio/covers/taste-again.jpg',
      href: '/works/taste-again',
    },
    {
      id: 'iiyodomi',
      market: {"title": "場面と類似のやり方", "scene": "主な場面：日本の大学院で学ぶ人や日本で働く中国人が、ゼミや定例会議で自分の発言の番になる。読み書きは問題ないのに、話の途中で次の言葉が出てこず、「えーと」でつなぐか、もっと簡単な言い方に逃げてしまう。今は会議の前に話す内容を原稿にして読み上げるか、仕事の後に会話アプリで教材の文を練習している。つまずくのは二か所。詰まった数秒の間、助けてくれるものがない。会議の後には「うまく話せなかった」ことしか覚えておらず、どこで詰まったか思い出せないので、次も同じ種類の箇所で詰まる。望む結果は、詰まったときにちょうど足りるだけのヒントがもらえ、会議の後に自分が詰まった文で練習できること。", "notDo": "試験対策と発音の採点、会議の通訳や字幕、利用者の代わりにその場で話してしまう代弁。", "task": "自分がこれから話す内容を、詰まっても続けられるまで練習する。", "columns": ["やり方", "例", "何を練習するか", "いつ助けるか", "できないこと"], "rows": [["コース型の AI 会話アプリ", "Speak、ELSA Speak など", "教材の定型文とロールプレイの場面（Speak は 2025 年 6 月に日本語コースを追加。発表時点では英語話者向け）", "練習中に発音や文法をその場でフィードバック", "教材は自分が話す内容ではない。実際の会議には入らない"], ["プレゼン・会議のコーチ", "Microsoft の Speaker Coach、Yoodli", "実際のリハーサルや会議", "会議中に本人だけへリアルタイムで助言し（Speaker Coach）、終了後にレポートを出す。リハーサルでは話す速さや口癖を指摘", "見るのは話し方の癖で、詰まった一文を続ける手助けはしない。Speaker Coach は英語のみ（他言語への拡大は予定とされるが、日本語とは明記されていない）。Yoodli は日本語の練習とロールプレイに対応したが、公式の説明は練習後のフィードバックが中心で、会議中にポーズに応じて次の語を出す機能は見当たらない"], ["音声に追従するプロンプター", "PromptSmart+ など", "自分で書いた原稿", "話す声に合わせてスクロールし、止まったりアドリブしたりすると待つ", "原稿を読むことに変わりはない。詰まっても次の言葉は出さず、詰まった箇所も残らない"], ["会議の前に原稿を書いて読む", "—", "自分の言葉", "会議の前", "原稿を離れると詰まり、どこで詰まるかも分からない"], ["言い淀み", "—", "自分が話す内容と、会議で詰まった文", "詰まったその場で、ポーズの長さに応じて段階的にヒント。会議の後に練習原稿にする", "規則は模擬データでしか確かめておらず、実ユーザーでのテストはまだ"]], "ours": "言い淀み", "gap": "コース型のアプリは教材を、会議のコーチは話し方の癖を、プロンプターは原稿を見失わないことを扱い、どれも原稿を離れて詰まったその数秒には手を出さない。自分の言葉で練習し、詰まったときにポーズの長さでヒントを出し、会議で詰まった箇所を練習に戻す。この三つをつなぐやり方は、今回挙げた公開資料の範囲では確認できなかった。2026 年には日本でも会議中のリアルタイム支援（YOMEL、フィールフロウなど）が報じられているが、支えるのは「何を話すか」（論点の整理、回答案、その場での AI への相談）で、第二言語話者向けの機能には触れられていない。話す内容は分かっているのに一語で詰まる第二言語話者への、会議中のヒントは見当たらなかった。", "risk": "会議中に補助の小窓を開いていると気が散ることがあり、ヒントの出るタイミングがずれることもある。そのため、まず本人が考える時間を待ち、段階的に出す。実際の会議での誤検出と認識の遅れは、実ユーザーによるテストで確かめる必要がある。複数人の割り込み、なまり、周りの雑音も、ポーズの判定を誤らせうる。", "sources": [["Speak（App Store）", "https://apps.apple.com/us/app/-/id1286609883"], ["ELSA Speak（App Store）", "https://apps.apple.com/us/app/elsa-learn-and-speak-english/id1083804886"], ["Microsoft Support：Speaker Coach in Teams", "https://support.microsoft.com/teams/meetings-events/speaker-coach-in-microsoft-teams-meetings"], ["Microsoft Support：Suggestions from Speaker Coach", "https://support.microsoft.com/powerpoint/suggestions-from-speaker-coach"], ["Microsoft Support：Rehearse your slide show with Speaker Coach", "https://support.microsoft.com/office/rehearse-your-slide-show-with-speaker-coach-cd7fc941-5c3b-498c-a225-83ef3f64f07b"], ["Speak blog: New languages (2025-06)", "https://www.speak.com/blog/new-languages"], ["PromptSmart+ (App Store)", "https://apps.apple.com/app/promptsmart/id1526733375"], ["Yoodli Help Center: Language localization", "https://support.yoodli.ai/en/articles/15346192-yoodli-language-localization-overview"], ["ASCII.jp：フィールフロウ リアルタイム会議アシスタントAI（2026-05）", "https://ascii.jp/elem/000/004/402/4402757/"], ["ASCII.jp：PKSHA YOMEL リアルタイムAI対話（2026-06）", "https://ascii.jp/elem/000/004/411/4411531/"], ["薛華民（2013）「中国語を第一言語とする日本語学習者のための漢字読み方指導法開発に向けた基礎研究」九州大学博士論文", "https://api.lib.kyushu-u.ac.jp/opac_download_md/1398300/scs0216.pdf"], ["費暁東（2015）「中国語を母語とする日本語学習者における日本語漢字単語の学習過程」『学習システム研究』創刊号, 48–58", "https://ir.lib.hiroshima-u.ac.jp/39108/files/27682"], ["孟盈（2021）「中国語を母語とする日本語学習者における漢字和語動詞の習得研究」『日本語教育』178, 185–199", "https://www.jstage.jst.go.jp/article/nihongokyoiku/178/0/178_185/_article/-char/ja/"]], "checked": "2026-12-09 確認。いずれも公開資料による調査で、実際には使っていない", "sceneImage": {"src": "/works/scene/iiyodomi.jpg", "alt": "研究室のゼミで、留学生が発表の途中で言葉に詰まり、手が止まっている", "note": "AI で生成した場面のイメージ"}},
      title: '言い淀み：自分の発話の頻出語とポーズを軸にしたスピーキング練習',
      type: 'Web アプリ / スピーキング練習 · AI',
      category: 'Web アプリ / スピーキング練習 · AI',
      year: '2026',
      period: '大学院在学中 · 個人プロジェクト',
      status: 'Web プロトタイプ（テスト版）。実ユーザーによるテストは未実施',
      role: '一人で担当：課題設定、インタラクションと画面、詰まり検出の仕組み、AI のプロンプト設計、Web プロトタイプとシミュレーション検証',
      methods: '自分の使用の振り返り、ユーザー像と場面、競合比較、シミュレーションによる検証',
      next: 'Web プロトタイプは利用可能（日本語 / 英語）。詰まり検出と昇段の規則はシミュレーションでのみ検証済み。次は 5〜8 人で実際に試す。',
      evidence: '現時点ではシミュレーションのみ：ポーズ検出率 0.96–0.99、誤検出は毎分約 0.1 回。模擬ユーザー 200 名が 10 回練習した後、レベルと能力の相関は 0.98（Spearman）。実ユーザーのデータはまだない。',
      description: '日本で学ぶ・働く中国語話者のためのスピーキング練習。日本語教育の研究では、中国語母語の学習者は漢字語を字形に頼って読みがちで、初中級の段階ではとくに読みを意識しにくいと報告されている。そこから、発言が詰まるのはこうした語の読みではないかと推測した（実ユーザーでは未確認）。そこで、自分の発話によく出る語とポーズを軸に、自己表現や生活・学習で本当に話す内容を練習する。詰まったらポーズの長さに応じて段階的にヒントを出し、会議での詰まりは後で練習原稿にする。',
      question: '読み書きはできるのに、話すと詰まる。ゼミで自分の番になり、半分話したところで次の言葉が出てこない。終わってからは「うまく話せなかった」とだけ覚えていて、どこで詰まったかは思い出せない。よくある会話アプリは教材の文と発音の点数で、明日話す数文の練習にはならない。',
      process: [
        ['自分の言葉から始める', 'まず話してみる。中国語まじりでよい。AI が場面別の三通りに整え、シャドーイングと見ないで話す練習へ。'],
        ['詰まったら必要な分だけ助ける', '2.5 秒で読み、5 秒でキーワード、8 秒で文全体、さらに続けばお手本を出し、まず自分で考えてもらう。秒数は第3段の場合で、シミュレーションで決めた設計値。初めの段ほど長く待つ。'],
        ['会議で本当の詰まりを記録', '自分の番で押す。後で言いたかったことを補い、練習原稿にする。'],
        ['話した様子で段を決める', '試験の級は見ない。2 分の発話評価で段を決め、なめらかなほど早く積み上がる。'],
      ],
      processIcons: ['message', 'alert', 'list', 'target'],
      outcomes: [
        '「詰まり」を練習の入口に変えた：詰まった所は自動で単語帳に入り、間隔をあけて練習に戻る。',
        '五つの段それぞれに話し方の方針がある。最初は「一度に話す量を減らす」よう促し、一回の詰まりを減らす。話題は展開のしやすさで五つの群に分け、段に合わせて出す。',
        'Web プロトタイプで、日本語と英語の二つのプロフィール、10 分類 390 の話題、会議中に常に最前面に表示する小窓、テストセンターを実装した。',
      ],
      research: {
        title: 'シミュレーションによる検証',
        findings: 'シミュレーションから加えた{n}つの修正：',
        sample: '実ユーザーによるテストはまだ行っていない。中心となる規則はシミュレーションで確かめた：実際の音声認識の挙動（遅延、間隔、誤認識）で発話を作り、画面の表示と実際に話している位置を比べた。さらに能力の違う模擬ユーザー 200 名に各 10 回練習させ、積み重ねで人を見分けられるかを見た。シミュレーションの設定：話し方の場面ごとに 150 本の発話を用意し、認識結果は 200–450 ミリ秒ごとに更新、遅れは 150–500 ミリ秒とした。本当の詰まりは 3.5–8 秒、自然な息継ぎは 0.3–1.4 秒。積み重ねの検証はアプリのページ上で動かし、アプリ自身の関数を呼び出している。変更前の基準値：練習で原稿どおりに話した場合、詰まりの再現率は 0.64、適合率は 0.24 で、流暢に話しても毎分約 4 回の誤検出があった。能力（0–1）の差が 0.2 以上ある 2 人を 1 回目で正しい順に並べられた割合は、87.0% から 95.5% に上がった。',
        metrics: [
          ['0.96–0.99', 'ポーズ検出率（シミュレーション）', '誤検出は毎分約 0.1 回'],
          ['5.6 → 1.8', 'カーソルの遅れ（字）', '話す速さによる予測を加えた後'],
          ['0.98', '10 回後のレベルと能力の相関', 'Spearman、模擬ユーザー 200 名'],
        ],
        decisions: [
          ['「遅い」と「詰まる」を分ける', '初期の規則は話すのが遅いだけでも詰まりと数えた。「文字が増えていれば詰まりではない」に改め、誤検出は毎分約 0.1 回に。'],
          ['カーソルは先を予測する', '認識は口より 0.5〜1 秒遅れ、確定位置だけを追うと約 5.6 字遅れる。話す速さによる予測を加えた。'],
          ['点稼ぎを防ぐ', '原稿をすべて読むと点が多すぎ、レベルが詰まって差が出なかった。原稿を見る程度で係数を変え、昇段の曲線を作り直した。'],
        ],
        limitation: '数字はすべてシミュレーションによるもので、実ユーザーでの効果ではない。実際の会議での誤検出、認識の遅れ、段の妥当性は、実ユーザーによるテストで確かめる必要がある。',
      },
      image: '/works/iiyodomi/cover.jpg',
      cover: '/works/portfolio/covers/iiyodomi.jpg',
      modules: [
        { kicker: 'ユーザー · 場面', title: '足りないのは語彙ではなく、「自分の番」の数秒', text: '問題は話しているその瞬間と、話した後にある。詰まったときに助けがなく、後からどこで詰まったかも思い出せない。ユーザー像を言語・段・場面で三つに分け、各機能が実際の使い方に合うかを確かめた。日本語教育の研究では、中国語母語の学習者は日本語の漢字語を字形に頼って読みがちで、初中級の段階ではとくに読みを意識しにくいこと（薛 2013、費 2015）、また孟（2021）がインドネシア語母語の学習者と比べ、「同義異形類」の漢字和語動詞では理解で有利な傾向がある一方、産出では差がなかったことが報告されている（出典は下）。「その語こそ発話が詰まる所だ」というのは、自分で使ってみた振り返りからの推測で、まだ実ユーザーでは確かめていない。', images: [
            { src: '/works/iiyodomi/storyboard-ja.jpg', alt: 'ゼミで詰まる場面の四コマ', caption: 'ゼミで詰まってから、後で詰まった所を思い出せないまで', wide: true },
            { src: '/works/iiyodomi/personas-ja.jpg', alt: '想定した三つのユーザー像', caption: '想定したユーザー像：大学院留学、日本で就業、英語面接の準備（プロトタイプには英語プロフィールもある）', wide: true },
          ] },
        { kicker: '毎日の練習', title: 'まず自分の言葉で話し、それをよりよい言い方に', text: '毎日一つ話題を選び、まず話してみる。AI が場面ごとに三通りに整え、原稿を見る量を少しずつ減らす。会議で詰まった文も同じ道を通る：材料はどれも本人が話したいこと。', images: [
            { src: '/works/iiyodomi/flow-ja.jpg', alt: '毎日の練習と会議の二つの道', caption: '毎日の練習と会議の二つの道が、同じ練習に合流する', wide: true },
          ] },
        { kicker: '詰まった瞬間', title: '必要な分だけ助ける：少し待ってから段階的にヒント', text: 'ポーズが長いほどヒントが増える：読み → キーワード → 文全体 → お手本。初めの段ほど長く待ち、上の段ほど早く出す。遅くても文字が増えていれば詰まりではなく、「えーと」などのフィラーは内容に数えない。シャドーイング中はカーソルが声についていき、話す速さで予測して認識の遅れを補う。', points: [
            '検出ルールは一度作り直した。旧版には四つの問題があった。「えーと」が正規化で「えと」になってフィラーと認識されず、逆に「あの」「その」がフィラー扱いされていた。練習では原稿と何字一致したかで「話しているか」を判定していたため、アウトラインを見たり言い換えたりすると、普通に話していても詰まりと判定された（シミュレーションで再現率 0.21、適合率 0.12）。会議では認識結果が更新されれば「話している」とみなしていたため、「えーと…」と引き延ばしている間の本当の詰まりをすべて見逃した（再現率 0）。最後の文の後の沈黙も詰まりとして記録していた。現在は、フィラーを除いた文字数が増えているかだけを見る。1.5 秒以上止まった直後に文字がまとまって出てきた場合は、話し続けていたのに認識が遅れただけとみなし、間として記録しない。',
            '「詰まり」と記録する基準のしきい値は 3 通りを比べた。2.5 秒では取りこぼしはないが、流暢な人でも毎分約 1 回の誤検出が出る。3.5 秒では誤検出はほぼ消えるが、本当の詰まりの 2 割を見逃す。採用したのは 3 秒で、文末ではさらに 1 秒待つ（再現率 0.99、適合率 0.97、流暢な人の誤検出は毎分 0.14 回）。これを段に応じて伸縮させる（第 1 段 ×1.6、第 5 段 ×0.65）。ヒントは 2.5 秒から出るので、2.5–3 秒の間は読みのヒントが出るだけで、詰まりには数えない。とてもゆっくり話す人ではまだ誤検出が多く、実際の録音で調整し直す必要がある。',
          ], images: [
            { src: '/works/iiyodomi/hint-ja.jpg', alt: '段階的なヒントとシャドーイングのカーソル', caption: '左：ポーズの長さに応じたヒント。右：シャドーイングのカーソル（話した、予測、次）', wide: true },
          ] },
        { kicker: '会議', title: '実際の会議で自分の詰まりを記録する', text: 'PC アプリとして入れると会議アプリの上に浮かべられる。自分の番で押し、詰まったらショートカットで記録。会議の後、詰まりの前後を見て、言いたかったことを補い、そのまま練習原稿にする。', images: [
            { src: '/works/iiyodomi/meeting-ja.jpg', alt: '会議用の小窓と会議後の振り返り', caption: '会議中の小窓 → 会議後にどこで詰まったかを見る → 練習原稿にする', wide: true },
          ] },
        { kicker: '段 · 積み重ね', title: '話した様子で段を決め、なめらかなほど早く上がる', text: '五つの段をスピーカーの持ち物で表した：メモを持つ段階から演台に立つ段階まで。段ごとに話し方の方針と合う話題の群がある。積み重ねは話した量に、なめらかさの倍率を掛けて数える。模擬ユーザー 200 名で、レベルが能力を反映するかを確かめた。', points: [
            '段位とレベルは別に数える。段位は話のなめらかさを表し、上がりも下がりもする。レベルは話した量を表し、下がらない。1 回の積み重ね点＝話した文字数（フィラーを除く）× 原稿離れ係数 × なめらかさの倍率（×0.4–×3.0）＋ボーナス。',
            'シミュレーションで見つかった二つの問題を直した。一つは、昇級のしきい値を 1 回 400 字以上として見積もっていたのに、実際の原稿は 1 回 150–200 字しかなく、10 回後のレベル中央値が能力 5 層で 4 / 4 / 5 / 6 / 7 に固まっていたこと。もう一つは、全文を見て読み続けると詰まりが少なく倍率も高いため、かえって得になっていたこと。そこでしきい値を引き直し、原稿離れ係数を加えた（全文・追い読み ×0.5、キーワード ×0.8、アウトライン ×1.1、何も見ない ×1.25）。変更後、5 層の中央値は 6 / 7 / 10 / 12 / 16 に広がり、同じ人が 10 回練習した場合、原稿から離れれば Lv.11、全文を見続ければ Lv.9 となった。能力が最も低い 2 層は、まだ 1 レベルしか差がない。',
          ], images: [
            { src: '/works/iiyodomi/levels-ja.jpg', alt: '五つの段、話題の群、積み重ねの規則', caption: '五つの段と話題の群。積み重ねの規則とシミュレーションによる検証', wide: true },
          ] },
        { kicker: 'デザインの意味', title: '一度の詰まりから、話そうと思えるまで', text: '詰まるたびに何かが残る：その場ではまず自分で考え、後で単語帳に入り、長い目で自分の変化が見える。仕組みは試作に入っているが、その効果は実ユーザーによるテストで確かめる必要がある。', images: [
            { src: '/works/iiyodomi/impact-ja.jpg', alt: 'デザインの意味の樹形図と展望', caption: '一度の詰まりがもたらす三つの層と展望', wide: true },
          ] },
      ],
      href: '/works/iiyodomi',
    },
    {
      id: 'smart-oven-timing',
      motto: 'いちいち温度や時間を覚える必要はなく、欲しいものを選んで、進捗を見ながら進めればいい。',
      market: {"title": "場面と類似のやり方", "scene": "主な場面：あまりオーブンを使わない人が、頭では「表面はこんがり、中はふんわり」を思い描いているのに、目の前にあるのは時間と温度の二つの数字。今はレシピ通りに設定し、うまくいかなければやり直している。", "task": "パラメーターが分からなくても、思った通りに焼ける。", "columns": ["やり方", "結果を決めるのは誰か", "ユーザーがすること", "限界"], "rows": [["ダイヤルとボタン", "ユーザー（自分で換算）", "時間と温度を設定", "初心者は試行錯誤"], ["プリセットメニュー", "メーカー", "食材の種類を選ぶ", "多くは食材の種類ごとに一組の設定だけ。焼き色や火の通りを数段階選べる機種もあるが、仕上がりの姿は見えない"], ["センサーに任せる（シャープ ヘルシオ まかせて調理）", "オーブンのセンサー", "焼く・炒める・揚げる・蒸すを選ぶだけ", "設定を考えなくてよいが、仕上がりは機械が決める"], ["庫内カメラによる認識（サムスン Bespoke AI オーブン、Anova Precision Oven 2.0）", "機械", "おすすめ設定を確認", "分かるのは「これが何か」で、どう焼き上げたいかは分からない"], ["カメラで見守る（AEG CookView）", "ユーザー（見ながら）", "スマホで庫内の映像を見て、よさそうなら止める", "今の状態は見えるが、どう焼き上がるかは見えない"], ["仕上がりを言葉の段階で選ぶ（KitchenAid カメラ付きオーブン、2026）", "ユーザーが段階を選び、カメラが焼き上がりを判断", "食品を入れ「やわらかめ / ふつう / カリッと」を選ぶ。「ふつう」しかない食品もある", "食品ごとに好みの焼き加減は選べるが、今回の生の食材から仕上がり予想画像をリアルタイムで生成するという説明は、調べた資料にはない"], ["焼き加減の画像を複数生成して選ばせる（ワールプール特許 US12050662B2、2021 年出願・2024 年登録）", "ユーザー（生成画像から選ぶ）", "庫内カメラで生の食材を撮り、モデルが焼き加減の違う完成画像を数枚生成。1 枚選ぶとその状態まで焼く", "特許は登録済み。2025 年にもエッジ機器で焼き上がり画像をリアルタイム生成する研究（プレプリント）がある。今回挙げた量産製品では確認できない"], ["本案", "ユーザー（目で選ぶ）", "予測画像を見ながら好みの状態に調整", "予測の正確さは未検証"]], "ours": "本案", "gap": "センサーやカメラ認識が答えるのは「これは何で、どう焼くか」。KitchenAid は「もっとカリッと」を選べるが、言葉の段階にとどまる。カメラの映像は見守れるが、焼き始めてから。「生成した仕上がり画像で結果を選ぶ」という発想自体は新しくない。ワールプールが 2021 年に特許を出願し、2025 年には関連研究もあるが、調べた量産製品にはまだ出ていない。特許との違いは、数枚から 1 枚を選ぶのではなく、画像と時間・温度・乾燥度を連続的に対応させ、片方を変えるともう片方も変わること、そして望む状態を固定して、機械が可能な範囲でパラメーターを換算できることだ。ALIVE でライトリングの色を消費電力に対応させたのと同じ考え方である。66 名のアンケートは、特許にはない「人はそれを使いたいか」という面を補っている。", "risk": "アンケートで最終的に AI 予測画像を選んだのは 18 名、従来のダイヤルは 25 名、アイコン方式は 19 名（この設問の回答は 62 名）。37 名が新しい画面に慣れる必要を心配し、25 名がおすすめの根拠を知りたいと答えた。ダイヤルに置き換えるより、ダイヤルに加えるもう一つの方法として向いている。ワールプールの特許は、大手もこの方向を見ていることを示す。量産を目指すなら、先に特許調査が要る。", "sources": [["Samsung UK Newsroom: Series 7 Bespoke AI Oven", "https://news.samsung.com/uk/samsung-launches-new-series-7-bespoke-ai-oven"], ["シャープ：ヘルシオ AX-XW400 まかせて調理", "https://jp.sharp/range/products/axxw400/auto/"], ["Anova Support: Precision Oven 2.0 food recognition", "https://support.anovaculinary.com/hc/en-us/articles/33293480124301-How-does-my-Anova-Precision-Oven-2-0-camera-work"], ["AEG UK Support: CookView camera", "https://support.aeg.co.uk/support-articles/article/cookviewr-how-to-use-the-camera-on-your-aeg-oven"], ["KitchenAid: Oven Cooking Camera（2026）", "https://www.kitchenaid.com/major-appliances/wall-ovens/oven-cooking-camera.html"], ["Google Patents：US12050662B2 Generative food doneness prediction（Whirlpool）", "https://patents.google.com/patent/US12050662B2/en"], ["arXiv 2511.16965（2025-11）：Real-Time Cooked Food Image Synthesis", "https://arxiv.org/abs/2511.16965v1"], ["NN/g：The Two UX Gulfs（2018）", "https://www.nngroup.com/articles/two-ux-gulfs-evaluation-execution/"], ["Marks et al., Design Galleries（SIGGRAPH 1997、MERL TR97-14）", "https://merl.com/publications/TR97-14"], ["Koyama et al., Sequential Line Search（ACM TOG 36(4), 2017）", "https://doi.org/10.1145/3072959.3073598"]], "checked": "2026-12-07 確認。KitchenAid、特許、研究、外部の根拠は 2026-12-09 確認。特許は請求項の要約のみ確認", "background": "外部の根拠：「頭の中にある望む結果」を「機械が求めるパラメーター」に置き換える難しさは、インタラクションデザインでいう実行のへだたり（Hutchins・Hollan・Norman、1986）の一つの表れである。グラフィックスと HCI の研究には、「パラメーターに対応する複数の結果を先に生成して人に選ばせる」手法がすでにある。Marks らの Design Galleries（1997）や、Koyama、Igarashi らが 2017 年に示した、スライダー 1 本の操作を何度も繰り返し、「見た目が合っているか」だけで多次元のパラメーターを探す方法である。本案はこの考え方をオーブンに当てはめた。"},
      title: 'AI予測画像オーブン：仕上がりを見ながら時間と温度を決める',
      type: 'スマート家電インタラクション / Photoshop構想',
      category: 'オーブン操作 / 状態プレビューと時間選択',
      year: '2024–2025',
      period: '2024–2025・AI 家電のインタラクション探索',
      status: 'コンセプト＋アンケート調査・日本感性工学会 北海道支部で発表',
      role: '一人で担当：コンセプト、インターフェースデザイン、AI画像生成、アンケート設計と分析',
      methods: '感覚の可視化（色・形・硬さ）、AI画像生成、Photoshopによる画面試作、アンケートを3回改訂',
      next: 'コンセプトとアンケートの段階 · 予測の正確さ、高温の庫内カメラ、実際の焼き上がりは実機で未検証。',
      evidence: '66名のアンケート：65%が試行錯誤を減らせると答えた一方、最終的に AI 予測画像を選ぶのは 27%（従来のダイヤルは 38%）。感性フォーラム札幌2025（日本感性工学会 北海道支部、2025年2月）で発表。',
      description: 'オーブンの横に画像画面があり、いまの時間・温度・乾燥度で焼いたときの様子をリアルタイムに生成する。見ながら調整し「これだ」と感覚で判断すれば、機械は必要な設定値を得る。',
      question: 'オーブンは時間と温度で設定するが、人が思い描くのは「外はきつね色、中はふんわり」という結果。初心者は欲しい食感を数値に置き換えられず、試行錯誤を繰り返す。',
      process: [
        ['見ながら調整', '時間・温度・乾燥度を変えると、横の予測画像がリアルタイムに変わる。'],
        ['感覚で決める', '欲しい見た目になったら焼き始める。設定値は機械が記録。'],
        ['庫内で見守る（構想）', '焼成中はカメラが予測画像と比べ、目標に近づくと調整・停止。'],
        ['実験室のデータ（構想）', '企業が大量に焼成した記録をタイムラインとして学習させ、予測画像の元にする構想。'],
      ],
      processIcons: ['sliders', 'eye', 'camera', 'layers'],
      outcomes: [
        '欲しい焼き上がりを選ぶだけで、時間と温度は機械が換算する。',
        'アンケートの結果は感性フォーラム札幌2025（日本感性工学会 北海道支部、2025年2月）で発表した：「AIによる料理予測画像を活用した操作体験に関するユーザー評価調査」（柿山浩一郎と共著）。',
      ],
      research: { sample: '66名へのオンラインアンケート（男性23名、女性43名、約半数が26〜35歳）。操作説明図を見たうえで新しい方式を評価し、ダイヤルやボタンと比較した。約70%が操作をおおむね理解できたと回答。', metrics: [], charts: [
          { title: '回答者が考える新方式の利点（複数回答）', unit: '人', total: 66, bars: [
              [
                '試行錯誤が減る',
                43,
                true,
              ],
              [
                '初心者の失敗が減る',
                32,
              ],
            ], note: '利点は「遠回りが減る」こと。' },
          { title: '主な欠点（複数回答）', unit: '人', total: 66, bars: [
              [
                '慣れが必要',
                37,
                true,
              ],
              [
                '操作が複雑になりうる',
                32,
              ],
              [
                '推奨の理由を知りたい',
                25,
              ],
            ], note: '次は学習コストを下げ、推奨の理由を示す。' },
          { title: 'なじみやすい調整の向き', unit: '人', total: 66, bars: [
              [
                '画像を選んで数値へ',
                38,
                true,
              ],
              [
                '数値を変えて画像を見る',
                28,
              ],
            ], note: '多くの人は「欲しい姿」から始めたい。' },
          { title: '最終的に選ぶ設定方法', unit: '人', total: 66, bars: [
              [
                'ダイヤル',
                25,
              ],
              [
                'アイコン',
                19,
              ],
              [
                'AI予測画像',
                18,
                true,
              ],
              [
                '場合による',
                4,
              ],
            ], note: '予測画像はまだ第一候補ではない。' },
        ], decisions: [
          ['双方向の関係を示す', '画像を変えると数値がどう変わり、数値を変えると画像がどう変わるかを分かるようにする。'],
          ['理由を添える', '66名中25名が、AIがなぜそう勧めるのかを知りたいと回答。'],
          ['学習コストを下げる', '最終的な選択は新方式に偏らなかった。もっと覚えやすくする必要がある。'],
        ], limitation: 'コンセプトとアンケートの段階 · 66名の回答は理解と好みを示すもの。予測の正確さ、高温の庫内カメラ、実際の焼き上がりは実機で未検証。' },
      image: '/works/portfolio/2026/oven-hero.jpg',
      cover: '/works/portfolio/covers/oven.jpg',
      gallery: [],
      modules: [
        { kicker: '試行錯誤 · 1年で何度も方向転換', title: '「画像で設定」から「見ながら調整」へ', stacked: true, text: '出発点は2023年のALIVEの電子レンジ。スマホの画像カードをダイヤルにかざして設定を送る案だった。その後、味・温かさ・触感を色・形・硬さに置き換える試みや、調理工程を採点する寄り道を経て、一つの考えに戻った。仕上がりを見ながらオーブンを設定すること。アンケートは3回改訂した。', images: [
            { src: '/works/portfolio/oven-state-timing/iteration-timeline-ja.svg', alt: 'AIオーブン案の変遷', caption: '変遷のタイムライン（各回の報告から整理）', wide: true },
            { src: '/works/portfolio/redraw/oven-texture-color-ja.jpg', alt: '温度と触感の表現', caption: '2024.11 の設定：温かい・冷たい・サクサクを色と質感で表す（ポートフォリオ用に描き直し）' },
            { src: '/works/portfolio/redraw/oven-taste-shape-ja.jpg', alt: '五味の形と色', caption: '2024.11 の設定：五味の形と色（ポートフォリオ用に描き直し）' },
            { src: '/works/portfolio/redraw/oven-sim-test-plan-ja.jpg', alt: '模擬実験の計画', caption: '模擬実験の計画：仮想の電子レンジで4種類の表示を比較' },
          ] },
        { kicker: '操作 · 見ながら調整', title: '人は感覚で判断し、数値は機械が覚える', text: '画面の上に予測画像、下に温度と時間。数値を変えれば画像が変わり、逆に「火加減」「硬さ」「焼き色」などの特徴を選んで + / − を押せば数値が換算される。乾燥度のような感覚も調整バーにした。欲しい姿になったらスタート。', points: [
            'AIは柔らかい〜硬い、白い〜焼き色の濃いまで複数の結果を同時に示し、それぞれに時間と温度が付く',
          ], images: [
            { src: '/works/portfolio/2026/oven-screen.jpg', alt: '特徴を切り替える予測画面', caption: '特徴を切り替えて + / −、温度と時間が連動（パンの画像はポートフォリオ整理時に差し替え）', wide: true },
            { src: '/works/portfolio/2026/oven-mapping-ja.jpg', alt: '数値と予測画像の双方向の対応', caption: '双方向の対応：温度・時間を動かすと予測画像が変わり、特徴を押すと数値が追従する（ポートフォリオ整理時に作成したイメージ図。パンは AI 生成）', wide: true },
            { src: '/works/portfolio/2026/oven-lock-range-ja.jpg', alt: '予測画像のロックと温度・時間の置き換え', caption: '予測画像を長押しし、リングが一周するとロック。同じ焼き色のまま温度を上げれば時間が短くなるが、置き換えは範囲内だけ。時間は開始前は押せる大きな丸と薄い色の選べる範囲、開始後は進捗バーに変わる（ポートフォリオ整理時に作成したイメージ図。パンは AI 生成）', wide: true },
            { src: '/works/portfolio/2026/oven-dryness-ja.jpg', alt: '乾燥度スライダーのコンセプト画面', caption: 'ポートフォリオ整理時に追加したコンセプト画面：乾燥度をスライダーにし、温度と時間を自動換算', wide: true },
            { src: '/works/portfolio/redraw/oven-state-grid-ja.jpg', alt: 'AIが生成した複数の焼き上がり', caption: '複数の結果を同時に生成、それぞれに時間と温度（AI生成画像による仮の例で、検証済みの予測ではない）' },
          ], stacked: true },
        { kicker: '一体型 · 庫内の見守り', title: '焼いている間、カメラが予測画像と見比べる', text: '生地を入れると庫内カメラが自動で撮影し、予測画像を生成する。焼成中も撮り続けて予測と比べ、目標に近づけば調整や停止を行う。設定時間をただ消化するのではない。高温の庫内での撮影は難しいが、不可能ではない。サムスン、Anova、AEG はすでに庫内カメラ付きのオーブンを販売している。', images: [
            { src: '/works/portfolio/redraw/oven-ai-steps-ja.jpg', alt: '入れる・自動撮影・予測画像の生成', caption: '入れる → 庫内で自動撮影 → 予測画像を複数生成 → 焼きながら照合し、近づいたら停止（想定した流れ、再作図）', wide: true },
            { src: '/works/portfolio/oven-state-timing/bake-sequence.jpg', alt: '生から焼き上がりまでの予測', caption: '生から焼き上がりまでの予測（AI生成）', small: true },
          ] },
        { kicker: 'データ · 実験室での焼成記録', title: '焼成の過程をタイムラインとして学ぶ', text: '予測画像は何もないところから描くのではない。企業が実験室で大量に焼き、時間・温度ごとの形と色を記録して、連続して変化する画像のタイムラインをモデルに学ばせる想定だ。設定を変えることは、この軸の上を動くことになる。', points: ['研究段階ではAI生成画像で代用し、次は3Dモデルで生と焼き上がりのパンを統制した刺激をつくる計画'], images: [
            { src: '/works/portfolio/oven-state-timing/data-pipeline-ja.svg', alt: '実験室データから画像のタイムラインへ', caption: 'データ → 画像タイムライン → ユーザーの設定', wide: true },
          ], stacked: true },
      ],
      href: '/works/oven-state-timing',
    },
    {
      id: 'alive-energy-link',
      market: {"title": "場面と類似のやり方", "scene": "主な場面：机の下やキッチンカウンターの電源タップがプラグでいっぱいになり、ある家電のプラグを抜きたいのに、どのコードがどこにつながっているか分からない。家のどの家電が電気を使っているかも見えない。今はコードをたどる、プラグにラベルを貼る、あるいは電力量を測れるスマートプラグに替えてスマホで確かめている。つまずくのは二か所。情報はスマホの中にあり、タップの前に立ったときには役に立たない。家電ごとに表示ランプの決まりが違い、互いに対応しない。望む結果は、タップの前で一目見れば、どの口が使われていて、どれくらい使っていて、どの家電とつながっているかが分かること。", "notDo": "電気料金に合わせた家電の自動制御や遠隔操作、家全体のエネルギー管理。", "task": "スマホを出さなくても、家の家電がそれぞれ何をしていて、どれだけ電気を使い、タップのどの口につながっているかがひと目で分かる。", "columns": ["やり方", "例", "対象となる機器", "家電どうしに共通の表現があるか"], "rows": [["電力量を測れるスマート電源タップ", "TP-Link Kasa HS300", "タップのみ。データはスマホのアプリ", "ない"], ["口ごとの光が消費電力で色を変えるタップ", "Shelly Power Strip 4 Gen4（2025 年発表）", "タップのみ。各口の光が初期設定で消費電力に応じて緑・黄・赤に変わる（設定した上限の 0・50・100% が境目）", "ない。色は上限に対する割合で、特定の家電とは対応しない"], ["スマートホームの電力一覧", "Samsung SmartThings Energy", "つないだ複数の家電。月々の使用量と予想電気代をスマホで見る", "アプリの中で集計するだけで、本体どうしの対応はない"], ["機器自身のライトリング", "Amazon Echo", "その機器だけ。色は聞き取り中、通知、ミュートなどの状態", "Echo 同士だけ。光の意味は Echo 全体で共通だが、示すのはその機器自身の状態で、ほかの家電とは対応しない"], ["スマホを家電に当てる", "Huawei HarmonyOS Connect の「碰一碰」", "スマホと NFC 付きの家電 1 台：当てるとネット接続と操作カードが開く", "ない。やり取りはスマホと 1 台の間にとどまり、家電本体どうしに共通の表現はない"], ["電気の流れで光るコード（研究）", "Power-Aware Cord（Gustafsson と Gyllenswärd、CHI 2005）", "コード 1 本。流れる電力が大きいほどケーブル自体が明るく光る", "光るのはケーブルだけで家電本体とは対応せず、家電どうしの共通の表現もない"], ["ALIVE", "—", "タップ、電気ケトル、電子レンジ。ライトリングは本体にある", "ある：口のリングと対応する家電が同じ色で同時に変わる。家電ごとに使う姿勢に合わせて情報を置く（ケトルは上面、レンジはスマホを当てる）"]], "ours": "ALIVE", "gap": "単体の製品としてはすでに例がある。2025 年には、口ごとの光が消費電力で色を変える電源タップを発表したメーカーもある（ALIVE の案は 2023〜2024 年）。「タップの前で消費電力を見る」ことを、メーカーが製品にする価値があると見ていることを示している。ALIVE の目標はタップ一つではなく、一つのシステムにある。タップを入口とし、ライトリングを複数の家電が共有する表現にして、同じ色で対応させ、一緒に変化させる。ばらばらだった家電が、生きているように呼応し合う。スマートホームは複数の機器をスマホの中で集計するが、本体どうしが光で共通に表現するやり方は、今回挙げた資料では確認できなかった。", "risk": "すべての家電にライトリングと相互の通信が必要で、一つのブランドで家全体をそろえるのは難しい。色だけでの区別は色覚に多様性のある人にとって分かりにくく（日本人男性の約 5%、日本眼科学会。色の組み合わせによっては見分けにくい）、色だけで区別せず、明るさや長さ、形でも同じ情報を示し、実際の光源で確かめる必要がある（電気ケトルではリングの長さで水量を示している）。本作はインダストリアルデザインの構想で、動作する試作機は作っていない。", "sources": [["Kasa HS300", "https://www.kasasmart.com/us/products/smart-plugs/kasa-smart-wi-fi-power-strip-hs300"], ["Shelly：Power Strip Gen4 説明書", "https://us.shelly.com/blogs/documentation/shelly-power-strip-gen4"], ["Samsung：SmartThings Energy", "https://www.samsung.com/ca/home-appliances/smartthings/energy"], ["PCWorld：Amazon Echo light meanings", "https://www.pcworld.com/article/578763/what-the-flashing-lights-on-your-amazon-echo-mean.html"], ["IT之家：鸿蒙智联碰一碰配网（中国語）", "https://www.ithome.com/0/588/251.htm"], ["Gustafsson & Gyllenswärd: The Power-Aware Cord (CHI 2005 EA)", "https://doi.org/10.1145/1056808.1056932"], ["日本眼科学会・日本眼科医会：先天色覚異常に関する要望書（2013）", "https://www.gankaikai.or.jp/info/20131024_colorvision.pdf"]], "checked": "2026-12-09 確認。いずれも公開資料による調査で、実際には使っていない", "sceneImage": {"src": "/works/scene/alive.jpg", "alt": "机の下で電源タップのコードが絡まり、手を伸ばしてプラグを探している", "note": "AI で生成した場面のイメージ"}},
      motto: '電気製品の出力を目で感じ取れるようになると、人は環境に関心を持つようになる。',
      title: 'ALIVE：ライトリングで家電に統一したイメージをつくる',
      type: 'インダストリアルデザイン / 家電システム',
      category: '工業デザイン / スマート家電',
      year: '2023–2024',
      period: '2023–2024・学部卒業後の個人制作',
      status: '工業デザインのコンセプト',
      role: '一人で担当：製品定義、調査、造形とCMF、ライトリングのインタラクション、C4Dモデリングとレンダリング',
      methods: 'コンセント使用の問題整理、家電の電力分布調査、人間工学分析、C4Dモデリングとアニメーション',
      next: 'インダストリアルデザイン構想 · レンダリング、構造表現、リングのアニメーションを制作。機能試作は未制作。',
      evidence: '調査からコンセントの使い方の問題 11 個を整理し、3 つの核心にまとめた。色の帯は一般的な家電の消費電力の分布で区切る。コンセプト設計で、機能試作はない。',
      description: '電源タップから出発し、一つのライトリングでタップ・電気ケトル・電子レンジをつなぐ。光の色で消費電力を示し、リングが同時に変化することで、機械どうしがつながり、どこか「生きている」ように感じられる。',
      question: 'タップにプラグが密集し、ある家電を抜こうとしても対応する線が見つからない。どの家電が電力を多く使っているかも見えない。家電はそれぞれ別の表示灯を点けており、互いに関係がない。',
      process: [
        ['電源タップ：色で電力を示す', '電力に応じて色が変わり、絡まった配線でもプラグが見つかる。放置で消灯、軽くたたくと起動。'],
        ['機器の間：リングが同期', '機器が動くと、本体のリングと電源タップの対応する差込口のリングが一緒に変わり、生きているように呼応する。'],
        ['ケトル：情報は上面に', 'ケトルは上から見ることが多いので、水量と温度をふたのリングに表示。'],
        ['レンジ：かざして設定', 'スマホの円とダイヤルの円が対応し、かざすと時間と温度が届く。'],
      ],
      processIcons: ['plug', 'refresh', 'eye', 'phone'],
      outcomes: [
        '三つの家電が同じライトリングを使い、互いの状態が対応する。',
        '各家電は使い方に合わせて情報を置く：ケトルは上面、レンジはスマホをかざす。',
      ],
      image: '/works/portfolio/2026/alive-family.jpg',
      cover: '/works/portfolio/covers/alive.jpg',
      gallery: [],
      modules: [
        { kicker: '出発点 · 電源タップ', title: '色が電力を伝え、絡まった配線でもプラグが見つかる', text: '調査でコンセント使用の問題を11項目整理した（「配線が乱れて対応プラグが見つからない」「どの差込口が電気を使っているか分からない」など）。差込口のリングは電力に応じて色を変える。家庭では低電力の機器が多いため、0〜300 Wで色の変化を細かくした。いま一番電力を使っている機器も、色でひと目で分かる。', points: [
            '配線が乱れても、消費電力から対応するプラグを推測',
            '10秒で休止、軽くたたいた振動で起動し、ライト自体の電力を抑える',
            '規格とインターフェースは汎用品に合わせ、無駄を減らす',
          ], images: [
            { src: '/works/portfolio/redraw/alive-problems-ja.jpg', alt: '電源タップの11の問題と3つの核心課題', caption: '調査で挙げた11の問題と、そこから抽出した3つの核心課題（2024年の出願用ポートフォリオから再構成）', wide: true },
            { src: '/works/portfolio/alive-2023/power-color-ja.svg', alt: '色と消費電力の対応', caption: '色と消費電力の対応：当時調べた一般的な家電の消費電力の比率をもとに色の帯を区切った。家にある家電の電力がまったく同じになることはまずないので、家電ごとに色の濃さが変わる（元の作品集をもとに再描画）', wide: true },
            { src: '/works/portfolio/redraw/alive-power-pie-ja.jpg', alt: '家電の電力分布の円グラフ', caption: '家電の電力分布：低電力が多数（設計時に一般的な家電の消費電力から整理した目安で、実測の統計ではない）' },
            { src: '/works/portfolio/2026/alive-mess-off.jpg', alt: '消灯時の絡んだコード', caption: '普段は消灯：どのプラグがどの家電か分からない', half: true },
            { src: '/works/portfolio/2026/alive-mess-on.jpg', alt: 'タップを軽くたたいて点灯したリング', caption: 'タップを軽くたたく：各口が電力に応じて点灯し、家電と同じ色に（赤＝約 1800 W のケトル、黄＝約 300 W の電子レンジ。例の値）', half: true },
            { src: '/works/portfolio/alive-2023/strip-sketch-use.jpg', alt: '使い方スケッチ：軽くたたいて起動、消費電力でプラグを探す', caption: '使い方スケッチ：軽くたたいて起動、消費電力でプラグを探す', small: true },
            { src: '/works/portfolio/2026/alive-strip-exploded.jpg', alt: 'タップ内部の分解図', caption: '内部構造：ライト、ボタンと保護、センサー、制御、電源変換', wide: true },
          ] },
        { kicker: 'システム · 機器の間', title: 'リングが一緒に変わり、家電が「生きて」くる', text: '三つの家電は同じライトリングの言語を共有する。機器が動くと、本体のリングとタップの対応する差込口のリングが同期して変わり、独立した機器同士に連動感が生まれ、生きているように呼応し合う。', images: [
            { src: '/works/portfolio/redraw/alive-three-nodes-ja.jpg', alt: '3つの家電ノードがそれぞれ表示する内容', caption: '3つの家電ノードがそれぞれ表示する内容', wide: true },
            { src: '/works/portfolio/alive-2023/ring-sketch.jpg', alt: 'ライトリングの構造スケッチ：上が導光リング、下がLEDベースと駆動部', caption: 'ライトリングの構造スケッチ：上が導光リング、下がLEDベースと駆動部', wide: true },
          ] },
        { kicker: '電気ケトル · 人間工学', title: '人は上から見る。だから情報は上面に', text: 'ケトルは目線より低い台に置かれることが多く、人は上から見下ろす。側面の水位窓は膝と腰を曲げないと見えず負担になる。また人は沸騰で100 ℃を感じられても、他の温度は判断しにくい。そこで水量と温度を蓋のリングに表示し、台座のリングも同期して「通電しているか、沸かしているか」に応える。', images: [
            { src: '/works/portfolio/2026/alive-kettle-levels.jpg', alt: 'ケトル上面のリング', caption: '上面のライトリング：光る長さが水量、色が温度', wide: true },
            { src: '/works/portfolio/alive-2023/kettle-ergonomics.jpg', alt: '側面を見る姿勢と上から見る姿勢', caption: '側面から見る姿勢と上から見る姿勢' },
            { src: '/works/portfolio/2026/alive-kettles.jpg', alt: '加熱中のリング', caption: '加熱中はライトリングが暖色に変わる' },
          ] },
        { kicker: '電子レンジ · かざして設定', title: 'スマホの円と本体の円が対応する', text: 'スマホで料理カードを選ぶと、カードの円と本体ダイヤルの円が自然に対応し、スマホをかざすよう促す。NFCで時間と温度を一度に送り、ダイヤル外周のプログレスバーが残り時間を示して待つ不安を和らげる。当時は温度の表現とデザイン言語の統一を主に考えていた。「画像で設定する」というアイデアは、後のAI予測画像オーブンへ発展した。', images: [
            { src: '/works/portfolio/2026/alive-microwave-phone.jpg', alt: 'ダイヤルにスマホをかざす', caption: 'スマートフォンをダイヤルに当てて設定を送る', wide: true },
            { src: '/works/portfolio/2026/alive-microwave-knobs.jpg', alt: '電子レンジの時間ダイヤルと温度ダイヤル', caption: '上は時間（外周が進捗バー）、下は温度（押すと電子レンジとオーブンを切り替え）', wide: true },
          ] },
      ],
      videos: [
        { src: '/works/portfolio/alive-2023/alive-demo.mp4', poster: '/works/portfolio/alive-2023/alive-demo-poster.jpg', caption: 'C4Dデモ：0:04 電源タップ（電力に応じて点灯、10秒で消灯、軽くたたくと起動）→ 0:20 ケトル（ベース、水量と温度、点滅で知らせる）→ 0:48 電子レンジ（時間と火力の設定、進行表示）。元動画は低解像度で、動画内の文字は英語。' },
      ],
      href: '/works/alive-energy-link',
    },
    {
      id: 'factory-planning',
      title: '鑫豊科技インターン：BtoBの工場計画とブランドVI',
      type: 'インターン / 空間計画',
      category: 'インターン / BtoB工場計画とブランド',
      year: '2023',
      period: '学部在学中のインターン・鑫豊科技（2023年1〜2月）',
      status: '企業インターンでの制作',
      role: 'インターン：工場の3Dモデリングとレンダリング、ゾーンと動線の表示、ロゴデザインとVIの展開',
      methods: 'C4Dモデリングとレンダリング、Illustrator、VIガイドライン',
      next: '企業インターン · 1・2階のレンダリングと会社ロゴを納品。VIの展開ページはポートフォリオ制作時に追加。',
      description: '貴金属の精錬設備メーカーでのインターン。3Dレンダリングで工場計画を分かりやすくし、機械設計の担当者とすばやく認識を合わせた。会社ロゴもデザインし、簡潔なVIに展開した。',
      question: 'BtoBの案件では、計画案を設計・技術・管理の各担当の間で何度も確認する。平面図と文章だけでは伝わりにくく、時間がかかり、誤解も生じやすい。ブランド面では、以前の「金鑫」マークは社名と一致せず名刺にしか使われず、設備銘板は黒地に白文字だけだった。',
      process: [
        ['レンダリングで合意', '1・2階を3Dにし、機械設計の担当者とゾーンごとに確認。'],
        ['ゾーンと動線', '生産・倉庫・事務エリア、見学動線、防火扉、搬出入口を表示。'],
        ['ブランド刷新', '「金鑫」のマークを、社名の「鑫」と「丰」（「豊」の簡体字）をそのまま形にしたマークへ替えた。赤は落ち着いた深い色を選んだ。'],
        ['すべての接点で統一', 'マーク・色・書体を設備本体、銘板と資料、名刺に展開。'],
      ],
      processIcons: ['cube', 'route', 'pen', 'layers'],
      outcomes: [
        '平面図と長い説明の代わりに3Dレンダリングを使い、技術者が図を見てすぐ確認や指摘をできるようにした。',
        '名刺にしかなかった「金鑫」から、社名と一致する「鑫豊」へ。生産工場から設備製品のブランドへ向かう一歩として、マスターブランドの下で事業と設備の種類ごとに名前を付け、設備を見ればどの会社のものか分かるようにした。',
      ],
      image: '/works/portfolio/factory-safety-vi/factory-first-floor.jpg',
      cover: '/works/portfolio/covers/factory.jpg',
      gallery: [],
      modules: [
        { kicker: 'BtoBのコミュニケーション · 工場計画', title: '説明の代わりにレンダリングで、機械設計者とすばやく合意', text: 'C4Dで1・2階をモデル化してゾーンと動線を示し、そのレンダリングを使って機械設計の担当者と設備位置や通路をゾーンごとに確認した。平面図と文章に比べ、相手がその場で図を指して問題を指摘でき、文章で説明し直す手間が減った。', points: ['1階：生産、倉庫、部品、サービスエリア', '2階：生産エリア、見学動線、事務所', '防火扉や搬出入口など、安全に関わる位置を表示'], images: [
            { src: '/works/portfolio/factory-safety-vi/factory-second-floor.jpg', alt: '工場2階の計画レンダリング', caption: '2階：生産エリア、見学動線、事務所', wide: true },
          ] },
        { kicker: 'ブランド刷新 · 「金鑫」から「鑫豊」へ', title: 'マークと社名がようやく一致した', text: '以前は「金鑫」と読める回転を思わせる鉤形のマークと、緑色の地に金文字の名刺を使っていた。社名と一致せず、細い線は銘板サイズでつぶれ、配色も商社や宝飾店のよう。新しいマークは三つの扇形が「鑫」の三つの「金」を表し、その下に簡体字の「丰」（豊）を置く。黒みのある赤に墨黒と鋼グレーを合わせ、設備メーカーらしい印象にした。', images: [
            { src: '/works/portfolio/xinfeng/vi-upgrade.jpg', alt: '刷新前後の比較（VIの展開ページはポートフォリオ制作時に追加、以下同）', caption: '刷新前後の比較（VIの展開ページはポートフォリオ制作時に追加、以下同）。中国企業向けのVIのため、ボードは中国語のまま', wide: true },
          ] },
        { kicker: 'ブランド計画 · 一つのマスターブランド', title: '先にルールを決め、機械とすべての接点に展開する', stacked: true, text: '元のデザイン案には、すでに「鑫豊化工／鑫豊冶金」の組み合わせがあり、それをルールにした。マークは同じで名称だけを替える。設備はカテゴリーで番号を振り（EL 電解、IN 溶解・鋳造、EX 抽出）、消耗品は付属品として扱う。同じ電解設備で三段階を比べた：旧マーク、ロゴだけ差し替え、VI統一後。最後の段階で初めて「鑫豊のどの種類の、どの一台か」が分かる。先にルールを決めて一貫させる考え方は、その後のプロダクト企画にも生きている。', points: [
            '本体：マークは左上に固定、カテゴリーと型番は右、赤い線で区切る',
            '銘板の資料番号を技術資料の表紙番号と一致させ、機械から説明書と図面をたどれる',
            '用途は三つだけ：設備、銘板と資料、名刺',
          ], images: [
            { src: '/works/portfolio/xinfeng/vi-brand.jpg', alt: 'マスターブランドと事業', caption: 'マスターブランドと事業' },
            { src: '/works/portfolio/xinfeng/vi-machine.jpg', alt: '同じ設備の三段階（設備本体はAI生成のイメージ画像）', caption: '同じ設備の三段階（設備本体はAI生成のイメージ画像）', wide: true },
            { src: '/works/portfolio/xinfeng/vi-nameplate.jpg', alt: '銘板と技術資料の対応', caption: '銘板と技術資料の対応（ポートフォリオ制作時の展開案）' },
            { src: '/works/portfolio/xinfeng/vi-card.jpg', alt: '名刺', caption: '名刺' },
          ] },
      ],
      href: '/works/factory-planning',
    },
    {
      id: 'corporate-vi',
      title: '力肯高科 VI：企業イメージデザイン課題',
      type: '授業課題 / 企業識別',
      category: '授業課題 / ロゴ・VIガイドライン',
      year: '2022',
      period: '2022・学部授業・企業イメージデザイン',
      status: '授業課題',
      role: '一人で担当：ロゴデザイン、ロゴの作図規定、VIマニュアルの編集',
      methods: 'Illustratorでのロゴ作図、標準色・書体の規定',
      next: '学部の授業課題。実際のブランドとしては使用していない。',
      description: '「力肯高科」の図形マークをデザインし、43ページのVIマニュアルにまとめた学部の授業課題。このマークは、のちに私自身のロゴへと発展した。',
      question: '文字中心のロゴは単独では識別しにくく、名刺・サイン・書類など媒体が変わると統一も保ちにくい。安定感と信頼感を伝える図形マークが必要だった。',
      process: [
        ['図形の抽出', 'Kの字を骨格に、余白と下から上へ向かう三角で図形マークを構成し、安定感と上向きの成長を表した。'],
        ['規定の整備', 'グリッドと比率でロゴの構成を定め、標準色、書体、中国語・英語表記の組み合わせを統一した。'],
        ['応用の展開', '各種の使用場面での使い方をマニュアルにまとめた。'],
      ],
      processIcons: ['pen', 'grid', 'book'],
      outcomes: [
        '文字中心のロゴから単独で使える図形マークを展開し、グリッド作図と中国語・英語表記の組み合わせの規定を整えた。',
        'ロゴ、作図規定、43ページのVIマニュアルを制作した。',
      ],
      image: '/works/portfolio/redraw/vi-cover.jpg',
      cover: '/works/portfolio/covers/corporate-vi.jpg',
      gallery: [
        { image: '/works/portfolio/redraw/vi-rationale-ja.jpg', alt: '幾何学的なKマークの由来と構成を示すページ', caption: 'ロゴの展開：文字中心のロゴから幾何学的なKマークへ。下の三角は上向きの成長を表す。' },
        { image: '/works/portfolio/redraw/vi-grid-ja.jpg', alt: '企業ロゴの幾何学的な作図グリッド', caption: '作図規定：グリッドと比率でロゴの使い方を定める。' },
        { image: '/works/portfolio/redraw/vi-wordmark-ja.jpg', alt: '企業ロゴの中国語・英語の組み合わせ', caption: 'ロゴの組み合わせ：中国語・英語の社名と図形マークの組み合わせを複数用意した。' },
      ],
      href: '/works/corporate-vi',
    },
    {
      id: 'sapporo-tram',
      title: '札幌市電 車体広告の魅力を高める提案：旧型車は歩み、新型車はこれから',
      type: '地域連携 / 車体広告',
      category: 'ビジュアルデザイン・地域連携',
      year: '2025–2026',
      period: '大学院・連携プロジェクト',
      status: '50社への提案（ウェブ掲載49組）・体験型プロトタイプ',
      role: '一人で担当：課題の発見、新旧二両の提案、50社の図案、側面図との位置合わせ、展示用ウェブ（背景情報・協力・内容確認：札幌市交通事業振興公社）',
      methods: '新旧二両の組み合わせ、企業ごとの提案制作、企業アンケート設計（計画）',
      next: '50社分の提案を制作。アンケート回収率、実際の出稿、広告への注目度はまだ測っていない。',
      description: '運営側との事前のやり取りでは、札幌市電の低床車両「シリウス」への車体広告の出稿は少ないとのことだった。車体広告の魅力を高める提案として、一つの企業の積み重ねてきた歩みを旧型車に、これからの展望を新型車に描く。二両が同じ街に現れると対比が生まれ、二両の違いが目を引き、見比べたい、撮りたいという気持ちを引き出す。',
      question: '新型車は車両そのもののデザインに特徴があり、側面に大きな黒い窓が続くため、コーポレートカラーや大きな絵を載せられる面が限られ、参考になる広告事例も少ない。',
      process: [
        ['新旧で役割を分ける', '企業の歩みを旧型車に、次の一歩を新型車に。'],
        ['企業ごとに提案を描く', '調査対象の各社にその企業の二両案を描き、図を見ながら答えられるようにする。'],
        ['街並みの展示', '30秒ごとに図案が替わる街並みのシミュレーション。'],
      ],
      outcomes: [
        '検証したいこと：二両は一両より目を引き、撮影したくなるか。新型車への出稿を考える理由になるか。',
        '回収率、出稿、注目度はまだ測っていない。',
      ],
      image: '/exhibits/sapporo-tram/paired-photography.webp',
      cover: '/works/portfolio/covers/sapporo-tram.jpg',
      gallery: [],
      href: '/works/sapporo-tram',
    },
    {
      id: 'fridge-timeline',
      market: {"title": "場面と類似のやり方", "scene": "主な場面：忙しい2〜3人の家庭が買い物から帰り、キッチンの調理台で袋を開け、冷蔵庫に詰め込む。今は記憶に頼るか、冷蔵庫のアプリに手入力している。つまずくのは二か所。入力が面倒で、すぐにやめてしまう。物が増えるとどこに置いたか覚えられず、奥のものは忘れられ、期限が切れて捨てることになる。望む結果は、わざわざ覚えなくても、冷蔵庫に何がどこにあり、いつ食べるべきかが分かること。", "notDo": "栄養分析とレシピ提案、ネットでの補充注文。", "task": "わざわざ覚えなくても、冷蔵庫に何があり、どこにあり、どれが期限間近かが分かる。", "columns": ["やり方", "例", "登録の方法", "どこに置き、どこから取るか", "期限の通知"], "rows": [["区画 + スマホアプリ", "調査した市販の冷蔵庫 10 機種（2023）でよくあるやり方", "手入力", "記憶に頼る", "入力したものだけ"], ["カメラによる認識", "サムスン Bespoke AI 冷蔵庫（AI Vision Inside、2024）", "出し入れのときに認識。生鮮食品 33 種類", "公開資料に記載なし", "日付は手入力。一覧は扉の大画面に表示"], ["AI によるリアルタイムの認識と分析", "ハイアール・カサーテ（Casarte）の AI 冷蔵庫（2025〜2026）", "入れると「AI の目」が自動で認識。2025 年の発表時は 210 種類以上、2026 年の報道では 2000 種類以上", "公開資料に記載なし", "期限間近を通知し、機器間で同期。健康レシピや、食材に合わせた急速冷凍・解凍もある"], ["バーコードで買い物リストへ", "GE Profile Kitchen Assistant 冷蔵庫（2026 年 1 月発表、メーカーは 4 月から米国で発売と発表）", "扉の外のディスペンサーにバーコードスキャナーを内蔵。使い切って補充したいものを読み取り、買い物リストに入れる。中身は野菜室のカメラでいつでも撮影して確認", "公開資料に記載なし", "公開資料に記載なし"], ["大規模言語モデルによる認識", "サムスン Bespoke AI Family Hub 冷蔵庫、AI Vision を Google Gemini ベースに（CES 2026 で展示、2026 年型は 2026 年 3 月 19 日に韓国で発売、2026 年 5 月から米国でソフトウェア更新として配信）", "出し入れの際に認識。対象は従来の数十種類から、より多くの生鮮食品・包装食品へ広がり、手書きラベルの容器も読み取る。冷凍室は認識できない。使える機能は機種・地域による", "公開資料に記載なし", "公開資料に記載なし"], ["冷蔵庫ライトナビ（本設計、2023）", "—", "冷蔵庫に入れる前、調理台で整理しながら一つずつスキャン（赤外線コード読み取り + 画像認識、構想）", "扉の外の角形ライト + 扉の中の棚のライトによる2段階のライト誘導で、置く場所と取る場所を示す。「新しい物は右、古い物は左」", "スマホの一覧と期限通知。ラベルを印刷して食品に貼る（構想、未実装）"]], "ours": "冷蔵庫ライトナビ（本設計、2023）", "gap": "「登録」の段階は、量産の AI 冷蔵庫がすでに本設計よりうまくこなしている。入れるだけで自動で認識し、習慣を変える必要がなく、期限の分析やレシピの提案までできる。調べた公開資料で説明されていないのは「どこに置き、どこから取るか」で、物が増えれば、人はまだ冷蔵庫の中を探すことになる。2026 年の新製品も同じで、GE はスキャナーを扉の外に付けたが、読み取るのは「何を買い足すか」であり、サムスンが 2026 年 3 月に韓国で発売し、5 月に米国で配信を始めた Gemini による認識も、広げたのは認識できる種類で、置き場所を記録するとは書かれていない。実際に探す速さを、本設計とこれらの製品で比べたことはない。本設計は位置と秩序に重点を置き、2段階のライト誘導で置く場所と取る場所を示す。20 名を 2 群に分けた画像による模擬実験では、指定の食材を見つけるまでの平均時間は、通常の冷蔵庫群が 44 秒、ライト誘導群が 15 秒だった。", "risk": "調理台でのスキャンは、付属品が一つと動作が一つ増える。入れるときに認識する方式なら、利用者の習慣を変えずに済む。AI によるリアルタイム認識が広まると、この段階の価値は下がり、本設計で意味が残るのはライトによる位置の誘導と「新しい物は右、古い物は左」の秩序になる。本設計は 2023 年の学部卒業制作で、C4D のアニメーションと 1/4ライトモデルのみ。「新しい物は右、古い物は左」は家族全員が守る必要があり、続くかどうかは実際の家庭で確かめていない。", "sources": [["Tom’s Guide 2024-01-04（サムスン AI Vision Inside）", "https://www.tomsguide.com/news/samsung-unveils-2024-bespoke-family-hub-refrigerator-with-vision-ai-heres-what-it-can-do"], ["极客公园 2025-06-26（カサーテ、中国語）", "https://www.geekpark.net/news/350884"], ["中華網（china.com）2026-08-21（カサーテ、メーカー発表の転載、中国語）", "https://mtz.china.com/touzi/2026/0821/260650.html"], ["Business Wire 2026-01-02（GE Profile Kitchen Assistant）", "https://www.businesswire.com/news/home/20260102642086/en/GE-Profile-Unveils-Game-Changing-Smart-Refrigerator-with-Kitchen-Assistant-Revolutionizing-Grocery-Shopping-and-Meal-Planning"], ["heise online（CES 2026、サムスン Gemini 冷蔵庫）", "https://heise.de/-11135459"], ["Samsung Newsroom 韓国 2026-03-19（2026 年型 Bespoke AI Family Hub、韓国語）", "https://news.samsung.com/kr/%ec%82%bc%ec%84%b1%ec%a0%84%ec%9e%90-ai-%ec%8b%9d%ec%9e%ac%eb%a3%8c-%ea%b4%80%eb%a6%ac-%ea%b0%95%ed%99%94%ed%95%9c-2026%eb%85%84%ed%98%95-%eb%b9%84%ec%8a%a4%ed%8f%ac%ed%81%ac-ai-%ed%8c%a8%eb%b0%80"], ["Samsung Newsroom 2026-05-11（Gemini AI Vision 更新）", "https://news.samsung.com/global/samsung-expands-ai-capabilities-of-bespoke-ai-refrigerator-family-hub-with-major-updates"], ["UNEP Food Waste Index Report 2024（Key messages）", "https://wedocs.unep.org/bitstream/handle/20.500.11822/45275/Food-Waste-Index-2024-key-messages.pdf?sequence=8"], ["消費者庁：令和5年度食品ロス量推計値（2025-06-27）", "https://www.caa.go.jp/notice/entry/042653/"], ["環境省：食品ロス削減に向けた手引き（資料編、2025-03、p.3 仙台市 2019 年調査）", "https://www.env.go.jp/content/000303187.pdf"], ["QUT News：Farr-Wharton（Urban Informatics Research Lab）", "https://www.qut.edu.au/news?news-id=93835"]], "checked": "2026-12-07 確認、2026 年の新製品と「問題の大きさ」のデータは 2026-12-09 確認。いずれも公開資料と報道によるもので、実際には使っていない。カサーテの機能はメーカーの説明による", "sceneImage": {"src": "/works/scene/fridge.jpg", "alt": "帰宅して、買い物袋を手に、いっぱいの冷蔵庫の扉を開ける", "note": "AI で生成した場面のイメージ"}, "background": "問題の大きさ：国連環境計画（UNEP）の推計では、2022 年に世界で捨てられた食品は約 10.5 億トン、そのうち 60%（6.31 億トン）が家庭から出ている。日本の 2023 年度の食品ロスは 464 万トンで、家庭系が 233 万トンと約半分を占める。仙台市の 2019 年の家庭調査では、手つかずのまま捨てた理由は「品質の劣化」が 62.5%、「期限が切れた」が 24.4%（n=1,776 は理由の記録数で、回答者数ではない）で、保管と食べる時機に課題があることが分かる。クイーンズランド工科大学（QUT）の研究は家庭の食品廃棄の原因を三つに分けており、その一つが「どこに置いたか分からない」ことだ。見えない食品は、食べられないまま残りやすい。本設計が狙うのはこの部分である。"},
      motto: 'モノがどこにあるのか、モノの有効期間を、覚える必要はない。',
      title: '冷蔵庫ライトナビ：卓上スキャナーと光の案内で、冷蔵庫の食品をすばやく管理する',
      type: 'プロダクトシステム / 食材管理',
      category: 'プロダクトシステム / 食材管理',
      year: '2022–2023',
      period: '2022–2023・学部卒業制作',
      status: '学部卒業制作・アニメーション、模型、画像実験',
      role: '一人で担当：競合製品の調査、課題定義、行動フロー、造形とCMF、ライトのインタラクション、C4Dアニメーション、1/4ライトモデル',
      methods: '冷蔵庫10機種の調査、行動フロー分析、人体寸法による検討、C4Dモデリングとアニメーション、1/4ライトモデル、画像による検索の対照実験',
      next: '学部卒業制作 · C4Dの手順アニメーションと1/4ライトモデルを制作し、画像による検索の対照実験を実施。ラベル印刷は未実装、認識精度と実機での使用は未検証。',
      evidence: '20名の画像による対照実験：ライト誘導群は指定の食材を平均 15 秒で見つけた（通常の冷蔵庫群は 44 秒）。満足度は 4.5 対 3.2（1〜5）。ほかに市販冷蔵庫 10 機種を調査。',
      description: '食材が家に入ってから冷蔵庫に収まるまでをつなぐ：冷蔵庫横の調理台で整理しながらスキャンし、ライトがどこに入れるか、後でどこから取るかを順に示す。',
      question: '忙しい2〜3人の家庭では、買い物袋ごと冷蔵庫に押し込みがち。物が増えると見つからず、隅の物ほど忘れられ、期限切れで捨てることになる。調べた市販の冷蔵庫10機種はゾーン分けやアプリがあるものの、登録が面倒で、物をすぐ見つける助けにはならない。',
      process: [
        ['調理台でスキャン', '食材を整理する調理台で一つずつスキャンし、冷蔵庫に入れる前に登録する。'],
        ['受取番号式の秩序', '種類で段を分け、同じ段では新しい物を右へ。位置を覚えなくてよい。'],
        ['2段階のライト誘導', '扉のライトがどの扉かを、庫内のライトがどの位置かを示す。'],
        ['スマホで確認・取り出し', 'スマホで食材と日付を探すと、その位置が光る。'],
      ],
      processIcons: ['camera', 'pin', 'light', 'phone'],
      outcomes: [
        '効率の核は秩序。「新しい物は右、古い物は左」という一つの規則と2段階のライトで、物の位置を覚えなくてよくなる。画像による模擬実験では、指定の食材を見つけるまでの平均時間はライト誘導群が 15 秒、通常の冷蔵庫群が 44 秒だった。',
        '登録は帰宅後に調理台で整理するときに行い、冷蔵庫に入れてから認識するのを待たない。ただし登録はカメラ付きのAI冷蔵庫も解決し始めているため、この案ならではの部分は上のライト誘導にある。',
      ],
      image: '/works/portfolio/redraw/fridge-storyboard-ja.jpg',
      cover: '/works/portfolio/covers/fridge.jpg',
      gallery: [
        { image: '/works/portfolio/2026/fridge-kitchen.jpg', alt: 'キッチンの冷蔵庫レンダリング', caption: '調理台のすぐ横に置く' },
        { image: '/works/portfolio/2026/fridge-cmf.jpg', alt: '4つの配色', caption: 'CMF：本体4色' },
        { image: '/works/portfolio/fridge-timeline-system.jpg', alt: '2026年にAIで再構成した方案図（2023年の元の設計ではない）', caption: '2026年にAIで再構成した方案図（2023年の元の設計ではない）。図中は中国語', wide: true },
      ],
      videos: [
        { src: '/works/portfolio/fridge-2023/flow-demo.mp4', poster: '/works/portfolio/fridge-2023/flow-demo-poster.jpg', caption: 'C4Dの手順アニメーション（2023）：スキャナーを外す → 卓上でスキャン → 庫内ライト誘導 → 扉の外の角形ライト。' },
        { src: '/works/portfolio/fridge-2023/scan-view.mp4', poster: '/works/portfolio/fridge-2023/scan-view-poster.jpg', caption: 'スキャン視点：食材を一つずつスキャン範囲に置く。' },
      ],
      research: { sample: '市販の冷蔵庫10機種（サムスン、ハイアール、シャオミ、Midea（美的）、コンカ、オークス、Chigo（志高）、カサーテ、ダミエル、Viomi（雲米））を調べ、6つの問題を整理した。そのうち3つが設計の方向を決めた。その前にアンケートでユーザー像と最初の方向を確かめた（論文には比率のみ記載、回答者数の記録なし）。あわせて対照実験を行った。年齢や家族構成の異なる20名を2群に分け、物が多い冷蔵庫内を画像で再現し、一方は通常の冷蔵庫、もう一方はライト誘導付きの冷蔵庫で指定の食材を探してもらった。見つけるまでの時間を記録し、使い心地を5段階で評価してもらった。', metrics: [['44 → 15 秒', '平均検索時間', '通常の冷蔵庫群 → ライト誘導群'], ['3.2 → 4.5', '満足度（1〜5）', '両群の平均評価（同じ順）'], ['20名', '対照実験', '2群、画像で物の多い庫内を再現']], decisions: [
          ['区分けは整理を助けない', '多くの冷蔵庫に区分けはあるが、整頓を手伝ってはくれない → 決まった位置とライトで誘導。'],
          ['アプリの登録が分かりにくい', 'スマートアプリはあるが、登録と管理が分かりにくい → 登録を卓上スキャンへ移す。'],
          ['物が多いと見つからない', '収納した物をすぐ見つける手段がない → ドア外と庫内の二段階ライトで位置を示す。'],
        ], charts: [
          { title: 'スマート冷蔵庫で重視する点（複数回答）', unit: '%', total: 100, bars: [['鮮度保持・抗菌消臭', 79.5], ['省エネ', 75.3], ['デジタル操作', 44.6], ['食材管理', 33.3, true], ['遠隔操作', 12.8]], note: '食材管理は4位：登録が十分に手軽でなければ使われない。' },
          { title: 'スマホアプリは役に立つか', unit: '%', total: 100, bars: [['役立つ', 65.8, true], ['役立たない', 34.2]], note: 'そこでスマホを主な入口にした。' },
          { title: '冷蔵庫に画面がほしいか', unit: '%', total: 100, bars: [['ほしい', 38.0], ['どちらでも', 49.7, true], ['いらない', 12.3]], note: '約半数がどちらでも：扉の画面はスマホの補助にとどめた。' },
          { title: '好きな操作方法', unit: '%', total: 100, bars: [['タッチ', 42.6, true], ['ダイヤル', 26.5, true], ['ボタン', 16.9], ['リモコン', 10.8], ['その他', 3.2]], note: '扉の画面はタッチ、待機の時計は針を回してタイマーにできる。' },
        ], limitation: '学部卒業制作 · C4Dの手順アニメーションと1/4ライトモデルを制作し、画像による検索の対照実験を実施。ラベル印刷は未実装、認識精度と実機での使用は未検証。' },
      modules: [
        { kicker: '着眼点 · 調理台でのスキャン', title: '仕分ける調理台で、ついでに登録する', text: '袋を開けて仕分けるのは冷蔵庫の前ではなくキッチンの調理台。そこが登録にいちばん合う瞬間だ。そこでスキャナーを独立した付属品にした。普段は扉の画面の横に磁石で付いて充電し、使うときは外して調理台へ。一つずつスキャンしてから、まとめて冷蔵庫に入れる。', points: [
            '赤外線コード読み取り＋画像認識。ラベル印刷は構想のみで未実装',
            '円柱形から角柱形へ。可動部が一つ減り、冷蔵庫にも磁石で戻しやすい',
            '輪郭のライトが「動作中」とスキャン範囲を同時に示す',
          ], images: [
            { src: '/works/portfolio/fridge-2023/behavior-flow-ja.svg', alt: '入れる・取り出す行動フロー', caption: '行動フロー（卒業制作をもとに再構成）', wide: true },
            { src: '/works/portfolio/2026/fridge-scan-beam.jpg', alt: '調理台にスキャン範囲を投影するスキャナー', caption: '調理台に置いてスキャン範囲を投影' },
            { src: '/works/portfolio/fridge-2023/thesis-scanner-sketch.jpg', alt: 'スキャナーの形態スケッチ', caption: '形態検討：円柱から角柱へ' },
            { src: '/works/portfolio/fridge-2023/model-scanner.jpg', alt: 'スキャナーの模型', caption: 'スキャナーの模型' },
          ], stacked: true },
        { kicker: '秩序 · 中国の宅配便の受取番号から', title: '新しい物は右、古い物は左', text: '中国の宅配便の受取所では、27-5-3002（棚・段・日付・番号）のような番号で、千個を超える荷物から一つを見つける。冷蔵庫の物はずっと少ないが、同じ秩序が要る。種類で段を分け、同じ段では入れた順に左から右へ並べる。位置は覚えられなくても、規則一つなら覚えられる。', points: [
            '手間のかけ方で2つの収納：シンプル版は袋ごと大きな箱に入れ、日付順に箱ごと左へ寄せる。細分版は一つずつ詰め替えてラベルを貼る',
            'いちばん左が最も古い物。まずそれから食べる',
          ], images: [
            { src: '/works/portfolio/fridge-2023/order-rule-ja.svg', alt: '受取番号の規則と冷蔵庫内の並べ方', caption: '受取番号 → 冷蔵庫内の並べ方（再作図）', wide: true },
            { src: '/works/portfolio/redraw/fridge-midterm-concept-ja.jpg', alt: '中間発表：コンセプトの出発点', caption: '中間発表：宅配の倉庫管理 → スマート倉庫管理 → ライト誘導' },
          ], stacked: true },
        { kicker: 'ライト · 2段階の誘導', title: '扉の外でどの扉かを、扉の中でどの段かを示す', text: '位置が決まると、まず該当する扉のライトが点く。ライトは隠し取っ手に沿い、形で開ける向きを示す。扉を開けると該当する段のライトが点く。取り出しも同じで、スマホか扉の画面で食材を「取り出す」へドラッグすると、その扉のライトが点滅する。', points: [
            '取っ手の範囲は中国人成人女性5パーセンタイルから男性95パーセンタイルまでの手を上げた高さで決めた',
            '画面の高さは立位の目の高さと操作距離40 cmから算出',
          ], images: [
            { src: '/works/portfolio/2026/fridge-door.jpg', alt: '取っ手横の角形ライト', caption: '扉の外：取っ手横の角形ライト', wide: true },
            { src: '/works/portfolio/fridge-2023/render-interior-sequence.jpg', alt: '段ごとに点灯する庫内ライト', caption: '扉の中：該当する棚のライトゾーンが点灯し、食材を入れると消える' },
            { src: '/works/portfolio/fridge-2023/thesis-ergonomics-sketch.jpg', alt: '手を上げた高さと取っ手位置のスケッチ', caption: '手を上げた高さと取っ手の範囲' },
            { src: '/works/portfolio/redraw/fridge-handle-survey-ja.jpg', alt: '冷蔵庫の取っ手の好みアンケート', caption: '卒業論文のアンケート：回答者の多くが隠し取っ手を好んだため、ライトをその溝に入れた', wide: true },
          ] },
        { kicker: '画面 · 扉の画面とスマホ', title: '主な入口はスマホ、扉の画面はその場で要る物だけ', text: '扉の画面はスマホの補助に徹する。待機中は針を回してタイマーを設定できる時計で、その下に期限カードを重ね、期限の近い物を一番上に置く。スキャナーを外すと流れの画面に切り替わり、いまスキャンした物と置き場所を示し、2段階のライトで一つずつ収納を案内する。取り出すときは「取り出す」へドラッグする。スマホは同じことをより詳しく行う：段ごとの在庫、検索、ライト、取り出し。', images: [
            { src: '/works/portfolio/2026/fridge-ui-door-a-ja.jpg', alt: '扉の画面：待機の期限カードと登録', caption: '扉の画面 ①②：待機 → 登録', wide: true },
            { src: '/works/portfolio/2026/fridge-ui-door-b-ja.jpg', alt: '扉の画面：収納と取り出し', caption: '扉の画面 ③④：収納 → 取り出し（元のフローに沿って2026年に描き直し）', wide: true },
            { src: '/works/portfolio/2026/fridge-ui-phone-ja.jpg', alt: 'スマホ：ホーム・探す・取り出し', caption: 'スマホ：今日食べる物 → 探してライト → 取り出し', wide: true },
          ], stacked: true },
        { kicker: '試作 · 1/4ライトモデル', title: '誘導が実際に光るモデル', text: 'PVC板で1/4の本体と扉をつくり、扉の溝に5 VのLEDテープを埋め込んだ。背面のブレッドボードとスイッチで1本ずつ点灯でき、2段階の誘導がどこにどう見えるかを示す。', images: [
            { src: '/works/portfolio/redraw/fridge-sketches-ja.jpg', alt: '卒業論文の案スケッチ', caption: '2023年の卒業論文にある15枚の案スケッチから8枚', wide: true },
            { src: '/works/portfolio/redraw/fridge-model-process-ja.jpg', alt: '1/4模型の制作', caption: 'PVC板から完成したライトモデルまで（卒業論文の写真）', wide: true },
            { src: '/works/portfolio/fridge-2023/model-full.jpg', alt: '1/4冷蔵庫模型とスキャナー', caption: '本体とスキャナー（2023年の写真は解像度が低く、2026年に拡大・ノイズ除去。形は変えていない）' },
            { src: '/works/portfolio/fridge-2023/model-lit.jpg', alt: '扉のライトが点灯', caption: '扉のライトを個別に点灯' },
            { src: '/works/portfolio/fridge-2023/model-open.jpg', alt: '両扉を開けた模型', caption: '扉を開けた状態：棚、ドアポケット、引き出し' },
            { src: '/works/portfolio/fridge-2023/model-interior.jpg', alt: '模型内部のライト', caption: '庫内の段のライト' },
            { src: '/works/portfolio/fridge-2023/model-wiring.jpg', alt: '背面の配線', caption: '背面の配線、1本ずつスイッチで制御', wide: true },
          ] },
      ],
      href: '/works/fridge-timeline',
    },
  ],
  zh: [
    {
      id: 'co-creative-ai-training',
      market: {"title": "场景与同类做法", "scene": "主场景：用“高级感”“特别一点”这类词请 AI 帮忙构想，研究里用的是晚餐计划。现在的办法是反复改提示词，或者接受 AI 给的版本。卡在看不到 AI 把这个词理解成了什么、把哪件事排在了前面。想要的是结果更像自己想的，又不用每个细节都自己定。", "notDo": "有标准答案的任务，比如查资料、改错字。", "task": "让 AI 按我的理解，而不是按大众的理解来生成。", "columns": ["做法", "个人偏好从哪来", "能否看到 AI 对这一次用词的理解", "修正的粒度", "主导权由谁定"], "rows": [["长期记忆与自定义指令（ChatGPT）", "事先写好，或从过往对话里积累", "能看记忆摘要，但不是对这句话的解释", "整条记忆", "默认 AI；用户主要靠编辑记忆来调整"], ["从选择里学口味（Midjourney 个性化档案）", "给图片打分、成对选择，或上传一组参考图（情绪板），学出审美档案", "看不到", "换档案或调强度", "AI，从你的选择里学"], ["AI 反问（各家对话产品）", "当场回答", "只看到它问出口的那部分", "一问一答", "AI 决定什么时候问"], ["先审计划再执行（Gemini Deep Research）", "AI 先写研究计划，开始前可以修改", "看到的是它要走的步骤，不是它怎么理解价值词", "执行前改整份计划", "AI 写计划，用户整体批准"], ["动手前先征求许可（ChatGPT agent）", "你交代的任务；做有后果的操作前先问你", "看到它接下来要做什么", "允许、打断、接手或停止", "任务由人给；按官方说明，AI 在有后果的操作前会先问"], ["本方案", "当场对着 AI 写出的理解补充", "能：每个价值项目的意思、理由和先后", "每个项目单独改", "看过 AI 怎么理解这个词后，用户逐项决定"]], "ours": "本方案", "gap": "前两种解决的是“下次更懂我”；这一次 AI 把模糊的词理解成了什么，用户还是看不到。反问只覆盖 AI 自己意识到的不确定，它没意识到的偏差不会被问出来。先审计划、操作前征求许可，是在步骤和操作层面把控制权交回用户，但“好看”到底由你还是 AI 来定义，没有被摆到桌面上。本方案把这层理解亮出来，让用户逐项决定由谁主导。", "risk": "理解面板会增加阅读量。第 2 阶段比较的正是三种界面（只有对话记录 / 显示 AI 的理解 / 理解可编辑＋判断分担＋例文生成）各自的负担。", "sources": [["OpenAI Help Center: Memory FAQ", "https://help.openai.com/en/articles/8590148-memory-faq"], ["Midjourney Docs: Personalization", "https://docs.midjourney.com/docs/personalization"], ["Midjourney Updates: Profiles and Moodboards", "https://updates.midjourney.com/profiles-and-moodboards/"], ["Gemini Apps Help: Deep Research", "https://support.google.com/gemini/answer/15719111"], ["OpenAI: Introducing ChatGPT agent (2025-07)", "https://openai.com/index/introducing-chatgpt-agent/"]], "checked": "查阅于 2026-12-07"},
      hideParts: true,
      title: 'AI 对话主导权引导界面的设计与验证',
      type: 'AI 交互 / 硕士研究',
      category: 'AI 交互 / 硕士研究',
      year: '2025–2026',
      period: '研究生阶段 · 人机交互与 AI 体验',
      status: '硕士研究进行中',
      role: '独立完成：研究设计、调查与实验方案、交互概念、测试界面',
      methods: '场景比较调查、界面剧本比较、实际对话 + 眼动追踪（进行中）',
      next: '第 1 阶段调查已完成 · 第 2 阶段界面比较调查进行中 · 第 3 阶段眼动实验进行中。',
      evidence: '第 1 阶段 47 人场景比较调查：看重料理的一组对对话方式更敏感（条件评价差 0.97 vs 0.43，Mann–Whitney U 检验 p=.0021；三组间 Kruskal–Wallis p=.0078）。',
      description: '面对“好看”“高级感”这类抽象价值词，AI 会先做出自己的推断，却不说出来。界面把这个推断明示出来，引导用户拿自己的判断去比较，再决定每个话题由谁主导：自己判断、和 AI 商量，还是交给 AI。',
      question: '用户输入“高级感”“温馨”等感性词，AI 往往按大众理解生成，结果趋于平庸；用户也看不到 AI 是怎么理解的，无从纠正。',
      process: [
        ['说出想法', '用自己的话描述要什么，里面常有“特别”这类说不清的词。'],
        ['看见 AI 的理解', '右侧面板把这句话拆成价值项目，写出 AI 推测的意思、推测理由和先后顺序。'],
        ['发现偏差', '对照自己的想法，找出两种偏差：意思被限定、顺序被抢先决定。'],
        ['修正', '补一句话改意思或顺序，或者改某个项目由谁判断：自己判断、和 AI 商量、交给 AI。'],
      ],
      processIcons: ['message', 'eye', 'refresh', 'check'],
      outcomes: [
        '目标是让用户把自己独特的理解补进来，缩小个人理解和 AI 通用理解之间的隔阂；能否做到，正由第 2、3 阶段验证。',
        '每个价值项目都能选由谁来判断，不必整段对话都交给 AI，也不必样样自己定。',
        '接下来用眼动实验看：用户发现偏差后，会不会回看理解面板再修改。',
      ],
      image: '/works/portfolio/ai-cocreation-steps-zh.svg',
      cover: '/works/portfolio/covers/ai-cocreation.jpg',
      gallery: [
      ],
      research: { sample: '第 1 阶段场景比较调查：47 人阅读同一个晚餐构想的 4 种 AI 对话（给结论 / 一起商量 × 只谈料理 / 扩展到用餐氛围），先逐个评价，再一起排序。按更看重料理还是用餐氛围，把人分成三组比较。', metrics: [
          ['47 人', '场景比较调查', '4 种对话条件 × 5 项评价'],
          ['18 / 6 / 23', '三组人数', '看重料理 / 看重用餐氛围 / 两者相当'],
          ['0.97 vs 0.43', '条件评价差', '看重料理的一组对对话方式更敏感（p=.0021）'],
        ], decisions: [
          ['让 AI 的理解看得见', '觉得能参与，不等于想继续用。所以要让用户看到 AI 把模糊的词理解成了什么、把哪件事排在了前面。'],
          ['判断分担细到每个项目', '不同的人看重的东西不同，不能整段对话一刀切，要让用户对每个价值项目分别选由谁判断。'],
        ], limitation: '看重用餐氛围的一组只有 6 人，结果只作探索参考；第 2 阶段是对界面剧本的印象评价，不是实际操作；第 3 阶段的眼动实验正在进行，结果尚未分析。' },
      modules: [
        { kicker: '研究过程', title: '分三步验证：先找问题，再比界面，最后看真实对话', text: '三个阶段逐步推进：第 1 阶段（47 人）已完成，第 2 阶段界面比较进行中，第 3 阶段眼动实验进行中。各阶段做什么见下图。', stacked: true, images: [
            { src: '/works/portfolio/ai-research-stages-zh.svg', alt: '研究分三个阶段：场景比较调查、界面剧本比较、实际对话与眼动', wide: true },
          ] },
        { kicker: '测试界面', title: '左边是对话，右边是 AI 的理解和判断分担', text: '眼动实验用的测试界面，还在开发中。右侧每张卡片是一个价值项目：AI 推测、推测理由、可信度和依据的轮次，下面三个按钮选由谁判断；底部可以按当前设定生成下一句例文。对话用的是模拟角色，不含真实参与者数据。', stacked: true, images: [
            { src: '/works/portfolio/ai-test-ui-turn1-zh.jpg', alt: '测试界面：第 1 轮后右侧列出三个价值项目', caption: '第 1 轮后：AI 把用户的话拆成三个价值项目（按测试版界面重新排版、放大文字，原界面为中日混排；带编号的框为批注）', wide: true },
            { src: '/works/portfolio/ai-test-ui-turn3-zh.jpg', alt: '测试界面：第 3 轮确认偏差', caption: '第 3 轮：确认这顿饭的轻重（饱腹感、分量、油脂）与最初标准之间的偏差（按测试版界面重新排版并译为中文，原界面为日文；带编号的框为批注）', wide: true },
          ] },
        { kicker: '愿景', title: '从一次修正，到 AI 学会先问', text: '硕士研究只验证第一层：界面能不能让人发现 AI 理解的偏差，并顺手改过来。最初的设想更远：每次修正都记成一条记录，整理成这个人的感性档案，下次对话先按档案理解；在用户同意的前提下，修正前后的对照还能成为训练数据，让模型在模糊的感性词上先摆出理解、该问时先问。要训练的是这种对话方式，而不是把大家的修正汇总成一个新的大众答案。这部分不在研究范围内，保留为方向。', stacked: true, layers: [{ no: '01', title: '本研究', status: '正在验证', flow: '说出想法 → 看见 AI 的理解 → 发现偏差 → 修正 → AI 再回应' }, { no: '02', title: '延伸', status: '未实现', flow: '修正记录 → 个人感性档案 → 下次对话先按档案理解' }, { no: '03', title: '愿景', status: '未实现', flow: '经同意汇总修正前后对照 → 标注偏好与判断分担 → 训练模型：模糊的感性词先摆出理解，该问时先问' }], images: [] },
      ],
      href: '/works/ai-judgement',
    },
    {
      id: 'transparent-driving-hud',
      market: {"title": "同类做法与先例", "scene": "主场景：L2 辅助驾驶开了一段，路况平稳，驾驶员开始看手机或走神。现在靠驾驶员监测在视线离开够久之后提醒；提醒按时间触发，不看路上此刻有没有风险。想要的是在被提醒之前，就知道该不该看路、看哪边。", "task": "在路况需要的时候，自己把视线放回该看的地方。", "columns": ["做法", "先例", "和本方案的区别"], "rows": [["按时长提醒的驾驶员监测", "量产车的通行做法；UN R171 要求车速高于 10 km/h 时，视线离开最迟 5 秒提醒", "只看离开了多久，不看此刻路上有没有风险"], ["氛围灯提示方向", "奔驰主动盲区辅助：配主动氛围灯并开启警告时，报警时车内氛围灯同步亮起", "用在报警时刻，方向只分左右"], ["风挡下缘显示", "宝马 Panoramic Vision（2025 年随 iX3 量产）", "位置相近（风挡底部），显示主要驾驶信息和驾驶员自选的内容，不指向路上该看哪里"], ["AR-HUD 标注对象", "华为 AR-HUD（视场 13°×5°）", "视场有限，对位和延迟要求高；本方案只用下缘图标和方向"], ["灯带发接管请求（研究）", "Borojeni 等，AutomotiveUI 2016", "针对高度自动驾驶的接管时刻，不是 L2 的预防提示"], ["按情境调整监测（研究）", "AttenD2.0（Ahlström 等，2021）", "在后台判断，驾驶员看不到原因"], ["人继续开，只在危险时车来补", "丰田 Guardian（CES 2019）：放大人的操控，而不是取代", "只在危险时刻介入，平时没有可看的东西"], ["盯着驾驶员，必要时让车停下", "马自达 Co-Pilot：车内摄像头检测分心和瞌睡，异常时自动减速停车", "看的是驾驶员的状态，不是路上哪里值得看"], ["本方案", "—", "在没有紧急风险的时刻提示看哪里；方案 C 先判断你有没有看到，学会了就退场"]], "ours": "本方案", "gap": "量产做法要么在报警时刻才出现，要么只显示常规信息；研究里的情境判断留在后台。Guardian 和 Co-Pilot 同样以人继续开车为前提，但它们针对的是危险时刻或驾驶员状态。在报警之前告诉驾驶员看哪里，并随他是否已经看到而变化，让“看路”本身变得有意思，在本轮查到的资料里，还没有看到同样的整套做法。", "risk": "提示多了本身也会分心。所以提示只在车已经减速或让行的时刻出现，学会的种类不再提示；效果要靠 VR 实验检验。", "sources": [["Mercedes-Benz 车主手册：Active Blind Spot Assist", "https://moba.i.mercedes-benz.com/baix/cars/223.9_mbux_2021_a/en_GB/page/ID_680f413b4fde9a2b354ae36578d07aff-2bd0ae761c91654fac190d2b48da110e-en-GB.html"], ["BMW Group: World Premiere BMW iX3 (2025-09)", "https://newsroom.bmwgroup.com/global/world-premiere-bmw-ix3-en"], ["Huawei: AR-HUD at IAA Mobility 2021", "https://www.huawei.com/en/news/2021/9/huawei-ar-hud-iaa-mobility-2021"], ["Borojeni et al., AutomotiveUI 2016", "https://dblp.org/rec/conf/automotiveUI/BorojeniCHB16.html"], ["Ahlström et al., AttenD2.0 (IEEE T-ITS 2021)", "https://www.saferresearch.com/node/2781"], ["Toyota Newsroom: Toyota Guardian (CES 2019)", "https://global.toyota/en/newsroom/corporate/26069806.html"], ["Mazda: Mazda Co-Pilot Concept", "https://www.mazda.com/en/innovation/technology/co-pilot/"], ["IIHS: Drivers quickly learn to skirt limits set by partial automation (2024-09)", "https://www.iihs.org/news/detail/drivers-quickly-learn-to-skirt-limits-set-by-partial-automation-systems"], ["Gaspar & Carney, Human Factors 61(8), 2019", "https://trid.trb.org/View/1660980"], ["Gershon, Mehler & Reimer, Traffic Injury Prevention 24(4), 2023", "https://dspace.mit.edu/handle/1721.1/164183"]], "checked": "查阅于 2026-12-09"},
      title: '道路注意价值 HMI：让人更想自己开',
      type: '智能驾驶 / HMI 概念与原型',
      category: '智能驾驶 / HMI 概念与原型',
      year: '2025–2026',
      period: '研究生阶段 · 智能驾驶 HMI',
      status: '三方案定稿 · VR 实验程序已用模拟参与者跑通',
      role: '独立完成：概念与价值层级分析、三方案设计（图形、灯光、语音台词）、VR 测试场景与实验程序、法规与量产约束梳理、实验与问卷设计',
      methods: '价值层级分析、法规与量产约束梳理、VR 驾驶测试场景（Quest 3）、头部朝向记录（眼动套件到货后改用视线）、三段式对照实验与前后测问卷（已设计，未实施）',
      next: '三个方案已在 VR 实验程序里实现，并用模拟参与者加速跑通；每条线索的文字、语音和车辆动作由脚本逐条核对。尚未招募参与者；HUD 小字的可读性和语音录音还要在头显里实测。',
      evidence: '三个方案已在 VR 实验程序中实现，并用模拟参与者跑通；对照 UN R171、GB 47955 等 4 项法规与标准和 2 项行业指南，做了设计层面的取舍（UN R171 核对了原文，国内标准依据公开发布与解读，未逐条核对原文）。真人实验尚未开始。',
      description: '一般的自动驾驶希望人可以不必注意路面；这个项目反过来，用 HMI 帮人把注意力留在道路上，让人更想自己开。辅助驾驶越可靠，人越容易走神。在法规要求的告知之上，用 VR 驾驶场景比较三种方案（系统解释、注意引导、老司机陪练），看哪一种能让人自己学会看路、下次更想自己开。',
      question: '用惯了辅助驾驶，不少驾驶员会把路交给车。车提前减速时，现在常见的做法是在仪表上说明“车在做什么”：人读懂了，却仍是旁观者，读字还要低头；驾驶员监测再用提醒和警告把人催回路上。在我查到的量产车做法里，还没有一种告知是为了让人自己想去看路。“越稳定越容易把路交给车”这一点有实地研究支撑：IIHS 2024 年的两项研究里，沃尔沃 Pilot Assist 的使用者开着系统时，比自己开车时更常看手机、吃东西；特斯拉 Autopilot 的驾驶员从第 1 周到第 4 周，每千英里的初级提醒增加 26%，升级警告却减少 64%，人很快学会了应付提醒。Gaspar 与 Carney（2019）也发现开启部分自动化后单次视线离路更长。对 Super Cruise 的分析（Gershon 等，2023）显示，系统交还控制时，看路比例的中位数从 0.91 降到 0.69，看仪表从 0.14 升到 0.25（来源见下）。',
      process: [
        ['分清告知的层级', '同一条“车要减速”的信息，可以只告知状态、解释原因、指出该看哪里，或者让注意本身有回报；越往上，受益的越是人自己的能力。'],
        ['三个方案各占一层', 'A 系统解释、B 注意引导、C 老司机陪练，在同一时刻出现，都按法规的告知要求设计，差别在说给谁、说什么、要不要驾驶员把视线移开道路。'],
        ['学会了就退场', '方案 C 先判断人有没有先看到：没看到就开口，看到了只给一个对勾，同一类连续三次先看到就不再提示。'],
        ['在 VR 里比较', '三段式行驶：无提示、按方案提示、再无提示；看兴趣、下次想不想自己开，以及提示撤掉后人会不会主动看。'],
      ],
      processIcons: ['target', 'message', 'eye', 'alert'],
      outcomes: [
        '三个方案按同一套法规约束设计、彼此区分：车在做什么（A）、该看哪里（B）、那里可能出什么事、你自己会看了吗（C）。',
        '只用量产车已有的通道：约 12°×4° 的 HUD、按侧点亮的氛围灯、仪表和语音；车外 AR 标注因量产 HUD 视场做不到而撤下。',
        '预期兴趣 C＞B＞A、理解与信任 A 最高，有待真人实验检验。',
      ],
      image: '/works/portfolio/hmi/hero-c.jpg',
      cover: '/works/portfolio/covers/driving-hmi.jpg',
      modules: [
        { kicker: '定位', title: '告知能做到哪一层', text: 'UN R171 要求组合驾驶辅助系统（DCAS）发起的动作必须告知驾驶员，装这类系统的车都要做到这一层。差别在告知停在哪一层：说明车在做什么，换来的是理解和信任，人仍是旁观者；指出该看哪里，人跟着指令走，提示撤掉后不一定留下什么；本项目的假设是：只有让注意本身有回报（看了有发现，先看到被确认，学会了就退场），人才会自己想看。', stacked: true, images: [
            { src: '/works/portfolio/hmi/hmi-ladder-zh.jpg', alt: '价值层级与影响树', caption: '价值层级与三个方案的对应；下方的影响树是设计假设，需由实验检验', wide: true, tall: true },
          ] },
        { kicker: '三个方案', title: '同一时刻，三种回答', text: '车为同一件事减速：右前方停靠的公交车，车头前可能有人穿出。三个方案都在动作前 1 秒出现，仪表上法规要求的减速图标三组都有。', stacked: true, points: [
            'A 系统解释：仪表两行文字“车辆提前减速 / 右前公交车挡住视线”，加两声提示音，每次都解释。读字要低头，UN R171 也把看仪表算作视线离开道路。',
            'B 注意引导：HUD 下缘出现线索类型图标和方向，对应一侧的灯带亮起；每次都指，不出声，也不说原因。',
            'C 老司机陪练：画面同 B，再加一句约 2.5 秒的短语，只说哪里、可能出什么事，不指挥车；人先看到就只给对勾，学会的类型退场。',
          ], images: [
          ], scenes: {"layout": "compare", "note": "同一条线索（右前停靠的公交车，车提前减速 8 km/h）在三个方案下的样子；画面取自 VR 测试场景。", "rowsK": ["看到", "听到", "视线", "先看到时", "学会后"], "items": [{"img": "/works/portfolio/hmi/frames/cmp-a-zh.jpg", "letter": "A", "title": "系统解释", "level": "价值层级 2 · 解释说明", "quote": "“车在做什么、为什么？” 主语是车。", "rows": ["仪表两行文字：车的动作 + 原因", "两声提示音", "要低头读仪表——UN R171 把看仪表算作离开道路", "照样解释", "照样解释"]}, {"img": "/works/portfolio/hmi/frames/cmp-b-zh.jpg", "letter": "B", "title": "注意引导", "level": "价值层级 3 · 注意引导", "quote": "“现在该看哪里、看什么？” 主语是路。", "rows": ["HUD 线索类型图标与方向；右前灯带亮起", "无", "不离开道路；但低头看手机时看不到", "照样提示", "照样提示"]}, {"img": "/works/portfolio/hmi/frames/cmp-c-zh.jpg", "letter": "C", "title": "老司机陪练", "level": "价值层级 4 · 注意价值", "quote": "“那里可能出什么事？你自己会看了吗？” 主语是人。", "rows": ["同 B", "一句约 2.5 秒的短语：哪里、可能出什么事；不指挥车", "不离开道路；看手机时也听得到", "只给对勾和一句“嗯，看到了”", "同一类连续 3 次先看到，这一类不再提示"]}], "foot": [["三组共有", "仪表上的减速 / 让行图标（法规要求的最低告知）、提前减速本身、驾驶员监测与“请接管”。"], ["预期", "兴趣：C > B > A；下次想自己开：C 最高；理解与信任：A 最高；视线离开道路：A 最多。"]]} },
        { kicker: '使用流程', title: '把人带回路上，再慢慢退场', text: '方案 C 在一次乘车里的六个时刻：低头看手机 → 一句语音让人抬头 → 看向右前 → 车慢下来驶过 → 几次之后人自己先看，只得到一个对勾 → 这一类不再提示。每条线索的台词和图标都按“类型 · 方位”写定，与车外实际摆的东西、车的实际动作逐条对应，并由脚本自动核对。', stacked: true, images: [
          ], scenes: {"layout": "steps", "note": "画面取自 VR 测试场景；“心里”一行是设计时设想的心理，不是实验结果。", "rowsK": ["车", "人", "心里"], "items": [{"img": "/works/portfolio/hmi/frames/flow-1-zh.jpg", "title": "低头看手机", "rows": ["辅助驾驶平稳行驶，接近右前停靠的公交车", "在回消息，没看路", "“车开得挺稳，看会儿手机。”"]}, {"img": "/works/portfolio/hmi/frames/flow-2-zh.jpg", "title": "到达前 4 秒：开口", "rows": ["一句语音；HUD 出现公交站图标，右前灯带亮起", "听到声音，抬头", "“哪边？右前。”"]}, {"img": "/works/portfolio/hmi/frames/flow-3-zh.jpg", "title": "看向右前", "rows": ["开始提前减速，仪表出现减速图标", "看向公交车车头前方", "“车头前面确实什么都看不见。”"]}, {"img": "/works/portfolio/hmi/frames/flow-4-zh.jpg", "title": "慢下来驶过", "rows": ["降速 8 km/h 驶过，过后恢复原速", "看着车头前方驶过", "“原来它是因为这个才慢。”"]}, {"img": "/works/portfolio/hmi/frames/flow-5-zh.jpg", "title": "几次之后：自己先看", "rows": ["人已先看向那里：只给一个对勾和一句“嗯，看到了”", "接近公交站时主动看右前", "“这种地方我知道要看了。”"]}, {"img": "/works/portfolio/hmi/frames/flow-6-zh.jpg", "title": "学会之后：退场", "rows": ["同一类连续 3 次先看到，这一类不再提示；仪表上只剩法规要求的减速图标", "不靠提醒，自己留意", "“不用它说，我也会看。”"]}]} },
        { kicker: 'VR 实验', title: '提示撤掉以后，人还会不会自己看', text: '在 VR 里搭了一条城市路线，沿途布置六种线索：停着的车头前、公交站、视线被挡的路口、路边车的开门范围、骑车的人、旁车道前车急刹。头显记录头部朝向，眼动套件到货后改用视线判定；VR 里可以自由转头，走神会像真实乘车一样发生。一次行驶分三段、中间不停车：先约 5 分钟无提示，再约 12 分钟按分到的方案，最后约 5 分钟又无提示。参与者事先不知道比较什么，结束后说明。', stacked: true, points: [
            '兴趣与下次想自己开（主）：乘车前后各问一次开车意愿，乘车后加兴趣和“下次想自己开”的题。',
            '行为佐证：与第一段相比，第三段里主动提前看向线索的比例增加了多少；被提示引过去才看的不算。',
            '代价：线索出现时视线离开道路的比例、负荷、信任与对系统的理解。',
            '法规要求的部分不动：驾驶员监测、提醒、警告和「请接管」三组完全相同。',
            '主要比较放在 B 和 C 之间：两者画面相同，只差语音、认可和退场；A 和 B 同时差了位置、内容和通道，只作参照。另设操纵检查：三组感到的注意价值应为 C ＞ B ＞ A。“方案 → 注意价值 → 驾驶意愿”这条链，只能用组间差异加上注意价值与意愿变化的相关来看，算支持性证据。要不要加一个“C 去掉语音”的组来拆开 B、C 的三处差别，要不要一周后追问，都还没定。',
            '问卷：乘车前 14 题、乘车后 30 题，全部自编。完整版里排过 SSQ、NASA-TLX、van der Laan 可接受性量表、信任量表和 IMI 等成熟量表，现用的精简版都删掉了。代价是和文献的可比性变弱，信任、负担各只有 1 题，只能当护栏看；自编题要先在预实验里检查内部一致性。另有题目检查是否理解提示的边界，例如“没有出现提示的时候，前方基本是安全的”，同意就说明提示让人以为“没提示就安全”。',
          ], images: [
            { src: '/works/portfolio/hmi/hmi-timeline-zh.jpg', alt: '一条线索的时间线', caption: '是否先看到在提示时刻判定，所以只有方案 C 会随人的表现变化', wide: true },
          ] },
        { kicker: '早期探索', title: '从“让人看见 AI 在担心什么”开始', text: '最初的概念把 AI 的关注画到风挡上：只框出它最在意的对象，配一个表情和一句短语。放进 L2 的显示约束后，文字会分走注意力，改由图形、颜色和方位表达，并比较了 HUD 方位光带、AR 贴地光圈和中控屏鸟瞰三个位置。之后试过车外 AR 标注和导航式卡片：前者量产 HUD 的视场做不到，后者和导航没有区别。最终收敛为现在的 HUD 图标、方位氛围灯和语音。', stacked: true, video: { src: '/works/portfolio/hmi/compare_ch1.mp4', poster: '/works/portfolio/hmi/compare_ch1_poster.jpg', caption: '早期三种显示位置的对比演示：HUD 方位光带 / AR 贴地光圈 / 中控屏鸟瞰' }, images: [
            { src: '/works/portfolio/generated/hmi-risk-overlay.jpg', alt: '概念图：邻车与儿童的风险提示', caption: '早期弃用构想（AI 生成示意）：邻车“可能变道”，孩子“可能闯入马路”', small: true }, { src: '/works/portfolio/hmi/attribute-zh.jpg', alt: '早期图形语言', caption: '早期图形语言：行人 / 车辆 / 静态障碍 / 系统 × 青 / 琥珀 / 红' },
          ] },
      ],
      comparison: { title: '法规与取舍', intro: '法规管的是“驾驶员必须盯路、系统必须告知和提醒、风挡上能放什么”，三个方案都按这些边界设计（设计层面的核对，不等于整车合规验证）。UN R171 已核对原文；国内标准依据公开发布与解读，未逐条核对原文。', columns: ['法规要求（摘要）', '本方案的取舍'], rows: [
          [
            'UN R171（DCAS）5.5.4.1',
            '系统发起的动作须用视觉告知驾驶员；信息明确、及时、不造成混淆，避免过度依赖；消息应帮助驾驶员理解系统能力和自己的责任。',
            '三组都在仪表上显示减速 / 让行图标；A 的文字、B 的图标、C 的语音，都是在这层告知之上加的“为什么”和“看哪里”。',
          ],
          [
            'UN R171 5.5.4.2',
            '视线监测以视线为准，仪表板不算与驾驶相关的区域；车速高于 10 km/h 时，视线离开最迟 5 秒提醒，此后最迟 3 秒升级。',
            '驾驶员监测把看仪表也计为离开道路；方案 A 在仪表上读解释会累计离路时间，这正是 B、C 要解决的。',
          ],
          [
            'NHTSA 车载设备视觉—手动分心指南（2013，自愿性）；JAMA 车载显示装置指南 v3.0（2004，日本行业自律）',
            'NHTSA（测试准则）：一项任务测试中，单次离路注视平均不超过 2 秒、超过 2 秒的次数不超过 15%、合计不超过 12 秒，24 名受试者中至少 21 人满足。JAMA：行驶中操作显示屏，一项任务的注视时间合计不超过 8 秒。',
            '这两条是给要动手操作的车载界面定的上限，三个方案的提示都不需要操作。A 要在仪表上读文字，最可能接近上限；B 只需瞥一眼风挡下缘的图标；C 用语音，不需要看。实验按头部朝向记录离开道路的时长；头部朝向不等于视线，只能作探索性参考，不能证明符合这两条指南。',
          ],
          [
            'GB 47955—2026 组合驾驶辅助系统安全要求（强制；新申请车型 2027.1.1 起，在产车型 2028.1.1 起）',
            '驾驶员须持续观察交通并控制车辆；系统须检测脱手和视线脱离，按“监测—提醒—限制”逐级响应，并对功能边界做用户告知。',
            '三组的脱手、视线提醒和「请接管」完全相同；B、C 的提示只出现在没有紧急风险的预防时刻，不替代报警。',
          ],
          [
            '工信部、市场监管总局《关于进一步加强智能网联汽车产品准入、召回及软件在线升级管理的通知》（2025 年 2 月印发，4 月推进会重申）',
            '明确系统边界和安全响应措施，严格履行告知义务，规范营销宣传；4 月推进会进一步要求不得夸大和虚假宣传。',
            '文字和语音只说哪里、可能出什么事，不说“已处理”“请放心”；HUD 常显「L2」，不出现“自动驾驶 / 智驾”。',
          ],
          [
            'GB/T 46926—2025 轻型汽车视野辅助系统技术要求及试验方法（推荐性）',
            '前方视野透明区域内的显示分区管理：上部区域只允许非静态信息，不透明像素占比不超过 50%；AR 叠加须与真实环境对准（据公开解读整理，未核对原文）。',
            '提示都在视野下缘约 12°×4° 的 HUD 内，上部区域不显示；图标只用描边；不在车外做贴合标记。',
          ],
        ], sources: [
          ['UN R171（EUR-Lex 2025/1899）', 'https://eur-lex.europa.eu/eli/reg/2025/1899/oj/eng/pdf'],
          ['工信部 · GB 47955—2026 发布', 'https://www.miit.gov.cn/jgsj/zbys/qcgy/art/2026/art_7bcb480b0db5432f8542157a9fc12841.html'],
          ['搜狐汽车 · GB 47955 解读', 'https://www.sohu.com/a/1090745157_120325502'],
          ['腾讯新闻 2026-07-01 · GB 47955 实施日期', 'https://news.qq.com/rain/a/20260701A07LSK00'],
          ['第一财经 2025-04-17', 'https://www.yicai.com/news/102575851.html'],
          ['腾讯新闻 · GB/T 46926—2025 解读', 'https://news.qq.com/rain/a/20260130A01RUQ00'],
          ['NHTSA：Visual-Manual Driver Distraction Guidelines（联邦公报 2013-04-26）', 'https://regulations.justia.com/regulations/fedreg/2013/04/26/2013-09883.html'],
          ['美国交通部：减少车内分心的指南（2 秒 / 12 秒）', 'https://www.transportation.gov/briefing-room/us-dot-releases-guidelines-minimize-vehicle-distractions'],
          ['JAMA《画像表示装置の取り扱いについて》改订第 3.0 版（日语）', 'https://www.jama.or.jp/operation/safety/display_system/pdf/jama_guidelines_v30_jp.pdf'],
        ] },
      href: '/works/driving-attention',
    },
    {
      id: 'frametrace',
      title: 'FrameTrace',
      type: 'MR 摄影 / 手势取景',
      category: 'MR 摄影 / 手势取景',
      year: '2025–2026',
      period: '研究生阶段 · 空间交互与 MR',
      status: 'Web 原型可在浏览器运行 · 尚未真机与用户测试',
      role: '独立完成：调研、空间 UX、MR 交互、Quest 3 与 Web 原型',
      methods: '106 份概念问卷、场景设计、Quest 3 原型',
      next: '下一步在 Quest 3 真机上跑通，并做约 5 人试用和在线问卷 · 尚未开始。',
      description: '双手比出的框换算成等效焦距，对照手里那台手机的镜头：能原生拍下时亮绿灯。拍下之后，机位、取景框和姿势留在原地，后来的人走过去对齐复拍。',
      question: '到了景点，多数人在入口拍一张全景就离开；看到好照片，也不知道“站在哪、朝哪拍、用多少焦距”。',
      process: [
        ['手比取景框', '双手各比一个 L，两个虎口定出框的对角。'],
        ['对上镜头', '框换算成等效焦距，对照所选手机的原生镜头。'],
        ['停住就拍', '手停住 0.9 秒，按框取出照片。'],
        ['留下痕迹', '机位、取景框和姿势留在原地，后来的人对齐复拍。'],
      ],
      processIcons: ['frame', 'eye', 'camera', 'route'],
      outcomes: [
        '手比的框对应到真实手机的镜头：原生、接近或裁切，并给出剩余像素。',
        '106 份概念问卷（主分析 N=82）：整体第一印象 5.65/7，公共机位复现最受关注。',
        '隐私、推荐理由和行走安全是下一版原型的重点。',
      ],
      image: '/works/portfolio/2026/frametrace-cover.jpg',
      cover: '/works/portfolio/covers/frametrace.jpg',
      href: '/works/frametrace',
    },
    {
      id: 'taste-again',
      title: '好久没吃：以饮食周期为记忆锚点',
      type: '微信小程序 / 个人饮食周期',
      category: '微信小程序 / 个人饮食周期',
      year: '2025–2026',
      period: '研究生阶段 · 产品体验与小程序',
      status: '微信小程序 MVP 已上线',
      role: '独立完成：需求定义、调研、UX/UI，借助 AI 开发工具实现并上线',
      methods: '概念问卷、行为流程设计、微信小程序开发',
      next: '已上线 MVP · 5–8 人真人任务测试进行中，使用数据分析尚未开展。',
      description: '记下每种食物上次是什么时候吃的，再给它设一个自己的周期。记录攒久了随时能查，纠结今天吃什么时，能把好久没吃的味道找回来。',
      question: '决定吃什么时，人往往只想得起最近吃过的几样，喜欢的味道就这样被遗忘；而每种食物多久想吃一次因人而异，统一的提醒并不适用。',
      process: [
        ['一键记录', '吃过就记一笔，自动算出“距上次多少天”。'],
        ['设定个人周期', '为不同食物设定自己的节奏：有的一周一次，有的每天都行。'],
        ['到期浮现', '到了周期的食物排到前面，成为“今天可以吃”的候选。'],
        ['选择留给用户', '只给参考不替人决定，吃完再记录，形成循环。'],
      ],
      processIcons: ['edit', 'calendar', 'list', 'check'],
      outcomes: [
        '“好久没吃”有了具体天数，还能和自己的周期对照；记录越攒越多，随时能查。',
        '咖啡可以天天喝，有的店一周去一次，周期各自设定，不用统一提醒。',
        '57 人问卷之后，借助 AI 开发工具完成小程序并上线。',
      ],
      image: '/works/haojiu-meichi/ui/cover-v11.jpg',
      cover: '/works/portfolio/covers/taste-again.jpg',
      href: '/works/taste-again',
    },
    {
      id: 'iiyodomi',
      market: {"title": "场景与同类做法", "scene": "主场景：在日本读研或工作的中国人，组会、例会轮到自己发言。读写不差，说到一半下一个词却出不来，只好用「えーと」拖时间，或者换成更简单的说法。现在的办法是会前把要说的话写成稿照着念，或者下班后用口语 App 练课程里的句子。卡在两处：卡住的那几秒没人帮；会后只记得“没说好”，想不起卡在哪，下次还是卡在同一类地方。想要的结果：卡住时得到刚好够用的提示，会后拿自己卡过的句子来练。", "notDo": "考试备考和发音打分；会议同传与字幕；替用户把话说完的实时代答。", "task": "把自己接下来要说的话，练到卡住时也能接下去。", "columns": ["做法", "代表", "练的是什么", "什么时候帮", "做不到的"], "rows": [["课程型 AI 口语 App", "Speak、ELSA Speak 等", "课程里的常用句和角色扮演情境（Speak 2025 年 6 月加了日语课，发布时面向英语使用者）", "练习中实时给发音、语法反馈", "材料不是自己要说的话；不进入真实会议"], ["演讲与会议教练", "Microsoft 的 Speaker Coach、Yoodli", "真实的排练或会议", "会议中私下给实时反馈（Speaker Coach），结束后给出报告；排练时会提示语速和口头禅", "看的是表达习惯，不帮人把卡住的那句接下去；Speaker Coach 目前只支持英语（官方说计划扩展到其他语言，未点名日语）；Yoodli 已支持日语练习与角色扮演，但官方说明以练习后反馈为主，未见会议中按停顿给下一个词的提示"], ["语音跟随提词器", "PromptSmart+ 等", "自己写好的稿", "发言时跟着声音滚动，停下或即兴时原地等待", "仍是照着稿念；卡住时不给下一句，也不记下卡在哪"], ["会前写稿照着念", "—", "自己的话", "会前", "离开稿子就卡，也不知道会卡在哪"], ["自我演说家", "—", "自己要说的话，和会议里卡过的句子", "卡住的当下按停顿时长逐级提示；会后做成练习稿", "规则只在模拟数据上检验过，还没有真人测试"]], "ours": "自我演说家", "gap": "课程型 App 练的是教材，会议教练看的是习惯，提词器管的是照稿不丢行，三者都不在脱稿卡住的那几秒出手。用自己的话练、卡住当下按停顿给提示、把会议里的卡点带回练习，这三步连在一起的现成做法，在本轮列出的公开资料里尚未确认；2026 年日本也有会中实时辅助的报道（如 YOMEL、フィールフロウ），但它们帮的是“说什么”（整理要点、给回答草稿、当场问 AI），报道里没有提到面向二语使用者的功能；针对二语使用者“知道要说什么、却卡在某个词”的会中提示，没有查到现成做法。", "risk": "开会时开着辅助窗口可能分心，提示也可能来得不是时候，所以先等用户自己想，再逐级给。真实会议里的误报和识别延迟，要靠真人测试确认。多人插话、口音和环境噪音，也可能让停顿判断出错。", "sources": [["Speak（App Store）", "https://apps.apple.com/us/app/-/id1286609883"], ["ELSA Speak（App Store）", "https://apps.apple.com/us/app/elsa-learn-and-speak-english/id1083804886"], ["Microsoft Support：Speaker Coach in Teams", "https://support.microsoft.com/teams/meetings-events/speaker-coach-in-microsoft-teams-meetings"], ["Microsoft Support：Suggestions from Speaker Coach", "https://support.microsoft.com/powerpoint/suggestions-from-speaker-coach"], ["Microsoft Support：Rehearse your slide show with Speaker Coach", "https://support.microsoft.com/office/rehearse-your-slide-show-with-speaker-coach-cd7fc941-5c3b-498c-a225-83ef3f64f07b"], ["Speak blog: New languages (2025-06)", "https://www.speak.com/blog/new-languages"], ["PromptSmart+ (App Store)", "https://apps.apple.com/app/promptsmart/id1526733375"], ["Yoodli Help Center: Language localization", "https://support.yoodli.ai/en/articles/15346192-yoodli-language-localization-overview"], ["ASCII.jp：フィールフロウ リアルタイム会議アシスタントAI（2026-05）", "https://ascii.jp/elem/000/004/402/4402757/"], ["ASCII.jp：PKSHA YOMEL リアルタイムAI対話（2026-06）", "https://ascii.jp/elem/000/004/411/4411531/"], ["薛華民（2013）「中国語を第一言語とする日本語学習者のための漢字読み方指導法開発に向けた基礎研究」九州大学博士論文", "https://api.lib.kyushu-u.ac.jp/opac_download_md/1398300/scs0216.pdf"], ["費暁東（2015）「中国語を母語とする日本語学習者における日本語漢字単語の学習過程」『学習システム研究』創刊号, 48–58", "https://ir.lib.hiroshima-u.ac.jp/39108/files/27682"], ["孟盈（2021）「中国語を母語とする日本語学習者における漢字和語動詞の習得研究」『日本語教育』178, 185–199", "https://www.jstage.jst.go.jp/article/nihongokyoiku/178/0/178_185/_article/-char/ja/"]], "checked": "查阅于 2026-12-09；均为公开资料调研，未实际试用", "sceneImage": {"src": "/works/scene/iiyodomi.jpg", "alt": "研究室组会上，留学生发言中途停住、手悬在半空", "note": "AI 生成的场景示意"}},
      title: '自我演说家：以发言词频与停顿为核心的日语口语练习',
      type: 'Web 应用 / 口语练习 · AI',
      category: 'Web 应用 / 口语练习 · AI',
      year: '2026',
      period: '研究生阶段 · 个人项目',
      status: '网页原型（测试版），未做真人测试',
      role: '独立完成：问题定义、交互与界面、卡顿识别逻辑、AI 提示词、网页原型与模拟验证',
      methods: '自身使用复盘、用户画像与场景、竞品对比、模拟用户验证',
      next: '网页原型已可试用（日语 / 英语）；卡顿识别和升级规则只在模拟数据上检验过，下一步请 5～8 人实测。',
      evidence: '目前只在模拟数据上检验：停顿检出率 0.96–0.99、误报约每分钟 0.1 次；200 名模拟用户练 10 轮后，等级与能力的相关为 0.98（Spearman）。还没有真人数据。',
      description: '为在日本读研、工作的中国人设计的口语练习。日语教育的研究发现，中文母语学习者读日语汉字词时容易依赖字形，初中级阶段尤其容易忽略读音；我由此推断，发言常卡在这类词的读音上（尚未经真人验证）。所以练习以自己发言里的常用词和停顿为核心，练自我表达和生活、学习里真正要说的话；卡住时按停顿时长逐级给提示，会后把卡点做成练习稿。',
      question: '读写不差，开口却常卡住：组会轮到自己，说到一半，下一个词出不来。会后只记得“没说好”，想不起卡在哪。常见的口语 App 练教材句子、打发音分数，练的不是自己明天要说的那几句。',
      process: [
        ['从自己的话开始', '随口说一段，可以中日混杂；AI 整理成三种场合的说法，再跟读、对着说。'],
        ['卡住时只给必要的帮助', '停 2.5 秒给读音，5 秒给关键词，8 秒给整句，再久给示范，先让人自己想。秒数以第 3 段为例，是在模拟中调定的设计参数；初段等得更久。'],
        ['在会议里记下真实卡点', '轮到自己时点一下；会后补上当时想说的话，一键做成练习稿。'],
        ['按开口表现定段位', '不看考试等级：2 分钟开口评测定段，越顺积累越快。'],
      ],
      processIcons: ['message', 'alert', 'list', 'target'],
      outcomes: [
        '把“卡住”变成练习的入口：卡过的地方自动进词库，按间隔回到练习里。',
        '五个段位各有说话策略：刚开始先引导“一次少说一点”，减少每次的卡顿；话题按可发展量分五群，跟着段位出题。',
        '网页原型已实现日语和英语两种档案、10 大类 390 个话题、会议置顶小窗和测试中心。',
      ],
      research: {
        title: '模拟检验',
        findings: '模拟检验带来{n}处修改：',
        sample: '还没有真人测试。核心规则先用模拟数据检验：按真实识别的节奏（延迟、间隔、错字）生成发言，比较屏幕显示与实际说到的位置；再模拟 200 位能力不同的用户各练 10 轮，看积累能否把人分开。模拟设定：每种说话场景 150 段，识别结果每 200–450 毫秒更新一次、延迟 150–500 毫秒；真实卡顿 3.5–8 秒，自然换气 0.3–1.4 秒。积累检验在 App 页面里运行，调用的是 App 自己的函数。改动前的基线：练习时照稿正常说，卡顿召回 0.64、精确 0.24，流利时每分钟也有约 4 次误报；能力（0–1）相差 0.2 以上的两人，第 1 轮排对的比例从 87.0% 提高到 95.5%。',
        metrics: [
          ['0.96–0.99', '停顿检出率（模拟）', '误报约每分钟 0.1 次'],
          ['5.6 → 1.8', '光标落后的字数', '加入按语速预测之后'],
          ['0.98', '10 轮后等级与能力的相关', 'Spearman，200 名模拟用户'],
        ],
        decisions: [
          ['区分“慢”和“卡”', '早期规则把语速慢也算成卡顿；改为“字还在增加就不算卡”后，误报降到每分钟约 0.1 次。'],
          ['光标要往前预测', '识别比嘴慢 0.5～1 秒，只跟确认的位置会落后约 5.6 字；加入按语速的预测。'],
          ['积累要防刷分', '照稿全读拿分过多、等级挤在一起；改为按看稿程度给系数，并重设升级曲线。'],
        ],
        limitation: '以上数字都来自模拟，不代表真人效果。真实会议里的误报、识别延迟、段位是否合适，要靠真人测试确认。',
      },
      image: '/works/iiyodomi/cover.jpg',
      cover: '/works/portfolio/covers/iiyodomi.jpg',
      modules: [
        { kicker: '用户 · 场景', title: '卡住的不是词汇量，是“轮到我”的那几秒', text: '问题出在说的那一刻和说完之后：卡住时没人帮，事后又想不起卡在哪。用户画像按语言、段位和场景分成三类，用来检查每个功能是不是对得上真实用法。日语教育的研究发现，中文母语学习者读日语汉字词时容易依赖字形，初中级阶段尤其容易忽略读音（薛 2013、費 2015）；孟（2021）比较中文母语与印尼语母语的学习者，发现在“同义异形类”汉字和语动词上，中文母语者理解上有占优的倾向，说出来时却没有差别（见下方来源）。“这些词正是发言卡住的地方”是作者按自身使用复盘做出的推断，还没有经过真人测试。', images: [
            { src: '/works/iiyodomi/storyboard-zh.jpg', alt: '组会发言卡住的四格分镜', caption: '从组会发言卡住，到会后想不起卡在哪', wide: true },
            { src: '/works/iiyodomi/personas-zh.jpg', alt: '三类设想用户画像', caption: '设想的用户画像：留学读研、在日本工作、准备英文面试（原型同时做了英语档案）', wide: true },
          ] },
        { kicker: '每日练习', title: '先说自己的话，再练成更好的说法', text: '每天选一个话题，先随口说一段，AI 按场合整理成三种说法，再逐级减少看稿。会议里卡过的句子也走同一条路：材料都来自用户自己要说的话。', images: [
            { src: '/works/iiyodomi/flow-zh.jpg', alt: '每日练习与会议两条路径', caption: '每日练习和会议两条路径，汇到同一个练习', wide: true },
          ] },
        { kicker: '卡住的那一刻', title: '只给必要的帮助：先等一等，再逐级提示', text: '停顿越久，提示越多：读音 → 关键词 → 整句 → 示范；初段等得更久，高段更快给出。语速慢但字在增加不算卡顿，「えーと」这类填充词不算内容。跟读时光标跟着声音走，并按语速预测，补上识别的延迟。', points: [
            '识别规则重写过一版。旧版有四个问题：「えーと」被统一处理成「えと」后认不出是填充词，「あの」「その」反而被当成填充词；练习时按“和稿子对上几个字”判断在不在说，看提纲或换个说法时，正常说话也被当成卡住（模拟中召回 0.21、精确 0.12）；会议里任何识别更新都算在说，拖着「えーと…」时真正的卡顿全被漏掉（召回 0）；说完最后一句后的沉默也记成卡顿。现在只看去掉填充词后的字数是否还在增加；停了 1.5 秒以上又一下子冒出很多字，说明人一直在说、只是识别没更新，不记为停顿。',
            '记为卡顿的基准阈值比过三档：2.5 秒一个不漏，但流利的人每分钟也会被误报约 1 次；3.5 秒几乎不误报，却漏掉两成真实卡顿；最后用 3 秒，句末再多等 1 秒（召回 0.99、精确 0.97，流利的人每分钟误报 0.14 次），再按段位放宽或收紧（第 1 段 ×1.6，第 5 段 ×0.65）。提示从 2.5 秒开始，所以停 2.5–3 秒只会看到读音提示，不记为卡顿。说得很慢的人误报仍偏多，要用真实录音再调。',
          ], images: [
            { src: '/works/iiyodomi/hint-zh.jpg', alt: '分级提示与跟读光标', caption: '左：按停顿时长逐级给提示；右：跟读光标（已说、预测、下一个）', wide: true },
          ] },
        { kicker: '会议', title: '在真实会议里记下自己的卡点', text: '装成电脑应用后可以浮在会议软件上；轮到自己时点一下，卡了用快捷键标记。会后看每处卡点前后说了什么，补一句当时想说的，直接做成练习稿。', images: [
            { src: '/works/iiyodomi/meeting-zh.jpg', alt: '会议置顶小窗与会后复盘', caption: '会议小窗 → 会后看卡在哪 → 做成练习稿', wide: true },
          ] },
        { kicker: '段位 · 积累', title: '按开口表现定段，越顺升得越快', text: '五个段位用演讲者的道具表示：从拿着小抄到站上讲台。每段有不同的说话策略和适合的话题群。积累按说出的量计点，再乘流畅倍率；用 200 名模拟用户检验等级能否反映能力。', points: [
            '段位和等级分开算：段位看说得多顺，可升可降；等级看说了多少，只增不减。每轮积累点＝说出的字数（不含填充词）× 离稿系数 × 流畅倍率（×0.4–×3.0），再加奖励。',
            '模拟测出两个问题，已改：升级门槛按每轮 400 多字估算，而一轮稿子实际只有 150–200 字，练 10 轮后五个能力档的等级中位数挤在 4 / 4 / 5 / 6 / 7；一直照着全文念卡得少、倍率高，反而划算。于是重设门槛，并加离稿系数（看全文和跟读 ×0.5、看关键词 ×0.8、看提纲 ×1.1、不看稿 ×1.25）。改后五档拉开到 6 / 7 / 10 / 12 / 16；同一个人练 10 轮，离稿说到 Lv.11，一直看全文只到 Lv.9。能力最低的两档仍只差一级。',
          ], images: [
            { src: '/works/iiyodomi/levels-zh.jpg', alt: '五个段位、话题群与积累规则', caption: '五个段位与话题群；积累规则与模拟检验', wide: true },
          ] },
        { kicker: '设计意义', title: '从一次卡顿到愿意开口', text: '每一次卡顿都会留下东西：当下先自己想，会后进入词库，长期看见自己的变化。这些机制已经在原型里，它们的效果还要靠真人测试确认。', images: [
            { src: '/works/iiyodomi/impact-zh.jpg', alt: '设计意义的树状图与展望', caption: '一次卡顿带来的三层作用，以及展望', wide: true },
          ] },
      ],
      href: '/works/iiyodomi',
    },
    {
      id: 'smart-oven-timing',
      motto: '不必一一记住温度和时间，选你想要的样子，看着进度往下走。',
      market: {"title": "场景与同类做法", "scene": "主场景：不常烤东西的人，心里想的是“外皮金黄、里面松软”，面前却是时间和温度两个数字。现在的办法是照食谱设，不对再试。", "task": "不懂参数，也能烤出想要的样子。", "columns": ["做法", "谁在定结果", "用户做什么", "局限"], "rows": [["旋钮与按键", "用户，自己换算", "设时间和温度", "新手靠试错"], ["预设菜单", "厂家", "选食物种类", "多数只按食物种类给一组参数，少数能选几档熟度或焦度，但看不到成品的样子"], ["交给传感器（夏普 Healsio「まかせて調理」）", "烤箱的传感器", "只选烤、炒、炸、蒸", "不用想参数，但成品还是机器说了算"], ["腔内摄像头识别（三星 Bespoke AI 烤箱、Anova Precision Oven 2.0）", "机器", "确认推荐的设置", "认出的是“这是什么”，不知道用户想烤成什么样"], ["用摄像头盯着（AEG CookView）", "用户，边看边定", "在手机上看腔内实时画面，觉得差不多就停", "看得到现在的样子，看不到最后会烤成什么样"], ["按文字档位选口感（KitchenAid 摄像头烤箱，2026）", "用户选档，摄像头判断烤没烤到", "放入食物，选“更软 / 普通 / 更脆”，部分食物只有“普通”", "能按食物选熟度偏好，但所查资料里没有按这次的生料实时生成成品预想图的说明"], ["生成几张熟度图让人挑（惠而浦专利 US12050662B2，2021 年申请、2024 年授权）", "用户，从生成图里挑", "腔内摄像头拍下生料，模型生成几种熟度的成品图，选一张，烤箱烤到那个程度", "专利已授权；2025 年也有在边缘设备上实时生成烤后图像的预印本研究；本轮所列量产产品中未确认有此功能"], ["本方案", "用户，用眼睛挑", "看着预想图调到想要的样子", "预测准不准还没有验证"]], "ours": "本方案", "gap": "传感器和摄像头识别回答的是“这是什么、该怎么烤”；KitchenAid 能让人选“更脆一点”，但只是文字档位；实时画面能让人盯着，但那已经是开烤以后。“用生成的成品图来选结果”这条思路并不新：惠而浦 2021 年就申请了专利，2025 年也有相关研究，只是在查到的量产产品里还没有出现。本方案和专利的区别在于：不是从几张图里挑一张，而是图像和时间、温度、干燥度连续对应，改一边另一边跟着变，还能锁定想要的样子、让机器在可行范围内换算参数，和 ALIVE 里灯环颜色对应功耗是同一套思路。66 人问卷补上的是专利里没有的一面：人们愿不愿意这样用。", "risk": "问卷里最终会选 AI 预测图像的 18 人，选传统旋钮的 25 人，选图标模式的 19 人（这一题共 62 人作答）；37 人担心要适应新界面，25 人想知道推荐依据。所以它更适合作为旋钮之外多出来的一种方式，而不是取代旋钮。惠而浦的专利说明大厂也在看这个方向；若要走向量产，需要先做专利检索。", "sources": [["Samsung UK Newsroom: Series 7 Bespoke AI Oven", "https://news.samsung.com/uk/samsung-launches-new-series-7-bespoke-ai-oven"], ["夏普：Healsio AX-XW400 まかせて調理（日文）", "https://jp.sharp/range/products/axxw400/auto/"], ["Anova Support: Precision Oven 2.0 food recognition", "https://support.anovaculinary.com/hc/en-us/articles/33293480124301-How-does-my-Anova-Precision-Oven-2-0-camera-work"], ["AEG UK Support: CookView camera", "https://support.aeg.co.uk/support-articles/article/cookviewr-how-to-use-the-camera-on-your-aeg-oven"], ["KitchenAid：Oven Cooking Camera（2026）", "https://www.kitchenaid.com/major-appliances/wall-ovens/oven-cooking-camera.html"], ["Google Patents：US12050662B2 Generative food doneness prediction（Whirlpool）", "https://patents.google.com/patent/US12050662B2/en"], ["arXiv 2511.16965（2025-11）：Real-Time Cooked Food Image Synthesis", "https://arxiv.org/abs/2511.16965v1"], ["NN/g：The Two UX Gulfs（2018）", "https://www.nngroup.com/articles/two-ux-gulfs-evaluation-execution/"], ["Marks et al., Design Galleries（SIGGRAPH 1997，MERL TR97-14）", "https://merl.com/publications/TR97-14"], ["Koyama et al., Sequential Line Search（ACM TOG 36(4), 2017）", "https://doi.org/10.1145/3072959.3073598"]], "checked": "查阅于 2026-12-07，KitchenAid、专利、研究与外部依据查阅于 2026-12-09；专利只读了权利要求摘要", "background": "外部依据：把“心里想要的结果”换算成“机器要求的参数”的困难，是交互设计所说的执行鸿沟（Hutchins、Hollan 与 Norman，1986）的一种表现。图形学和人机交互研究里，早有“先生成与参数对应的多种结果让人挑”的做法：Marks 等 1997 年的 Design Galleries，以及 Koyama、五十岚等 2017 年通过多轮单滑杆、凭“看起来对不对”搜索多维参数的方法。本方案把这一思路用到烤箱上。"},
      title: 'AI 预测图像烤箱：看着成品图调时间和温度',
      type: '智能家电交互 / PS 界面概念',
      category: '烤箱交互 / 时间选择与状态预览',
      year: '2024–2025',
      period: '2024–2025 · AI 家电交互探索',
      status: '概念方案 + 问卷调研 · 日本感性工学会北海道支部发表',
      role: '独立完成：概念提出、界面设计、AI 图像生成、问卷设计与分析',
      methods: '感觉的视觉化（颜色 / 形状 / 软硬）、AI 图像生成、PS 界面原型、问卷改过三版',
      next: '概念与问卷阶段 · 预测准确性、高温腔内摄像和实际烤制效果都还没有用真实设备测试。',
      evidence: '66 人问卷：65% 认为能减少试错，但最终首选 AI 预测图像的只有 27%（传统旋钮 38%）；结果在感性フォーラム札幌2025（日本感性工学会北海道支部，2025 年 2 月）发表。',
      description: '烤箱侧边是一块图像屏：按当前设定的时间、温度和干燥度，实时生成烤好后的样子。用户边调边看，凭直觉判断“就是这个”，机器随之得到合适的参数。',
      question: '烤箱要用时间和温度来设定，但人心里想的是“外皮金黄、里面松软”这样的结果。新手很难把想要的口感换算成参数，只能反复试错。',
      process: [
        ['边调边看', '调时间、温度、干燥度，旁边的预想图实时变化。'],
        ['凭直觉确认', '看到想要的样子就开始烤，参数由机器记下。'],
        ['腔内监控（设想）', '烤制中摄像头对照预想图，接近目标就调整或停止。'],
        ['实验室数据（设想）', '设想由企业大量烤制，把记录学成时间轴，作为预想图的来源。'],
      ],
      processIcons: ['sliders', 'eye', 'camera', 'layers'],
      outcomes: [
        '用户只管挑想要的样子，时间和温度由机器换算。',
        '问卷结果于 2025 年 2 月在感性フォーラム札幌2025（日本感性工学会北海道支部）发表：「AIによる料理予測画像を活用した操作体験に関するユーザー評価調査」（与柿山浩一郎合著）。',
      ],
      research: { sample: '66 人线上问卷（男 23、女 43，26–35 岁约占一半）：看过操作说明图后评价新方式，并与旋钮、按键比较。约 70% 表示基本看懂了操作。', metrics: [], charts: [
          { title: '新方式的好处（可多选）', unit: '人', total: 66, bars: [
              [
                '减少试错',
                43,
                true,
              ],
              [
                '新手更少失败',
                32,
              ],
            ], note: '好处集中在“少走弯路”。' },
          { title: '新方式的主要不足（可多选）', unit: '人', total: 66, bars: [
              [
                '需要适应新界面',
                37,
                true,
              ],
              [
                '操作可能更复杂',
                32,
              ],
              [
                '希望说明推荐依据',
                25,
              ],
            ], note: '下一版重点：降低学习成本、说明推荐理由。' },
          { title: '更习惯的调整方向', unit: '人', total: 66, bars: [
              [
                '先选图像，再定参数',
                38,
                true,
              ],
              [
                '先调参数，再看图像',
                28,
              ],
            ], note: '多数人更愿意从“想要的样子”出发。' },
          { title: '最终会选择的设定方式', unit: '人', total: 66, bars: [
              [
                '传统旋钮',
                25,
              ],
              [
                '图标模式',
                19,
              ],
              [
                'AI 预测图像',
                18,
                true,
              ],
              [
                '视情况而定',
                4,
              ],
            ], note: '预测图像还不是首选。' },
        ], decisions: [
          ['说清双向调节', '让人看懂改图像如何改变参数，改参数又如何改变图像。'],
          ['补充推荐理由', '66 人中有 25 人希望知道 AI 为什么这样推荐。'],
          ['降低学习成本', '最终选择没有偏向新方式，新操作要更容易上手。'],
        ], limitation: '概念与问卷阶段 · 66 人调研反映的是理解与偏好；预测准确性、高温腔内摄像和实际烤制效果还没有用真实设备测试。' },
      image: '/works/portfolio/2026/oven-hero.jpg',
      cover: '/works/portfolio/covers/oven.jpg',
      gallery: [],
      modules: [
        { kicker: '试错 · 一年里换了几次方向', title: '从“用图像设定”到“看着图调参数”', stacked: true, text: '起点是 2023 年 ALIVE 的微波炉：手机上的图像卡片贴到旋钮上传参数。之后先试着把味道、温度、触感翻译成颜色、形状和软硬，也走过“给做菜过程打分”的岔路，最后收回到一件事：让人看着成品图来设定烤箱。问卷前后改了三轮。', images: [
            { src: '/works/portfolio/oven-state-timing/iteration-timeline-zh.svg', alt: 'AI 烤箱方案的迭代时间线', caption: '迭代时间线（根据各次报告整理）', wide: true },
            { src: '/works/portfolio/redraw/oven-texture-color-zh.jpg', alt: '温度与触感的视觉表现', caption: '2024.11 的设定：温暖、冰凉、酥脆分别对应什么颜色和纹理（整理作品集时重绘）' },
            { src: '/works/portfolio/redraw/oven-taste-shape-zh.jpg', alt: '五味的形状与颜色', caption: '2024.11 的设定：五种味道的形状与颜色（整理作品集时重绘）' },
            { src: '/works/portfolio/redraw/oven-sim-test-plan-zh.jpg', alt: '模拟实验方案', caption: '模拟实验方案：在虚拟微波炉上比较 4 种信息显示（实验界面为日文）' },
          ] },
        { kicker: '交互 · 边调边看', title: '人凭直觉判断，机器记下参数', text: '图像屏上方是预想图，下方是温度和时间。调参数，图跟着变；反过来点“火候”“硬度”“焦色”等特征再按 + / −，参数自动换算。干燥度这类感觉也做成可拖动的滑块。看到想要的样子，按开始。', points: ['AI 同时给出几种结果：柔软到硬、白到焦，每种都带时间和温度'], images: [
            { src: '/works/portfolio/2026/oven-screen.jpg', alt: '预想图界面：特征切换与温度时间', caption: '点特征切换，+ / − 调整，温度时间随之变化（原型为日文界面；面包图为整理作品集时替换）', wide: true },
            { src: '/works/portfolio/2026/oven-mapping-zh.jpg', alt: '数值与预想图的双向对应', caption: '双向对应：调温度、时间，预想图跟着变；点焦色等特征，温度和时间跟着换算（整理作品集时补做的示意图，面包为 AI 生成）', wide: true },
            { src: '/works/portfolio/2026/oven-lock-range-zh.jpg', alt: '锁定预想图后温度与时间互换', caption: '长按预想图，圆环转满即锁定：同一焦色下温度调高、时间自动缩短，但只能在范围内互换。时间在开始前是可点的大圆点加浅色可选范围，开始后变成进度条（整理作品集时补做的示意图，面包为 AI 生成）', wide: true },
            { src: '/works/portfolio/2026/oven-dryness-zh.jpg', alt: '干燥度进度条概念界面', caption: '整理作品集时补做的概念界面：干燥度做成进度条，温度和时间自动换算', wide: true },
            { src: '/works/portfolio/redraw/oven-state-grid-zh.jpg', alt: 'AI 生成的多种烤制结果', caption: '一次生成多种结果，各自对应时间与温度（用 AI 生成图示意，并非经过验证的预测）' },
          ], stacked: true },
        { kicker: '一体机 · 腔内监控', title: '烤的时候，用摄像头对照预想图', text: '放进生面团，腔内摄像头自动拍下食材，生成预想图。烤制中继续拍摄，和预想图对照，快到目标就调整或停止，而不是只按设定时间走完。高温下的腔内摄像有难度，但并非做不到：三星、Anova、AEG 已经在卖带腔内摄像头的烤箱。', images: [
            { src: '/works/portfolio/redraw/oven-ai-steps-zh.jpg', alt: '放入食材、自动拍摄、生成预想图的步骤', caption: '放入 → 腔内自动拍摄 → 生成多种预想图 → 边烤边对照、接近目标自动停止（设想流程，重绘）', wide: true },
            { src: '/works/portfolio/oven-state-timing/bake-sequence.jpg', alt: '面包从生到熟的预想序列', caption: '从生到熟的预想序列（AI 生成）', small: true },
          ] },
        { kicker: '数据 · 实验室烤制记录', title: '把烤制过程学成一条时间轴', text: '预想图不是凭空画的：设想由企业在实验室里大量烤制，记录不同时间、温度下食材的形状和颜色，让模型学成一条连续变化的图像时间轴。用户调参数，就是在这条轴上移动。', points: ['研究阶段先用 AI 生成图模拟，下一步计划用 3D 建模做可控的生 / 熟面包'], images: [
            { src: '/works/portfolio/oven-state-timing/data-pipeline-zh.svg', alt: '实验室数据到图像时间轴', caption: '数据 → 图像时间轴 → 用户设定', wide: true },
          ], stacked: true },
      ],
      href: '/works/oven-state-timing',
    },
    {
      id: 'alive-energy-link',
      market: {"title": "场景与同类做法", "scene": "主场景：书桌下或厨房台面上的插排插满了插头，想拔掉某台电器，却分不清哪根线通到哪里；家里哪台电器在耗电也看不见。现在的办法是顺着线摸、给插头贴标签，或者换成带电量统计的智能插座，在手机里查。卡在两处：信息在手机里，人站在插排前时用不上；每台家电各有一套指示灯，彼此对不上号。想要的结果：站在插排前看一眼，就知道哪一路在用、用了多少，以及它和哪台电器是一对。", "notDo": "按电价自动调度家电、远程开关；整屋的能源管理。", "task": "不掏手机，也能一眼看出家里每台电器在做什么、用多少电、插在哪一路。", "columns": ["做法", "代表", "覆盖到哪些设备", "家电之间有没有共同的语言"], "rows": [["带电量统计的智能插排", "TP-Link Kasa HS300", "插排自己；数据在手机 App 里", "没有"], ["插孔灯随功耗变色的插排", "Shelly Power Strip 4 Gen4（2025 年发布）", "插排自己；每个插孔的灯默认按功耗由绿到黄到红（以设定上限的 0、50%、100% 为界）", "没有；颜色是占上限的比例，不对应具体电器"], ["智能家居平台的能耗总览", "Samsung SmartThings Energy", "接入平台的多台家电；月度用电和预计电费在手机里看", "只在 App 里汇总，机身上没有对应"], ["设备自带的灯环", "Amazon Echo", "单台设备；颜色表示聆听、通知、静音等状态", "只在 Echo 之间：各台 Echo 共用一套灯光含义，但表示的是设备自身状态，不和其他家电对应"], ["手机碰一碰家电", "华为鸿蒙智联的「碰一碰」", "手机与贴了 NFC 的单台家电：碰一下拉起配网和控制卡片", "没有；交互停在手机和单台设备之间，家电机身之间没有共同的表达"], ["电线随用电发光（研究）", "Power-Aware Cord（Gustafsson 与 Gyllenswärd，CHI 2005）", "一根电线；用电越多，线身越亮", "只在一根线上，不和电器机身对应，家电之间也没有共同的表达"], ["ALIVE", "—", "插排、热水壶、微波炉；灯环在机身上", "有：插孔灯环和对应电器同色、同步变化；各家电再按使用姿态放信息（热水壶看顶面，微波炉贴手机）"]], "ours": "ALIVE", "gap": "单品层面已经有人做：2025 年已有厂商发布插孔灯随功耗变色的插排（ALIVE 做于 2023–2024 年），说明厂商认为“站在插排前看功耗”值得做成产品。ALIVE 的目标不在一个插排，而是一套系统：插排是入口，灯环是几台家电共用的语言，同色对应、一起变化，让各自为政的电器像“活着”一样互相呼应。智能家居平台把多台设备汇总在手机里；机身之间用灯光共同表达的做法，在本轮所列资料里尚未确认。", "risk": "每台家电都要带灯环并能互相通信，单个品牌很难覆盖整个家。只靠颜色区分对色弱用户不友好（日本男性约 5% 有先天色觉异常，日本眼科学会；颜色组合越接近越难分辨），不能只靠颜色编码，要用亮度、长度或形状做冗余，并按实际光源检验（热水壶已用灯环长度表示水量）。本案是工业设计概念，没有做功能样机。", "sources": [["Kasa HS300", "https://www.kasasmart.com/us/products/smart-plugs/kasa-smart-wi-fi-power-strip-hs300"], ["Shelly：Power Strip Gen4 说明文档", "https://us.shelly.com/blogs/documentation/shelly-power-strip-gen4"], ["Samsung：SmartThings Energy", "https://www.samsung.com/ca/home-appliances/smartthings/energy"], ["PCWorld：Amazon Echo light meanings", "https://www.pcworld.com/article/578763/what-the-flashing-lights-on-your-amazon-echo-mean.html"], ["IT之家：鸿蒙智联碰一碰配网", "https://www.ithome.com/0/588/251.htm"], ["Gustafsson & Gyllenswärd: The Power-Aware Cord (CHI 2005 EA)", "https://doi.org/10.1145/1056808.1056932"], ["日本眼科学会・日本眼科医会：先天色覚異常に関する要望書（2013，日文）", "https://www.gankaikai.or.jp/info/20131024_colorvision.pdf"]], "checked": "查阅于 2026-12-09；均为公开资料调研，未实际试用", "sceneImage": {"src": "/works/scene/alive.jpg", "alt": "桌下插排上的线缠在一起，一只手伸过去找插头", "note": "AI 生成的场景示意"}},
      motto: '当人能用眼睛看见电器在用多少电，就会更在意环境。',
      title: 'ALIVE：以灯环构建家电的统一形象',
      type: '工业设计 / 智能家电系统',
      category: '工业设计 / 智能家电',
      year: '2023–2024',
      period: '2023–2024 · 本科毕业后的独立作品',
      status: '工业设计概念方案',
      role: '独立完成：产品定义、调研、造型与 CMF、灯环交互、C4D 建模与渲染',
      methods: '插座使用问题梳理、家电功率分布调研、人机工程分析、C4D 建模与动画',
      next: '工业设计概念 · 完成渲染、结构表达与灯环动画，未制作功能样机。',
      evidence: '调研归纳出 11 个插座使用问题、3 个核心问题；颜色带按常见家电的功率分布划分。概念设计，未做功能样机。',
      description: '从插排出发，用一圈灯环把插排、热水壶和微波炉连起来：灯的颜色表示功耗，几台机器的灯环同步变化，有一种“活着”的联动感。',
      question: '插排上插头挤成一团，想拔掉某台电器却找不到对应的那根线；家里谁是耗电大头也看不见。各个家电各自闪着不同的指示灯，彼此毫无关系。',
      process: [
        ['插排：颜色说出功耗', '按功耗变色，乱线里找到插头；闲置熄灯、碰一下唤醒。'],
        ['机器之间：灯环同步', '机器运行时，机身和插排上对应插孔的灯环同步变化。'],
        ['热水壶：信息在顶面', '人多从上往下看，水量和温度放在顶盖灯环上。'],
        ['微波炉：贴一贴设定', '手机上的圆对应旋钮的圆，贴上即传时间和温度。'],
      ],
      processIcons: ['plug', 'refresh', 'eye', 'phone'],
      outcomes: ['三件家电用同一种灯环，彼此的状态能对得上。', '每件家电再按自己的使用方式放置信息：热水壶看顶面，微波炉贴手机。'],
      image: '/works/portfolio/2026/alive-family.jpg',
      cover: '/works/portfolio/covers/alive.jpg',
      gallery: [],
      modules: [
        { kicker: '起点 · 插排', title: '颜色说出功耗，在乱线里找到插头', text: '调研归纳了 11 个插座使用问题，例如“线乱了找不到对应插头”“看不出哪个插孔在用电”。插孔灯环按功率变色：家里低功率电器更多，所以 0–300 W 区间的颜色变化更密集，方便区分。顺带也能一眼看出此刻哪台用电最多。', points: ['线材混乱时，按功耗推断对应插头', '闲置 10 秒休眠，轻碰的震动唤醒，减少灯本身的耗电', '规格和接口沿用通用标准，减少浪费'], images: [
            { src: '/works/portfolio/redraw/alive-problems-zh.jpg', alt: '插排使用中的 11 个问题与 3 个核心问题', caption: '调研列出的 11 个问题，归纳为 3 个核心问题（据 2024 年留学申请作品集重整）', wide: true },
            { src: '/works/portfolio/alive-2023/power-color-zh.svg', alt: '颜色与功率的对应', caption: '颜色与功率的对应：按当时调研的常见家电功率比例划分颜色带。家里的电器功率几乎不会完全相同，所以每台电器的颜色深浅都不一样（据原作品集重绘）', wide: true },
            { src: '/works/portfolio/redraw/alive-power-pie-zh.jpg', alt: '家用电器功率分布饼图', caption: '当时调研的家用电器按功率分布：低功率占多数（设计时按常见家电功率整理的示意，非实测统计）' },
            { src: '/works/portfolio/2026/alive-mess-off.jpg', alt: '灯灭时缠在一起的线', caption: '平时熄灯：分不出哪个插头通到哪台电器', half: true },
            { src: '/works/portfolio/2026/alive-mess-on.jpg', alt: '碰一下插排后灯环亮起', caption: '碰一下插排：每一路按功率亮起，和对应电器同色（红约 1800 W 热水壶，黄约 300 W 微波炉；示例数值）', half: true },
            { src: '/works/portfolio/alive-2023/strip-sketch-use.jpg', alt: '使用方式草图：轻碰唤醒、按功耗找插头', caption: '使用方式草图：轻碰唤醒、按功耗找插头', small: true },
            { src: '/works/portfolio/2026/alive-strip-exploded.jpg', alt: '插排内部结构拆解', caption: '内部结构：灯光、按键与保护、传感、控制与电源转换', wide: true },
          ] },
        { kicker: '系统 · 机器之间', title: '灯环一起变化，让家电“活”起来', text: '三件家电共用同一种灯环。设备运行时，机身灯环与插排上对应插孔的灯环同步变化，原本各管各的机器就有了联动感，像是活的。', images: [
            { src: '/works/portfolio/redraw/alive-three-nodes-zh.jpg', alt: '三个家电节点各自显示的内容', caption: '三个家电节点各自显示的内容', wide: true },
            { src: '/works/portfolio/alive-2023/ring-sketch.jpg', alt: '灯环结构草图：上层导光环，下层 LED 底环与驱动', caption: '灯环结构草图：上层导光环，下层 LED 底环与驱动', wide: true },
          ] },
        { kicker: '热水壶 · 人机工程', title: '人是从上往下看的，所以信息放在顶面', text: '热水壶大多放在低于视线的台面上，人通常从上往下看。侧面的水位窗要弯腰屈膝才看得清，对膝盖和腰都是负担；而人只能凭沸腾感知 100 ℃，其他温度很难判断。所以把水量和温度都放到顶盖的灯环上；底座灯环同步变色，回应“通电了没有、是不是在烧”。', images: [
            { src: '/works/portfolio/2026/alive-kettle-levels.jpg', alt: '热水壶顶面灯环', caption: '顶面灯环：亮的长度是水量，颜色是温度', wide: true },
            { src: '/works/portfolio/alive-2023/kettle-ergonomics.jpg', alt: '侧面看与从上看的姿势对比', caption: '侧看与俯看的姿势对比' },
            { src: '/works/portfolio/2026/alive-kettles.jpg', alt: '加热中的顶面灯环', caption: '加热时灯环变暖色' },
          ] },
        { kicker: '微波炉 · 贴一贴设定', title: '手机上的圆，对应机身上的圆', text: '在手机上选好料理卡片，卡片里的圆形与机身旋钮的圆形自然对应，暗示用户把手机贴上去，通过 NFC 一次传好时间和温度；旋钮外圈的进度条显示剩余时间，减少等待的不安。当时主要考虑的是温度表达和设计语言的统一；“用图像来设定”这个想法，后来延伸成了 AI 预测图像烤箱。', images: [
            { src: '/works/portfolio/2026/alive-microwave-phone.jpg', alt: '手机贴在旋钮上传输设定', caption: '手机贴靠旋钮传输设定', wide: true },
            { src: '/works/portfolio/2026/alive-microwave-knobs.jpg', alt: '微波炉的时间旋钮与温度旋钮', caption: '上旋钮管时间，外圈像进度条；下旋钮管温度，按一下切换微波与烤箱', wide: true },
          ] },
      ],
      videos: [
        { src: '/works/portfolio/alive-2023/alive-demo.mp4', poster: '/works/portfolio/alive-2023/alive-demo-poster.jpg', caption: 'C4D 演示动画：0:04 插排（按功率亮灯、10 秒熄灭、碰一下唤醒）→ 0:20 热水壶（底座、容量与温度、闪烁提示）→ 0:48 微波炉（设定时间与火力、进度显示）。原片分辨率较低，片内文字为英文。' },
      ],
      href: '/works/alive-energy-link',
    },
    {
      id: 'factory-planning',
      title: '鑫丰科技实习：B 端厂区规划与品牌 VI',
      type: '企业实习 / 空间规划',
      category: '企业实习 / B 端厂区规划与品牌',
      year: '2023',
      period: '本科期间实习 · 鑫丰科技（2023.01–02）',
      status: '企业实习项目',
      role: '实习：厂区三维建模与效果图、分区与动线标注、Logo 设计与 VI 延展',
      methods: 'C4D 建模与渲染、Illustrator、VI 规范',
      next: '企业实习 · 交付一、二层效果图与公司 Logo；VI 应用页为作品集整理时的延展。',
      description: '在一家贵金属精炼设备企业实习：用三维效果图把厂区规划讲清楚，和机械设计人员快速对齐；同时设计公司 Logo，并延展成一套精简 VI。',
      question: 'B 端项目里，规划方案要在设计、工程和管理之间反复确认，平面图加文字说明不直观，沟通慢、容易误解。品牌上，公司原来用的“金鑫”标志和公司名对不上，只出现在名片上，设备铭牌只有黑底白字。',
      process: [
        ['快速出图对齐', '先把一、二层做成三维效果图，再和机械设计人员逐区确认。'],
        ['分区与动线', '标出生产、仓储、办公区，以及参观动线、消防门和物流门。'],
        ['品牌升级', '从“金鑫”换成直接取形于“鑫”“丰”的标志，红色取其沉稳。'],
        ['统一到每个触点', '把标志、色彩和字体落到设备机身、铭牌资料和名片上。'],
      ],
      processIcons: ['cube', 'route', 'pen', 'layers'],
      outcomes: [
        '用三维效果图代替平面图加长篇说明，工程人员看图就能直接确认或指出问题。',
        '标志从只印在名片上的“金鑫”换成和公司名一致的“鑫丰”，公司也从生产工厂往设备产品品牌走：主品牌下按业务线和设备类别命名，设备上认得出是谁家的。',
      ],
      image: '/works/portfolio/factory-safety-vi/factory-first-floor.jpg',
      cover: '/works/portfolio/covers/factory.jpg',
      gallery: [],
      modules: [
        { kicker: 'B 端沟通 · 厂区规划', title: '用效果图代替解释，和机械设计人员快速对齐', text: '我先用 C4D 把厂房一、二层搭成三维模型，标出功能分区和动线，再拿着效果图和机械设计人员逐区确认设备位置和通道。比起平面图加文字，对方能直接在图上指出问题，不用再靠文字来回解释。', points: ['一层：生产、仓储、配件与服务区', '二层：生产区、参观动线与办公', '标出消防门、物流门等安全相关位置'], images: [
            { src: '/works/portfolio/factory-safety-vi/factory-second-floor.jpg', alt: '厂房二层空间规划效果图', caption: '二层：区分生产区、参观动线与办公室', wide: true },
          ] },
        { kicker: '品牌升级 · 从“金鑫”到“鑫丰”', title: '标志和公司名终于对上了', text: '升级前，公司用一个读作“金鑫”的旋转钩形标志，配绿底金字的名片：名字对不上，细线条缩到铭牌上会糊，配色也像商贸和金店。新标志的三块扇形对应“鑫”的三个“金”，下方是“丰”；深红带一点黑，配墨黑和钢灰，更像一家做设备的工业企业。', images: [
            { src: '/works/portfolio/xinfeng/vi-upgrade.jpg', alt: '升级前后对比（VI 应用为作品集整理时延展，下同）', caption: '升级前后对比（VI 应用为作品集整理时延展，下同）', wide: true },
          ] },
        { kicker: '品牌规划 · 一个主品牌', title: '先定规则，再落到机器和每个触点', stacked: true, text: '原稿里已经做了“鑫丰化工 / 鑫丰冶金”的组合，我把它定成规则：同一个图形，只换后面的名称；设备按类别编号（EL 电解、IN 熔铸、EX 萃取），耗材作为配套。落地时用同一台电解设备比较三个阶段：旧标、只换 Logo、统一识别。最后一步才让人看清“这是鑫丰的哪类设备、哪一台”。先定规则、再处处照着用，这个经验后来做产品规划时也用得上。', points: [
            '机身：标志固定在左上，类别与型号在右，红线分隔',
            '铭牌上的资料编号对应技术资料封面编号，看设备就能找到说明书和图纸',
            '只做三类用途：设备、铭牌与资料、名片',
          ], images: [
            { src: '/works/portfolio/xinfeng/vi-brand.jpg', alt: '主品牌与业务线', caption: '主品牌与业务线' },
            { src: '/works/portfolio/xinfeng/vi-machine.jpg', alt: '同一台设备的三个阶段（机身为 AI 生成示意底图）', caption: '同一台设备的三个阶段（机身为 AI 生成示意底图）', wide: true },
            { src: '/works/portfolio/xinfeng/vi-nameplate.jpg', alt: '铭牌与技术资料对应', caption: '铭牌与技术资料对应（作品集整理时的应用示意）' },
            { src: '/works/portfolio/xinfeng/vi-card.jpg', alt: '名片', caption: '名片' },
          ] },
      ],
      href: '/works/factory-planning',
    },
    {
      id: 'corporate-vi',
      title: '力肯高科 VI：企业形象设计课程作业',
      type: '课程设计 / 企业识别',
      category: '课程设计 / Logo 与 VI 规范',
      year: '2022',
      period: '2022 · 本科课程 · 企业形象设计',
      status: '课程设计作业',
      role: '独立完成：标志设计、标准制图、VI 手册编排',
      methods: 'Illustrator 标准制图、色彩与字体规范',
      next: '本科课程作业，未作为实际品牌使用。',
      description: '为“力肯高科”设计图形标志，并整理成 43 页 VI 手册。这套图形后来演变为我的个人 Logo。',
      question: '以文字为主的标志难以单独识别，也不易在名片、标识、文件等不同载体上保持一致；企业需要一个能传达稳重、可靠的图形符号。',
      process: [
        ['提炼图形', '以 K 字母为骨架，用留白和底部向上的三角构成图形标志，表达稳重与向上。'],
        ['建立规范', '用网格与比例制图规定标志构成，统一标准色、字体与中英文组合。'],
        ['展开应用', '在手册中整理各类应用场景的使用方式。'],
      ],
      processIcons: ['pen', 'grid', 'book'],
      outcomes: [
        '从文字标志发展出可以单独使用的图形符号，并建立网格制图与中英文组合规范。',
        '完成标志、标准制图与 43 页 VI 手册。',
      ],
      image: '/works/portfolio/redraw/vi-cover.jpg',
      cover: '/works/portfolio/covers/corporate-vi.jpg',
      gallery: [
        { image: '/works/portfolio/redraw/vi-rationale-zh.jpg', alt: '由文字型标志发展出的几何 K 图形标志释义', caption: '标志演进：从文字型 Logo 到几何 K 图形，底部三角寓意向上发展。' },
        { image: '/works/portfolio/redraw/vi-grid-zh.jpg', alt: '企业 Logo 的标准网格与比例制图', caption: '标准制图：通过网格与比例规范标志的使用。' },
        { image: '/works/portfolio/redraw/vi-wordmark-zh.jpg', alt: '企业中文和英文名称与图形标志的组合方式', caption: '标志组合：建立中文、英文名称与图形标志的多种组合。' },
      ],
      href: '/works/corporate-vi',
    },
    {
      id: 'sapporo-tram',
      title: '札幌市电车身广告魅力提升方案：旧车讲历史，新车讲未来',
      type: '校地合作 / 车身广告',
      category: '视觉传达 · 校地合作',
      year: '2025–2026',
      period: '研究生阶段 · 校地合作项目',
      status: '50 家企业提案（网页收录 49 组）· 交互原型',
      role: '独立完成：发现问题、新旧车配对提案、50 家企业图案、贴图校准与网页展示（札幌市交通事業振興公社提供背景、协助与内容确认）',
      methods: '新旧车配对构思、逐家企业提案、企业问卷设计（计划）',
      next: '已为 50 家企业制作提案；问卷回收率、实际投放和广告注意力都还没有测量。',
      description: '据前期与运营方的沟通，札幌低地板新车 Sirius 的车身广告投放意愿偏低。这是一套提升车身广告魅力的方案：同一家企业，旧车讲它的历史沉淀，新车讲它的未来展望。两辆车出现在同一条街上，形成对比，让人多看一眼、想比一比，也更想拍下来。',
      question: '新车外形鲜明，侧面是大面积深色车窗，留给品牌色和大幅插画的空间有限，企业可参考的新车广告案例也少。',
      process: [
        ['新旧车分工', '企业的过去给旧车，下一步给新车。'],
        ['逐家画提案', '为每家受邀企业画自己的双车方案，看着图就能作答。'],
        ['街景演示', '模拟街景，车身图案每 30 秒换一组。'],
      ],
      outcomes: [
        '想验证的是：双车是否比单车更引人注意、更想拍照；能否让企业更愿意在新车上投放。',
        '回收率、投放和注意力都还没有测量。',
      ],
      image: '/exhibits/sapporo-tram/paired-photography.webp',
      cover: '/works/portfolio/covers/sapporo-tram.jpg',
      gallery: [],
      href: '/works/sapporo-tram',
    },
    {
      id: 'fridge-timeline',
      market: {"title": "场景与同类做法", "scene": "主场景：忙碌的两三口之家买菜回来，在厨房桌面拆袋，再把东西塞进冰箱。现在的办法是凭记忆，或者在冰箱 App 里手动录入。卡在两处：录入麻烦，很快就不录了；东西一多，记不住放在哪，角落里的东西被忘掉，过期丢掉。想要的结果：不用专门记，就知道冰箱里有什么、放在哪、什么时候该吃。", "notDo": "营养分析与菜谱推荐；网购补货。", "task": "不用专门记，也知道冰箱里有什么、放在哪、哪样快过期。", "columns": ["做法", "代表", "登记怎么完成", "放在哪、去哪拿", "临期提醒"], "rows": [["分区 + 手机 App", "调研的 10 款市售冰箱（2023）中的常见做法", "手动录入", "靠记忆", "录入了才有"], ["摄像头识别", "三星 Bespoke AI 冰箱（AI Vision Inside，2024）", "放入、取出时识别，可认 33 种生鲜", "公开资料未提及", "日期需手动输入；清单显示在门上的大屏"], ["AI 实时识别分析", "海尔卡萨帝 AI 冰箱（2025–2026）", "放入时由“AI 之眼”自动识别：2025 年发布时称 210 多种，2026 年报道称 2000 多种", "公开资料未提及", "主动推送临期提醒、跨设备同步；另有健康食谱、按食材调整速冻与解冻"], ["条码扫描进购物清单", "GE Profile Kitchen Assistant 冰箱（2026 年 1 月发布，厂商称 4 月起在美国销售）", "门外取水口处内置条码扫描器，扫的是用完要补的东西，进购物清单；冰箱里有什么，靠果蔬抽屉的摄像头随时拍照查看", "公开资料未提及", "公开资料未提及"], ["接入大模型识别", "三星 Bespoke AI Family Hub 冰箱，AI Vision 改用 Google Gemini（CES 2026 展出，2026 款于 2026-03-19 在韩国上市，2026 年 5 月起在美国以软件更新推送）", "放入、取出时识别，范围从原来的几十种扩大到更多生鲜和包装食品，也能认手写标签的容器；冷冻室仍识别不到；可用功能因机型和地区而异", "公开资料未提及", "公开资料未提及"], ["冰箱灯寻（本设计，2023）", "—", "放入前，在桌面整理时逐个扫描（红外扫码 + 图像识物，概念）", "门外角形灯带 + 门内层架灯区，两步指引放哪里、去哪拿；“新右旧左”", "手机清单与临期提醒；打印标签贴在食物上（设想，未实现）"]], "ours": "冰箱灯寻（本设计，2023）", "gap": "“登记”这一步，量产的 AI 冰箱已经做得比本设计好：放进去就自动识别，不用改变习惯，还能实时分析临期、给出食谱。在查到的公开资料里，它们没有说明的是“放在哪、去哪拿”：东西多了以后，人仍要在冰箱里翻找。2026 年的新品也是如此：GE 把扫描器装到了冰箱门外，但扫的是“该补什么”；三星 2026 年 3 月在韩国上市、5 月在美国推送的 Gemini 识别，扩大的仍是能认出的种类，没有提到记录东西放在哪。实际找东西的效率，本设计没有和这些产品比较过。本设计把重点放在位置和秩序上，用灯光两步指引摆放和取出；20 人分两组的图像模拟对照实验里，找到指定食材的平均时间，普通冰箱组 44 秒、灯光指引组 15 秒。", "risk": "桌面扫描多一个配件和一个动作，而放入时识别不用改变用户习惯；AI 实时识别普及之后，这一步的价值下降，本设计留下来更有意义的是灯光位置指引和“新右旧左”的秩序。本设计是 2023 年的本科毕业设计，只有 C4D 动画和 1/4 灯光模型。“新右旧左”要全家一起遵守，能否长期保持，没有在真实家庭里验证。", "sources": [["Tom’s Guide 2024-01-04（三星 AI Vision Inside）", "https://www.tomsguide.com/news/samsung-unveils-2024-bespoke-family-hub-refrigerator-with-vision-ai-heres-what-it-can-do"], ["极客公园 2025-06-26（卡萨帝）", "https://www.geekpark.net/news/350884"], ["中华网 2026-08-21（卡萨帝，转载厂商宣传）", "https://mtz.china.com/touzi/2026/0821/260650.html"], ["Business Wire 2026-01-02（GE Profile Kitchen Assistant）", "https://www.businesswire.com/news/home/20260102642086/en/GE-Profile-Unveils-Game-Changing-Smart-Refrigerator-with-Kitchen-Assistant-Revolutionizing-Grocery-Shopping-and-Meal-Planning"], ["heise online（CES 2026，三星 Gemini 冰箱）", "https://heise.de/-11135459"], ["三星韩国新闻室 2026-03-19（2026 款 Bespoke AI Family Hub，韩语）", "https://news.samsung.com/kr/%ec%82%bc%ec%84%b1%ec%a0%84%ec%9e%90-ai-%ec%8b%9d%ec%9e%ac%eb%a3%8c-%ea%b4%80%eb%a6%ac-%ea%b0%95%ed%99%94%ed%95%9c-2026%eb%85%84%ed%98%95-%eb%b9%84%ec%8a%a4%ed%8f%ac%ed%81%ac-ai-%ed%8c%a8%eb%b0%80"], ["三星新闻室 2026-05-11（Gemini AI Vision 更新）", "https://news.samsung.com/global/samsung-expands-ai-capabilities-of-bespoke-ai-refrigerator-family-hub-with-major-updates"], ["UNEP Food Waste Index Report 2024（Key messages）", "https://wedocs.unep.org/bitstream/handle/20.500.11822/45275/Food-Waste-Index-2024-key-messages.pdf?sequence=8"], ["消費者庁：令和5年度食品ロス量推計値（2025-06-27）", "https://www.caa.go.jp/notice/entry/042653/"], ["環境省：食品ロス削減に向けた手引き（資料編，2025-03，p.3 仙台市 2019 年調査）", "https://www.env.go.jp/content/000303187.pdf"], ["QUT News：Farr-Wharton（Urban Informatics Research Lab）", "https://www.qut.edu.au/news?news-id=93835"]], "checked": "查阅于 2026-12-07，2026 年新品与“问题有多大”的数据查阅于 2026-12-09；均为公开资料与报道，未实际试用；卡萨帝的功能描述来自厂商介绍", "sceneImage": {"src": "/works/scene/fridge.jpg", "alt": "下班回家，一手提着购物袋、一手拉开塞满的冰箱门", "note": "AI 生成的场景示意"}, "background": "问题有多大：联合国环境规划署估计，2022 年全球浪费的食物约 10.5 亿吨，其中 60%（6.31 亿吨）发生在家庭。日本 2023 年度食品损耗 464 万吨，家庭占 233 万吨，约一半。仙台市 2019 年的家庭调查里，没动过就扔掉食物的理由，“品质变差”占 62.5%、“过期”占 24.4%（n=1,776 条理由记录，不是受访人数）：保管和食用时机值得关注。昆士兰科技大学的研究把家庭浪费归为三类原因，其中一类就是“不知道东西放在哪”：看不见的食物往往没被吃掉。本设计针对的正是这一环。"},
      motto: '东西放在哪、什么时候过期，都不必记住。',
      title: '冰箱灯寻：用桌面扫描器和灯光指引快速管理食物',
      type: '产品系统 / 食材管理',
      category: '产品系统 / 食材管理',
      year: '2022–2023',
      period: '2022–2023 · 本科毕业设计',
      status: '本科毕业设计 · 动画、模型与图像实验',
      role: '独立完成：竞品调研、问题定义、行为流程、造型与 CMF、灯光交互、C4D 动画、1/4 灯光模型',
      methods: '10 款冰箱竞品调研、行为流程分析、人机尺寸推算、C4D 建模与动画、1/4 灯光模型、图像检索对照实验',
      next: '本科毕业设计 · 完成 C4D 流程动画与 1/4 灯光模型，并用图像做了检索对照实验；标签打印未实现，识别准确度和实物使用都未测试。',
      evidence: '20 人图像模拟对照实验：灯光指引组找到指定食材平均 15 秒（普通冰箱组 44 秒），满意度 4.5 对 3.2（1–5 分）；另有 10 款市售冰箱调研。',
      description: '把“食材进家门”的整段过程串起来：在冰箱旁的桌面整理时顺手扫描登记，冰箱再用灯光一步步指引放到哪里、之后去哪里拿。',
      question: '忙碌的两三口之家买菜回来，常常连袋子一起塞进冰箱；东西一多就找不到，放在角落的更容易忘，最后过期丢掉。调研的 10 款市售冰箱虽有分区和 App，但录入麻烦，也不能帮人快速找到东西。',
      process: [
        ['桌面扫描登记', '在整理食材的桌面上逐个扫描，先登记，再放进冰箱。'],
        ['取件码式的秩序', '按类型分层，同层新的放右边，不必记住每样东西在哪。'],
        ['两步灯光指引', '门外灯条指出开哪扇门，门内灯区指出放哪一格。'],
        ['手机查看与取出', '在手机上找到食材、看日期，对应位置的灯亮起。'],
      ],
      processIcons: ['camera', 'pin', 'light', 'phone'],
      outcomes: [
        '秩序是效率的核心：一条“新右旧左”的规则加两步灯光，人不必记住每样东西放在哪。图像模拟实验里，灯光指引组平均 15 秒找到指定食材，普通冰箱组平均 44 秒。',
        '登记放在进家门后的桌面整理这一步，不等东西进了冰箱再去识别。不过登记这一步，带摄像头的 AI 冰箱也已经在解决，本方案真正独有的是上面的灯光指引。',
      ],
      image: '/works/portfolio/redraw/fridge-storyboard-zh.jpg',
      cover: '/works/portfolio/covers/fridge.jpg',
      gallery: [
        { image: '/works/portfolio/2026/fridge-kitchen.jpg', alt: '厨房中的冰箱渲染', caption: '冰箱紧挨厨房台面' },
        { image: '/works/portfolio/2026/fridge-cmf.jpg', alt: '四种配色方案', caption: 'CMF：四种机身配色' },
        { image: '/works/portfolio/fridge-timeline-system.jpg', alt: '2026 年借助 AI 二次创作的方案总图（并非 2023 年原设计）', caption: '2026 年借助 AI 二次创作的方案总图（并非 2023 年原设计）', wide: true },
      ],
      videos: [
        { src: '/works/portfolio/fridge-2023/flow-demo.mp4', poster: '/works/portfolio/fridge-2023/flow-demo-poster.jpg', caption: 'C4D 流程动画（2023）：取下扫描器 → 桌面扫描 → 门内灯区指引 → 门外角形灯带。' },
        { src: '/works/portfolio/fridge-2023/scan-view.mp4', poster: '/works/portfolio/fridge-2023/scan-view-poster.jpg', caption: '扫描视角：把食材逐个放进扫描区域。' },
      ],
      research: { sample: '对 10 款市售冰箱（三星、海尔、小米、美的、康佳、奥克斯、志高、卡萨帝、达米尔、云米）的调研，归纳出 6 个问题，其中 3 个直接决定了设计方向。更早还做了一份问卷，用来描绘用户画像、确定初始方向（论文只记了比例，没有记录样本量）。另做了一次对照实验：20 名年龄和家庭构成各不相同的参与者分为两组，用图像模拟东西很多的冰箱内部，一组看普通冰箱，一组看带灯光指引的冰箱，寻找指定食材。记录找到所需的时间，并用 1–5 分量表评价使用满意度。', metrics: [['44 → 15 秒', '平均找到时间', '普通冰箱组 → 灯光指引组'], ['3.2 → 4.5', '满意度（1–5）', '两组平均评分（顺序同上）'], ['20 名', '对照实验', '两组，用图像模拟东西很多的冰箱']], decisions: [
          ['分区不会帮人整理', '多数冰箱有空间划分，却不能主动帮用户保持整洁 → 用固定位置 + 灯光引导摆放。'],
          ['App 录入不清晰', '有智能 App 的冰箱，食材录入与管理并不清晰 → 把录入放到桌面扫描这一步，简单快捷。'],
          ['东西多就找不到', '无法帮用户快速找到存放的东西 → 门外 + 门内两段灯光定位。'],
        ], charts: [
          { title: '看重智能冰箱的哪些特性（可多选）', unit: '%', total: 100, bars: [['保鲜与抗菌除味', 79.5], ['低能耗', 75.3], ['数字化控制', 44.6], ['食品管理', 33.3, true], ['远程操控', 12.8]], note: '食品管理只排第四：录入必须足够省事，人才愿意用。' },
          { title: '手机客户端会有帮助吗', unit: '%', total: 100, bars: [['有', 65.8, true], ['没有', 34.2]], note: '所以手机做主入口。' },
          { title: '希望冰箱上有屏幕吗', unit: '%', total: 100, bars: [['希望', 38.0], ['无所谓', 49.7, true], ['不希望', 12.3]], note: '近一半无所谓：门屏只做手机的附属。' },
          { title: '喜欢的操控方式', unit: '%', total: 100, bars: [['触屏', 42.6, true], ['旋钮', 26.5, true], ['按键', 16.9], ['遥控', 10.8], ['其他', 3.2]], note: '门屏用触屏，待机钟面保留拨针定时。' },
        ], limitation: '本科毕业设计 · 完成 C4D 流程动画与 1/4 灯光模型，并用图像做了检索对照实验；标签打印未实现，识别准确度和实物使用都未测试。' },
      modules: [
        { kicker: '切入点 · 桌面扫描', title: '在厨房桌面顺手完成登记', text: '拆袋、分类发生在厨房桌面，而不是冰箱前，这是最适合登记的时刻。所以扫描器做成独立配件：平时吸在冰箱门屏旁充电，用时取下放到桌面，拿起一样扫一样，扫完一起放进冰箱。', points: [
            '红外扫码 + 图像识物；打印标签为设想，未实现',
            '从圆柱形改为方柱形：少一个活动关节，也更容易磁吸贴回冰箱',
            '轮廓灯同时提示“正在工作”和扫描范围',
          ], images: [
            { src: '/works/portfolio/fridge-2023/behavior-flow-zh.svg', alt: '存入与取出的行为流程图', caption: '行为流程（根据毕业设计重建）', wide: true },
            { src: '/works/portfolio/2026/fridge-scan-beam.jpg', alt: '扫描器在桌面投出扫描区域', caption: '放在桌面，投出扫描区域' },
            { src: '/works/portfolio/fridge-2023/thesis-scanner-sketch.jpg', alt: '扫描器形态草图', caption: '形态推敲：圆柱改为方柱' },
            { src: '/works/portfolio/fridge-2023/model-scanner.jpg', alt: '扫描器实物模型', caption: '扫描器模型' },
          ], stacked: true },
        { kicker: '秩序 · 借用快递取件码', title: '新的放右边，旧的在左边', text: '快递站靠取件码 27-5-3002（货架—层—日期—序号）在上千件包裹里定位。冰箱里东西少得多，但同样需要秩序：按类型分层，同一层按放入先后从左到右排。人记不住每样东西的位置，却记得住一条规则。', points: ['按勤快程度给两种收纳：简约版整袋放进大盒子，按日期整盒往左推；细分版逐件分装、贴标签', '最左边就是放得最久的，先吃它'], images: [
            { src: '/works/portfolio/fridge-2023/order-rule-zh.svg', alt: '取件码规则与冰箱内的新右旧左排列', caption: '取件码 → 冰箱内的排列规则（重绘）', wide: true },
            { src: '/works/portfolio/redraw/fridge-midterm-concept-zh.jpg', alt: '中期汇报：概念出发点', caption: '中期汇报：快递仓管 → 智能仓管 → 灯光引导' },
          ], stacked: true },
        { kicker: '灯光 · 两步指引', title: '门外指区域，门内指位置', text: '系统分好位置后，先亮对应门上的灯条：灯条贴着暗把手，形状暗示开门方向；开门后再亮对应层架的灯区。取出也一样：在手机或门屏上把食材拖到“取出”，对应的门灯闪烁。', points: [
            '把手区域按中国成年女性第 5 百分位到成年男性第 95 百分位的抬手高度确定',
            '门屏高度按站姿眼高和 40 cm 操作距离推算',
          ], images: [
            { src: '/works/portfolio/2026/fridge-door.jpg', alt: '整机与门把手旁的角形灯条', caption: '门外：把手旁的角形灯条', wide: true },
            { src: '/works/portfolio/fridge-2023/render-interior-sequence.jpg', alt: '门内灯区逐步亮起', caption: '门内：对应层架灯区亮起，放入后熄灭' },
            { src: '/works/portfolio/fridge-2023/thesis-ergonomics-sketch.jpg', alt: '抬手高与把手位置草图', caption: '抬手高与把手区域' },
            { src: '/works/portfolio/redraw/fridge-handle-survey-zh.jpg', alt: '冰箱把手偏好问卷', caption: '毕业论文问卷：受访者中多数更喜欢暗把手，所以提示灯条做在它的凹槽里', wide: true },
          ] },
        { kicker: '界面 · 门屏与手机', title: '手机是主入口，门屏只显示当下用得上的', text: '门屏只做手机的附属。待机时是一块可以拨指针定时的钟，下方叠着临期卡片，最先到期的排在最上面。取下扫描器后切换成流程界面：显示刚扫到的东西和该放的位置，再用两步灯光逐件引导放入；取出时把食材拖到“取出”。手机做同样的事，但更完整：按层看库存、搜索、亮灯、取出。', images: [
            { src: '/works/portfolio/2026/fridge-ui-door-a-zh.jpg', alt: '门屏：待机临期卡片与登记', caption: '门屏 ①②：待机 → 登记', wide: true },
            { src: '/works/portfolio/2026/fridge-ui-door-b-zh.jpg', alt: '门屏：放入与取出', caption: '门屏 ③④：放入 → 取出（2026 年按原操作流程重绘）', wide: true },
            { src: '/works/portfolio/2026/fridge-ui-phone-zh.jpg', alt: '手机：首页、找东西、取出', caption: '手机：今天要吃 → 找它亮灯 → 取出', wide: true },
          ], stacked: true },
        { kicker: '原型 · 1/4 灯光模型', title: '把两步指引做成能亮的模型', text: '用 PVC 板搭出 1/4 的机身和门板，在门上开槽嵌入 5 V LED 灯条，背部用面包板和开关接线，每根灯条可以单独点亮，用来演示门外、门内两步指引的位置和观感。', images: [
            { src: '/works/portfolio/redraw/fridge-sketches-zh.jpg', alt: '毕业论文中的方案草图', caption: '2023 年毕业论文 15 张方案草图中的 8 张', wide: true },
            { src: '/works/portfolio/redraw/fridge-model-process-zh.jpg', alt: '1/4 模型制作过程', caption: '从 PVC 板到完成的灯光模型（照片取自毕业论文）', wide: true },
            { src: '/works/portfolio/fridge-2023/model-full.jpg', alt: '1/4 冰箱模型与扫描器', caption: '机身与扫描器（2023 年原照片分辨率低，2026 年做了放大降噪，形态未改）' },
            { src: '/works/portfolio/fridge-2023/model-lit.jpg', alt: '门上灯条点亮', caption: '门上灯条单独点亮' },
            { src: '/works/portfolio/fridge-2023/model-open.jpg', alt: '双门打开的模型', caption: '打开双门：层架、门内格和抽屉' },
            { src: '/works/portfolio/fridge-2023/model-interior.jpg', alt: '模型内部灯条', caption: '内部层架灯条' },
            { src: '/works/portfolio/fridge-2023/model-wiring.jpg', alt: '背部接线', caption: '背部接线，逐根开关控制', wide: true },
          ] },
      ],
      href: '/works/fridge-timeline',
    },
  ],
}

export const workGroups = [
  { key: 'main', ids: ['taste-again', 'iiyodomi', 'co-creative-ai-training', 'smart-oven-timing', 'fridge-timeline'] },
  { key: 'explore', ids: ['frametrace', 'transparent-driving-hud', 'alive-energy-link'] },
  { key: 'other', ids: ['sapporo-tram', 'factory-planning', 'corporate-vi'] },
] as const
const priorityWorkIds: string[] = workGroups.flatMap((group) => [...group.ids])
const timelineWorkIds = [
  'co-creative-ai-training',
  'transparent-driving-hud',
  'frametrace',
  'taste-again',
  'iiyodomi',
  'smart-oven-timing',
  'alive-energy-link',
  'fridge-timeline',
  'corporate-vi',
  'factory-planning',
  'sapporo-tram',
]

export function getTimelinePortfolioWorks(language: Language) {
  const timelinePriority = new Map(timelineWorkIds.map((id, index) => [id, index] as const))

  return [...portfolioWorks[language]].sort((left, right) => {
    const yearDifference = Number(right.year.slice(0, 4)) - Number(left.year.slice(0, 4))
    return yearDifference || (timelinePriority.get(left.id) ?? 0) - (timelinePriority.get(right.id) ?? 0)
  })
}

export function getOrderedPortfolioWorks(language: Language) {
  const priority = new Map(priorityWorkIds.map((id, index) => [id, index] as const))
  return [...portfolioWorks[language]].sort(
    (left, right) => (priority.get(left.id) ?? priority.size) - (priority.get(right.id) ?? priority.size),
  )
}
