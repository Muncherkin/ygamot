# ygamot

> **Y'all got any more of them...**

A tiny CLI that captions the "y'all got any more of them" meme with whatever you crave, saves it as a PNG and opens it. Or, with `--ascii`, draws the same picture as ASCII art that fits your terminal window.

```sh
ygamot "green builds"
```

The template image is not part of this repo. It is downloaded from imgflip on first run and cached in `~/.cache/ygamot/`. Use `--template` to caption any other picture.

## Install

```sh
uv tool install git+https://github.com/Muncherkin/ygamot
```

Or from a checkout: `uv tool install .` (or just `uv run ygamot "..."`).

## Usage

```sh
ygamot "free samples"                      # caption, save, open
ygamot cookies --need 5                    # how bad do you need it (1-5)
ygamot "pull requests" -f comic -s         # different font, plus a stage direction
ygamot dopamine --rainbow --deep-fry       # crispy rainbow
ygamot snacks --twitch                     # shaky animated GIF
ygamot sleep -o ~/Desktop/sleep.png        # save somewhere specific
ygamot --random --copy                     # random craving, straight to the clipboard
ygamot "merge approvals" --ascii           # ASCII art, fit to the window
ygamot RAM --ascii --twitch 5 -f crusty    # animated, in the terminal
ygamot "green builds" -b                   # solid █ blocks instead of characters
ygamot "green builds" --style half         # ▀ half blocks, twice the detail
```

| Flag | What it does |
|---|---|
| `-f, --font FONT` | Image: `impact` (default), `thicc`, `comic`, `papyrus`, `marker`, `chalk`, `typewriter`, `fancy`, `spooky`, `handwritten`, or a path to a font file. With `--ascii`: a figlet preset (`loud`, `crusty`, `shady`, `bubbly`, `galaxy`, ...) or any figlet font. `--list-fonts` shows them all. |
| `-w, --word` | `them`, `those` or `that`. |
| `-n, --need 1-5` | Desperation. Stretches the MOOOORE, adds pleading, shakes harder with `--twitch`. |
| `-s, --scratch` | Adds a stage direction, like `*scratches neck*`. |
| `-t, --twitch [SECONDS]` | Shake it. An animated GIF, or a terminal animation with `--ascii`. |
| `-d, --deep-fry` | Crispy. |
| `-r, --random` | Picks a craving for you. |
| `-k, --keep-case` | Don't shout the message. |
| `-c, --color` / `--rainbow` | Caption color. |
| `-o, --out PATH` | Where to save. Default: a temp folder. |
| `--no-open` | Save it and print the path, don't open it. |
| `--copy` | Copy the image (or the ASCII text) to the clipboard. |
| `--template PATH\|URL` | Caption another image. |
| `-a, --ascii` | ASCII art in the terminal, in true color. `--width`/`--height` override the window size, `--no-color` (or piping, or `NO_COLOR`) gives plain characters. |
| `--style ascii\|block\|half` | Terminal drawing style. `ascii`: characters by brightness. `block` (or `-b`): solid `█` in each pixel's color, `░▒▓█` shading without color. `half`: `▀` half blocks, two pixels per cell. `block` and `half` imply `--ascii`. |
| `-H, --header-font FONT` | With `--ascii`: big figlet letters for the top line too, if they fit. |
