#!/usr/bin/env python3
"""Regenerate HOF DST ANSI logo sizes from the transparent master artwork.

Development-time helper only. Pillow is not required to run the installed CLI.
"""
from __future__ import annotations
import argparse
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "cli" / "assets" / "hof-dst-logo-master.png"
WIDTHS = (58, 70, 82, 94)
DEFAULT_BACKGROUND = (8, 11, 18)

def parse_color(value: str) -> tuple[int, int, int]:
    value = value.removeprefix("#")
    if len(value) != 6:
        raise argparse.ArgumentTypeError("use #RRGGBB")
    try:
        return tuple(int(value[i:i+2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use #RRGGBB") from exc

def mix(alpha: int, background: tuple[int, int, int]) -> tuple[int, int, int]:
    return tuple(round(background[i] + (255-background[i]) * alpha / 255) for i in range(3))

def fg(c: tuple[int, int, int]) -> str:
    return f"\x1b[38;2;{c[0]};{c[1]};{c[2]}m"

def bg(c: tuple[int, int, int]) -> str:
    return f"\x1b[48;2;{c[0]};{c[1]};{c[2]}m"

def render(master: Image.Image, width: int, background: tuple[int, int, int], destination: Path) -> None:
    height = round(width * master.height / master.width)
    if height % 2:
        height += 1
    raster = master.resize((width, height), Image.Resampling.LANCZOS).convert("RGBA")
    px = raster.load()
    rows: list[str] = []
    for y in range(0, height, 2):
        out: list[str] = []
        last_fg = last_bg = None
        for x in range(width):
            a_top, a_bottom = px[x, y][3], px[x, y+1][3]
            top, bottom = mix(a_top, background), mix(a_bottom, background)
            if a_top < 4 and a_bottom < 4:
                if last_fg is not None or last_bg is not None:
                    out.append("\x1b[0m")
                    last_fg = last_bg = None
                out.append(" ")
            elif top == bottom:
                if last_fg is not None or last_bg is not None:
                    out.append("\x1b[0m")
                    last_fg = last_bg = None
                out.extend((fg(top), "█", "\x1b[0m"))
            else:
                if top != last_fg:
                    out.append(fg(top)); last_fg = top
                if bottom != last_bg:
                    out.append(bg(bottom)); last_bg = bottom
                out.append("▀")
        out.append("\x1b[0m")
        rows.append("".join(out))
    destination.write_text("\n".join(rows) + "\n", encoding="utf-8")

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--widths", nargs="+", type=int, default=WIDTHS)
    parser.add_argument("--background", type=parse_color, default=DEFAULT_BACKGROUND)
    args = parser.parse_args()
    if not MASTER.is_file():
        parser.error(f"missing master artwork: {MASTER}")
    if any(w < 30 or w > 160 for w in args.widths):
        parser.error("widths must be 30..160 columns")
    master = Image.open(MASTER).convert("RGBA")
    for width in args.widths:
        target = MASTER.parent / f"hof-dst-logo-{width}.ans"
        render(master, width, args.background, target)
        print(f"Updated {target.relative_to(ROOT)} ({target.stat().st_size:,} bytes)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
