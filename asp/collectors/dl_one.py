#!/usr/bin/env python3
"""单番字幕下载（cron 调用，发布后 1 分钟触发）。
用法: python3 dl_one.py <season_id>
流程: 查 current_ep → 找新集 → 查字幕语言 → 有中文下 B-Global 字幕
"""
import json, subprocess, sqlite3, time, os, re, sys

DB = "/workspace/asp/db/asp.sqlite"
OUT = "/workspace/asp/data/bili_subs"
PROXY = "http://127.0.0.1:17900"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
CODE2NAME = {"zh": "中文", "zh-Hant": "中文（繁體）", "en": "English", "ja": "日本語",
             "th": "ภาษาไทย", "ms": "Bahasa Melayu", "id": "Bahasa Indonesia",
             "vi": "Tiếng Việt", "ar": "العربية", "pt": "Português", "es": "Español"}
HOOK = """window.__SUBHOOK__=[];if(!window.__SUBH__){window.__SUBH__=1;const of=window.fetch;window.fetch=function(...a){const u=String((a[0]&&a[0].url)||a[0]||'');if(/aisubtitle/.test(u))window.__SUBHOOK__.push(u);return of.apply(this,a)}};'h'"""

def rv(b, i):
    r = 0; s = 0
    while True:
        x = b[i]; i += 1; r |= (x & 0x7f) << s; s += 7
        if not x & 0x80: break
    return r, i

def parse_pb(b):
    i = 0; out = []
    while i < len(b):
        try: key, i = rv(b, i)
        except: break
        f = key >> 3; wt = key & 7
        if wt == 0: v, i = rv(b, i); out.append((f, wt, v))
        elif wt == 2:
            ln, i = rv(b, i); v = b[i:i+ln]; i += ln; out.append((f, wt, v))
        else: break
    return out

def get_langs(aid, cid):
    url = (f"https://api.bilibili.com/x/v2/subtitle/web/view?oid={cid}&pid={aid}"
           f"&context_ext=%7B%22video_type%22:2,%22season_type%22:1%7D&type=1"
           f"&cur_production_type=0&playlist_switch=0&web_location=1315873")
    r = subprocess.run(["curl", "-s", "--max-time", "15", "--proxy", PROXY,
                        "-H", f"User-Agent: {UA}", "-H", "Referer: https://www.bilibili.com/", url],
                       capture_output=True)
    if not r.stdout or len(r.stdout) < 10: return []
    lst = [v for f, wt, v in parse_pb(r.stdout) if f == 1]
    if not lst: return []
    out = []
    for it in parse_pb(lst[0]):
        d = {}
        for f, wt, v in parse_pb(it[2]):
            if wt == 2:
                try: d[f] = v.decode('utf-8')
                except: pass
            else: d[f] = v
        if d.get(3): out.append(d[3])
    return out

def ab(sess, *args, timeout=60):
    r = subprocess.run(["npx", "--yes", "agent-browser"] + list(args) + ["--session", sess],
                       capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr

def dl_ep(sess, conn, sid, ep_id, codes):
    os.makedirs(os.path.join(OUT, str(sid)), exist_ok=True)
    ab(sess, "open", f"https://www.bilibili.com/bangumi/play/ep{ep_id}", "--proxy", PROXY,
       "--user-agent", UA, timeout=90)
    for _ in range(8):
        time.sleep(2)
        if "播放/暂停" in ab(sess, "snapshot", "-i"): break
    ab(sess, "eval", HOOK)
    ab(sess, "eval", "(()=>{const v=document.querySelector('video');if(v){v.muted=true;v.play();}return 'p'})()")
    time.sleep(3)
    got = 0
    for code in codes:
        name = CODE2NAME.get(code)
        if not name: continue
        fn = os.path.join(OUT, str(sid), f"{ep_id}.{code}.ass")
        if os.path.exists(fn) and os.path.getsize(fn) > 500: got += 1; continue
        snap = ab(sess, "snapshot", "-i")
        mm = re.search(r'generic "字幕" \[ref=(e\d+)\]', snap)
        if mm:
            ab(sess, "click", "@" + mm.group(1)); time.sleep(1)
            snap = ab(sess, "snapshot", "-i")
        mm2 = re.search(r'generic "' + re.escape(name) + r'" \[ref=(e\d+)\]', snap)
        if not mm2: continue
        ab(sess, "click", "@" + mm2.group(1)); time.sleep(2)
        out = ab(sess, "eval", "JSON.stringify(window.__SUBHOOK__||[])")
        urls = re.findall(r'//aisubtitle\.hdslb\.com[^"\\]+\.ass\?auth_key=[^"\\]+', out)
        if not urls: continue
        r = subprocess.run(["curl", "-s", "--max-time", "25", "-H", f"User-Agent: {UA}",
                            "-H", "Referer: https://www.bilibili.com/", "https:" + urls[-1], "-o", fn, "-w", "%{http_code}"],
                           capture_output=True, text=True)
        if r.stdout.strip() == "200" and os.path.exists(fn):
            body = open(fn, "rb").read()
            conn.execute("INSERT OR REPLACE INTO bili_sub_progress (season_id,ep_id,lang,status,path,size,dialogue_count) VALUES (?,?,?,?,?,?,?)",
                         (sid, ep_id, name, "done", fn, len(body), body.count(b"Dialogue:")))
            conn.commit(); got += 1
    return got

def main():
    sid = int(sys.argv[1])
    conn = sqlite3.connect(DB)
    r = subprocess.run(["curl", "-s", "--max-time", "20", "--proxy", PROXY,
                        "-H", f"User-Agent: {UA}", "-H", "Referer: https://www.bilibili.com/",
                        f"https://api.bilibili.com/pgc/view/web/season?season_id={sid}"],
                       capture_output=True, text=True)
    try:
        res = json.loads(r.stdout).get("result") or {}
    except Exception:
        print(f"ss{sid} season fetch fail"); return
    eps = res.get("episodes") or []
    if not eps:
        print(f"ss{sid} no eps"); return
    title = res.get("title", "")
    # 只查最近 3 集（新集）
    total = 0
    for ep in eps[-3:]:
        ep_id, aid, cid = ep.get("id"), ep.get("aid"), ep.get("cid")
        if not (aid and cid): continue
        langs = get_langs(aid, cid)
        conn.execute("INSERT OR REPLACE INTO bili_sub_langs (season_id,ep_id,langs) VALUES (?,?,?)",
                     (sid, ep_id, ",".join(langs)))
        conn.commit()
        if not langs:
            continue
        done = conn.execute("SELECT COUNT(*) FROM bili_sub_progress WHERE season_id=? AND ep_id=? AND status='done'",
                            (sid, ep_id)).fetchone()[0]
        if done >= len(langs): continue
        n = dl_ep("cron", conn, sid, ep_id, langs)
        total += n
        print(f"ss{sid} {title[:25]} ep{ep_id} langs={langs} got={n}", flush=True)
    print(f"ss{sid} done, new subs: {total}")
    conn.close()

if __name__ == "__main__":
    main()
