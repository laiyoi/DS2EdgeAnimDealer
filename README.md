# DS2 EdgeAnim Dealer

死亡搁浅 2（Death Stranding 2）边缘动画（EdgeAnim）处理工具集：把游戏里的动画资源从 JSON 提取、解码、转 SMD，再到 Blender 渲染、视频加字拼接的完整流程。

## 本工具基于 [Odradek](https://github.com/ShadelessFox/odradek/)（Decima 游戏资源导出工具）使用，依赖它从游戏文件中导出动画、骨架、事件等 JSON 资源。

## 目录结构

| 目录 | 用途 |
| --- | --- |
| `Skelejson/` | 输入：骨架 JSON（`Skeleton_<gid>_<idx>.json`） |
| `SkeleAnimaRes/` | 输入：动画 JSON（`SkeletonAnimationResource_<x>_<y>.json`） |
| `utiles/` | 第三方工具：`edgeanimdecompiler64.exe`、`Edgetosmd_i.exe` 等 |
| `edgeskel_output/` | 输出：提取出的 `.edgeskel` 骨架二进制 |
| `edgeanima_output/` | 输出：提取出的 `.edgeanima` 动画二进制 |
| `txt_output/` | 输出：解码后的动画 `.txt` |
| `smd_output/` | 输出：转换并修正头部的 `.smd` 文件 |
| `events_out/` | 输出：odradek 导出的事件/音效资源 JSON |
| `rendered_videos/` | 输出：Blender 渲染的 `.mkv` 视频 |
| `processed_clips/` | 输出：ffmpeg 加字处理后的 `.mp4` 片段 |

> 以上目录中的数据文件都被 `.gitignore` 忽略，目录本身通过 `.gitkeep` 保留。

## 工作流程总览

```
Skelejson/ + SkeleAnimaRes/
    │  process_animations.py
    ▼
smd_output/ （.smd 文件）
    │  preview_matches.py
    ▼
matched_pairs_preview.json
    │  render_pairs.py（Blender）
    ▼
rendered_videos/ （.mkv）
    │  concat_videos.py（ffmpeg）
    ▼
concatenated_output.mp4
```

---

## 核心脚本

以下 4 个脚本是仓库的核心工具。

### 1. process_animations.py — 全流程提取与转换

将游戏导出的动画 JSON 一步步转换成带真实骨骼名的 SMD 文件。

```bash
python process_animations.py
```

处理步骤：

1. 读取 `Skelejson/` 的骨架 JSON，base64 解码出 `.edgeskel`
2. 读取 `SkeleAnimaRes/` 的动画 JSON，base64 解码出 `.edgeanima`
3. 用 `utiles/edgeanimdecompiler64.exe` 解码动画 → `txt_output/` 的 `.txt`
4. 用 `utiles/Edgetosmd_i.exe` 转换 → `smd_output/` 的 `.smd`
5. 从骨架 JSON 的 `Joints` 解析真实骨骼名，修正 SMD 的 nodes 头部
6. 用 odradek 导出事件资源，提取文本标签和音效名（`events_out/`）
7. 按 `{文本}_{音效}_{body/arm}_{x}_{y}.smd` 格式重命名

前置条件：

- `utiles/` 下需要 `edgeanimdecompiler64.exe` 和 `Edgetosmd_i.exe`
- 需要外部程序 odradek（脚本内配置路径 `D:\下载\odradek\odradek.exe`）
- 需要游戏本体路径（脚本内配置 `K:\SteamLibrary\...`）用于 odradek 导出事件

### 2. preview_matches.py — 匹配 arm/body 动画对

扫描 `smd_output/`，把 arm 与 body 动画按前缀、骨骼 ID、帧数匹配成对，输出预览结果。

```bash
python preview_matches.py
```

- 输入：`smd_output/*.smd`（文件名格式 `arm_<skel>_<anim>.smd` / `body_<skel>_<anim>.smd`，允许前缀）
- 输出：控制台打印匹配结果 + 生成 `matched_pairs_preview.json`
- 匹配策略：同帧数精确匹配 → 帧数 fallback 匹配 → catch-all 兜底匹配，并统计未匹配文件

### 3. render_pairs.py — Blender 批量渲染

Blender 脚本：读取 `matched_pairs_preview.json`，逐对导入 arm/body 的 SMD 到对应骨骼并渲染动画。

```bash
blender --background E:\工程文件\blender\odradek.blend --python render_pairs.py
```

- 输入：`matched_pairs_preview.json` + `smd_output/` 中对应的 SMD 文件
- 输出：`rendered_videos/*.mkv`（H.264，按配对 `video_name` 命名）
- 行为：自动跳过已存在的输出文件；SMD 导入失败或文件缺失会跳过该对
- 注意：需要在 Blender 中安装可用的 SMD 导入插件，并在场景中准备好名为 `arm` / `body` 的骨架（脚本顶部 `CONFIG` 可改）

### 4. concat_videos.py — ffmpeg 加字并拼接视频

读取渲染好的 MKV，用 ffmpeg 在左上角叠加视频名/arm/body 文件名，最后把所有片段拼接成一个视频。

```bash
python concat_videos.py
```

- 输入：`matched_pairs_preview.json` + `rendered_videos/*.mkv`
- 输出：`processed_clips/proc_*.mp4`（加字片段）、`concatenated_output.mp4`（拼接结果）
- 前置条件：需要 ffmpeg（脚本内配置路径 `D:\ffmpeg\bin\ffmpeg.exe`），并保证 `D:\ffmpeg\bin\ffmpeg.exe` 存在于系统
- 注意：脚本内配置的字体文件为 `C:/Windows/Fonts/msyh.ttc`（微软雅黑），请确认系统中有该字体

> 注意：4 个脚本顶部都有硬编码的绝对路径（`e:\DS2EdgeAnimDealer`、`D:\ffmpeg\...` 等），换机器/换目录时需先修改这些配置。

## Credits

- [Odradek](https://github.com/ShadelessFox/odradek/) — [ShadelessFox](https://github.com/ShadelessFox)，Decima 游戏资源导出工具
- <span title="Discord@id_daemon">id-daemon</span> — `utiles/Edgetosmd_i.exe`（edgeanim 转 SMD 工具）
