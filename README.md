# 一二和布布 · 小酒窝

## S04 蛋糕店 · S05 拍立得相册

[S04 无声成片](output/S04-rig.mp4) · [S05 无声成片](output/S05-rig.mp4) · [配唱对齐点、逐帧审计与复现](output/S04-S05-rig-report.md)

两镜沿用 S07 的原图分层绑定和 S02、S03 的双行字幕。1080 × 1920、30 fps，分别为 294 帧和 151 帧。配唱位置取自[逐字参考表](docs/xiaojiuwo/vocal-cues.csv)，尚待母带复听。

## S02 星空与行星 · S03 彩虹云海

[S02 无声成片](output/S02-rig.mp4) · [S03 无声成片](output/S03-rig.mp4) · [原唱对齐点、逐帧检查与复现](output/S02-S03-rig-report.md)

两镜采用 S07 原图分层绑定，1080 × 1920、30 fps，分别为 306 帧和 285 帧，已烧录两行歌词。按[分镜](docs/xiaojiuwo/README.md)保留 S03 收步后的脸间亮缝。尚无这两句的原唱，时间按[逐字参考表](docs/xiaojiuwo/vocal-cues.csv)标注。

## S08 灯火下的桥 · S01 花园小径

[S08 无声版](output/S08-rig.mp4) · [S01 无声版](output/S01-rig.mp4) · [原唱对齐点、逐帧自检和复现](output/S08-S01-report.md) · [分镜](docs/xiaojiuwo/README.md)

沿用 S07 的侧面原图和[拥抱原型](output/hug-study.md)。两镜均为 1080 × 1920、30 fps，已烧录歌词。S08 接抱姿，134 帧。S01 从花丛相认到隔空张开双爪，302 帧。两段均缺对应原唱音轨。

## S07 重做 · 你不知道你对我多么重要

[原图绑定带声样片](output/S07-rig.mp4) · [带帧号抽帧](output/S07-rig-frames.jpg) · [验收报告](output/S07-rig-report.md) · [180 帧检查数据](output/S07-rig-audit.csv)

本次只制作 S07。保留旧版 `output/S07-vocal.mp4` 作为已对齐的原唱音源，重建时不要覆盖它。按下文第二版的环境安装依赖后，在仓库根目录执行以下命令。

```sh
sha256sum -c sources.sha256
python s07_take.py
python verify_s07_take.py
```

`s07_layers.py` 从一二、布布的侧面原图拆层，`s07_blocking.py` 控制足底落点、肩肘掌、头部与贴脸位置，`s07_take.py` 合成画面并原样复用 AAC。下方保留旧版说明和复现命令，供对照。

## S07 旧版单镜动作验收 · 你不知道你对我多么重要

[下载 S07 原唱带声版](output/S07-vocal.mp4) · [下载 S07 静音样片](output/S07-motion.mp4) · [带时间的动作抽帧](output/S07-frames.jpg)

1080 × 1920，30 fps，6.00 秒，H.264。歌词已烧录。带声版使用用户提供的原唱片段，音轨为 48 kHz 双声道 AAC。原样复制静音样片的视频流，180 帧画面与时间戳逐帧一致。只渲染 S07，保留其余镜头与两版旧片。

![S07 动作抽帧，截取角色与爱心区域](output/S07-frames.jpg)

- 0.00–3.66 秒。布布先起步，一二随后。每人交替走七步。每只脚单独记录落点、离地高度与脚掌滚动角度，接触阴影随之变化。视线先转向对方，肩髋随后转动，收步减速。
- 3.78–4.06 秒。用旋转后脸颊的轮廓确定贴合位置。近侧手臂一高一低，掌心落在对方背侧，远侧手臂由躯干遮挡。拥抱后保留呼吸、弯眼、微笑和手掌轻抚。
- 4.36 秒后。爱心从两人上方浮起。解码画面中首次检出红心为 4.40 秒。

### 重建与复核 S07

使用下文第二版的 Python 环境与仓库依赖，在仓库根目录运行。

```sh
python s07.py
python verify_s07.py
```

用保留的静音样片和用户提供的 48 kHz MP3 合成带声版。以下命令使用解码后的前 288,000 个采样点，裁去末尾 16 毫秒近静音段。两轨均从零开始，时长均为 6.000 秒。原始 MP3 未单独入库。

```sh
ffmpeg -i output/S07-motion.mp4 -i xiaojiuwo-s07-original-audio.mp3 \
  -map 0:v:0 -map 1:a:0 -c:v copy -af "atrim=end_sample=288000,asetpts=N/SR/TB" \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart output/S07-vocal.mp4
python verify_s07.py output/S07-vocal.mp4
```

`s07_pose.py` 编排步态、转身与环抱。`s07_bears.py` 根据仓库六张三视图逐帧重绘轮廓、五官和四肢。`s07_meadow.py` 绘制水彩星空、草地和字幕。固定机位，全程使用代码渲染。

自检分别检查运动参数和成片像素。支撑脚在摆动期间保持原位，最后四步路径平均速度依次为 138.4、127.0、83.2、26.8 像素/秒。环抱稳定后，合成手臂前的胸部轮廓间距为 21–23 像素。解码 180 帧，532 个支撑脚位置均检出深色接触轮廓，字幕核心像素最低匹配率 99.84%。手掌落点、前景掌色与爱心时序检查通过。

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
