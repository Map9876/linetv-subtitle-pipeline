#!/usr/bin/env bash
set -e
cd /workspace
SESS=vp
JS=$(cat /tmp/ep_fetch.js)
mkdir -p /tmp/ep_results
for i in $(seq 0 52); do
  f="/tmp/ep_batch_${i}.json"
  [ -f "$f" ] || continue
  EPS=$(cat "$f")
  echo "=== ep batch $i ==="
  npx --yes agent-browser eval "window.__EPS__=$EPS; window.__EPRES__=null; 'ok'" --session $SESS >/dev/null 2>&1
  npx --yes agent-browser eval "$JS" --session $SESS >/dev/null 2>&1
  npx --yes agent-browser eval "JSON.stringify(window.__EPRES__||[])" --session $SESS > "/tmp/ep_results/r${i}.txt" 2>&1
  python3 -c "
import json
s=open('/tmp/ep_results/r${i}.txt').read().strip()
try:
    d=json.loads(json.loads(s))
    print(f'  batch $i: {len(d)} 条, 有效 {sum(1 for x in d if x.get(\"sid\"))}')
except Exception as e: print(f'  batch $i err', str(e)[:40])
"
  sleep 0.5
done
echo "=== 合并 ==="
python3 -c "
import json,glob
allr=[]
for f in sorted(glob.glob('/tmp/ep_results/r*.txt')):
    s=open(f).read().strip()
    try: allr+=json.loads(json.loads(s))
    except: pass
# 按 season 去重
seasons={}
for x in allr:
    if x.get('sid'): seasons[x['sid']]=x
json.dump(allr,open('/tmp/all_eps.json','w'),ensure_ascii=False)
json.dump(list(seasons.values()),open('/workspace/docs/linetv-subtitle/up_anime_resolved.json','w'),ensure_ascii=False,indent=1)
print('total eps:',len(allr),'| unique seasons:',len(seasons))
for s in list(seasons.values())[:10]: print('  ss'+str(s['sid']),s['title'][:35],'|',s['pub'])
"
