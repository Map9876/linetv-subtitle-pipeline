-- Anime Subtitle Pipeline (ASP) — 数据库 schema (SQLite, WAL)
PRAGMA journal_mode=WAL;

-- 作品（番）核心实体
CREATE TABLE IF NOT EXISTS works (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  canonical_title TEXT NOT NULL,
  title_ja TEXT,
  year INTEGER,
  season TEXT,              -- 2026-10 等
  type TEXT,                -- tv/movie/ova
  created_at TEXT DEFAULT (datetime('now')),
  updated_at TEXT DEFAULT (datetime('now'))
);

-- 别名（繁/简/日/英）
CREATE TABLE IF NOT EXISTS titles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  work_id INTEGER REFERENCES works(id),
  lang TEXT,
  title TEXT,
  source TEXT,
  is_primary INTEGER DEFAULT 0
);

-- 外部 id（bangumi-data sites 等）
CREATE TABLE IF NOT EXISTS external_ids (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  work_id INTEGER REFERENCES works(id),
  site TEXT,                -- bangumi/gamer/ani_one/dmhy/mikan/anibt/tmdb/mal/...
  external_id TEXT,
  UNIQUE(site, external_id)
);

-- 平台挂载
CREATE TABLE IF NOT EXISTS platform_links (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  work_id INTEGER REFERENCES works(id),
  platform TEXT,            -- linetv/catchplay/friday/...
  platform_id TEXT,
  url TEXT,
  region TEXT,
  UNIQUE(platform, platform_id)
);

-- 集
CREATE TABLE IF NOT EXISTS episodes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  work_id INTEGER REFERENCES works(id),
  platform TEXT,
  ep_no INTEGER,
  platform_eps TEXT,
  duration_ms INTEGER,
  air_at TEXT,
  status TEXT,
  UNIQUE(work_id, platform, ep_no)
);

-- 放送/更新时间
CREATE TABLE IF NOT EXISTS schedules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  work_id INTEGER REFERENCES works(id),
  platform TEXT,
  weekday INTEGER,          -- 1..7 (1=Mon)
  time_of_weekday TEXT,     -- "20:30"
  tz TEXT DEFAULT 'Asia/Taipei',
  show_start TEXT,          -- 未来上架 UTC ISO
  is_upcoming INTEGER DEFAULT 0,
  source TEXT,
  UNIQUE(work_id, platform)
);

-- 代理商分类
CREATE TABLE IF NOT EXISTS agents (
  work_id INTEGER PRIMARY KEY REFERENCES works(id),
  agent TEXT,               -- 木棉花/羚邦/曼迪/ANIPLUS/回歸線娛樂/REMOW/未知
  source TEXT,              -- bahamut/ani_one/section/youranimes
  confidence REAL,
  verified_at TEXT
);

-- 字幕资产
CREATE TABLE IF NOT EXISTS subtitle_assets (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  work_id INTEGER REFERENCES works(id),
  ep_no INTEGER,
  platform TEXT,
  locale TEXT,
  url TEXT,
  format TEXT,              -- vtt/ass
  sha256 TEXT,
  fetched_at TEXT,
  expires_at TEXT,
  status TEXT
);

-- 片源资产
CREATE TABLE IF NOT EXISTS video_assets (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  work_id INTEGER REFERENCES works(id),
  ep_no INTEGER,
  source_site TEXT,
  release_group TEXT,
  resolution TEXT,
  codec TEXT,
  duration_ms INTEGER,
  local_path TEXT,
  url TEXT,
  status TEXT
);

-- 音频对齐
CREATE TABLE IF NOT EXISTS alignments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  work_id INTEGER REFERENCES works(id),
  ep_no INTEGER,
  method TEXT,
  segments TEXT,            -- JSON piecewise offsets
  confidence REAL
);

-- 发布
CREATE TABLE IF NOT EXISTS releases (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  work_id INTEGER REFERENCES works(id),
  ep_no INTEGER,
  outputs TEXT,             -- JSON
  published_at TEXT
);

-- 任务队列
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  type TEXT,
  target TEXT,
  idem_key TEXT UNIQUE,
  status TEXT DEFAULT 'pending',
  attempts INTEGER DEFAULT 0,
  payload TEXT,
  result TEXT,
  created_at TEXT DEFAULT (datetime('now')),
  updated_at TEXT DEFAULT (datetime('now'))
);

-- 节点池
CREATE TABLE IF NOT EXISTS nodes (
  name TEXT PRIMARY KEY,
  region TEXT,
  type TEXT,
  last_ok TEXT,
  latency_ms INTEGER,
  score REAL,
  alive INTEGER DEFAULT 1
);
