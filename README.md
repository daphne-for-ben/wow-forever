# Eastern Front — WoW Forever (lightweight site)

A very light static website for the Eastern Front guild (WoW Forever, Horde,
US Normal): the guild roster, with progress over time.

## What it is

- Plain HTML + CSS, no build step, no framework.
- The page reads its data from `data/roster.json` — the same roster snapshots
  we keep anyway. What the site shows is exactly what is in this repo.
- Hosted on GitHub Pages from this repo. Pushing to `main` is the deploy.

## Data

- `data/roster.json` — guild roster snapshots, pulled from the public armory
  mirrors aotc.gg and hyjal.cc and cross-checked. Each snapshot is dated;
  the roster page shows the latest and the change since the previous one.

## Updating

- `python3 scripts/update_roster.py` — collects the dated snapshot files,
  regenerates `data/roster.json`, validates it, then commits and pushes.
  A snapshot with no members is refused (a bad scan never reaches the site).
- More pages (starting with Charles Rottig's gear options) will follow the
  same pattern: one data file and one update script per page.

## Why a plain site

Some guildmates are uneasy about AI handling their character data. This repo
makes the whole pipeline inspectable: the data files and the update script
are all here to read, and every update is a plain dated commit.
