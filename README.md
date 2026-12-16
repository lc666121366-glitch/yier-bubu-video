# 一二和布布 · 小酒窝

[竖屏成片](output/xiaojiuwo-chorus.mp4) 采用 H.264 视频及 48 kHz 双声道 AAC 音频，1080 × 1920，24 fps，共 46 秒。每句占 138 帧，每个镜头边界有 12 帧交叉溶解。字幕已经烧录。

![八个镜头的成片截图](output/storyboard.jpg)

## 重建和检查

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

## 分镜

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

## 原始素材

`assets/` 保留用户提供的 `yier-bubu-three-views.zip` 内六个文件的原名和原始字节。扩展名均为 .png，文件头识别为 JPEG。校验值见 `sources.sha256`。素材的权利属于原权利人。

| 角色 | 正面 | 侧面 | 背面 |
|---|---|---|---|
| 一二 | 1000025011_7_oddq.png | 1000025013_8_hue6.png | 1000025015_9_rjcr.png |
| 布布 | 1000025017_10_uxji.png | 1000025019_11_nxol.png | 1000025021_12_fayg.png |

- `puppets.py` 直接从六张原图提取外轮廓作为透明蒙版。以脚底为支点，按身体部位加权变换，转身时切换原始视角，向右时水平翻转侧面图。人物的眼睛和四肢来自原图纹理。
- `garden.py` 和 `motifs.py` 以程序绘制水彩背景、野花和动态装饰。
- `lyrics.py` 使用用户提供的歌词。`fonts/Chorus.ttf` 是 [霞鹜文楷 Medium](https://github.com/lxgw/LxgwWenKai) 的改名子集，只含本片所需字符，许可见 [OFL](fonts/OFL.txt)。
- `score.py` 用振荡器、包络和合成混响制作 16 小节原创钢琴与八音盒配乐。每两小节对应一句歌词，全程无采样和人声。
