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
