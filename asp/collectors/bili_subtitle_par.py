#!/usr/bin/env python3
"""并行字幕下载（4 会话）。只下 bili_sub_langs 里有记录的语言。
用法: python3 bili_subtitle_par.py [并发数]
"""
import json, subprocess, sqlite3, time, os, re, sys, threading, queue

DB = "/workspace/asp/db/asp.sqlite"
OUT = "/workspace/asp/data/bili_subs"
PROXY = "http://127.0.0.1:17900"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
CODE2NAME = {"zh": "中文", "zh-Hant": "中文（繁體）", "en": "English", "ja": "日本語",
             "th": "ภาษาไทย", "ms": "Bahasa Melayu", "id": "Bahasa Indonesia",
             "vi": "Tiếng Việt", "ar": "العربية", "pt": "Português", "es": "Español"}
HOOK = """window.__SUBHOOK__=[];if(!window.__SUBH__){window.__SUBH__=1;const of=window.fetch;window.fetch=function(...a){const u=String((a[0]&&a[0].url)||a[0]||'');if(/aisubtitle/.test(u))window.__SUBHOOK__.push(u);return of.apply(this,a)}};'h'"""

def ab(sess, *args, timeout=60):
    r = subprocess.run(["npx", "--yes", "agent-browser"] + list(args) + ["--session", sess],
                       capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr

def ev(sess, js, timeout=40):
    return ab(sess, "eval", js, timeout=timeout)

def dl_ep(sess, conn, sid, ep_id, want_codes):
    os.makedirs(os.path.join(OUT, str(sid)), exist_ok=True)
    ab(sess, "open", f"https://www.bilibili.com/bangumi/play/ep{ep_id}", "--proxy", PROXY,
       "--user-agent", UA, timeout=90)
    for _ in range(8):
        time.sleep(2)
        if "播放/暂停" in ab(sess, "snapshot", "-i"):
            break
    ev(sess, HOOK)
    ev(sess, "(()=>{const v=document.querySelector('video');if(v){v.muted=true;v.play();}return 'p'})()")
    time.sleep(3)
    got = 0
    for code in want_codes:
        name = CODE2NAME.get(code)
        if not name: continue
        # 已下载跳过
        fn = os.path.join(OUT, str(sid), f"{ep_id}.{code}.ass")
        if os.path.exists(fn) and os.path.getsize(fn) > 500:
            got += 1; continue
        snap = ab(sess, "snapshot", "-i")
        mm = re.search(r'generic "字幕" \[ref=(e\d+)\]', snap)
        if mm:
            ab(sess, "click", "@" + mm.group(1)); time.sleep(1)
            snap = ab(sess, "snapshot", "-i")
        mm2 = re.search(r'generic "' + re.escape(name) + r'" \[ref=(e\d+)\]', snap)
        if not mm2: continue
        ab(sess, "click", "@" + mm2.group(1)); time.sleep(2)
        out = ev(sess, "JSON.stringify(window.__SUBHOOK__||[])")
        urls = re.findall(r'//aisubtitle\.hdslb\.com[^"\\]+\.ass\?auth_key=[^"\\]+', out)
        if not urls: continue
        url = "https:" + urls[-1]
        r = subprocess.run(["curl", "-s", "--max-time", "25", "-H", f"User-Agent: {UA}",
                            "-H", "Referer: https://www.bilibili.com/", url, "-o", fn, "-w", "%{http_code}"],
                           capture_output=True, text=True)
        if r.stdout.strip() == "200" and os.path.exists(fn):
            body = open(fn, "rb").read()
            conn.execute("INSERT OR REPLACE INTO bili_sub_progress (season_id,ep_id,lang,status,path,size,dialogue_count) VALUES (?,?,?,?,?,?,?)",
                         (sid, ep_id, name, "done", fn, len(body), body.count(b"Dialogue:")))
            conn.commit(); got += 1
    return got

def worker(sess, q, conn_lock):
    conn = sqlite3.connect(DB)
    while True:
        try: item = q.get_nowait()
        except queue.Empty: break
        sid, ep_id, codes = item
        try:
            n = dl_ep(sess, conn, sid, ep_id, codes)
            print(f"  [{sess}] ss{sid} ep{ep_id} got {n}/{len(codes)}", flush=True)
        except Exception as e:
            print(f"  [{sess}] ss{sid} ep{ep_id} ERR {str(e)[:50]}", flush=True)
        conn.close(); conn = sqlite3.connect(DB)
    conn.close()

def main():
    nworkers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    conn = sqlite3.connect(DB)
    # 取有语言但未下载完的集
    rows = conn.execute("""
    SELECT l.season_id, l.ep_id, l.langs FROM bili_sub_langs l
    WHERE l.langs != ''
    """).fetchall()
    q = queue.Queue()
    total_eps = 0
    for sid, ep_id, langs in rows:
        codes = [c for c in langs.split(",") if c]
        done = conn.execute("SELECT COUNT(*) FROM bili_sub_progress WHERE season_id=? AND ep_id=? AND status='done'",
                            (sid, ep_id)).fetchone()[0]
        if done >= len(codes): continue
        q.put((sid, ep_id, codes)); total_eps += 1
    print(f"待下载集数: {total_eps}, 并发 {nworkers}", flush=True)
    lock = threading.Lock()
    threads = [threading.Thread(target=worker, args=(f"par{i}", q, lock)) for i in range(nworkers)]
    for t in threads: t.start()
    for t in threads: t.join()
    n = conn.execute("SELECT COUNT(*) FROM bili_sub_progress WHERE status='done'").fetchone()[0]
    print(f"\nDONE total subs: {n}")
    conn.close()

if __name__ == "__main__":
    main()
