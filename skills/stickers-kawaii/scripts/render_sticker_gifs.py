#!/usr/bin/env python3
"""Render captioned Chinese sticker GIFs from a validated sticker atlas."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageSequence

CELL_WIDTH = 192
CELL_HEIGHT = 208
DEFAULT_FONT = os.environ.get("STICKERS_KAWAII_FONT", "")
DEFAULT_FONT_INDEX = int(os.environ.get("STICKERS_KAWAII_FONT_INDEX", "0"))
DEFAULT_FAUX_BOLD_OFFSETS = [(0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1), (-1, 1)]
STATES = {
    "早安": (0, [160, 160, 160, 160, 160, 280]),
    "晚安": (1, [180, 180, 180, 180, 180, 360]),
    "哈哈": (2, [110, 110, 110, 110, 110, 220]),
    "谢谢": (3, [150, 150, 150, 150, 150, 300]),
    "委屈": (4, [170, 170, 170, 170, 170, 340]),
    "疑惑": (5, [160, 160, 160, 160, 160, 320]),
    "开心": (6, [120, 120, 120, 120, 120, 240]),
    "累了": (7, [180, 180, 180, 180, 180, 360]),
    "生气": (8, [140, 140, 140, 140, 140, 280]),
}
REQUIRED_CAPTION_CHARS = frozenset("".join(STATES))


def parse_states(raw: str) -> list[str]:
    if raw.strip().lower() == "all":
        return list(STATES)
    states = [part.strip() for part in raw.split(",") if part.strip()]
    unknown = [state for state in states if state not in STATES]
    if unknown:
        raise SystemExit(f"unknown state(s): {', '.join(unknown)}")
    return states


def missing_font_chars(path: Path, font_index: int, chars: frozenset[str]) -> list[str] | None:
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return None

    try:
        font = TTFont(str(path), fontNumber=font_index, lazy=True)
    except Exception:
        return None

    try:
        cmap: set[int] = set()
        for table in font["cmap"].tables:
            cmap.update(table.cmap.keys())
        return sorted(char for char in chars if ord(char) not in cmap)
    finally:
        font.close()


def find_font(explicit: str, size: int, font_index: int) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, str, int]:
    candidates = [
        (explicit, font_index),
        (DEFAULT_FONT, DEFAULT_FONT_INDEX),
        ("/System/Library/Fonts/PingFang.ttc", 0),
        ("/System/Library/Fonts/STHeiti Medium.ttc", 1),
        ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 0),
        ("/Library/Fonts/Arial Unicode.ttf", 0),
        ("/Library/Fonts/NotoSansCJK-Regular.ttc", 0),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
        ("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc", 0),
    ]
    for candidate, index in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if path.is_file():
            missing = missing_font_chars(path, index, REQUIRED_CAPTION_CHARS)
            if missing:
                print(f"skip font missing caption glyphs ({''.join(missing)}): {path} index={index}")
                continue
            try:
                return ImageFont.truetype(str(path), size=size, index=index), str(path), index
            except OSError:
                continue
    raise SystemExit("no usable font found for all sticker captions")


def checker(size: tuple[int, int], square: int = 16) -> Image.Image:
    image = Image.new("RGBA", size, "#ffffff")
    draw = ImageDraw.Draw(image)
    for y in range(0, size[1], square):
        for x in range(0, size[0], square):
            if (x // square + y // square) % 2:
                draw.rectangle((x, y, x + square - 1, y + square - 1), fill="#e8e8e8")
    return image


def make_canvas(size: tuple[int, int], background: str, solid_color: str) -> Image.Image:
    if background == "transparent":
        return Image.new("RGBA", size, (0, 0, 0, 0))
    if background == "checker":
        return checker(size)
    return Image.new("RGBA", size, solid_color)


def parse_rgb(value: str) -> tuple[int, int, int]:
    value = value.strip()
    if len(value) != 7 or not value.startswith("#"):
        raise SystemExit(f"invalid RGB color: {value}; expected #RRGGBB")
    try:
        return tuple(int(value[index : index + 2], 16) for index in (1, 3, 5))
    except ValueError as error:
        raise SystemExit(f"invalid RGB color: {value}; expected #RRGGBB") from error


def prepare_for_gif(
    image: Image.Image,
    *,
    background: str,
    matte_color: str,
    alpha_threshold: int,
) -> Image.Image:
    """Reduce RGBA edge artifacts before GIF's one-bit transparency conversion."""
    rgba = image.convert("RGBA")
    if background != "transparent":
        return rgba

    matte = parse_rgb(matte_color)
    alpha_threshold = max(0, min(255, alpha_threshold))
    pixels = rgba.load()
    for y in range(rgba.height):
        for x in range(rgba.width):
            red, green, blue, alpha = pixels[x, y]
            if alpha <= alpha_threshold:
                pixels[x, y] = (0, 0, 0, 0)
            elif alpha < 255:
                inv_alpha = 255 - alpha
                pixels[x, y] = (
                    (red * alpha + matte[0] * inv_alpha) // 255,
                    (green * alpha + matte[1] * inv_alpha) // 255,
                    (blue * alpha + matte[2] * inv_alpha) // 255,
                    255,
                )
    return rgba


def paste_center(canvas: Image.Image, frame: Image.Image, top: int) -> None:
    left = (canvas.width - frame.width) // 2
    canvas.alpha_composite(frame, (left, top))


def draw_caption(
    canvas: Image.Image,
    label: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    *,
    top: int,
    fill: str,
    stroke_fill: str,
    stroke_width: int,
    faux_bold: bool,
) -> None:
    draw = ImageDraw.Draw(canvas)
    bbox = draw.textbbox((0, 0), label, font=font, stroke_width=stroke_width)
    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]
    x = (canvas.width - width) // 2 - bbox[0]
    y = top + (canvas.height - top - height) // 2 - bbox[1]
    offsets = DEFAULT_FAUX_BOLD_OFFSETS if faux_bold else [(0, 0)]
    for dx, dy in offsets:
        draw.text(
            (x + dx, y + dy),
            label,
            font=font,
            fill=fill,
            stroke_width=stroke_width,
            stroke_fill=stroke_fill,
        )


def render_state(
    atlas: Image.Image,
    state: str,
    row: int,
    durations: list[int],
    output_dir: Path,
    *,
    scale: int,
    cycles: int,
    background: str,
    solid_color: str,
    caption: bool,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    text_fill: str,
    stroke_fill: str,
    stroke_width: int,
    caption_height: int,
    faux_bold: bool,
    gif_matte_color: str,
    alpha_threshold: int,
) -> Path:
    sprite_size = (CELL_WIDTH * scale, CELL_HEIGHT * scale)
    canvas_size = (
        sprite_size[0],
        sprite_size[1] + (caption_height if caption else 0),
    )
    frames: list[Image.Image] = []
    for _ in range(cycles):
        for column in range(len(durations)):
            crop = atlas.crop(
                (
                    column * CELL_WIDTH,
                    row * CELL_HEIGHT,
                    (column + 1) * CELL_WIDTH,
                    (row + 1) * CELL_HEIGHT,
                )
            ).convert("RGBA")
            if scale != 1:
                crop = crop.resize(sprite_size, Image.Resampling.NEAREST)
            canvas = make_canvas(canvas_size, background, solid_color)
            paste_center(canvas, crop, 0)
            if caption:
                draw_caption(
                    canvas,
                    state,
                    font,
                    top=sprite_size[1],
                    fill=text_fill,
                    stroke_fill=stroke_fill,
                    stroke_width=stroke_width,
                    faux_bold=faux_bold,
                )
            frames.append(
                prepare_for_gif(
                    canvas,
                    background=background,
                    matte_color=gif_matte_color,
                    alpha_threshold=alpha_threshold,
                )
            )

    output = output_dir / f"{state}.gif"
    first, rest = frames[0], frames[1:]
    first.save(
        output,
        save_all=True,
        append_images=rest,
        duration=durations * cycles,
        loop=0,
        disposal=2,
        optimize=False,
    )
    return output


def render_preview(sticker_paths: list[Path], states: list[str], output: Path) -> Path:
    thumb_w, thumb_h = 260, 310
    pad = 28
    columns = 3
    rows = (len(sticker_paths) + columns - 1) // columns
    canvas = Image.new(
        "RGBA",
        (pad * (columns + 1) + thumb_w * columns, pad * (rows + 1) + thumb_h * rows),
        "#fff8ef",
    )
    draw = ImageDraw.Draw(canvas)

    for index, (state, sticker_path) in enumerate(zip(states, sticker_paths)):
        x = pad + (index % columns) * (thumb_w + pad)
        y = pad + (index // columns) * (thumb_h + pad)
        draw.rounded_rectangle((x, y, x + thumb_w, y + thumb_h), radius=20, fill="#ffffff", outline="#efd8be", width=2)
        with Image.open(sticker_path) as gif:
            frame = next(ImageSequence.Iterator(gif)).convert("RGBA")
        frame.thumbnail((thumb_w - 24, thumb_h - 24), Image.Resampling.LANCZOS)
        canvas.alpha_composite(frame, (x + (thumb_w - frame.width) // 2, y + (thumb_h - frame.height) // 2))

    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output, quality=95)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atlas")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--states", default="all", help="Comma-separated state list, or 'all'.")
    parser.add_argument("--scale", type=int, default=2)
    parser.add_argument("--cycles", type=int, default=1)
    parser.add_argument("--background", choices=["transparent", "checker", "solid"], default="transparent")
    parser.add_argument("--solid-color", default="#ffffff")
    parser.add_argument("--no-caption", action="store_true")
    parser.add_argument("--font", default=DEFAULT_FONT)
    parser.add_argument("--font-index", type=int, default=DEFAULT_FONT_INDEX)
    parser.add_argument("--font-size", type=int, default=56)
    parser.add_argument("--caption-height", type=int, default=80)
    parser.add_argument("--text-fill", default="#6a3b22")
    parser.add_argument("--stroke-fill", default="#fff0d6")
    parser.add_argument("--stroke-width", type=int, default=7)
    parser.add_argument("--no-faux-bold", action="store_true")
    parser.add_argument(
        "--gif-matte-color",
        default="#ffffff",
        help="Matte color for semi-transparent edge pixels before GIF quantization.",
    )
    parser.add_argument(
        "--alpha-threshold",
        type=int,
        default=24,
        help="Pixels at or below this alpha become fully transparent before GIF export.",
    )
    parser.add_argument("--preview-output", help="Preview PNG path. Defaults to ../stickers-preview.png beside the output directory.")
    parser.add_argument("--no-preview", action="store_true")
    args = parser.parse_args()

    if args.scale < 1:
        raise SystemExit("--scale must be at least 1")
    if args.cycles < 1:
        raise SystemExit("--cycles must be at least 1")

    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    selected_states = parse_states(args.states)
    font, font_path, font_index = find_font(args.font, args.font_size, args.font_index)
    font_name = getattr(font, "getname", lambda: ("unknown", "unknown"))()
    print(f"using font: {font_name[0]} {font_name[1]} ({font_path}, index={font_index})")

    with Image.open(Path(args.atlas).expanduser().resolve()) as opened:
        atlas = opened.convert("RGBA")

    rendered_paths: list[Path] = []
    for state in selected_states:
        row, durations = STATES[state]
        rendered_path = render_state(
            atlas,
            state,
            row,
            durations,
            output_dir,
            scale=args.scale,
            cycles=args.cycles,
            background=args.background,
            solid_color=args.solid_color,
            caption=not args.no_caption,
            font=font,
            text_fill=args.text_fill,
            stroke_fill=args.stroke_fill,
            stroke_width=args.stroke_width,
            caption_height=args.caption_height,
            faux_bold=not args.no_faux_bold,
            gif_matte_color=args.gif_matte_color,
            alpha_threshold=args.alpha_threshold,
        )
        print(rendered_path)
        rendered_paths.append(rendered_path)

    if not args.no_preview:
        preview_output = Path(args.preview_output).expanduser().resolve() if args.preview_output else output_dir.parent / "stickers-preview.png"
        print(render_preview(rendered_paths, selected_states, preview_output))


if __name__ == "__main__":
    main()
