#!/bin/sh
# 拉取免费节点订阅 -> 筛台湾节点 -> 重建 mihomo 配置 -> 热重载。
# 每次需要最新台湾节点时执行: sh /workspace/tw-proxy/refresh_nodes.sh
set -e
SUB=/workspace/tw-proxy/subscriptions
mkdir -p "$SUB"

fetch() { curl -s --max-time 20 -o "$SUB/$1" "$2" && echo "ok  $1 $(wc -c < "$SUB/$1")B" || echo "FAIL $1"; }

# 已验证可用的 clash 订阅源（含台湾节点，会随上游每天更新）
fetch ermaozi_clash.yml        "https://raw.githubusercontent.com/ermaozi/get_subscribe/main/subscribe/clash.yml"
fetch ripaojiedian_clash       "https://raw.githubusercontent.com/ripaojiedian/freenode/main/clash"
fetch peasoft_list.yml         "https://raw.githubusercontent.com/peasoft/NoMoreWalls/master/list.yml"
fetch chengaopan_list.yml      "https://raw.githubusercontent.com/chengaopan/AutoMergePublicNodes/master/list.yml"
fetch zhangkai_speednodes.yaml "https://raw.githubusercontent.com/zhangkaiitugithub/passcro/main/speednodes.yaml"
fetch anaer_clash.yaml         "https://raw.githubusercontent.com/anaer/Sub/main/clash.yaml"

python3 /workspace/tw-proxy/build_config.py

# 热重载 mihomo（不重启进程）
curl -s -X PUT "http://127.0.0.1:9097/configs?force=true" \
  -H 'Content-Type: application/json' \
  -d '{"path":"/workspace/tw-proxy/config.yaml"}' && echo "reloaded mihomo config"

# 等 url-test 测完再测出口
sleep 4
# 打印当前选中的台湾节点与出口
echo "--- 出口检测 ---"
curl -s --max-time 15 --proxy http://127.0.0.1:17895 https://ipinfo.io/json | grep -E '"country"|"city"|"org"'
