# v4.4.1 选镜与安全复查

沿用 phase4.md 的 Python、FFmpeg 及本地模型，命令加 -B。仅 30/1 帧率。输入输出均为 JSON 文件路径，帧区间左闭右开。只给建议，不写主表、不自动改剪。重要审美变化先展示方案，等用户确认。

1. 新项目使用 python -B scripts/window4.py plan.json 项目素材目录 allow.json 缓存目录 windows.json。allow 是用户指定的本目录文件名数组。不要把主讲、参考片或外项目混入。逐条解码，异常列 excluded。长于 180 秒的素材先拆段。每秒约一张语义特征，候选按整段支持程度在 30 fps 网格搜索。可用 --tags tags.json 传入经核对的 SHA256 到内容描述映射。输出 top3、inUs、outUs、decoded 与变化风险。丢弃 decoded 为假的窗口，检查语义、动作、正反例、源字幕、读数和切口。缓存只供单进程写入。保持 v4.4 broll4.py 首选策略，按同一授权清单另查新窗口，禁止使用清单外、短缺、损坏的文件。建议帧网格不代表语义证据精确到一帧。
2. 已剪参考版反查用 python -B scripts/relink4.py 参考.mp4 素材目录 allow.json spans.json relink.json。spans 是参考版插镜帧区间数组，如 [[27,111]]。每段至少 8 帧，输入视频各不超 180 秒。按 7 个时间点比较中段亮度图与常见裁切，mae 越低越近。低纹理、同源副本、变速、遮挡和未知裁切均会误匹配。确认命中后仍需回看首尾。不同于新项目选镜，不用回查成绩代替新片测评。
3. 先用 track4.py --hz 30 获取逐帧记录，按同机位连续可见组合并，frame 从组首连续编号。执行 python -B scripts/guard4.py track.json job.json guard.json。示例 {"moves":[[0,90,100,108]],"hands":2,"overlays":[{"start":0,"end":90,"box":[80,1380,1000,1480]}]}。moves 必须覆盖整组，支持 anchor、safe、cuts、locked。tools 与 overlays 格式相同，工具框跟随底片，图文框固定在屏幕，均为 1080×1920 左上右下坐标。按真实情况指定需保护的手数。keep-existing 表示禁止自动套用，回看标记。review-candidate 仍等确认。图文框相交不等于遮住指尖，原片出框与变换新增越界分别核查。

《六个收尾》18 个文件中 1 个解码异常。13 条历史选镜前三找回从 11 到 12，首位从 9 到 8，因此新增模块只补充。参考画面反查找回 13 个文件，最大入点误差 1 帧。1313 帧真人样本均有单脸，但手部与字幕框重合较多，保留原构图。运行 python -B -m unittest discover -s scripts -p "test4*.py" 及独立 regression.py。
