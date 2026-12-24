Steam Game Collector 4.2.3

QUICK START
1. On Windows x64, run SteamGameCollector-v4.2.2.exe.
   For the ZIP version, install Python 3.10 or newer, extract the ZIP and run start.bat.
2. You can search for games without a key.
3. To mark games you own, enter your profile and Steam API key, then click Search.
   The app does not save your API key.

Colours: green = free, yellow = paid, purple = DLC.
In the Status column, a green border means the game appears in the library returned by Steam. A red border means it is missing from that list. A question mark means unverified. Steam may omit some DLC and free games.
Prices refresh hourly while the program runs.
The default list includes the first ten pages each of discounted games, discounted DLC and free DLC.

DIRECT SEARCH
Typing filters the local list. Enter a title such as Total War Empire, a store link or an AppID such as 10500.
Press Enter or click Search Steam to find titles outside the list. A title search checks the first 25 Steam results.
Select the DLC filter to search for DLC by name. Press Esc to clear the field. Select All to remove filters.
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
refreshed in the background. Enter your key once per launch or after switching profiles.
The key stays in memory. The app checks your library on each search and every five minutes.
If an owned game disappears, the app checks again after 15 seconds. Incomplete responses
preserve previously confirmed games and leave other entries unverified.

SEASONAL SALES AND LANGUAGES
During an active sale a separate tab lists the fetched deals. Dates are stored in app/sales.py.
Click a heading to sort by name, discount, price or original price. Click again to reverse the order.
Languages: Hungarian, English, German, French, Spanish, Italian, Polish, Russian, Simplified and
Traditional Chinese, Japanese, Portuguese, Brazilian Portuguese, Turkish, Korean, Dutch, Czech,
Slovak, Ukrainian. Release notes are available in Hungarian, English and Russian.

DLC
For free DLC the original price is shown as “-” when no earlier price is available.
The base game name appears gradually next to each DLC (↳). A title search puts the closest matches first.
The saved list opens first. Steam results arrive in pages of up to 100 and are inserted
in ascending AppID order. Click the AppID heading to reverse the order. The bottom-right
counter shows the number of games. Direct searches take priority over background pages.

UPDATES VIA GITHUB
You can check for updates manually in Settings.
v4.2.2 is the last EXE you need to download separately. Keep this launcher. When a new version is available, click Update and restart. The app verifies the package and closes the previous version once the new one starts.
The EXE stores its cache in %LOCALAPPDATA%\SteamGameCollector\data.
The Python version updates from the ZIP and uses the data folder next to start.bat.
