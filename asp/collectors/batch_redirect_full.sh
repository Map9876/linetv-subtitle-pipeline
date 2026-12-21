#!/usr/bin/env bash
# 浏览器内批量解析 bvid → redirect_url（每批 200，128 批）
# no set -e
cd /workspace
SESS=api
mkdir -p /tmp/redir3
JS='(async()=>{const ids=window.__BVIDS__||[];const out=[];for(let i=0;i<ids.length;i++){const b=ids[i];try{const r=await fetch("https://api.bilibili.com/x/web-interface/view?bvid="+b,{credentials:"include"});const d=await r.json();out.push({b,code:d.code,redirect:(d.data||{}).redirect_url||""})}catch(e){out.push({b,code:-1,redirect:""})}if(i%20===19)await new Promise(r=>setTimeout(r,400))}window.__RESULT__=out;return JSON.stringify({done:out.length})})()'
for i in $(seq 0 508); do
  f="/tmp/bvfull3/b${i}.json"
  [ -f "$f" ] || continue
  [ -f "/tmp/redir3/r${i}.txt" ] && continue
  BV=$(cat "$f")
  npx --yes agent-browser eval "window.__BVIDS__=$BV; window.__RESULT__=null; 'ok'" --session $SESS >/dev/null 2>&1
  npx --yes agent-browser eval "$JS" --session $SESS >/dev/null 2>&1
  npx --yes agent-browser eval "JSON.stringify(window.__RESULT__||[])" --session $SESS > "/tmp/redir3/r${i}.txt" 2>&1
  n=$(python3 -c "
import json
try:
    s=open('/tmp/redir3/r${i}.txt').read().strip()
    d=json.loads(json.loads(s))
    print(len([x for x in d if x.get('redirect')]))
except: print(0)
" 2>/dev/null || echo 0)
  echo "batch $i: $n redirects"
  [ "$n" = "0" ] && rm -f "/tmp/redir3/r${i}.txt" && sleep 5
done
echo "=== 合并 ==="
python3 -c "
import json,glob
allr=[]
for f in sorted(glob.glob('/tmp/redir3/r*.txt')):
    try: allr+=json.loads(json.loads(open(f).read().strip()))
    except: pass
# 合并已有
old=json.load(open('/tmp/all_redirects.json',encoding='utf-8'))
seen=set(x['b'] for x in old)
for x in allr:
    if x['b'] not in seen: old.append(x); seen.add(x['b'])
json.dump(old,open('/tmp/all_redirects_full.json','w'),ensure_ascii=False)
print('total:',len(old),'with redirect:',sum(1 for x in old if x.get('redirect')))
"
