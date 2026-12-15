"""Turn the meme image into ASCII art sized to the terminal, with the caption laid on top."""

from __future__ import annotations

from dataclasses import dataclass

import pyfiglet
from PIL import Image

# Dark to light. The terminal background is usually dark, so dense chars = bright pixels.
RAMP = " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
CELL_ASPECT = 0.5  # a terminal cell is about twice as tall as it is wide
SHADES = " ░▒▓█"  # block style without color
STYLES = ("ascii", "block", "half")
RAINBOW = [(255, 60, 60), (255, 150, 0), (255, 230, 0), (70, 220, 70), (60, 180, 255), (150, 90, 255)]


@dataclass
class Cell:
    ch: str
    rgb: tuple[int, int, int]
    text: bool = False  # caption cells get drawn bold on black
    bg: tuple[int, int, int] | None = None  # half style: the lower pixel


def grid_size(img_w: int, img_h: int, cols: int, rows: int) -> tuple[int, int]:
    """Largest cell grid that keeps the picture's shape and fits cols x rows."""
    w = cols
    h = round(img_h / img_w * w * CELL_ASPECT)
    if h > rows:
        h = rows
        w = round(rows / CELL_ASPECT * img_w / img_h)
    return max(w, 1), max(h, 1)


def shade(ramp: str, rgb: tuple[int, int, int]) -> str:
    r, g, b = rgb
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    return ramp[min(len(ramp) - 1, int(lum * len(ramp)))]


def rasterize(img: Image.Image, cols: int, rows: int, style: str, color: bool) -> list[list[Cell]]:
    """One cell per character. ascii: a character by brightness. block: a solid block in the
    pixel's color (or shading without color). half: two pixels per cell, top as ▀, bottom as background."""
    if style == "half" and not color:
        style = "block"  # half blocks mean nothing without color
    w, h = grid_size(img.width, img.height, cols, rows)
    px_h = h * 2 if style == "half" else h
    px = img.convert("RGB").resize((w, px_h), Image.LANCZOS).load()
    grid = []
    for y in range(h):
        row = []
        for x in range(w):
            if style == "half":
                row.append(Cell("▀", px[x, 2 * y], bg=px[x, 2 * y + 1]))
            elif style == "block":
                rgb = px[x, y]
                row.append(Cell("█" if color else shade(SHADES, rgb), rgb))
            else:
                rgb = px[x, y]
                row.append(Cell(shade(RAMP, rgb), rgb))
        grid.append(row)
    return grid


def figlet_lines(text: str, font: str, width: int, max_rows: int) -> list[str] | None:
    """Figlet text if it fits the box, else None."""
    try:
        out = pyfiglet.figlet_format(text, font=font, width=width)
    except pyfiglet.FontNotFound:
        return None
    lines = [line.rstrip() for line in out.rstrip("\n").splitlines()]
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines or max(len(line) for line in lines) > width or len(lines) > max_rows:
        return None
    return lines


def wrap_plain(text: str, width: int) -> list[str]:
    words, lines, line = text.split(), [], ""
    for word in words:
        if len(line) + len(word) + 1 > width and line:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line]


def caption_lines(text: str, font: str | None, width: int, max_rows: int) -> tuple[list[str], bool]:
    """(lines, is_figlet). Tries the font, then smaller figlet fonts, then plain text."""
    for f in [font, "small", "mini"] if font else []:
        lines = figlet_lines(text, f, width, max_rows)
        if lines:
            return lines, True
    plain = [f" {line} " for line in wrap_plain(text, width - 2)]
    return plain, False


def stamp(grid, lines: list[str], top: int, fill, rainbow: bool, figlet: bool) -> None:
    """Write lines onto the grid, centered, on a solid backing so they read over the picture."""
    w = len(grid[0])
    block_w = max(len(line) for line in lines)
    left = max(0, (w - block_w) // 2)
    for i, line in enumerate(lines):
        y = top + i
        if not 0 <= y < len(grid):
            continue
        pad = (block_w - len(line)) // 2 if not figlet else 0
        line = line.ljust(block_w - pad) if figlet else line
        for j, ch in enumerate(line):
            x = left + pad + j
            if not 0 <= x < w:
                continue
            color = RAINBOW[(x + y) % len(RAINBOW)] if rainbow else fill
            grid[y][x] = Cell(ch, color, text=True)


def to_ansi(grid, color: bool, indent: int = 0) -> str:
    out = []
    for row in grid:
        parts = [" " * indent]
        for c in row:
            if not color:
                parts.append(c.ch)
            elif c.text:
                r, g, b = c.rgb
                parts.append(f"\033[1;38;2;{r};{g};{b};48;2;0;0;0m{c.ch}\033[0m")
            elif c.bg:
                r, g, b = c.rgb
                br, bgg, bb = c.bg
                parts.append(f"\033[38;2;{r};{g};{b};48;2;{br};{bgg};{bb}m{c.ch}")
            else:
                r, g, b = c.rgb
                parts.append(f"\033[38;2;{r};{g};{b}m{c.ch}")
        if color:
            parts.append("\033[0m")
        out.append("".join(parts).rstrip() if not color else "".join(parts))
    return "\n".join(out)


def render(
    img: Image.Image,
    top: str,
    bottom: str,
    small: str,
    *,
    cols: int,
    rows: int,
    font: str,
    header_font: str | None,
    fill,
    rainbow: bool,
    color: bool,
    style: str = "ascii",
) -> str:
    grid = rasterize(img, cols, rows, style, color)
    h, w = len(grid), len(grid[0])

    head, head_fig = caption_lines(top, header_font, w, max(1, h // 4))
    stamp(grid, head, 0, fill, rainbow, head_fig)

    small_lines = [f" {line} " for line in wrap_plain(small, w - 2)] if small else []
    body, body_fig = caption_lines(bottom, font, w, max(1, h // 3 - len(small_lines)))
    stamp(grid, body, h - len(small_lines) - len(body), fill, rainbow, body_fig)
    if small_lines:
        stamp(grid, small_lines, h - len(small_lines), fill, rainbow, False)

    return to_ansi(grid, color, indent=max(0, (cols - w) // 2))
