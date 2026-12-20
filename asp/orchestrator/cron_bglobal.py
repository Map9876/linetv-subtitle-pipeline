#!/usr/bin/env python3
"""B-Global 定时增量扫描（cron 3-6h）。
每次跑：只抓最近年份（当年+下一年）的列表新增/更新，补详情+封面+bgm，不重抓全量老数据。
"""
import sys, os, sqlite3, json, time
sys.path.insert(0, "/workspace/asp/collectors")

def main():
    # 复用 bglobal_full 的抓取逻辑，但只扫最近年份
    os.environ["YEAR_FROM"] = "2027"
    os.environ["YEAR_TO"] = "2025"
    import bglobal_full
    bglobal_full.main()

    # 补 bgm
    import bgm_match
    bgm_match.main()

    # 记录扫描时间
    conn = sqlite3.connect("/workspace/asp/db/asp.sqlite")
    conn.execute("CREATE TABLE IF NOT EXISTS scan_log (ts TEXT, rows INTEGER, note TEXT)")
    conn.execute("INSERT INTO scan_log VALUES (datetime('now'), (SELECT COUNT(*) FROM bglobal_full), 'cron incremental')")
    conn.commit()
    print("cron scan done:", conn.execute("SELECT COUNT(*) FROM bglobal_full").fetchone()[0], "rows")
    conn.close()

if __name__ == "__main__":
    main()
