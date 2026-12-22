#!/usr/bin/env python3
"""兜底扫描：每 5 分钟查所有连载番的 current_ep，发现新集触发下载。
防漏（精确 cron 失败/时间变动时兜底）。
"""
import json, subprocess, sqlite3, time

DB = "/workspace/asp/db/asp.sqlite"
PROXY = "http://127.0.0.1:17900"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"

def main():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT season_id,title,current_ep FROM up_anime WHERE is_finish=0").fetchall()
    new_eps = []
    for sid, title, old_cur in rows:
        r = subprocess.run(["curl", "-s", "--max-time", "15", "--proxy", PROXY,
                            "-H", f"User-Agent: {UA}", "-H", "Referer: https://www.bilibili.com/",
                            f"https://api.bilibili.com/pgc/view/web/season?season_id={sid}"],
                           capture_output=True, text=True)
        try:
            res = json.loads(r.stdout).get("result") or {}
            eps = res.get("episodes") or []
        except Exception:
            continue
        cur = len(eps)
        if cur > (old_cur or 0):
            new_eps.append((sid, title, old_cur, cur))
            conn.execute("UPDATE up_anime SET current_ep=? WHERE season_id=?", (cur, sid))
            conn.commit()
            print(f"NEW: ss{sid} {title[:30]} {old_cur}->{cur}", flush=True)
        time.sleep(0.2)
    conn.close()
    # 触发下载
    for sid, title, _, _ in new_eps:
        print(f"trigger dl_one {sid}", flush=True)
        subprocess.run(["python3", "/workspace/asp/collectors/dl_one.py", str(sid)], timeout=600)
    print(f"scan done, {len(new_eps)} new")

if __name__ == "__main__":
    main()
