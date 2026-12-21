#!/usr/bin/env python3
"""生成 README.md：当前更新中的番剧（进度/更新时间/语言 icon）。"""
import sqlite3, json

DB = "/workspace/asp/db/asp.sqlite"
OUT = "/workspace/.git_push_tmp/README_anime.md"
LANG_ICON = {"中文": "中", "中文（繁體）": "繁", "English": "英", "ภาษาไทย": "泰",
             "Bahasa Melayu": "马", "Bahasa Indonesia": "印尼", "Tiếng Việt": "越"}
LANG_ORDER = ["中文", "中文（繁體）", "English", "ภาษาไทย", "Bahasa Melayu", "Bahasa Indonesia", "Tiếng Việt"]

def main():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    rows = c.execute("""
    SELECT s.season_id, s.title, s.current_ep, s.total_ep, s.update_desc, s.is_finish,
           s.last_ep_time, s.pub_time,
           GROUP_CONCAT(DISTINCT p.lang) langs
    FROM up_anime s
    LEFT JOIN bili_sub_progress p ON s.season_id=p.season_id AND p.status='done'
    GROUP BY s.season_id
    ORDER BY s.is_finish ASC, s.last_ep_time DESC
    """).fetchall()

    lines = []
    lines.append("# 番剧字幕库（B站 PGC 官方字幕）\n")
    lines.append("> 数据来源：B站番剧（PGC）官方外挂字幕，多语言（中/繁/英/泰/马/印尼/越）\n")
    lines.append("> 自动采集：cron 定时更新 ｜ 字幕格式：ASS（含完整时间轴）\n")
    lines.append("")

    # 连载中
    airing = [r for r in rows if not r["is_finish"]]
    finished = [r for r in rows if r["is_finish"]]
    lines.append(f"## 🔴 连载中（{len(airing)} 部）\n")
    lines.append("| 番剧 | 进度 | 更新时间 | 字幕语言 | 最后更新 |")
    lines.append("|---|---|---|---|---|")
    for r in airing:
        langs = [l for l in (r["langs"] or "").split(",") if l]
        icons = " ".join(LANG_ICON.get(l, l) for l in [x for x in LANG_ORDER if x in langs]) or "-"
        prog = f"{r['current_ep'] or 0}/{r['total_ep'] or 0}"
        lines.append(f"| {r['title']} | **{prog}** | {r['update_desc'] or '-'} | {icons} | {(r['last_ep_time'] or '')[:10]} |")
    lines.append("")

    # 已完结
    lines.append(f"## ✅ 已完结（{len(finished)} 部）\n")
    lines.append("| 番剧 | 集数 | 首播 | 字幕语言 |")
    lines.append("|---|---|---|---|")
    for r in finished[:60]:
        langs = [l for l in (r["langs"] or "").split(",") if l]
        icons = " ".join(LANG_ICON.get(l, l) for l in [x for x in LANG_ORDER if x in langs]) or "-"
        lines.append(f"| {r['title']} | {r['total_ep'] or 0} | {(r['pub_time'] or '')[:10]} | {icons} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 语言图例")
    lines.append("")
    lines.append("| 图标 | 语言 |")
    lines.append("|---|---|")
    for l in LANG_ORDER:
        lines.append(f"| {LANG_ICON[l]} | {l} |")
    lines.append("")
    lines.append("## 在线看板")
    lines.append("")
    lines.append("https://map9876.github.io/linetv-subtitle-pipeline/")
    lines.append("")
    lines.append("支持按语言 icon 筛选（点「中」「繁」「英」「泰」「马」「印尼」「越」）。")

    open(OUT, "w", encoding="utf-8").write("\n".join(lines))
    print(f"README generated: {len(airing)} airing, {len(finished)} finished")
    print("\n".join(lines[:12]))

if __name__ == "__main__":
    main()
