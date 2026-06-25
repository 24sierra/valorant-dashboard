# VALORANT Dashboard

An interactive data dashboard built with Python and Plotly, pulling live agent and weapon data from the VALORANT API and layering in real balance changes from recent patch notes.

**[Open Dashboard](output/valorant_dashboard.html)** — open in any browser, fully interactive.

---

## What it shows

- **Agent role breakdown** — all 29 playable agents by role (Duelist, Initiator, Controller, Sentinel)
- **Balance status per agent** — every agent flagged as Buffed / Nerfed / Bug Fix / Unchanged with specific changes noted
- **Weapon stats** — cost vs body damage scatter, bubble sized by magazine capacity, nerfed weapons highlighted
- **Patch timeline** — buff vs nerf count visualised across patches 12.09 to 13.00

---

## Recent patches covered

| Patch | Date | Headline |
|-------|------|---------|
| 13.00 | 2026-06-23 | Sentinel + Initiator buffs across the board |
| 12.11 | 2026-06-09 | Bug fix patch |
| 12.09 | 2026-05-12 | Neon nerf, shotgun nerfs (Bucky, Judge, Shorty) |

---

## How to run

```bash
pip install plotly pandas

# Fetch latest data from valorant-api.com
python data/fetch_data.py

# Build the dashboard
python dashboard.py

# Open in browser
open output/valorant_dashboard.html
```

Patch notes in `data/patch_notes.json` — update this file as new patches drop.

---

## Data sources

- **Agent + weapon stats**: [valorant-api.com](https://valorant-api.com) — free public API, no key required
- **Patch notes**: [playvalorant.com](https://playvalorant.com/en-us/news/game-updates/) — official Riot patch notes

---

## Tech stack

- Python 3.11
- Plotly (interactive charts + HTML export)
- pandas
- urllib (zero-dependency API fetching)
