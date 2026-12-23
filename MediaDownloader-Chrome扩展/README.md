# Chrome Reddit / X 视频下载助手
本机已注册下载组件。打开 chrome://extensions，开启开发者模式，点击“加载已解压的扩展程序”，选择本项目 chrome 子目录。登录 Reddit，打开 /comments/ 帖子，点击扩展按钮。结果显示在弹窗，默认保存到 Windows 的下载目录。不覆盖同名文件。
复制到其他电脑时，先解压到固定目录、运行 register.cmd，再加载 chrome 子目录。移动组件目录后需重新运行 register.cmd。
扩展没有 cookies 或全站读取权限，帖子模式仅在点击时在当前 Reddit 标签页发起同源帖子查询。只发送帖子 ID 和 Reddit 官方视频清单链接到本机组件，不向本机组件提供登录 Cookie。帖子模式仅支持 Reddit 托管的直接文件式 DASH 清单，不支持第三方外链、DRM 或要求媒体请求本身携带登录态的内容。403 或不支持的帖子会提示原因。
chrome/ 是浏览器适配层，native/host.py 是媒体下载与 FFmpeg DLL 合并层；与原来的独立桌面 GUI 分开。native/reddit-media-host.exe 是 Chrome 调用的组件，不是供双击的界面。重建组件：使用 64 位 Python 安装 av==19.1.0、yt-dlp==2026.12.12、pyinstaller==6.22.3，在项目目录执行 python -m PyInstaller --onefile --console --name reddit-media-host --collect-all av --collect-submodules yt_dlp.extractor --distpath native native/host.py。
卸载：在 Chrome 删除扩展，删除当前用户注册表项 HKCU\Software\Google\Chrome\NativeMessagingHosts\local.media_downloader.reddit，再删除文件。

## 1.1.0：直接保存 MP4
已加载本项目的 Chrome 用户：在 chrome://extensions 找到本扩展，点击重新加载；若 Chrome 提示，请确认新增下载权限。无需重新注册本机组件。
直接打开 packaged-media.redd.it 或 v.redd.it 的 HTTPS MP4 标签页，点击「下载当前视频」。此模式使用 Chrome 下载管理器，按 Ctrl+J 查看结果、失败原因和实际位置。文件名冲突时自动改名。它保留当前文件的画质、音轨，不请求其他清晰度或额外音轨；过期地址需重新从 Reddit 打开。扩展不自行保存直链或其查询参数，Chrome 按正常下载流程管理历史。
## 1.2.0：X / Twitter 视频
打开 X 或 Twitter 的公开 status 帖子或 /video/N 页面后，点击「下载当前视频」。扩展只发送帖子 ID 与视频序号，不读取或转发浏览器 Cookie。选定 /video/N 时只取第 N 段；没有指定序号时取第一个可用视频。需登录才能读取的帖子不在支持范围内。本机组件获取 X 托管的 MP4，检查文件能解码后才报告保存路径。文件位于 Windows 下载目录，不覆盖同名视频。
从 1.1.0 升级需同时更新 chrome 目录与 native/reddit-media-host.exe。若沿用原安装目录，只需在 chrome://extensions 重新加载；若使用新目录，先运行 register.cmd，再加载该目录下的 chrome 子目录。