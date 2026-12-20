#!/usr/bin/env python3
"""B-Global 全量采集器 v2：按年份/季度/地区抓全量 + 首播时间 + 封面 + bgm id。

1) 列表 API：ogv/index/items_v2，按 index_year (2000-2027) × area_id 遍历 → 几千部
2) 详情：play/{season_id} 页 SSR → player_date(首播)、origin_name(日文名)、cover、total_episodes
3) 封面：下载 cover (webp) 到本地
4) bgm id：用 origin_name/title 匹配 bangumi-data
"""
import json, subprocess, sqlite3, time, os, re, urllib.request

PROXY = "http://127.0.0.1:17900"
BASE = "https://api.bilibili.tv/intl/gateway/web/v2/ogv/index/items_v2"
DB = "/workspace/asp/db/asp.sqlite"
COVER_DIR = "/workspace/asp/data/covers/bglobal"
OUT = "/workspace/docs/linetv-subtitle/bglobal_full.json"

def curl(url, timeout=25):
    r = subprocess.run(["curl", "-sL", "--max-time", str(timeout), "--proxy", PROXY,
                        "-H", "User-Agent: Mozilla/5.0", "-H", "Referer: https://www.bilibili.tv/en/category", url],
                       capture_output=True)
    return r.stdout.decode("utf-8", "replace")

def fetch_list(index_year, area_id=None, pn=1):
    y = f"[{index_year},{index_year+1})"
    url = f"{BASE}?s_locale=en_US&platform=web&pn={pn}&ps=20&season_type=1,4&index_year={urllib.parse.quote(y)}"
    if area_id:
        url += f"&area_id={area_id}"
    raw = curl(url)
    try:
        d = json.loads(raw)
        return d["data"] if d.get("code") == 0 else None
    except Exception:
        return None

def parse_iife(expr):
    open("/tmp/bg_expr.js", "w", encoding="utf-8").write(f"console.log(JSON.stringify({expr}));")
    r = subprocess.run(["node", "/tmp/bg_expr.js"], capture_output=True, text=True, timeout=20)
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except Exception:
        return None

def fetch_detail(season_id):
    """从 play 页 SSR 拿首播时间/日文名/封面/集数。"""
    html = curl(f"https://www.bilibili.tv/en/play/{season_id}", timeout=20)
    i = html.find("__initialState=")
    if i < 0:
        return {}
    start = i + len("__initialState=")
    j = html.find("</script>", start)
    expr = html[start:j].strip().rstrip(";")
    d = parse_iife(expr)
    if not d:
        return {}
    season = d.get("ogv", {}).get("season", {})
    if isinstance(season, dict) and "_rawValue" in season:
        season = season["_rawValue"]
    if not isinstance(season, dict):
        return {}
    return {
        "player_date": season.get("player_date", ""),
        "player_time": season.get("player_time", ""),
        "origin_name": season.get("origin_name", ""),
        "total_episodes": season.get("total_episodes_text", ""),
        "area_names": season.get("area_names", []),
        "cover": season.get("horizontal_cover") or season.get("vertical_cover") or "",
        "description": (season.get("description") or "")[:200],
    }

def load_bgm_index():
    idx = {}
    for f in ["/tmp/bd/2026_07.json", "/tmp/bd/2026_10.json", "/tmp/bd/2027_01.json"]:
        if not os.path.exists(f):
            continue
        for it in json.load(open(f, encoding="utf-8")):
            tt = it.get("titleTranslate", {}) or {}
            names = [it.get("title", "")] + (tt.get("zh-Hant") or []) + (tt.get("zh-Hans") or []) + (tt.get("ja") or [])
            bgm = next((s.get("id") for s in it.get("sites", []) if s.get("site") == "bangumi"), None)
            for n in names:
                if n:
                    idx[re.sub(r'\s+', '', n).lower()] = bgm
    return idx

def match_bgm(title, origin, idx):
    for n in [origin, title]:
        k = re.sub(r'\s+', '', n or "").lower()
        if k in idx:
            return idx[k]
    return None

def main():
    import urllib.parse
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS bglobal_full (
        season_id INTEGER PRIMARY KEY, title TEXT, origin_name TEXT, bgm_id INTEGER,
        player_date TEXT, player_time TEXT, total_episodes TEXT, area_names TEXT,
        cover_url TEXT, cover_local TEXT, style_list TEXT, season_year INTEGER,
        source TEXT DEFAULT 'self_api', updated_at TEXT DEFAULT (datetime('now')))""")
    conn.commit()
    os.makedirs(COVER_DIR, exist_ok=True)

    bgm_idx = load_bgm_index()
    # 按年份抓全量（2000-2027），order=2 最新优先
    # 可用环境变量 YEAR_FROM/YEAR_TO 限制范围用于测试
    yfrom = int(os.environ.get("YEAR_FROM", "2027"))
    yto = int(os.environ.get("YEAR_TO", "2000"))
    seen = set()
    cards = []
    for year in range(yfrom, yto - 1, -1):
        pn = 1
        year_total = None
        while True:
            data = fetch_list(year, pn=pn)
            if not data:
                break
            if year_total is None:
                year_total = data.get("total", 0)
                print(f"year {year}: total={year_total}", flush=True)
            cs = data.get("cards") or []
            for c in cs:
                sid = c.get("season_id")
                if sid and str(sid).isdigit() and int(sid) not in seen:
                    seen.add(int(sid))
                    cards.append({"season_id": int(sid), "title": c.get("title", ""),
                                  "style_list": c.get("style_list") or [], "year": year})
            if not data.get("has_next") or pn > 100:
                break
            pn += 1
            time.sleep(0.15)
        if year_total == 0:
            continue
    print(f"total unique cards: {len(cards)}", flush=True)

    op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
    for i, c in enumerate(cards):
        sid = c["season_id"]
        det = fetch_detail(sid)
        # 封面下载
        cover_local = ""
        if det.get("cover"):
            ext = ".webp" if "webp" in det["cover"] else ".jpg"
            fn = os.path.join(COVER_DIR, f"{sid}{ext}")
            if not os.path.exists(fn):
                try:
                    req = urllib.request.Request(det["cover"], headers={"User-Agent": "Mozilla/5.0"})
                    body = op.open(req, timeout=15).read()
                    open(fn, "wb").write(body)
                    cover_local = fn
                except Exception:
                    pass
            else:
                cover_local = fn
        bgm = match_bgm(c["title"], det.get("origin_name"), bgm_idx)
        conn.execute("""INSERT OR REPLACE INTO bglobal_full
            (season_id,title,origin_name,bgm_id,player_date,player_time,total_episodes,area_names,cover_url,cover_local,style_list,season_year)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (sid, c["title"], det.get("origin_name", ""), bgm, det.get("player_date", ""),
             det.get("player_time", ""), det.get("total_episodes", ""),
             ",".join(det.get("area_names") or []), det.get("cover", ""), cover_local,
             "|".join(c["style_list"]), c["year"]))
        if (i + 1) % 50 == 0:
            conn.commit()
            print(f"  {i+1}/{len(cards)}", flush=True)
    conn.commit()
    n = conn.execute("SELECT COUNT(*) FROM bglobal_full").fetchone()[0]
    withdate = conn.execute("SELECT COUNT(*) FROM bglobal_full WHERE player_date!=''").fetchone()[0]
    withbgm = conn.execute("SELECT COUNT(*) FROM bglobal_full WHERE bgm_id IS NOT NULL").fetchone()[0]
    print(f"\nbglobal_full: {n} rows, {withdate} with premiere date, {withbgm} with bgm id")
    conn.close()
    json.dump(cards, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
