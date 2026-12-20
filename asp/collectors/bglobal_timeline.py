#!/usr/bin/env python3
"""Bilibili.tv (B-Global) 日历采集器。
- curl 日历页 HTML（走东南亚代理 17900）
- 从 __initialState 的 IIFE 提取 timeline JSON（用 Node 执行）
- 存 SQLite (bglobal_timeline) + JSON
定时：3-6h 扫一次（cron / GH Actions）
"""
import json, subprocess, os, sqlite3, datetime, sys

URL = "https://www.bilibili.tv/en/timeline"
PROXY = "http://127.0.0.1:17900"
DB = "/workspace/asp/db/asp.sqlite"
OUT = "/workspace/docs/linetv-subtitle/bilibili_timeline.json"

def fetch_html():
    r = subprocess.run(["curl", "-sL", "--max-time", "30", "--proxy", PROXY,
                        "-H", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0",
                        URL], capture_output=True)
    return r.stdout.decode("utf-8", "replace")

def parse_iife(html):
    i = html.find("__initialState=")
    if i < 0:
        return None
    start = i + len("__initialState=")
    j = html.find("</script>", start)
    expr = html[start:j].strip().rstrip(";")
    js = f"console.log(JSON.stringify({expr}));"
    open("/tmp/bili_expr.js", "w", encoding="utf-8").write(js)
    r = subprocess.run(["node", "/tmp/bili_expr.js"], capture_output=True, text=True, timeout=20)
    if r.returncode != 0:
        return None
    return json.loads(r.stdout)

def main():
    html = fetch_html()
    print(f"HTML {len(html)} bytes")
    state = parse_iife(html)
    if not state:
        print("parse failed"); sys.exit(1)
    days = state.get("timeline", {}).get("timeline", [])
    print(f"days: {len(days)}")

    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS bglobal_timeline (
        season_id TEXT, episode_id TEXT, title TEXT, date TEXT, time TEXT,
        index_show TEXT, cover TEXT, is_updated INTEGER, fetched_at TEXT DEFAULT (datetime('now')),
        PRIMARY KEY (season_id, episode_id, date))""")
    conn.commit()
    total = 0
    for day in days:
        date = day.get("full_date_text")
        for sec in day.get("data", []):
            for c in sec.get("cards", []):
                sid = c.get("season_id")
                eid = c.get("episode_id")
                if not sid:
                    continue
                conn.execute("INSERT OR REPLACE INTO bglobal_timeline (season_id,episode_id,title,date,time,index_show,cover,is_updated) VALUES (?,?,?,?,?,?,?,?)",
                             (sid, eid, c.get("title"), date, c.get("pub_time_text"),
                              c.get("index_show"), c.get("cover"), 1 if c.get("is_updated") else 0))
                total += 1
    conn.commit()
    json.dump(days, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"saved {total} cards to DB and {OUT}")
    conn.close()

if __name__ == "__main__":
    main()
