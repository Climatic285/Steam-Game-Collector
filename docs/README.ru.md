<p align="center"><a href="../README.md">Magyar</a> &nbsp;·&nbsp; <a href="README.en.md">English</a> &nbsp;·&nbsp; <strong>Русский</strong></p>

<p align="center"><img src="collector.svg" width="72" alt=""></p>
<h1 align="center">Steam Game Collector</h1>

<p align="center">Находите бесплатные игры и DLC в Steam, следите за распродажами и оценивайте стоимость инвентаря.</p>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.1/SteamGameCollector-v4.2.1.exe"><strong>↓ Скачать для Windows (.exe)</strong></a><br>
  <sub>v4.2.1 &nbsp;·&nbsp; Windows x64 &nbsp;·&nbsp; Python уже включён</sub>
</p>

<p align="center">
  <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.1/SteamGameCollector-v4.2.1.zip">Версия на Python (.zip)</a> &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Steam-Game-Collector/releases/tag/v4.2.1">Описание выпуска и контрольные суммы</a>
</p>

<p align="center">
  <a href="https://ko-fi.com/climatic285" title="Ko-fi · Climatic285"><img src="support.svg" alt="Support" width="124" height="36"></a>
</p>

## Первый запуск

1. Запустите [SteamGameCollector-v4.2.1.exe](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.1/SteamGameCollector-v4.2.1.exe). Установка не требуется.
2. Дождитесь загрузки списка игр. Поля профиля и ключа Steam API можно оставить пустыми.
3. Введите название в поле **Фильтр по названию** или выберите **Бесплатные**. Дважды щёлкните по игре, чтобы открыть её страницу в магазине Steam.

![Вкладка «Игры» с фильтром по названию, ценами и статусом игр в библиотеке](games-ru.png)

*Пример с вымышленными играми и ценами. Зелёным отмечены бесплатные игры, жёлтым — платные игры со скидкой, фиолетовым — DLC.*

**Статус** · Зелёная рамка **Есть** означает, что игра входит в список библиотеки, полученный от Steam. Красная рамка **Нет** означает, что игры нет в этом списке. Знак **?** означает, что статус не проверен. Некоторые DLC и бесплатные игры могут отсутствовать в списке, даже если они у вас есть.

## Когда нужен ключ API?

| Что вы хотите посмотреть? | Что для этого нужно? |
| --- | --- |
| Бесплатные игры, DLC и сезонные скидки | Достаточно подключения к интернету. Во время сезонной распродажи скидки появятся на отдельной вкладке. |
| Какие игры уже есть в библиотеке | Укажите URL профиля или SteamID64 и ключ Steam API, затем нажмите **Поиск**. |
| Стоимость инвентаря | Укажите профиль, откройте вкладку **Инвентарь** и нажмите **Обновить**. Инвентарь должен быть общедоступным. |

Примерная стоимость инвентаря рассчитывается в евро по ценам Skinport, Market.CSGO и Steam. В общую сумму входят только предметы с известной ценой.

## Полезные настройки

- **Сортировка и экспорт** — Нажмите на заголовок столбца для сортировки. Кнопка **Сохранить в файл** позволяет создать файл Excel или CSV.
- **Язык и оформление** — На вкладке **Настройки** можно выбрать один из 19 языков и переключиться между светлой и тёмной темами.
- **Обновления** — Программа проверяет наличие новых версий на GitHub. Сохраните новый EXE под другим именем. После проверки файла закройте текущую версию и запустите новую.

<details>
<summary><strong>Запуск версии на Python</strong></summary>

1. Установите [Python](https://www.python.org/downloads/windows/) 3.10 или новее.
2. Скачайте и распакуйте [SteamGameCollector-v4.2.1.zip](https://github.com/Climatic285/Steam-Game-Collector/releases/download/v4.2.1/SteamGameCollector-v4.2.1.zip).
3. Запустите `start.bat`. При первом запуске необходимые пакеты установятся в отдельное окружение.

</details>

## Конфиденциальность

Программа не сохраняет ваш ключ Steam API. Профиль, настройки и последние загруженные данные хранятся на вашем компьютере. Игры и DLC можно добавить в библиотеку через магазин Steam.

[Подробное руководство на русском языке](../README_ru.txt) · [Все выпуски](https://github.com/Climatic285/Steam-Game-Collector/releases)

---

Программа Steam Game Collector разработана с помощью искусственного интеллекта (AI). Это независимое неофициальное приложение, не связанное с Valve.
