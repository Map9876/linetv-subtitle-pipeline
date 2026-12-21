#!/usr/bin/env python3
"""带 WBI 签名抓 B站 UP 主投稿列表（不需登录）。
算法见 research/bilibili-api-collect/docs/misc/sign/wbi.md
"""
import json, subprocess, hashlib, time, urllib.parse, sys

PROXY = "http://127.0.0.1:17900"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
MIXIN_TAB = [46,47,18,2,53,8,23,32,15,50,10,31,58,3,45,35,27,43,5,49,33,9,42,19,29,28,14,39,12,38,41,13,37,48,7,16,24,55,40,61,26,17,0,1,60,51,30,4,22,25,54,21,56,59,6,63,57,62,11,36,20,34,44,52]

import os
def _buvid():
    try:
        l=open("/tmp/buvid.txt").read().split("\n")
        return l[0].strip(), (l[1].strip() if len(l)>1 else "")
    except Exception:
        return "", ""
B3,B4=_buvid()

def curl(url, referer="https://space.bilibili.com/"):
    cmd = ["curl", "-s", "--max-time", "20", "--proxy", PROXY,
           "-H", f"User-Agent: {UA}", "-H", f"Referer: {referer}",
           "-H", "Accept: application/json", "-H", "Origin: https://space.bilibili.com",
           "-H", f"Cookie: buvid3={B3}; buvid4={B4}", url]
    return subprocess.run(cmd, capture_output=True).stdout.decode("utf-8", "replace")

def get_wbi_keys():
    d = json.loads(curl("https://api.bilibili.com/x/web-interface/nav", "https://www.bilibili.com/"))
    wbi = (d.get("data") or {}).get("wbi_img") or {}
    img = wbi.get("img_url", "").rsplit("/", 1)[-1].split(".")[0]
    sub = wbi.get("sub_url", "").rsplit("/", 1)[-1].split(".")[0]
    return img, sub

def mixin_key(img, sub):
    raw = img + sub
    return "".join(raw[i] for i in MIXIN_TAB)[:32]

def sign(params, mk):
    params = dict(params)
    params["wts"] = int(time.time())
    items = sorted(params.items())
    # encodeURIComponent 风格：大写十六进制、空格 %20
    q = "&".join(f"{urllib.parse.quote(str(k), safe='')}={urllib.parse.quote(str(v), safe='')}" for k, v in items)
    params["w_rid"] = hashlib.md5((q + mk).encode()).hexdigest()
    return params

def main():
    mid = sys.argv[1] if len(sys.argv) > 1 else "2108362413"
    img, sub = get_wbi_keys()
    mk = mixin_key(img, sub)
    print(f"img={img[:12]}... sub={sub[:12]}... mixin={mk[:12]}...", flush=True)

    all_v = []
    for pn in range(1, 60):
        params = sign({"mid": mid, "ps": 30, "pn": pn, "order": "pubdate", "platform": "web"}, mk)
        qs = "&".join(f"{k}={urllib.parse.quote(str(v), safe='')}" for k, v in params.items())
        raw = curl(f"https://api.bilibili.com/x/space/wbi/arc/search?{qs}")
        try:
            d = json.loads(raw)
        except Exception:
            print(f"  pn={pn} parse fail: {raw[:100]}"); break
        if d.get("code") != 0:
            print(f"  pn={pn} code={d.get('code')} msg={d.get('message')}"); break
        vlist = ((d.get("data") or {}).get("list") or {}).get("vlist") or []
        if not vlist:
            break
        for v in vlist:
            all_v.append({"bvid": v.get("bvid"), "aid": v.get("aid"), "title": v.get("title"),
                          "created": v.get("created"), "length": v.get("length"),
                          "play": v.get("play")})
        print(f"  pn={pn} +{len(vlist)} total={len(all_v)}", flush=True)
        if len(vlist) < 30:
            break
        time.sleep(0.4)

    json.dump(all_v, open("/workspace/docs/linetv-subtitle/up_2108362413_videos.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\ntotal videos: {len(all_v)}")
    for v in all_v[:10]:
        print(" ", v["bvid"], v["title"][:40])

if __name__ == "__main__":
    main()
