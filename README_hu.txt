GYORS KEZDÉS
1. Indítsd el a start.bat fájlt.
2. Kattints a Keresés gombra (kulcs nélkül is működik).
3. A saját játékok jelöléséhez add meg a profilodat és az API-kulcsot.

Mappák: app = program, data = mentett adatok, tools = kiadáskészítés.

﻿Steam Game Collector 4.0

Indítás: start.bat (Python 3.10+ szükséges).
Írd be a profilodat és az API-kulcsot, majd kattints a Keresés gombra.
A kulcs nem kerül lemezre.

Színek: zöld = ingyenes, sárga = fizetős, lila = DLC.
Az árak óránként frissülnek, amíg a program fut.
Fizetős játékokból és DLC-kből csak az akciósak látszanak (keresésenként kb. 1000).
Ingyenes DLC-kből is legfeljebb kb. 1000.

Új nyelv: másold a lang/en.json fájlt (pl. lang/de.json) és fordítsd le.

RAKTÁR FÜL
A profilt a Játékok fülön add meg (API-kulcs nem kell), a raktár legyen nyilvános.
Válassz játékot, majd Frissítés. Automatikus újratöltés: 5 percenként.
Árak: Steam Community Market, EUR (legalacsonyabb ajánlat, ennek hiányában medián).
A Steam korlátozása miatt kb. 3,5 mp-enként egy ár frissül: kb. 17 tárgyfajtáig
percenkénti, nagyobb raktárnál ritkább a frissítés. Az érték csak az árazott darabokat tartalmazza.
Oszlopfejre kattintva rendezhetsz, dupla kattintás megnyitja a piaci oldalt.

INDULÁS
A játéklista és a raktár (a mentett profillal) magától betöltődik. Az adatok helyben
mentődnek (API-kulcs nem), így a következő indításkor azonnal látszanak, és a háttérben
frissülnek. A saját könyvtár újraellenőrzéséhez továbbra is kulcsos Keresés kell.

TÖBB FORRÁS
A program minden támogatott játék raktárát lekéri, a listában csak a nem üresek látszanak.
Árak: Skinport (5 percenként), CS2-nél kiegészítve Market.CSGO, ami hiányzik: Steam.
A Forrás oszlop mutatja az eredetet; az összérték vegyes forrású lehet.

VÁSÁROK ÉS NYELVEK
Aktív szezonális vásárkor külön fül jelenik meg a lekért akciókkal (kb. 1000 játék + DLC).
Az időpontok a sales.py fájlban vannak; új vásárnál ott kell bővíteni.
Nyelvek: magyar, angol, német, francia, spanyol, olasz, lengyel, orosz, egyszerűsített és hagyományos kínai,
japán, portugál, brazil portugál, török, koreai, holland, cseh, szlovák, ukrán.

DLC-K
Az alapjáték neve a háttérben, fokozatosan jelenik meg a DLC neve mellett (↳).
Névre szűréskor vagy a DLC-szűrőnél a játék és a DLC-i egymás alá kerülnek.

FRISSÍTÉS GITHUBON KERESZTÜL
1. update_config.json: add meg az owner és repo értéket (nyilvános tár).
2. Új kiadás: version.py és release_notes.md módosítása, commit, majd
   git tag v4.1.0 && git push origin v4.1.0  (a GitHub Actions elkészíti a kiadást).
A beállítások, a gyorsítótárak, az update_config.json és a README_hu.txt megmaradnak.
