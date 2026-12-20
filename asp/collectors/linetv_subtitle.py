#!/usr/bin/env python3
# LINE TV (原 KKTV) 字幕直取：绕过前端，直接调 v2 part 接口拿签名 VTT 直链并下载。
# 用法: python3 fetch_linetv.py "<linetv drama url or drama_id>" [ep] [--proxy http://127.0.0.1:17895]
import sys, os, re, json, argparse, urllib.request, urllib.parse

APP_ID = "062097f1b1f34e11e7f82aag22000aee"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
OUT_DIR = "/workspace/tw-proxy/downloads"

def opener(proxy):
    if proxy:
        h = urllib.request.ProxyHandler({"http": proxy, "https": proxy})
        return urllib.request.build_opener(h)
    return urllib.request.build_opener()

def get_json(op, url, referer):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "application/json", "Referer": referer,
    })
    with op.open(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="LINE TV drama url or numeric drama_id")
    ap.add_argument("ep", nargs="?", type=int, default=1)
    ap.add_argument("--proxy", default="http://127.0.0.1:17895")
    ap.add_argument("--out", default=OUT_DIR)
    a = ap.parse_args()

    m = re.search(r"/drama/(\d+)", a.target)
    drama_id = m.group(1) if m else a.target
    referer = f"https://www.linetv.tw/drama/{drama_id}/eps/{a.ep}"

    params = {
        "appId": APP_ID, "device": "desktop_web", "instanceId": "", "sessionId": "",
        "chocomemberId": "", "productType": "VOD", "os": "", "version": "1.0.0",
        "embeddedSubtitle": "true",
    }
    api = f"https://www.linetv.tw/api/part/v2/{drama_id}/eps/{a.ep}/part?" + urllib.parse.urlencode(params)
    op = opener(a.proxy)
    data = get_json(op, api, referer)

    name = data.get("dramaInfo", {}).get("name", f"linetv_{drama_id}")
    subs = (data.get("sourceInfo", {}) or {}).get("subtitles") or []
    print(f"剧名: {name}  第{a.ep}集  title={data.get('epsInfo',{}).get('title')}")
    if not subs:
        print("无字幕轨")
        return
    os.makedirs(a.out, exist_ok=True)
    safe = re.sub(r'[\\/:*?"<>|]', "_", name)
    for s in subs:
        loc = s.get("localeCode", "und")
        url = s["url"]
        fn = os.path.join(a.out, f"{safe}.E{a.ep:02d}.{loc}.vtt")
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer})
        with op.open(req, timeout=30) as r:
            body = r.read()
        open(fn, "wb").write(body)
        print(f"[{loc}] {len(body)} bytes -> {fn}")
        print(f"  直链: {url}")

if __name__ == "__main__":
    main()
