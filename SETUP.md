# Profile README setup

Every image on the profile is an SVG inside `img/`, drawn by `scripts/render.py`.
Nothing is fetched from a third party service, so nothing can rate limit you
or go offline. The fonts are embedded in the files too, so the panels look
identical on every machine.

## 1. Where the files go

They belong in `github.com/AlyaanKhan/AlyaanKhan`, a repo named exactly after
your username. Keep this layout:

    README.md
    SETUP.md
    img/                      17 svg files
    scripts/render.py         draws all of them
    scripts/fonts.py          embedded fonts and their width tables
    .github/workflows/readme.yml

## 2. The token that reads your contribution data

GitHub will not hand out a contribution calendar without a user scoped token.

1. github.com -> Settings -> Developer settings -> Personal access tokens
   -> Tokens (classic) -> Generate new token (classic)
2. Tick only `read:user`. Give it a long expiry.
3. Copy the token.
4. In this repo: Settings -> Secrets and variables -> Actions
   -> New repository secret. Name it `GH_TOKEN` and paste the value.

To count private work, turn on Settings -> Profile -> Contributions ->
Include private contributions on my profile.

## 3. Draw the real numbers

Actions tab -> "redraw profile" -> Run workflow. It takes about 20 seconds and
commits the updated SVGs. After that it runs itself every morning at 08:17 PKT.

Until that first run the three data panels show zeros. That is expected.

## 4. Changing things

All the copy sits in plain lists near the top of `scripts/render.py`:

    TERM      the terminal panel text
    FACTS     the facts column beside it
    STACK     the toolkit chips, grouped
    WORK      the project cards
    ROLES     the experience timeline

The palette is six constants at the top of the same file:

    INK      #0E0E11   card background
    SURF     #15151A   tiles, buttons, chips
    LINE     #26262D   hairline borders
    YELLOW   #FFF500   the accent
    TEXT     #F1F1EC   headlines and body
    MUTED    #9A9AA3   secondary text

Change `YELLOW` and the whole profile restyles. Edit a string, run
`python scripts/render.py`, commit.

## Fonts

`scripts/fonts.py` holds Inter 900 and JetBrains Mono 400 and 700, subset to
the characters this profile uses and stored as base64 woff2. It also holds
their advance widths, which is how `render.py` measures text exactly rather
than estimating, so nothing overflows a card.

Both fonts are licensed under the SIL Open Font License 1.1.

## Local preview

    python scripts/render.py                  # zeros unless GH_TOKEN is set
    GH_TOKEN=ghp_xxx python scripts/render.py
