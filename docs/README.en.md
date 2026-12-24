<p align="center"><a href="../README.md">Magyar</a> &nbsp;·&nbsp; <strong>English</strong> &nbsp;·&nbsp; <a href="README.ru.md">Русский</a></p>

<p align="center"><img src="collector.svg" width="72" alt=""></p>
<h1 align="center">Steam Game Collector</h1>

<p align="center">Find free Steam games and DLC, browse seasonal deals and estimate the value of your inventory.</p>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe"><strong>↓ Download for Windows (.exe)</strong></a><br>
  <sub>v4.2.2 &nbsp;·&nbsp; Windows x64 &nbsp;·&nbsp; Python included</sub>
</p>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.zip">Python version (.zip)</a> &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/tag/v4.2.2">Release notes and checksums</a>
</p>

<p align="center">
  <a href="https://ko-fi.com/climatic285" title="Ko-fi · Climatic285"><img src="support.svg" alt="Support" width="124" height="36"></a>
</p>

## Get started

**Upgrading from v4.2.1** – Download the EXE below once, close the previous version and run the new file.

1. Run [SteamGameCollector-v4.2.2.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe). No installation is required.
2. Wait for the game list to load. You can leave both the profile and Steam API key fields blank.
3. Enter a title in **Filter by name** or select **Free**. Double-click a game to open its Steam store page.

![The Games tab showing the name filter, prices and library status](games-en.png)

*Example with fictional games and prices. Green rows mark free games, yellow rows mark discounted paid games and purple rows mark DLC.*

**Status** · A green **Owned** border means the game appears in the library returned by Steam. A red **Not owned** border means it is missing from that list. A **?** means the status is unverified. Some DLC and free games may be missing even if you own them.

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
2. Download and extract [SteamGameCollector-v4.2.2.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.zip).
3. Run `start.bat`. On the first launch, the script installs the required packages in a dedicated environment.

</details>

## Privacy

The app does not save your Steam API key. It stores your profile, settings and recently loaded data on your computer. To add games and DLC to your library, use the Steam store.

[Detailed English guide](../README_en.txt) · [All releases](https://github.com/Climatic285/Steam-Game-Collector/releases)

---

Steam Game Collector was developed with the assistance of artificial intelligence (AI). It is an independent, unofficial app with no affiliation to Valve.
