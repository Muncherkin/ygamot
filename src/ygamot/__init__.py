"""ygamot: y'all got any more of them?

Prints the meme caption in big figlet letters, with a twitchy little guy for company.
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

import pyfiglet

__version__ = "0.1.0"

# Friendly names for pyfiglet fonts. Any real figlet font name also works with --font.
FONTS: dict[str, str] = {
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
DEFAULT_FONT = "loud"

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

GUY_FRAMES = [
    [
        r"   \|//  ",
        r"  (o.O)  ",
        r"  /|  |\~",
        r"   |__|  ",
        r"   /  \  ",
    ],
    [
        r"  \\|/   ",
        r"  (O.o)  ",
        r" ~/|  |\ ",
        r"   |__|  ",
        r"   /  \  ",
    ],
    [
        r"   \|/   ",
        r"  (@_@)  ",
        r"  /|  |\ ",
        r"   |__|~ ",
        r"   /  \  ",
    ],
]

STAGE_DIRECTIONS = [
    "*scratches arm*",
    "*looks over shoulder*",
    "*leans in way too close*",
    "*sniffs*",
    "*taps on the window*",
    "*does a little shuffle*",
    "*whispers* i got a dollar",
]

RAINBOW = [196, 208, 226, 46, 51, 21, 129]


def stretch(word: str, level: int) -> str:
    """MORE -> MOOOORE, harder with more need."""
    if level <= 1:
        return word
    return word.replace("O", "O" * (level + 1), 1)


def build_header(word: str, need: int) -> str:
    return f"Y'ALL GOT ANY {stretch('MORE', need)} OF {word.upper()}"


TAILS = {
    1: "",
    2: "...?",
    3: "... please?",
    4: "... PLEASE. i'll pay you back.",
    5: "... I'LL DO ANYTHING. I'LL WASH YOUR CAR. WITH MY TONGUE.",
}


def render_text(text: str, font: str, width: int) -> str:
    try:
        return pyfiglet.figlet_format(text, font=font, width=width).rstrip("\n")
    except pyfiglet.FontNotFound:
        sys.exit(f"ygamot: no font called {font!r}. Try --list-fonts.")


def colorize(block: str, mode: str, offset: int = 0) -> str:
    if mode == "none":
        return block
    if mode == "rainbow":
        return "\n".join(
            f"\033[38;5;{RAINBOW[(i + offset) % len(RAINBOW)]}m{line}\033[0m"
            for i, line in enumerate(block.splitlines())
        )
    codes = {"yellow": "33", "red": "31", "green": "32", "cyan": "36", "magenta": "35"}
    return "\n".join(f"\033[1;{codes[mode]}m{line}\033[0m" for line in block.splitlines())


def jitter(block: str, amount: int, rng: random.Random) -> str:
    """Shift each line sideways by a random bit. Twitchy."""
    return "\n".join(" " * rng.randint(0, amount) + line for line in block.splitlines())


def side_by_side(left: list[str], right: str, gap: int = 2) -> str:
    rlines = right.splitlines()
    height = max(len(left), len(rlines))
    lw = max(len(x) for x in left)
    # Bottom-align the guy with the text.
    left = [" " * lw] * (height - len(left)) + left
    rlines = rlines + [""] * (height - len(rlines))
    return "\n".join(f"{l:<{lw}}{' ' * gap}{r}".rstrip() for l, r in zip(left, rlines))


def compose(args: argparse.Namespace, frame: int = 0) -> str:
    rng = random.Random(args.seed + frame)
    font = FONTS.get(args.font, args.font)
    width = args.width or shutil.get_terminal_size((100, 24)).columns
    message = args.message if args.keep_case else args.message.upper()

    header = build_header(args.word, args.need)
    if args.header_font:
        header = render_text(header, FONTS.get(args.header_font, args.header_font), width)

    guy_width = 0 if args.no_guy else 11
    body = render_text(message, font, width - guy_width)
    if not args.no_guy:
        body = side_by_side(GUY_FRAMES[frame % len(GUY_FRAMES)], body)

    extras = []
    if TAILS[args.need]:
        extras.append(TAILS[args.need])
    if args.scratch:
        extras.append(rng.choice(STAGE_DIRECTIONS))

    # Shakes: text lines wobble on their own, the drawing moves as one piece.
    shake = max(2, args.need - 1) if args.twitch else (args.need - 2 if args.need >= 4 else 0)
    if shake:
        header = jitter(header, shake, rng)
        body = indent(body, rng.randint(0, shake))
        extras = [jitter(e, shake, rng) for e in extras]

    return "\n".join([header, body, *extras])


def indent(block: str, n: int) -> str:
    return "\n".join(" " * n + line for line in block.splitlines())


def list_fonts(show_all: bool) -> None:
    if show_all:
        print("\n".join(sorted(pyfiglet.FigletFont.getFonts())))
        return
    print("Font presets (or pass any figlet font name, see --all-fonts):\n")
    for name, real in FONTS.items():
        mark = " (default)" if name == DEFAULT_FONT else ""
        print(f"  {name:<10} -> {real}{mark}")


def preview_fonts(text: str, width: int) -> None:
    for name, real in FONTS.items():
        print(f"── {name} ({real}) ──")
        print(render_text(text.upper(), real, width))
        print()


def copy_to_clipboard(text: str) -> None:
    for cmd in (["pbcopy"], ["wl-copy"], ["xclip", "-selection", "clipboard"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, input=text.encode(), check=False)
            print("(copied. go ahead, share the habit)", file=sys.stderr)
            return
    print("ygamot: no clipboard tool found", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ygamot",
        description="Y'all got any more of them... <whatever you crave>?",
        epilog="examples:\n"
        "  ygamot 'green builds'\n"
        "  ygamot cookies --need 5 --rainbow\n"
        "  ygamot 'pull requests' -f crusty --scratch --twitch",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("message", nargs="?", help="the thing you need more of")
    p.add_argument("-f", "--font", default=DEFAULT_FONT, help=f"font preset or figlet font (default: {DEFAULT_FONT})")
    p.add_argument("-H", "--header-font", metavar="FONT", help="render the 'Y'ALL GOT ANY MORE' line in a figlet font too")
    p.add_argument("-w", "--word", choices=WORDS, default="them", help="them, those or that (default: them)")
    p.add_argument("-n", "--need", type=int, choices=range(1, 6), default=1, metavar="1-5", help="how bad you need it")
    p.add_argument("-s", "--scratch", action="store_true", help="add a stage direction")
    p.add_argument("-t", "--twitch", nargs="?", const=3.0, type=float, metavar="SECONDS", help="animate for a few seconds (default 3)")
    p.add_argument("-r", "--random", action="store_true", help="pick a random craving for you")
    p.add_argument("-k", "--keep-case", action="store_true", help="don't shout the message")
    p.add_argument("--no-guy", action="store_true", help="leave the little guy out of it")
    p.add_argument("--width", type=int, help="max output width (default: terminal width)")
    p.add_argument("--seed", type=int, default=None, help=argparse.SUPPRESS)
    color = p.add_mutually_exclusive_group()
    color.add_argument("-c", "--color", choices=["yellow", "red", "green", "cyan", "magenta"], help="one color (default: yellow)")
    color.add_argument("--rainbow", action="store_true", help="taste the rainbow")
    color.add_argument("--no-color", action="store_true", help="plain text (also: NO_COLOR, or piping)")
    p.add_argument("--copy", action="store_true", help="copy the plain text result to the clipboard")
    p.add_argument("--list-fonts", action="store_true", help="list font presets")
    p.add_argument("--all-fonts", action="store_true", help="list every figlet font installed")
    p.add_argument("--preview", action="store_true", help="show the message in every preset font")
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

    width = args.width or shutil.get_terminal_size((100, 24)).columns
    if args.preview:
        preview_fonts(args.message, width)
        return

    tty = sys.stdout.isatty()
    if args.no_color or os.environ.get("NO_COLOR") or not tty:
        mode = "none"
    elif args.rainbow:
        mode = "rainbow"
    else:
        mode = args.color or "yellow"

    if args.twitch and tty:
        end = time.monotonic() + args.twitch
        lines = 0
        try:
            sys.stdout.write("\033[?25l")  # hide cursor
            for frame in itertools.count():
                out = colorize(compose(args, frame), mode, frame)
                if lines:
                    sys.stdout.write(f"\033[{lines}F\033[J")
                sys.stdout.write(out + "\n")
                sys.stdout.flush()
                lines = out.count("\n") + 1
                if time.monotonic() >= end:
                    break
                time.sleep(0.12)
        except KeyboardInterrupt:
            pass
        finally:
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()
        plain = compose(args, 0)
    else:
        plain = compose(args)
        print(colorize(plain, mode))

    if args.copy:
        copy_to_clipboard(plain)
