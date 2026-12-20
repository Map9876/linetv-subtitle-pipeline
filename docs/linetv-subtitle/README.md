# LINE TV / 多平台动画字幕抓取 项目文档（总目录）

> 本目录是一套**编号文档**，append-only（只追加不改旧），后续新主题开 `n11`、`n12`… 一直编到 `n100`。
> 命名规范见 [m-方法论与命名规范.md](m-方法论与命名规范.md)。

## 文档清单

| 编号 | 文件 | 内容 |
|---|---|---|
| q | [q-需求与问答.md](q-需求与问答.md) | 用户原始需求、问题、待办（原话落档，不漏） |
| m | [m-方法论与命名规范.md](m-方法论与命名规范.md) | 逆向方法论 + 文档编号/命名规范 |
| n01 | [n01-逆向完整流程.md](n01-逆向完整流程.md) | **怎么从作品页 → JS bundle → 挖出真实 API → 拿签名 VTT 直链**（完整可复用流程，含全部命令与完整 URL） |
| n02 | [n02-API与字段详解.md](n02-API与字段详解.md) | LINE TV 全部接口、参数、响应字段、CMS 接口 |
| n03 | [n03-KKTV停服与迁移.md](n03-KKTV停服与迁移.md) | KKTV 2026/01/01 停服 → 并入 LINE TV 的证据与影响 |
| n04 | [n04-台湾节点与mihomo.md](n04-台湾节点与mihomo.md) | 免费节点订阅源 + mihomo 维护台湾出口（完整） |
| n05 | [n05-片源与压制.md](n05-片源与压制.md) | dmhy/nyaa/anibt/SubsPlease 片源 + mkvmerge/ffmpeg 封装与硬压 |
| n06 | [n06-监控爬虫设计.md](n06-监控爬虫设计.md) | 持续监控爬虫：更新时间源、channel/2、bangumi-data、youranimes、JasonKhew96 |
| n07 | [n07-压制性能与编码调研.md](n07-压制性能与编码调研.md) | 1 分钟压完 24 分钟视频？Rust/GPU 硬压字幕调研清单 |
| n08 | [n08-音频对齐调研.md](n08-音频对齐调研.md) | 时长不一致时的音频相似度对齐（多段位移）调研 |
| n09 | [n09-版权方分类.md](n09-版权方分类.md) | 木棉花(Muse) vs 羚邦(Medialink) 自动统计/分类 |
| n10 | [n10-页面探索与截图计划.md](n10-页面探索与截图计划.md) | 各页面流程图 + 手机 UA 1200x2664 截图 + 中文字体 |
| n11 | [n11-多平台可用性调研.md](n11-多平台可用性调研.md) | 各平台可达性/鉴权实测、LINE 未来更新时间、番库计划合作 |
| n12 | [n12-季度字幕统计与代理商分类.md](n12-季度字幕统计与代理商分类.md) | 季度字幕统计 + 木棉花/羚邦自动分类 + 热力图 |
| n13 | [n13-系统架构设计.md](n13-系统架构设计.md) | **总系统架构**：分层/模块/数据模型/调度/节点池/流水线/选型/路线 |
| n14 | [n14-硬字幕时间轴OCR调研.md](n14-硬字幕时间轴OCR调研.md) | 硬字幕时间轴提取（OCR）调研+方案（MagiaTimeline/FlowOCR/SubtitleOCR/EVE…） |
| n15 | [n15-当前技术方案.md](n15-当前技术方案.md) | 当前方案/耗时/命令 + Baha/B-Global 时长对比 + YouTube 频道统计 |

## 已落地代码 / 配置

| 路径 | 作用 |
|---|---|
| `/workspace/tw-proxy/build_config.py` | 从订阅里筛台湾节点，生成 mihomo 配置 |
| `/workspace/tw-proxy/refresh_nodes.sh` | 拉 6 个免费订阅源 → 筛 TW → 重建 → 热重载 mihomo |
| `/workspace/tw-proxy/fetch_linetv.py` | 给 LINE TV 剧 id/URL + 集数 → 走台湾代理 → 下载 VTT |
| `/workspace/tw-proxy/config.yaml` | mihomo 配置（混合端口 17895、控制 API 9097） |
| `/workspace/mihomo` | mihomo 二进制 v1.19.35 |
| `/workspace/Subtitle-Downloader/` | 克隆的 wayneclub/Subtitle-Downloader（参考实现） |

## 当前运行状态（截至 2026-12-20）
- mihomo 后台运行，混合代理端口 `17895`，控制 API `127.0.0.1:9097`，出口台湾 HiNet。
- 实测已打通：`drama_id=23526`《FX戰士久留美》第1集 zh-TW 字幕 VTT（22904 bytes / 1268 行）。
| aniverse | [aniverse-频道库维护.md](aniverse-频道库维护.md) | aniverse 近一年抓取流程/筛选词/253个YouTube频道/PV频率 |
| bglobal | [bglobal-列表采集维护.md](bglobal-列表采集维护.md) | B-Global(bilibili.tv) 日历采集/ID库/字幕策略 |
