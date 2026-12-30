# v4.1 主表与回归

已有 plan.json 保持原用法。新项目复制 [project.json](../assets/project.json) 到工作目录。示例中的路径、时间和台词均为演示。只改主表，不再另手调派生的 plan.json。下文 SKILL 代表本技能根目录。

## 时间与身份

- schemaVersion 为 1。rate.num / rate.den 是准确帧率，sampleRate 默认 48000。用累计帧数换算采样，输出 edit.segments 内的 start、end、sampleStart、sampleEnd 均为左闭右开。派生 total 含尾板，edit.speechEnd 不含显式尾板。30000/1001 仅在 Overlay 的 exportFps 映射为 29.97。未支持的枚举仍给出提醒。
- media 每项 id 唯一，path 以主表目录为基准。给已核对的素材登记 sha256，可以用 PowerShell 的 Get-FileHash -Algorithm SHA256 -LiteralPath 获取。先核对文件内容与项目归属再登记。切勿依赖目录排序。media 命令按流读取全部文件，缺失指纹、文件变化或无法读取均报错。check 和 build 只验证计划，不读取素材；无指纹时不能声称已验证原片。
- segments 按输出顺序排列。id 是稳定的段标识，frames 是确认过的输出帧数。source 指向原声及默认画面，proxy 记录分析副本，insert 记录替代画面并附 evidence。三者用 media 的 id 和绝对 inUs、outUs（整数微秒）。源时长与成片相差超过一帧时须核对，变速等情况在对应源对象的 mapping 写明原因和映射依据。工具只记录映射，不自动解析变速曲线。可另存关键词、动作、审核状态、锁定说明、锚点和理由。最后可加一个 tail 为 true 的尾板段，可无源，速查起点与其对齐。
- cards、captions、titles、guards、gestures 和 moves 的 start/end 使用 [段 ID, 局部帧]，局部帧可写 "end" 指向该段出点。recap 只写 start。跨段事件用不同段的起止锚点。rows.at 和 anchors 中的帧可用同样的锚点或原卡内局部帧。数值局部帧不会随卡内剪点移动。整段字幕省略 text 时读取该段 text，拆句显式写文字。时长变化后检查段内动作和词时标，超界应修正。不要把估时当成实测。
- 有人物运镜时，在真人段给 group 写组名，完全遮挡段填 null。画中画仍属真人可见。moves 的 from/to 为百分比，跨句推拉写成一条，停留写相同值。所有带组名的段必须完整覆盖。相邻可见段自动加入 cuts，跨组也复核。遮挡期可留空，原 zoom_track 的空档 100% 行为保留。原有 camera.py 接口及 C 版参数不变。plan.camera 存储采样输入，脚本输出逐帧百分比，渲染器仍需按实际锚点应用 affine。切口差超过 0.3 个百分点时输出 flaggedCuts 并返回码 2。检查结果只针对参数。

## 使用与验证

```text
node "SKILL/scripts/motion.cjs" check project.json
node "SKILL/scripts/motion.cjs" media project.json
node "SKILL/scripts/motion.cjs" build project.json v01
python -B "SKILL/scripts/camera.py" v01/plan.json
node "SKILL/scripts/audit.cjs" project.json --os v01/overlay.json --srt v01/subtitles.srt
python -B "SKILL/scripts/regression.py"
```

按需检查实际生成的文件。派生计划留在工作目录，包含源信息。HTML 不包含 edit 和 camera，但仍可显示字幕等内容。新版本使用独立输出目录。只需示例测试时跳过 media，示例不附原片。旧项目没有源段时沿用原格式，不虚构映射。

工具默认沿用 PATH 与 Node 模块解析。路径有冲突时在当前进程用 RENOVATION_FFMPEG 和 RENOVATION_FFPROBE 明确指定可信的完整可执行路径，RENOVATION_SHARP 指向已有 sharp 包目录。不要修改系统配置。FFprobe 若缺帧数、起点或单流时长，摘要标为待复核。提醒仍是非阻断项，需看输出文字。

离线回归入口使用 Python 和 Node，临时目录自动清理。测试校验 v4 图解和文字基准、报价换值、分数帧率、素材指纹、错源、跨段重排和 C 版参数。涉及样式变化时先取得用户确认，再核对视觉差异，不能为使测试通过直接刷新基准。
