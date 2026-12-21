#!/usr/bin/env python3
"""国内 B站（bilibili.com）番剧全量采集。
API: https://api.bilibili.com/pgc/season/index/result
  season_type=1(番剧) 4(国创) 5(电影) 3(纪录片) 2(电视剧)
  order=3(追番人数) / 2(更新时间)  st=1  sort=0  type=1
返回 data.list[]: season_id, title, cover, index_show, order(追番), badge
详情: pgc/view/web/season?season_id= → pub_time, areas, origin_name
"""
import json, subprocess, sqlite3, time, os, urllib.parse

PROXY = "http://127.0.0.1:17900"
DB = "/workspace/asp/db/asp.sqlite"
OUT = "/workspace/docs/linetv-subtitle/bilibili_cn.json"

def curl(url):
    r = subprocess.run(["curl", "-sL", "--max-time", "25", "--proxy", PROXY,
                        "-H", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0",
                        "-H", "Referer: https://www.bilibili.com/", url], capture_output=True)
    try:
        return json.loads(r.stdout.decode("utf-8", "replace"))
    except Exception:
        return None

def fetch_index(season_type, page, pagesize=20):
    url = (f"https://api.bilibili.com/pgc/season/index/result?season_type={season_type}"
           f"&page={page}&pagesize={pagesize}&order=3&st=1&sort=0&type=1")
    d = curl(url)
    if not d or d.get("code") != 0:
        return None
    return d.get("data")

def fetch_detail(season_id):
    d = curl(f"https://api.bilibili.com/pgc/view/web/season?season_id={season_id}")
    if not d or d.get("code") != 0:
        return {}
    r = d.get("result") or {}
    return {
        "pub_time": (r.get("publish") or {}).get("pub_time", ""),
        "origin_name": r.get("origin_name", ""),
        "areas": ",".join(a.get("name", "") for a in (r.get("areas") or [])),
        "total_ep": r.get("total", 0),
        "rating": (r.get("rating") or {}).get("score", ""),
        "cover": r.get("cover", ""),
        "evaluate": (r.get("evaluate") or "")[:200],
    }

def main():
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS bilibili_cn (
        season_id INTEGER PRIMARY KEY, title TEXT, origin_name TEXT, cover_url TEXT,
        pub_time TEXT, areas TEXT, total_ep INTEGER, rating REAL, index_show TEXT,
        follow INTEGER, season_type INTEGER, updated_at TEXT DEFAULT (datetime('now')))""")
    conn.commit()

    all_items = []
    for stype, label in [(1, "番剧"), (4, "国创")]:
        page = 1
        total = None
        while True:
            data = fetch_index(stype, page)
            if not data:
                print(f"  {label} p{page} fail", flush=True)
                break
            if total is None:
                total = data.get("total", 0)
                print(f"{label}: total={total}", flush=True)
            lst = data.get("list") or []
            for x in lst:
                x["_stype"] = stype
                all_items.append(x)
            if not data.get("has_next") or page > 200:
                break
            page += 1
            time.sleep(0.2)
        print(f"  {label}: {page} pages", flush=True)

    # 去重 + 抓详情
    seen = set()
    ok = 0
    for i, x in enumerate(all_items):
        sid = x.get("season_id")
        if not sid or sid in seen:
            continue
        seen.add(sid)
        det = fetch_detail(sid)
        conn.execute("""INSERT OR REPLACE INTO bilibili_cn
            (season_id,title,origin_name,cover_url,pub_time,areas,total_ep,rating,index_show,follow,season_type)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (sid, x.get("title"), det.get("origin_name", ""), det.get("cover") or x.get("cover"),
             det.get("pub_time", ""), det.get("areas", ""), det.get("total_ep", 0),
             det.get("rating") or None, x.get("index_show", ""), x.get("order", 0), x.get("_stype")))
        ok += 1
        if ok % 50 == 0:
            conn.commit()
            print(f"  detail {ok}/{len(seen)}", flush=True)
    conn.commit()
    n = conn.execute("SELECT COUNT(*) FROM bilibili_cn").fetchone()[0]
    withdate = conn.execute("SELECT COUNT(*) FROM bilibili_cn WHERE pub_time!=''").fetchone()[0]
    print(f"\nbilibili_cn: {n} rows, {withdate} with pub_time")
    conn.close()

if __name__ == "__main__":
    main()
