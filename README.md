# 一二和布布 · 小酒窝

## 第二版 · 八镜剪纸动画

[第二版 MP4](output/xiaojiuwo-chorus-v2.mp4) · [逐秒抽帧](output/seconds-v2.jpg) · 1080 × 1920 · 24 fps · 46 秒 · H.264 / AAC

![第二版八镜实际画面](output/storyboard-v2.jpg)

| 起始秒 | 场景 | 动作 |
|---:|---|---|
| 0.00 | 花园小径 | 一二举爪招呼，布布从远处小跑过来回挥 |
| 5.75 | 星空与行星 | 两人在高低错开的星星上合掌、闭眼、张开双臂 |
| 11.50 | 彩虹云海 | 侧身屈膝蓄力、蹦跳三次，落地后鼻尖靠近 |
| 17.25 | 蛋糕店 | 隔着桌子轮流探身，手势和晃脚配合气泡应答 |
| 23.00 | 拍立得相册 | 上下两张照片里交替捧脸、歪头、单眼眨眼 |
| 28.75 | 月夜卧室 | 一二在床上抬爪、闭眼入睡，布布在梦里招手 |
| 34.50 | 海边栈桥 | 两人一前一后绕圈换位，各自转身 |
| 40.25 | 灯火下的桥 | 跑近后转身、交叠双臂，贴脸闭眼轻晃 |

成片自检通过。文件大小为 27,337,815 字节。全片解码 1,104 帧，人物区域的帧哈希均不同。FFmpeg 在 −55 dB 阈值下未检出持续 0.25 秒或更久的冻结。八句字幕各覆盖 138 帧。综合响度为 −14.0 LUFS，真峰值为 −1.5 dBTP。

### 重建第二版

在仓库根目录执行以下命令，依赖 Python 3.12、FFmpeg 和 ffprobe。

```sh
python3 -m venv work/venv
. work/venv/bin/activate
python -m pip install -r requirements.txt
sha256sum -c sources.sha256
python chorus_v2.py
python verify_v2.py
```

- `rig_v2.py` 从六张三视图原图的透明蒙版分离头、躯干、左右手臂和左右脚。侧视图中完整的爪子供两侧复用，遮挡处用角色自身的纹理延展。头、肩、髋围绕各自支点旋转。闭眼、半闭和眨单眼以局部贴片切换。转身按角度切换正面、侧面、背面。
- `worlds.py` 绘制八套布景。`chorus_v2.py` 按每句 138 帧编排动作，烧录两行歌词，并用 FFmpeg 归一化音量。配乐来自仓库里 `score.py` 的原创钢琴和八音盒曲谱，无人声。
- `verify_v2.py` 逐镜检查两个角色在每个连续 24 帧窗口内的四肢局部角度变化，独立解码 MP4，检查字幕像素、人物区帧差和全画面冻结，并测量响度。每秒抽一帧生成 `work/seconds0.jpg` 和 `work/seconds1.jpg`，另存八镜截图至 `output/storyboard-v2.jpg`。

## 第一版存档

[竖屏成片](output/xiaojiuwo-chorus.mp4) 采用 H.264 视频及 48 kHz 双声道 AAC 音频，1080 × 1920，24 fps，共 46 秒。每句占 138 帧，每个镜头边界有 12 帧交叉溶解。字幕已经烧录。

![八个镜头的成片截图](output/storyboard.jpg)

### 重建和检查

在仓库根目录执行以下命令。云端渲染使用 Python 3.12，需有系统 Cairo 库和支持 libx264 的 FFmpeg、ffprobe。Debian / Ubuntu 的系统包为 `libcairo2` 和 `ffmpeg`。

```sh
python3 -m venv work/venv
. work/venv/bin/activate
python -m pip install -r requirements.txt
sha256sum -c sources.sha256
python render.py
python verify.py
```

`render.py` 先在 `work/` 合成声音并编码视频，编码成功后替换 `output/xiaojiuwo-chorus.mp4`。`verify.py` 检查音视频参数、解码帧数、人物区域帧差和全画面冻结，并对每句过渡区以外的字幕进行字形匹配。

### 分镜

| 起始秒 | 画面 | 动作 |
|---:|---|---|
| 0.00 | 蓝天和飞信 | 一二张望、跃起转身，布布从右侧跑来 |
| 5.75 | 星星吊饰 | 交替歪头、摆手和跳跃 |
| 11.50 | 红线相连 | 两人小步靠近、鼻尖相碰 |
| 17.25 | 音符气泡 | 相对探身、点头应答 |
| 23.00 | 粉色花环 | 跟随节拍左右摇摆、脸颊靠近 |
| 28.75 | 月亮和流星 | 背身看星星，先后转身对望 |
| 34.50 | 星光烟花 | 轮流腾空转圈、一起跳起 |
| 40.25 | 心形花环 | 并肩跳近，贴着脸轻晃 |

### 原始素材

`assets/` 保留用户提供的 `yier-bubu-three-views.zip` 内六个文件的原名和原始字节。扩展名均为 .png，文件头识别为 JPEG。校验值见 `sources.sha256`。素材的权利属于原权利人。

| 角色 | 正面 | 侧面 | 背面 |
|---|---|---|---|
| 一二 | 1000025011_7_oddq.png | 1000025013_8_hue6.png | 1000025015_9_rjcr.png |
| 布布 | 1000025017_10_uxji.png | 1000025019_11_nxol.png | 1000025021_12_fayg.png |

- `puppets.py` 直接从六张原图提取外轮廓作为透明蒙版。以脚底为支点，按身体部位加权变换，转身时切换原始视角，向右时水平翻转侧面图。人物的眼睛和四肢来自原图纹理。
- `garden.py` 和 `motifs.py` 以程序绘制水彩背景、野花和动态装饰。
- `lyrics.py` 使用用户提供的歌词。`fonts/Chorus.ttf` 是 [霞鹜文楷 Medium](https://github.com/lxgw/LxgwWenKai) 的改名子集，只含本片所需字符，许可见 [OFL](fonts/OFL.txt)。
- `score.py` 用振荡器、包络和合成混响制作 16 小节原创钢琴与八音盒配乐。每两小节对应一句歌词，全程无采样和人声。
