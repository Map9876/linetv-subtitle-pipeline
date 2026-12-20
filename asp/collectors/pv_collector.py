#!/usr/bin/env python3
"""同步翻译 PV —— 采集器。
从 aniverse 频道库抓各版权商频道最近视频，筛出 PV 类，存 SQLite（jobs 表）。
翻译接口可插拔（translate_pv.py），当前 AI 接口不可用时标 pending_translate。
"""
import json, subprocess, sys, os, time
from collections import Counter

YT = "/root/.local/bin/yt-dlp"
PROXY = "http://127.0.0.1:17898"
CHANNELS = "/workspace/docs/linetv-subtitle/aniverse_anime_summary.json"
DB = "/workspace/asp/db/asp.sqlite"
STATE = "/workspace/asp/pv_state.json"

PV_KW = ["PV", "予告", "ティザー", "ビジュアル", "特報", "キービジュアル", "先導", "本PV", "第1弾", "第2弾", "第3弾", "最終"]

def load_channels(limit=30):
    d = json.load(open(CHANNELS, encoding="utf-8"))
    # channels: {"url": count}
    items = sorted(d["channels"].items(), key=lambda x: -x[1])[:limit]
    return items

def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE, encoding="utf-8"))
    return {"seen": [], "videos": []}

def save_state(s):
    json.dump(s, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def fetch_recent(url, n=20):
    cmd = [YT, "--proxy", PROXY, "--flat-playlist", "--dump-json",
           "--playlist-end", str(n), "--no-warnings", "--socket-timeout", "15",
           url + ("/videos" if "/@" in url else "")]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    vids = []
    for line in out.stdout.splitlines():
        try:
            d = json.loads(line)
            vids.append({"id": d.get("id"), "title": d.get("title", ""),
                         "url": d.get("url") or f"https://www.youtube.com/watch?v={d.get('id')}"})
        except Exception:
            pass
    return vids

def main():
    import sqlite3
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS pv_videos (
        id TEXT PRIMARY KEY, channel TEXT, title TEXT, title_zh TEXT,
        url TEXT, is_pv INTEGER, status TEXT, fetched_at TEXT DEFAULT (datetime('now')))""")
    conn.commit()

    state = load_state()
    seen = set(state["seen"])
    chans = load_channels(limit=40)
    count_new = 0
    for url, freq in chans:
        try:
            vids = fetch_recent(url, 20)
        except Exception as e:
            print(f"ERR {url}: {str(e)[:40]}", flush=True)
            continue
        for v in vids:
            if not v["id"] or v["id"] in seen:
                continue
            seen.add(v["id"])
            is_pv = 1 if any(k in v["title"] for k in PV_KW) else 0
            if not is_pv:
                continue
            conn.execute("INSERT OR IGNORE INTO pv_videos (id, channel, title, url, is_pv, status) VALUES (?,?,?,?,?,?)",
                         (v["id"], url, v["title"], v["url"], 1, "pending_translate"))
            count_new += 1
        conn.commit()
        print(f"{url} freq={freq} videos={len(vids)} new_pv={count_new}", flush=True)

    state["seen"] = list(seen)
    save_state(state)
    total = conn.execute("SELECT COUNT(*) FROM pv_videos").fetchone()[0]
    print(f"\ntotal PV in DB: {total}, new this run: {count_new}")
    conn.close()

if __name__ == "__main__":
    main()
