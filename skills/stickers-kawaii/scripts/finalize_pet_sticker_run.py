#!/usr/bin/env python3
"""Finalize a sticker-pack run and render captioned GIF stickers."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_FONT = os.environ.get("STICKERS_KAWAII_FONT", "")
DEFAULT_FONT_INDEX = int(os.environ.get("STICKERS_KAWAII_FONT_INDEX", "0"))


def run(command: list[str]) -> None:
    print("+ " + " ".join(command))
    subprocess.run(command, check=True, text=True)


def load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: dict[str, object]) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--states", default="all", help="Comma-separated state list, or 'all'.")
    parser.add_argument("--background", choices=["transparent", "checker", "solid"], default="transparent")
    parser.add_argument("--solid-color", default="#ffffff")
    parser.add_argument("--scale", type=int, default=2)
    parser.add_argument("--cycles", type=int, default=1)
    parser.add_argument("--font", default=DEFAULT_FONT)
    parser.add_argument("--font-index", type=int, default=DEFAULT_FONT_INDEX)
    parser.add_argument("--font-size", type=int, default=56)
    parser.add_argument("--caption-height", type=int, default=80)
    parser.add_argument("--text-fill", default="#6a3b22")
    parser.add_argument("--stroke-fill", default="#fff0d6")
    parser.add_argument("--stroke-width", type=int, default=7)
    parser.add_argument("--no-faux-bold", action="store_true")
    parser.add_argument("--gif-matte-color", default="#ffffff")
    parser.add_argument("--alpha-threshold", type=int, default=24)
    parser.add_argument("--no-caption", action="store_true")
    parser.add_argument("--no-preview", action="store_true")
    parser.add_argument("--allow-slot-extraction", action="store_true")
    parser.add_argument("--allow-synthetic-test-sources", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    scripts_dir = Path(__file__).resolve().parent
    run_dir = Path(args.run_dir).expanduser().resolve()
    final_dir = run_dir / "final"
    qa_dir = run_dir / "qa"
    sticker_dir = qa_dir / "stickers"
    preview_path = qa_dir / "stickers-preview.png"
    final_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    finalize_command = [
        sys.executable,
        str(scripts_dir / "finalize_pet_run.py"),
        "--run-dir",
        str(run_dir),
        "--skip-videos",
        "--skip-package",
    ]
    if args.allow_slot_extraction:
        finalize_command.append("--allow-slot-extraction")
    if args.allow_synthetic_test_sources:
        finalize_command.append("--allow-synthetic-test-sources")
    run(finalize_command)

    base_source = run_dir / "decoded" / "base.png"
    if not base_source.is_file():
        raise SystemExit(f"base image is missing: {base_source}")
    base_target = final_dir / "base.png"
    shutil.copy2(base_source, base_target)

    sticker_command = [
        sys.executable,
        str(scripts_dir / "render_sticker_gifs.py"),
        str(final_dir / "spritesheet.webp"),
        "--output-dir",
        str(sticker_dir),
        "--states",
        args.states,
        "--background",
        args.background,
        "--solid-color",
        args.solid_color,
        "--scale",
        str(args.scale),
        "--cycles",
        str(args.cycles),
        "--font-size",
        str(args.font_size),
        "--font-index",
        str(args.font_index),
        "--caption-height",
        str(args.caption_height),
        "--text-fill",
        args.text_fill,
        "--stroke-fill",
        args.stroke_fill,
        "--stroke-width",
        str(args.stroke_width),
        "--gif-matte-color",
        args.gif_matte_color,
        "--alpha-threshold",
        str(args.alpha_threshold),
        "--preview-output",
        str(preview_path),
    ]
    if args.font:
        sticker_command.extend(["--font", args.font])
    if args.no_faux_bold:
        sticker_command.append("--no-faux-bold")
    if args.no_caption:
        sticker_command.append("--no-caption")
    if args.no_preview:
        sticker_command.append("--no-preview")
    run(sticker_command)

    summary_path = qa_dir / "run-summary.json"
    summary = load_json(summary_path) if summary_path.is_file() else {"ok": True, "run_dir": str(run_dir)}
    summary.update(
        {
            "base": str(base_target),
            "stickers": str(sticker_dir),
            "stickers_preview": None if args.no_preview else str(preview_path),
            "sticker_states": args.states,
            "sticker_background": args.background,
            "captioned": not args.no_caption,
            "caption_style": {
                "font": args.font,
                "font_index": args.font_index,
                "font_size": args.font_size,
                "caption_height": args.caption_height,
                "text_fill": args.text_fill,
                "stroke_fill": args.stroke_fill,
                "stroke_width": args.stroke_width,
                "faux_bold": not args.no_faux_bold,
                "preset": "C2 cute Chinese handwritten bold",
            },
            "gif_edge_cleanup": {
                "source": "final/spritesheet.webp",
                "matte_color": args.gif_matte_color,
                "alpha_threshold": args.alpha_threshold,
                "note": "GIF supports one-bit transparency; semi-transparent edges are pre-matted before quantization.",
            },
            "package": None,
        }
    )
    write_json(summary_path, summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
