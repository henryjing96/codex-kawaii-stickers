# Codex Kawaii Stickers

[English](README.en.md)

Codex skill：根据参考图片或文字描述，生成一套 9 个中文 kawaii 简笔画动态表情包 GIF。

内置 skill `stickers-kawaii` 使用“先生成 base、用户审批、再默认并行生成 row strip”的流程，并提供确定性的 spritesheet 合成、中文标题渲染和 GIF 边缘清理。

## 生成内容

默认表情状态：

`早安`, `晚安`, `哈哈`, `谢谢`, `委屈`, `疑惑`, `开心`, `累了`, `生气`

每次运行会生成：

```text
run/
  decoded/base.png
  final/base.png
  final/spritesheet.webp
  qa/contact-sheet.png
  qa/stickers-preview.png
  qa/stickers/*.gif
  qa/run-summary.json
```

## 环境要求

- 支持本地 skills 的 Codex
- 用于视觉生成的内置 `$imagegen` skill/tool
- Python 3.10+
- `requirements.txt` 中的 Python 依赖
- 用于表情标题的中文字体

安装 Python 依赖：

```bash
python3 -m pip install -r requirements.txt
```

## 测试基线

这是推荐/已测试基线，不是唯一支持环境。你可以复制 [baseline.example.yaml](baseline.example.yaml) 为自己的本地记录。

- 系统：macOS
- Codex：支持 local skills、`$imagegen` 和 worker agents
- Python：3.10+
- 字体：推荐中文手写风或圆体字体，通过 `STICKERS_KAWAII_FONT` 指定
- 输出：`final/spritesheet.webp` + `qa/stickers/*.gif` + `qa/stickers-preview.png`

## 安装 Skill

把 skill 目录复制到 Codex skills 目录：

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
cp -R skills/stickers-kawaii "${CODEX_HOME:-$HOME/.codex}/skills/stickers-kawaii"
```

然后让 Codex 使用：

```text
使用 $stickers-kawaii 基于这几张参考图制作表情包
```

## 字体设置

GIF 渲染脚本需要能显示中文标题的字体。你可以显式指定：

```bash
export STICKERS_KAWAII_FONT="/absolute/path/to/your-font.ttc"
export STICKERS_KAWAII_FONT_INDEX=0
```

如果没有设置这些环境变量，脚本会尝试常见的 macOS 和 Linux CJK 字体路径。想要更可爱的效果，建议使用手写风或圆体中文字体。

## 工作流程

1. Codex 准备 run 目录和 prompt manifest。
2. `$imagegen` 生成一张 canonical base sticker image。
3. Codex 展示 base，并等待用户明确通过。
4. 通过后，worker agents 默认以有限并发生成 row strips。
5. parent agent 记录通过验收的原始 `$imagegen` 输出。
6. 本地脚本抽帧、移除 chroma 背景、合成 `final/spritesheet.webp`、验证结果，并渲染带中文标题的 GIF。

parent agent 负责 manifest、finalization、GIF 渲染和 repairs。worker agents 只负责生成 row-strip 图片，并返回原始 `ig_*.png` 路径和一条 QA note。

## 隐私

不要提交私人参考图、生成的 run 目录或 `$CODEX_HOME/generated_images` 输出。`.gitignore` 已排除常见输出目录，但发布前仍建议检查 `git status`。

## 许可证

MIT。见 [LICENSE](LICENSE)。
