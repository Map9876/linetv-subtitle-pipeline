#!/usr/bin/env python3
"""生成带语言 icon 筛选的站点数据。
语言 icon：中(zh-Hans) 繁(zh-Hant) 英(en) 泰(th) 马(ms) 印尼(id) 越(vi)
"""
import sqlite3, json, os

DB = "/workspace/asp/db/asp.sqlite"
OUT = "/workspace/.git_push_tmp/docs/site/data.json"
LANG_ICON = {"中文": "中", "中文（繁體）": "繁", "English": "英", "ภาษาไทย": "泰",
             "Bahasa Melayu": "马", "Bahasa Indonesia": "印尼", "Tiếng Việt": "越"}
LANG_ORDER = ["中文", "中文（繁體）", "English", "ภาษาไทย", "Bahasa Melayu", "Bahasa Indonesia", "Tiếng Việt"]

def main():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    rows = c.execute("""
    SELECT s.season_id, s.title, s.origin_name, s.pub_time, s.total_ep, s.cover_url,
      GROUP_CONCAT(DISTINCT p.lang) langs,
      COUNT(DISTINCT p.ep_id) sub_eps
    FROM up_anime s
    LEFT JOIN bili_sub_progress p ON s.season_id=p.season_id AND p.status='done'
    GROUP BY s.season_id
    ORDER BY s.pub_time DESC
    """).fetchall()
    items = []
    for r in rows:
        langs = [l for l in (r["langs"] or "").split(",") if l]
        langs_sorted = [l for l in LANG_ORDER if l in langs]
        items.append({
            "season_id": r["season_id"], "title": r["title"], "origin_name": r["origin_name"] or "",
            "pub_time": r["pub_time"] or "", "total_ep": r["total_ep"] or 0,
            "cover_url": r["cover_url"] or "", "bgm_id": None,
            "langs": langs_sorted, "lang_icons": [LANG_ICON.get(l, l) for l in langs_sorted],
            "sub_eps": r["sub_eps"] or 0,
        })
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"updated": "2026-12-21", "total": len(items), "items": items},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"exported {len(items)} anime")
    # 统计
    from collections import Counter
    lc = Counter()
    for it in items:
        for l in it["langs"]: lc[l] += 1
    print("语言覆盖:", dict(lc))

if __name__ == "__main__":
    main()
