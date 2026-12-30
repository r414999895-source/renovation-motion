# v4.3 · 成片跳切复查与渲染复用

不改主表、素材或成片。沿用 v4.2 的原声锁、只出删句建议、镜头参数、分轨与画质标准。全部命令从 Skill 目录调用，Python 用本机 Codex Python 3.12（含 NumPy），加 -B。环境变量只设在当前进程，无需改 PATH。

## 本机配置示例

```powershell
$py="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$base="$HOME/Documents/Codex/2026-12-19/renovation-motion-12-19-skill-1"
$env:RENOVATION_FFMPEG=(Get-ChildItem "$base/work/lib/imageio_ffmpeg/binaries/*.exe").FullName
$jy="$HOME/AppData/Local/JianyingPro/Apps/12.0.0.15020"
$env:RENOVATION_FFPROBE="$jy/ffprobe.exe"
$env:RENOVATION_NVENC="$jy/ffmpeg.exe"
$env:RENOVATION_SHARP="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/sharp"
& $py -B scripts/regression.py
```

升级剪映或移动历史工具后要重新确认绝对路径。依赖缺失时用原命令并报告未检查项。光流优先加载现有 cv2，备用为 ~/.codex/renovation-cv-v43（本机既有 OpenCV headless 5.1，许可随库保留）。版本包不分发外部二进制。

## 已知直切复核

```powershell
& $py -B scripts/jumps.py plan.json master.mp4 新复核.json --locked-aac 锁定版.mp4
```

仅在 camera.cuts 准确、正立 1080×1920、30 fps 恒帧率且帧数一致时用。先确认计划与成片对应，不能仅凭帧数判断。可省略 --locked-aac。指定时比对首条 AAC 的 ADTS SHA-256，另查同步与起始时间。退出 2 且有新报告表示有待核项，运行异常或无报告不可放行。空 cuts 不代表全片通过。

保留 camera.py 的 0.3 个百分点门槛。另对缩小到 360×640 的画面用背景角点双向 LK、RANSAC 筛选，至少 8 个内点，覆盖横向 125 px。中位位移超过 1.8 px 或拟合缩放变化超过 1.2%，同时超过对应邻帧基线 3 倍记 jump。弱纹理或边界不足记 review。stable 仅指背景。px360 乘 3 折回原图。maxBackgroundPx1080 为前后半秒内可测的最大位移。centerMAD 对照 centerTypical 排查主体区域变化，需回看动作、字幕遮挡、口型和手位。摇镜、多人、遮挡和构图变化可干扰结果。不自动改剪。逐帧解码只保留 31 帧灰度窗口。

## 可选缓存

```powershell
& $py -B scripts/render_cache.py cpu 原片.MOV 新预览.mp4 --start-us 54100000 --frames 180 --cache D:/项目/缓存
& $py -B scripts/render_cache.py art plan.json 新图解.mov --cache D:/项目/缓存 --font C:/Windows/Fonts/msyh.ttc --font C:/Windows/Fonts/msyhbd.ttc --font C:/Windows/Fonts/arial.ttf
```

输出父目录须存在，文件必须新建。项目使用私有缓存目录，单写入者，渲染期间锁定输入。miss 生成并校验，hit 重验 SHA-256 与媒体结构后复制。仅源片 SDR BT.709 有声竖屏同画幅用 cpu 或 gpu，单位是源时间微秒与输出帧数。首轮加全文件哈希成本，一次性任务直接走原流程。仅快看节奏时可把 cpu 改为 gpu，本机旧驱动用剪映随附构建，失败改 cpu。硬编预览体积更大且客观画质较低，不作交付或透明轨。命中后仍抽查首尾、旋转与同步。

art 复用整条预乘 ProRes 4444 图解。必须提供全部实际字体，字体回退、系统环境或依赖变更时换缓存目录。键包括图解字段、布局、手势、总结、时基、脚本、字体内容与工具版本。单改独立字幕或标题仍可命中，字幕、标题和最终合成需重新生成。改动图解则重建全轨。缓存不自动淘汰，磁盘不足时停用，锁定交付后按项目清理。旧 mov 命令持续可用。

本机回归基准为《瓦工避坑》两版各 14 点、3 条原片各 9 对连续与 6% 缩放样本。背景判定全部符合标签。408 帧 quote 示例单改字幕后命中，与旧命令逐字节一致。复测须区分真实切点和人为注入，不能外推所有跳切。
