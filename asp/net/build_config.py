#!/usr/bin/env python3
# Merge Taiwan nodes from free clash subscriptions into a mihomo config.
import sys, os, re, yaml, hashlib

SRC_DIR = "/workspace/tw-proxy/subscriptions"
OUT = "/workspace/tw-proxy/config.yaml"
PORT = 17895
CTRL = 9097

TW_KEYS = ["台湾", "台灣", "taiwan", "🇹🇼", "taipei", "台北", "tw_speednode", "tw-", " tw ", "_tw_"]

def is_tw(name: str) -> bool:
    n = name.lower()
    if any(k in n for k in TW_KEYS):
        return True
    # standalone TW token (e.g. "TW 01", "TW_speednode", "TW|")
    return re.search(r'(^|[\s_|/\-])tw([\s_|/\-]|\d|$)', n) is not None

def main():
    proxies = []
    seen = set()
    for fn in sorted(os.listdir(SRC_DIR)):
        p = os.path.join(SRC_DIR, fn)
        if not os.path.isfile(p):
            continue
        try:
            doc = yaml.safe_load(open(p, encoding="utf-8"))
        except Exception as e:
            print(f"skip {fn}: {e}", file=sys.stderr)
            continue
        if not isinstance(doc, dict):
            continue
        for pr in (doc.get("proxies") or []):
            if not isinstance(pr, dict):
                continue
            name = str(pr.get("name", ""))
            if not is_tw(name):
                continue
            # normalize & dedup by server+port+type
            key = (pr.get("type"), pr.get("server"), pr.get("port"))
            if key in seen:
                continue
            seen.add(key)
            # clean name to ascii-safe-ish unique label
            idx = len(proxies) + 1
            pr = dict(pr)
            pr["name"] = f"TW{idx:02d} {name[:24]}"
            proxies.append(pr)
    if not proxies:
        print("no TW nodes found", file=sys.stderr)
        sys.exit(1)

    names = [p["name"] for p in proxies]
    cfg = {
        "mixed-port": PORT,
        "allow-lan": False,
        "mode": "rule",
        "log-level": "warning",
        "external-controller": f"127.0.0.1:{CTRL}",
        "dns": {
            "enable": True,
            "enhanced-mode": "fake-ip",
            "nameserver": ["8.8.8.8", "1.1.1.1"],
        },
        "proxies": proxies,
        "proxy-groups": [
            {"name": "TW-AUTO", "type": "url-test", "url": "https://ipinfo.io/json",
             "interval": 300, "tolerance": 100, "proxies": names},
            {"name": "TW", "type": "select", "proxies": ["TW-AUTO"] + names},
        ],
        "rules": ["MATCH,TW"],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)
    print(f"wrote {OUT}: {len(proxies)} TW nodes")

if __name__ == "__main__":
    main()
