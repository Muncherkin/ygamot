# ygamot

> **Y'all got any more of them...**

A tiny CLI that prints the "y'all got any more of them" meme caption in big ASCII letters, with a twitchy little guy for company.

```
$ ygamot "green builds"
Y'ALL GOT ANY MORE OF THEM
             _____ _____  ______ ______ _   _   ____  _    _ _____ _      _____   _____
            / ____|  __ \|  ____|  ____| \ | | |  _ \| |  | |_   _| |    |  __ \ / ____|
           | |  __| |__) | |__  | |__  |  \| | | |_) | |  | | | | | |    | |  | | (___
   \|//    | | |_ |  _  /|  __| |  __| | . ` | |  _ <| |  | | | | | |    | |  | |\___ \
  (o.O)    | |__| | | \ \| |____| |____| |\  | | |_) | |__| |_| |_| |____| |__| |____) |
  /|  |\~   \_____|_|  \_\______|______|_| \_| |____/ \____/|_____|______|_____/|_____/
   |__|
   /  \
```

## Install

```sh
uv tool install git+https://github.com/Muncherkin/ygamot
```

Or from a checkout: `uv tool install .` (or just `uv run ygamot "..."`).

## Usage

```sh
ygamot "free samples"                      # the classic
ygamot cookies --need 5                    # how bad do you need it (1-5)
ygamot "pull requests" -f crusty -s        # different font, plus a stage direction
ygamot snacks --twitch                     # animate for 3 seconds (--twitch 10 for longer)
ygamot dopamine --rainbow -w those         # "...OF THOSE", in every color
ygamot --random                            # let it pick your craving
ygamot sleep --copy                        # copy the plain text to the clipboard
ygamot "RAM" --preview                     # see it in every preset font
```

| Flag | What it does |
|---|---|
| `-f, --font FONT` | Font preset (see `--list-fonts`) or any figlet font name (`--all-fonts`). Default `loud`. |
| `-H, --header-font FONT` | Render the "Y'ALL GOT ANY MORE OF" line in big letters too. |
| `-w, --word` | `them`, `those` or `that`. |
| `-n, --need 1-5` | Desperation. Stretches the MOOOORE, adds pleading, makes it shake. |
| `-s, --scratch` | Adds a stage direction, like `*scratches arm*`. |
| `-t, --twitch [SECONDS]` | Animated, twitchy output. |
| `-r, --random` | Picks a craving for you. |
| `-k, --keep-case` | Don't shout the message. |
| `--no-guy` | Leave the little guy out of it. |
| `-c, --color` / `--rainbow` / `--no-color` | Colors. `NO_COLOR` and piping also turn color off. |
| `--copy` | Copy the plain text output to the clipboard. |
| `--width N` | Max output width (default: terminal width). |

### Font presets

`classic`, `loud`, `slanted`, `tiny`, `crusty`, `shady`, `bubbly`, `chunky`, `fancy`, `bloody`, `galaxy`, `3d`, `graffiti`, `digital`, `boxy`
