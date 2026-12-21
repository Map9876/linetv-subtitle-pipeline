#!/usr/bin/env python3
"""抓 B站 UP 主全部投稿（用无风控的 recArchivesByKeywords 接口）+ 分析合集/番剧结构。
接口: x/series/recArchivesByKeywords?mid=&keywords=&ps=100&pn=N&orderby=pubdate
"""
import json, subprocess, time, sys, os, collections

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
OUT = "/workspace/docs/linetv-subtitle/up_videos.json"

def curl(url):
    r = subprocess.run(["curl", "-s", "--max-time", "20", "-H", f"User-Agent: {UA}",
                        "-H", "Referer: https://space.bilibili.com/", url], capture_output=True)
    try:
        return json.loads(r.stdout.decode("utf-8", "replace"))
    except Exception:
        return None

def main():
    mid = sys.argv[1] if len(sys.argv) > 1 else "2108362413"
    all_a = []
    total = None
    for pn in range(1, 400):
        d = None
        for attempt in range(4):
            d = curl(f"https://api.bilibili.com/x/series/recArchivesByKeywords?mid={mid}&keywords=&ps=100&pn={pn}&orderby=pubdate")
            if d and d.get("code") == 0:
                break
            wait = 8 * (attempt + 1)
            print(f"  pn={pn} retry {attempt+1} after {wait}s (code={d.get('code') if d else 'null'})", flush=True)
            time.sleep(wait)
        if not d or d.get("code") != 0:
            print(f"  pn={pn} FAILED, stop", flush=True)
            break
        data = d.get("data") or {}
        arch = data.get("archives") or []
        if total is None:
            total = (data.get("page") or {}).get("total")
            print(f"total videos: {total}", flush=True)
        if not arch:
            break
        for a in arch:
            all_a.append({"bvid": a.get("bvid"), "aid": a.get("aid"), "title": a.get("title"),
                          "pubdate": a.get("pubdate"), "ctime": a.get("ctime"),
                          "duration": a.get("duration"), "stat": a.get("stat")})
        if pn % 10 == 0:
            print(f"  pn={pn} collected={len(all_a)}", flush=True)
            json.dump(all_a, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)  # 增量保存
        if len(all_a) >= (total or 0):
            break
        time.sleep(2.5)
    json.dump(all_a, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\ncollected {len(all_a)} / {total}")

    # 分析：标题模式（集数编号 vs 番剧名）
    titles = [a["title"] for a in all_a]
    numeric = sum(1 for t in titles if t.strip().replace(".", "").replace(" ", "").isdigit())
    print(f"纯数字标题(集数): {numeric}, 其他: {len(titles)-numeric}")
    # 非数字标题样例（可能是番剧名）
    nonnum = [t for t in titles if not t.strip().replace(".", "").replace(" ", "").isdigit()]
    print("非数字标题样例:", nonnum[:15])

if __name__ == "__main__":
    main()
