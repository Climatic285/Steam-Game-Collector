<p align="center"><strong>Magyar</strong> &nbsp;·&nbsp; <a href="docs/README.en.md">English</a> &nbsp;·&nbsp; <a href="docs/README.ru.md">Русский</a></p>

<p align="center"><img src="docs/collector.svg" width="72" alt=""></p>
<h1 align="center">Steam Game Collector</h1>

<p align="center">Keress ingyenes Steam-játékokat és DLC-ket, nézd meg az akciókat, és becsüld meg a raktárad értékét.</p>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.0/SteamGameCollector-v4.2.0.exe"><strong>↓ Letöltés Windowsra (.exe)</strong></a><br>
  <sub>v4.2.0 &nbsp;·&nbsp; Windows x64 &nbsp;·&nbsp; 24,8 MB &nbsp;·&nbsp; Külön Python-telepítés nélkül</sub>
</p>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.0/SteamGameCollector-v4.2.0.zip">Python-változat (.zip)</a> &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/tag/v4.2.0">Kiadási megjegyzések és ellenőrzőösszegek</a>
</p>

<p align="center">
  <a href="https://ko-fi.com/climatic285" title="Ko-fi · Climatic285"><img src="docs/support.svg" alt="Support" width="124" height="36"></a>
</p>

## Első indítás

1. Indítsd el a [SteamGameCollector-v4.2.0.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.0/SteamGameCollector-v4.2.0.exe) fájlt. Nincs szükség telepítésre.
2. Várd meg, amíg betöltődik a játéklista. A profil és a Steam API-kulcs mezője üresen maradhat.
3. Írj be egy címet a **Szűrés névre** mezőbe, vagy válaszd az **Ingyenes** szűrőt. Kattints duplán egy játékra a Steam áruházi oldalának megnyitásához.

![A Játékok fül a névszűrővel, az árakkal és a könyvtár állapotával](docs/games-hu.png)
*Példa kitalált játékokkal és árakkal. A zöld sor ingyenes játékot, a sárga akciós fizetős játékot, a lila DLC-t jelöl.*

## Mihez kell API-kulcs?

| Mit szeretnél megnézni? | Mire van szükséged? |
| --- | --- |
| Ingyenes játékok, DLC-k és szezonális akciók | Elég az internetkapcsolat. Aktív vásár idején külön fülön találod az akciókat. |
| Melyik játék van már meg? | Add meg a profilod URL-jét vagy SteamID64-azonosítódat és a Steam API-kulcsodat, majd kattints a **Keresés** gombra. |
| Mennyit ér a raktárad? | Add meg a profilodat, majd a **Raktár** fülön kattints a **Frissítés** gombra. A raktárnak nyilvánosnak kell lennie. |

A raktárérték euróban megadott becslés a Skinport, a Market.CSGO és a Steam árai alapján. Csak az árral rendelkező tárgyak számítanak bele.

## Hasznos beállítások

- **Rendezés és mentés** — Kattints egy oszlop fejlécére a rendezéshez. A **Mentés fájlba** gombbal Excel- vagy CSV-fájlt készíthetsz.
- **Nyelv és megjelenés** — A **Beállítások** fülön 19 nyelv, valamint világos és sötét téma közül választhatsz.
- **Frissítés** — A program a GitHubon keres új verziót. Az új EXE-t mentsd külön fájlba, majd az ellenőrzés után zárd be a régi változatot, és indítsd el az újat.

<details>
<summary><strong>Indítás a Python-változattal</strong></summary>

1. Telepítsd a [Python](https://www.python.org/downloads/windows/) 3.10-es vagy újabb verzióját.
2. Töltsd le a [SteamGameCollector-v4.2.0.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.0/SteamGameCollector-v4.2.0.zip) fájlt, és csomagold ki.
3. Indítsd el a `start.bat` fájlt. Első alkalommal a program külön környezetbe telepíti a szükséges csomagokat.

</details>

## Adatkezelés

A program nem menti el a Steam API-kulcsodat. A profilodat, a beállításokat és a legutóbb betöltött adatokat a gépeden tárolja. A játékokat és a DLC-ket a Steam áruházában adhatod a könyvtáradhoz.

[Részletes magyar útmutató](README_hu.txt) · [Összes kiadás](https://github.com/Climatic285/Steam-Game-Collector/releases)

---

A fejlesztés mesterséges intelligencia (AI) segítségével történt. A Steam Game Collector független, nem hivatalos alkalmazás, és nem áll kapcsolatban a Valve-val.
