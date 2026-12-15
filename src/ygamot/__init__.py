"""ygamot: y'all got any more of them?

Captions the real meme with whatever you crave, saves it and opens it.
With --ascii, draws the same picture as ASCII art in the terminal instead.
"""

from __future__ import annotations

import argparse
import itertools
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pyfiglet

from ygamot import ascii_art, image

__version__ = "0.2.0"

# Friendly names for figlet fonts, used with --ascii. Any figlet font name also works.
FIGLET_FONTS: dict[str, str] = {
    "classic": "standard",
    "loud": "big",
    "slanted": "slant",
    "tiny": "small",
    "crusty": "doom",
    "shady": "ansi_shadow",
    "bubbly": "bubble",
    "chunky": "colossal",
    "fancy": "script",
    "bloody": "bloody",
    "galaxy": "starwars",
    "3d": "larry3d",
    "graffiti": "graffiti",
    "digital": "digital",
    "boxy": "rectangles",
}
DEFAULT_FIGLET_FONT = "loud"

WORDS = ("them", "those", "that")

# Things people crave. Used by --random.
CRAVINGS = [
    "free samples",
    "green CI runs",
    "3-day weekends",
    "office cookies",
    "merge approvals",
    "dopamine",
    "unread notifications",
    "clean git histories",
    "sleep",
    "Friday afternoons",
    "deploys that just work",
    "semicolons",
    "RAM",
    "GPU hours",
    "snacks",
]

STAGE_DIRECTIONS = [
    "*scratches neck*",
    "*looks over shoulder*",
    "*leans in way too close*",
    "*sniffs*",
    "*taps on the window*",
    "*does a little shuffle*",
    "*whispers* i got a dollar",
]

TAILS = {
    1: "",
    2: "...?",
    3: "... please?",
    4: "... PLEASE. i'll pay you back.",
    5: "... I'LL DO ANYTHING. I'LL WASH YOUR CAR. WITH MY TONGUE.",
}


def stretch(word: str, level: int) -> str:
    """MORE -> MOOOORE, harder with more need."""
    return word if level <= 1 else word.replace("O", "O" * (level + 1), 1)


def captions(args: argparse.Namespace) -> tuple[str, str, str]:
    """(top, bottom, small) caption texts."""
    message = args.message if args.keep_case else args.message.upper()
    top = f"Y'ALL GOT ANY {stretch('MORE', args.need)} OF {args.word.upper()}"
    bottom = message + ("?" if args.need == 1 else "")
    small_parts = [TAILS[args.need].lstrip(". ")] if args.need > 1 else []
    if args.scratch:
        small_parts.append(random.Random(args.seed).choice(STAGE_DIRECTIONS))
    small = "  ".join(small_parts)
    return top, bottom, small if args.keep_case else small.upper()


def list_fonts(show_all: bool) -> None:
    if show_all:
        print("\n".join(sorted(pyfiglet.FigletFont.getFonts())))
        return
    print("Image fonts (or pass a path to any .ttf/.otf):\n")
    for name in image.IMAGE_FONTS:
        found = image.find_font_file(name)
        mark = " (default)" if name == image.DEFAULT_IMAGE_FONT else ""
        status = os.path.basename(found) if found else "not installed, falls back to a basic font"
        print(f"  {name:<12} {status}{mark}")
    print("\n--ascii fonts (or any figlet font, see --all-fonts):\n")
    for name, real in FIGLET_FONTS.items():
        mark = " (default)" if name == DEFAULT_FIGLET_FONT else ""
        print(f"  {name:<12} {real}{mark}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ygamot",
        description="Y'all got any more of them... <whatever you crave>?\n"
        "Captions the real meme, saves a PNG and opens it.",
        epilog="examples:\n"
        "  ygamot 'green builds'\n"
        "  ygamot cookies --need 5 --deep-fry\n"
        "  ygamot 'pull requests' -f comic --rainbow\n"
        "  ygamot snacks --twitch            # animated GIF\n"
        "  ygamot 'merge approvals' --ascii  # ASCII art in the terminal",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("message", nargs="?", help="the thing you need more of")
    p.add_argument("-f", "--font", help="font preset or font file (see --list-fonts; default: impact, or loud with --ascii)")
    p.add_argument("-w", "--word", choices=WORDS, default="them", help="them, those or that (default: them)")
    p.add_argument("-n", "--need", type=int, choices=range(1, 6), default=1, metavar="1-5", help="how bad you need it")
    p.add_argument("-s", "--scratch", action="store_true", help="add a stage direction")
    p.add_argument("-t", "--twitch", nargs="?", const=3.0, type=float, metavar="SECONDS",
                   help="shake it: an animated GIF, or a terminal animation with --ascii (default 3s)")
    p.add_argument("-r", "--random", action="store_true", help="pick a random craving for you")
    p.add_argument("-k", "--keep-case", action="store_true", help="don't shout the message")
    p.add_argument("-d", "--deep-fry", action="store_true", help="crispy")
    p.add_argument("--template", metavar="PATH|URL", help="caption another image instead")
    p.add_argument("--copy", action="store_true", help="copy the result to the clipboard")
    p.add_argument("--seed", type=int, default=None, help=argparse.SUPPRESS)

    color = p.add_mutually_exclusive_group()
    color.add_argument("-c", "--color", choices=list(image.COLORS), help="caption color (default: white)")
    color.add_argument("--rainbow", action="store_true", help="taste the rainbow")
    color.add_argument("--no-color", action="store_true", help="with --ascii: plain characters (also: NO_COLOR, piping)")

    img = p.add_argument_group("image")
    img.add_argument("-o", "--out", metavar="PATH", help="where to save (default: a temp folder)")
    img.add_argument("--no-open", action="store_true", help="just save it, print the path")

    asc = p.add_argument_group("terminal")
    asc.add_argument("-a", "--ascii", action="store_true", help="draw it as ASCII art, fit to the terminal window")
    asc.add_argument("--style", choices=ascii_art.STYLES, default="ascii",
                     help="ascii: characters (default). block: solid █ blocks. half: ▀ half blocks, twice the detail")
    asc.add_argument("-b", "--blocks", dest="style", action="store_const", const="block", help="same as --style block")
    asc.add_argument("-H", "--header-font", metavar="FONT", help="figlet font for the top line too (if it fits)")
    asc.add_argument("--width", type=int, help="columns to use (default: window width)")
    asc.add_argument("--height", type=int, help="rows to use (default: window height)")

    p.add_argument("--list-fonts", action="store_true", help="list font presets")
    p.add_argument("--all-fonts", action="store_true", help="list every figlet font installed")
    p.add_argument("-V", "--version", action="version", version=f"ygamot {__version__}")
    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_fonts or args.all_fonts:
        list_fonts(args.all_fonts)
        return

    if args.seed is None:
        args.seed = random.randrange(1 << 30)
    if args.random:
        args.message = random.Random(args.seed).choice(CRAVINGS)
    if not args.message:
        parser.print_usage(sys.stderr)
        sys.exit("ygamot: need a message. what do you need more of?")

    terminal = args.ascii or args.style != "ascii"  # --blocks / --style imply terminal output
    (run_ascii if terminal else run_image)(args)


def frame_maker(args: argparse.Namespace, top: str, bottom: str, small: str, with_text: bool):
    """Returns frame(i) -> PIL image. Shakes harder the more you need it."""
    template = image.load_template(args.template)
    fill = image.COLORS[args.color or "white"]
    font = args.font or image.DEFAULT_IMAGE_FONT
    shake = 2 + args.need * 2 if args.twitch else 0

    def frame(i: int):
        return image.render(
            top if with_text else "", bottom if with_text else "", small if with_text else "",
            template=template, font_name=font, fill=fill, rainbow=args.rainbow,
            fry=args.deep_fry, shake=shake, frame=i, seed=args.seed,
        )

    return frame


def run_image(args: argparse.Namespace) -> None:
    top, bottom, small = captions(args)
    font = args.font or image.DEFAULT_IMAGE_FONT
    if not image.find_font_file(font):
        print(f"ygamot: font {font!r} not found here, using a basic font. See --list-fonts.", file=sys.stderr)

    frame = frame_maker(args, top, bottom, small, with_text=True)
    n_frames = max(6, int(args.twitch * 4)) if args.twitch else 1
    frames = [frame(i) for i in range(n_frames)]

    ext = "gif" if n_frames > 1 else "png"
    out = Path(args.out).expanduser() if args.out else image.default_out(args.message, ext)
    if args.out and out.suffix.lower() not in (".png", ".gif", ".jpg", ".jpeg", ".webp"):
        out = out.with_suffix("." + ext)
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(frames, out)
    print(out)

    if args.copy:
        ok = image.copy_image(out)
        print("(copied. go ahead, share the habit)" if ok else "ygamot: couldn't copy the image", file=sys.stderr)
    if not args.no_open:
        image.open_file(out)


def run_ascii(args: argparse.Namespace) -> None:
    top, bottom, small = captions(args)
    size = shutil.get_terminal_size((100, 32))
    cols = args.width or size.columns
    rows = args.height or max(10, size.lines - 2)

    tty = sys.stdout.isatty()
    color = not (args.no_color or os.environ.get("NO_COLOR") or not tty)
    figlet = FIGLET_FONTS.get(args.font or DEFAULT_FIGLET_FONT, args.font or DEFAULT_FIGLET_FONT)
    header = FIGLET_FONTS.get(args.header_font, args.header_font) if args.header_font else None
    fill = image.COLORS[args.color or "white"]

    # Captions go on as characters, not pixels, so they stay readable at any size.
    frame = frame_maker(args, top, bottom, small, with_text=False)

    def draw(i: int) -> str:
        return ascii_art.render(
            frame(i), top, bottom, small, cols=cols, rows=rows, font=figlet,
            header_font=header, fill=fill, rainbow=args.rainbow, color=color, style=args.style,
        )

    if args.twitch and tty:
        end = time.monotonic() + args.twitch
        lines = 0
        try:
            sys.stdout.write("\033[?25l")  # hide cursor
            for i in itertools.count():
                out = draw(i)
                if lines:
                    sys.stdout.write(f"\033[{lines}F\033[J")
                sys.stdout.write(out + "\n")
                sys.stdout.flush()
                lines = out.count("\n") + 1
                if time.monotonic() >= end:
                    break
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass
        finally:
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()
        out = draw(0)
    else:
        out = draw(0)
        print(out)

    if args.copy:
        plain = ascii_art.render(
            frame(0), top, bottom, small, cols=cols, rows=rows, font=figlet,
            header_font=header, fill=fill, rainbow=False, color=False, style=args.style,
        )
        copy_text(plain)


def copy_text(text: str) -> None:
    for cmd in (["pbcopy"], ["wl-copy"], ["xclip", "-selection", "clipboard"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, input=text.encode(), check=False)
            print("(copied. go ahead, share the habit)", file=sys.stderr)
            return
    print("ygamot: no clipboard tool found", file=sys.stderr)
