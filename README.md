<p align="center"><a href="#magyar"><strong>Magyar</strong></a> &nbsp;·&nbsp; <a href="#english"><strong>English</strong></a> &nbsp;·&nbsp; <a href="#русский"><strong>Русский</strong></a></p>

<p align="center"><img src="docs/collector.svg" width="72" alt=""></p>
<h1 align="center">Steam Game Collector v4.2.2</h1>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe"><strong>↓ Windows x64 (.exe)</strong></a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.zip">Python 3.10+ (.zip)</a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/tag/v4.2.2">Release notes &amp; SHA-256</a>
</p>

<p align="center">
  <a href="https://ko-fi.com/climatic285" title="Ko-fi · Climatic285"><img src="docs/support.svg" alt="Support" width="124" height="36"></a>
</p>

## Magyar

Keress ingyenes Steam-játékokat és DLC-ket, nézd meg az akciókat, és becsüld meg a raktárad értékét. A Windows-verzió tartalmazza a Pythont.

### Első indítás

**Áttérés a v4.2.1-ről** – Egyszer még töltsd le az alábbi EXE-t, zárd be a régi programot, majd indítsd el az új fájlt.

1. Indítsd el a [SteamGameCollector-v4.2.2.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe) fájlt. Nincs szükség telepítésre.
2. Várd meg, amíg betöltődik a játéklista. A profil és a Steam API-kulcs mezője üresen maradhat.
3. Írj be egy címet a **Szűrés névre** mezőbe, vagy válaszd az **Ingyenes** szűrőt. Kattints duplán egy játékra a Steam áruházi oldalának megnyitásához.

![A Játékok fül a névszűrővel, az árakkal és a könyvtár állapotával](docs/games-hu.png)

*Példa kitalált játékokkal és árakkal. A zöld sor ingyenes játékot, a sárga akciós fizetős játékot, a lila DLC-t jelöl.*

**Állapot** · A zöld keretes **Megvan** azt jelenti, hogy a játék szerepel a Steam által visszaadott könyvtárban. A piros keretes **Nincs meg** azt jelzi, hogy hiányzik a listából. A **?** ellenőrizetlen állapotot jelöl. Egyes DLC-k és ingyenes játékok akkor is kimaradhatnak a listából, ha megvannak.

### Mihez kell API-kulcs?

| Mit szeretnél megnézni? | Mire van szükséged? |
| --- | --- |
| Ingyenes játékok, DLC-k és szezonális akciók | Elég az internetkapcsolat. Aktív vásár idején külön fülön találod az akciókat. |
| Melyik játék van már meg? | Add meg a profilod URL-jét vagy SteamID64-azonosítódat és a Steam API-kulcsodat, majd kattints a **Keresés** gombra. |
| Mennyit ér a raktárad? | Add meg a profilodat, majd a **Raktár** fülön kattints a **Frissítés** gombra. A raktárnak nyilvánosnak kell lennie. |

Ingyenes DLC esetén az **Eredeti ár** oszlopban „-” jelenik meg, ha a Steam nem ad meg korábbi árat.

A raktárérték euróban megadott becslés a Skinport, a Market.CSGO és a Steam árai alapján. Csak az árral rendelkező tárgyak számítanak bele.

### Hasznos beállítások

- **Rendezés és mentés** — Kattints egy oszlop fejlécére a rendezéshez. A **Mentés fájlba** gombbal Excel- vagy CSV-fájlt készíthetsz.
- **Nyelv és megjelenés** — A **Beállítások** fülön 19 nyelv, valamint világos és sötét téma közül választhatsz.
- **Frissítés** — A v4.2.2 az utolsó külön letöltendő EXE. Ezt az indítót tartsd meg. Ha elérhető új verzió, kattints a **Frissítés és újraindítás** gombra. A program ellenőrzi a csomagot, és az új verzió sikeres indulása után bezárja a régit.

<details>
<summary><strong>Indítás a Python-változattal</strong></summary>

1. Telepítsd a [Python](https://www.python.org/downloads/windows/) 3.10-es vagy újabb verzióját.
2. Töltsd le a [SteamGameCollector-v4.2.2.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.zip) fájlt, és csomagold ki.
3. Indítsd el a `start.bat` fájlt. Első alkalommal a program külön környezetbe telepíti a szükséges csomagokat.

</details>

### Adatkezelés

A program nem menti el a Steam API-kulcsodat. A profilodat, a beállításokat és a legutóbb betöltött adatokat a gépeden tárolja. A játékokat és a DLC-ket a Steam áruházában adhatod a könyvtáradhoz.

[Részletes magyar útmutató](README_hu.txt) · [Összes kiadás](https://github.com/Climatic285/Steam-Game-Collector/releases)

A fejlesztés mesterséges intelligencia (AI) segítségével történt. A Steam Game Collector független, nem hivatalos alkalmazás, és nem áll kapcsolatban a Valve-val.

---

<p align="center"><a href="#magyar"><strong>Magyar</strong></a> &nbsp;·&nbsp; <a href="#english"><strong>English</strong></a> &nbsp;·&nbsp; <a href="#русский"><strong>Русский</strong></a></p>

## English

Find free Steam games and DLC, browse seasonal deals and estimate the value of your inventory. The Windows EXE includes Python.

### Get started

**Upgrading from v4.2.1** – Download the EXE below once, close the previous version and run the new file.

1. Run [SteamGameCollector-v4.2.2.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe). No installation is required.
2. Wait for the game list to load. You can leave both the profile and Steam API key fields blank.
3. Enter a title in **Filter by name** or select **Free**. Double-click a game to open its Steam store page.

![The Games tab showing the name filter, prices and library status](docs/games-en.png)

*Example with fictional games and prices. Green rows mark free games, yellow rows mark discounted paid games and purple rows mark DLC.*

**Status** · A green **Owned** border means the game appears in the library returned by Steam. A red **Not owned** border means it is missing from that list. A **?** means the status is unverified. Some DLC and free games may be missing even if you own them.

### When do I need an API key?

| What would you like to see? | What do you need? |
| --- | --- |
| Free games, DLC and seasonal deals | An internet connection. During a seasonal sale, deals appear in a separate tab. |
| Games you already own | Enter your profile URL or SteamID64 and your Steam API key, then click **Search**. |
| Your inventory value | Enter your profile, open **Inventory** and click **Refresh**. Your inventory must be public. |

For free DLC, **Original price** shows “-” if Steam provides no previous price.

Inventory estimates use prices in euros from Skinport, Market.CSGO and Steam. Only items with a known price count toward the total.

### Useful settings

- **Sort and export** — Click a column heading to sort. Use **Save to file** to create an Excel or CSV file.
- **Language and appearance** — Open **Settings** to choose from 19 languages and switch between light and dark themes.
- **Updates** — v4.2.2 is the last EXE you need to download separately. Keep this launcher. When a new version is available, click **Update and restart**. The app verifies the package and closes the previous version once the new one starts.

<details>
<summary><strong>Run the Python version</strong></summary>

1. Install [Python](https://www.python.org/downloads/windows/) 3.10 or newer.
2. Download and extract [SteamGameCollector-v4.2.2.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.zip).
3. Run `start.bat`. On the first launch, the script installs the required packages in a dedicated environment.

</details>

### Privacy

The app does not save your Steam API key. It stores your profile, settings and recently loaded data on your computer. To add games and DLC to your library, use the Steam store.

[Detailed English guide](README_en.txt) · [All releases](https://github.com/Climatic285/Steam-Game-Collector/releases)

Steam Game Collector was developed with the assistance of artificial intelligence (AI). It is an independent, unofficial app with no affiliation to Valve.

---

<p align="center"><a href="#magyar"><strong>Magyar</strong></a> &nbsp;·&nbsp; <a href="#english"><strong>English</strong></a> &nbsp;·&nbsp; <a href="#русский"><strong>Русский</strong></a></p>

## Русский

Находите бесплатные игры и DLC в Steam, следите за распродажами и оценивайте стоимость инвентаря. В EXE для Windows уже включён Python.

### Первый запуск

**Переход с v4.2.1** – Скачайте EXE по ссылке ниже один раз, закройте старую программу и запустите новый файл.

1. Запустите [SteamGameCollector-v4.2.2.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe). Установка не требуется.
2. Дождитесь загрузки списка игр. Поля профиля и ключа Steam API можно оставить пустыми.
3. Введите название в поле **Фильтр по названию** или выберите **Бесплатные**. Дважды щёлкните по игре, чтобы открыть её страницу в магазине Steam.

![Вкладка «Игры» с фильтром по названию, ценами и статусом игр в библиотеке](docs/games-ru.png)

*Пример с вымышленными играми и ценами. Зелёным отмечены бесплатные игры, жёлтым — платные игры со скидкой, фиолетовым — DLC.*

**Статус** · Зелёная рамка **Есть** означает, что игра входит в список библиотеки, полученный от Steam. Красная рамка **Нет** означает, что игры нет в этом списке. Знак **?** означает, что статус не проверен. Некоторые DLC и бесплатные игры могут отсутствовать в списке, даже если они у вас есть.

### Когда нужен ключ API?

| Что вы хотите посмотреть? | Что для этого нужно? |
| --- | --- |
| Бесплатные игры, DLC и сезонные скидки | Достаточно подключения к интернету. Во время сезонной распродажи скидки появятся на отдельной вкладке. |
| Какие игры уже есть в библиотеке | Укажите URL профиля или SteamID64 и ключ Steam API, затем нажмите **Поиск**. |
| Стоимость инвентаря | Укажите профиль, откройте вкладку **Инвентарь** и нажмите **Обновить**. Инвентарь должен быть общедоступным. |

Если у бесплатного DLC нет исходной цены, в столбце **Цена без скидки** появится «-».

Примерная стоимость инвентаря рассчитывается в евро по ценам Skinport, Market.CSGO и Steam. В общую сумму входят только предметы с известной ценой.

### Полезные настройки

- **Сортировка и экспорт** — Нажмите на заголовок столбца для сортировки. Кнопка **Сохранить в файл** позволяет создать файл Excel или CSV.
- **Язык и оформление** — На вкладке **Настройки** можно выбрать один из 19 языков и переключиться между светлой и тёмной темами.
- **Обновления** — v4.2.2 — последний EXE, который нужно скачать отдельно. Сохраните этот файл запуска. Когда появится новая версия, нажмите **Обновить и перезапустить**. Программа проверит архив и закроет предыдущую версию после успешного запуска новой.

<details>
<summary><strong>Запуск версии на Python</strong></summary>

1. Установите [Python](https://www.python.org/downloads/windows/) 3.10 или новее.
2. Скачайте и распакуйте [SteamGameCollector-v4.2.2.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.zip).
3. Запустите `start.bat`. При первом запуске необходимые пакеты установятся в отдельное окружение.

</details>

### Конфиденциальность

Программа не сохраняет ваш ключ Steam API. Профиль, настройки и последние загруженные данные хранятся на вашем компьютере. Игры и DLC можно добавить в библиотеку через магазин Steam.

[Подробное руководство на русском языке](README_ru.txt) · [Все выпуски](https://github.com/Climatic285/Steam-Game-Collector/releases)

Программа Steam Game Collector разработана с помощью искусственного интеллекта (AI). Это независимое неофициальное приложение, не связанное с Valve.
