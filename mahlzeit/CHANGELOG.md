# Changelog

## 1.12.0
- Desktop-Version: `desktop/start.py` (bzw. die Startdateien für Windows und Mac) startet die App lokal unter http://localhost:8765, mit eigenen Daten in `desktop/daten/`. Optional mit Home-Assistant-Token für KI und Einkaufsliste; Samstags-Versand bleibt dort aus.
- Web-App-Manifest und App-Symbol: Lässt sich in Chrome/Edge als App-Fenster installieren.
- Server: Adresse per `HOST`, Token auch per `HA_TOKEN`, Zeitzone fällt ohne tzdata auf die Rechnerzeit zurück.

## 1.11.0
- Einkaufsliste für den Samstagseinkauf deckt Samstag und Sonntag der laufenden Woche plus Montag bis Mittwoch der neuen Planwoche ab; Donnerstag und Freitag kommen auf keine Liste (frisch unter der Woche). Gilt im Einkauf-Tab, beim Knopf „In HA-Einkaufsliste“ und beim Samstags-Versand.
- Samstags-Push listet den Plan von Samstag bis Mittwoch.

## 1.10.0
- Neue Auswahl „Eigenes eintippen …“ pro Tag: freier Text (z. B. Reste, Pizza bestellen) gilt nur für diesen einen Tag, wird nicht als Rezept gespeichert, fester Abend entfällt, keine Zutaten auf der Einkaufsliste; erscheint so auch im Samstags-Push.

## 1.9.1
- Neue Auswahl „Kein Abendessen geplant“ pro Tag: Abend gilt als erledigt, wird von „Leere Abende füllen“ übersprungen, fester Abend entfällt, keine Zutaten auf der Einkaufsliste.

## 1.9.0
- Rezept aus Link: Webseite wird in Home Assistant geladen (schema.org-Rezeptdaten bevorzugt), die KI übernimmt Zutaten und Zubereitung auf eine Portion umgerechnet; Link bleibt als Quelle am Rezept.
- Lokale Netzwerkadressen sind beim Laden von Links gesperrt.

## 1.8.0
- Rezepte und Wünsche zusammengelegt: Rezepte als Kacheln mit „Wünschen“-Knopf, gewünschte zuerst, Suche nach Name, Zutat und Schlagwort.
- Wünsche ohne Rezept als eigene Kacheln mit „Rezept per KI“; KI-Ideen als Kacheln.

## 1.7.1
- Auswahl „Kinderportion“ aus der Wochenansicht entfernt; der Wert steht nur noch in der App-Konfiguration.

## 1.7.0
- Neues Design: kompakte Wochenansicht (eine Zeile pro Tag, Tippen klappt auf), Punkte-Streifen Mo–So im festen Kopf.
- Anwesenheit als Kreise mit Initialen, getrennt von der Abstimmung.
- Feste Leiste unten mit Zählern (Abstimmungen, offene Einkäufe, Wünsche).
- Einkaufsliste nach Supermarkt-Bereichen sortiert, auch beim Kopieren.

## 1.6.0
- Rezept-Editor: Chat „Mit KI anpassen“ – Änderungswünsche eintippen, die KI passt Zutaten und Zubereitung im Formular an.

## 1.5.0
- Rezept-Editor: „Mit KI ausfüllen“ – Titel eingeben, Schlagwörter, Zutaten und Zubereitung werden ergänzt.

## 1.4.3
- KI-Rezepte: Zutaten ohne Fleisch werden immer für alle gerechnet; Einheit „Prise“.

## 1.4.2
- Abstimmung lässt sich einklappen; nach der eigenen Stimme ist sie eingeklappt und zeigt nur, was vorne liegt und wer fehlt.

## 1.4.1
- Abstimmung enthält nur noch ausgewählte Gerichte (Wünsche für den Tag, von Hand hinzugefügte), keine automatischen Vorschläge mehr.

## 1.4.0
- Samstag 9:00: Einkaufsliste automatisch in die To-do-Liste (ohne Doppelte) und Push mit dem Wochenplan.

## 1.3.0
- Abstimmungen laufen bis Samstag 9:00 vor der Planwoche; danach entscheidet die App automatisch (meiste Stimmen, bei Gleichstand Wünsche zuerst).

## 1.2.0
- Abstimmung pro Abend: jeder am Tisch tippt sein Lieblingsgericht an, dann „Entscheiden“ (Gleichstand: Wünsche zuerst, sonst Zufall).
- Wünsche können für einen bestimmten Tag abgegeben werden und landen dort in der Abstimmung.

## 1.1.0
- Feste Abende (z. B. Abendbrot am Donnerstag, wenn alle da sind; Döner-Dienstag einmal im Monat).

## 1.0.1
- Zugriff auf Home Assistant (Einkaufsliste, KI) repariert.

## 1.0.0
- Erste Version: Wochenplan mit Anwesenheitsmuster, vegetarische Regeln, Rezepte, Einkaufsliste mit Übernahme in eine To-do-Liste, Wünsche, optionale KI-Ideen.
