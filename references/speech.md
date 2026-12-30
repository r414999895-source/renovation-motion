# v4.2 口播建议与智能字幕

默认只生成建议。新模块没有删句、拼接、写入主表、剪映或生成视频的命令。先核原片身份、语言、声轨及时间起点。源时间从首个解码音频样本算起。首轨不是目标音轨或有音画偏移时，先用已有工具准备正确分析副本并记录回源偏移。禁止直接把分析秒数当作成片帧。不要覆盖人工修订的建议。

## 本机离线入口

PowerShell 示例。替换原片和新目录路径，使用本地运行时 Python 3.12 和已核对的依赖。单个短片分析一次，长录音按原有规则处理。输出目录不得存在。

~~~powershell
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$tool = "$HOME/.codex/skills/renovation-motion/scripts"
& $py -B "$tool/suggest.py" "原片.MOV" "新建议目录"
& $py -B "$tool/suggest.py" "原片.MOV" "词界复查" --engine fw --window 52 56
& $py -B "$tool/suggest.py" "原片.MOV" "锁段复查" --plan "v01/plan.json" --media-id talk --locked-only
~~~

- 默认 para 使用中文 Paraformer INT8 与 sherpa-onnx，CPU 4 线程。fw 使用 faster-whisper small 多语种 CPU INT8、中文、beam 1、词时标。两者共用 16 kHz 单声道与 Silero VAD。实测本机前者更适合这批装修口播。fw 逐段处理较慢，仅在需要时比较疑难短句。可指定 --threads 1 到 6。
- --vad fine 用 160 ms 静音与 110 ms 保护边，standard 为 240/80，long 为 300/80。仅影响人声分析，精剪原有 20 ms 能量窗、约 240 ms 候选、实际剪口保护和淡化策略不变。人声段可在 18 秒附近拆分。误并时缩短阈值，碎句多时试 standard 或 long，切勿直接删掉空隙。
- --window 输入绝对起止秒，跳过人声检测，只识别指定区间。--plan 与 --media-id 成对使用，读取带素材 SHA-256 的派生计划，保守保护该源已选中的所有区间；指纹不符即停。--locked-only 只分析这些区间，按源时间排列。局部及锁段模式每段不超过 28 秒，不推断其余空段。只传原片时无法知道其他工程中已锁定的区间。
- review.json 包含原声段、原始转写、对照段、复核原因、字幕候选、估算时间、可用时的词级结果和未检出人声的间隔。建议.csv 用于顺序听审。原文与展示建议分离，繁简、全半角可能归一化。未检测到人声的 0.65 秒以上间隔单列，需回听轻声、尾音、反应和场外对白。未检出不表示可删。
- 对照当前段之后最多三段、间隔不超过 8 秒，比较相似度和残句前缀。对数字、单位、否定、特定工序和对象等做规则保护。只有紧邻、文本归一化后完全相同、至少五字、无已知风险的前遍才可标成复听后考虑舍弃。这个标签不能判定主讲、提词、承诺真伪或表演优劣。即使没有标签，也要检查跨段重录和混声。特别核实“窗帘/纱帘”“不会掉/会掉”“至少/不超过”。
- 字幕按标点、语义词组和长度建议分行，强调数字及单位、行业词和限制词。key 必须与当句对照。timing 表示该行出点来源，段界为检测或指定区间终点，词界为模型候选，估时按长度分配。任一估算边界的两侧均须核听。没有原生词时标时不声称逐字对齐。接受后仍须经已有主表的源时间映射、实际口型和断句验收。不将建议直接写进 SRT 或已锁字幕。

## 环境与回归

本机独立运行时在 ~/.codex/renovation-asr-v42，包含 packages、para 和 fw，可通过 RENOVATION_ASR_HOME 改根目录。默认先用 RENOVATION_FFMPEG，再查 PATH、当前剪映版本目录。缺依赖时保留原 v4.1 工具，勿自动下载或把客户素材发往外部。音轨整段解码到内存，超长录音先按原片时间分块。已验证 Python 3.12、faster-whisper 1.2.1、sherpa-onnx 2.0.4、CTranslate2 4.9.4、onnxruntime 1.32.0。禁止仅凭库名认定其他版本有效。

离线回归仍运行 python -B scripts/regression.py。对新素材盲测时用独立标注 JSON，格式为 {"source":"原片.MOV","kept":[[1.2,3.4,"核对过的实说"]]}，按源时间排列。运行 python -B scripts/score_review.py 新建议目录/review.json 参考.json 新评分.json。只接受未传入锁定答案的整片建议。与参考重叠至少 0.2 秒（极短句取半长）的段拼接计字符编辑距离，整段计入可能包含邻句，须和单独识别已知选段区分。参考句被舍弃建议触及与实际误删分别报告。没有舍弃建议时其错误比例无分母。

上游与署名见 [FunASR / 阿里巴巴](https://github.com/modelscope/FunASR)、[模型协议](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE)、[Paraformer 中文转换模型](https://huggingface.co/csukuangfj/sherpa-onnx-paraformer-zh-2023-09-14)、[sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)、[Silero VAD](https://github.com/snakers4/silero-vad)、[faster-whisper](https://github.com/SYSTRAN/faster-whisper) 与 [Systran small](https://huggingface.co/Systran/faster-whisper-small)。Skill 包不含模型权重。
