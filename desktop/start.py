"""Mahlzeit-Planer als Desktop-Web-App: startet den Server lokal und öffnet den Browser.

Braucht nur Python 3.9 oder neuer. Daten und Einstellungen liegen in ./daten (getrennt von Home Assistant).
"""
import json
import os
import runpy
import socket
import sys
import threading
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER = HERE.parent / "mahlzeit" / "app" / "server.py"
DATA = HERE / "daten"
OPTIONS = DATA / "options.json"

DEFAULTS = {
    "personen": [{"name": "Erwachsene/r 1", "kind": False, "vegetarisch": False, "muster": "immer"}],
    "tage": "mo,di,mi,do",
    "feste_abende": [],
    "kinderportion": 0.6,
    # Optional: Verbindung zu Home Assistant für KI und Einkaufsliste
    "ha_url": "",          # z. B. http://homeassistant.local:8123
    "ha_token": "",        # langlebiges Zugriffstoken (HA-Profil → Sicherheit)
    "einkaufsliste": "",   # z. B. todo.einkaufsliste
    "ki_entity": "",       # z. B. ai_task.claude
    "ich": "",             # dein Name aus der Personenliste
    "port": 8765,
}


def free_port(port):
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", port))
            return port
        except OSError:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]


def main():
    if sys.version_info < (3, 9):
        sys.exit("Bitte Python 3.9 oder neuer installieren: https://www.python.org/downloads/")
    if not SERVER.exists():
        sys.exit(f"Server nicht gefunden: {SERVER}")
    DATA.mkdir(exist_ok=True)
    if not OPTIONS.exists():
        OPTIONS.write_text(json.dumps(DEFAULTS, ensure_ascii=False, indent=2), "utf-8")
        print(f"Einstellungen angelegt: {OPTIONS}")
    try:
        o = json.loads(OPTIONS.read_text("utf-8"))
    except Exception as e:
        sys.exit(f"{OPTIONS} ist kein gültiges JSON: {e}")
    # Der Samstags-Versand bleibt der Home-Assistant-App vorbehalten, sonst kämen Push und Einträge doppelt.
    if o.get("samstag_versand") or o.get("benachrichtigen"):
        o["samstag_versand"], o["benachrichtigen"] = False, []
        OPTIONS.write_text(json.dumps(o, ensure_ascii=False, indent=2), "utf-8")

    port = free_port(int(o.get("port") or 8765))
    os.environ.update({"DATA_DIR": str(DATA), "PORT": str(port), "HOST": "127.0.0.1",
                       "MAHLZEIT_USER": str(o.get("ich") or "")})
    os.environ.pop("SUPERVISOR_TOKEN", None)
    if o.get("ha_url") and o.get("ha_token"):
        os.environ["CORE_URL"] = str(o["ha_url"]).rstrip("/") + "/api"
        os.environ["HA_TOKEN"] = str(o["ha_token"])

    url = f"http://localhost:{port}/"
    print(f"\nMahlzeit-Planer: {url}\nZum Beenden dieses Fenster schließen oder Strg+C drücken.\n", flush=True)
    if "--kein-browser" not in sys.argv:
        threading.Timer(1.0, webbrowser.open, [url]).start()
    sys.path.insert(0, str(SERVER.parent))
    try:
        runpy.run_path(str(SERVER), run_name="__main__")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
