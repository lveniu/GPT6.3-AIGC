# Reddit / X 视频下载器

Windows x64 单文件桌面应用。yt-dlp 解析帖子并下载，PyAV 调用 FFmpeg 动态库合并分离的音视频轨道。分轨输出 MKV，不重新编码；单流保留下载格式。单文件程序在运行时释放 DLL，不包含 ffmpeg.exe。

## 构建与验证

安装 64 位 Python 3.12（含 Tk、pip），双击 build.cmd。首次构建需要联网；完成后在 dist 目录生成 MediaDownloader-DLL.exe。

src/app.py 是界面，src/media_engine.py 是下载与合并逻辑。构建结束后会用生成的 EXE 运行 src/smoke.py：通过本地 HTTP 下载两条合成媒体轨道，合并后分别解码检查。自检不访问 Reddit/X。升级固定版本的 yt-dlp 后请重新验证其内部合并器接口和真实帖子。

依赖来源：[yt-dlp](https://github.com/yt-dlp/yt-dlp)、[PyAV](https://github.com/PyAV-Org/PyAV)、[FFmpeg](https://ffmpeg.org/legal.html)。FFmpeg DLL 取自 PyAV Windows wheel；不是裁剪后的 LGPL-only 构建。对外分发前请核对各依赖的许可证及相应源码提供义务。
