# n04 — 台湾节点 + mihomo 维护（完整）

> 日期：2026-12-20 ｜ 状态：✅ 实测出口台湾 HiNet（`125.224.59.128`，AS3462）
> 目录：`/workspace/tw-proxy/` ｜ 二进制：`/workspace/mihomo`（v1.19.35）

## 一、为什么要台湾节点
LINE TV 走 CloudFront/hinet，按 IP 判地区，CN 出口直接 403。所以下载前必须先有台湾出口。
mihomo 跑在本地，混合代理端口 **17895**，控制 API **9097**（避开已占用的 7890/7891/7892）。

## 二、免费节点订阅源（6 个，已验证可用）
`refresh_nodes.sh` 拉这些 clash 订阅（raw.githubusercontent.com）：
| 文件 | URL |
|---|---|
| ermaozi_clash.yml | `https://raw.githubusercontent.com/ermaozi/get_subscribe/main/subscribe/clash.yml` |
| ripaojiedian_clash | `https://raw.githubusercontent.com/ripaojiedian/freenode/main/clash` |
| peasoft_list.yml | `https://raw.githubusercontent.com/peasoft/NoMoreWalls/master/list.yml` |
| chengaopan_list.yml | `https://raw.githubusercontent.com/chengaopan/AutoMergePublicNodes/master/list.yml` |
| zhangkai_speednodes.yaml | `https://raw.githubusercontent.com/zhangkaiitugithub/passcro/main/speednodes.yaml` |
| anaer_clash.yaml | `https://raw.githubusercontent.com/anaer/Sub/main/clash.yaml` |

> 探测过但 404/无 TW 的：aiboboxx/clashfree、mfuu/v2ray、Leon406/SubCrawler、vveg26/get_proxy、ts-sf/free-servers、Epodonios/v2ray-configs 等。aiboboxx/v2rayfree 返回空（可能限流/改名）。后续可换新源补进 `refresh_nodes.sh`。

## 三、筛选逻辑 `build_config.py`
- 判台湾：名字含 `台湾/台灣/taiwan/🇹🇼/taipei/台北/tw_speednode/tw-/_tw_`，或独立 token `TW`（正则 `(^|[\s_|/\-])tw([\s_|/\-]|\d|$)`）。
- 去重键：`(type, server, port)`。
- 生成：
  - `proxies: [...]`（每个 TW 节点重命名 `TW01 原名`）
  - `proxy-groups`：`TW-AUTO`（type=url-test，url=`https://ipinfo.io/json`，interval=300）+ `TW`（type=select，含 `TW-AUTO` + 所有节点）
  - `rules: ["MATCH,TW"]`
  - `mixed-port: 17895`，`external-controller: 127.0.0.1:9097`
- 实测产出 **5 个 TW 节点**（2026-12-20）：
  - TW01 `台湾1|@ripaojiedian` (trojan) — ❌ 死
  - TW02 `🇹🇼 台湾2|@ripaojiedian` (anytls) — ✅ ~338ms
  - TW03 `🇹🇼 台湾3|@ripaojiedian` (anytls) — ✅ ~304ms
  - TW04 `🇹🇼 台湾|@ripaojiedian` (anytls) — ✅ ~331ms
  - TW05 `TW_speednode_0026` (vless) — ❌ 超时

## 四、用法
```bash
# 1) 需要最新台湾节点时（拉订阅→筛 TW→重建→热重载→测出口）
sh /workspace/tw-proxy/refresh_nodes.sh

# 2) 下载 LINE TV 字幕
python3 /workspace/tw-proxy/fetch_linetv.py "https://www.linetv.tw/drama/23526/eps/1" 1
```
`refresh_nodes.sh` 末尾会热重载 mihomo：`PUT http://127.0.0.1:9097/configs?force=true` body `{"path":"/workspace/tw-proxy/config.yaml"}`，然后 `sleep 4` 再测出口。

## 五、mihomo 启动 / 调试
```bash
# 前台/后台启动（推荐 run_in_background）
/workspace/mihomo -d /workspace/tw-proxy -f /workspace/tw-proxy/config.yaml

# 看当前选中节点
curl -s http://127.0.0.1:9097/proxies/TW | python3 -c "import sys,json;print(json.load(sys.stdin)['now'])"
curl -s http://127.0.0.1:9097/proxies/TW-AUTO | python3 -c "import sys,json;print(json.load(sys.stdin)['now'])"

# 手动切到某个节点
curl -s -X PUT http://127.0.0.1:9097/proxies/TW -H 'Content-Type: application/json' -d '{"name":"TW02 🇹🇼 台湾2|@ripaojiedian"}'

# 单节点延迟测试（url 可换任意可达地址）
curl -s "http://127.0.0.1:9097/proxies/<urlencoded name>/delay?timeout=8000&url=https://ipinfo.io/json"

# 测出口
curl -s --proxy http://127.0.0.1:17895 https://ipinfo.io/json | grep -E '"country"|"city"|"org"'
```

## 六、坑
1. **端口冲突**：7895 曾被占用 → 改 17895。
2. **热重载后 url-test 尚未测完**：`TW-AUTO` 会短暂停在第一个节点（可能正好是死的）→ 等 3~4 秒，或手动 PUT 切到可用节点；`refresh_nodes.sh` 已加 `sleep 4`。
3. **免费节点会死**：TW01/TW05 实测已死；每次跑 `refresh_nodes.sh` 拉最新。
4. **`config.yaml` 的 `TW` 组 select 默认走 `TW-AUTO`**；要固定某个节点就 PUT `/proxies/TW`。
5. 旧 `wayneclub/Subtitle-Downloader` 里对应配置：`user_config.toml` 的 `[proxies]` 写 `tw = 'http://127.0.0.1:17895'`（它按 region 选代理）。
