"""Draw the caption onto the real meme template and save it as PNG (or GIF when twitching)."""

from __future__ import annotations

import io
import os
import random
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

# imgflip's copy of the template. Not bundled: it is fetched once and cached.
TEMPLATE_URL = "https://i.imgflip.com/21uy0f.jpg"

_MAC = ["/System/Library/Fonts/Supplemental", "/System/Library/Fonts", "/Library/Fonts"]
_LINUX = ["/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".local/share/fonts")]
_WIN = [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")]

# preset -> candidate font file names, first one found wins.
IMAGE_FONTS: dict[str, list[str]] = {
    "impact": ["Impact.ttf", "impact.ttf", "Anton-Regular.ttf", "DejaVuSans-Bold.ttf"],
    "thicc": ["Arial Black.ttf", "ariblk.ttf", "DejaVuSans-Bold.ttf"],
    "comic": ["Comic Sans MS Bold.ttf", "comicbd.ttf", "Comic Sans MS.ttf", "comic.ttf"],
    "papyrus": ["Papyrus.ttc", "PAPYRUS.TTF"],
    "marker": ["MarkerFelt.ttc", "PermanentMarker-Regular.ttf"],
    "chalk": ["Chalkduster.ttf"],
    "typewriter": ["AmericanTypewriter.ttc", "Courier New Bold.ttf", "courbd.ttf"],
    "fancy": ["Trattatello.ttf", "Luminari.ttf"],
    "spooky": ["Herculanum.ttf"],
    "handwritten": ["Bradley Hand Bold.ttf"],
}
DEFAULT_IMAGE_FONT = "impact"

COLORS = {
    "white": (255, 255, 255),
    "yellow": (255, 221, 0),
    "red": (235, 40, 40),
    "green": (60, 220, 90),
    "cyan": (60, 220, 230),
    "magenta": (230, 60, 200),
}
RAINBOW = [(255, 60, 60), (255, 150, 0), (255, 230, 0), (70, 220, 70), (60, 180, 255), (150, 90, 255)]


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    d = Path(base) / "ygamot"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_template(source: str | None) -> Image.Image:
    if source and not re.match(r"https?://", source):
        return Image.open(source).convert("RGB")
    url = source or TEMPLATE_URL
    cached = cache_dir() / ("template.jpg" if source is None else re.sub(r"\W", "_", url)[-80:])
    if not cached.exists():
        print("fetching the template (first run only)...", file=sys.stderr)
        req = urllib.request.Request(url, headers={"User-Agent": "ygamot"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                data = r.read()
        except OSError as e:
            sys.exit(f"ygamot: couldn't download the template ({e}). Use --template PATH, or --ascii.")
        cached.write_bytes(data)
    return Image.open(cached).convert("RGB")


def find_font_file(name: str) -> str | None:
    if os.path.isfile(name):
        return name
    candidates = IMAGE_FONTS.get(name.lower(), [name])
    for cand in candidates:
        for root in _MAC + _LINUX + _WIN:
            if not os.path.isdir(root):
                continue
            direct = os.path.join(root, cand)
            if os.path.isfile(direct):
                return direct
            for dirpath, _, files in os.walk(root):
                if cand in files:
                    return os.path.join(dirpath, cand)
    return None


def get_font(path: str | None, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if path:
        return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            trial = f"{line} {word}".strip()
            if draw.textlength(trial, font=font) <= max_w or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def balanced_wrap(draw, text: str, font, max_w: int) -> list[str]:
    """Wrap, then narrow the box as long as the line count stays the same, so lines come out even."""
    lines = wrap(draw, text, font, max_w)
    if len(lines) < 2:
        return lines
    lo, hi = 1, max_w
    while lo < hi:
        mid = (lo + hi) // 2
        if len(wrap(draw, text, font, mid)) == len(lines):
            hi = mid
        else:
            lo = mid + 1
    return wrap(draw, text, font, lo)


def fit(draw, text: str, font_path: str | None, max_w: int, max_h: int, start: int):
    """Largest font size where the wrapped text fits the box."""
    size = start
    while size > 10:
        font = get_font(font_path, size)
        lines = balanced_wrap(draw, text, font, max_w)
        line_h = size * 1.1
        widest = max(draw.textlength(line, font=font) for line in lines)
        if widest <= max_w and line_h * len(lines) <= max_h:
            return font, lines, line_h
        size -= 2
    font = get_font(font_path, size)
    return font, balanced_wrap(draw, text, font, max_w), size * 1.1


def draw_block(draw, lines, font, line_h, y, img_w, fill, rainbow, rng: random.Random, shake: int, rotate_colors: int = 0):
    stroke = max(2, int(font.size / 14)) if hasattr(font, "size") else 2
    for i, line in enumerate(lines):
        w = draw.textlength(line, font=font)
        x = (img_w - w) / 2
        dx = rng.randint(-shake, shake) if shake else 0
        dy = rng.randint(-shake, shake) if shake else 0
        if rainbow:
            cx = x + dx
            for j, ch in enumerate(line):
                color = RAINBOW[(j + i + rotate_colors) % len(RAINBOW)]
                draw.text((cx, y + dy), ch, font=font, fill=color, stroke_width=stroke, stroke_fill="black")
                cx += draw.textlength(ch, font=font)
        else:
            draw.text((x + dx, y + dy), line, font=font, fill=fill, stroke_width=stroke, stroke_fill="black")
        y += line_h


def deep_fry(img: Image.Image, rng: random.Random) -> Image.Image:
    img = ImageEnhance.Color(img).enhance(3.0)
    img = ImageEnhance.Contrast(img).enhance(1.8)
    img = ImageEnhance.Sharpness(img).enhance(12)
    r, g, b = img.split()
    img = Image.merge("RGB", (r.point(lambda v: min(255, v * 1.25)), g, b.point(lambda v: v * 0.75)))
    for _ in range(3):
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=rng.randint(6, 12))
        img = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    return img


def render(
    top: str,
    bottom: str,
    small: str,
    *,
    template: Image.Image,
    font_name: str,
    fill: tuple[int, int, int],
    rainbow: bool,
    fry: bool,
    shake: int,
    frame: int,
    seed: int,
) -> Image.Image:
    rng = random.Random(seed + frame)
    img = template.copy()
    if shake:
        # Shake the whole picture a bit, not just the words.
        ox, oy = rng.randint(-shake, shake), rng.randint(-shake, shake)
        img = img.transform(img.size, Image.AFFINE, (1, 0, ox, 0, 1, oy), fillcolor=(0, 0, 0))
    W, H = img.size
    draw = ImageDraw.Draw(img)
    font_path = find_font_file(font_name)
    pad = int(W * 0.03)
    max_w = W - 2 * pad

    if not (top or bottom or small):
        return deep_fry(img, rng) if fry else img

    font, lines, lh = fit(draw, top, font_path, max_w, int(H * 0.26), int(H * 0.12))
    draw_block(draw, lines, font, lh, pad * 0.6, W, fill, rainbow, rng, shake, frame)

    small_h = 0
    if small:
        sfont, slines, slh = fit(draw, small, font_path, max_w, int(H * 0.14), int(H * 0.055))
        small_h = slh * len(slines)
    font, lines, lh = fit(draw, bottom, font_path, max_w, int(H * 0.28), int(H * 0.13))
    y = H - pad * 0.6 - small_h - lh * len(lines)
    draw_block(draw, lines, font, lh, y, W, fill, rainbow, rng, shake, frame + 2)
    if small:
        draw_block(draw, slines, sfont, slh, H - pad * 0.6 - small_h, W, fill, rainbow, rng, shake, frame + 4)

    return deep_fry(img, rng) if fry else img


def default_out(message: str, ext: str) -> Path:
    slug = re.sub(r"[^a-z0-9]+", "-", message.lower()).strip("-")[:40] or "meme"
    d = Path(tempfile.gettempdir()) / "ygamot"
    d.mkdir(exist_ok=True)
    return d / f"ygamot-{slug}.{ext}"


def save(frames: list[Image.Image], out: Path, frame_ms: int = 70) -> None:
    if len(frames) == 1:
        frames[0].save(out)
    else:
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=frame_ms, loop=0)


def open_file(path: Path) -> None:
    if sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    elif os.name == "nt":
        os.startfile(str(path))  # type: ignore[attr-defined]
    else:
        subprocess.run(["xdg-open", str(path)], check=False, stderr=subprocess.DEVNULL)


def copy_image(path: Path) -> bool:
    if sys.platform == "darwin":
        kind = "GIFf" if path.suffix == ".gif" else "PNGf"
        # The path goes in as an argument, never into the script text.
        script = [
            "on run argv",
            f"set the clipboard to (read (POSIX file (item 1 of argv)) as «class {kind}»)",
            "end run",
        ]
        args = ["osascript"] + [x for line in script for x in ("-e", line)] + [str(path.resolve())]
        return subprocess.run(args, check=False).returncode == 0
    for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard", "-t", "image/png"]):
        if subprocess.run(["which", cmd[0]], capture_output=True).returncode == 0:
            subprocess.run(cmd, input=path.read_bytes(), check=False)
            return True
    return False
