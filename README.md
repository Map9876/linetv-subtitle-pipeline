# ASP — 动画字幕自动化流水线

LINE TV / B-Global（bilibili.tv 东南亚版）动画字幕与番剧元数据自动化系统。

## 在线看板（Datahub）
**https://map9876.github.io/linetv-subtitle-pipeline/**

按年份/月份展示 632 部 B-Global 番剧（封面 + 首播日期 + 日文原名 + bgm 链接），支持标题搜索与月份筛选。数据由本项目自建采集器生成，通过 GitHub Pages 的 `gh-pages` 分支自动发布（无需 Pages API 权限）。

## 仓库
- **本项目（公开）**：https://github.com/Map9876/linetv-subtitle-pipeline
- **开发仓库（私密，CNB）**：https://cnb.cool/kfc50/vllm6

## 本项目实现：
- **LINE TV 字幕预约下载**：cron 驱动的 watchlist + 下载队列 + 跨周递推（+7天）+ bgm id 补偿
- **B-Global 全量番剧库**：自建 API 抓取（不依赖停更库），按年份/季度/地区分页，含首播时间/日文原名/封面/bgm id
- **硬字幕 OCR 时间轴**：MagiaTimeline（dtd + speculative）+ PP-OCRv6，繁中识别准确、帧级时间轴
- **aniverse 资讯频道库**：过去一年 anime 文章 → 253 个 YouTube 官方 PV 频道 + PV 类型频率
- **只读 HTTP API**：Flask，暴露上述数据给看板

## 目录
```
asp/
├── collectors/   linetv_stats, linetv_subtitle, pv_collector, bglobal_timeline, bglobal_catalog, bglobal_full
├── orchestrator/ linetv_subscription（sync/due/status）
├── pipelines/    translate_pv（可插拔 AI 后端）
├── net/          build_config, build_region_config, refresh_nodes
├── db/           schema.sql, dao.py, import_data.py, asp.sqlite
├── api/          server.py（Flask，端口 8903）
├── dashboard/    看板
└── data/         字幕/封面/产物（.gitignore 排除大文件）
docs/linetv-subtitle/   完整维护文档（q/m/nNN 编号 + bglobal/aniverse 维护文档）
```

## 快速开始
```bash
# 1. 初始化 DB
python3 asp/db/import_data.py

# 2. LINE TV 字幕同步 + 下载
python3 asp/orchestrator/linetv_subscription.py sync
python3 asp/orchestrator/linetv_subscription.py due

# 3. B-Global 全量采集（需要东南亚代理 17900）
python3 asp/collectors/bglobal_full.py           # 全量年份
YEAR_FROM=2026 YEAR_TO=2025 python3 ...           # 限定年份

# 4. 启动 API
python3 asp/api/server.py                          # http://127.0.0.1:8903
```

## 数据说明
- `asp.sqlite` 含 6 张核心表（bglobal_full/bglobal_self/bglobal_timeline/watchlist/download_queue/pv_videos）
- 封面图片在 `asp/data/covers/bglobal/`（.gitignore 排除，可用采集器重下）
- 代理订阅/节点池配置在 `/workspace/tw-proxy/`（不在本仓库，属运行环境）

## 文档
详见 `docs/linetv-subtitle/README.md`（n01–n15 + bglobal/aniverse 维护文档）。
