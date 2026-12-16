# 云芽岛 · 星鲸巡游

![互动壁纸预览](outputs/云芽岛动态壁纸/巡游预览.gif)

下载后可直接打开下面的文件。游戏和壁纸都能离线运行。

- **游戏** 打开 [云芽岛.html](outputs/云芽岛/云芽岛.html)，可以种菜、搭桥、摸猫、向星鲸许愿。存档保存在浏览器里，换电脑或换文件路径时可能读不到旧存档。
- **动态壁纸** 打开 [星鲸巡游.html](outputs/云芽岛动态壁纸/星鲸巡游.html) 预览，或将 [Lively 壁纸包](outputs/云芽岛动态壁纸/云芽岛-星鲸巡游-Lively.zip) 拖入 Lively Wallpaper，再选择显示器。点星鲸、猫、风车和菜地都有反馈。可在壁纸设置中调节帧率、亮度和鼠标互动。
- **美术工程** `outputs/云芽岛/` 中有两个 Aseprite 工程和一个已嵌入贴图的 Blender 工程。壁纸的场景合成与交互由 HTML 和 JavaScript 实现。

## 重新构建

进入 `work/cloudbud`，使用 Python 3 和 Pillow。`detail/`、`moon/` 及风车素材已包含在仓库内，构建网页无需运行 Blender 或 Aseprite。

```powershell
py -3 -X utf8 build.py
py -3 -X utf8 wallpaper.py
```

浏览器验证脚本使用 Node.js、`playwright-core` 和安装在默认路径的 Windows 版 Chrome。先运行 `wallpaper-check.cjs` 生成预览帧，再运行一次 `wallpaper.py` 即可更新 Lively 压缩包。

```powershell
npm install --no-save --package-lock=false playwright-core@1.66.0
node wallpaper-check.cjs
py -3 -X utf8 wallpaper.py
node validation.cjs
node play.cjs
```

若要重绘像素素材，先安装 NumPy。`sky.py` 会调用 `art.py` 生成基础图层，`detail.py` 生成细化图层，`voyage.py` 生成星鲸夜景和角色动画。`rotor.py` 供 Blender 运行，`island.lua` 与 `procession.lua` 供 Aseprite 运行。
