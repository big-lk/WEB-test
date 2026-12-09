import type { Market } from '../components/market-table'

/* 场景与同类做法（第 7 轮，2026-12-07）：FrameTrace 和札幌电车用独立长页，数据放这里。
   其余案例的 market 写在 portfolio-data.ts。来源均为公开资料，未实际试用。 */

type ByLang = { zh: Market; ja: Market; en: Market }

export const frametraceMarket: ByLang = {
  "zh": {
    "title": "场景与同类做法",
    "scene": "主场景：游客到了值得拍的地方，比如札幌市钟楼或大通公园，想拍出一张好照片，却不知道站在哪、框多大、用哪颗镜头。现在的办法是举起手机一点点变焦去试，或者出发前在社交平台、机位地图上搜“机位”，到了现场再对着别人的照片猜位置。卡在两处：脑子里的画面，要先举起手机、反复变焦才能核对；别人的好照片只给出大概地点，站位、眼睛高度和焦段都得自己猜。想要的结果：手一比，就知道这一框能不能用原生镜头拍下；走到别人的机位，能站到同一个点上拍。",
    "notDo": "影视前期的镜头规划；边走边看的路线导航；把私人旧照做成公共内容。",
    "task": "到了现场不用反复试拍、猜位置，就能找到想要那一框的站位、方向和镜头。",
    "columns": [
      "做法",
      "代表",
      "能做到的",
      "做不到的"
    ],
    "rows": [
      [
        "导演取景器 App",
        "Cadrage 等",
        "在手机上模拟各种专业相机和镜头的取景，可加画幅框、看太阳轨迹",
        "要先举起手机；面向影视前期，不对照你手里这台手机的原生焦段"
      ],
      [
        "机位地图",
        "Locationscout 等",
        "按坐标找拍摄点，附最佳时段、日出日落方向和拍摄建议",
        "给的是地点，没有当时的眼睛高度、朝向和取景框，到了现场还要自己对"
      ],
      [
        "社交平台的机位笔记",
        "小红书等（2024 年起有地图搜索）",
        "看到别人在附近拍的照片和文字说明，按地点找到笔记",
        "地点是景点或店铺一级；站位、高度、焦段只能靠文字和照片去猜"
      ],
      [
        "今昔复拍 App",
        "PastCam、ReShoot（2026）等",
        "把旧照片半透明叠在取景画面上，对齐后拍下“现在”；ReShoot 还能按 GPS 和朝向找回同一地点的旧照",
        "只到地点和朝向，没有眼睛高度和取景框；照片属于自己，不形成后来的人可以跟随的机位"
      ],
      [
        "手机 AI 构图",
        "华为 Pura 90 Pro Max（XMAGE 智拍、AI 姿势推荐）",
        "在当前位置自动变焦构图，用线框提示姿势",
        "要先举起手机；不告诉你该站到哪，也不把机位留给后来的人"
      ],
      [
        "头显开放相机画面",
        "Meta Quest 3 / 3S 的 Passthrough Camera API（2025 年起可上架）",
        "MR 应用可以读取头显前方的彩色画面",
        "只是底层能力，没有面向拍照取景的交互；Apple Vision Pro 的主摄像头画面只对企业应用开放"
      ],
      [
        "FrameTrace",
        "—",
        "双手比框换算焦距并对照手机镜头；拍下后留下眼位、框和姿势，后来的人对齐复拍",
        "还没有在真机和真实街道上测过"
      ]
    ],
    "ours": "FrameTrace",
    "gap": "取景器 App 回答“这一框长什么样”，机位地图回答“去哪拍”，复拍 App 回答“怎样和旧照对齐”。三件事分散在不同工具里，而且都要先举起手机。把双手当作取景器，再把框和眼位一起留在原地，在本次查到的公开资料里，这一段还没有现成的做法。",
    "risk": "手比的框比手机取景粗；戴头显出门拍照的人还很少，所以近期更现实的形态可能是手机摄像头版（Web 原型已支持）。机位留在现场，也带来隐私和人群聚集的问题，因此新痕迹默认只有自己可见。室外定位漂移、暗处手部追踪出错，也还没在实地测过。",
    "sources": [
      [
        "Cadrage Director’s Viewfinder（App Store）",
        "https://apps.apple.com/us/app/id793232740"
      ],
      [
        "Locationscout（App Store）",
        "https://apps.apple.com/us/app/id1474484447"
      ],
      [
        "人人都是产品经理：小红书推出地图功能（2024-03）",
        "https://www.woshipm.com/it/6003451.html"
      ],
      [
        "PastCam（App Store）",
        "https://apps.apple.com/us/app/pastcam/id1217068871"
      ],
      [
        "Meta for Developers：Passthrough Camera API（2025-04）",
        "https://developers.meta.com/horizon/blog/new-era-mixed-reality-passthrough-camera-api-machine-learning-computer-vision"
      ],
      [
        "ReShoot（App Store）",
        "https://apps.apple.com/app/id6761676222"
      ],
      [
        "爱范儿：华为 Pura 90 Pro Max 影像（2026-05）",
        "https://www.ifanr.com/1665732"
      ],
      [
        "Apple Developer：Accessing the main camera",
        "https://developer.apple.com/documentation/visionos/accessing-the-main-camera"
      ]
    ],
    "checked": "查阅于 2026-12-09；均为公开资料调研，未实际试用"
  },
  "ja": {
    "title": "場面と類似のやり方",
    "scene": "主な場面：札幌市時計台や大通公園のような撮りがいのある場所で、良い一枚を撮りたいが、どこに立ち、どれくらいの枠で、どのレンズを使えばよいか分からない。今はスマートフォンを構えて少しずつズームして試すか、出発前に SNS や撮影スポットの地図で「撮影スポット」を調べ、現地で他人の写真を見ながら位置を推測している。つまずくのは二か所。頭の中の画面を確かめるには、まずスマートフォンを構えてズームを繰り返さなければならない。他人の良い写真からは大まかな場所しか分からず、立ち位置、目の高さ、焦点距離は自分で推測するしかない。望む結果は、手で枠を作れば、その枠がネイティブのレンズで撮れるかがすぐ分かること。そして他人が撮った位置に行けば、同じ点に立って撮れること。",
    "notDo": "映像制作のプリプロダクションでのレンズ計画、歩きながら見る経路案内、個人の古い写真を公開コンテンツにすること。",
    "task": "現地で試し撮りや当て推量を繰り返さずに、撮りたい一枠の立ち位置・向き・レンズが分かる。",
    "columns": [
      "やり方",
      "例",
      "できること",
      "できないこと"
    ],
    "rows": [
      [
        "ディレクターズビューファインダーのアプリ",
        "Cadrage など",
        "各種のプロ用カメラとレンズの画角をスマートフォンで再現し、フレームラインや太陽の軌道も表示できる",
        "まずスマートフォンを構える必要がある。映像の準備向けで、手元のスマートフォンのネイティブ焦点距離とは照合しない"
      ],
      [
        "撮影スポットの地図",
        "Locationscout など",
        "座標で撮影地点を探せ、適した時間帯、日の出・日の入りの方向、撮影のこつも分かる",
        "分かるのは場所だけで、撮影時の目の高さ、向き、枠はない。現地で自分で合わせる必要がある"
      ],
      [
        "SNS の撮影スポット投稿",
        "小紅書（RED）など（2024 年から地図検索あり）",
        "近くで撮られた写真と説明を見られ、場所から投稿を探せる",
        "場所は観光地や店の単位。立ち位置、高さ、焦点距離は文章と写真から推測するしかない"
      ],
      [
        "今昔の撮り直しアプリ",
        "PastCam、ReShoot（2026）など",
        "古い写真を半透明で画面に重ね、合わせて「今」を撮る。ReShoot は GPS と向きで同じ場所の古い写真を探せる",
        "分かるのは場所と向きまでで、目の高さや枠はない。写真は自分のもので、後から来た人がたどれる撮影位置にはならない"
      ],
      [
        "スマホの AI 構図補助",
        "ファーウェイ Pura 90 Pro Max（XMAGE 智拍、AI ポーズ提案）",
        "その場で自動ズームして構図を整え、線でポーズを示す",
        "まずスマホを構える必要がある。どこに立つかは示さず、撮影位置を後の人に残すこともない"
      ],
      [
        "ヘッドセットのカメラ映像の開放",
        "Meta Quest 3 / 3S の Passthrough Camera API（2025 年からストア公開可）",
        "MR アプリがヘッドセット前方のカラー映像を読める",
        "基盤となる機能で、撮影の構図づくりのための操作はない。Apple Vision Pro のメインカメラ映像は企業向けアプリにしか開放されていない"
      ],
      [
        "FrameTrace",
        "—",
        "両手の枠を焦点距離に換算してスマートフォンのレンズと照合し、撮影後は目の位置・枠・姿勢を残して、後の人が合わせて撮り直せる",
        "実機と実際の街ではまだ試していない"
      ]
    ],
    "ours": "FrameTrace",
    "gap": "ビューファインダーのアプリは「この枠がどう写るか」、撮影スポットの地図は「どこで撮るか」、撮り直しアプリは「古い写真とどう合わせるか」に答える。三つは別々の道具に分かれていて、どれもまずスマートフォンを構える必要がある。両手をファインダーにし、枠と目の位置を一緒に現地に残すやり方は、今回調べた公開資料の範囲では見当たらなかった。",
    "risk": "手で作る枠はスマートフォンの画面より粗い。ヘッドセットを着けて撮影に出かける人はまだ少ないので、当面はスマートフォンのカメラで使う形（Web 試作で対応済み）の方が現実的かもしれない。撮影位置を現地に残すと、プライバシーや人の集中の問題も生じるため、新しいトレースは既定で本人だけに表示する。屋外での位置のずれや、暗い場所での手の追跡の誤りも、まだ現地で試していない。",
    "sources": [
      [
        "Cadrage Director’s Viewfinder（App Store）",
        "https://apps.apple.com/us/app/id793232740"
      ],
      [
        "Locationscout（App Store）",
        "https://apps.apple.com/us/app/id1474484447"
      ],
      [
        "人人都是产品经理：小紅書の地図機能（中国語、2024年3月）",
        "https://www.woshipm.com/it/6003451.html"
      ],
      [
        "PastCam（App Store）",
        "https://apps.apple.com/us/app/pastcam/id1217068871"
      ],
      [
        "Meta for Developers：Passthrough Camera API（2025-04）",
        "https://developers.meta.com/horizon/blog/new-era-mixed-reality-passthrough-camera-api-machine-learning-computer-vision"
      ],
      [
        "ReShoot（App Store）",
        "https://apps.apple.com/app/id6761676222"
      ],
      [
        "爱范儿：ファーウェイ Pura 90 Pro Max の撮影機能（中国語、2026-05）",
        "https://www.ifanr.com/1665732"
      ],
      [
        "Apple Developer：Accessing the main camera",
        "https://developer.apple.com/documentation/visionos/accessing-the-main-camera"
      ]
    ],
    "checked": "2026-12-09 確認。いずれも公開資料による調査で、実際には使っていない"
  },
  "en": {
    "title": "Use case and alternatives",
    "scene": "Main scenario: at a place worth photographing, such as the Sapporo Clock Tower or Odori Park, a visitor wants a good shot but does not know where to stand, how wide to frame, or which lens to use. Today they raise the phone and zoom bit by bit, or search social media and photo-spot maps before the trip, then guess the position on site from someone else’s photo. Two things get in the way: checking the picture in their head means raising the phone and zooming again and again; and a good photo by someone else gives only a rough location, so the standing point, eye height and focal length are left to guesswork. What they want: frame with their hands and know at once whether a native lens can take it; walk to someone else’s spot and stand exactly where they stood.",
    "notDo": "Lens planning for film pre-production; turn-by-turn navigation while walking; turning private old photos into public content.",
    "task": "On site, find the standing point, direction and lens for the frame you want, without repeated test shots or guessing.",
    "columns": [
      "Approach",
      "Example",
      "What it does",
      "What it cannot do"
    ],
    "rows": [
      [
        "Director’s viewfinder apps",
        "Cadrage and others",
        "Simulates the framing of professional camera and lens combinations on a phone, with framelines and the sun’s path",
        "You still raise the phone first; built for film prep, it does not check against the native lenses of the phone in your hand"
      ],
      [
        "Photo-spot maps",
        "Locationscout and others",
        "Finds spots by coordinates, with best times, sunrise and sunset directions and tips",
        "Gives a place, not the eye height, direction or frame of the original shot; you still line it up yourself"
      ],
      [
        "Photo-spot posts on social media",
        "Xiaohongshu (RED) and others (map search since 2024)",
        "See photos taken nearby with notes, and find posts by place",
        "Places are at landmark or shop level; standing point, height and focal length are left to text and guesswork"
      ],
      [
        "Then-and-now rephotography apps",
        "PastCam, ReShoot (2026) and others",
        "Overlay an old photo semi-transparently and line up to shoot “now”; ReShoot can also find old photos of the same spot by GPS and heading",
        "Only location and heading, no eye height or frame; the photos stay personal and never become a spot others can follow"
      ],
      [
        "Phone AI composition",
        "Huawei Pura 90 Pro Max (XMAGE auto-composition, AI pose suggestions)",
        "Auto-zooms and frames from where you stand; outlines a pose",
        "You still raise the phone first; it does not say where to stand or leave the spot for the next person"
      ],
      [
        "Headset camera access",
        "Meta Quest 3 / 3S Passthrough Camera API (publishable on the store since 2025)",
        "Mixed-reality apps can read the color camera view in front of the headset",
        "A platform capability, with no interaction designed for framing a photo; Apple Vision Pro’s main-camera feed is open only to enterprise apps"
      ],
      [
        "FrameTrace",
        "—",
        "Turns a two-handed frame into a focal length matched to the phone’s lenses; after the shot, leaves the eye position, frame and pose so the next person can line up",
        "Not yet tested on the headset or on a real street"
      ]
    ],
    "ours": "FrameTrace",
    "gap": "Viewfinder apps answer “what will this frame look like”, photo-spot maps answer “where to shoot”, rephotography apps answer “how to match an old photo”. The three live in separate tools, and all of them start with raising the phone. I found no public example that uses the hands as the viewfinder and leaves the frame and eye position on site.",
    "risk": "A hand-made frame is coarser than a phone screen, and few people wear a headset out to take photos, so a phone-camera version (already supported in the web prototype) may be the realistic near-term form. Leaving shooting spots on site also raises privacy and crowding issues, so new traces are visible only to their owner by default. Position drift outdoors and hand-tracking errors in low light have not been tested on site either.",
    "sources": [
      [
        "Cadrage Director’s Viewfinder (App Store)",
        "https://apps.apple.com/us/app/id793232740"
      ],
      [
        "Locationscout (App Store)",
        "https://apps.apple.com/us/app/id1474484447"
      ],
      [
        "Woshipm: Xiaohongshu launches map search (Chinese, Mar 2024)",
        "https://www.woshipm.com/it/6003451.html"
      ],
      [
        "PastCam (App Store)",
        "https://apps.apple.com/us/app/pastcam/id1217068871"
      ],
      [
        "Meta for Developers: Passthrough Camera API (2025-04)",
        "https://developers.meta.com/horizon/blog/new-era-mixed-reality-passthrough-camera-api-machine-learning-computer-vision"
      ],
      [
        "ReShoot (App Store)",
        "https://apps.apple.com/app/id6761676222"
      ],
      [
        "ifanr: Huawei Pura 90 Pro Max imaging (Chinese, 2026-05)",
        "https://www.ifanr.com/1665732"
      ],
      [
        "Apple Developer: Accessing the main camera",
        "https://developer.apple.com/documentation/visionos/accessing-the-main-camera"
      ]
    ],
    "checked": "checked 2026-12-09; researched from public sources, not used hands-on"
  }
}

export const tramMarket: ByLang = {
  "zh": {
    "title": "广告主的处境与同类做法",
    "scene": "这件事有两方。企业一方：看不到自家广告放到新车上会是什么样，于是更倾向投旧车，或者不投（见上文）。路人一方：车身广告在街上一闪而过，很少有人停下来看，更少有人拍下来。",
    "notDo": "车内广告和站台广告的设计；投放价格与排期。",
    "task": "企业：看清自家的故事放到新车上是什么样，判断值不值得投。路人：在街上认出这家企业，并愿意多看一眼。",
    "columns": [
      "做法",
      "先例",
      "做到的",
      "没有回答的"
    ],
    "rows": [
      [
        "单车车身全面广告",
        "札幌市电等各地路面电车的常规做法；在札幌，全面广告要先经市里的广告顾问对设计和色彩提意见",
        "在一辆车上大面积展示一家企业",
        "新车可画的面积小，企业缺少可以参考的案例"
      ],
      [
        "为新车办单色涂装比赛",
        "公社：Sirius 单色涂装比赛（2025，分企业广告和面向一般公众两类）",
        "公开展示新车上能做出什么效果；企业部门最优秀作品以留寿都的一家酒店为题，在一辆 Sirius 上运行一年；一般部门只能用灰阶、只画在车身黑色部分",
        "一次只有一件企业作品落到一辆车上，一般部门的获奖作品只作为车内海报展出；其他企业仍要自己代入"
      ],
      [
        "两辆车互换涂装的联名",
        "JR 西日本 227 系 × 广岛电铁 5100 形（2024 年 9 月起运行）",
        "两辆车一起成为话题，吸引人拍照",
        "两家交通企业的联名，没有落到某一家广告主自己的故事上"
      ],
      [
        "新旧车配对（本作）",
        "—",
        "旧车讲企业的来处，新车讲它的下一步；为每家受邀企业画自己的方案",
        "路人的注意力和企业的投放意愿还没有测量"
      ]
    ],
    "ours": "新旧车配对（本作）",
    "gap": "公社在推新车广告，但比赛每次只有一件企业作品落到一辆车上，一般部门的获奖作品只在车内展出，其他企业仍没有为自己画的方案；双车联名有话题，但讲的不是广告主自己的故事。用两代车分担一家企业的“来处与下一步”，并先为每家企业画好方案再问投放意愿，在本次查到的公开资料里还没有先例。",
    "risk": "两辆车同时投放，成本高于单车；两辆车不一定同时出现在同一处，故事可能只被看到一半，所以每辆车单独看也要成立。路人和企业两方面的效果都还没有调查。",
    "sources": [
      [
        "札幌市：車体利用広告",
        "https://www.city.sapporo.jp/s080/12384.html"
      ],
      [
        "北海道新聞：シリウスのモノクロラッピングコンテスト（2025-08）",
        "https://www.hokkaido-np.co.jp/article/1205205/"
      ],
      [
        "東洋経済：JR西日本×広島電鉄 ラッピングコラボ（2025-03）",
        "https://toyokeizai.net/articles/-/861651"
      ],
      [
        "JDN：低床車両モノクロラッピングコンテスト（一般向け、2025）",
        "https://compe.japandesign.ne.jp/stsp-train-wrapping-2025/"
      ],
      [
        "北海道新聞：一般部門の受賞作をギャラリー電車で展示（2026-02）",
        "https://www.hokkaido-np.co.jp/article/1277651/"
      ]
    ],
    "checked": "查阅于 2026-12-09；三篇报道正文为付费内容，只核对了公开部分"
  },
  "ja": {
    "title": "広告主の状況と類似の取り組み",
    "scene": "関わるのは二者。企業の側：自社の広告が新型車に載るとどう見えるかを想像できず、旧型車を選ぶか、出稿を見送りがちになる（前述）。通行人の側：車体広告は街を一瞬で通り過ぎ、立ち止まって見る人は少なく、撮る人はさらに少ない。",
    "notDo": "車内広告や停留場の広告のデザイン、出稿料金と期間。",
    "task": "企業：自社の物語が新型車に載るとどうなるかを見て、出稿の価値を判断する。通行人：街でその企業に気づき、もう少し見ていたくなる。",
    "columns": [
      "取り組み",
      "先例",
      "できたこと",
      "答えていないこと"
    ],
    "rows": [
      [
        "一両の車体全面広告",
        "札幌市電など各地の路面電車で一般的な方法。札幌では全面広告の事前協議で、札幌市広告アドバイザーがデザインや色彩について意見を述べる",
        "一両で一つの企業を大きく見せる",
        "新型車は描ける面積が小さく、企業が参考にできる事例が少ない"
      ],
      [
        "新型車のモノクロラッピングコンテスト",
        "公社：低床車両シリウスのモノクロラッピングコンテスト（2025、企業広告向けと一般向け）",
        "新型車でどんな表現ができるかを広く見せる。企業部門の最優秀作品は留寿都のホテルを題材にし、シリウス一両で1年間走る。一般部門はグレースケールのみ、車体の黒い部分だけに描く",
        "車体に載る企業作品は一度に1作品・一両だけで、一般部門の受賞作は車内ポスターとして展示される。ほかの企業は自社に置き換えて考える必要がある"
      ],
      [
        "二両でデザインを交換するコラボ",
        "JR西日本227系 × 広島電鉄5100形（2024年9月から運行）",
        "二両がそろって話題になり、撮影を誘う",
        "交通事業者どうしのコラボで、特定の広告主の物語にはつながっていない"
      ],
      [
        "新旧二両の組み合わせ（本提案）",
        "—",
        "旧型車で企業の歩みを、新型車でこれからを描く。調査対象の企業ごとに、その企業の案を描いた",
        "通行人の注目と企業の出稿意向はまだ測っていない"
      ]
    ],
    "ours": "新旧二両の組み合わせ（本提案）",
    "gap": "公社は新型車の広告を広めようとしているが、コンテストで車体に載る企業作品は一度に1作品だけ、一般部門は車内展示にとどまり、ほかの企業には自社向けの案がない。二両のコラボは話題になるが、広告主自身の物語ではない。二世代の車両で一つの企業の「歩みとこれから」を分けて描き、企業ごとの案を先に描いてから出稿の意向を尋ねる例は、今回調べた公開資料の中では見当たらなかった。",
    "risk": "二両同時の出稿は一両より費用がかかる。二両が同じ時に同じ場所に現れるとは限らず、物語の半分しか見られないこともあるので、一両だけで見ても成り立つ必要がある。通行人と企業のどちらの効果もまだ調べていない。",
    "sources": [
      [
        "札幌市：車体利用広告",
        "https://www.city.sapporo.jp/s080/12384.html"
      ],
      [
        "北海道新聞：シリウスのモノクロラッピングコンテスト（2025-08）",
        "https://www.hokkaido-np.co.jp/article/1205205/"
      ],
      [
        "東洋経済：JR西日本×広島電鉄 ラッピングコラボ（2025-03）",
        "https://toyokeizai.net/articles/-/861651"
      ],
      [
        "JDN：低床車両モノクロラッピングコンテスト（一般向け、2025）",
        "https://compe.japandesign.ne.jp/stsp-train-wrapping-2025/"
      ],
      [
        "北海道新聞：一般部門の受賞作をギャラリー電車で展示（2026-02）",
        "https://www.hokkaido-np.co.jp/article/1277651/"
      ]
    ],
    "checked": "2026-12-09 確認。記事3本は本文が有料のため、公開部分のみ確認"
  },
  "en": {
    "title": "The advertiser’s situation and alternatives",
    "scene": "Two parties are involved. The company cannot picture its own ad on the new car, so it leans towards the older cars or does not advertise at all (see above). The passer-by sees a body ad flash past; few stop to look, and fewer take a photo.",
    "notDo": "Design of in-car or stop advertising; ad prices and scheduling.",
    "task": "Company: see what its own story looks like on the new car and judge whether it is worth buying. Passer-by: recognise the company on the street and want a second look.",
    "columns": [
      "Approach",
      "Precedent",
      "What it achieves",
      "What it leaves open"
    ],
    "rows": [
      [
        "Single-car full wrap",
        "Standard on Sapporo and other Japanese streetcars; in Sapporo, the city’s advertising advisers (札幌市広告アドバイザー) comment on design and colour during the prior consultation for a full wrap",
        "Shows one company large on one car",
        "Little usable area on the new car, and few examples for companies to go by"
      ],
      [
        "Monochrome wrap contests for the new car",
        "Sapporo-shi Kotsu Jigyo Shinko Kosha: Sirius monochrome wrap contests (2025; one for corporate ads and one for the general public)",
        "Shows publicly what is possible on the new car; the corporate winner, themed on a hotel in Rusutsu, runs on one Sirius car for a year; general entries may use only greyscale, on the black areas of the body",
        "Only one corporate entry reaches one car at a time, and general-division winners are shown only as posters inside the car; other companies still have to imagine their own"
      ],
      [
        "Two vehicles swapping liveries",
        "JR West 227 series × Hiroshima Electric Railway 5100 (running since September 2024)",
        "The pair becomes news and invites photos",
        "A tie-up between two transport operators that never reaches any one advertiser’s own story"
      ],
      [
        "Old–new pairing (this project)",
        "—",
        "The old car tells where the company comes from, the new car what it will do next; a proposal drawn for each invited company",
        "Passer-by attention and companies’ willingness to buy are not yet measured"
      ]
    ],
    "ours": "Old–new pairing (this project)",
    "gap": "The Kosha is promoting ads on the new car, but each contest puts only one corporate entry on one car and general entries stay inside as posters, so other companies still have no proposal drawn for them; vehicle-pair collaborations get attention but do not tell an advertiser’s own story. Splitting one company’s past and next step across two generations of cars, and drawing each company’s proposal before asking whether it would buy, had no precedent in the public sources found for this review.",
    "risk": "Two cars cost more than one, and they will not always appear together, so a viewer may see only half the story; each car has to work on its own. Neither the passer-by nor the company side has been surveyed yet.",
    "sources": [
      [
        "City of Sapporo: vehicle-body advertising rules (札幌市「車体利用広告」)",
        "https://www.city.sapporo.jp/s080/12384.html"
      ],
      [
        "Hokkaido Shimbun: Sirius monochrome wrap contest (Aug 2025)",
        "https://www.hokkaido-np.co.jp/article/1205205/"
      ],
      [
        "Toyo Keizai: JR West × Hiroshima Electric Railway wrap swap (Mar 2025)",
        "https://toyokeizai.net/articles/-/861651"
      ],
      [
        "JDN: monochrome wrap contest for the low-floor car, general public (2025)",
        "https://compe.japandesign.ne.jp/stsp-train-wrapping-2025/"
      ],
      [
        "Hokkaido Shimbun: general-public winners shown on a gallery streetcar (Feb 2026)",
        "https://www.hokkaido-np.co.jp/article/1277651/"
      ]
    ],
    "checked": "sources are in Japanese; checked 2026-12-09; three of the articles are paywalled, so only their public parts were checked"
  }
}

