#!/usr/bin/env python3
"""给 bglobal_full 表补 bgm_id（改进匹配：归一化 + 去季号 + 双向包含 + 日文原名）。"""
import json, glob, re, sqlite3, os

def norm(s):
    s = (s or "").lower()
    s = re.sub(r'[（(].*?[)）]', '', s)
    s = re.sub(r'(第[一二三四五六七八九十0-9]+季|season\s*\d+|s\d+|\d+)$', '', s)
    s = re.sub(r'[\s　\-—:：·・!！?？~～\'"」「\u3000]+', '', s)
    return s

def load_index():
    idx = {}
    for f in glob.glob("/tmp/bd/*.json"):
        try:
            items = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(items, list):
            continue
        for it in items:
            tt = it.get("titleTranslate", {}) or {}
            names = [it.get("title", "")]
            for k in ["zh-Hant", "zh-Hans", "ja", "en"]:
                names += tt.get(k, []) or []
            bgm = next((s.get("id") for s in it.get("sites", []) if s.get("site") == "bangumi"), None)
            if not bgm:
                continue
            for n in names:
                k = norm(n)
                if k:
                    idx.setdefault(k, bgm)
    return idx

def match(title, origin, idx):
    for n in [origin, title]:
        k = norm(n)
        if not k:
            continue
        if k in idx:
            return idx[k]
        # 包含匹配：要求候选名长度 >= 6，且去掉季号后主名相等（避免 S1/S2 混淆）
        for kk, v in idx.items():
            if len(kk) >= 6 and len(k) >= 6:
                # 只取主名部分（去季号）比较
                kn = re.sub(r'(season|part|movie|\d+)$', '', kk)
                mn = re.sub(r'(season|part|movie|\d+)$', '', k)
                if kn and mn and (kn == mn or (len(kn) >= 8 and kn in mn) or (len(mn) >= 8 and mn in kn)):
                    return v
    return None

def main():
    idx = load_index()
    print(f"bangumi index: {len(idx)} names")
    conn = sqlite3.connect("/workspace/asp/db/asp.sqlite")
    rows = conn.execute("SELECT season_id,title,origin_name FROM bglobal_full WHERE bgm_id IS NULL").fetchall()
    print(f"to match: {len(rows)}")
    ok = 0
    for sid, title, origin in rows:
        bgm = match(title, origin, idx)
        if bgm:
            conn.execute("UPDATE bglobal_full SET bgm_id=? WHERE season_id=?", (bgm, sid))
            ok += 1
            print(f"  {sid} {title[:30]} -> bgm {bgm}")
    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM bglobal_full WHERE bgm_id IS NOT NULL").fetchone()[0]
    print(f"\nmatched {ok} new; total with bgm: {total}")
    conn.close()

if __name__ == "__main__":
    main()
