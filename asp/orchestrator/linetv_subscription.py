#!/usr/bin/env python3
"""LINE TV 字幕预约下载系统 (cron-driven)。

流程：
1. 拉 release-schedule + homepage/upcoming → 当前所有动漫（含未来上架）
2. 新番：加入 watchlist，从第1集补下到 currentEps（"之前没下的从第1集下完"）
3. 已有番：currentEps 增长 → 补新增集
4. 每集按 weekday+timeOfWeekday 算下次更新时间（+7天递推）→ download_queue scheduled_at
5. bgm id 补偿：用 bangumi-data 标题匹配填 bgm_id（固定标识）

用法:
  python3 linetv_subscription.py sync      # 同步列表 + 生成下载队列 + 预约
  python3 linetv_subscription.py due       # 下载所有到期的任务
  python3 linetv_subscription.py status    # 查看状态
"""
import sys, os, json, re, sqlite3, urllib.request, urllib.parse, datetime

sys.path.insert(0, "/workspace/asp")
APP_ID = "062097f1b1f34e11e7f82aag22000aee"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
PROXY = "http://127.0.0.1:17895"
DB = "/workspace/asp/db/asp.sqlite"
OUT = "/workspace/asp/data/subtitles"
OP = urllib.request.build_opener(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))

def api_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json", "Referer": "https://www.linetv.tw/"})
    return json.loads(OP.open(req, timeout=30).read().decode("utf-8"))

def init_tables(conn):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS watchlist (
      drama_id INTEGER PRIMARY KEY, bgm_id INTEGER, name TEXT, weekday INTEGER,
      time_of_weekday TEXT, current_eps INTEGER, total_eps INTEGER, status TEXT,
      show_start TEXT, first_seen TEXT, last_sync TEXT
    );
    CREATE TABLE IF NOT EXISTS download_queue (
      drama_id INTEGER, ep INTEGER, title TEXT, status TEXT DEFAULT 'pending',
      scheduled_at TEXT, downloaded_at TEXT, path TEXT,
      PRIMARY KEY (drama_id, ep)
    );
    """)
    conn.commit()

def get_anime():
    rs = api_json("https://api.linetv.tw/v1/cms/release-schedule")
    anime = [x for x in rs["datas"] if "動畫" in (x.get("channelName") or [])]
    return anime

def load_bgm_index():
    """bangumi-data 标题 → bgm_id（用 bangumi site 的 id）"""
    idx = {}
    for f in ["/tmp/bd/2026_07.json", "/tmp/bd/2026_10.json", "/tmp/bd/2027_01.json"]:
        if not os.path.exists(f):
            continue
        for it in json.load(open(f, encoding="utf-8")):
            names = [it.get("title", "")]
            tt = it.get("titleTranslate", {}) or {}
            names += tt.get("zh-Hant", []) or []
            names += tt.get("zh-Hans", []) or []
            bgm = next((s.get("id") for s in it.get("sites", []) if s.get("site") == "bangumi"), None)
            for n in names:
                if n:
                    idx[re.sub(r'\s+', '', n).lower()] = bgm
    return idx

def norm(s):
    s = re.sub(r'[（(].*?[)）]', '', s.lower())
    s = re.sub(r'(第[一二三四五六七八九十0-9]+季|season\s*\d+|s\d+|\d+)$', '', s)
    return re.sub(r'[^a-z0-9\u4e00-\u9fff\u3040-\u30ff]', '', s)

def match_bgm(name, idx):
    k = norm(name)
    if k in idx:
        return idx[k]
    for kk, v in idx.items():
        if kk and (kk in k or k in kk):
            return v
    return None

def next_air_time(weekday, time_str, now=None):
    """算下次放送时间（weekday 1=周一..7=周日, time HH:MM），若已过则 +7天。"""
    now = now or datetime.datetime.now()
    if not weekday or not time_str:
        return None
    h, m = [int(x) for x in time_str.split(":")]
    today_wd = now.isoweekday()
    delta = (weekday - today_wd) % 7
    target = now.replace(hour=h, minute=m, second=0, microsecond=0) + datetime.timedelta(days=delta)
    if target <= now:
        target += datetime.timedelta(days=7)
    return target.isoformat()

def sync():
    conn = sqlite3.connect(DB)
    init_tables(conn)
    anime = get_anime()
    bgm_idx = load_bgm_index()
    now = datetime.datetime.now().isoformat()
    new_w, new_ep = 0, 0
    for a in anime:
        did = a["dramaId"]
        row = conn.execute("SELECT * FROM watchlist WHERE drama_id=?", (did,)).fetchone()
        cur = a.get("currentEps") or 0
        wd = (a.get("weekday") or [None])[0]
        air = next_air_time(wd, a.get("timeOfWeekday"))
        if not row:
            bgm = match_bgm(a["name"], bgm_idx)
            conn.execute("INSERT INTO watchlist VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         (did, bgm, a["name"], wd, a.get("timeOfWeekday"), cur, a.get("totalEps"),
                          a.get("displayStatusText"), a.get("showStart"), now, now))
            new_w += 1
            # 新番：从第1集补下到 currentEps（历史集立即下，不预约到未来）
            for ep in range(1, cur + 1):
                conn.execute("INSERT OR IGNORE INTO download_queue (drama_id, ep, title, status, scheduled_at) VALUES (?,?,?,?,?)",
                             (did, ep, a.get("name"), "pending", now))
                new_ep += 1
        else:
            old_cur = row[5] or 0
            conn.execute("UPDATE watchlist SET current_eps=?, total_eps=?, status=?, last_sync=? WHERE drama_id=?",
                         (cur, a.get("totalEps"), a.get("displayStatusText"), now, did))
            # currentEps 增长 → 补新集（已播出，立即下）
            for ep in range(old_cur + 1, cur + 1):
                conn.execute("INSERT OR IGNORE INTO download_queue (drama_id, ep, title, status, scheduled_at) VALUES (?,?,?,?,?)",
                             (did, ep, a.get("name"), "pending", now))
                new_ep += 1
    conn.commit()
    print(f"sync: {len(anime)} anime, new watchlist {new_w}, new episodes queued {new_ep}")
    conn.close()

def due():
    conn = sqlite3.connect(DB)
    init_tables(conn)
    rows = conn.execute("""SELECT q.drama_id,q.ep,q.title,w.name FROM download_queue q
        JOIN watchlist w ON q.drama_id=w.drama_id
        WHERE q.status='pending' AND q.scheduled_at <= datetime('now')""").fetchall()
    print(f"due: {len(rows)} episodes")
    ok = 0
    for did, ep, title, name in rows:
        # 调 v2 拿字幕直链并下载
        params = {"appId": APP_ID, "device": "desktop_web", "instanceId": "", "sessionId": "",
                  "chocomemberId": "", "productType": "VOD", "os": "", "version": "1.0.0", "embeddedSubtitle": "true"}
        api = f"https://www.linetv.tw/api/part/v2/{did}/eps/{ep}/part?" + urllib.parse.urlencode(params)
        try:
            data = api_json(api)
            subs = (data.get("sourceInfo") or {}).get("subtitles") or []
            if not subs:
                conn.execute("UPDATE download_queue SET status='no_sub' WHERE drama_id=? AND ep=?", (did, ep))
                continue
            safe = re.sub(r'[\\/:*?"<>|]', "_", name or str(did))
            folder = os.path.join(OUT, safe)
            os.makedirs(folder, exist_ok=True)
            paths = []
            for s in subs:
                loc = s.get("localeCode", "und")
                fn = os.path.join(folder, f"{safe}.E{ep:02d}.{loc}.vtt")
                req = urllib.request.Request(s["url"], headers={"User-Agent": UA, "Referer": f"https://www.linetv.tw/drama/{did}/eps/{ep}"})
                body = OP.open(req, timeout=30).read()
                open(fn, "wb").write(body)
                paths.append(fn)
            conn.execute("UPDATE download_queue SET status='downloaded', downloaded_at=datetime('now'), path=? WHERE drama_id=? AND ep=?",
                         ("|".join(paths), did, ep))
            ok += 1
            print(f"  OK {safe} E{ep:02d} ({len(paths)} subs)", flush=True)
        except Exception as e:
            print(f"  ERR {did} E{ep}: {str(e)[:50]}", flush=True)
        conn.commit()
    print(f"downloaded: {ok}")
    conn.close()

def status():
    conn = sqlite3.connect(DB)
    init_tables(conn)
    print("watchlist:", conn.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0])
    print("bgm matched:", conn.execute("SELECT COUNT(*) FROM watchlist WHERE bgm_id IS NOT NULL").fetchone()[0])
    for r in conn.execute("SELECT status,COUNT(*) FROM download_queue GROUP BY status"):
        print(f"  queue {r[0]}: {r[1]}")
    conn.close()

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"sync": sync, "due": due, "status": status}[cmd]()
