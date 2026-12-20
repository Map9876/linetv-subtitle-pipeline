#!/usr/bin/env python3
"""ASP 只读 HTTP API（Flask）。
暴露数据库表给前端看板 / 外部工具，JSON 格式。
端点：
  /api/status              各表行数
  /api/bglobal/catalog     B-Global ID 库（支持 ?q= 搜索、?limit=）
  /api/bglobal/timeline    B-Global 日历番剧
  /api/linetv/watchlist    LINE TV 番剧监控列表
  /api/linetv/queue        字幕下载队列（?status= 过滤）
  /api/aniverse/channels   aniverse YouTube 频道库
  /api/pv/videos           PV 采集
"""
import sqlite3, json, os
from flask import Flask, jsonify, request

app = Flask(__name__)
DB = "/workspace/asp/db/asp.sqlite"

def q(sql, params=()):
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    rows = [dict(r) for r in c.execute(sql, params).fetchall()]
    c.close()
    return rows

@app.route("/api/status")
def status():
    tables = ["bglobal_catalog", "bglobal_self", "bglobal_timeline", "watchlist", "download_queue", "pv_videos"]
    out = {}
    for t in tables:
        try:
            out[t] = q(f"SELECT COUNT(*) n FROM {t}")[0]["n"]
        except Exception as e:
            out[t] = f"ERR {e}"
    return jsonify(out)

@app.route("/api/bglobal/catalog")
def bglobal_catalog():
    kw = request.args.get("q", "")
    limit = int(request.args.get("limit", 100))
    if kw:
        return jsonify(q("SELECT * FROM bglobal_catalog WHERE title LIKE ? ORDER BY season_id LIMIT ?", (f"%{kw}%", limit)))
    return jsonify(q("SELECT * FROM bglobal_catalog ORDER BY season_id LIMIT ?", (limit,)))


@app.route("/api/bglobal/self")
def bglobal_self():
    kw = request.args.get("q", "")
    limit = int(request.args.get("limit", 100))
    if kw:
        return jsonify(q("SELECT * FROM bglobal_self WHERE title LIKE ? ORDER BY season_id LIMIT ?", (f"%{kw}%", limit)))
    return jsonify(q("SELECT * FROM bglobal_self ORDER BY season_id LIMIT ?", (limit,)))

@app.route("/api/bglobal/timeline")
def bglobal_timeline():
    return jsonify(q("SELECT * FROM bglobal_timeline ORDER BY date, time"))

@app.route("/api/linetv/watchlist")
def linetv_watchlist():
    return jsonify(q("SELECT * FROM watchlist ORDER BY last_sync DESC"))

@app.route("/api/linetv/queue")
def linetv_queue():
    st = request.args.get("status")
    if st:
        return jsonify(q("SELECT * FROM download_queue WHERE status=? ORDER BY scheduled_at", (st,)))
    return jsonify(q("SELECT * FROM download_queue ORDER BY scheduled_at LIMIT 500"))

@app.route("/api/aniverse/channels")
def aniverse_channels():
    p = "/workspace/docs/linetv-subtitle/aniverse_anime_summary.json"
    d = json.load(open(p, encoding="utf-8"))
    return jsonify(d["channels"])

@app.route("/api/pv/videos")
def pv_videos():
    return jsonify(q("SELECT id,channel,title,title_zh,url,status FROM pv_videos ORDER BY rowid DESC LIMIT 200"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8903, debug=False)
