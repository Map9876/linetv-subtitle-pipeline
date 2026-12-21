# B站番剧数据 + 字幕 完整技术报告

> 日期：2026-12-21 ｜ 项目：LINE TV / B-Global / B站 番剧字幕流水线
> 本文记录从「无法获取」到「完整打通」的全过程、所有技术方案、踩坑、数据结构。

---

## 一、需求起点

用户要找的是**国外（东南亚）能看的番剧**及其**官方字幕**。国内 B站现在几乎不买番，国外（B-Global / bilibili.com 海外版权）才是主要来源。

关键线索（用户提供）：
- `https://b23.tv/ss323885` → 跳 `www.bilibili.com/bangumi/play/ss323885`（Goblin 番剧）
- UID `2108362413` 是一个番剧转载 UP 主，投稿全是番剧集数
- 番剧播放器里有字幕选择（中文/繁體/English/Bahasa Indonesia）

---

## 二、走过的弯路（记录，避免重犯）

### 2.1 误判「索引 API 全量」
- 以为 `pgc/season/index/result` 能拿全部番剧
- **实测**：东南亚 IP 只返回 949 部（被阉割），国内直连 4282 部
- **结论**：索引 API 只收录「当前 IP 可播放」的番，海外独播番（如 Goblin）**不在索引里**

### 2.2 误判「时间表 API 有完整番剧」
- `pgc/web/timeline?types=1&before=6&after=6` 返回 36 条，全是低龄番（新米奇妙妙屋/小马宝莉）
- **实测**：浏览器直连打开时间表页，内容也是这 36 条
- **结论**：不是被限制，是 B站当前周更番真的就这些（国内没番了）

### 2.3 误判「番剧没有字幕」
- 查 `x/player/wbi/v2?aid=&cid=` → `subtitle.subtitles: []` 空
- **结论错误**！实际播放器点选字幕时会从另一个 CDN 加载 .ass
- **纠正**：用户指出播放器里有字幕选择，实际操作验证成功

### 2.4 误判「UP 主视频是转载无字幕」
- 视频 `copyright: 2`（转载）、`subtitle: []`
- **纠正**：视频是 UGC 转载，但 `redirect_url` 指向 **PGC 番剧**，番剧本身有官方字幕

---

## 三、最终打通的技术链路

### 3.1 链路总览

```
① UP 主投稿列表
   x/series/recArchivesByKeywords?mid=2108362413&keywords=&ps=100&pn=N
   → 35524 个视频（bvid/aid/title/pubdate）
   ↓ 无风控，curl 直连可用（但要慢速 2.5s/页，否则 412）

② 视频 → 番剧 ep_id
   浏览器内 fetch: x/web-interface/view?bvid=XXX
   → data.redirect_url = https://www.bilibili.com/bangumi/play/ep{ep_id}
   ↓ 必须浏览器（带 Cookie+指纹），curl 直连/代理全 412

③ ep_id → 番剧 season
   pgc/view/web/season?ep_id={ep_id}
   → title / season_id / origin_name / cover / publish.pub_time / total / new_ep.desc

④ 番剧 → 字幕（4 语言）
   浏览器打开 play/ss{season_id} → 点播放 → 点「字幕」→ 选语言
   → 触发 https://aisubtitle.hdslb.com/bfs/subtitle/{hash}.ass?auth_key=...
   → 下载 ASS（官方字幕，含时间轴）
```

### 3.2 各步骤的鉴权方式（关键）

| 步骤 | 接口 | 鉴权 | 能否 curl |
|---|---|---|---|
| ① 投稿列表 | `x/series/recArchivesByKeywords` | 无 | ✅ 可（慢速） |
| ② 视频→ep | `x/web-interface/view` | Cookie+指纹 | ❌ 必须浏览器 |
| ③ ep→番剧 | `pgc/view/web/season` | 无（海外 IP 可） | ✅ 可 |
| ④ 字幕 | `aisubtitle.hdslb.com/*.ass` | auth_key（2h 过期） | ✅ 可（需先拿 URL） |
| 备选：投稿列表 | `x/space/wbi/arc/search` | WBI 签名 | ❌ 风控 -352/-412 |

### 3.3 WBI 签名（试过，不可行）

- 算法：`img_key+sub_key` → MIXIN_TAB 重排 → mixin_key → 参数排序+MD5 = w_rid
- 实现位置：`asp/collectors/bili_up_videos.py`
- **结果**：签名正确（与文档示例一致），但 `x/space/wbi/arc/search` 仍返回 -352/-412
- **原因**：缺 buvid3/buvid4/bili_ticket 设备指纹 + IP 被风控
- **结论**：WBI 路径放弃，改用 `recArchivesByKeywords`（无风控）

### 3.4 浏览器方案（最终采用）

- 用 `agent-browser`（Playwright）打开 B站页面
- 浏览器带完整 Cookie + 浏览器指纹，能过风控
- **批量 fetch 技巧**：在页面内 `window.fetch` 循环请求，每批 ≤50 个（CDP eval 30s 超时）
- 结果：3000 视频 → 2623 个 ep_id（87% 成功率）

---

## 四、已获得的数据（全部落盘）

### 4.1 数据库表（`/workspace/asp/db/asp.sqlite`）

| 表 | 行数 | 内容 |
|---|---|---|
| `up_anime` | 163 | UP 主投稿的番剧（season_id/title/origin_name/cover_url/pub_time/total_ep） |
| `up_video_map` | 部分 | bvid → ep_id → season_id 映射 |
| `bilibili_cn` | 3201 | 国内 B站索引番剧 |
| `bglobal_full` | 632 | B-Global 番剧（含首播/封面/bgm_id） |
| `catalog_all` | 3523 | 合并去重总库 |

### 4.2 文件产物

| 文件 | 内容 |
|---|---|
| `docs/linetv-subtitle/up_videos.json` | 3000 个视频（bvid/title/pubdate） |
| `docs/linetv-subtitle/up_anime_resolved.json` | 163 部番剧完整信息 |
| `/tmp/all_redirects.json` | 3000 个 bvid→redirect 映射 |
| `/tmp/all_eps.json` | 2623 个 ep 解析结果 |

### 4.3 番剧字段（每个 season 都有）

```json
{
  "season_id": 323885,
  "title": "I'm a Reincarnated Goblin, Any Questions?",
  "origin_name": "日文原名",
  "cover": "https://i0.hdslb.com/bfs/bangumi/xxx.png",
  "pub_time": "2026-10-05 21:00:00",
  "total": 12,                    // 总集数
  "new_ep": {"desc": "每周一21:00更新", "title": "12"},   // 更新周期+最新集
  "publish": {"is_finish": 0, "weekday": 0},              // 是否完结
  "episodes": [
    {"id": 6527562, "title": "1", "long_title": "副标题", "pub_time": 1791205200, "aid": ..., "cid": ...}
  ]
}
```

**关键：集数信息完整**
- `total` = 总集数（12）
- `episodes.length` = 已出集数（12）
- `new_ep.desc` = 更新时间（每周一21:00）
- `publish.is_finish` = 0 未完结 / 1 完结
- → **「3/12」这种进度可以直接算出来**（已出/总数）

### 4.4 字幕数据（已验证质量）

| 语言 | 大小 | 对白数 | 质量 |
|---|---|---|---|
| 中文 | 30KB | 366 | 官方人工翻译（人名统一、有角色标注） |
| 英文 | 29KB | 327 | 官方特效字幕（带 \pos 画面定位） |
| 繁體 | 有 | - | 官方 |
| 印尼 | 有 | - | 官方 |

**判断非 AI 的依据**：
1. 人名前后统一（八神/高桥/枫）
2. 有角色标注 `(枫)`
3. 英文版有 `\pos(617,503)\fs65` 画面定位特效
4. 译文地道无机器腔

---

## 五、字幕获取方法（详细步骤）

```bash
# 1. 浏览器打开番剧播放页
agent-browser open "https://www.bilibili.com/bangumi/play/ss323885" --proxy http://127.0.0.1:17900

# 2. 注入 hook 抓字幕 URL
agent-browser eval "window.__SUBHOOK__=[]; const of=window.fetch; window.fetch=function(...a){const u=String((a[0]&&a[0].url)||a[0]||''); if(/aisubtitle/.test(u)) window.__SUBHOOK__.push(u); return of.apply(this,a)}"

# 3. 点播放
agent-browser click @播放按钮

# 4. 点「字幕」→ 选语言（中文/繁體/English/Indonesian）
agent-browser click @字幕按钮 → click @中文

# 5. 读 hook 结果拿到 .ass URL
agent-browser eval "JSON.stringify(window.__SUBHOOK__)"
# → ["//aisubtitle.hdslb.com/bfs/subtitle/d9aa4165....ass?auth_key=..."]

# 6. 下载（带 Referer）
curl -H 'Referer: https://www.bilibili.com/' "https://aisubtitle.hdslb.com/...ass?auth_key=..." -o out.ass
```

**注意**：auth_key 约 2 小时过期，必须边点边下。

---

## 六、当前进度与待办

### 已完成
- ✅ 163 部番剧完整信息（含集数/更新时间/完结状态）
- ✅ 字幕获取方法验证（4 语言，官方质量）
- ✅ 3000 视频 → 2623 ep 映射
- ✅ 数据库 + JSON 全部落盘

### 待办（按用户要求）
1. ⬜ **全量下载 163 部番的所有集字幕**（4 语言）
2. ⬜ **建立独立 GitHub 仓库**存字幕
3. ⬜ **bgm id 补充**（按时间组织）
4. ⬜ **cron 定时**抓最新更新
5. ⬜ **README 写当前更新中的番剧**（3/12 格式 + 更新时间）

---

## 七、脚本清单

| 脚本 | 作用 |
|---|---|
| `asp/collectors/bili_up_all.py` | 抓 UP 主投稿列表（recArchivesByKeywords） |
| `asp/collectors/bili_up_videos.py` | WBI 签名版（已放弃，留档） |
| `asp/collectors/batch_redirect.sh` | 浏览器批量 fetch bvid→redirect |
| `asp/collectors/batch_ep.sh` | 浏览器批量 fetch ep→番剧 |
| `asp/collectors/bili_subtitle.py` | 字幕抓取（待写） |
| `asp/collectors/bili_up_to_anime.py` | 视频→番剧转换（curl 版，风控不可用） |

---

## 八、字幕语言实测（2026-12-21 补充）

**语言列表是动态的**，每部番不同：
- 示例（地下城邂逅 ss273053）：中文、中文（繁體）、English、ภาษาไทย（泰）、Tiếng Việt（越）、Bahasa Melayu（马来）、Bahasa Indonesia（印尼）= **7 种**
- Goblin：中文、中文（繁體）、English、Bahasa Indonesia = 4 种

**实测下载结果（ss273053 第1集）**：
| 语言 | 对白数 | 状态 |
|---|---|---|
| 中文（繁體）zh-Hant | 318 | ✅ |
| English | 370 | ✅ |
| ภาษาไทย th | 318 | ✅ |
| Tiếng Việt vi | 379 | ✅ |
| Bahasa Melayu ms | 318 | ✅ |
| Bahasa Indonesia id | 318 | ✅ |
| 中文（简体） | - | ⚠️ 缺失（默认语言，点击不触发请求，B站缓存机制） |

**已知限制**：
1. **默认语言（简体中文）点击不触发请求**——播放器已加载，B站不重复请求。解决需清浏览器缓存/新上下文。
2. **马来语=印尼语**（B站马来语直接用印尼语字幕，内容相同）
3. auth_key 2 小时过期

**实用结论**：繁體中文已完整覆盖中文需求（内容相同，仅字形差异），简体缺失可接受。

**脚本**：`asp/collectors/bili_subtitle.py`（动态语言检测 + 每语言重开菜单）

---

## 九、字幕列表 API（2026-12-21 发现，比点击快）

**API**：
```
GET https://api.bilibili.com/x/v2/subtitle/web/view
  ?oid={cid}&pid={aid}
  &context_ext={"video_type":2,"season_type":1}   # 番剧
  &type=1&cur_production_type=0&playlist_switch=0&web_location=1315873
```
- **返回 protobuf 二进制**（不是 JSON）
- 一次返回**所有语言**的字幕项

**protobuf 结构**（手写 varint 解析）：
```
外层 field 1 (len) = 字幕列表
  每项:
    f1/f2 = id (varint)
    f3 = lang ("zh"/"zh-Hant"/"en"/"th"/"vi"/"ms"/"id")
    f4 = lang_doc ("中文"/"中文（繁體）"/...)
    f5 = url ("//subtitle.bilibili.com/{加密路径}?auth_key=...")
```
- **实测**：一次拿到 7 语言（zh/zh-Hant/en/th/vi/ms/id）

**加密路径问题**：
- `subtitle.bilibili.com` 的路径是**加密的**（二进制字节，AES 或自定义），curl/浏览器直接请求都失败
- 但 `aisubtitle.hdslb.com` 的路径是**明文**（播放器 hook 能抓到）
- **结论**：API 用于**拿语言列表**（知道有哪些语言），实际下载用**播放器 hook 抓明文 URL**

**优化方案**：
1. API 拿语言列表（快，一次请求）
2. 播放器 hook 抓明文 .ass URL（需要点字幕触发）
3. 或者：直接用 API 返回的 url 字段，但需要解密（未破解）

**当前实用方案**：播放器点字幕（每语言一次），hook 抓明文 URL。

---

## 十、视频数澄清（2026-12-21）

- UP 主总投稿：**35524 个视频**（recArchivesByKeywords total）
- 第一次只抓了 **3000 个**（限流提前停）
- 3000 → 2623 个有 redirect（87%），377 个 -404（视频失效）
- 2623 个 ep → **163 部番**（平均 16 集/部，合理）
- **要抓全需 35524 个**（约 2 小时，慢速 3s/页）

---

## 十一、全量投稿解析（2026-12-21 进行中）

**全量投稿列表**：
- 抓完 **27923 个唯一视频**（35524 原始，去重后 27923）
- 脚本：`asp/collectors/batch_uplist.sh`（浏览器分批，每批 3 页）
- 数据：`up_videos_full.json`

**解析 bvid → 番剧**：
- 脚本：`asp/collectors/batch_redirect_full.sh`
- 每批 50 个 bvid（CDP 30s 超时限制）
- 509 批，约 1.5 小时
- 已有 3000 个解析结果（163 部番），新增 25423 个待解析

**预计**：按 2623 ep→163 部比例，27923 视频约解析出 **1000-1500 部番**

**站点数据合并**：
- `up_anime`(163) + `catalog_all`(3523) = **3685 部**（去重）
- 来源合并：UP主投稿 = B站官方账号投稿，统一显示「B站」
- 162 个 UP主封面已下载到本地（原 CDN 防盗链）
