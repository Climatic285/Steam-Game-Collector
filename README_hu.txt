Steam Game Collector 4.2.3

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
Az alaplista az akciós játékok, az akciós DLC-k és az ingyenes DLC-k első 10-10 oldalát tartalmazza.

CÉLZOTT KERESÉS
A „Név, Steam-link vagy AppID” mező gépelés közben a helyi listát szűri.
Írd be például a Total War Empire nevet, a 10500 azonosítót vagy az áruházi linket.
Enterrel vagy a „Keresés a Steamen” gombbal az alaplistán kívül is kereshetsz.
A név szerinti keresés a Steam első 25 találatát ellenőrzi. DLC-hez válaszd a DLC szűrőt.
Az Esc törli a keresést. Ha egy tétel rejtve marad, válaszd az Összes szűrőt.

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
frissülnek. A kulcsot minden indítás vagy profilváltás után egyszer add meg.
Kereséskor és ötpercenként automatikusan frissül a könyvtár. A kulcs csak a memóriában marad.
Ha egy meglévő játék eltűnik a listából, 15 másodperc múlva újabb ellenőrzés indul.
Hiányos válasznál a korábbi pozitív jelölések megmaradnak. A többi állapot ilyenkor kérdőjel.

TÖBB FORRÁS
A program minden támogatott játék raktárát lekéri, a listában csak a nem üresek látszanak.
Árak: Skinport (5 percenként), CS2-nél kiegészítve Market.CSGO, ami hiányzik: Steam.
A Forrás oszlop mutatja az eredetet; az összérték vegyes forrású lehet.

VÁSÁROK ÉS NYELVEK
Vásárkor a külön fülön a név, kedvezmény, ár és eredeti ár fejléce rendez. Újabb kattintással megfordíthatod a sorrendet.
A vásárok időpontjait az app/sales.py fájl tartalmazza.
Nyelvek: magyar, angol, német, francia, spanyol, olasz, lengyel, orosz, egyszerűsített és hagyományos kínai,
japán, portugál, brazil portugál, török, koreai, holland, cseh, szlovák, ukrán.

DLC-K
Ingyenes DLC esetén az eredeti ár helyén „-” látszik, ha nincs megadva korábbi ár.
Az alapjáték neve a háttérben, fokozatosan jelenik meg a DLC neve mellett (↳).
A név szerinti keresés a legpontosabb egyezéseket teszi előre.

BETÖLTÉS ÉS RENDEZÉS
Induláskor rögtön megjelenik a mentett lista. A háttérben a program oldalanként
legfeljebb 100 játékot kér le, és a beérkező sorokat növekvő AppID szerint illeszti be.
Az AppID oszlopfejre kattintva megfordíthatod a sorrendet. A számláló jobb alul látható.
A közvetlen keresés elsőbbséget kap a következő oldal lekérésével szemben.

FRISSÍTÉS GITHUBRÓL
A Beállítások fülön kézzel is kereshetsz új verziót.
A v4.2.2 az utolsó külön letöltendő EXE. Ezt az indítót tartsd meg. Ha elérhető új verzió, kattints a Frissítés és újraindítás gombra. A program ellenőrzi a csomagot, és az új verzió sikeres indulása után bezárja a régit.
Az EXE gyorsítótára a %LOCALAPPDATA%\SteamGameCollector\data mappában van.
A Python-változat a ZIP-ből frissül, és a program melletti data mappát használja.
