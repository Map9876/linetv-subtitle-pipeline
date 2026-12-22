#!/usr/bin/env python3
"""解析番剧更新时间 + 生成精确 cron 条目。
update_desc: "每周一21:00更新" / "每周日02:00更新" / "每周六00:00更新"
输出: crontab 片段（发布后 1 分钟触发）
"""
import sqlite3, re, sys

DB = "/workspace/asp/db/asp.sqlite"
WD = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '日': 7, '天': 7}

def parse_desc(desc):
    """返回 (weekday 1-7, hour, minute) 或 None"""
    if not desc: return None
    m = re.search(r'周([一二三四五六日天])\s*(\d{1,2}):(\d{2})', desc)
    if not m: return None
    return WD[m.group(1)], int(m.group(2)), int(m.group(3))

def main():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT season_id,title,update_desc,is_finish FROM up_anime WHERE is_finish=0").fetchall()
    lines = ["# 自动生成：番剧精确更新调度（发布后 1 分钟下载）", "SHELL=/bin/sh", "PATH=/usr/local/bin:/usr/bin:/bin"]
    parsed = 0
    for sid, title, desc, fin in rows:
        p = parse_desc(desc)
        if not p:
            continue
        wd, h, mi = p
        # +1 分钟
        mi += 1
        if mi >= 60: mi -= 60; h = (h + 1) % 24
        lines.append(f"{mi} {h} * * {wd} cd /workspace/asp && python3 collectors/dl_one.py {sid}  # {title[:30]}")
        parsed += 1
    out = "/workspace/asp/orchestrator/crontab_anime.txt"
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"生成 {parsed} 条 cron → {out}")
    print("\n".join(lines[:8]))

if __name__ == "__main__":
    main()
