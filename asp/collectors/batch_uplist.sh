#!/usr/bin/env bash
# 浏览器内分批抓 UP 主全部投稿（每批 3 页，避免 CDP 超时）
set -e
cd /workspace
SESS=api
OUT=/workspace/docs/linetv-subtitle/up_videos_full.json
mkdir -p /tmp/uplist
for batch in $(seq 0 119); do
  start=$((batch*3+1))
  end=$((batch*3+3))
  f="/tmp/uplist/b${batch}.txt"
  [ -f "$f" ] && continue
  JS="(async()=>{const out=[];for(let pn=$start;pn<=$end;pn++){let ok=false;for(let a=0;a<4;a++){try{const r=await fetch('https://api.bilibili.com/x/series/recArchivesByKeywords?mid=2108362413&keywords=&ps=100&pn='+pn+'&orderby=pubdate',{credentials:'include'});const t=await r.text();if(t.startsWith('<')){await new Promise(x=>setTimeout(x,3000));continue}const d=JSON.parse(t);if(d.code===0){out.push(...(d.data.archives||[]).map(x=>({bvid:x.bvid,title:x.title,pubdate:x.pubdate,aid:x.aid})));ok=true;break}}catch(e){}await new Promise(x=>setTimeout(x,3000))}if(!ok)break;await new Promise(x=>setTimeout(x,2000))}return JSON.stringify(out)})()"
  npx --yes agent-browser eval "$JS" --session $SESS > "$f" 2>&1 || true
  n=$(python3 -c "
import json,sys
try:
    s=open('$f').read().strip()
    d=json.loads(json.loads(s))
    print(len(d))
except: print(0)
" 2>/dev/null || echo 0)
  echo "batch $batch (pn $start-$end): $n"
  [ "$n" = "0" ] && sleep 10
done
echo "=== 合并 ==="
python3 -c "
import json,glob
allv=[]
for f in sorted(glob.glob('/tmp/uplist/b*.txt')):
    try:
        s=open(f).read().strip(); allv+=json.loads(json.loads(s))
    except: pass
seen=set();uniq=[]
for x in allv:
    if x['bvid'] not in seen: seen.add(x['bvid']);uniq.append(x)
json.dump(uniq,open('$OUT','w'),ensure_ascii=False)
print('total unique:',len(uniq))
"
