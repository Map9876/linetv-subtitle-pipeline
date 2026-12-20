#!/usr/bin/env python3
"""同步翻译 PV —— 标题翻译器（可插拔 AI 后端）。
后端优先级：CNB AI (v2) → 7892 中继 → 本地 7863。
当前这些接口可能不可用（402/401），脚本会检测并跳过，标记 pending，等接口恢复再跑。
"""
import json, os, sqlite3, urllib.request, subprocess, sys

DB = "/workspace/asp/db/asp.sqlite"
REPO = "kfc50/vllm6"
CNB_TOKEN = os.environ.get("CNB_TOKEN", "")
UA = "CLI/2.141.0 CodeBuddy/2.141.0"
PROMPT = "把这条日文动画PV标题翻译成中文（保留作品名《》、PV/第N弾等格式，只输出译文，不要解释）：\n"

def translate_cnb(text, model="hy4flash"):
    url = f"https://api.cnb.cool/{REPO}/-/ai-ide/v2/chat/completions"
    body = {"model": model, "messages": [{"role": "user", "content": PROMPT + text}], "stream": True}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {CNB_TOKEN}", "User-Agent": UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        buf = ""
        for line in r:
            s = line.decode("utf-8", "replace").strip()
            if s.startswith("data: ") and s[6:] != "[DONE]":
                try:
                    d = json.loads(s[6:])
                    c = d["choices"][0]["delta"].get("content", "")
                    buf += c
                except Exception:
                    pass
        return buf.strip()

def translate_relay(text, model="hy3"):
    url = "https://ykb4nxv8ii-7892.cnb.run/ai/v2/chat/completions"
    body = {"model": model, "messages": [{"role": "user", "content": PROMPT + text}], "stream": True}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        "Authorization": "Bearer test_key", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        buf = ""
        for line in r:
            s = line.decode("utf-8", "replace").strip()
            if s.startswith("data: ") and s[6:] != "[DONE]":
                try:
                    buf += json.loads(s[6:])["choices"][0]["delta"].get("content", "")
                except Exception:
                    pass
        return buf.strip()

def translate(text):
    for fn in [translate_cnb, translate_relay]:
        try:
            out = fn(text)
            if out and len(out) > 2:
                return out, fn.__name__
        except Exception as e:
            print(f"  {fn.__name__} failed: {str(e)[:60]}", flush=True)
    return None, None

def main():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT id,title FROM pv_videos WHERE status='pending_translate' OR title_zh IS NULL").fetchall()
    print(f"pending: {len(rows)}")
    ok = 0
    for vid, title in rows:
        zh, backend = translate(title)
        if zh:
            conn.execute("UPDATE pv_videos SET title_zh=?, status='translated' WHERE id=?", (zh, vid))
            conn.commit()
            ok += 1
            print(f"  [{backend}] {title[:35]} -> {zh[:40]}", flush=True)
        else:
            print(f"  SKIP (no backend): {title[:35]}", flush=True)
            break  # 所有后端都挂了，别浪费时间逐条试
    print(f"translated: {ok}")
    conn.close()

if __name__ == "__main__":
    main()
