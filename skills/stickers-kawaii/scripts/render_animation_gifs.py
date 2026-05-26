#!/usr/bin/env python3
"""Render animated GIFs for pet states from a validated atlas."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

CELL_WIDTH = 192
CELL_HEIGHT = 208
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


def parse_states(raw: str) -> list[str]:
    if raw.strip().lower() == "all":
        return list(STATES)
    states = [part.strip() for part in raw.split(",") if part.strip()]
    unknown = [state for state in states if state not in STATES]
    if unknown:
        raise SystemExit(f"unknown state(s): {', '.join(unknown)}")
    return states


def checker(size: tuple[int, int], square: int = 16) -> Image.Image:
    image = Image.new("RGBA", size, "#ffffff")
    draw = ImageDraw.Draw(image)
    for y in range(0, size[1], square):
        for x in range(0, size[0], square):
            if (x // square + y // square) % 2:
                draw.rectangle((x, y, x + square - 1, y + square - 1), fill="#e8e8e8")
    return image


def flatten(frame: Image.Image, *, background: str, solid_color: str) -> Image.Image:
    if background == "transparent":
        return frame
    base = checker(frame.size) if background == "checker" else Image.new("RGBA", frame.size, solid_color)
    base.alpha_composite(frame)
    return base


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
) -> Path:
    frames: list[Image.Image] = []
    scaled_size = (CELL_WIDTH * scale, CELL_HEIGHT * scale)
    for _ in range(cycles):
        for column in range(len(durations)):
            frame = atlas.crop(
                (
                    column * CELL_WIDTH,
                    row * CELL_HEIGHT,
                    (column + 1) * CELL_WIDTH,
                    (row + 1) * CELL_HEIGHT,
                )
            ).convert("RGBA")
            if scale != 1:
                frame = frame.resize(scaled_size, Image.Resampling.NEAREST)
            frames.append(flatten(frame, background=background, solid_color=solid_color))

    output = output_dir / f"{state}.gif"
    repeated_durations = durations * cycles
    first, rest = frames[0], frames[1:]
    first.save(
        output,
        save_all=True,
        append_images=rest,
        duration=repeated_durations,
        loop=0,
        disposal=2,
        optimize=False,
    )
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atlas")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--states", default="all", help="Comma-separated state list, or 'all'.")
    parser.add_argument("--scale", type=int, default=2)
    parser.add_argument("--cycles", type=int, default=1)
    parser.add_argument(
        "--background",
        choices=["transparent", "checker", "solid"],
        default="transparent",
    )
    parser.add_argument("--solid-color", default="#ffffff")
    args = parser.parse_args()

    if args.scale < 1:
        raise SystemExit("--scale must be at least 1")
    if args.cycles < 1:
        raise SystemExit("--cycles must be at least 1")

    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    selected_states = parse_states(args.states)

    with Image.open(Path(args.atlas).expanduser().resolve()) as opened:
        atlas = opened.convert("RGBA")

    outputs = []
    for state in selected_states:
        row, durations = STATES[state]
        outputs.append(
            render_state(
                atlas,
                state,
                row,
                durations,
                output_dir,
                scale=args.scale,
                cycles=args.cycles,
                background=args.background,
                solid_color=args.solid_color,
            )
        )

    for output in outputs:
        print(output)


if __name__ == "__main__":
    main()
