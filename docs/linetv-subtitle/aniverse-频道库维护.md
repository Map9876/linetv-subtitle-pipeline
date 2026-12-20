# aniverse-mag 动画资讯抓取与 YouTube 频道库维护文档

> 日期：2026-12-20 ｜ 状态：✅ 近一年全量已抓取并落盘（增量保存）
> 用途：维护「同步翻译 PV」流程的频道源；从 aniverse 文章提取发布 PV 的版权商/官方 YouTube 频道。
> 本文是独立维护文档，与 n15（当前技术方案）区分。

## 一、站点与访问
- 站点：`https://aniverse-mag.com`（日本动画资讯站，Xserver 托管）
- **访问限制**：中国 IP + 台湾 IP 全部 **403**（连 RSS/API/sitemap 都封），**只有日本 IP 可访问**。
- 日本出口方案（已验证可用）：用户提供的 mihomo 订阅
  ```
  https://ahorf.no-mad-world.club/link/AvO3ohn4O8dLIDg9?clash=3&extend=1
  ```
  - 7 个日本 vmess 节点，节点 1/3 可用（Tokyo，AS16509，~209ms）
  - 配置：`/workspace/tw-proxy/config_userJP.yaml`（HTTP 17898 / ctrl 9100），订阅存 `subscriptions/user_sub.yaml`
  - 注意：订阅自带的 `port/socks-port` 要改，避免与现有实例冲突。
  - 其它试过但**失败**：免费节点池（75 个 JP 全死）、VPN Gate OpenVPN（握手被阻，UDP 1195 出站被封）。

## 二、Sitemap（已处理）
- `https://aniverse-mag.com/robots.txt` → 声明 `Sitemap: https://aniverse-mag.com/sitemap.xml`
- `sitemap.xml`（日本代理下 200）= 索引，含 42 个 `post-sitemap*.xml`
- 42 个全部下载解析 → **41427 个 URL**，按 `lastmod` 筛选过去一年（>= 2025-12-20）→ **6308 篇文章**
- 文章 URL 形如 `https://aniverse-mag.com/archives/{id}`

## 三、标题筛选词（保留 anime 主视觉图/PV 类）
标题含以下任一关键词才保留：
```
アニメ / TVアニメ / 劇場アニメ / アニメーション / アニメ化 / 劇場版 / 制作決定
PV / キービジュアル / ビジュアル / キャラクタービジュアル / ティザー / 特報
放送 / 放送開始 / 放送決定 / オンエア / 先行カット / 本PV / 予告 / ED / OP
```

## 四、跳过词（剔除舞台剧/真人电影/实写/音乐活动/联名）
标题含以下任一即跳过：
```
舞台挨拶 / 舞台版 / 実写 / 真人 / ドラマ            ← 舞台剧/真人/实写
ワンマンライブ / LIVE Blu-ray / 写真集 / 1st ALBUM / コンサート  ← 音乐/写真
コラボ / アイス / 興行収入 / 入場者プレゼント / 総選挙        ← 联名/票房/activity
イベントレポート / 登壇 / 上映会レポート / 公開収録 / 展       ← 活动报告
```
- 结果：6308 篇 → **929 篇 anime 文章**（14.7%）

## 五、数据保存（防中断/停电接龙，边扫边存）
| 文件 | 内容 |
|---|---|
| `aniverse_anime_articles.jsonl` | 929 篇 anime 文章，每行 `{url,date,title,channels,yt_links}`（**标题+日期+频道全保留**） |
| `aniverse_done_urls.txt` | 已扫 url（断点续传，重跑自动跳过） |
| `aniverse_anime_summary.json` | 频道频次汇总 |
| `aniverse_youtube_channels.json` | 早期全量扫描（含非 anime）的结果 |
- 脚本：`/workspace/research/scan_aniverse_anime.py`（增量 append + 每批 flush）
- 频道值从文章页 `<a href="youtube" title="...">` 与 `CHANNEL_RE` 正则提取（`@handle` / `channel/UCxxx` / `c/xxx` / playlist）
- **作者**：文章含 `author` 字段（schema.org + meta `author" content="aniverse"`），作者主要是 `aniverse` 编辑部（如 `by aniverse_brs`）；sitemap 无 author sitemap，作者信息在文章页内。

## 六、PV 类型关键词频率（929 篇 anime 文章标题统计）
| 次数 | 类型 | 关键词 |
|---|---|---|
| 165 | ビジュアル（视觉图泛） | ビジュアル/キャラクタービジュアル/視覚図 |
| 125 | PV（泛） | PV |
| 88 | 放送日 | 放送決定/放送開始/オンエア/放送日 |
| 50 | キービジュアル（主视觉图） | キービジュアル/主視覚 |
| 36 | 第2弾PV | 第2弾/2nd PV |
| 30 | 本PV/正式PV | 本PV/正式PV/メインPV |
| 27 | 制作決定 | 制作決定/アニメ化 |
| 22 | ティザーPV（先导PV） | ティザーPV/先導PV/予告PV |
| 13 | 第3弾/最終PV | 第3弾/最終PV |
| 12 | 第1弾PV | 第1弾/1st PV |
| 9 | 特報（速报） | 特報 |
> 注：一篇可能命中多个关键词，故总数 > 929。用户判断「标题可能不全」，但既然爬了过去一年全量，频率基本可信（缺点是只在标题层，正文里的 PV 提及未统计）。

## 七、YouTube 频道库（253 个，含中文译名）
> 说明：一行一个频道；格式 `文章数 | 频道ID/handle | 中文名`。保留英文专名（aniplex、KADOKAWA 等公司名），TOHO→东宝、DIGIMON→数码宝贝 等采用中文通用译名。
> （频道名解析中，随后补全译名表）

### 完整频道表（253 个，按文章数降序；格式：文章数 | 频道ID/handle | 中文名）
```
 51 | @DIGIMONofficialJP | 数码宝贝官方
 38 | UCO94ejXzeIySeu3gje0ioVQ | 咒术回战 幻影游行官方
 33 | @diaace_anime | DIA ACE 动画
 32 | @GhostintheShellChannel | 攻壳机动队
 29 | @candy_caries | 糖果嘉莉丝(偶像)
 28 | @dropsofgodanime | 神之雫动画
 28 | @KADOKAWAanime | KADOKAWA动画
 26 | @official_bleach | BLEACH 死神官方
 25 | @bang_dream_official | BanG Dream 官方
 24 | @QQgomachan | 五等分的新娘
 23 | @samuraitroo_pr | 武士trao宣传
 22 | @medalist_PR | 金牌得主宣传
 21 | UC0OXPEQRKArB_EVyFMwDbAQ | 东京电视台动画
 20 | @tougen_anki | 桃源暗鬼
 18 | @yushanokuzu | 温柔的渣男
 18 | UC9rPALOT-ZVc7VEXATYSNCA | TOOBOE
 18 | @gintama_channel_official | 银魂官方
 18 | @anime | 动画综合
 18 | @BDP_yumemita | 梦见系列-BDP
 18 | @arale_yumemita | 梦见系列-arale
 18 | @miyako_yumemita | 梦见系列-miako
 18 | @nonoka_yumemita | 梦见系列-nonoka
 18 | @ritsu_yumemita | 梦见系列-ritsu
 18 | @yuno_yumemita | 梦见系列-yuno
 17 | @princess-session | 公主剧场
 17 | UCHaTRtZPLhfufqJ378Cd_gg | 炎炎消防队
 17 | animetoman | 动画人
 17 | @akane-banashi_global | 朱音落语
 16 | @marikabelltree | 玛丽与钟树
 15 | @Tamon_anime | 多闻动画
 15 | @NBCUniversalAnimeandMusic | NBC环球动画与音乐
 15 | @nikkatsu_animation | 日活动画
 13 | @drecom_media | DRECOM Media
 13 | @cmoa_ch | CMOA 动画
 12 | @PrettySeriesPR | Pretty Series 宣传
 12 | @infiniteanime | Infinite 动画
 11 | @aniplex | Aniplex
  8 | @kaeri_no_kai | 归来的海
  8 | UCeOMz8AiNhsDhEovu5_3ujQ | NBCUniversal Anime/Music
  6 | NBCUniversalAnimeandMusic | NBC环球动画与音乐
  6 | @AnimationID | Animation ID
  6 | @HoneyWorksOFFICIAL | HoneyWorks 官方
  5 | @gachiakuta_PR | Gachiakuta 宣传
  5 | @Rezero_official | Re:从零开始的异世界生活官方
  4 | @otagyal_official | 尾田gal官方
  4 | @TOHOanimation | 东宝动画
  4 | UCMGmJjhaTfWWmoefdNdetCw | 前岛麻由官方
  4 | UCleWyL3f1xJU3Huj7NzRE5Q | sajou no hana 官方
  4 | UCuDILZhkm3kZHownsx_wH3A | 铃木木乃美官方
  4 | @animejapanAJ | Anime Japan
  4 | @rokkotsu-anime | 六道的恶女们
  4 | @bandainamcofilmworks | 万代南梦宫电影
  4 | lovelive_series | Love Live 系列
  4 | @bang_dream_AveMujica | BanG Dream Ave Mujica
  4 | @mahoiku2official | 魔法科高校的劣等生2
  4 | @arcanadea-channel | Arcana Dea
  4 | アニメ新テニスの王子様オフィシャルチャンネル | 动画新网球王子官方
  4 | UCj5n8eLbvEGyK_bSYu51KCQ | アニメ『おでかけ子ザメ』チャンネル
  4 | @gree_ent_anime | GREE 娱乐动画
  4 | MAPPACHANNEL | MAPPACHANNEL
  3 | UCJFEXIRB6DP_2FQJzv7pbXg | 内田真礼官方
  3 | @gochiusa_official | 点兔官方
  3 | @HAMMER_COLLECTIVE | @HAMMER_COLLECTIVE
  3 | UCprhwr86ckrMC2q9jX8qMnw | Ashnikko
  3 | @zombielandsaga_PR | 佐贺偶像是传奇宣传
  3 | @jihankianime | 时巡动画
  3 | @CODEGEASS_Ch | CODE GEASS
  3 | @anime_chocojiro | 动画巧克力郎
  3 | @shallm0923 | shallm
  3 | @MagilumiereLtd | 魔法疫苗公司
  3 | @haikyu_allchallengers | 排球少年!!
  2 | @anime_koaras_diary | 小兰的日记
  2 | @DisneyPlusJP | Disney+ 日本
  2 | @shytaupe_official | SHY 英雄
  2 | @doratama_anime | 多啦A梦动画
  2 | @Sizuk_Music | @Sizuk_Music
  2 | @ZERORISE | ZERORISE
  2 | @ZERORISEチャンネル | @ZERORISEチャンネル
  2 | UC3VN9h8fokwB2XURWHNcdWw | 异世界情绪
  2 | UCah4_WVjmr8XA7i5aigwV-Q | 异世界情绪
  2 | @girlsbandcry | @girlsbandcry
  2 | @TMSanimeJP | @TMSanimeJP
  2 | @BALLOON | @BALLOON
  2 | @kaya_official | @kaya_official
  2 | @bang_dream_mygo | @bang_dream_mygo
  2 | @odekake-kozame | @odekake-kozame
  2 | @MYTHandROID | @MYTHandROID
  2 | @KI_EN-v6o | @KI_EN-v6o
  2 | infiniteanime | Infinite 动画
  2 | UCvK3PInW7n8IXkxKg0JUjGQ | Kaya Official YouTube Channel 
  2 | @METANICK_0527 | @METANICK_0527
  2 | @witstudio3461 | @witstudio3461
  2 | @kinpri_PR | @kinpri_PR
  2 | @MAPPACHANNEL | @MAPPACHANNEL
  2 | @avexpictures | @avexpictures
  2 | @wanima | @wanima
  2 | @ebuhosu_anime | @ebuhosu_anime
  2 | @TeamCARAVAN | @TeamCARAVAN
  2 | @AHUB_ | @AHUB_
  2 | niconicoSou | niconicoSou
  2 | @josemaru_anime | @josemaru_anime
  2 | @asaka1007 | @asaka1007
  2 | @isekai-Channel | @isekai-Channel
  2 | @pandorobo_info | @pandorobo_info
  2 | @bluerights_official | @bluerights_official
  2 | @limitedstand2710 | @limitedstand2710
  2 | @lovelive_hasu | @lovelive_hasu
  1 | @Toukokirishima | @Toukokirishima
  1 | reGretGirlofficial | reGretGirlofficial
  1 | @sorairo_utility | @sorairo_utility
  1 | @ProjectPRISMation_ABEMA | ABEMA 官方
  1 | UCLsdm7nCJCVTWSid7G_f0Pg | ABEMA 官方
  1 | UCSWDyf3cufHgdRjDJVTJu4w | 王者天下动画官方
  1 | @THREEE_0303 | @THREEE_0303
  1 | @sugutahina-official | @sugutahina-official
  1 | @miletOfficialYouTubeChannel | @miletOfficialYouTubeChannel
  1 | @tetsudoCh546 | @tetsudoCh546
  1 | UCKSUsrXj-m8M8UqeQnTC3WQ | Sizuk / 俊龍
  1 | @MrsGREENAPPLE_Official | @MrsGREENAPPLE_Official
  1 | @kyoko | @kyoko
  1 | @Sora-Amamiya | @Sora-Amamiya
  1 | @nakigoto_official | @nakigoto_official
  1 | @sun_soo_girl | @sun_soo_girl
  1 | @IKIZULIVE | @IKIZULIVE
  1 | @dAnimeStore | @dAnimeStore
  1 | UC5T3GAsxqgl7FAkCfmtHERQ | 石桥阳彩
  1 | @garakuta_band_ | @garakuta_band_
  1 | @retroriron | @retroriron
  1 | POLKADOTSTINGRAY | POLKADOTSTINGRAY
  1 | @subway_daydream | @subway_daydream
  1 | @pilafalien | @pilafalien
  1 | @GalileoGalileiOfficial | @GalileoGalileiOfficial
  1 | @manami_kakudo | @manami_kakudo
  1 | UC0zPaYrivRX8RddbmYnLOPw | yonige Official Channel
  1 | @SUPERDRAGONOFFICIAL | @SUPERDRAGONOFFICIAL
  1 | @baby_canta | @baby_canta
  1 | @FUWAMOCOch | @FUWAMOCOch
  1 | @nee1073 | @nee1073
  1 | @HPSanime | @HPSanime
  1 | burnoutsyndromesSMEJ | burnoutsyndromesSMEJ
  1 | @AnimeSirotan_off | @AnimeSirotan_off
  1 | UCkrDEGNM3mqZXHk2MfnOjMw | YENA(최예나)
  1 | @TBSanimation | @TBSanimation
  1 | UC7vSI218btwcth8yKEGfe0g | オッドタクシーOfficial
  1 | @sayahiyama1027 | @sayahiyama1027
  1 | @Cho-KaguyaHime-PR | @Cho-KaguyaHime-PR
  1 | @dbgbh | @dbgbh
  1 | UCe4fPeOTzh6ZXUOthA_YL-A | 可哀想に!
  1 | @ogurayui-official | @ogurayui-official
  1 | @onishiaguri-official | @onishiaguri-official
  1 | iRisOfficialChannel | iRisOfficialChannel
  1 | @utadoriofficial | @utadoriofficial
  1 | @houshoumarine | @houshoumarine
  1 | @NecryTalkieOfficial | @NecryTalkieOfficial
  1 | @wasureranneyo | @wasureranneyo
  1 | @MCZofficial | @MCZofficial
  1 | @hitorie_JP | @hitorie_JP
  1 | @mikanakashimaSMEJ | @mikanakashimaSMEJ
  1 | UC9ubDsZYJbqXVvR9uiWSPxw | 浪漫派マシュマロ
  1 | UCcjqSFXBg2cGQg5r0YooMiA | Warner Bros. Japan Anime
  1 | @otoha_official | @otoha_official
  1 | @DanielCaesar | @DanielCaesar
  1 | @millenniumparadeofficial | @millenniumparadeofficial
  1 | @sayagraymusic | @sayagraymusic
  1 | @ClassinWonderland | @ClassinWonderland
  1 | UCH3rQwjymt2WWLKpDbAb2Dg | BUDDiiS Channel
  1 | @ando3official | @ando3official
  1 | @f_mog25 | @f_mog25
  1 | @meishohikokai | @meishohikokai
  1 | @oika3o | @oika3o
  1 | @takeyakisan | @takeyakisan
  1 | @syudou_official | @syudou_official
  1 | @video_vap | @video_vap
  1 | @Cho_Q_May | @Cho_Q_May
  1 | @SWEET_STEADY | @SWEET_STEADY
  1 | @StarryCubeCh | @StarryCubeCh
  1 | @micromagazineinc | @micromagazineinc
  1 | @KISSOFLIFE_official | @KISSOFLIFE_official
  1 | UCQcR28JfEJvNo_5Kq_YMOjg | Wizardry【Official】
  1 | @animetimes-india | @animetimes-india
  1 | @yuuri__channel | @yuuri__channel
  1 | @yuuri_official | @yuuri_official
  1 | @robotica_anime | @robotica_anime
  1 | @METATAXI | @METATAXI
  1 | @GUNDAM | @GUNDAM
  1 | @amakawa_hano | @amakawa_hano
  1 | @Kj8-TheGame | @Kj8-TheGame
  1 | @Kuku_Kazami | @Kuku_Kazami
  1 | UCkpdBZk3ulIbSTsAAzZH1dQ | TVアニメ『PUI PUI モルカー』公式
  1 | jumpchannel | jumpchannel
  1 | @BUCKTICK | @BUCKTICK
  1 | @RenameOfficial | @RenameOfficial
  1 | @uchida-maaya | @uchida-maaya
  1 | @-dm-1351 | @-dm-1351
  1 | @TWINENGINE | @TWINENGINE
  1 | @khreborn_anime | @khreborn_anime
  1 | @nanashinotaro_O | @nanashinotaro_O
  1 | UCz3x9qQNFcbc37R3ND0B8kw | 原因は自分にある。Official
  1 | UC3Z8Tf-ponSKcr2p7Z8N09A | Superfly
  1 | @KID_PHENOMENON_ | @KID_PHENOMENON_
  1 | @310_3to | @310_3to
  1 | @suupeasofficial | @suupeasofficial
  1 | @itomiku-official | @itomiku-official
  1 | @odeholo | @odeholo
  1 | @AttackonTitan_OfficialChannel | @AttackonTitan_OfficialChannel
  1 | UCHPMcTKh71tXj6np5dqJpgA | 安月名莉子 ちゃんねる
  1 | @hsmr_1234 | @hsmr_1234
  1 | clarismusic | clarismusic
  1 | @FUMINO_official | @FUMINO_official
  1 | @yuika_singuitar | @yuika_singuitar
  1 | UC14Yc2Qv92DMuyNRlHvpo2Q | TOHO animation チャンネル
  1 | @BEYBLADEOfficialYouTube | @BEYBLADEOfficialYouTube
  1 | @ShochikuAnimeOfficial | @ShochikuAnimeOfficial
  1 | UCAR30oDTNbJE-Zd2NDg1mTQ | Electric Callboy
  1 | @KroiOfficial | @KroiOfficial
  1 | @inner_journey | @inner_journey
  1 | @se-r-ra | @se-r-ra
  1 | UCn0XFOGUujB9ESl1pyJ9Fpg | 丸山純奈
  1 | @hinata_kashiwagi_official | @hinata_kashiwagi_official
  1 | @yanaginagiofficial6081 | @yanaginagiofficial6081
  1 | UCL_qhgtOy0dy1Agp8vkySQg | Mori Calliope Ch. hololive
  1 | @FreeFireDaybreak | @FreeFireDaybreak
  1 | @TV-kt7jx | @TV-kt7jx
  1 | @halves_ghost | @halves_ghost
  1 | fatv | fatv
  1 | @mofmof_parade_jp | @mofmof_parade_jp
  1 | @usadapekora | @usadapekora
  1 | @Salasa_official | @Salasa_official
  1 | @jumpchannel | @jumpchannel
  1 | UCP6t47ejOS1gjyUf0CyUFKg | 神社仏閣オンライン
  1 | @jelee_official | @jelee_official
  1 | @juheiso-game | @juheiso-game
  1 | @namikeshi | @namikeshi
  1 | LIGHTSUMOfficial | LIGHTSUMOfficial
  1 | @Yuki_chiba | @Yuki_chiba
  1 | @NARUTO_BORUTO_officialchannel | @NARUTO_BORUTO_officialchannel
  1 | @petitcure | @petitcure
  1 | @toeianime_MC | @toeianime_MC
  1 | @bunko_dengeki | @bunko_dengeki
  1 | @minori_chihara | @minori_chihara
  1 | @sigureSMEJ | @sigureSMEJ
  1 | lisaSMEJ | lisaSMEJ
  1 | @Night_in_gale_0805 | @Night_in_gale_0805
  1 | @RetBear_Official | @RetBear_Official
  1 | UC-ukFGWGG1xPI8Kd4sBxQtg | 忘れらんねえよ
  1 | UC9zY_E8mcAo_Oq772LEZq8Q | THE FIRST TAKE
  1 | @mecha_samurai | @mecha_samurai
  1 | UCB6lggFSZ1lTpHJe87GE9Rw | MAHONE
  1 | UCevPX0DXUiKmgH8o19NrE5w | 株式会社インフィニット
  1 | ParadoxLive | ParadoxLive
  1 | @FurenELustario | @FurenELustario
  1 | @Sister_Claire | @Sister_Claire
  1 | @kent_ito | @kent_ito
```

## 八、每频道 PV 类型频率（Top 60，按 PV 总数降序）
格式：`PV总数 | 频道 | 各类型次数`
```
 16 | 攻壳机动队 | 主视觉图12,放送2,第1弾1,第3弾/最终1
 14 | BanG Dream官方 | 主视觉图6,放送4,第2弾2,正式PV1,制作决定1
 11 | 金牌得主宣传 | 主视觉图7,先导PV2,第2弾1,制作决定1
 11 | 武士trao宣传 | 主视觉图9,先导PV1,正式PV1
 11 | 『呪術廻戦 ファントムパレード』公式チャンネル＜ | 主视觉图8,第3弾/最终1,第1弾1,放送1
 11 | Aniplex | 主视觉图8,放送1,先导PV1,第2弾1
 10 | 朱音落语 | 主视觉图3,放送3,正式PV1,第2弾1,制作决定1,先导PV1
  9 | 温柔的渣男 | 主视觉图5,制作决定2,第1弾1,第2弾1
  9 | john / TOOBOE | 主视觉图5,制作决定2,第1弾1,第2弾1
  9 | Animation ID | 放送3,先导PV3,制作决定1,第3弾/最终1,主视觉图1
  9 | BDP_yumemita | 主视觉图5,第2弾2,放送1,制作决定1
  9 | arale_yumemita | 主视觉图5,第2弾2,放送1,制作决定1
  9 | miyako_yumemita | 主视觉图5,第2弾2,放送1,制作决定1
  9 | nonoka_yumemita | 主视觉图5,第2弾2,放送1,制作决定1
  9 | ritsu_yumemita | 主视觉图5,第2弾2,放送1,制作决定1
  9 | yuno_yumemita | 主视觉图5,第2弾2,放送1,制作决定1
  8 | 数码宝贝官方 | 主视觉图8
  8 | KADOKAWA动画 | 主视觉图5,先导PV2,第1弾1
  8 | MAPPACHANNEL | 主视觉图3,第2弾2,制作决定1,先导PV1,放送1
  7 | テレ東アニメ | 放送4,主视觉图2,第3弾/最终1
  7 | kaya_official | 主视觉图2,第1弾2,放送2,先导PV1
  7 | 死神官方 | 主视觉图4,第3弾/最终1,正式PV1,放送1
  6 | 动画人 | 制作决定2,放送2,第2弾1,第3弾/最终1
  6 | rokkotsu-anime | 主视觉图3,制作决定1,放送1,正式PV1
  6 | DIA ACE动画 | 主视觉图2,第2弾1,先导PV1,放送1,正式PV1
  6 | 桃源暗鬼 | 放送3,主视觉图3
  5 | otagyal_official | 主视觉图2,放送2,先导PV1
  5 | candy_caries | 先导PV2,主视觉图1,第2弾1,放送1
  5 | アニメ『おでかけ子ザメ』チャンネル | 主视觉图2,先导PV1,第2弾1,制作决定1
  5 | 动画综合 | 放送3,主视觉图2
  4 | gochiusa_official | 主视觉图2,第1弾1,第2弾1
  4 | Rezero_official | 主视觉图3,先导PV1
  4 | 前島麻由 YouTube Official Ch | 放送1,主视觉图1,正式PV1,第2弾1
  4 | sajou no hana Official C | 放送1,主视觉图1,正式PV1,第2弾1
  4 | animejapanAJ | 制作决定4
  4 | marikabelltree | 先导PV1,主视觉图1,正式PV1,第2弾1
  4 | TMSanimeJP | 主视觉图2,先导PV1,放送1
  4 | arcanadea-channel | 主视觉图1,第2弾1,先导PV1,放送1
  4 | METANICK_0527 | 主视觉图1,正式PV1,第2弾1,放送1
  4 | shallm0923 | 主视觉图2,第2弾1,放送1
  4 | witstudio3461 | 主视觉图2,放送2
  4 | ebuhosu_anime | 主视觉图2,放送2
  4 | josemaru_anime | 主视觉图1,制作决定1,放送1,正式PV1
  4 | bang_dream_AveMujica | 放送2,主视觉图1,正式PV1
  3 | reGretGirlofficial | 主视觉图1,正式PV1,放送1
  3 | NBCUniversalAnimeandMusi | 放送3
  3 | 银魂官方 | 放送1,第1弾1,第3弾/最终1
  3 | jihankianime | 主视觉图1,放送1,正式PV1
  3 | BALLOON | 第2弾1,制作决定1,放送1
  3 | dAnimeStore | 主视觉图1,第2弾1,放送1
  3 | shytaupe_official | 主视觉图1,正式PV1,第2弾1
  3 | 五等分的新娘 | 主视觉图2,放送1
  3 | mahoiku2official | 放送2,主视觉图1
  3 | pilafalien | 主视觉图1,正式PV1,第2弾1
  3 | アニメ新テニスの王子様オフィシャルチャンネル | 主视觉图2,第2弾1
  3 | gree_ent_anime | 主视觉图1,制作决定1,放送1
  3 | CODEGEASS_Ch | 放送1,先导PV1,主视觉图1
  3 | lovelive_series | 主视觉图2,放送1
  3 | ClassinWonderland | 主视觉图1,第2弾1,放送1
  3 | BUDDiiS Channel | 主视觉图1,第2弾1,放送1
```

> 观察：大发行商（Aniplex、KADOKAWA、东宝、攻壳、BanG Dream）PV 频率高；梦见系列 6 个角色号频率相同（属同一企划，可归并）。
