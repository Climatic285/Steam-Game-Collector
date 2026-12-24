Steam Game Collector 4.2.2

QUICK START
1. On Windows x64, run SteamGameCollector-v4.2.2.exe.
   For the ZIP version, install Python 3.10 or newer, extract the ZIP and run start.bat.
2. You can search for games without a key.
3. To mark games you own, enter your profile and Steam API key, then click Search.
   The app does not save your API key.

Colours: green = free, yellow = paid, purple = DLC.
In the Status column, a green border means the game appears in the library returned by Steam. A red border means it is missing from that list. A question mark means unverified. Steam may omit some DLC and free games.
Prices refresh hourly while the program runs.
Only discounted paid games and DLC are listed (about 1000 per search).
Free DLC is also limited to about 1000.
New language: copy app/lang/en.json (e.g. to app/lang/xx.json) and translate it.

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
During an active sale a separate tab lists the fetched deals. Dates are stored in app/sales.py.
Languages: Hungarian, English, German, French, Spanish, Italian, Polish, Russian, Simplified and
Traditional Chinese, Japanese, Portuguese, Brazilian Portuguese, Turkish, Korean, Dutch, Czech,
Slovak, Ukrainian. Release notes are available in Hungarian, English and Russian.

DLC
For free DLC the original price is shown as “-” when no earlier price is available.
The base game name appears gradually next to each DLC (↳). Filtering by name or by DLC
groups a game with its DLC.

UPDATES VIA GITHUB
You can check for updates manually in Settings.
v4.2.2 is the last EXE you need to download separately. Keep this launcher. When a new version is available, click Update and restart. The app verifies the package and closes the previous version once the new one starts.
The EXE stores its cache in %LOCALAPPDATA%\SteamGameCollector\data.
The Python version updates from the ZIP and uses the data folder next to start.bat.
