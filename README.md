# Bricks data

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
| `version.json` | when the data was built |

Published on GitHub Pages: `https://emkay-voice.github.io/bricks-data/`.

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
