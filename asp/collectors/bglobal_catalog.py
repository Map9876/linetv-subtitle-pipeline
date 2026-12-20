#!/usr/bin/env python3
"""B-Global 全量番剧抓取（自建 ID 库，不依赖别人的停更库）。
API: https://api.bilibili.tv/intl/gateway/web/v2/ogv/index/items_v2
分页: pn 从 1 到 has_next=false，每页 20 条。
 season_type: 1,4=Anime  2,3=TV Shows  5=Short Drama
支持 area_id 过滤（1=China 2=Japan），但先抓全量再本地分类。
"""
import json, subprocess, sqlite3, time, sys, os

PROXY = "http://127.0.0.1:17900"
BASE = "https://api.bilibili.tv/intl/gateway/web/v2/ogv/index/items_v2"
DB = "/workspace/asp/db/asp.sqlite"
OUT = "/workspace/docs/linetv-subtitle/bglobal_catalog_self.json"

def fetch(pn, season_type="1,4", area_id=None):
    url = f"{BASE}?s_locale=en_US&platform=web&pn={pn}&ps=20&season_type={season_type}"
    if area_id:
        url += f"&area_id={area_id}"
    cmd = ["curl", "-sL", "--max-time", "25", "--proxy", PROXY,
           "-H", "User-Agent: Mozilla/5.0", "-H", "Referer: https://www.bilibili.tv/en/category", url]
    r = subprocess.run(cmd, capture_output=True)
    try:
        d = json.loads(r.stdout.decode("utf-8", "replace"))
        if d.get("code") != 0:
            return None
        return d["data"]
    except Exception:
        return None

def main():
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS bglobal_self (
        season_id INTEGER PRIMARY KEY, title TEXT, card_type TEXT, index_show TEXT,
        style_list TEXT, season_type TEXT, area_id TEXT, source TEXT DEFAULT 'self_api',
        updated_at TEXT DEFAULT (datetime('now')))""")
    conn.commit()

    all_cards = []
    for stype, label in [("1,4", "Anime"), ("2,3", "TV Shows")]:
        pn = 1
        total = None
        while True:
            data = fetch(pn, stype)
            if not data:
                print(f"  {label} pn={pn} failed, stop", flush=True)
                break
            if total is None:
                total = data.get("total", 0)
                print(f"{label}: total={total}", flush=True)
            cards = data.get("cards", [])
            for c in cards:
                sid = c.get("season_id")
                if sid and str(sid).isdigit():
                    all_cards.append({
                        "season_id": int(sid), "title": c.get("title", ""),
                        "card_type": c.get("card_type", ""), "index_show": c.get("index_show", ""),
                        "style_list": c.get("style_list") or [], "season_type": stype,
                    })
            if not data.get("has_next") or pn >= 100:
                break
            pn += 1
            time.sleep(0.3)
        print(f"  {label}: collected {pn} pages", flush=True)

    # 去重入库
    seen = set()
    for c in all_cards:
        sid = c["season_id"]
        if sid in seen:
            continue
        seen.add(sid)
        conn.execute("INSERT OR REPLACE INTO bglobal_self (season_id,title,card_type,index_show,style_list,season_type,source) VALUES (?,?,?,?,?,?,?)",
                     (sid, c["title"], c["card_type"], c["index_show"], "|".join(c["style_list"]), c["season_type"], "self_api"))
    conn.commit()
    cnt = conn.execute("SELECT COUNT(*) FROM bglobal_self").fetchone()[0]
    print(f"\nself-built catalog: {len(seen)} cards, {cnt} in DB")
    conn.close()
    json.dump(all_cards, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", OUT)

if __name__ == "__main__":
    main()
