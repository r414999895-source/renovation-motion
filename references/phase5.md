# 第五阶段 · 剪映分轨交接预检

当前仅验证本地素材交接。剪映原生可编辑能力未通过，不能称为已完成草稿。保留 v4.4.1 生产路径。用 phase3.md 的本机 Python、RENOVATION_FFMPEG 及 RENOVATION_FFPROBE。

python -B scripts/handoff5.py 材料目录/plan.json 新校验目录

从已锁主表派生测试交接单。不要手调派生时间。测试规格 1080×1920、恒定 30fps、独立无声视频及 48kHz 双声道 PCM WAV。帧区间左闭右开。仅支持同目录一段一文件。例子如下。

~~~json
{"frames":90,"fps":30,"main":[{"file":"A.mp4","start":0,"end":90,"zoom":[[0,100],[89,106]]}],"insert":[{"file":"cut.mp4","start":30,"end":60}],"alpha":[{"file":"title.mov","start":0,"end":90}],"voice":[{"file":"voice.wav","start":0,"end":90}],"captions":[{"start":0,"end":30,"text":"开场"}]}
~~~

沿用旧锚点和曲线，zoom 仅描述待测局部帧与比例。工具检查主画面和原声无间断、同轨不重叠、关键帧边界、媒体全程解码、透明首中尾和音频样本数，生成带 SHA-256 的 timeline.json 与独立 SRT。没有账号操作、自动提交、原生工程写入或导出。透明整层不能拆成可编辑文字。

使用官方多轨接口时按 jianying-create 执行。仅传必要素材。新工程组合入口本次有效参数为 kind=editor、requestId、hostConversationId、prompt、attachments，不加 projectName。失败或状态不明不可自动重复计费。保留项目和绑定会话，原任务按回执核查。制作完成后还要检查时长画幅、改字、插镜替换、关键帧可移动、关闭单轨、透明边缘、声音唯一、保存重开和导出对齐。缺证据标为未验证。

本机 12.0.0.15020 测试导入 5 件成功，制作返回 studio_turn_failed，时间线 0 秒。仅新草稿和素材导入有证据，不能据此判定具体故障原因。
