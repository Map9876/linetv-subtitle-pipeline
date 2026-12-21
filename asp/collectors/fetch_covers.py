#!/usr/bin/env python3
"""下载 catalog_all 缺的封面 + 压缩到 240px webp。"""
import sqlite3, urllib.request, os, io
PROXY = "http://127.0.0.1:17900"
op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
COV = "/workspace/asp/data/covers/all"
os.makedirs(COV, exist_ok=True)
import sys
sys.path.insert(0, "/tmp/imgvenv/lib/python3.12/site-packages")
from PIL import Image

c = sqlite3.connect("/workspace/asp/db/asp.sqlite")
rows = c.execute("SELECT source,season_id,cover_url,cover_file FROM catalog_all WHERE cover_url!=''").fetchall()
print("need cover:", len(rows), flush=True)
ok = 0; fail = 0
for src, sid, url, cf in rows:
    fn = f"{src}_{sid}.webp"
    dst = os.path.join(COV, fn)
    if os.path.exists(dst):
        c.execute("UPDATE catalog_all SET cover_file=? WHERE source=? AND season_id=?", (fn, src, sid))
        ok += 1; continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"})
        data = op.open(req, timeout=15).read()
        im = Image.open(io.BytesIO(data)).convert("RGB")
        w, h = im.size
        if w > 240: im = im.resize((240, int(h*240/w)), Image.LANCZOS)
        im.save(dst, "WEBP", quality=55, method=4)
        c.execute("UPDATE catalog_all SET cover_file=? WHERE source=? AND season_id=?", (fn, src, sid))
        ok += 1
    except Exception:
        fail += 1
    if (ok + fail) % 100 == 0:
        c.commit(); print(f"  {ok+fail}/{len(rows)} ok={ok} fail={fail}", flush=True)
c.commit()
print(f"done ok={ok} fail={fail}")
c.close()
