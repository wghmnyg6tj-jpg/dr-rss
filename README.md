# Dagens oversigt, version 2

Nyhedsside bygget af GitHub og vist på GitHub Pages.

- `fetch_feeds.py` henter RSS-feeds til `feeds.json`.
- `fetch_weather.py` henter vejret for Stor København (`locations.json`) til `weather.json`.
- `build_page.py` bygger siden til `site/index.html`. Tyrkiet-kategorien uden sport.
- `.github/workflows/rss-loop.yml` henter hvert 5. minut kl. 06–23 dansk tid.
- `.github/workflows/pages.yml` lægger `site/` på GitHub Pages.
- Knappen »Opdater nu« henter den nyeste færdige side via GitHub API.
