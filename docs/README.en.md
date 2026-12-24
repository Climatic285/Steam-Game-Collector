<p align="center"><a href="../README.md">Magyar</a> &nbsp;·&nbsp; <strong>English</strong> &nbsp;·&nbsp; <a href="README.ru.md">Русский</a></p>

<p align="center"><img src="collector.svg" width="72" alt=""></p>
<h1 align="center">Steam Game Collector</h1>

<p align="center">Find free Steam games and DLC, browse seasonal deals and estimate the value of your inventory.</p>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe"><strong>↓ Download for Windows (.exe)</strong></a><br>
  <sub>v4.2.2 &nbsp;·&nbsp; Windows x64 &nbsp;·&nbsp; Python included</sub>
</p>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.3/SteamGameCollector-v4.2.3.zip">Python version (.zip)</a> &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/tag/v4.2.3">Release notes and checksums</a>
</p>

<p align="center">
  <a href="https://ko-fi.com/climatic285" title="Ko-fi · Climatic285"><img src="support.svg" alt="Support" width="124" height="36"></a>
</p>

## Get started

**Windows updates** – Open the v4.2.2 launcher and click **Update and restart**. If you have v4.2.1, download the launcher below first.

1. Run [SteamGameCollector-v4.2.2.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe). No installation is required.
2. Wait for the game list to load. You can leave both the profile and Steam API key fields blank.
3. Type a title such as `Total War Empire`, a Steam store link or an AppID such as `10500`. Press **Enter** or click **Search Steam** to search outside the local list. Select the **DLC** filter to search for DLC by title. Press **Esc** to clear the field.
4. Click a heading in the sale tab to sort. Click again to reverse the order.

The saved list opens in ascending **AppID** order. Pages of up to 100 items are added as they arrive. A counter appears at the bottom right of the **Games** tab. Direct searches take priority over background requests.

![The Games tab showing the name filter, prices and library status](games-en.png)

*Example with fictional games and prices. Green rows mark free games, yellow rows mark paid games and purple rows mark DLC.*

**Status** · Green **Owned** means Steam last confirmed the game in the library. Red **Not owned** requires a fresh, validated library response. A **?** means the result is uncertain, for example when Steam omits a free game or DLC.

After you enter your profile and API key, the app checks the library on each search and every five minutes. If a previously owned title disappears, it checks again after 15 seconds. The key stays in memory only. Enter it again after restarting or switching profiles.

## When do I need an API key?

| What would you like to see? | What do you need? |
| --- | --- |
| Free games, DLC and seasonal deals | An internet connection. During a seasonal sale, deals appear in a separate tab. |
| Games you already own | Enter your profile URL or SteamID64 and your Steam API key, then click **Search**. |
| Your inventory value | Enter your profile, open **Inventory** and click **Refresh**. Your inventory must be public. |

For free DLC, **Original price** shows “-” if Steam provides no previous price.

Inventory estimates use prices in euros from Skinport, Market.CSGO and Steam. Only items with a known price count toward the total.

## Useful settings

- **Sort and export** — Click a column heading to sort. Use **Save to file** to create an Excel or CSV file.
- **Language and appearance** — Open **Settings** to choose from 19 languages and switch between light and dark themes.
- **Updates** — v4.2.2 is the last EXE you need to download separately. Keep this launcher. When a new version is available, click **Update and restart**. The app verifies the package and closes the previous version once the new one starts.

<details>
<summary><strong>Run the Python version</strong></summary>

1. Install [Python](https://www.python.org/downloads/windows/) 3.10 or newer.
2. Download and extract [SteamGameCollector-v4.2.3.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.3/SteamGameCollector-v4.2.3.zip).
3. Run `start.bat`. On the first launch, the script installs the required packages in a dedicated environment.

</details>

## Privacy

The app does not save your Steam API key. It stores your profile, settings and recently loaded data on your computer. To add games and DLC to your library, use the Steam store.

[Detailed English guide](../README_en.txt) · [All releases](https://github.com/Climatic285/Steam-Game-Collector/releases)

---

Steam Game Collector was developed with the assistance of artificial intelligence (AI). It is an independent, unofficial app with no affiliation to Valve.
