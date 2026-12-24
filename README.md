# 钴蓝余烬 · Cobalt Ember

五件带金色流光和蓝金粒子的 3D 钻石装备，适用于 Minecraft Java 版 1.21.4、1.21.5、1.21.10 和 26.3。仅替换钻石剑、镐、斧、锹和锄的外观。

钻石剑对比，左侧普通，右侧附魔。

![钻石剑](preview/Sword.gif)

镐、斧、锹、锄对比，上排普通，下排附魔。

![动画预览](preview/EmberFlow.gif)

[四件工具附魔对比](preview/EmberFlow.mp4) · [离线交互预览](dist/EmberFlow.html)

下载 HTML 后在支持 WebGL 的浏览器中打开。点击工具名称可切换五种模型。点击「普通」或「附魔」可在同一角度对比。拖动旋转、滚轮缩放、双击复位，按 H 隐藏界面。

钻石剑的流光从护手沿双刃扫到剑尖。流光沿着斧刃向下扫过，在锹尖汇合，沿锄头的弯钩滑向末端。钻石镐的流光从晶石向两端扩散。

## 安装

1. 选择与游戏版本匹配的资源包，下载 [1.21.4](dist/EmberFlow-1.21.4.zip) 、[1.21.5](dist/EmberFlow-1.21.5.zip)、[1.21.10](dist/EmberFlow-1.21.10.zip) 或 [26.3](dist/EmberFlow-26.3.zip)。
2. 在游戏的资源包菜单打开资源包文件夹，把 ZIP 放进去，无需解压。
3. 启用资源包。新版包含五件装备，建议停用旧版和单剑试用包。如果有其他钻石工具材质，请将本包移到更高优先级。

每件装备按附魔组件是否偏离默认值来选择外观。两种状态共用造型，附魔后粒子更密集，金色高光更频繁。原版附魔光效会叠加在游戏模型上。网页预览使用实时三维粒子，不模拟原版附魔光效。游戏内使用两层透明动画贴图模拟粒子，60 帧循环约 3 秒，侧面效果会有差异。已检查资源包文件和动画帧，尚未在游戏内实测。

## 本地构建

使用 Python 3.11 或更高版本，在仓库根目录运行以下命令。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/build.py
.venv/bin/python src/verify.py
```

构建结果写入 `dist/`。演示视频和 GIF 单独保存在 `preview/`，构建时不会重新录制。

- `src/forge.py` 生成五件装备的模型、贴图坐标和钴蓝余烬配色。
- `src/build.py` 生成动画帧、打包 Java 版资源包并合成离线预览。
- `src/viewer.html` 和 `src/fx.js` 控制交互视角与实时粒子。
- `vendor/` 包含 Three.js 和对应的 MIT 许可文件。

这是独立制作的非官方 Minecraft 资源包，与 Mojang 或 Microsoft 无关联。
