# Mahlzeit-Planer auf dem Desktop

Dieselbe App wie in Home Assistant, nur lokal auf deinem Rechner. Die Daten liegen in `desktop/daten/`
und sind **getrennt** von der Home-Assistant-App. Du kannst also gefahrlos ausprobieren.

## Starten

Voraussetzung: Python 3.9 oder neuer (https://www.python.org/downloads/, unter Windows beim Installieren „Add python.exe to PATH“ anhaken).

- **Windows:** Doppelklick auf `Mahlzeit starten (Windows).bat`
- **Mac:** Doppelklick auf `Mahlzeit starten (Mac).command`. Beim ersten Mal ggf. Rechtsklick → Öffnen.
- **Linux / Terminal:** `python3 desktop/start.py`

Der Browser öffnet `http://localhost:8765`. Das Terminalfenster muss offen bleiben, solange die App läuft.

## Als App-Fenster auf den Desktop

In Chrome oder Edge in der Adresszeile auf das Installieren-Symbol klicken (oder ⋮ → „Streamen, speichern und teilen“ →
„Seite als App installieren“). Danach hast du ein eigenes Fenster und ein Symbol auf dem Desktop bzw. im Startmenü/Dock.
Das Startskript muss vorher laufen.

## Einstellungen

Beim ersten Start wird `daten/options.json` angelegt, mit denselben Feldern wie in der Home-Assistant-Konfiguration
(`personen`, `tage`, `feste_abende`, `kinderportion`). Nach Änderungen neu starten.

Optional für KI-Rezepte und „In HA-Einkaufsliste“:

- `ha_url`: z. B. `http://homeassistant.local:8123`
- `ha_token`: langlebiges Zugriffstoken (in Home Assistant: Profil → Sicherheit → Langlebige Zugriffstoken)
- `ki_entity`, `einkaufsliste`: wie in der HA-App
- `ich`: dein Name aus der Personenliste (für Wünsche und Abstimmungen)

Samstags-Versand und Push bleiben bewusst aus, die macht weiterhin die Home-Assistant-App.
