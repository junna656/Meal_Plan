# Changelog

## 1.21.1
- „Rezept aus Link übernehmen“: Blockiert eine Seite den automatischen Abruf (Fehler 401/403/429/503), erscheint statt „Fehler 401“ ein verständlicher Hinweis, und das Feld „Rezepttext einfügen“ öffnet sich direkt.

## 1.21.0
- Rezept aus Screenshots: Im Rezeptformular unter „Rezepttext oder Screenshots einfügen“ bis zu 6 Bilder wählen (z. B. Zutatenliste aus einem Instagram-Video), optional zusammen mit Text. Die KI liest Zutaten, Mengen und Schritte ab.
- Neue Einstellung „OpenRouter-Modell für Screenshots“ für ein Modell, das Bilder lesen kann (z. B. google/gemini-2.5-flash). Leer bleibt das normale Modell in Gebrauch.

## 1.20.0
- Instagram-Links bei „Rezept aus Link übernehmen“: Die Bildunterschrift des Beitrags wird abgerufen und von der KI als Rezept übernommen. Klappt nur, wenn das Rezept in der Beschreibung steht und Instagram den Text herausgibt.
- Neues Feld „Rezepttext einfügen“ im Rezeptformular: kopierten Text (Instagram, TikTok, WhatsApp, …) einfügen, die KI macht daraus ein Rezept für eine Portion. Der Link oben wird als Quelle gespeichert.
- Andere Seiten ohne Rezeptdaten: Die Seitenbeschreibung wird mitgelesen; schlägt der Abruf fehl, öffnet sich das Textfeld.

## 1.19.0
- Woche: Ein geplantes Gericht antippen öffnet direkt das Rezept zum Kochen, mit den Mengen für die Leute, die an diesem Abend mitessen (umschaltbar auf 1 Portion). Umplanen über den Stift rechts.

## 1.18.0
- Rezept antippen öffnet erst eine Leseansicht: Zutaten, Zubereitung, Schlagwörter, Kochstatistik und Link zum Original. Bearbeiten nur über den Knopf „Bearbeiten“.
- Mengen umschaltbar zwischen „1 Portion“ und „Alle“ (alle Personen am Tisch, Kinderportion eingerechnet, Fleisch nur für die Fleischesser); die Wahl bleibt auf dem Gerät gespeichert.

## 1.17.0
- Rezepte als kompakte Liste statt großer Kacheln: Name, vegetarisch/Fleisch, Schlagwörter und wie oft gekocht in einer Zeile; Herz zum Wünschen.
- Filter-Chips über der Liste: Vegetarisch, Fleisch, Gewünscht, Nie gekocht und alle Schlagwörter (mit Anzahl).
- Sortieren nach Name, am häufigsten gekocht, lange nicht gekocht oder neu dazu; bei A–Z mit Buchstaben-Überschriften. Filter und Sortierung bleiben auf dem Gerät gespeichert.
- Neu: Zähler pro Rezept („5× gekocht · zuletzt vor 3 Wochen · geplant Do“), auch im Rezept-Fenster. Gezählt werden vergangene Abende aus allen gespeicherten Wochenplänen, also auch rückwirkend; feste Abende mit gleichnamigem Rezept zählen mit, Umplanen verfälscht nichts.
- „Vorschlag“ und „Leere Abende füllen“ bevorzugen Rezepte, die lange nicht gekocht wurden (weiter mit Zufall; Wünsche bleiben vorne). Rezepte, die schon für einen späteren Abend geplant sind, werden nicht nochmal vorgeschlagen.
- Behoben: Feste Abende wurden vom Server (Samstags-Push, Einkaufsliste in HA) nicht erkannt, wenn `tag`/`wenn` als Liste eingetragen waren.

## 1.16.0
- Einkaufsliste ist nicht mehr an die Planwoche gebunden: eine durchgehende Liste, egal welche Woche angezeigt wird.
- Zeitraum nach Wochentag: Samstag und Sonntag bis zum nächsten Mittwoch, Montag bis Freitag bis zum Freitag (Gerichte für Do und Fr kommen ab Montag dazu). Offenes bleibt stehen.
- Abgehakt wird je Abend: Gekauftes verschwindet, sobald der Abend vorbei ist; kommt später ein Gericht mit derselben Zutat dazu, erscheint nur die neue Menge offen.
- Eigene Einträge bleiben bis zum Abhaken und verschwinden am Tag danach.
- Haken und offene eigene Einträge aus den bisherigen Wochenlisten werden übernommen.

## 1.15.0
- Eigene Dinge hinzufügen: Eingabefeld oben im Einkauf, mehrere auf einmal mit Komma („Milch, 2 Brot“), doppelte offene Einträge werden ignoriert.
- Eigene Einträge erscheinen im passenden Supermarkt-Bereich (markiert mit „eigenes“, ✕ zum Löschen), auch beim Kopieren der Liste.

## 1.14.0
- Einkauf direkt in der App: Fortschrittsbalken („12 von 30 erledigt“), Abgehaktes rutscht in einen einklappbaren Bereich „Erledigt“ unten, größere Zeilen zum Antippen, Bildschirm bleibt im Einkauf-Tab an (wo der Browser das erlaubt).
- Gleiche Zutaten werden zusammengefasst, auch bei Einzahl/Mehrzahl oder anderer Schreibweise (z. B. Zwiebel/Zwiebeln); EL und TL werden zusammengerechnet, andere Einheiten stehen in einer Zeile („200 g + 2 EL“). Bereits gesetzte Haken der laufenden Woche müssen einmal neu gesetzt werden.
- Samstags-Push nennt die Zahl der offenen Dinge und öffnet beim Antippen den Einkauf-Tab.

## 1.13.1
- KI-Vorgaben ohne „kinderfreundlich“.

## 1.13.0
- Neue Option `ki_hinweis`: freier Text über die Familie (z. B. Alter der Kinder, Vorlieben), der bei Rezept-Ideen, Rezepten zu Wünschen und dem Ausfüllen per KI mitgegeben wird.

## 1.12.0
- KI läuft jetzt direkt über OpenRouter statt über eine `ai_task`-Entität von Home Assistant. Neue Optionen: `openrouter_key` (API-Schlüssel) und `openrouter_modell` (z. B. `qwen/qwen3.8-27b`). Die Option `ki_entity` entfällt.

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
