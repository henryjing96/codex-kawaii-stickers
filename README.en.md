# Codex Kawaii Stickers

[中文](README.md)

A Codex skill for creating a 9-GIF Chinese kawaii doodle sticker pack from reference images or text descriptions.

The bundled skill, `stickers-kawaii`, uses an approved-base workflow, default parallel row-strip generation, deterministic spritesheet assembly, Chinese caption rendering, and GIF edge cleanup.

## What It Makes

The default sticker states are:

`早安`, `晚安`, `哈哈`, `谢谢`, `委屈`, `疑惑`, `开心`, `累了`, `生气`

Each run produces:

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

## Requirements

- Codex with local skills support
- The built-in `$imagegen` skill/tool for visual generation
- Python 3.10+
- Python packages from `requirements.txt`
- A Chinese-capable font for sticker captions

Install Python dependencies:

```bash
python3 -m pip install -r requirements.txt
```

## Tested Baseline

This is a recommended/tested baseline, not the only supported environment. You can copy [baseline.example.yaml](baseline.example.yaml) for your own local record.

- OS: macOS
- Codex: local skills, `$imagegen`, and worker agents support
- Python: 3.10+
- Font: a Chinese handwritten or rounded font, preferably set through `STICKERS_KAWAII_FONT`
- Output: `final/spritesheet.webp` + `qa/stickers/*.gif` + `qa/stickers-preview.png`

## Install The Skill

Copy the skill folder into your Codex skills directory:

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
cp -R skills/stickers-kawaii "${CODEX_HOME:-$HOME/.codex}/skills/stickers-kawaii"
```

Then ask Codex to use:

```text
使用 $stickers-kawaii 基于这几张参考图制作表情包
```

## Font Setup

The GIF renderer needs a font that contains the Chinese captions. You can provide one explicitly:

```bash
export STICKERS_KAWAII_FONT="/absolute/path/to/your-font.ttc"
export STICKERS_KAWAII_FONT_INDEX=0
```

If these env vars are not set, the scripts try common macOS and Linux CJK font locations. For the cutest result, use a handwritten or rounded Chinese font.

## Workflow

1. Codex prepares a run folder and prompt manifest.
2. `$imagegen` creates one canonical base sticker image.
3. Codex shows the base and waits for explicit approval.
4. After approval, worker agents generate row strips in bounded parallel waves by default.
5. The parent agent records accepted original `$imagegen` outputs.
6. Local scripts extract frames, remove chroma backgrounds, compose `final/spritesheet.webp`, validate it, and render captioned GIFs.

The parent agent owns manifests, finalization, GIF rendering, and repairs. Worker agents only generate row-strip images and return the original `ig_*.png` path plus a QA note.

## Privacy

Do not commit private reference photos, generated runs, or `$CODEX_HOME/generated_images` outputs. The `.gitignore` excludes the usual output folders, but you should still review `git status` before publishing.

## License

MIT. See [LICENSE](LICENSE).
