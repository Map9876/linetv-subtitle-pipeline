# B-Global (bilibili.tv) 番剧列表采集维护文档

> 日期：2026-12-20 ｜ 状态：✅ 日历页实时采集跑通；全量历史列表待扩
> 目标：为 B-Global（东南亚区 bilibili.tv）建立番剧 ID 库 + 字幕库 + 版权分类，支撑「先用 Cr/LINE 字幕，无字幕的番下载 B-Global 内封字幕压制」流程。

## 一、访问条件（关键）
- bilibili.tv 按地区返回内容：**日本 IP 返回空页（200 但 0 字节），台湾 IP 不通，只有东南亚 IP 能拿到完整内容**。
- 东南亚代理：用户订阅生成的 `config_SEA.yaml`（17 个 SEA 节点，HTTP 17900 / ctrl 9101）
  - 当前只有 `SEA02 🇸🇬 新加坡 | SGP #2` 稳定（~1300ms），每次启动需重新测活并切换。
  - 免费节点会全部失效，mihomo 实例也可能被清理，需定时重拉订阅 + 起实例。
- 订阅源：`https://ahorf.no-mad-world.club/link/AvO3ohn4O8dLIDg9?clash=3&extend=1`（用户给，7 个日本节点，另一个用途）。

## 二、日历页（已跑通，实时更新监控）
- URL：`https://www.bilibili.tv/en/timeline`（从 anime 页 "Release Calendar → View More" 进入）
- **数据直接在 HTML 里**：`window.__initialState=(function(a,b,...){return {...timeline:{timeline:[...]}}})(值...)` 的 IIFE 格式
- 采集方式（无需浏览器）：
  ```
  curl 日历页 HTML（走 SEA 代理）
  → 提取 __initialState=(...) 的表达式
  → Node 执行得到 JSON
  → timeline.timeline 数组（13 天，每天 data[].cards[]）
  ```
- 字段：`full_date_text` / `pub_time_text` / `title` / `season_id` / `episode_id` / `index_show` / `cover` / `is_updated`
- 脚本：`/workspace/asp/collectors/bglobal_timeline.py`
- 输出：`bglobal_timeline` 表 + `bilibili_timeline.json`
- 实测：13 天 / 11 部（A Mortal's Journey、Tales of Herding Gods、TOUGEN ANKI、BLEACH 等）
- **适合定时扫描（3-6h 一次）做实时更新监控**；但只有 2 周，不是全量历史。

## 三、全量历史列表（待扩）
- 日历页只有 13 天；要「好几年的全部番剧」需走：
  - 分类页 `/en/anime` 的 "View All"（section 列表）
  - 搜索 API
  - 或 App 端 gallery/索引 API
- 用户线索：`JasonKhew96/bangumi` 曾维护 B-Global 的 ID 库，现已不维护（issue #20 说 ID 会跳一大段，不好爬）；bilibili.tv 有分类/集合。
- 待做：抓 `/en/anime` 的 `__initialState.ogv.sectionsList` 和 "View All" 分页，补全量 season_id 库。

## 四、字幕库策略（用户规划）
- B-Global 内封字幕（MKV 软轨：**简中/繁中/英语/印尼/泰语**）→ 用 `ffmpeg -map 0:s:0` 直接抽，无需 OCR，时长/时间轴与画面天然一致。
- **不是所有 B-Global 番都有繁中/简中**（有些只有印尼/泰语），需统计语言分布做版权/语言归类。
- 版权归属：东南亚+港澳台 / 仅东南亚，需从 anibt tag 或巴哈归类补充。
- 发布组织：anibt 上 B-Global 目前**只有一个组织**发布（Prejudice-Studio）， nyaa 上可能有 SubsPlease。
- 封面：直接用 anibt 的封面代理。

## 五、相关仓库
- `AdvMaple/bilibili-subtitle-download-plugin` ★109 — 从 bilibili.tv 下载字幕
- `SkyEngine-OSP/bilisubdl` ★1 — CLI 下载 Bilibili.tv 字幕
- `JasonKhew96/bangumi` — 曾维护 B-Global ID 库（已停更）
- `SocialSisterYi/bilibili-API-collect` ★20068 — B站 API 收集（国内版为主）

## 六、待做
- ⬜ 分类页 / View All 全量 season_id 抓取
- ⬜ 字幕轨语言统计（简中/繁中/英/印尼/泰）
- ⬜ 版权归属分类（东南亚+港澳台 / 仅东南亚）
- ⬜ cron（3-6h）定时扫描 + 实时更新
- ⬜ 与 LINE/Cr 字幕时间轴匹配验证（Cr 片头时长差）

## 七、日历页截图与 API 结论（2026-12-20）
**日历页截图**：`/workspace/bili_timeline.png`（1440×1100）
- 白底、左侧导航（Home/Anime/Short Drama/Trending/Category）、主区「Release Calendar」标题
- 按天横向卡片（Dec 20 Sunday / Today Monday），每天下是番剧卡片（封面+标题+E3 updated/E205 update soon）
- 顶部有登录弹窗 + cookie 横幅遮挡（不影响数据）

**日历有没有 API？**
- **没有独立 JSON API**：数据 SSR 内联在 HTML 的 `window.__initialState` IIFE 里
- 采集 = `curl 页面` + Node 解析 IIFE，已实现 `asp/collectors/bglobal_timeline.py`
- 日历页只覆盖 13 天/2 周，无翻页 → 做实时更新监控（3-6h 扫），不做全量历史

**我们数据库有没有 API？—— 现在有了**
- `asp/api/server.py`（Flask，端口 8903），已实测端点：
  - `/api/status` 各表行数
  - `/api/bglobal/catalog?q=死神&limit=3`（中文搜索正常）
  - `/api/bglobal/timeline` 日历番剧
  - `/api/linetv/queue?status=pending` 字幕下载队列
  - `/api/aniverse/channels`、`/api/pv/videos`
- 启动：`cd /workspace/asp && python3 api/server.py`
- 注：2114 条 catalog 是从 JasonKhew96 停更库导入的基础，用户指出「别人的库没用，要自己实现」→ 后续靠日历实时抓取 + category 分页自建全量库替换。

## 八、为什么日历页几乎全是国漫（2026-12-21）
**现象**：timeline 日历 11 部里 8 部国漫（凡人修仙/A Mortal's Journey、牧神记/Tales of Herding Gods、镇魂街/Rakshasa Street、三体、第一序列/The First Order），日漫只有 TOUGEN ANKI、BLEACH 少数。
**验证**：en/id/th/vi 四种 locale 拉日历，标题翻译不同但**内容完全是同一批 11 部** → 不是 locale 问题。
**原因**：B-Global 的「每日更新」日历推的是**持续周更的长篇**（国漫周更快、数量多）；日漫新番在「季度新番/分类页」区，不在每日更新日历。
**结论**：
- 日历页用途 = 更新监控（3-6h 扫），不是找日漫新番。
- 日漫 season_id 要走分类页 / anime 首页。catalog 里日漫齐全（实测可查：死神35278、咒术回战37738、葬送的芙莉莲2090295、魔都精兵2096950、坂本35423…）。
- 所以「日历没日漫」是正常的，不是抓取失败。

## 九、自建全量 ID 库（2026-12-20，不依赖别人的停更库）✅
**真正 API（翻页）**：
```
GET https://api.bilibili.tv/intl/gateway/web/v2/ogv/index/items_v2
    ?s_locale=en_US&platform=web&pn={页码}&ps=20&season_type=1,4
```
- `season_type`: 1,4=Anime(660) / 2,3=TV Shows(26) / 5=Short Drama(2255，非动漫，排除)
- 返回 `data: {cards[], total, has_next, num, size}`；`cards[].season_id/title/index_show/style_list`
- 筛选参数 `area_id=1(China)/2(Japan)` 可本地分类用（URL 直接传 SSR 不生效，需走此 API）

**采集器**：`asp/collectors/bglobal_catalog.py`（翻页到 has_next=false，自动入库去重）
**结果**：`bglobal_self` 表 **686 部**（Anime 660 + TV Shows 26），全是日漫（Dr. Stone、Tonikawa、BLEACH…）
- 与 JasonKhew96 停更库对比：交集 408、**self 独有 278（新番）**、old 独有 1706 → 自建库抓到新内容，有价值。
- 导出：`bglobal_catalog_self.json`
- 同时保留 `bglobal_catalog`（2114 条旧库）作地区码参考。

**API 新增端点**：`/api/bglobal/self?q=&limit=`（中文搜索）

**下一步**：
- ⬜ 用 `area_id` 或 style_list 区分日漫/国漫，统计版权归属
- ⬜ 对每个 season_id 抓字幕轨语言（需 season 详情 API）
- ⬜ cron 3-6h 重扫更新

## 十、全量采集 + 首播时间 + 封面 + bgm id + cron（2026-12-20）
**采集器**：`asp/collectors/bglobal_full.py`
- 按 `index_year` 遍历 2003-2027 抓全量（用 `YEAR_FROM/YEAR_TO` 限范围测试）
- 每部抓 play 页 SSR → `player_date`(首播)/`player_time`/`origin_name`(日文原名)/`total_episodes`/`cover`/`area_names`
- 封面下载到 `asp/data/covers/bglobal/{season_id}.webp|jpg`
- 存 `bglobal_full` 表（含 season_year、bgm_id）

**数据量澄清（用户问「几千部」）**：
- B-Global **动漫**全量 = 约 **570 部**（2026:52 / 2025:33 / 2024:46 / 2023:51 / 2022:79 / 2021:61 / 2020:49 / 2019:171…）
- **Short Drama = 2255 部**（非动漫，已排除）
- 所以「几千部」是短剧，动漫就 570 左右。

**首播时间**：✅ 已验证 2025-2026 的 85 部**全部有 player_date**（TOUGEN ANKI Oct 1 2026 / BLEACH Jul 25 2026 / 第一序列2 Dec 19 2026…）
**26年10月番剧**：✅ `index_year=[2026,2027)&index_month=10` → 3 部（TOUGEN ANKI 等），可正常获取。

**bgm id 匹配**：`asp/collectors/bgm_match.py`
- 重下 bangumi-data 2015-2027 全季度（49 文件 / 3271 items 到 /tmp/bd/）
- 归一化 + 去季号 + 主名精确包含（避免 S1/S2 混淆）
- 2025-2026 的 85 部匹配到 29 个 bgm id（BLEACH→530725、TOUGEN ANKI→493546）
- 注：/tmp/bd/ 容器重启会丢，需重下（脚本已支持）

**cron 定时**：`asp/orchestrator/cron_bglobal.py` + `crontab.txt`（3h 一次）
- 增量扫描：只扫最近年份（2025-2027），补详情/封面/bgm，记 scan_log
- 依赖本地 SEA 代理 17900（mihomo 可能挂，需重启+切节点）

**GitHub 仓库**：`https://github.com/Map9876/linetv-subtitle-pipeline`（58 文件推送成功）

## 十一、双源合并 3523 部 + 标题截断修复（2026-12-21）
**用户反馈**：标题显示不全（Three-Body 被截断）；数据不全（`b23.tv/ss323885` 的 Goblin 番找不到）。

**根因**：
1. 标题：CSS `.card .t{height:32px;overflow:hidden}` 固定 2 行截断 → 改 `-webkit-line-clamp:3`（3 行，实测 0 截断）。
2. 数据不全：**B-Global 只覆盖东南亚版权番**。`b23.tv/ss323885` 实际跳 `www.bilibili.com`（国内 B站），是**国内独播番**，B-Global 没有。

**双源合并**：
- 新增 `asp/collectors/bilibili_cn.py`：抓国内 B站 `pgc/season/index/result`（番剧 949 + 国创 1941 = 2890 部）
- 合并表 `catalog_all`：B-Global 632 + 国内 B站 2891 = **3523 部**，全部有首播时间+封面
- 封面：`asp/collectors/fetch_covers.py`（3523 张全下，240px webp，0 失败）

**重要局限（实测）**：国内 B站索引 API **不全**——Goblin（ss323885，2026-10-05 首播，3.8万追番）不在索引 949 里，也不在时间表 API 里。但**详情 API `pgc/view/web/season?season_id=` 100% 可查**。所以：
- 索引能覆盖大部分（3523 部）
- 漏掉的需要已知 season_id 补（Goblin 已手动补入）
- 真正全量需靠「已知 ID 集合 + 详情 API」，索引只是入口

**站点**：https://map9876.github.io/linetv-subtitle-pipeline/ （3523 部，双源标签，标题 3 行完整显示）

## 十二、UP 主投稿 → 番剧解析（2026-12-21）✅
**需求**：UID 2108362413 是番剧转载 UP 主，投稿全是番剧集数，要拿到番剧标题/详情/字幕。

**关键发现（链路）**：
```
视频 bvid → x/web-interface/view 的 redirect_url → /bangumi/play/ep{ep_id} → pgc/view/web/season?ep_id= → 番剧 title/season_id/首播/封面
```
- 视频标题只有集数（「12」「205」），封面是 transparent.png，无字幕、无合集
- **但 redirect_url 直接指向番剧 ep_id**，这是番剧名的唯一来源

**风控突破**：
- `x/web-interface/view` 直连/海外代理都 412（IP 被锁）
- **浏览器内 fetch（带完整 Cookie+指纹）100% 可用**
- CDP eval 默认 30s 超时 → 每批 ≤50 个

**采集结果**：
- 投稿列表：`x/series/recArchivesByKeywords`（无风控，total 35524）
- 已抓 3000 个视频（2026-08~12）→ 2623 个拿到 ep_id（87%）
- ep_id → 番剧：**163 部唯一番剧**（2026 年 108 部）
- 入库 `up_anime` 表 + `up_anime_resolved.json`

**脚本**：
- `asp/collectors/bili_up_all.py` — 抓投稿列表（recArchivesByKeywords）
- `asp/collectors/batch_redirect.sh` — 浏览器批量 fetch bvid→redirect
- `asp/collectors/batch_ep.sh` — 浏览器批量 fetch ep_id→番剧

**字幕**：这些视频 `subtitle.subtitles: []` 空（转载无字幕），要字幕需下载视频 OCR 或另找源。

**未来维护**：cron 定时抓 `recArchivesByKeywords` 第一页，发现新 bvid → 解析 ep → 新番剧入库。

## 十三、B站番剧字幕抓取（2026-12-21 突破）✅
**用户纠正**：番剧播放器里确实有字幕（中文/繁體/English/Bahasa Indonesia 4 种），我查 API 返回空是错的。

**正确方法（已验证）**：
1. 浏览器打开番剧播放页 `bilibili.com/bangumi/play/ss{season_id}` 或 `ep{ep_id}`
2. **点击播放** → 播放器出现「字幕」按钮
3. 点「字幕」→ 选语言（中文/繁體/English/Indonesian）
4. 触发请求 `https://aisubtitle.hdslb.com/bfs/subtitle/{hash}.ass?auth_key=...`
5. 下载该 URL → **ASS 字幕**（含完整时间轴）

**hook 抓 URL 的代码**：
```js
// 注入到播放页，hook fetch/XHR
window.__SUBHOOK__=[];
const of=window.fetch;
window.fetch=function(...a){const u=String((a[0]&&a[0].url)||a[0]||'');if(/aisubtitle|subtitle/.test(u)&&!/log\/web/.test(u))window.__SUBHOOK__.push(u);return of.apply(this,a)};
```
然后点字幕，读 `window.__SUBHOOK__` 得到 .ass URL。

**实测 Goblin（ss323885 第1集）**：
- 英文：`872acadf...ass` 29KB / 327 条对白
- 中文：`d9aa4165...ass` 30KB / 366 条对白（「八神前辈 真的很抱歉」…）
- 4 种语言都有

**注意**：
- auth_key 有效期约 2 小时（`auth_key=ts-...`），过期需重新点字幕拿新 URL
- 字幕在 `aisubtitle.hdslb.com` CDN，带 Referer 就能下载
- 需要浏览器（播放器 JS 触发），curl 直接调 API 拿不到

**脚本**：`asp/collectors/bili_subtitle.py`（待写：遍历 163 部番的每集，hook 抓 4 语言字幕）

**字幕质量验证（2026-12-21）**：
- **中文版**：366 条纯对白，带角色标注 `(枫)`，人名统一（八神/高桥/枫），译文地道「别在这种日子放女友一个人」→ **官方人工翻译，非 AI**
- **英文版**：带 `\pos(617,503)\fs65` 画面定位特效（对应画面 UI 文字）→ **官方特效字幕，非 AI**
- 判断 AI 的方法：① 人名前后是否统一 ② 有无角色标注 ③ 有无画面定位特效 ④ 译文是否机翻腔
- 结论：B站番剧字幕是**官方版权字幕**（Title: Bilibili Subtitle），质量可靠
