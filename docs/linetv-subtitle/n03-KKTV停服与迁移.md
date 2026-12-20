# n03 — KKTV 已停服并并入 LINE TV

> 日期：2026-12-20 ｜ 状态：✅ 实测确认

## 事实
- `curl -sL https://www.kktv.me/` → 最终 302 到 `https://www.kktv.me/sunset`。
- 页面正文（原文）：
  > **KKTV 結束營運｜KKTV 服務變更公告**
  > **KKTV 已於 2026/01/01 終止服務，相關服務已移轉至 LINE TV，請前往 LINE TV 開始追劇，版權相關轉移進度請至 LINE TV 置頂公告查詢。**
- `https://api.kktv.me/v3/titles/10001` → HTTP 405（旧 titles 接口已废）。
- 旁证：LINE TV 返回的字幕直链域名就是 `theater-kktv.cdn.hinet.net`（KKTV 的旧 CDN），说明 LINE TV 直接复用 KKTV 的转码/字幕基础设施。

## 影响
1. **不存在独立的「KKTV 字幕 API」了** → KKTV 的内容全部在 LINE TV，用 [n01/n02](n01-逆向完整流程.md) 的 v2 接口即可。
2. 旧参考仓库 `wayneclub/Subtitle-Downloader/services/kktv.py` 的链路：
   - `GET https://api.kktv.me/v3/titles/{title_id}` → 拿 `data.series[].episodes[]`
   - 字幕：`https://theater-kktv.cdn.hinet.net{episode_link}_sub/{language}.vtt`
   - 这套已随停服失效；但**字幕 CDN 域名与拼接规则仍被 LINE TV 沿用**。
3. 若用户给的是旧的 `kktv.me` 链接 → 需先在 LINE TV 搜同名作品换成 `linetv.tw/drama/{id}`。

## 待办
- ⬜ 若遇到老 kktv 链接，做一个「kktv 标题 → linetv drama_id」的映射（可用 LINE TV 搜索/`/dramas/topSearch` 或 youranimes）。
