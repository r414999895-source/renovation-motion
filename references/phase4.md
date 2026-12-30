# v4.4 离线选镜与运镜建议

沿用 phase3.md 的本机 Python 与两个 FFmpeg 变量。使用 -B，不写入旧文件。视觉工具依赖用户目录 .codex 下的 renovation-cv-v43、renovation-asr-v42/packages 和 renovation-vision-v44（可用 RENOVATION_VISION 重定向）。本机 CPU 推理，缺依赖时保持旧人工检查。安装包不再分发模型或第三方二进制。

- python -B scripts/broll4.py plan.json 本项目候选视频目录 索引目录 新候选.json。仅放当前项目可用视频，剔除原片、参考片和无授权片。按文件哈希去重，抽 12%、50%、88% 帧，中文向量与文件名混排，弱语境可用前两句补第三候选。sampleSec 只定位样帧。short 为真须换片或另选区间，检查画中字幕、动作、正反例、读数、同户证据和首尾。全空、损坏或结果存疑则保留真人。缓存损坏换新目录。
- python -B scripts/track4.py 原片.MOV 新跟踪.json --start-us 54100000 --frames 360 --hz 5。按正立 1080×1920 满幅、30fps 源片时间网格测双眼和手部，关键动作改 30 再测。只支持单人，不能认人，手部结果不保证覆盖所有手指。
- python -B scripts/keyframes4.py 新跟踪.json 组要求.json 新建议.json。组要求可用 {}，可指定 cuts 组内帧数组、cues 由 frame 和 text 组成、direction 为 push 或 pull、safe 为左上右下安全边界、protect 为工具或读数框数组、locked 或 motion 为真则保持。保持同组中位眼位，保护框限制峰值，间歇缺手、多人或行程不足保留原构图。仅采样估计，必须复核帽檐、字幕、工具、极值和直切。
- python -B scripts/plan4.py plan.json 映射.json 新分组.json。映射示例 {"sources":{"talk":"D:/项目/主讲.mov"},"hz":5,"options":{"a":{"locked":true}}}。键为素材 ID 及组首段 ID。只用于 30/1 正常原速，先验证映射。按连续可见组取样，默认保留既有曲线，newSuggestions 为真时单独试算新行程。输出 moves 为全片帧，观察和重音为组内帧。全程不回写，审美变化先展示方案后等待确认。
- 独立运行 python -B -m unittest discover -s scripts -p test4.py。旧 regression.py 保持独立。

本机《瓦工避坑》23 条素材、25 条历史选镜，混合语境前三找回 23 条，画面单独 10 条。该数据用于调试，无法代表新工地准确率。15 组实测保留旧曲线或保持原方案，14 个切口缩放差最大 0.143 个百分点。
