# q — 需求与问答（原话落档，不漏）

> 用途：记录用户提的每一个需求/问题，后续逐条给结论或链接到对应 n 文档。
> 状态标记：✅ 已解决 / 🟡 部分 / ⬜ 待办。

## A. 核心目标
- ✅ **从 LINE TV / KKTV / CatchPlay 等台/港/日流媒体下载动画字幕（VTT）**。
- ✅ 例：`https://www.linetv.tw/drama/23526/eps/1?col_index=0&drama_id=23526&source=CHANNEL_HOME_BANNER&source_channel_id=2`（《FX戰士久留美》第1集）→ 要它的字幕直链。
- ✅ 部分站点需要**台湾 IP**；若知道字幕 API/直链，就**绕过前端直接取**。
- ✅ 维护十几个免费节点仓库里的**台湾节点**，用 **mihomo** 连接下载。
- ✅ 参考仓库：`https://github.com/wayneclub/Subtitle-Downloader`（支持 Apple TV+、CatchPlay、Crunchyroll、Disney+、friDay影音、HBO GO Asia、愛奇藝、iTunes、KKTV、LINE TV、meWATCH、MyVideo、NowE、NowPlayer、Viki、Viu、WeTV、YouTube 等）。
- ⬜ 从动漫花园(dmhy.org)/NYAA/anibt 下载**无字幕片源**（如 SubsPlease），再把字幕**压制进视频**。

## B. 已得到结论的问题
- ✅ **「下载这个番剧的字幕链接是什么？」**
  → 见 [n01](n01-逆向完整流程.md) / [n02](n02-API与字段详解.md)。实测得到签名直链，VTT 22904 bytes / 1268 行。
- ✅ **「能不能绕过网站前端直接拿字幕直链？」**
  → 能。直接调 `GET /api/part/v2/{drama_id}/eps/{ep}/part`，响应里 `sourceInfo.subtitles[].url` 即直链，无需登录、无需前端。
- ✅ **「KKTV 的 API？」**
  → KKTV 已于 **2026/01/01 终止服务**，并入 LINE TV；KKTV 字幕现在就是 LINE TV 的 v2 接口（直链域名都是 `theater-kktv.cdn.hinet.net`）。见 [n03](n03-KKTV停服与迁移.md)。
- ✅ **「台湾节点 + mihomo？」**
  → 已落地 `/workspace/tw-proxy/`，6 个订阅源，筛 TW 节点，端口 17895。见 [n04](n04-台湾节点与mihomo.md)。
- ✅ **「subplease 是什么？」**
  → 是 **SubsPlease**（英文 fansub 组），片源可从 dmhy/nyaa/anibt 搜。见 [n05](n05-片源与压制.md)。

## C. 待办 / 待调研（用户提出的大量方向）

### C1. 持续监控爬虫（runtime 爬虫）
- ⬜ LINE TV **全站番剧** + **更新时间** 监控。
- ⬜ `https://www.linetv.tw/channel/2`（動畫分类）全量抓取；是不是所有动漫都在这里？
- ⬜ 首页/番剧有没有「未来放送时间」？到点后每周爬？
- ⬜ `https://github.com/JasonKhew96/bangumi` —— 是否克隆这个仓库；它抓的是「隐藏的、刚更新但还没上架前端」的；是否要全站扫 id 建数据库。
- ⬜ 参考 `bangumi-data`（GitHub）统计上个季度番剧有多少能拿到 VTT。
- ⬜ 类似「图片墙/热力图」：30+ 个点代表 30+ 部动漫，绿色=有字幕，一眼看全。
- ⬜ 数据库维护：id → 是否番剧。

### C2. 多平台字幕
- ⬜ **CatchPlay** 也要获取。
- ⬜ `https://youranimes.tw/animes/6408/onair#streaming`（各平台统计）；`https://youranimes.tw/animes/6358/`。
- ⬜ 平台清单：Ani-One Asia / Ani-One 中文官方動畫頻道（羚邦 Medialink）、friDay影音、ofiii 歐飛、巴哈姆特動畫瘋、愛奇藝 iQIYI、Crunchyroll、Hami Video、LINE TV、LiTV、MyVideo、Viu、WeTV、YouTube。
- ⬜ 多平台可能**直接播放就有字幕、不需登录/会员**；木棉花(YouTube) 可能只有**内嵌**字幕，羚邦 Ani-One 才有外挂。
- ⬜ 用现有 LINE TV + 多源，把**上个季度所有番剧**都下一遍看全不全面。
- ⬜ iQIYI 例：`https://www.iq.com/album/冰劍的魔術師將要統一世界-第二季-2026-o9svmljpdh?lang=zh_tw`。

### C3. 压制 / 性能
- ⬜ **不是内封字幕，是压制(硬字幕)进视频**。
- ⬜ 找更高效的 Rust / C 视频压制库；目标是 **24 分钟视频 1 分钟内压好字幕**？多线程尽量快。
- ⬜ 参考 `https://github.com/zxz1994/FA-ASMR`（台本与音频对齐）—— 但我们需要**两个音频对齐**，要精准、要快，可用音频相似度。

### C4. 时长不一致 / 音频对齐
- ⬜ SubsPlease 片源来自 Crunchyroll，时长可能与台湾平台不同（片头长度不同）。
- ⬜ 假设台湾和美国版大多无删减、时长基本一致；少部分可能删减几秒。
- ⬜ 若不一致 → 音频匹配；前 10 分钟一致、第 10 分钟 0~3 秒不一致 → 需要**多段位移**调整（2~3 段）。
- ⬜ 方案待定，要多调研（论文 + 仓库）。

### C5. 版权方分类（木棉花 vs 羚邦）
- ⬜ 区分木棉花(Muse) / 羚邦(Medialink) 番剧。
- ⬜ 参考 `https://home.gamer.com.tw/artwork.php?sn=6360267`（有人每季度统计巴哈）。
- ⬜ 每季度爬 → 借 AI 归类登录。
- ⬜ 信息源：木棉花 Facebook/Instagram/YouTube 动态 `https://www.youtube.com/@MuseTW/posts`；羚邦同理。
- ⬜ 用 Facebook/Instagram RSS 或爬虫（避免封号）；YouTube 最方便，cron action 维护 README 顶部季度表。
- ⬜ 参考 `https://github.com/Map9876/baha-anime-calendar-chinese`（巴哈每季度发具体时间 23:50 才是真正可看时间）。
- ⬜ 每季度前一个月（现在 2026-12-20 → 插 2027 年 1 月季度）就开始发。
- ⬜ AI 分析每个 post，归类提取文件名、简化标题、生成简易 GitHub Pages。

### C6. youranimes / 动画资讯自动统计（PV/视觉图/声优/放送时间）
- ⬜ `https://youranimes.tw/animes/recent-updated` 这些信息到底怎么匹配到的？
- ⬜ 是标题翻译后匹配，还是关键词（ビジュアル/主视觉图、アニメ化/动画化、声優/声优、放送/放送時間、年月日）？例：`https://aniverse-mag.com/archives/419235`。
- ⬜ 官网 `/news` 路径抓最新新闻；不同站结构不同（如 `0001.html`）。
- ⬜ 官网无用信息多，怎么筛「声优 + 角色视觉图」这类重要新闻？
- ⬜ 接入 AI 智能分析（返回 bool / Agent SDK）；要求数据量足够多、真实去看。
- ⬜ 动漫官网 / PV 的 YouTube 账号库（东宝等版权商、新海诚等，约 70~100 个常发 PV 的频道）。
- ⬜ 去重：官网新闻 vs YouTube；YouTube 会发无关视频，怎么只推前导 PV / 动画化 PV（参考 B 站「番库计划」关键词筛选）。
- ⬜ 参考 B 站「番库计划」：特报 PV / 第一/二/最终 PV / 动画化决定。

### C7. 探索与文档
- ⬜ 用浏览器实际打开各站，**首页有什么**、各页面探索流程图、每个页面链接长什么样。
- ⬜ **截图**：安装中文字体（否则中文显示不出）；**手机版 UA，分辨率 1200x2664**。
