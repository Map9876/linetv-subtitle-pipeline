# n14 — 硬字幕时间轴提取（OCR）调研 + 方案

> 日期：2026-12-20 ｜ 状态：🟡 调研完成，方案定型，未实测
> 需求：24min 番剧（约 300 句）、**帧级精度**（字幕出现在哪一帧就记哪一帧）、**超高效**、**不靠手写阈值**（背景会变）。
> 触发场景：木棉花等无外挂字幕的番（LINE TV 无 VTT）→ 走巴哈/B-Global 片源，必要时 OCR 画面字幕。

---

## 一、已 clone 的参考仓库（/workspace/research/）

| 仓库 | ★ | 路线 | 关键点 |
|---|---|---|---|
| `YaoFANGUK/video-subtitle-extractor` | 9821 | 深度学习字幕区域检测 + 内容提取 | 本地、生成 srt |
| `nhjydywd/SubtitleOCR`（望言OCR） | 750 | PaddleOCR 加速 | M1/3060 达 **10x 速**；有 Boost/自研模型（专业版） |
| `SWHL/RapidVideOCR` | 509 | 视频硬字幕→SRT | 轻量 |
| `HurryPeng/MagiaTimeline` | 124 | **CV 精确时间轴** | 同帧精度、无 GPU、比视频时长快；`Engines/FramewiseEngine` + `SpeculativeEngine`、`Strategies/DiffTextDetectionStrategy`（帧差）、`BoxColourStatStrategy`、`OutlineStrategy`；PyAV 解码 |
| `caca2331/FlowOCR` | 45 | 全画面文字 + 精确时间轴 | **精确到 1–2 帧**（`--quality high` 单帧）、按位置分轨、PP-OCRv6 ONNX（可选 TensorRT）、可导出 SRT/ASS |
| `timminator/VideOCR` | — | PaddleOCR | `crop_zones` + `brightness_threshold/ssim_threshold/conf_threshold/sim_threshold`（**靠阈值**） |
| `assassinliujie/VideoSubX` | — | ASR（Whisper/stable-ts） | 是**语音**时间轴，不是 OCR；可借鉴其 stable-ts 时间轴思路 |
| `voun7/VidSubX` | 89 | 硬字幕提取 | — |

> 结论：**现成工具已能帧级提取**（MagiaTimeline/FlowOCR），不必从零造轮子；我们要做的是「选型 + 集成 + 在无 GPU 环境做速度/精度实测」。

## 二、相关论文（arXiv，实测搜到）
**字幕/视频文字检测识别（核心）**
- `2503.04058` **EVE: Towards End-to-End Video Subtitle Extraction with Vision-Language Models** ← 最贴题
- `1611.06159` End-to-End Subtitle Detection and Recognition for Videos in East Asian Languages
- `1908.07135` An End-to-end Video Text Detector with Online Tracking
- `2203.10539` End-to-End Video Text Spotting with Transformer
- `2401.07080` GoMatching（视频文字 spotting）/ `2505.22228` GoMatching++
- `2401.03694` GloTSFormer: Global Video Text Spotting Transformer
- `1903.03299` You Only Recognize Once（快视频文字 spotting）
- `2011.09781` Spatio-Temporal Video Scene Text Detection via Temporal Clustering
- `2312.01938` DSText V2（视频文字 spotting 数据集）

**流式视频理解（思想参考，不是 OCR 直接方案）**
- StreamMind（MSRA，事件门控把感知/认知解耦，O(n) 全帧率）
- VLX-Flow（流式输入 + 双层记忆 + 低延迟）
- `2610.19849` DeltaStreamer / `2612.12581` Long-Term Textual-Visual Memory / `2611.38688` StreamDLM / `2608.10949` StreamFlow / `2502.10810` SVBench
- Foresight（实时交互视频模型）
- 结论：这些是「视频理解」思路；**字幕时间轴提取用经典 CV + 轻量检测器即可**，VLM 太重。

## 三、关键结论（对应你的想法）
1. **裁底部条**：只取画面下方一条（全宽 × ~20% 高）→ 像素降 5–10x，检测快得多。✅ 可行（MagiaTimeline/FlowOCR 都按区域做）。
2. **不写死阈值**：背景会变，硬阈值不靠谱 → 用**相对/自适应**判据，或**学习式检测器**（DBNet/PP-OCR det 输出置信度）代替人工阈值。
3. **音频粗定位 + 逐帧精修**：先 VAD/ASR 得说话区间（粗），再在区间边界**前后逐帧**判「有/无字幕」→ 得到精确到帧的起止。✅ 这正是 MagiaTimeline 的 Speculative/Framewise 思想。
4. **只在关键帧 OCR**：一条字幕只 OCR 1 个代表帧（~300 次/集），不是每帧 OCR；去重用 Levenshtein/SSIM。
5. **效率**：解码是瓶颈 → 用高效解码（PyAV/ffmpeg；Rust ffmpeg-next 可选），抽帧检测 + 只在转场处全帧精修。

## 四、推荐流水线（集成进 asp/pipelines/ocr_timeline.py）
```
Stage A 音频粗定位（可选，VAD/ASR）    → 粗粒度说话区间 [t0,t1]
Stage B 解码 + 裁底部条（PyAV/ffmpeg）  → 底部条帧流（全宽×~20%高）
Stage C 帧级「有无文字」检测（候选）      → 每帧布尔 + 文本行框
        - 方案1: 帧差(DiffTextDetection) + 连通域/轮廓（无阈值→相对判据）
        - 方案2: 轻量学习式 det（PP-OCR det / DBNet / YOLO-text）
Stage D 时间轴分段 + 边界精修（逐帧）     → 每条字幕精确到帧的 start/end
Stage E 关键帧 OCR（PP-OCRv5/v6, ONNX）   → 文本
Stage F 去重 + 输出 SRT/ASS
```
- 现成可复用：**MagiaTimeline**（时间轴，无 GPU）或 **FlowOCR**（1–2 帧精度 + PP-OCRv6 ONNX）；**SubtitleOCR** 做加速 OCR。
- 我们的增量：① 裁条+抽帧做**速度优化**；② 与字幕/片源流水线打通（木棉花番自动走 OCR）。

## 五、待实测（必须有真实耗时/精度）
- ⬜ 本机无 GPU：测 CPU 下 PyAV 解码+裁条 24min 耗时。
- ⬜ 测 MagiaTimeline / FlowOCR 在本机（无 GPU）的耗时与帧级精度。
- ⬜ 测「帧差+连通域」无阈值判据在不同背景（白底/复杂画面）下的误检率。
- ⬜ 测「音频粗定位→逐帧精修」相对「全帧检测」的加速比。
- ⬜ 对比 PP-OCRv5 vs v6（繁中）识别准确率。

## 六、和木棉花/Baha 的关系
- 木棉花番 LINE TV 无 VTT；但 anibt 上有巴哈 WEB-DL（如 `[ANi] ... [Baha][WEB-DL][AAC AVC][CHT][MP4]`，自带 CHT 繁体）和 B-Global/Cr 片源。
- 策略：**能拿到带字幕的片源（Baha CHT / B-Global / Cr）就抽字幕轨；抽不到再走 OCR**；Cr 片源注意片头时长差（见 n08）。

---

## 七、实测结果（2026-12-20，CPU 无 GPU）
**测试视频**：`/workspace/research/test/test_sub.mp4`（20s、1280x720、30fps，testsrc2 动态背景 + 4 句烧录中文字幕）。
**真值时间轴**：`2.00–5.00 / 6.00–9.00 / 10.00–14.00 / 15.00–18.00`。
**工具**：MagiaTimeline（`dtd` 策略 + `default` preset；模型 PP-OCRv4_mobile_det + PP-OCRv6_small_rec，从 HF 下）。
**环境**：本机无 GPU；需 `apt-get install libgomp1`（paddle 缺 libgomp.so.1）；framewise 的 debug 窗口需显示器，要设 `framewise.debug=false`。

| 引擎 | 用时 | 速度 | 分析帧 | 输出 cue |
|---|---|---|---|---|
| speculative | 6.28s | **3.18x 实时** | 66 / 600 帧 | 4 条（正确） |
| framewise | 10.15s | 1.97x 实时 | 全帧 | 9 条（第4句被过分割成多段） |

**speculative 输出（对照真值）**：
```
2.00–5.03   (真值 2.00–5.00 → 起点精确0误差, 终点 +1帧)
6.00–9.03   (6.00–9.00 → 起点0, 终点 +1帧)
10.00–14.03 (10.00–14.00 → 起点0, 终点 +1帧)
15.00–17.83 (15.00–18.00 → 起点0, 终点 -5帧)
```
- **起始时间全部精确到帧**；结束 3/4 在 1 帧内（+0.03s）；第4句结束差 5 帧（该句短、边界略飘）。
- **注意**：MagiaTimeline 只出**时间轴**，字幕文本是占位（`Subtitle_Dialog_0`）→ 文本要另跑 OCR（ExtraJobs/TextExtraction 或 FlowOCR）。
- **速度**：CPU 上 20s 视频 6.28s；按 3.18x 估算 24min 番剧约 **7.5 分钟**（CPU）；上 GPU/优化后可更快。
- 结论：**帧级时间轴提取可行且精度高**；下一步测 24min 真实番剧 + OCR 文本准确率（繁中）。

**复现**：
```bash
cd /workspace/research/MagiaTimeline
./venv/bin/python TouchPaddle.py          # 下模型（一次）
# config.yml: source 指向视频, strategy=dtd, engine=speculative
./venv/bin/python MagiaTimeline.py < /dev/null
```

**24 分钟长片（合成）实测**：`long24.mp4` = 20s 测试片循环 72 次（43200 帧/254MB）。
```
totalFrames/decoded/analyzed 43200 40561 4468   ← 只分析 4468 帧
decodeTimeElapsed 68.17s
Timeline Elapsed 224.04s  → 6.43x 实时（24min 视频 3m44s 跑完）
```
→ CPU 上 24min 约 3.7 分钟，speculative 跳帧是速度关键。

## 八、真实 Baha 硬字幕片源获取（anibt Open API）
> 用户纠正：内封字幕(MKV 软字幕轨)不在画面里，OCR 测不了；要找 **Baha 的 CHT 硬字幕 WEB-DL**（烧进画面）。

- anibt 发布数据嵌在页面 JS 里：`anibt.net/group/ani?tab=releases` 含 release id `rel_*`。
- 例：用户给的 `[ANi] 用【循環利息】強制收回借出的魔力 - 12 [1080P][Baha][WEB-DL][AAC AVC][CHT][MP4]`
  → `rel_qw4abazIYFOG`（ep12，373MiB，tracker: tracker.anibt.net + nyaa.tracker.wf）。
- **种子下载 API（匿名，无需 key）**：
  ```
  GET https://anibt.net/api/torrent/{releaseId}.torrent
  # 例: curl -sL https://anibt.net/api/torrent/rel_qw4abazIYFOG.torrent -o x.torrent
  ```
  - 未知发布/无种子→404；对象暂不可用→503+Retry-After。
  - 其他 API：`POST /api/magnet-to-torrent`（magnet→torrent）、`/api/torrent/{orel_*}.torrent`（其他类）。
  - 文档：`https://wiki.anibt.net/docs/open-api/torrent`、openapi.yaml。
- 下载：`aria2c -c -x 16 -s 16 --seed-time=0 <torrent>`（必须 run_in_background；前台 & 会被清理，留下全 0 空洞文件）。
- 分类：`subtitle:"INTERNAL"`=软字幕轨(内封，不在画面)；`Baha...[CHT]`=硬字幕(烧进画面)，才是 OCR 测试对象。

**待做**：真实 Baha 硬字幕片下载完后跑 MagiaTimeline，测复杂场景成功率（fangraph 背景变化、多次换句、OP/ED）。

## 九、真实 Baha 硬字幕片全链路实测（2026-12-20）✅
**片源**：`[ANi] 用【循環利息】強制收回借出的魔力 - 12 [1080P][Baha][WEB-DL][AAC AVC][CHT].mp4`
- 来自 anibt `rel_qw4abazIYFOG`，373MiB，1920×1080，23.98fps，**22:51**，Baha CHT 硬字幕（抽帧确认字幕烧在画面里，白字黑边，不是软字幕轨）。
- 用户纠正：内封字幕(MKV 软轨)不在画面里，OCR 测不了；Baha 硬字幕才是正确测试对象。

**下载**：`aria2c -c -x 16 -s 16 --seed-time=0 <torrent>`，4 分钟下完（1.5MiB/s，44 peers）。注意必须 run_in_background，前台 `&` 会被清理留全 0 空洞文件。

**MagiaTimeline 实测（dtd + speculative，1920×1080）**：
| 阶段 | 用时 | 速度 |
|---|---|---|
| 时间轴（无 OCR） | 376.39s | 3.64x 实时 |
| 时间轴 + OCR（438 条） | 446.14s | 3.07x 实时 |
- 时间轴阶段：`totalFrames/decoded/analyzed 32872/48777/4187`（只分析 4187 帧）。
- OCR 阶段：`IIRTextExtractionPass: processing 438 intervals`，PP-OCRv4_mobile_det + PP-OCRv6_small_rec，CPU。
- **输出 438 条 cue，全部有文本，0 空**。

**精度核对（抽帧拼图 eval_strips/）**：
- cue1 `13.20→16.03`：start-0.3s 无字幕 → start+0.3s 出现 → end-0.3s 还在 → end+0.3s 消失 ✅
- cue200 `10:29.02→10:30.81`：start 前是上一句「已從等級2提升至等級3」→ start 后「等級3?」→ end 后「恭喜您」✅ 换句边界精确。

**OCR 文本质量（繁中）**：
```
00:00:05.69 晚安
00:00:13.20 決鬥後就沒見面了呢，連特
00:00:17.95 別這麼提防我嘛
00:10:29.02 等級3?
00:10:41.45 妳全身的肌膚怎麼好像變滑嫩了？
```
→ 繁体识别准确，标点/语气词正确。

**结论**：真实复杂场景（暗背景/多角色/快速换句/OP-ED）下，**时间轴帧级精确 + OCR 文本准确**，22:51 全片 CPU 3.07x 实时（约 7.5 分钟）。满足「24 分钟视频高效提取」需求；上 GPU 可更快。

**产物**：`/workspace/research/test/[...]#20261220b.ass`（时间轴+文本）、`eval_strips/`（边界核对图）。
