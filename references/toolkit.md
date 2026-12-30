# 使用随附图解工具

适合 9∶16 竖屏、中文口播和同类知识图解。依赖新一集的时间表，不需要原片路径或旧工程。工具不替你转写、寻找手势、核对合同、配乐、运行剪映或渲染 Overlay Studio 字层。画幅不同、需要特定视觉或完全新对象时，可只取动作原则和插图，用目标工具另排。

## 快速使用

先将 [新题示例](../assets/quote.json) 或 [完整主例](../assets/example.json) **复制到当前项目**，替换为实际内容。命令中的 `SKILL` 表示本技能文件夹路径，`plan.json` 是项目副本。输出位置使用项目内新目录。无需在安装目录写文件。

```text
node "SKILL/scripts/motion.cjs" check "plan.json"
node "SKILL/scripts/motion.cjs" build "plan.json" "v01"
node "SKILL/scripts/motion.cjs" frame "plan.json" "sample.svg" 30
node "SKILL/scripts/motion.cjs" mov "plan.json" "v01/art.mov"
node "SKILL/scripts/audit.cjs" "plan.json" --art "v01/art.mov" --os "v01/overlay.json" --srt "v01/subtitles.srt"
```

- `check` 验证时间、行序、关键词、画布边界等，错误以非零码退出，提醒需看画面判断。输出目录和目标文件应当尚不存在。用新版本号迭代。
- `build` 生成计划快照、单文件离线预览 `preview.html`、图卡 `cards/`、静态插图 `icons/`。按需生成 `overlay.json`、纯文本 `subtitles.srt`、`recap.svg`。静态图例会去掉暂态提示，速查页有时采用正放的图形。需要精确的某一帧请用 `frame`。
- `view` 支持多个示例。例子为 `node "SKILL/scripts/motion.cjs" view "SKILL/assets/example.json" "review.html" "SKILL/assets/quote.json"`。打开本地 HTML 可逐帧、慢放、跳知识点、查看避让参考线、加载同时间线的本地净片或保存当前透明图解。单独打开模板文件没有数据。预览的标题、字幕是位置与时间示意，图解使用实绘函数。实机检查要叠加原生渲染。
- `mov` 参数末尾可增加两个整数，如 `90 150` 导出 [90,150) 的 60 帧测试段。输出仅含第 02 轨，自带手势与可选速查，无声音、无真人、无第 03 轨字幕。整轨输出才直接用于同长检查。短测片手工放回原入点。透明 MOV 占空间，先测小段，估算可用空间。
- `audit.cjs` 参数可按已有文件组合。还支持 `--base`、`--type`、`--music`、`--sfx`、`--preview`。它按五轨主例检查给出的整轨时长、帧数、起点、画幅和音频流，透明层抽一帧查 Alpha，工程与字幕核文字、关键词和时间。不会识别人脸、实际发音、烧录字幕、单位真伪或颜色是否好看。其他原生卡型、额外设计和分段轨需按实际项目调整检查。
- 基础功能用 Node.js，测试环境为 Node 24。渲染 MOV 需当前 Node 能加载 `sharp` 和能调用带 `prores_ks` 的 FFmpeg。检查媒体使用 FFprobe，透明抽样还需 FFmpeg。用 `node -p "require.resolve('sharp')"`、`ffmpeg -version`、`ffprobe -version` 确认。若不在 PATH，先找已有本地依赖，仅在当前进程设置 PATH / NODE_PATH。Windows 上可从 `$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules`、`$HOME/AppData/Local/JianyingPro/Apps` 的现有版本查找。中文字体需支持微软雅黑或换为已验证的字族。

## 计划约定

以下为旧计划和[新主表](project.md)派生的 plan.json。所有时间均基于**成片**。根级 `fps` 是目标帧率，`total` 是总帧数，帧从 0 开始。区间为 `[start,end)`，片尾最后一帧是 `total-1`。实测主样片 30 fps，其他帧率用新成片时间重新换算。Overlay Studio v1 本地版识别 29.97、30、50、60，其余帧率需单独确认实际导出。字段以示例 JSON 为准。

| 字段 | 使用方法 |
| --- | --- |
| `name`、`cards` | 名称和图卡数组。每项有 start、end、art、term、note，可有 short。按起点排序，同轨可留空、不可相交。空数组可只制作标题字幕 |
| `art` | 决定画什么。内置 [15 个固定场景](cases.md) 用对应词名选择，如「动线」「拉毛」。另有「步骤」「分工表」。改显示名称不改变图形本身 |
| `term / note / short` | 术语、短释义、可选速查短释。随附版式最多 6、10、9 个字符。内容多优先改版式或拆点，别截掉原话 |
| `layout` | 输出 1080 × 1920。默认图卡 x=62、y=1067、scale=1。个别卡可用卡内 layout 覆盖这三项。captionX、captionY、captionScale 是顶层的 Overlay 参数，采用该软件偏移坐标，不能当绝对位置用 |
| `guards` | 可选数组。标记成片中需避开的范围，每项为 start、end、x、y、w、h、label。按该段运动包络画矩形，脚本仅检查图卡相交并提醒，标题、手势和字层另看真人合成 |
| `gestures` | 换片先删。全局 start、end、x、y，kind 为 rays 或 glint，可配 size 控制星点。以目标画幅逐帧标手势峰值。移动距离太大时另做路径跟踪 |
| `captions` | 每项 start、end、text，关键词 key 可省略，必须在原句中。重复词用 occurrence 指定第几次，从 1 开始。关键词是随句静态强调，不等于逐字识别 |
| `captionMode` | `overlay` 生成一张动态字幕卡并留 SRT 备份。`srt` 只把顶栏给 Overlay，字幕另导入剪映。`burned` 保留底片硬字幕，若有文字仍留 SRT 作校对。`none` 不生成字幕。无字层时不会生成 overlay.json。SRT 与原生动态字幕只启用一种 |
| `titles` | 顶部事件数组。每项 start、end、text、kind，可设 scale、offsetX、offsetY。kind 取 punch-pill 或 pin-board，前者适合简短主题，后者适合问句。允许跨多卡，避免逐句跟换 |
| `recap` | 可省略。start 到 total 为全屏速查页，标题 title、短标签 tag 和可选 note。正文各层在此前结束。模板支持 1–15 个知识点，超出请拆页或另排 |

## 换题与卡点

**固定图解调时。** 图形内部的秒数以该图解起点为零。卡片可选 `anchors`，格式为多个递增的 `[本卡局部帧, 图解内部秒]`。首点默认 [0,0]，不要重复写。相邻点之间线性映射，末点以后恢复常速。例子如下。

```json
{"start":90,"end":210,"art":"动线","term":"动线","note":"从门口走向沙发","anchors":[[9,0.18],[84,2.13]]}
```

在 30 fps 下，路径从全局第 99 帧出发，第 174 帧走到终点。用同一持续时间覆盖所有图解会丢失关键动作。需要新户型时实际重画墙体、门洞、障碍物和路径，并按新路径长度推进，不能只换地名。

**新主题用数据图。** 「步骤」与「分工表」均用 2 或 3 行 `rows`，`at` 是相对本卡的整数帧，不能填全局秒数。步骤行有 `label`，at 严格递增，适合流程或逐步核对。分工表行有 `label`、`value`、可选布尔 `accent`。行序与口播顺序可不同。相邻两张分工表若首尾连续、对应行标签相同，仅更新差异格。at=0 时立即转变，at 大于 0 时先显示「待对照」（可用 `pending` 改写），到点只显示新值。此时左栏 note 也应避免提前给出结论。固定「半包」「全包」内含主片的示意分工，遇到不同条款改用数据表。

**新增场景。** 在项目副本中给 `assets/scenes.cjs` 增加局部绘制函数，使用 440 × 290 的坐标、相对秒和 still 静态状态。同步维护 `draw` 的分派、`assets/paper.cjs` 的 names、completes（答案可读时间）、配对条件及 `assets/viewer.html` 的说明。优先沿用 SVG 基本图形和可复现的时间函数。测试第一帧、关键动作、尾帧、缩略图、速查页和透明合成。技术上也可直接在目标软件中另绘新组件。

**修改原则。** 计划是统一的时间来源。改成片剪点时重新生成下游文件。仅改某一句字时保留专题图不动。若手调过 Overlay 工程，先另存并对照迁移改动，避免覆盖手调版本。
