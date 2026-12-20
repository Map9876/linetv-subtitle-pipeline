# ASP — Anime Subtitle Pipeline

系统架构见 `/workspace/docs/linetv-subtitle/n13-系统架构设计.md`。

## 目录
- `net/` — 节点池 + mihomo（`build_config.py`、`refresh_nodes.sh`）
- `collectors/` — 每源一个 adapter（`linetv_subtitle.py`、`linetv_stats.py` 已就位）
- `pipelines/` — classify / subtitle / video / align / encode / publish
- `orchestrator/` — scheduler / queue / worker / state_machine
- `api/`、`dashboard/` — 内部接口 + 热力图看板
- `db/` — `schema.sql`（SQLite）、样例数据
- `config/` — 配置（端口、订阅源、host、阈值）

## 当前状态（P0 → P1）
- ✅ P0：LINE TV 字幕直取、节点池、代理商分类、季度热力图（逻辑在 collectors/net）
- ⬜ P1：SQLite 初始化 + 任务队列 + 调度（待接）
- ⬜ P2：片源 / 对齐 / 压制 / 发布
- ⬜ P3：多平台 + 番库计划 + youranimes 交叉验证

## 初始化 DB（P1）
```bash
sqlite3 /workspace/asp/db/asp.sqlite < /workspace/asp/db/schema.sql
```
