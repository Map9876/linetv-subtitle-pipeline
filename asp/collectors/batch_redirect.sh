#!/usr/bin/env bash
# 浏览器内批量 fetch 3000 个 bvid 的 redirect_url，分批存结果
set -e
cd /workspace
SESS=vp
JS=$(cat /tmp/batch_fetch.js)
mkdir -p /tmp/batch_results
for i in $(seq 0 14); do
  f="/tmp/bv_batch_${i}.json"
  [ -f "$f" ] || continue
  BV=$(cat "$f")
  echo "=== batch $i ==="
  npx --yes agent-browser eval "window.__BVIDS__=$BV; window.__RESULT__=null; 'ok'" --session $SESS >/dev/null 2>&1
  npx --yes agent-browser eval "$JS" --session $SESS >/dev/null 2>&1
  npx --yes agent-browser eval "JSON.stringify(window.__RESULT__||[])" --session $SESS > "/tmp/batch_results/r${i}.txt" 2>&1
  python3 -c "
import json
s=open('/tmp/batch_results/r${i}.txt').read().strip()
try:
    d=json.loads(json.loads(s))
    print(f'  batch $i: {len(d)} 条, redirect {sum(1 for x in d if x.get(\"redirect\"))}')
except Exception as e: print(f'  batch $i parse err', str(e)[:50])
"
  sleep 2
done
echo "=== 合并 ==="
python3 -c "
import json,glob
allr=[]
for f in sorted(glob.glob('/tmp/batch_results/r*.txt')):
    s=open(f).read().strip()
    try: allr+=json.loads(json.loads(s))
    except: pass
json.dump(allr,open('/tmp/all_redirects.json','w'),ensure_ascii=False)
print('total:',len(allr),'with redirect:',sum(1 for x in allr if x.get('redirect')))
"
