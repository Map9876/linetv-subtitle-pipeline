#!/usr/bin/env python3
import json, urllib.request, urllib.parse, concurrent.futures, sys

PROXY = "http://127.0.0.1:17895"
APP_ID = "062097f1b1f34e11e7f82aag22000aee"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json", "Referer": "https://www.linetv.tw/"})
    with op.open(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def has_sub(drama_id, ep=1):
    params = {"appId": APP_ID, "device": "desktop_web", "instanceId": "", "sessionId": "", "chocomemberId": "", "productType": "VOD", "os": "", "version": "1.0.0", "embeddedSubtitle": "true"}
    url = f"https://www.linetv.tw/api/part/v2/{drama_id}/eps/{ep}/part?" + urllib.parse.urlencode(params)
    try:
        d = get_json(url)
        subs = (d.get("sourceInfo") or {}).get("subtitles") or []
        return len(subs), [s.get("localeCode") for s in subs]
    except Exception as e:
        return -1, [str(e)[:40]]

# 1) release-schedule anime
rs = get_json("https://api.linetv.tw/v1/cms/release-schedule")
anime = [x for x in rs["datas"] if "動畫" in (x.get("channelName") or [])]
# 2) 木棉花 section from channel/2
ch2 = get_json("https://api.linetv.tw/v1/cms/channels/2")
muse_ids = set()
for sec in ch2:
    if "木棉花" in str(sec.get("title", "")):
        for it in (sec.get("datas") or []):
            if it.get("dramaId"):
                muse_ids.add(it["dramaId"])

print(f"anime total: {len(anime)}, 木棉花 section ids: {len(muse_ids)}")

def check(x):
    n, langs = has_sub(x["dramaId"], 1)
    return {**x, "sub_count": n, "sub_langs": langs, "is_muse": x["dramaId"] in muse_ids}

with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    res = list(ex.map(check, anime))

withsub = [r for r in res if r["sub_count"] > 0]
nosub = [r for r in res if r["sub_count"] == 0]
err = [r for r in res if r["sub_count"] < 0]
print(f"\n有字幕: {len(withsub)} / {len(res)}   (无字幕: {len(nosub)}, 报错: {len(err)})")
print(f"木棉花: {sum(1 for r in res if r['is_muse'])} 部, 其中有字幕: {sum(1 for r in res if r['is_muse'] and r['sub_count']>0)}")

# classify
muse = [r for r in res if r["is_muse"]]
print("\n--- 木棉花明细 ---")
for r in muse:
    print(f"  {'✅' if r['sub_count']>0 else '❌'} {r['dramaId']} {r['name'][:24]} sub={r['sub_count']} {r['sub_langs']} {r.get('displayStatusText')}")

print("\n--- 无字幕明细 ---")
for r in nosub:
    print(f"  {r['dramaId']} {r['name'][:24]} {r.get('displayStatusText')}")

json.dump(res, open("/tmp/stats_res.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nsaved /tmp/stats_res.json")
