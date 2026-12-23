Steam Game Collector 4.1

Start: run start.bat (Python 3.10+ required).
Enter your profile and API key, then click Search. The key is never saved to disk.

Colours: green = free, yellow = paid, purple = DLC.
Prices refresh hourly while the program runs.
Only discounted paid games and DLC are listed (about 1000 per search).
Free DLC is also limited to about 1000.
New language: copy lang/en.json (e.g. to lang/xx.json) and translate it.

INVENTORY TAB
Set your profile on the Games tab (no API key needed); the inventory must be public.
All supported games are loaded; only non-empty inventories are listed. Auto reload: every 5 minutes.
Prices (EUR): Skinport (every 5 minutes), plus Market.CSGO for CS2; anything missing comes from
the Steam Community Market, about one item every 3.5 seconds.
The Source column shows where a price came from; the total may mix sources and only counts priced items.
Click a column header to sort; double-click opens the Steam market page.

STARTUP
The game list and inventory load automatically. Data is cached locally (not the API key) and
refreshed in the background. To re-check your library, run Search with your key.

SEASONAL SALES AND LANGUAGES
During an active sale a separate tab lists the fetched deals. Dates are stored in sales.py.
Languages: Hungarian, English, German, French, Spanish, Italian, Polish, Russian, Simplified and
Traditional Chinese, Japanese, Portuguese, Brazilian Portuguese, Turkish, Korean, Dutch, Czech,
Slovak, Ukrainian. Update and changelog texts are only in Hungarian and English.

DLC
The base game name appears gradually next to each DLC (↳). Filtering by name or by DLC
groups a game with its DLC.

UPDATES VIA GITHUB
1. update_config.json: set owner and repo (public repository).
2. New release: edit version.py and release_notes.md, commit, then
   git tag v4.1.0 && git push origin v4.1.0  (GitHub Actions builds the release).
Settings, caches, update_config.json and README_hu.txt are preserved.
