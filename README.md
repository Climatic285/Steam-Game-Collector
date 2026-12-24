<p align="center"><a href="#magyar"><strong>Magyar</strong></a> &nbsp;·&nbsp; <a href="#english"><strong>English</strong></a> &nbsp;·&nbsp; <a href="#русский"><strong>Русский</strong></a></p>

<p align="center"><img src="docs/collector.svg" width="72" alt=""></p>
<h1 align="center">Steam Game Collector v4.2.3</h1>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe"><strong>↓ Windows x64 (.exe)</strong></a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.3/SteamGameCollector-v4.2.3.zip">Python 3.10+ (.zip)</a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/tag/v4.2.3">Release notes &amp; SHA-256</a>
</p>

<p align="center">
  <a href="https://ko-fi.com/climatic285" title="Ko-fi · Climatic285"><img src="docs/support.svg" alt="Support" width="124" height="36"></a>
</p>

## Magyar

Keress ingyenes Steam-játékokat és DLC-ket, nézd meg az akciókat, és becsüld meg a raktárad értékét. A Windows-verzió tartalmazza a Pythont.

### Első indítás

**Windowsos frissítés** – A v4.2.2 az állandó indító. Nyisd meg, majd kattints a **Frissítés és újraindítás** gombra. A v4.2.1-ről először töltsd le az alábbi indítót.

1. Indítsd el a [SteamGameCollector-v4.2.2.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe) fájlt. Nincs szükség telepítésre.
2. Várd meg, amíg betöltődik a játéklista. A profil és a Steam API-kulcs mezője üresen maradhat.
3. Írj be egy nevet, például `Total War Empire`, Steam-linket vagy AppID-t, például `10500`. **Enter** vagy a **Keresés a Steamen** gomb indítja az áruházi keresést. Ha DLC-t keresel cím alapján, válaszd a **DLC** szűrőt. **Esc** törli a keresést.
4. A vásári fülön az oszlopfejre kattintva rendezheted az akciókat. Ismételt kattintással megfordíthatod a sorrendet.

Induláskor a mentett lista jelenik meg növekvő **AppID** szerint. Az új találatok legfeljebb 100-as adagokban érkeznek. A **Játékok** fül jobb alsó sarkában láthatod a darabszámot. A közvetlen keresés elsőbbséget kap a háttérben frissülő listával szemben.

![A Játékok fül a névszűrővel, az árakkal és a könyvtár állapotával](docs/games-hu.png)

*Példa kitalált játékokkal és árakkal. A zöld sor ingyenes játékot, a sárga fizetős játékot, a lila DLC-t jelöl.*

**Állapot** · A zöld **Megvan** jelölés a Steam által legutóbb visszaigazolt játékokat mutatja. A piros **Nincs meg** csak friss, ellenőrzött könyvtár alapján jelenik meg. A **?** bizonytalan állapotot jelöl, például ha a Steam kihagy egy ingyenes játékot vagy DLC-t.

A profil és az API-kulcs megadása után a program minden új kereséskor és ötpercenként frissíti a könyvtárat. Ha egy korábban meglévő játék eltűnik, 15 másodperc múlva újra ellenőrzi. A kulcs csak az alkalmazás memóriájában marad. Újraindítás vagy profilváltás után add meg újra.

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
2. Töltsd le a [SteamGameCollector-v4.2.3.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.3/SteamGameCollector-v4.2.3.zip) fájlt, és csomagold ki.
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

**Windows updates** – Open the v4.2.2 launcher and click **Update and restart**. If you have v4.2.1, download the launcher below first.

1. Run [SteamGameCollector-v4.2.2.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe). No installation is required.
2. Wait for the game list to load. You can leave both the profile and Steam API key fields blank.
3. Type a title such as `Total War Empire`, a Steam store link or an AppID such as `10500`. Press **Enter** or click **Search Steam** to search outside the local list. Select the **DLC** filter to search for DLC by title. Press **Esc** to clear the field.
4. Click a heading in the sale tab to sort. Click again to reverse the order.

The saved list opens in ascending **AppID** order. Pages of up to 100 items are added as they arrive. A counter appears at the bottom right of the **Games** tab. Direct searches take priority over background requests.

![The Games tab showing the name filter, prices and library status](docs/games-en.png)

*Example with fictional games and prices. Green rows mark free games, yellow rows mark paid games and purple rows mark DLC.*

**Status** · Green **Owned** means Steam last confirmed the game in the library. Red **Not owned** requires a fresh, validated library response. A **?** means the result is uncertain, for example when Steam omits a free game or DLC.

After you enter your profile and API key, the app checks the library on each search and every five minutes. If a previously owned title disappears, it checks again after 15 seconds. The key stays in memory only. Enter it again after restarting or switching profiles.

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
2. Download and extract [SteamGameCollector-v4.2.3.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.3/SteamGameCollector-v4.2.3.zip).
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

**Обновления Windows-версии** – Запустите файл v4.2.2 и нажмите **Обновить и перезапустить**. Если у вас версия v4.2.1, сначала скачайте указанный ниже файл.

1. Запустите [SteamGameCollector-v4.2.2.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.2/SteamGameCollector-v4.2.2.exe). Установка не требуется.
2. Дождитесь загрузки списка игр. Поля профиля и ключа Steam API можно оставить пустыми.
3. Введите название игры, например `Total War Empire`, ссылку Steam или AppID, например `10500`. Для поиска в магазине нажмите **Enter** или **Поиск в Steam**. Для поиска дополнений по названию выберите **DLC**. Клавиша **Esc** очищает поле.
4. На вкладке распродажи щёлкните заголовок столбца для сортировки. Повторный щелчок меняет порядок.

Сохранённый список открывается по возрастанию **AppID**. Новые результаты появляются по мере загрузки страниц, до 100 позиций за раз. Счётчик находится внизу справа на вкладке **Игры**. Поиск имеет приоритет перед фоновыми запросами.

![Вкладка «Игры» с фильтром по названию, ценами и статусом игр в библиотеке](docs/games-ru.png)

*Пример с вымышленными играми и ценами. Зелёным отмечены бесплатные игры, жёлтым — платные игры, фиолетовым — DLC.*

**Статус** · Зелёная рамка **Есть** отмечает игры, наличие которых подтвердил Steam. Красная рамка **Нет** появляется только после успешной проверки библиотеки. Знак **?** означает, что данных недостаточно, например если Steam пропустил бесплатную игру или DLC.

После ввода профиля и ключа API программа проверяет библиотеку при каждом поиске и каждые пять минут. Если ранее доступная игра исчезла, проверка повторится через 15 секунд. Ключ хранится только в памяти. После перезапуска или смены профиля введите его заново.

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
2. Скачайте и распакуйте [SteamGameCollector-v4.2.3.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.3/SteamGameCollector-v4.2.3.zip).
3. Запустите `start.bat`. При первом запуске необходимые пакеты установятся в отдельное окружение.

</details>

### Конфиденциальность

Программа не сохраняет ваш ключ Steam API. Профиль, настройки и последние загруженные данные хранятся на вашем компьютере. Игры и DLC можно добавить в библиотеку через магазин Steam.

[Подробное руководство на русском языке](README_ru.txt) · [Все выпуски](https://github.com/Climatic285/Steam-Game-Collector/releases)

Программа Steam Game Collector разработана с помощью искусственного интеллекта (AI). Это независимое неофициальное приложение, не связанное с Valve.
