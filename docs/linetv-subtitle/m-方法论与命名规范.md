# m — 逆向方法论 + 文档编号规范

## 一、文档编号规范（后续一直维护）
- 目录：`/workspace/docs/linetv-subtitle/`
- **append-only**：旧文档只补充、不重写；新主题新开编号。
- 编号：
  - `q-*.md`：需求与问答（唯一一个 q 文档，持续往里追加）。
  - `m-*.md`：方法论 / 规范（唯一一个 m 文档）。
  - `nNN-*.md`：分主题笔记，**两位零填充**：`n01`…`n99`，到 100 用 `n100`。
  - 新开主题就从当前最大编号 +1 开始（当前已到 n10，下一个 `n11`）。
- 每个 n 文档顶部写：`日期 / 关联代码路径 / 是否实测`。
- 文内所有 URL 必须写**完整**（不要用 `…` 截断）；命令必须可直接复制执行。
- 实测结论要贴**真实输出**（状态码、size、字段值），没实测的标「未验证/规划」。

## 二、通用逆向方法论（这次怎么找到 LINE TV API 的）
> 详细命令见 [n01](n01-逆向完整流程.md)。这里只留通用套路。

1. **先看网络封锁**：`curl ipinfo.io/json` 看出口国家；被 CloudFront/hinet 403 就是地区封锁 → 先搞目标国 IP（台湾节点 + mihomo，见 n04）。
2. **看页面 SSR 数据**：`curl` 作品页 → 找 `window.__INITIAL_STATE__` / `__NEXT_DATA__` / `__NUXT__`，先拿剧集列表、id。
3. **找前端 JS bundle**：从页面 HTML 里 grep `<script src="...js">`，下载主 bundle + 页面级 bundle（`main-*.js`、`pages-Drama-*.js`）。
4. **在 bundle 里挖 API 路径**：`grep -aoE '["`][^"`]{0,40}/api/[^"`]{0,80}' main.js | sort -u`。
5. **找 base host**：`grep -aoE 'https?://[a-z0-9.-]+\.xxx\.tw' main.js | sort -u` + `grep 'apiHost'`。
6. **看调用参数**：用 python 定位端点字符串，打印前后 600 字符看 params 对象（appId/device/version…）。
7. **实测接口**：带 `Referer` + 正确 query 调；返回 HTML(SPA 壳)=路径错，返回 JSON=对。
8. **旧接口失效要对比**：参考仓库用的旧路径 `/api/part/{id}/eps/{ep}/part` 已变成 SPA 壳，新路径是 `/api/part/v2/...`。
9. **落成脚本**：把「取 manifest → 取直链 → 下载」封装成 `fetch_*.py`，端到端跑通。
10. **写文档**：把命令、完整 URL、响应字段、坑都写进 n 文档。

## 三、参考实现
- `wayneclub/Subtitle-Downloader`（Python，CLI）—— 本次克隆到 `/workspace/Subtitle-Downloader/`。
  - 每个平台一个 `services/<name>.py`；API 地址在 `configs/<Name>.toml`。
  - 代理配置在 `user_config.toml` 的 `[proxies]`（例：`tw = 'http://127.0.0.1:17895'`），走 `utils/proxy.py` 按地区选代理。
  - 它用 `theater-kktv.cdn.hinet.net{episode_link}_sub/{lang}.vtt` 拼 KKTV 字幕（KKTV 已停服，见 n03）。
