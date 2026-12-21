#!/usr/bin/env python3
"""补充 up_anime 的更新状态字段：current_ep / total_ep / update_desc / is_finish / last_ep_time。
从 pgc/view/web/season 抓 new_ep + publish。
"""
import json, subprocess, sqlite3, time

PROXY = "http://127.0.0.1:17900"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
DB = "/workspace/asp/db/asp.sqlite"

def main():
    conn = sqlite3.connect(DB)
    # 加字段
    for col, typ in [("current_ep", "INTEGER"), ("update_desc", "TEXT"), ("is_finish", "INTEGER"), ("last_ep_time", "TEXT")]:
        try:
            conn.execute(f"ALTER TABLE up_anime ADD COLUMN {col} {typ}")
        except Exception:
            pass
    conn.commit()
    rows = conn.execute("SELECT season_id,title FROM up_anime").fetchall()
    print(f"to update: {len(rows)}", flush=True)
    ok = 0
    for i, (sid, title) in enumerate(rows):
        r = subprocess.run(["curl", "-s", "--max-time", "20", "--proxy", PROXY,
                            "-H", f"User-Agent: {UA}", "-H", "Referer: https://www.bilibili.com/",
                            f"https://api.bilibili.com/pgc/view/web/season?season_id={sid}"],
                           capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
            res = d.get("result") or {}
        except Exception:
            continue
        if not res:
            continue
        eps = res.get("episodes") or []
        new_ep = res.get("new_ep") or {}
        pub = res.get("publish") or {}
        current = len(eps)
        total = res.get("total") or 0
        desc = new_ep.get("desc") or ""
        is_fin = 1 if pub.get("is_finish") else 0
        last_time = ""
        if eps:
            lt = eps[-1].get("pub_time")
            if lt:
                import datetime
                last_time = datetime.datetime.fromtimestamp(lt).strftime("%Y-%m-%d %H:%M")
        conn.execute("UPDATE up_anime SET current_ep=?, total_ep=?, update_desc=?, is_finish=?, last_ep_time=? WHERE season_id=?",
                     (current, total, desc, is_fin, last_time, sid))
        ok += 1
        if (i + 1) % 20 == 0:
            conn.commit()
            print(f"  {i+1}/{len(rows)} ok={ok}", flush=True)
        time.sleep(0.3)
    conn.commit()
    print(f"\ndone ok={ok}")
    # 预览
    for r in conn.execute("SELECT title,current_ep,total_ep,update_desc,is_finish,last_ep_time FROM up_anime WHERE is_finish=0 ORDER BY last_ep_time DESC LIMIT 10"):
        print(" ", r[0][:28], f"{r[1]}/{r[2]}", r[3], "完结" if r[4] else "连载", r[5])
    conn.close()

if __name__ == "__main__":
    main()
