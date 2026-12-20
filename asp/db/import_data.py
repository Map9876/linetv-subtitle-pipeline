#!/usr/bin/env python3
"""把已验证的散落数据导入 ASP SQLite。"""
import json, os, sys
sys.path.insert(0, "/workspace/asp")
from db import dao

DOCS = "/workspace/docs/linetv-subtitle"

def main():
    dao.init_db()
    conn = dao.connect()
    print("DB initialized:", dao.DB_PATH)

    # 1) 68 部动漫（LINE TV 统计 + 代理商分类）
    classified = json.load(open("/tmp/classified.json", encoding="utf-8"))
    rs = json.load(open("/tmp/api__v1_cms_release-schedule.json", encoding="utf-8"))
    sched = {x["dramaId"]: x for x in rs["datas"]}
    for c in classified:
        did = c["dramaId"]
        s = sched.get(did, {})
        dao.execute(conn, "INSERT OR IGNORE INTO works (id, canonical_title, year) VALUES (?,?,?)",
                    (did, c["name"], s.get("year")))
        dao.execute(conn, "INSERT OR REPLACE INTO agents (work_id, agent, source, confidence, verified_at) VALUES (?,?,?,?,?)",
                    (did, c["agent"], "bahamut/ani_one/section", 1.0, "2026-12-20"))
        wd = s.get("weekday") or []
        dao.execute(conn, "INSERT OR REPLACE INTO schedules (work_id, platform, weekday, time_of_weekday, tz, show_start, is_upcoming, source) VALUES (?,?,?,?,?,?,?,?)",
                    (did, "linetv", wd[0] if wd else None, s.get("timeOfWeekday"), "Asia/Taipei",
                     s.get("showStart"), 1 if s.get("displayStatusText") == "即將上線" else 0, "release-schedule"))
    print(f"  works/schedules/agents: {len(classified)}")

    # 2) 929 篇 aniverse 文章 → jobs 表（当作已完成任务记录，存 payload）
    arts = [json.loads(l) for l in open(f"{DOCS}/aniverse_anime_articles.jsonl", encoding="utf-8")]
    for a in arts:
        dao.execute(conn, "INSERT OR IGNORE INTO jobs (type, target, idem_key, status, attempts, payload) VALUES (?,?,?,?,?,?)",
                    ("aniverse_article", a["url"], "aniv:"+a["url"], "done", 1,
                     json.dumps({"title": a["title"], "date": a["date"], "channels": a["channels"]}, ensure_ascii=False)))
    print(f"  aniverse articles -> jobs: {len(arts)}")

    # 3) 253 个 YouTube 频道 → external_ids（site=youtube）
    ch = json.load(open(f"{DOCS}/aniverse_anime_summary.json", encoding="utf-8"))["channels"]
    for cid, n in ch.items():
        dao.execute(conn, "INSERT OR IGNORE INTO external_ids (work_id, site, external_id) VALUES (?,?,?)",
                    (0, "youtube", cid))
    print(f"  youtube channels -> external_ids: {len(ch)}")

    # 汇总
    for t in ["works", "schedules", "agents", "jobs", "external_ids"]:
        print(f"  {t}: {dao.query(conn, f'SELECT COUNT(*) c FROM {t}')[0]['c']}")
    conn.close()

if __name__ == "__main__":
    main()
