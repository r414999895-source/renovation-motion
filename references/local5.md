# v4.4.3 本地分轨交付

仅本地文件，不接管剪映，不调用积分。原生草稿需另行授权和实测。沿用 phase3.md 的 Python 与 FFmpeg 环境、phase5.md 的短样预检。保留旧成片，所有新产物写到新项目副本。

## 从锁定剪辑表导出

1. 本版仅处理正立 1080×1920、30 fps、原速 SDR。按已锁左闭右开剪点生成满长无声人物底片，所有全屏插镜下仍需保留同段原片。画面不足不要重复尾帧填充。导出同步 48kHz 双声道 PCM WAV，若有压限与响度处理另记混音参数。
2. 每个确认插镜输出一条精确帧长、同规格、无声 MP4，保留来源文件与入出点。图文单独导出全长带透明通道的章节层，SRT 与样式文件分开。主表为唯一编辑入口，plan.json 只作派生传递。不要把测试窗口自动作为剪点。
3. 生成如下结构。cuts 为 plan.edit.segments 的有效剪辑段，不含尾板，insert 从相同剪点派生。source 和 insert 的 inUs/outUs 是各自源时间，最多允许 1 帧量化差。subs 为成片起止帧与文字。moves 使用 camera.py 格式，连续覆盖全部帧。tracks 文件名按下方示例填写。main、voice、alpha 放交付根目录，插镜可放在子目录。
   
~~~json
{"frames":90,"fps":30,"tracks":{"main":"talk.mp4","voice":"voice.wav","alpha":"chapter.mov","roll":"roll.mov"},"cuts":[{"id":"a","start":0,"end":90,"frames":90,"source":{"id":"src.mov","inUs":0,"outUs":3000000},"insert":{"id":"detail.mp4","inUs":0,"outUs":3000000},"text":"看接口"}],"insert":[{"start":0,"end":90,"file":"shots/a.mp4"}],"subs":[[0,90,"看接口"]],"moves":[[0,90,100,100]]}
~~~

4. python -B scripts/roll5.py 项目/plan.json 项目/roll.mov 生成整条 ProRes 4444 插镜层。区间内部不透明，区间外透明。此层和单个插镜二选一。用本地支持硬链接的文件系统，需足够磁盘，长片多素材时分批准备，预留 CPU 内存。失败时保留独立插镜。
5. python -B scripts/delivery5.py 项目/plan.json 项目/交接表 生成时间线 CSV、缩放参数 CSV、独立 SRT 与 SHA-256 清单。核查预切片段、全长轨道、逐帧插镜 Alpha、章节首中末透明、原声样本数、字幕与运镜。哈希覆盖运行时交付目录内的普通文件，清单自身除外。初剪参考片与原始插镜另核对。该工具不从画面反推运镜，表内缩放为声明值。未通过审美确认的建议只列候选表。复查全片开中尾、切点、手势及重音后报告验收范围。
6. 测试用 python -B -m unittest discover -s scripts -p "test5*.py" 和旧版测试。不要把 JSON、SRT 或透明 MOV 称为原生剪映草稿。不同编辑器的字体、响度、透明边缘和关键帧插值需分别实测。
