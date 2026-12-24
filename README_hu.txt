Steam Game Collector 4.2.2

GYORS KEZDÉS
1. Windows x64 rendszeren indítsd el a SteamGameCollector-v4.2.2.exe fájlt.
   A ZIP-es változathoz telepítsd a Python 3.10-es vagy újabb verzióját,
   csomagold ki a ZIP-et, és indítsd el a start.bat fájlt.
2. A játékok kereséséhez nem kell API-kulcs.
3. A saját játékok megjelöléséhez add meg a profilodat és a Steam API-kulcsodat,
   majd kattints a Keresés gombra. A program a kulcsot nem menti el.

Színek: zöld = ingyenes, sárga = fizetős, lila = DLC.
Az Állapot oszlopban a zöld keret azt jelenti, hogy a játék szerepel a Steam által visszaadott könyvtárban. A piros keret azt jelenti, hogy nem szerepel benne. A kérdőjel ellenőrizetlen állapotot jelöl. Egyes DLC-k és ingyenes játékok hiányozhatnak a Steam listájáról.
Az árak óránként frissülnek, amíg a program fut.
Fizetős játékokból és DLC-kből csak az akciósak látszanak (keresésenként kb. 1000).
Ingyenes DLC-kből is legfeljebb kb. 1000.

Új nyelv: másold az app/lang/en.json fájlt (pl. app/lang/de.json) és fordítsd le.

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
A vásárok időpontjait az app/sales.py fájl tartalmazza.
Nyelvek: magyar, angol, német, francia, spanyol, olasz, lengyel, orosz, egyszerűsített és hagyományos kínai,
japán, portugál, brazil portugál, török, koreai, holland, cseh, szlovák, ukrán.

DLC-K
Ingyenes DLC esetén az eredeti ár helyén „-” látszik, ha nincs megadva korábbi ár.
Az alapjáték neve a háttérben, fokozatosan jelenik meg a DLC neve mellett (↳).
Névre szűréskor vagy a DLC-szűrőnél a játék és a DLC-i egymás alá kerülnek.

FRISSÍTÉS GITHUBRÓL
A Beállítások fülön kézzel is kereshetsz új verziót.
A v4.2.2 az utolsó külön letöltendő EXE. Ezt az indítót tartsd meg. Ha elérhető új verzió, kattints a Frissítés és újraindítás gombra. A program ellenőrzi a csomagot, és az új verzió sikeres indulása után bezárja a régit.
Az EXE gyorsítótára a %LOCALAPPDATA%\SteamGameCollector\data mappában van.
A Python-változat a ZIP-ből frissül, és a program melletti data mappát használja.
