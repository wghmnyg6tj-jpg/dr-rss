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
- `svip_data.py` finder artiklernes billedadresse, mediets egen beskrivelse og læsetid. Den kører i den løbende hentning og i `svip.yml`.
- "Læs mere" samler beskrivelsen, andre mediers dækning af samme sag og beslægtede nyheder. Der bruges ingen AI og ingen API-nøgle.
