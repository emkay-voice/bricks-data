# <img src='https://raw.githubusercontent.com/emkay-voice/design/main/icons/data-bricks.png' card_color='#37474F' width='50' height='50' style='vertical-align:bottom'/> Bricks data

> **Concept** – an idea being tried out: built, but not yet used day to day.
> It may change a lot, or be dropped. Not in the Emkay store yet.

LEGO® set and part data from [Rebrickable](https://rebrickable.com), rebuilt
every week and split into small files that [Emkay](https://emkay.ai) – or any
OpenVoiceOS – can fetch when asked.

## Why

A skill shouldn't download a whole LEGO catalogue to answer "what is part 3001?".
And Rebrickable's own downloads can't be fetched by a browser, while its API is
overloaded. So a GitHub Action here does the heavy part once a week, and a skill
fetches just the one part or set it was asked about, and keeps it on the device.

## What's in it

| File | Holds |
|---|---|
| `parts/<part>.json` | name, kind, picture, colours with element numbers, sets it's in |
| `sets/<set>.json` | name, year, theme, picture, number of parts, the parts list |
| `colors.json`, `categories.json`, `themes.json` | the lists everything points to |
| `index.json` | a small search index: kind, size and colour → parts |
| `set-index.json` | every set's number, name, year, theme and number of parts |
| `version.json` | when the data was built |

Published on GitHub Pages: `https://emkay.ai/bricks-data/`.

## How it's built

[`tools/build.py`](https://github.com/emkay-voice/bricks-data/blob/main/tools/build.py) turns
Rebrickable's CSV files into the files above – about 110,000 small files, built in half a minute.
[The workflow](https://github.com/emkay-voice/bricks-data/blob/main/.github/workflows/build.yml)
runs it every Monday night and only publishes when Rebrickable has changed something
(`version.json` keeps a hash of what was built from). To try it yourself:

```sh
python tools/build.py <folder with Rebrickable's .csv.gz files> site
```

## Used by

- [ovos-skill-bricks](https://github.com/emkay-voice/ovos-skill-bricks)
- [ovos-build-buddy-plugin-lego](https://github.com/emkay-voice/ovos-build-buddy-plugin-lego)

## Questions and ideas

Ask, share an idea or show what you made in [Emkay's discussions](https://github.com/orgs/emkay-voice/discussions) – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/bricks-data/issues).

## License

Apache-2.0 for the code. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.

The data comes from [Rebrickable](https://rebrickable.com/downloads/), which lets it be used
for any purpose. LEGO® is a trademark of the LEGO Group, which does not sponsor,
authorise or endorse this repo.
