#!/usr/bin/env python3
"""B站番剧字幕批量下载。
流程（每集）：打开 play/ep{ep_id} → 播放 → 点字幕 → 依次点 4 语言 → hook 抓 .ass URL → 下载。
数据落盘：/workspace/asp/data/bili_subs/{season_id}/{ep_id}.{lang}.ass
进度表：bili_sub_progress 表（season_id, ep_id, lang, status, path, size, dialogue_count）
"""
import json, subprocess, sqlite3, time, os, re, sys

DB = "/workspace/asp/db/asp.sqlite"
OUT = "/workspace/asp/data/bili_subs"
SESS = "subdl"
PROXY = "http://127.0.0.1:17900"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
LANGS = ["中文", "中文（繁體）", "English", "Bahasa Indonesia"]
LANG_CODE = {"中文": "zh-Hans", "中文（繁體）": "zh-Hant", "English": "en", "Bahasa Indonesia": "id"}

def ab(*args, timeout=60):
    cmd = ["npx", "--yes", "agent-browser"] + list(args) + ["--session", SESS]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr

def ev(js, timeout=40):
    return ab("eval", js, timeout=timeout)

def init_db():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS bili_sub_progress (
        season_id INTEGER, ep_id INTEGER, lang TEXT, status TEXT DEFAULT 'pending',
        path TEXT, size INTEGER, dialogue_count INTEGER, err TEXT,
        updated_at TEXT DEFAULT (datetime('now')), PRIMARY KEY(season_id, ep_id, lang))""")
    c.commit()
    return c

HOOK_JS = """window.__SUBHOOK__=[];if(!window.__SUBH__){window.__SUBH__=1;const of=window.fetch;window.fetch=function(...a){const u=String((a[0]&&a[0].url)||a[0]||'');if(/aisubtitle/.test(u))window.__SUBHOOK__.push(u);return of.apply(this,a)}};'hooked'"""

def download_ep(conn, season_id, ep_id, ep_title):
    """打开一集，抓 4 语言字幕。"""
    os.makedirs(os.path.join(OUT, str(season_id)), exist_ok=True)
    ab("open", f"https://www.bilibili.com/bangumi/play/ep{ep_id}", "--proxy", PROXY,
       "--user-agent", UA, timeout=90)
    time.sleep(5)
    ev(HOOK_JS)
    # 点播放
    snap = ab("snapshot", "-i")
    m = re.search(r'button "播放/暂停" \[ref=(e\d+)\]', snap)
    if m:
        ab("click", "@" + m.group(1))
        time.sleep(3)
    # 点字幕按钮
    snap = ab("snapshot", "-i")
    m = re.search(r'generic "字幕" \[ref=(e\d+)\]', snap)
    if not m:
        return 0
    ab("click", "@" + m.group(1))
    time.sleep(2)
    got = 0
    for lang in LANGS:
        snap = ab("snapshot", "-i")
        m = re.search(r'generic "' + re.escape(lang) + r'" \[ref=(e\d+)\]', snap)
        if not m:
            continue
        ab("click", "@" + m.group(1))
        time.sleep(2)
        # 读 hook
        out = ev("JSON.stringify(window.__SUBHOOK__||[])")
        urls = re.findall(r'//aisubtitle\.hdslb\.com[^"\\]+\.ass\?auth_key=[^"\\]+', out)
        if not urls:
            continue
        url = "https:" + urls[-1]
        code = LANG_CODE.get(lang, lang)
        fn = os.path.join(OUT, str(season_id), f"{ep_id}.{code}.ass")
        r = subprocess.run(["curl", "-s", "--max-time", "25", "-H", f"User-Agent: {UA}",
                            "-H", "Referer: https://www.bilibili.com/", url, "-o", fn, "-w", "%{http_code}"],
                           capture_output=True, text=True)
        if r.stdout.strip() == "200" and os.path.exists(fn):
            body = open(fn, "rb").read()
            dl = body.count(b"Dialogue:")
            conn.execute("INSERT OR REPLACE INTO bili_sub_progress (season_id,ep_id,lang,status,path,size,dialogue_count) VALUES (?,?,?,?,?,?,?)",
                         (season_id, ep_id, lang, "done", fn, len(body), dl))
            got += 1
        else:
            conn.execute("INSERT OR REPLACE INTO bili_sub_progress (season_id,ep_id,lang,status,err) VALUES (?,?,?,?,?)",
                         (season_id, ep_id, lang, "fail", r.stdout[:50]))
        conn.commit()
    return got

def main():
    conn = init_db()
    # 读 163 部番的 episodes
    seasons = json.load(open("/workspace/docs/linetv-subtitle/up_anime_resolved.json", encoding="utf-8"))
    limit_seasons = int(sys.argv[1]) if len(sys.argv) > 1 else len(seasons)
    total_dl = 0
    for si, s in enumerate(seasons[:limit_seasons]):
        sid = s["sid"]
        # 拿 episodes（用 curl，pgc 接口海外 IP 可用）
        r = subprocess.run(["curl", "-s", "--max-time", "20", "--proxy", PROXY,
                            "-H", f"User-Agent: {UA}", "-H", "Referer: https://www.bilibili.com/",
                            f"https://api.bilibili.com/pgc/view/web/season?season_id={sid}"],
                           capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
            eps = (d.get("result") or {}).get("episodes") or []
        except Exception:
            print(f"[{si+1}/{limit_seasons}] ss{sid} season fetch fail", flush=True)
            continue
        print(f"[{si+1}/{limit_seasons}] ss{sid} {s['title'][:30]} eps={len(eps)}", flush=True)
        for ep in eps:
            ep_id = ep.get("id")
            done = conn.execute("SELECT COUNT(*) FROM bili_sub_progress WHERE season_id=? AND ep_id=? AND status='done'",
                                (sid, ep_id)).fetchone()[0]
            if done >= 4:
                continue
            try:
                n = download_ep(conn, sid, ep_id, ep.get("title"))
                total_dl += n
                print(f"    ep{ep_id} got {n} subs (total {total_dl})", flush=True)
            except Exception as e:
                print(f"    ep{ep_id} ERR {str(e)[:60]}", flush=True)
    print(f"\nDONE total subs: {total_dl}")
    conn.close()

if __name__ == "__main__":
    main()
