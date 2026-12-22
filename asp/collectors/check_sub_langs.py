#!/usr/bin/env python3
"""批量查番剧每集有哪些字幕语言（用 curl + protobuf 解析，快）。
结果存 bili_sub_langs 表：season_id, ep_id, langs (逗号分隔)
"""
import json, subprocess, sqlite3, time, sys

PROXY = "http://127.0.0.1:17900"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
DB = "/workspace/asp/db/asp.sqlite"

def rv(b, i):
    r = 0; s = 0
    while True:
        x = b[i]; i += 1; r |= (x & 0x7f) << s; s += 7
        if not x & 0x80: break
    return r, i

def parse_pb(b):
    i = 0; out = []
    while i < len(b):
        try:
            key, i = rv(b, i)
        except: break
        f = key >> 3; wt = key & 7
        if wt == 0:
            v, i = rv(b, i); out.append((f, wt, v))
        elif wt == 2:
            ln, i = rv(b, i); v = b[i:i+ln]; i += ln; out.append((f, wt, v))
        elif wt == 5: v = b[i:i+4]; i += 4; out.append((f, wt, v))
        elif wt == 1: v = b[i:i+8]; i += 8; out.append((f, wt, v))
        else: break
    return out

def get_langs(aid, cid):
    url = (f"https://api.bilibili.com/x/v2/subtitle/web/view?oid={cid}&pid={aid}"
           f"&context_ext=%7B%22video_type%22:2,%22season_type%22:1%7D&type=1"
           f"&cur_production_type=0&playlist_switch=0&web_location=1315873")
    r = subprocess.run(["curl", "-s", "--max-time", "15", "--proxy", PROXY,
                        "-H", f"User-Agent: {UA}", "-H", "Referer: https://www.bilibili.com/", url],
                       capture_output=True)
    data = r.stdout
    if not data or len(data) < 10:
        return []
    try:
        top = parse_pb(data)
        lst = [v for f, wt, v in top if f == 1]
        if not lst: return []
        langs = []
        for it in parse_pb(lst[0]):
            d = {}
            for f, wt, v in parse_pb(it[2]):
                if wt == 2:
                    try: d[f] = v.decode('utf-8')
                    except: pass
                else: d[f] = v
            if d.get(3): langs.append(d[3])
        return langs
    except Exception:
        return []

def main():
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS bili_sub_langs (
        season_id INTEGER, ep_id INTEGER, langs TEXT, checked_at TEXT DEFAULT (datetime('now')),
        PRIMARY KEY(season_id, ep_id))""")
    conn.commit()
    seasons = json.load(open("/workspace/docs/linetv-subtitle/up_anime_resolved.json", encoding="utf-8"))
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(seasons)
    total = 0
    for si, s in enumerate(seasons[:limit]):
        sid = s["sid"]
        r = subprocess.run(["curl", "-s", "--max-time", "20", "--proxy", PROXY,
                            "-H", f"User-Agent: {UA}", "-H", "Referer: https://www.bilibili.com/",
                            f"https://api.bilibili.com/pgc/view/web/season?season_id={sid}"],
                           capture_output=True, text=True)
        try:
            eps = (json.loads(r.stdout).get("result") or {}).get("episodes") or []
        except Exception:
            continue
        if len(eps) > 60: continue
        got = 0
        for ep in eps[-30:]:
            aid, cid, ep_id = ep.get("aid"), ep.get("cid"), ep.get("id")
            if not (aid and cid): continue
            langs = get_langs(aid, cid)
            conn.execute("INSERT OR REPLACE INTO bili_sub_langs (season_id,ep_id,langs) VALUES (?,?,?)",
                         (sid, ep_id, ",".join(langs)))
            if langs: got += 1
            total += 1
            time.sleep(0.3)
        conn.commit()
        print(f"[{si+1}/{limit}] ss{sid} {s['title'][:25]} eps={len(eps)} with_langs={got}", flush=True)
    print(f"\ndone, checked {total} eps")
    conn.close()

if __name__ == "__main__":
    main()
