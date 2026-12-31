# Dagens oversigt, version 2

Nyhedsside bygget af GitHub og vist på GitHub Pages.

- `fetch_feeds.py` henter RSS-feeds til `feeds.json`.
- `fetch_weather.py` henter vejret for Stor København (`locations.json`) til `weather.json`.
- `build_page.py` bygger siden til `site/index.html`. Tyrkiet-kategorien uden sport.
- `.github/workflows/rss-loop.yml` henter hvert 5. minut kl. 06–23 dansk tid.
- `.github/workflows/pages.yml` lægger `site/` på GitHub Pages.
- Knappen »Opdater nu« henter den nyeste færdige side via GitHub API.

## Svipe-siden (`site/svip.html`)
- Siden redigeres i `clone-pages/svip.html`. Den læser nyhederne fra `site/index.html` og billeder og tekster fra `svip_data.json`.
- `svip_data.py billeder` finder artiklernes billedadresser. Den bruger ikke Claude.
- `svip_data.py tekster` lader Claude Haiku skrive teksterne til "Læs mere". Den kører i den løbende hentning og i `svip.yml`, som siden starter, når nyhederne er gamle.
- Teksterne kræver hemmeligheden `ANTHROPIC_API_KEY` under Settings → Secrets and variables → Actions.
