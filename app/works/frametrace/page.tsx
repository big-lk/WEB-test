'use client'

import { useLanguage } from '../../../components/language-context'
import { MarketBlock } from '../../../components/market-table'
import { frametraceMarket } from '../../../lib/case-markets'
import { Bullets, Chapter, Figures, LongReadBody, LongReadHeader, NumList, OtherWorks, P, Quote, ReadGuide, Stats, Sub, no } from '../../../components/long-read'

/* 2026-12 版：以手势取景为核心，机位复现作为拍完之后的延伸。
   v2/ 下的图按语言分文件（界面文字随语言变化），由 Web 原型实时渲染；手取自本人概念分镜（AI 生成）合成，背景为 Unsplash 实拍。 */
const privateMemory = '/works/frametrace/private-memory.jpg'
const journeyImages = [
  '/works/frametrace/story-discover.jpg',
  '/works/frametrace/story-navigate.jpg',
  '/works/frametrace/story-align.jpg',
]
const demo = '/frametrace-demo/index.html'

const copy = {
  zh: {
    back: '返回作品',
    eyebrow: 'MR 摄影 / 手势取景',
    title: 'FrameTrace',
    summary: '双手比出一个框，系统把它换算成等效焦距，并对照你手里那台手机的镜头：这一框能不能原生拍下，手该拉开还是收拢。拍下之后，机位、取景框和姿势留在原地，后来的人可以走过去对齐，拍下同一视角的另一个时间。',
    role: '独立完成概念研究、空间 UX、MR 交互、Quest 3 原型与 Web 原型 · 2025–2026',
    statusLabel: '当前阶段',
    status: 'Web 原型可在浏览器运行；Quest 3 真机测试与用户测试尚未进行',
    heroAlt: '在大通公园用双手比出取景框，框落在主摄 23 mm 上亮起绿灯',
    contents: '目录',
    ch: { concept: '问题背景', research: '概念印象调查', gesture: '手势取景', how: '实现', extend: '跨时间的延伸', prototype: '原型与边界' },
    conceptTitle: '到了值得拍的地方，常见的是在入口拍一张全景就走。',
    conceptCopy: '人们很少继续调整位置、角度、构图和焦段，也看不到别人为了那张照片站在哪里、摆了什么姿势。想拍的画面在脑子里，手里的相机却要先举起来、再一点点变焦去凑。',
    insight: '先用手说出“我想拍这一块”，再让系统告诉你用哪颗镜头、站在哪里。',
    lineIntro: '设计主线：',
    line: [
      ['手势取景（核心）', '双手比框，框就是取景器，不用先举起手机。'],
      ['对上手机的镜头', '框换算成等效焦距，对照所选手机的原生镜头给出绿灯或提示。'],
      ['留给后来的人', '拍下之后留下机位、取景框和姿势，后来的人走过去对齐复拍。'],
    ],
    researchTitle: '调查能提示方向，但还不能替代行为验证',
    researchCopy: '调查针对概念图文收集了 106 份回答，排除 24 份作答质量存疑的回答后，主分析为 N=82。它用于确定原型的优先级，但还不能代表头显中的真实可用性和用户行为。',
    metrics: [['5.65/7', '整体概念', '第一印象积极'], ['5.81/7', '私人旧照回访', '评价最高的想法'], ['28.0%', '公共机位复现', '选为首选的人最多'], ['69.5%', '隐私顾虑', '最大采用门槛']],
    gestureScore: ['5.56/7', '手势取景', '积极，但不是评价最高的想法'],
    decision: '评价最高的私人旧照回访和首选最多的公共机位复现，到了现场都要先回答同一个问题：站在哪、框多大、用哪颗镜头。所以这一版把手势取景作为入口做实，机位复现放在拍完之后自然出现；针对隐私顾虑，新留下的痕迹默认只有自己可见。',
    gestureTitle: '先用手比出想拍的画面，再决定用哪颗镜头、站在哪里。',
    gestureCopy: '市面上已有类似的取景器产品，但要多带一个设备，或者先举起手机。这里把双手当成取景器。和一般取景器只给出一个通用焦距不同，这里的框直接对应到你手里那台手机能拍出的画质。',
    logicTitle: '逻辑关系：手比出一个框，后面的事都从这个框出发',
    logic: {
      inTitle: '手从哪里来',
      inputs: [['Quest 3 头显', 'WebXR 手部追踪，每只手 25 个关节'], ['手机 / 电脑摄像头', 'MediaPipe 识别每只手 21 个点'], ['鼠标 / 触屏', '拖出两个对角，程序补出两只手']],
      inNote: '三种来源整理成同一种数据：两只手的关节＋眼睛的位置和朝向',
      solveTitle: '手势求解（三种输入共用）',
      solveSummary: '每一帧从两只手解出框的中心、朝向、画幅和等效焦距。具体步骤见 05 实现。',
      solve: ['两只手都是 L 形吗', '两个虎口定出对角', '框面正对视线', '水平与画幅吸附', '换算等效焦距'],
      frame: '取景框',
      frameSub: '中心 · 朝向 · 宽高 · 距离 · 焦距 · 倾斜，每帧重算',
      useTitle: '同一个框，做三件事',
      uses: [['读数', '每一帧', '对照手机镜头档案：原生 ±4% 亮绿灯并吸附，差 15% 以内提示，其余算裁切倍数和剩余像素'], ['快门', '手停住 0.9 秒', '按框的四个角从相机画面里取出并拉正；框移开或改变大小才会再拍'], ['痕迹', '拍下之后', '存下眼睛的位置、框和照片（默认私密）；现场画出圆环、虚线框和姿势虚影，后来的人对齐复拍']],
    },
    lensTitle: '对上手机的镜头',
    lensCopy: '手机只有几颗固定焦距的镜头，中间的焦段靠数码裁切，像素会掉。选好手机后，框会告诉你这一框用哪颗镜头、裁掉多少；快到原生焦段时提示把手拉开或收拢一点，对上了就变绿并吸附过去。下图以 Xiaomi 17 Ultra（14 · 23 · 75–100 mm）为例。',
    lensFigs: [['lens-crop', '① 33 mm：落在两颗镜头之间，用主摄裁切 1.4 倍，约剩 2400 万像素。'], ['lens-near', '② 25 mm：离主摄 23 mm 只差一点，提示“双手再拉开一点”。'], ['lens-native', '③ 23 mm：正好是主摄的原生焦段，框变绿并吸附过去。'], ['lens-tele', '④ 91 mm：落在 75–100 mm 的光学变焦范围里，同样亮绿灯。']],
    lensNote: '已内置 Xiaomi 17 Ultra、Xiaomi 15 Ultra、iPhone 17 Pro 和一组相机定焦（24 · 35 · 50 · 85 mm），焦段来自厂商公布的规格；剩余像素按传感器标称值估算。14 mm 超广角比双臂能比出的框更宽，只在焦段尺上标出。',
    casesTitle: '札幌的两个现场',
    cases: [['case-tokeidai', '札幌市钟楼：被写字楼围住，只能在近处仰拍。只框钟面的这一框约 58 mm，主摄裁切 2.5 倍，约剩 800 万像素；想要更清楚，就该收拢双手到长焦。'], ['case-susukino', '薄野十字路口：夜景里竖着框住广告塔，约 47 mm，裁切 2 倍。暗处正是手部追踪最容易出错的地方，需要实地验证。']],
    figNote: '画面为 Web 原型的实时界面；背景是 Unsplash 实拍照片（Tunafish、Da-shika、Chen Jack），手取自本人的概念分镜（AI 生成）并合成。',
    howTitle: '六步，对应原型里的实际算法',
    steps: [
      ['认出 L 形', '每只手单独判断：食指伸直、拇指与食指夹角 38°–128°、其余三指收起。虎口（拇指根与食指根的中点）就是框的一个角。'],
      ['两个虎口定出对角', '两只手一高一低，虎口连成对角线；倾斜角取四根手指方向的平均，单根手指抖动影响不大。'],
      ['框面正对视线', '框立在眼睛到框中心的连线上。太近、太远或在视野边上的不算，避免放下手时误触发；歪 3° 以内吸正，画幅吸到最近的常用比例。'],
      ['大小和远近换成焦距', '等效焦距 = 43.27 × 距离 ÷ 对角线。手伸到 35 cm 处，对角线 66 cm ≈ 23 mm，16.6 cm ≈ 91 mm。'],
      ['拿焦距去对手机的镜头', '对照选定手机的原生焦段：落在 ±4% 以内亮绿灯并吸附，差 15% 以内提示把手拉开或收拢，其余显示裁切倍数和剩余像素。'],
      ['停住就拍，并留下痕迹', '框的四角按头部姿态投到相机画面上取出照片。框记成相对眼睛的位置，换个人走到同一眼位就能原样复现；由眼睛离地的高度还能推出当时是站是蹲。'],
    ],
    extendTitle: '拍下之后，这一框不会消失。',
    extendCopy: '每张照片都带着拍摄时的眼位和取景框。后来的人在现场看到地上的圆环和金色虚线框，走过去、把手里的框对上（吻合 80% 以上打勾），就能拍下同一视角的另一个时间。机位标记旁还会出现当时拍摄者的姿势虚影。它不保存任何人的影像，只用痕迹里本来就有的眼睛位置和取景框画出通用人形：眼睛离地低于约 1.15 米画成蹲，否则画成站，高度随眼睛高度缩放；走到 0.7 米以内自动隐藏，设置里也能关掉。调查里 69.5% 的人有隐私顾虑，所以用通用轮廓：看得出怎么拍，认不出是谁。代价是只分站和蹲两档，举高、趴低、侧身都表现不出来。这部分在模拟器里跑通，还没在真机上测。',
    ghostCaption: '姿势虚影：蓝色轮廓是当时拍摄者站或蹲的姿势，旁边的小框是他拍下的画面。示例中的位置与姿势为手工摆放。',
    directionsTitle: '调查提出的设计假设',
    directions: [['公共路径：复现公共机位', '把寻找、行走、对齐、拍摄整理成一条路径。'], ['私人路径：回访私人旧照', '和公共痕迹分开，只作为个人记忆保留。'], ['说明机位出处', '告诉用户这个机位是谁、什么时候留下的。'], ['增加用户控制', '新痕迹默认私密，分享必须主动选择。']],
    directionNote: '其中“新痕迹默认私密”和“标出是谁、何时留下”已在 Web 原型中实现；以上都还没有经过用户验证。',
    experienceTitle: '行为示意：发现机位、跟随顺序、对齐拍摄',
    experience: [['01 · 发现', '在现场看到附近拍摄者的机位与方向。'], ['02 · 跟随', '沿着推荐顺序继续寻找角度和姿势。'], ['03 · 对齐', '站到推荐机位，与历史痕迹对齐后拍下自己的一张。']],
    memoryTitle: '回到一张私人旧照，但不把它变成公共数据。',
    memoryCopy: '自己或家人的旧照只对本人显示。回到附近后，只有用户主动选择时才打开过去的构图，并完成一次新的拍摄。',
    memoryKicker: '私人记忆路径（行为示意，AI 生成；图中用相机表现拍摄动作）',
    prototypeTitle: '现在已经有什么，还差什么',
    mvpTitle: 'Quest 3 MVP（Unity）',
    mvp: ['Quest 3 手势取景', '稳定度、三分线与水平反馈', '焦距和移动建议', '本地 Photo Trace 保存', 'Pose Ghost 实验'],
    webTitle: 'Web 原型（2026-12）',
    web: ['三种输入共用一套求解：Quest 3 浏览器、摄像头、鼠标或触屏', '镜头匹配：绿灯、接近提示、裁切倍数与剩余像素', '手停住 0.9 秒自动拍，照片按框取出', '痕迹保存、对齐复拍、今昔对比与姿势虚影'],
    webVerified: '以上在电脑浏览器和 WebXR 模拟器中跑通。',
    tryIt: '在浏览器里试一试',
    tryNote: '电脑上用“模拟”模式；Quest 3 浏览器可进入 MR 模式，但还没有在真机上测过。',
    openTitle: '还没有验证的',
    open: ['Quest 3 手部追踪算出的框，和真实的手贴合到什么程度', '沉浸模式下能否稳定取到透视相机的画面，相机与眼睛的位置如何校准', '空间锚点能否让痕迹隔天还留在原地', '±4% 的绿灯在手抖时会不会来回闪', '用本人实拍的手和同一机位、不同时间的照片替换合成素材'],
    validationTitle: '接下来怎么验证',
    validationCopy: '在 Quest 3 上请约 5 人试用：能否不经讲解比出框、把框调到绿灯、找到并对齐一条痕迹，记录完成情况、误触发和访谈。另做一份在线问卷，比较“只有框 / 加焦距数字 / 加镜头匹配”三种显示下，人们判断“能不能原生拍、手该怎么动”的正确率。问卷用 6 个有标准答案的场景（大通公园、钟楼、薄野，实际焦距 20–91 mm），每张图问三件事：能不能不裁切直接拍；手该拉开、收拢还是不动；有多大把握（1–5）。每人三种显示各看 2 张，按生日月份分三组轮换，让每个场景在三种显示下都出现。比较用 Friedman 检验，事后做 Wilcoxon 检验（Bonferroni 校正），并按一道小测（23 mm 和 75 mm 哪个拍得更窄）分开看懂与不懂焦段的人；预期不懂焦段的人只看数字时接近瞎猜，有了镜头匹配明显变好。按中等效应估算约需 34 人，目标回收 50 份左右。显示顺序固定为由少到多（只有框 → 数字 → 镜头匹配），避免先从镜头匹配学会对应关系，代价是最后一种可能沾了练习的光；按生日分组也不是严格随机。两种验证分工不同：约 5 人的头显试用只找哪里卡住，结果逐人列出、不算均值；“哪种显示更好”的统计结论只来自问卷，而问卷只能说明看图读不读得懂，说明不了真实操作。两者都尚未开始。',
    closing: '框先说清楚想拍什么；下一步是把它带到真实的街上，看手比不比得出、读数看不看得懂。',
    otherWorks: '查看其他作品',
  },
  ja: {
    back: '作品一覧へ戻る',
    eyebrow: 'MR 撮影 / ジェスチャーフレーミング',
    title: 'FrameTrace',
    summary: '両手で枠を作ると、システムが35mm換算の焦点距離を求め、手元のスマートフォンのレンズと照らし合わせる。この構図をネイティブで撮れるか、手を広げるか狭めるか。撮影後は立ち位置・枠・姿勢がその場に残り、後から来た人が重ねて、同じ視点の別の時間を撮れる。',
    role: 'コンセプト調査、空間UX、MRインタラクション、Quest 3 プロトタイプ、Web プロトタイプを個人で制作・2025–2026',
    statusLabel: '現在の段階',
    status: 'Web プロトタイプはブラウザで動作。Quest 3 実機テストとユーザーテストは未実施',
    heroAlt: '大通公園で両手の枠を作り、メインカメラ 23 mm に合って緑に点灯した画面',
    contents: '目次',
    ch: { concept: '背景', research: 'コンセプト印象調査', gesture: 'ジェスチャーフレーミング', how: '実装', extend: '時間を超えて残す', prototype: 'プロトタイプと限界' },
    conceptTitle: '撮る価値のある場所に着いても、入口で全景を一枚撮って帰ることが多い。',
    conceptCopy: '位置、角度、構図、焦点距離をさらに調整することは少なく、他者がどこに立ち、どんなポーズを取ったかも分からない。撮りたい画面は頭の中にあるのに、カメラはまず構えて、少しずつズームして合わせるしかない。',
    insight: 'まず手で「ここを撮りたい」と示し、どのレンズで、どこに立つかはシステムが答える。',
    lineIntro: '設計の軸：',
    line: [
      ['ジェスチャーフレーミング（中心）', '両手の枠がそのままファインダーになる。スマホを先に構えなくていい。'],
      ['スマホのレンズに合わせる', '枠を換算焦点距離にし、選んだ機種のネイティブレンズと照らして緑のランプやヒントを出す。'],
      ['後から来る人へ残す', '撮影後に立ち位置・枠・姿勢を残し、後から来た人が重ねて撮り直せる。'],
    ],
    researchTitle: '調査が示唆すること、まだ証明していないこと',
    researchCopy: 'イラストによるコンセプトに対して106件を収集し、回答の質に疑問のある24件を除いた82件を主分析とした。プロトタイプの優先順位を決める材料であり、ヘッドセットでの使いやすさや実際の行動はまだ検証していない。',
    metrics: [['5.65/7', '全体コンセプト', '第一印象は肯定的'], ['5.81/7', '個人写真の再訪', '最も高い評価'], ['28.0%', '公共撮影位置の再現', '第一希望に選んだ人が最多'], ['69.5%', 'プライバシー懸念', '最大の障壁']],
    gestureScore: ['5.56/7', 'ジェスチャーフレーミング', '好意的だが最高評価ではない'],
    decision: '最も評価の高かった個人写真の再訪も、最も多く選ばれた公共撮影位置の再現も、現地ではまず同じ問いに答える必要がある：どこに立ち、どの大きさで、どのレンズで撮るか。そこでこの版はジェスチャーフレーミングを入口として作り込み、撮影位置の再現は撮った後に自然に現れるものとした。プライバシー懸念に対しては、新しいトレースを既定で本人だけに表示する。',
    gestureTitle: 'まず手で撮りたい画面を囲み、それからレンズと立ち位置を決める。',
    gestureCopy: '似たビューファインダー製品はすでにあるが、機器をもう一つ持ち歩くか、先にスマホを構える必要がある。ここでは両手をファインダーにする。汎用の焦点距離を一つ示すだけのビューファインダーと違い、この枠は手元のスマホで撮れる画質に直接対応する。',
    logicTitle: '関係図：手で作った一つの枠から、すべてが始まる',
    logic: {
      inTitle: '手の入力',
      inputs: [['Quest 3', 'WebXR ハンドトラッキング、片手 25 関節'], ['スマホ／PC のカメラ', 'MediaPipe が片手 21 点を認識'], ['マウス／タッチ', '対角を2点ドラッグし、両手を補う']],
      inNote: '3つの入力を同じデータに揃える：両手の関節＋目の位置と向き',
      solveTitle: 'ジェスチャー解析（共通）',
      solveSummary: '毎フレーム、両手から枠の中心・向き・画面比・換算焦点距離を求める。手順は 05「実装」で説明する。',
      solve: ['両手が L 字か', '親指の付け根2点が対角', '枠を視線に正対', '水平と画面比を補正', '換算焦点距離を求める'],
      frame: 'フレーム',
      frameSub: '中心・向き・幅高さ・距離・焦点距離・傾き、毎フレーム更新',
      useTitle: '同じ枠で、三つのこと',
      uses: [['表示', '毎フレーム', '機種のレンズ表と照合：ネイティブ ±4% で緑に点灯して吸着、15% 以内はヒント、それ以外はクロップ倍率と残る画素数'], ['シャッター', '手を 0.9 秒止める', '枠の四隅でカメラ映像から切り出して補正。枠を動かすか大きさを変えるまで次は撮らない'], ['トレース', '撮影後', '目の位置・枠・写真を保存（既定は非公開）。現地にリング、点線の枠、姿勢の影を表示し、後の人が重ねて撮る']],
    },
    lensTitle: 'スマホのレンズに合わせる',
    lensCopy: 'スマホには固定焦点のレンズが数本しかなく、その間はデジタルクロップで画素が減る。機種を選ぶと、枠がどのレンズで、どれだけクロップするかを示す。ネイティブ焦点距離に近づくと手を広げる／狭めるよう促し、合うと緑になって吸着する。図は Xiaomi 17 Ultra（14・23・75–100 mm）の例。',
    lensFigs: [['lens-crop', '① 33 mm：2本のレンズの間。メイン 1.4 倍クロップで約 2400 万画素。'], ['lens-near', '② 25 mm：メイン 23 mm まであと少し。「両手をもう少し広げる」と表示。'], ['lens-native', '③ 23 mm：メインのネイティブ焦点距離。枠が緑になり吸着する。'], ['lens-tele', '④ 91 mm：75–100 mm の光学ズーム範囲内なので、同じく緑。']],
    lensNote: 'Xiaomi 17 Ultra、Xiaomi 15 Ultra、iPhone 17 Pro と単焦点セット（24・35・50・85 mm）を内蔵。焦点距離はメーカー公表の仕様、残る画素数はセンサーの公称値からの概算。14 mm の超広角は両腕で作れる枠より広いため、目盛りにだけ示す。',
    casesTitle: '札幌の二つの現場',
    cases: [['case-tokeidai', '札幌市時計台：ビルに囲まれ、近くから見上げるしかない。文字盤だけを囲んだ枠は約 58 mm、メイン 2.5 倍クロップで約 800 万画素。よりきれいに撮るなら、手を狭めて望遠へ。'], ['case-susukino', 'すすきの交差点：夜景で広告塔を縦に囲むと約 47 mm、2 倍クロップ。暗い場所はハンドトラッキングが最も崩れやすく、現地での検証が必要。']],
    figNote: '画面は Web プロトタイプの実際の表示。背景は Unsplash の実写（Tunafish、Da-shika、Chen Jack）、手は本人のコンセプト絵コンテ（AI 生成）から切り出して合成。',
    howTitle: 'プロトタイプの実際の計算を、六つの段階で',
    steps: [
      ['L 字を見分ける', '片手ずつ判定：人差し指がまっすぐ、親指との角度が 38°–128°、残り3本は握る。親指と人差し指の付け根の中点が枠の角になる。'],
      ['二つの付け根で対角を決める', '両手を上下にずらし、付け根を結んで対角線にする。傾きは4本の指の向きの平均で、1本の揺れに強い。'],
      ['枠を視線に正対させる', '枠は目と枠の中心を結ぶ線上に立つ。近すぎ・遠すぎ・視野の端は無効にして、手を下ろした時の誤作動を防ぐ。3° 以内の傾きは水平に、画面比は近い比率に合わせる。'],
      ['大きさと距離を焦点距離に', '換算焦点距離 = 43.27 × 距離 ÷ 対角線。手が目から 35 cm の位置にあるとき、対角線 66 cm ≈ 23 mm、16.6 cm ≈ 91 mm。'],
      ['焦点距離をレンズに照らす', '選んだスマホのネイティブ焦点距離と照らし合わせる。±4% 以内なら緑に点灯して吸着、15% 以内なら手を広げるか狭めるよう促し、それ以外はクロップ倍率と残り画素数を表示する。'],
      ['止めたら撮り、トレースを残す', '頭の姿勢から枠の四隅をカメラ映像に投影して切り出す。枠は目に対する位置で記録するので、別の人が同じ目の位置に立てばそのまま再現できる。目の高さから、立っていたかしゃがんでいたかも分かる。'],
    ],
    extendTitle: '撮った後も、その枠は消えない。',
    extendCopy: '写真には撮影時の目の位置と枠が付いている。後から来た人は地面のリングと金色の点線の枠を見て、そこまで歩き、手の枠を重ねる（一致 80% 以上でチェック）。同じ視点の、別の時間を撮れる。撮影位置の印の横には、当時の撮影者の「姿勢の影」も現れる。誰の映像も保存せず、トレースにもともと入っている目の位置と枠だけから汎用の人型を描く。目の高さが地面から約 1.15 m より低ければしゃがんだ姿、それ以外は立った姿とし、輪郭の高さは目の高さに合わせる。0.7 m 以内に近づくと自動で消え、設定でオフにもできる。調査では 69.5% がプライバシーへの懸念を挙げたため、汎用の輪郭にした。どう撮ったかは分かるが、誰かは分からない。その代わり、区別できるのは立つ・しゃがむの二つだけで、腕を高く上げる、伏せる、体を横に向けるといった姿勢は表せない。この部分はエミュレーターで動作を確認した段階で、実機ではまだ試していない。',
    ghostCaption: '姿勢の影：青い輪郭は当時の撮影者が立っていたか、しゃがんでいたか。横の小さな枠はその人が撮った画面。例の位置と姿勢は手作業で配置したもの。',
    directionsTitle: '調査から出た設計仮説',
    directions: [['公共の流れ：公共の撮影位置を再現', '探す・歩く・重ねる・撮るを一本の流れにする。'], ['個人の流れ：個人写真の再訪', '公共トレースとは分け、個人の記憶として残す。'], ['撮影位置の出どころを示す', '誰がいつ残した位置かを示す。'], ['本人の制御を増やす', '新しいトレースは既定で非公開、共有は本人が選ぶ。']],
    directionNote: 'このうち「新しいトレースは既定で非公開」と「誰がいつ残したかを示す」は Web プロトタイプで実装済み。いずれもユーザー検証はまだ。',
    experienceTitle: '行動のイメージ：撮影位置を発見し、順序に沿い、重ねて撮る',
    experience: [['01・発見', '現地で近くの撮影者の位置と方向を見る。'], ['02・たどる', '提案された順序に沿って、角度やポーズをさらに探す。'], ['03・重ねる', '提案された位置に立ち、トレースと重ねて自分の一枚を撮る。']],
    memoryTitle: '個人写真を公開データにせず、撮影場所へ戻る。',
    memoryCopy: '本人や家族の写真は所有者だけに表示する。場所を再訪した時、本人が選んだ場合だけ過去の構図を開き、もう一度撮影できる。',
    memoryKicker: '個人の記憶の流れ（行動のイメージ、AI 生成。撮影動作をカメラで表現）',
    prototypeTitle: '今あるもの、まだ足りないもの',
    mvpTitle: 'Quest 3 MVP（Unity）',
    mvp: ['Quest 3 でのジェスチャーフレーミング', '安定度、三分割、水平フィードバック', '焦点距離と移動の提案', 'ローカルPhoto Trace保存', 'Pose Ghost実験'],
    webTitle: 'Web プロトタイプ（2026-12）',
    web: ['3つの入力で同じ解析：Quest 3 のブラウザ、カメラ、マウスやタッチ', 'レンズ照合：緑のランプ、接近のヒント、クロップ倍率と残る画素数', '手を 0.9 秒止めると自動撮影、枠どおりに切り出す', 'トレース保存、重ねての撮り直し、今昔比較、姿勢の影'],
    webVerified: '以上は PC のブラウザと WebXR エミュレーターで動作を確認。',
    tryIt: 'ブラウザで試す',
    tryNote: 'PC では「シミュレーション」モード。Quest 3 のブラウザでは MR モードに入れるが、実機ではまだ試していない。',
    openTitle: 'まだ検証していないこと',
    open: ['Quest 3 のハンドトラッキングで求めた枠が、実際の手にどれだけ合うか', '没入モードでパススルーカメラの映像を安定して取れるか、カメラと目の位置をどう較正するか', '空間アンカーでトレースが翌日もその場に残るか', '±4% の緑のランプが手の揺れで点滅しないか', '合成素材を、本人の実写の手と同じ位置・別の時間の写真に置き換える'],
    validationTitle: '次の検証',
    validationCopy: 'Quest 3 で約 5 名に試してもらう：説明なしで枠を作れるか、枠を緑に合わせられるか、トレースを見つけて重ねられるか。完了状況、誤作動、インタビューを記録する。あわせてオンライン調査で、「枠だけ／焦点距離の数字あり／レンズ照合あり」の三つの表示で「ネイティブで撮れるか、手をどう動かすか」の正答率を比べる。オンライン調査では、正解が決まっている 6 つの場面（大通公園、時計台、すすきの。実際の焦点距離は 20–91 mm）を使い、画像ごとに三つを尋ねる：クロップせずにそのまま撮れるか、手を広げるか狭めるかそのままか、答えにどのくらい自信があるか（1–5）。1 人が三つの表示を 2 枚ずつ見る。誕生月で 3 組に分けて割り当てを入れ替え、どの場面も三つの表示すべてで出てくるようにする。比較には Friedman 検定、事後に Wilcoxon 検定（Bonferroni 補正）を使い、小テスト（23 mm と 75 mm のどちらが狭く写るか）で、焦点距離が分かる人と分からない人を分けて見る。分からない人は数字だけではほぼ当てずっぽうになり、レンズ照合があれば大きく改善する、と予想している。中程度の効果を想定すると約 34 名が必要で、回収目標は 50 件前後とした。表示の順序は情報の少ない順（枠だけ → 数字 → レンズ照合）に固定する。先にレンズ照合を見て対応関係を覚えてしまうのを避けるためだが、最後の表示は慣れの分だけ有利になりうる。誕生月での組分けも厳密な無作為ではない。二つの検証は役割が違う。約 5 名のヘッドセット試用はどこでつまずくかを見るもので、結果は 1 人ずつ示し、平均は出さない。「どの表示がよいか」という統計的な結論は調査からしか出さないが、その調査も画像を読み取れるかを測るだけで、実際の操作は測れない。どちらもまだ始めていない。',
    closing: '枠が、撮りたいものを先に言葉にする。次は実際の街で、手で作れるか、表示が読めるかを確かめる。',
    otherWorks: '他の作品を見る',
  },
  en: {
    back: 'Back to works',
    eyebrow: 'MR photography / Gesture framing',
    title: 'FrameTrace',
    summary: 'Frame a view with both hands. The system turns it into an equivalent focal length and checks it against the lenses of the phone you carry: can this frame be shot natively, and should your hands open or close? After the shot, the spot, the frame, and the pose stay in place, so the next person can walk over, line up, and take the same view at another time.',
    role: 'Independent concept research, spatial UX, MR interaction, Quest 3 prototype, and web prototype · 2025–2026',
    statusLabel: 'Stage',
    status: 'Web prototype runs in the browser; no Quest 3 device test or user test yet',
    heroAlt: 'A two-hand frame at Odori Park, turned green on the 23 mm main camera',
    contents: 'Contents',
    ch: { concept: 'Context', research: 'Concept survey', gesture: 'Gesture framing', how: 'How it works', extend: 'Across time', prototype: 'Prototype & limits' },
    conceptTitle: 'At a place worth photographing, people often take one wide shot at the entrance and leave.',
    conceptCopy: 'People rarely try other positions, angles, compositions, or focal lengths, and cannot see where another photographer stood or how they posed. The picture is already in their head, yet the camera has to be raised first and zoomed bit by bit to match it.',
    insight: 'Say “this part” with your hands first; let the system tell you which lens to use and where to stand.',
    lineIntro: 'Three design threads:',
    line: [
      ['Gesture framing (core)', 'The two-hand frame is the viewfinder; no need to raise a phone first.'],
      ['Match the phone’s lenses', 'The frame becomes an equivalent focal length, checked against the chosen phone’s native lenses: a green light or a hint.'],
      ['Leave it for the next person', 'After the shot, the spot, frame, and pose remain for someone else to line up and re-take.'],
    ],
    researchTitle: 'What the survey suggests—not what it proves',
    researchCopy: 'The survey collected 106 responses to illustrated concepts. The primary analysis used 82 responses after excluding 24 responses with questionable answer quality. It helps set prototype priorities, but does not yet show real headset usability or behavior.',
    metrics: [['5.65/7', 'Overall concept', 'Positive first impression'], ['5.81/7', 'Private-photo revisit', 'Highest-rated idea'], ['28.0%', 'Public viewpoint recreation', 'Most often picked as first choice'], ['69.5%', 'Privacy concern', 'Largest barrier']],
    gestureScore: ['5.56/7', 'Gesture framing', 'Positive, but not the top-rated idea'],
    decision: 'The highest-rated idea (revisiting a private photo) and the most chosen one (recreating a public viewpoint) both start on site with the same question: where to stand, how wide to frame, and which lens to use. So this version builds gesture framing out as the entry point, and lets viewpoint recreation appear naturally after a shot. For the privacy concern, new traces are visible only to their owner by default.',
    gestureTitle: 'Frame it with your hands first, then decide which lens and where to stand.',
    gestureCopy: 'Similar viewfinder tools exist, but they mean carrying one more device or raising a phone first. Here the hands are the viewfinder. Unlike a viewfinder that names one generic focal length, this frame maps directly to the image quality of the phone in your pocket.',
    logicTitle: 'How the parts relate: everything starts from one hand frame',
    logic: {
      inTitle: 'Where the hands come from',
      inputs: [['Quest 3 headset', 'WebXR hand tracking, 25 joints per hand'], ['Phone / laptop camera', 'MediaPipe finds 21 points per hand'], ['Mouse / touch', 'Drag two corners; the hands are filled in']],
      inNote: 'All three become the same data: joints of both hands plus eye position and heading',
      solveTitle: 'Gesture solver (shared)',
      solveSummary: 'Every frame, the two hands are solved into the frame’s center, orientation, aspect and equivalent focal length. The steps are in 05, How it works.',
      solve: ['Are both hands L-shaped?', 'Two thumb webs set the diagonal', 'Face the frame to the gaze', 'Snap level and aspect', 'Compute the focal length'],
      frame: 'Frame',
      frameSub: 'Center · heading · size · distance · focal length · tilt, every frame',
      useTitle: 'One frame, three jobs',
      uses: [['Readout', 'Every frame', 'Checked against the phone’s lenses: within ±4% of native it turns green and snaps, within 15% it hints, otherwise it shows crop factor and remaining pixels'], ['Shutter', 'Hands still for 0.9 s', 'The frame’s corners cut the photo out of the camera image and rectify it; it re-arms only after the frame moves or resizes'], ['Trace', 'After the shot', 'Eye pose, frame, and photo are saved (private by default); a ring, dashed frame, and pose ghost appear on site for the next person to line up']],
    },
    lensTitle: 'Match the phone’s lenses',
    lensCopy: 'A phone has only a few fixed lenses; focal lengths in between are digital crops that lose pixels. Once a phone is chosen, the frame tells you which lens it needs and how much it crops. Near a native focal length it asks you to open or close your hands a little; on it, the frame turns green and snaps. Shown with the Xiaomi 17 Ultra (14 · 23 · 75–100 mm).',
    lensFigs: [['lens-crop', '① 33 mm: between two lenses—a 1.4× crop of the main camera, about 24 MP left.'], ['lens-near', '② 25 mm: just off the 23 mm main camera—“spread your hands a little”.'], ['lens-native', '③ 23 mm: exactly the main camera’s native focal length; the frame turns green and snaps.'], ['lens-tele', '④ 91 mm: inside the 75–100 mm optical zoom range, so also green.']],
    lensNote: 'Profiles for the Xiaomi 17 Ultra, Xiaomi 15 Ultra, iPhone 17 Pro, and a set of primes (24 · 35 · 50 · 85 mm) come from published specs; remaining pixels are estimated from nominal sensor resolution. The 14 mm ultra-wide is wider than any frame two arms can make, so it is only marked on the scale.',
    casesTitle: 'Two places in Sapporo',
    cases: [['case-tokeidai', 'Sapporo Clock Tower: hemmed in by office blocks, it can only be shot looking up from close by. Framing just the dial gives about 58 mm—a 2.5× crop, roughly 8 MP. For a sharper shot, close your hands toward the telephoto.'], ['case-susukino', 'Susukino crossing: framing the sign tower upright at night gives about 47 mm, a 2× crop. Darkness is exactly where hand tracking breaks most easily; this needs testing on site.']],
    figNote: 'Live interface of the web prototype; backgrounds are Unsplash photos (Tunafish, Da-shika, Chen Jack), and the hands are cut from my own concept storyboard (AI-generated) and composited.',
    howTitle: 'Six steps, matching the prototype’s actual algorithm',
    steps: [
      ['Recognize an L', 'Each hand is checked alone: index straight, thumb–index angle 38°–128°, other three fingers curled. The thumb web (midpoint of the thumb and index knuckles) is one corner of the frame.'],
      ['Two webs set the diagonal', 'One hand high, one low; the webs form the diagonal. Tilt is the average of four finger directions, so one shaky finger matters little.'],
      ['Face the frame to the gaze', 'The frame stands on the line from the eye to its center. Too close, too far, or at the edge of view does not count, so lowering the hands never triggers it. Tilt under 3° snaps level; aspect snaps to the nearest common ratio.'],
      ['Size and distance to focal length', 'Equivalent focal length = 43.27 × distance ÷ diagonal. At 35 cm from the eye, a 66 cm diagonal ≈ 23 mm and 16.6 cm ≈ 91 mm.'],
      ['Check it against the phone', 'Compare with the chosen phone’s native lenses: within ±4% the frame turns green and snaps; within 15% it suggests widening or narrowing your hands; otherwise it shows the crop factor and remaining pixels.'],
      ['Hold still, shoot, leave a trace', 'Using head pose, the frame’s corners are projected onto the camera image and the photo is cut out. The frame is stored relative to the eye, so anyone standing at the same eye position sees it reappear; eye height also tells whether the photographer stood or crouched.'],
    ],
    extendTitle: 'After the shot, the frame does not disappear.',
    extendCopy: 'Each photo carries the eye position and frame it was taken with. The next person sees a ring on the ground and a gold dashed frame, walks over, and lines up their own hand frame (a check mark above 80% match) to take the same view at another time. Beside each spot marker, a pose ghost of the earlier photographer also appears. It stores no image of anyone: a generic figure is drawn only from the eye position and frame the trace already holds. Eyes lower than about 1.15 m above the ground mean crouching, otherwise standing, and the figure’s height follows eye height. It hides when you come within 0.7 m and can be turned off in settings. In the survey 69.5% raised privacy concerns, hence a generic outline: it shows how the photo was taken, not who took it. The trade-off is that there are only two poses, standing and crouching; raised arms, lying low or turning sideways are not shown. This part runs in the emulator and has not been tried on a headset.',
    ghostCaption: 'Pose ghosts: the blue outline shows whether the earlier photographer stood or crouched, and the small frame beside it shows what they took. Positions and poses in this example are placed by hand.',
    directionsTitle: 'Design hypotheses from the survey',
    directions: [['Public path: recreate public viewpoints', 'Find, walk, align, and shoot as one path.'], ['Private path: revisit private photos', 'Kept apart from public traces, as personal memory only.'], ['Show where a viewpoint comes from', 'Tell users who left it, and when.'], ['More control', 'New traces are private; sharing is an explicit choice.']],
    directionNote: '“New traces are private” and “who left it, and when” are implemented in the web prototype. None of these has been tested with users yet.',
    experienceTitle: 'What the user does: discover, follow, align and shoot',
    experience: [['01 · Discover', 'See nearby photographers’ positions and directions in the scene.'], ['02 · Follow', 'Follow the suggested sequence to explore further angles and poses.'], ['03 · Align', 'Stand on the suggested spot, line up with the trace, and take your own shot.']],
    memoryTitle: 'Return to a private photo without turning it into public data.',
    memoryCopy: 'A personal or family photo remains visible only to its owner. When revisiting the place, the owner may choose to open the old frame and photograph the scene again.',
    memoryKicker: 'Private-memory path (behavior illustration, AI-generated; a camera stands in for the act of shooting)',
    prototypeTitle: 'What exists today, and what is still missing',
    mvpTitle: 'Quest 3 MVP (Unity)',
    mvp: ['Quest 3 hand framing', 'Composition stability, thirds, and level feedback', 'Focal-length and movement suggestions', 'Local Photo Trace saving', 'Pose Ghost experiments'],
    webTitle: 'Web prototype (Dec 2026)',
    web: ['One solver for three inputs: Quest 3 browser, camera, mouse or touch', 'Lens matching: green light, near hint, crop factor and remaining pixels', 'Auto shot after 0.9 s of stillness, cut out along the frame', 'Trace saving, line-up re-takes, then-and-now comparison, and pose ghosts'],
    webVerified: 'All of the above runs in a desktop browser and in a WebXR emulator.',
    tryIt: 'Try it in the browser',
    tryNote: 'Use “Simulation” on a computer. The Quest 3 browser can enter MR mode, but it has not been tested on the device yet.',
    openTitle: 'Not yet verified',
    open: ['How closely the frame from Quest 3 hand tracking fits real hands', 'Whether the passthrough camera image stays available in immersive mode, and how to calibrate camera-to-eye offset', 'Whether spatial anchors keep a trace in place the next day', 'Whether the ±4% green light flickers when hands shake', 'Replacing composited material with my own photographed hands and same-spot photos from different times'],
    validationTitle: 'How it will be tested',
    validationCopy: 'About 5 people will try it on Quest 3: can they make a frame without explanation, bring it to green, and find and line up a trace? Completion, false triggers, and interviews will be recorded. An online questionnaire will compare three displays—frame only, frame with focal length, frame with lens matching—by how often people correctly judge “can this be shot natively, and how should my hands move”. Neither has started yet. The questionnaire uses six scenes with known answers (Odori Park, the Clock Tower, Susukino; actual focal lengths 20–91 mm). Each image asks three things: can the phone take it without cropping; should the hands move apart, closer or stay; and how sure are you (1–5). Each person sees two images per display; three groups split by birth month rotate the scenes so every scene appears under all three displays. Displays are compared with a Friedman test and post-hoc Wilcoxon tests (Bonferroni-corrected), and a short quiz (which is narrower, 23 mm or 75 mm?) separates people who understand focal length from those who do not. The expectation: those who do not are close to guessing with the number alone and do clearly better with lens matching. Assuming a medium effect, about 34 people are needed; the target is around 50 responses. Displays always run from least to most information (frame → number → lens matching) so nobody learns the mapping from lens matching first, at the risk that the last display benefits from practice; grouping by birth month is not strict randomization. The two studies do different jobs: the headset trial with about 5 people looks for where people get stuck and reports each person separately, with no averages; any statistical claim about which display works better comes only from the questionnaire, which measures reading images, not real use.',
    closing: 'The frame says what you want to shoot first. Next is the real street: can people make it with their hands, and can they read it?',
    otherWorks: 'View other works',
  },
} as const

type Lang = keyof typeof copy

/** 两列小图（点开看大图），用于需要并排比较的界面截图 */
function Grid2({ items }: { items: { src: string; caption: string }[] }) {
  return (
    <div className="mt-8 grid gap-x-6 gap-y-8 sm:grid-cols-2">
      {items.map((f) => (
        <figure key={f.src} className="min-w-0">
          <a href={f.src} target="_blank" rel="noreferrer" className="block overflow-hidden rounded-[14px] no-underline ring-1 ring-black/[0.06] dark:ring-white/10">
            <img src={f.src} alt={f.caption} loading="lazy" decoding="async" className="block h-auto w-full" />
          </a>
          <figcaption className="mt-2.5 text-[13px] leading-6 text-[#656870] dark:text-[#74777F]">{f.caption}</figcaption>
        </figure>
      ))}
    </div>
  )
}

/** 逻辑关系图：桌面三栏，手机竖排 */
function LogicMap({ t }: { t: (typeof copy)[Lang]['logic'] }) {
  const arrow = <div aria-hidden="true" className="flex items-center justify-center py-2 font-mono text-[18px] text-[#886100] dark:text-[#A87A07] md:py-0">
    <span className="md:hidden">↓</span><span className="hidden md:inline">→</span></div>
  return (
    <div className="mt-6 grid items-stretch gap-0 md:grid-cols-[1fr_28px_1.05fr_28px_1.35fr]">
      <div className="grid content-start gap-2">
        <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-[#886100] dark:text-[#A87A07]">01 · {t.inTitle}</p>
        {t.inputs.map(([a, b]) => (
          <div key={a} className="rounded-[10px] border border-black/[0.1] bg-white/60 px-3.5 py-2.5 dark:border-white/10 dark:bg-white/5">
            <p className="text-[14px] font-semibold">{a}</p><p className="mt-0.5 text-[12.5px] leading-5 text-[#656870] dark:text-[#74777F]">{b}</p>
          </div>
        ))}
        <p className="rounded-[10px] border border-dashed border-black/[0.18] px-3.5 py-2.5 text-[12.5px] leading-5 text-[#3B3E46] dark:border-white/20 dark:text-neutral-300">{t.inNote}</p>
      </div>
      {arrow}
      <div className="grid content-start gap-2">
        <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-[#886100] dark:text-[#A87A07]">02 · {t.solveTitle}</p>
        <p className="rounded-[10px] border border-black/[0.1] bg-white/60 px-3.5 py-3 text-[13px] leading-6 dark:border-white/10 dark:bg-white/5">{t.solveSummary}</p>
        <div className="rounded-[10px] border-l-[6px] border-[#EEAF1C] bg-[#14161B] px-3.5 py-3 text-white">
          <p className="text-[16px] font-semibold text-[#EEAF1C]">{t.frame}</p>
          <p className="mt-1 text-[12.5px] leading-5 text-neutral-300">{t.frameSub}</p>
        </div>
      </div>
      {arrow}
      <div className="grid content-start gap-2">
        <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-[#886100] dark:text-[#A87A07]">03 · {t.useTitle}</p>
        {t.uses.map(([a, when, b], i) => (
          <div key={a} className={`rounded-[10px] border px-3.5 py-2.5 ${i === 2 ? 'border-[#EEAF1C]/70 bg-[#FFF8E3] dark:bg-[#EEAF1C]/10' : 'border-black/[0.1] bg-white/60 dark:border-white/10 dark:bg-white/5'}`}>
            <p className="text-[14px] font-semibold">{['A', 'B', 'C'][i]} · {a}<span className="ml-2 text-[12px] font-normal text-[#656870] dark:text-[#74777F]">{when}</span></p>
            <p className="mt-1 text-[12.5px] leading-5 text-[#3B3E46] dark:text-neutral-300">{b}</p>
          </div>
        ))}
      </div>
    </div>
  )
}

export default function FrameTraceCasePage() {
  const { language } = useLanguage()
  const lang = language as Lang
  const t = copy[lang]
  const en = lang === 'en'
  const v2 = (name: string) => `/works/frametrace/v2/${name}.${lang}.jpg`
  const market = frametraceMarket[lang]
  const chapters = (['concept', 'research', 'market', 'gesture', 'how', 'extend', 'prototype'] as const).map((id) => ({ id, title: id === 'market' ? market.title : t.ch[id] }))
  const n = (id: string) => no(chapters, id)
  const colon = en ? ': ' : '：'

  return (
    <main>
      <LongReadHeader back={t.back} eyebrow={t.eyebrow} title={t.title} lead={t.summary} meta={[[en ? 'Role & period' : lang === 'ja' ? '担当・期間' : '角色与时间', t.role], [t.statusLabel, t.status]]}
        guide={<ReadGuide lang={lang} links={[['research', t.ch.research], ['gesture', t.ch.gesture], ['prototype', t.ch.prototype]]} />}
        aside={<img src={v2('lens-native')} alt={t.heroAlt} className="w-full rounded-[16px] ring-1 ring-black/[0.06]" />} />

      <LongReadBody chapters={chapters} contentsLabel={t.contents} deps={[language]}>
        <Chapter id="concept" no={n('concept')} title={t.ch.concept}>
          <P lead>{t.conceptTitle}</P>
          <div className="mt-5"><P>{t.conceptCopy}</P></div>
          <div className="mt-8"><Quote>{t.insight}</Quote></div>
          <div className="mt-8"><P>{t.lineIntro}</P></div>
          <NumList items={t.line.map(([a, b]) => [a, b] as [string, string])} en={en} />
        </Chapter>

        <Chapter id="research" no={n('research')} title={t.ch.research}>
          <P lead>{t.researchTitle}</P>
          <div className="mt-5"><P>{t.researchCopy}</P></div>
          <Stats items={[t.metrics[0], t.metrics[1], t.gestureScore].map(([v, l, d]) => [v, l, d] as [string, string, string])} />
          <Stats items={t.metrics.slice(2).map(([v, l, d]) => [v, l, d] as [string, string, string])} />
          <div className="mt-6"><P>{t.decision}</P></div>
        </Chapter>

        <Chapter id="market" no={n('market')} title={market.title}>
          <MarketBlock m={market} lang={lang} />
        </Chapter>

        <Chapter id="gesture" no={n('gesture')} title={t.ch.gesture}>
          <P lead>{t.gestureTitle}</P>
          <div className="mt-5"><P>{t.gestureCopy}</P></div>
          <Sub>{t.logicTitle}</Sub>
          <LogicMap t={t.logic} />
          <Sub>{t.lensTitle}</Sub>
          <div className="mt-3"><P>{t.lensCopy}</P></div>
          <Grid2 items={t.lensFigs.map(([k, c]) => ({ src: v2(k), caption: c }))} />
          <p className="mt-4 max-w-[680px] text-[13px] leading-6 text-[#656870] dark:text-[#74777F]">{t.lensNote}</p>
          <Sub>{t.casesTitle}</Sub>
          <Figures items={t.cases.map(([k, c]) => ({ src: v2(k), alt: c, caption: c, wide: false }))} />
          <p className="mt-4 max-w-[680px] text-[13px] leading-6 text-[#656870] dark:text-[#74777F]">{t.figNote}</p>
        </Chapter>

        <Chapter id="how" no={n('how')} title={t.ch.how}>
          <P lead>{t.howTitle}</P>
          <ol className="mt-8 grid gap-x-6 gap-y-10 sm:grid-cols-2">
            {t.steps.map(([title, body], i) => (
              <li key={title} className="min-w-0">
                <a href={v2(`step-${i + 1}`)} target="_blank" rel="noreferrer" className="block overflow-hidden rounded-[14px] no-underline ring-1 ring-black/[0.06] dark:ring-white/10">
                  <img src={v2(`step-${i + 1}`)} alt={title} loading="lazy" className="block h-auto w-full" />
                </a>
                <p className="mt-3 text-[15px] font-semibold"><span className="mr-2 font-mono text-[13px] text-[#886100] dark:text-[#A87A07]">{i + 1}</span>{title}</p>
                <p className="mt-1 text-[14px] leading-[1.85] text-[#3B3E46] dark:text-neutral-300">{body}</p>
              </li>
            ))}
          </ol>
        </Chapter>

        <Chapter id="extend" no={n('extend')} title={t.ch.extend}>
          <P lead>{t.extendTitle}</P>
          <div className="mt-5"><P>{t.extendCopy}</P></div>
          <Figures items={[{ src: v2('ghost'), alt: t.ghostCaption, caption: t.ghostCaption }]} />
          <Sub>{t.directionsTitle}</Sub>
          <NumList items={t.directions.map(([a, b]) => [a, b] as [string, string])} en={en} />
          <p className="mt-4 max-w-[680px] text-[13px] leading-6 text-[#656870] dark:text-[#74777F]">{t.directionNote}</p>
          <Sub>{t.experienceTitle}</Sub>
          <Figures cols={3} items={journeyImages.map((src, i) => ({ src, alt: t.experience[i][0], caption: `${t.experience[i][0]}　${t.experience[i][1]}` }))} />
          <Sub>{t.memoryTitle}</Sub>
          <div className="mt-3"><P>{t.memoryCopy}</P></div>
          <Figures items={[{ src: privateMemory, alt: t.memoryTitle, caption: t.memoryKicker }]} />
        </Chapter>

        <Chapter id="prototype" no={n('prototype')} title={t.ch.prototype}>
          <P lead>{t.prototypeTitle}</P>
          <div className="grid gap-x-10 sm:grid-cols-2">
            <div><Sub>{t.mvpTitle}</Sub><Bullets items={[...t.mvp]} mark="✓" /></div>
            <div><Sub>{t.webTitle}</Sub><Bullets items={[...t.web]} mark="✓" /><p className="mt-3 text-[13px] leading-6 text-[#656870] dark:text-[#74777F]">{t.webVerified}</p></div>
          </div>
          <div className="mt-8 flex flex-wrap items-center gap-x-4 gap-y-2">
            <a href={`${demo}?lang=${language}`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 rounded-[12px] bg-[#14161B] px-4 py-2.5 text-[13px] font-semibold text-white no-underline transition hover:bg-[#A87A07] dark:bg-white dark:text-[#14161B]">{t.tryIt} ↗</a>
            <span className="max-w-[520px] text-[13px] leading-6 text-[#656870] dark:text-[#74777F]">{t.tryNote}</span>
          </div>
          <Sub>{t.openTitle}</Sub>
          <Bullets items={[...t.open]} mark="?" />
          <Sub>{t.validationTitle}</Sub>
          <div className="mt-3"><P>{t.validationCopy}</P></div>
          <div className="mt-10"><Quote>{t.closing}</Quote></div>
          <OtherWorks label={t.otherWorks} />
        </Chapter>
      </LongReadBody>
    </main>
  )
}
