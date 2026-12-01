"""Mahlzeit-Planer: kleiner Server für die Home-Assistant-App (nur Python-Standardbibliothek).

Speichert alle Daten als JSON-Dokumente in /data/store.json und liefert die Weboberfläche über Ingress aus.
"""
import html as htmllib
import ipaddress
import json
import math
import socket
import os
import random
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import re
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

DATA = Path(os.environ.get("DATA_DIR", "/data"))
WWW = Path(__file__).parent / "www"
STORE = DATA / "store.json"
OPTIONS = DATA / "options.json"
SEED = Path(__file__).parent / "seed.json"
PORT = int(os.environ.get("PORT", "8099"))
TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")
if not TOKEN:
    try:  # s6-overlay legt die Container-Umgebung hier ab
        TOKEN = Path("/run/s6/container_environment/SUPERVISOR_TOKEN").read_text().strip()
    except Exception:
        TOKEN = ""
CORE = os.environ.get("CORE_URL", "http://supervisor/core/api")
PATH_RE = re.compile(r"^(recipes|wishes|plans|shop|settings)/[A-Za-z0-9_\-.:@+~]{1,120}$")
MAX_BODY = 8 * 1024 * 1024

lock = threading.Lock()
try:
    TZ = ZoneInfo(os.environ.get("TZ") or "Europe/Berlin")
except Exception:
    TZ = ZoneInfo("Europe/Berlin")


def deadline(week_id):
    """Samstag 9:00 vor der Planwoche."""
    y, w = week_id.split("-W")
    monday = date.fromisocalendar(int(y), int(w), 1)
    sat = monday - timedelta(days=2)
    return datetime(sat.year, sat.month, sat.day, 9, 0, tzinfo=TZ)


def decide_due():
    """Entscheidet alle Abstimmungen, deren Frist abgelaufen ist."""
    now = datetime.now(TZ)
    changed = False
    with lock:
        docs = state["docs"]
        open_wishes = {p: d for p, d in docs.items() if p.startswith("wishes/") and not d.get("done")}
        wished = {d.get("r") for d in open_wishes.values() if d.get("r")}
        for path, plan in list(docs.items()):
            m = re.fullmatch(r"plans/(\d{4}-W\d{2})", path)
            if not m or deadline(m.group(1)) > now:
                continue
            for k, day in (plan.get("days") or {}).items():
                cands = (day or {}).get("cands") or []
                if not cands:
                    if (day or {}).get("voting"):
                        day["voting"] = None
                        changed = True
                    continue
                votes = day.get("votes") or {}
                n = {c: 0 for c in cands}
                for c in votes.values():
                    if c in n:
                        n[c] += 1
                top = max(n.values())
                tied = [c for c in cands if n[c] == top]
                tied = [c for c in tied if c in wished] or tied
                winner = random.choice(tied)
                day.update({"r": winner, "cands": None, "votes": None, "voting": None, "auto": True})
                for wp, wd in open_wishes.items():
                    if wd.get("r") == winner and not wd.get("done"):
                        wd.update({"done": True, "week": m.group(1)})
                print(f"Abstimmung {m.group(1)} {k} entschieden: {winner} ({top} Stimmen)", flush=True)
                changed = True
        if changed:
            state["rev"] += 1
            save_store(state)


DAYNAMES = {"mo": "Mo", "di": "Di", "mi": "Mi", "do": "Do", "fr": "Fr", "sa": "Sa", "so": "So"}
ORDER = list(DAYNAMES)


def parse_rules(s):
    s = str(s or "").lower().strip()
    if not s or s == "nie":
        return []
    out = []
    for part in [x.strip() for x in s.split(";") if x.strip()]:
        wk, days = "immer", None
        for t in part.split():
            if t in ("immer", "gerade", "ungerade"):
                wk = t
            else:
                days = [d.strip()[:2] for d in t.split(",") if d.strip()]
        out.append((wk, days))
    return out


def people(o):
    used, res = set(), []
    for p in o.get("personen", []):
        pid = re.sub(r"[^a-z0-9äöüß]+", "-", str(p.get("name") or "p").lower())[:30] or "p"
        while pid in used:
            pid += "-"
        used.add(pid)
        res.append({"id": pid, "n": p.get("name", ""), "kid": bool(p.get("kind")), "veg": bool(p.get("vegetarisch")),
                    "rules": parse_rules(p.get("muster"))})
    return res


def def_att(ppl, k, monday):
    even = monday.isocalendar()[1] % 2 == 0
    return {p["id"]: any((wk == "immer" or (wk == "gerade") == even) and (not days or k in days) for wk, days in p["rules"])
            for p in ppl}


def fixed_for(o, ppl, k, monday, att):
    everyone = bool(ppl) and all(att.get(p["id"]) for p in ppl)
    as_list = lambda v: v if isinstance(v, list) else [v]
    for f in o.get("feste_abende", []):
        if k not in as_list(f.get("tag")) or not f.get("gericht"):
            continue
        wenn = as_list(f.get("wenn") or "immer")
        if "immer" in wenn:
            return f["gericht"]
        if not everyone:
            continue
        if "alle_erster_im_monat" in wenn:
            d = monday + timedelta(days=ORDER.index(k))
            x, first = d - timedelta(days=7), True
            while x.month == d.month:
                m2 = x - timedelta(days=x.weekday())
                a = def_att(ppl, k, m2)
                if all(a.get(p["id"]) for p in ppl):
                    first = False
                    break
                x -= timedelta(days=7)
            if first:
                return f["gericht"]
            continue
        if "alle" in wenn:
            return f["gericht"]
    return None


def num(x):
    s = f"{x:.1f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


def fmt_q(q, u):
    if u in ("g", "ml"):
        v = math.ceil(q / 5) * 5 if q < 50 else math.ceil(q / 10) * 10
        return f"{num(v / 1000)} {'kg' if u == 'g' else 'l'}" if v >= 1000 else f"{v} {u}"
    return f"{num(math.ceil(q - 0.05) if u == 'Stk' else math.ceil(q * 2) / 2)} {u}"


def stem(n):
    """Wie in der Weboberfläche: gleiche Zutaten zusammenfassen."""
    s = re.sub(r"[^a-z0-9äöüß]+", " ", str(n).lower()).strip()
    return "-".join(re.sub(r"(en|n|e|s)$", "", w) if len(w) > 4 else w for w in s.split())


UORDER = ["Stk", "g", "ml", "Pck", "Bund", "EL", "TL"]


def qtxt(qs):
    qs = dict(qs)
    if qs.get("EL") and qs.get("TL"):
        qs["EL"] += qs.pop("TL") / 3
    order = sorted(qs.items(), key=lambda i: UORDER.index(i[0]) if i[0] in UORDER else 99)
    return " + ".join(fmt_q(q, u) for u, q in order)


SHOP_WINDOW = [(-1, "sa"), (-1, "so"), (0, "mo"), (0, "di"), (0, "mi")]  # Samstagseinkauf: Sa+So davor, Mo–Mi der Planwoche


def week_of(monday):
    iy, iw, _ = monday.isocalendar()
    return f"{iy}-W{iw:02d}"


def week_summary(week_id):
    """Plan-Übersicht Sa–Mi und offene Posten der durchgehenden Einkaufsliste für diese Tage
    (wie in der Weboberfläche gerechnet)."""
    o = load_options()
    ppl = people(o)
    y, w = week_id.split("-W")
    monday = date.fromisocalendar(int(y), int(w), 1)
    docs = state["docs"]
    recipes = {p[8:]: d for p, d in docs.items() if p.startswith("recipes/")}
    by_name = {str(d.get("name", "")).lower(): d for d in recipes.values()}
    shop = docs.get("shop/liste") or {}
    bought = shop.get("bought") or {}
    kid = float(o.get("kinderportion") or 0.6)
    tage = [t.strip()[:2] for t in str(o.get("tage", "mo,di,mi,do")).lower().split(",")]
    lines, items = [], {}
    for wk, k in SHOP_WINDOW:
        if k not in tage:
            continue
        m = monday + timedelta(days=7 * wk)
        iso = (m + timedelta(days=ORDER.index(k))).isoformat()
        day = ((docs.get(f"plans/{week_of(m)}") or {}).get("days") or {}).get(k) or {}
        if day.get("off"):
            lines.append(f"{DAYNAMES[k]}: kein Abendessen")
            continue
        if day.get("txt"):
            lines.append(f"{DAYNAMES[k]}: {day['txt']}")
            continue
        att = {**def_att(ppl, k, m), **(day.get("att") or {})}
        r = recipes.get(day.get("r"))
        fx = None if r else fixed_for(o, ppl, k, m, att)
        if not r and fx:
            r = by_name.get(fx.lower())
        lines.append(f"{DAYNAMES[k]}: {fx or (r or {}).get('name') or '–'}")
        if not r:
            continue
        tot = veg = 0.0
        for p in ppl:
            if att.get(p["id"]):
                f = kid if p["kid"] else 1
                tot += f
                veg += f if p["veg"] else 0
        ing = r.get("ing") or []
        has_alt = any(x.get("t") == "veg" for x in ing)
        for x in ing:
            t = x.get("t", "all")
            n = (tot - veg if has_alt else tot) if t == "meat" else veg if t == "veg" else tot
            q = float(x.get("q") or 0) * n
            if q <= 0:
                continue
            key = stem(x.get("n")) or "x"
            if bought.get(f"{iso}|{key}"):
                continue
            e = items.setdefault(key, {"n": str(x.get("n")).strip(), "qs": {}})
            e["qs"][x.get("u")] = e["qs"].get(x.get("u"), 0.0) + q
    todo = [f"{e['n']} ({qtxt(e['qs'])})" for k, e in sorted(items.items(), key=lambda i: str(i[1]['n']).lower())]
    todo += [x.get("t") for x in shop.get("extras") or [] if not x.get("done") and x.get("t")]
    return lines, todo


_usage = {"key": None, "val": {}}


def recipe_usage():
    """Wie oft jedes Rezept gekocht wurde, aus allen gespeicherten Wochenplänen gezählt (Abende bis heute,
    feste Abende mit gleichnamigem Rezept eingeschlossen): {id: {"n": Anzahl, "last": Datum, "next": Datum}}.
    Aufruf nur mit gehaltenem lock."""
    today = datetime.now(TZ).date()
    key = (state["rev"], today, OPTIONS.stat().st_mtime if OPTIONS.exists() else 0)
    if _usage["key"] == key:
        return _usage["val"]
    o = load_options()
    ppl = people(o)
    tage = [t.strip()[:2] for t in str(o.get("tage", "mo,di,mi,do")).lower().split(",")]
    docs = state["docs"]
    ids = {p[8:] for p in docs if p.startswith("recipes/")}
    by_name = {str(d.get("name", "")).strip().lower(): p[8:] for p, d in docs.items() if p.startswith("recipes/")}
    out = {}
    for path, plan in docs.items():
        m = re.fullmatch(r"plans/(\d{4})-W(\d{2})", path)
        if not m:
            continue
        try:
            monday = date.fromisocalendar(int(m.group(1)), int(m.group(2)), 1)
        except ValueError:
            continue
        days = (plan or {}).get("days") or {}
        for k in ORDER:
            day = days.get(k) or {}
            if k not in tage and not day.get("r"):
                continue
            if day.get("off") or day.get("txt"):
                continue
            rid = day.get("r") if day.get("r") in ids else None
            if not rid and not day.get("r"):
                att = {**def_att(ppl, k, monday), **(day.get("att") or {})}
                fx = fixed_for(o, ppl, k, monday, att)
                rid = by_name.get(str(fx or "").strip().lower())
            if not rid:
                continue
            iso = (monday + timedelta(days=ORDER.index(k))).isoformat()
            e = out.setdefault(rid, {"n": 0, "last": None, "next": None})
            if iso <= today.isoformat():
                e["n"] += 1
                e["last"] = max(e["last"] or "", iso)
            elif not e["next"] or iso < e["next"]:
                e["next"] = iso
    _usage.update(key=key, val=out)
    return out


def add_todo(entity, items):
    """Fügt Einträge hinzu, die nicht schon offen auf der Liste stehen."""
    have = set()
    try:
        res = core("POST", "/services/todo/get_items?return_response", {"entity_id": entity, "status": "needs_action"})
        for v in ((res or {}).get("service_response") or {}).values():
            have |= {str(i.get("summary", "")).strip().lower() for i in v.get("items", [])}
    except Exception as e:
        print("Einkaufsliste nicht lesbar:", e, flush=True)
    added = 0
    for item in items:
        if item.strip().lower() in have:
            continue
        core("POST", "/services/todo/add_item", {"entity_id": entity, "item": item})
        have.add(item.strip().lower())
        added += 1
    return added


def saturday_send():
    """Samstag nach der Frist: Einkaufsliste nach HA und Push mit dem Plan, einmal pro Woche."""
    o = load_options()
    if not o.get("samstag_versand", True) or not TOKEN:
        return
    now = datetime.now(TZ)
    nxt = (now + timedelta(days=7 - now.weekday())).date()  # nächster Montag
    week_id = week_of(nxt)
    dl = deadline(week_id)
    if not (dl <= now < dl + timedelta(hours=12)):
        return
    with lock:
        sent = (state["docs"].get("settings/versand") or {}).get("weeks", [])
        if week_id in sent:
            return
        lines, todo = week_summary(week_id)
        state["docs"]["settings/versand"] = {"weeks": (sent + [week_id])[-10:]}
        state["rev"] += 1
        save_store(state)
    added = 0
    if o.get("einkaufsliste") and todo:
        try:
            added = add_todo(o["einkaufsliste"], todo)
        except Exception as e:
            print("Einkaufsliste fehlgeschlagen:", e, flush=True)
    panel = ("/" + os.environ.get("HOSTNAME", "").replace("-", "_") if os.environ.get("HOSTNAME") else "") + "/einkauf"
    msg = "Plan Sa bis Mi:\n" + "\n".join(lines) + (
        f"\n{added} Dinge auf der HA-Einkaufsliste." if added else
        f"\n{len(todo)} Dinge im Einkauf – antippen öffnet die Liste." if todo else "")
    for svc in o.get("benachrichtigen", []):
        svc = str(svc).removeprefix("notify.")
        try:
            core("POST", f"/services/notify/{svc}", {"title": f"Essensplan KW {week_id[-2:]} steht", "message": msg,
                                                    "data": {"url": panel, "clickAction": panel}})
        except Exception as e:
            print(f"Push an {svc} fehlgeschlagen:", e, flush=True)
    print(f"Samstags-Versand {week_id}: {added} Einträge, Push an {len(o.get('benachrichtigen', []))}", flush=True)


def scheduler():
    while True:
        try:
            decide_due()
            saturday_send()
        except Exception as e:
            print("Fehler beim Entscheiden:", e, flush=True)
        time.sleep(60)


def load_options():
    try:
        return json.loads(OPTIONS.read_text("utf-8"))
    except Exception:
        return {}


def load_store():
    if STORE.exists():
        try:
            return json.loads(STORE.read_text("utf-8"))
        except Exception:
            STORE.rename(STORE.with_suffix(".broken.json"))
    store = {"rev": 1, "docs": {}}
    try:
        for path, doc in json.loads(SEED.read_text("utf-8")).items():
            store["docs"][path] = doc
    except Exception:
        pass
    return store


def save_store(store):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = STORE.with_suffix(".tmp")
    tmp.write_text(json.dumps(store, ensure_ascii=False), "utf-8")
    tmp.replace(STORE)


state = load_store()
save_store(state)


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_DEFAULT_MODEL = "qwen/qwen3.8-27b"


IMG_RE = re.compile(r"data:image/(?:jpeg|png|webp);base64,[A-Za-z0-9+/=]+")


def openrouter(o, prompt, images=None):
    """Schickt einen Prompt (optional mit Bildern als data-URLs) an OpenRouter und gibt die Textantwort zurück."""
    key = str(o.get("openrouter_key") or "").strip()
    if not key:
        raise RuntimeError("Kein OpenRouter-Schlüssel eingestellt")
    model = str(o.get("openrouter_modell") or "").strip() or OPENROUTER_DEFAULT_MODEL
    content = prompt
    if images:
        model = str(o.get("openrouter_bildmodell") or "").strip() or model
        content = [{"type": "text", "text": prompt}] + [
            {"type": "image_url", "image_url": {"url": img}} for img in images]
    req = urllib.request.Request(
        OPENROUTER_URL,
        data=json.dumps({"model": model, "messages": [{"role": "user", "content": content}]}).encode(),
        method="POST",
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                 "HTTP-Referer": "https://github.com/junna656/meal_plan", "X-Title": "Mahlzeit-Planer"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            res = json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("error", {}).get("message") or str(e)
        except Exception:
            msg = str(e)
        if images and re.search(r"image|vision|modalit", msg, re.I):
            msg += " – das Modell kann vermutlich keine Bilder lesen. Bitte in den Add-on-Einstellungen ein „Modell für Screenshots“ eintragen, z. B. google/gemini-2.5-flash."
        raise RuntimeError(f"OpenRouter: {msg}") from None
    if res.get("error"):
        raise RuntimeError("OpenRouter: " + str(res["error"].get("message") or res["error"]))
    content = ((res.get("choices") or [{}])[0].get("message") or {}).get("content")
    if isinstance(content, list):
        content = "".join(c.get("text", "") for c in content if isinstance(c, dict))
    if not content:
        raise RuntimeError("OpenRouter: leere Antwort")
    return content


def core(method, path, body=None):
    if not TOKEN:
        raise RuntimeError("Kein Zugriff auf Home Assistant")
    req = urllib.request.Request(
        CORE + path,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


def _public_host(host):
    try:
        for info in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
        return True
    except Exception:
        return False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urlparse(newurl)
        if u.scheme not in ("http", "https") or not _public_host(u.hostname or ""):
            raise ValueError("Weiterleitung auf eine nicht erlaubte Adresse")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _ld_recipes(obj):
    if isinstance(obj, list):
        for o in obj:
            yield from _ld_recipes(o)
    elif isinstance(obj, dict):
        t = obj.get("@type")
        if t == "Recipe" or (isinstance(t, list) and "Recipe" in t):
            yield obj
        for k in ("@graph", "mainEntity", "itemListElement"):
            if k in obj:
                yield from _ld_recipes(obj[k])


def _steps(ins):
    out = []
    if isinstance(ins, str):
        out.append(ins)
    elif isinstance(ins, list):
        for s in ins:
            out += _steps(s)
    elif isinstance(ins, dict):
        if ins.get("text"):
            out.append(ins["text"])
        if ins.get("itemListElement"):
            out += _steps(ins["itemListElement"])
    return out


def _clean(s):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", str(s)))).strip()


def _get_page(url):
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname or not _public_host(u.hostname):
        raise ValueError("Bitte einen gültigen Link (https://…) eingeben")
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Mahlzeit-Planer; Home Assistant)",
        "Accept": "text/html,application/xhtml+xml", "Accept-Language": "de,en;q=0.8"})
    try:
        with opener.open(req, timeout=20) as resp:
            raw = resp.read(3_000_000)
            charset = resp.headers.get_content_charset() or "utf-8"
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429, 503):
            raise ValueError(f"Diese Seite lässt keinen automatischen Abruf zu (Fehler {e.code}). Bitte den "
                             "Rezepttext auf der Seite kopieren und unten bei „Rezepttext einfügen“ einfügen.") from None
        raise ValueError(f"Die Seite meldet Fehler {e.code}.") from None
    return raw.decode(charset, errors="replace")


def _meta(page, *names):
    """Inhalt des ersten passenden <meta property/name=…>-Tags."""
    for tag in re.findall(r"<meta\b[^>]*>", page, re.I):
        key = re.search(r"""(?:property|name)\s*=\s*["']([^"']+)["']""", tag, re.I)
        val = re.search(r"""content\s*=\s*"([^"]*)"|content\s*=\s*'([^']*)'""", tag, re.I)
        if key and val and key.group(1).lower() in names:
            return _clean(val.group(1) if val.group(1) is not None else val.group(2))
    return ""


INSTA_NOTE = ("Bei diesem Instagram-Beitrag war kein Rezepttext abrufbar. Bitte die Beschreibung "
              "in Instagram kopieren und unten bei „Rezepttext einfügen“ einfügen.")


def _instagram(url):
    """Bildunterschrift eines Instagram-Beitrags über die öffentliche Einbettungsseite."""
    m = re.match(r"/(?:[^/]+/)?(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", urlparse(url).path)
    if not m:
        raise ValueError(INSTA_NOTE)
    code, cap, title = m.group(1), "", ""
    try:
        page = _get_page(f"https://www.instagram.com/p/{code}/embed/captioned/")
        blk = re.search(r'class="Caption"[^>]*>(.*?)(?:<div class="CaptionComments"|</div>\s*<div class="SocialProof|</div>\s*</div>\s*<footer)', page, re.S | re.I)
        if blk:
            html = re.sub(r'<a[^>]*class="CaptionUsername"[^>]*>.*?</a>', " ", blk.group(1), flags=re.S | re.I)
            cap = _clean(re.sub(r"<br\s*/?>", " / ", html, flags=re.I)).strip(" /")
    except Exception:
        pass
    if len(cap) < 40:
        try:
            page = _get_page(f"https://www.instagram.com/p/{code}/")
            cap = _meta(page, "og:description", "description")
            title = _meta(page, "og:title")
        except Exception:
            pass
    if len(cap) < 40:
        raise ValueError(INSTA_NOTE)
    return {"title": title[:150], "text": f"Instagram-Beschreibung:\n{cap}"[:15000], "structured": False}


def fetch_recipe(url):
    """Holt eine Rezeptseite und gibt den Rezepttext zurück (schema.org-Daten bevorzugt)."""
    host = (urlparse(url).hostname or "").lower()
    if host == "instagram.com" or host.endswith(".instagram.com"):
        return _instagram(url)
    page = _get_page(url)
    title = _clean((re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I) or [None, ""])[1])[:150]
    for block in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page, re.S | re.I):
        try:
            data = json.loads(block.strip())
        except Exception:
            continue
        for rec in _ld_recipes(data):
            ing = rec.get("recipeIngredient") or rec.get("ingredients") or []
            parts = [f"Name: {_clean(rec.get('name', title))}",
                     f"Portionen laut Seite: {_clean(rec.get('recipeYield', 'unbekannt'))}",
                     "Zutaten:"] + [f"- {_clean(i)}" for i in (ing if isinstance(ing, list) else [ing])]
            steps = [_clean(s) for s in _steps(rec.get("recipeInstructions"))]
            if steps:
                parts += ["Zubereitung:"] + [f"{n}. {s}" for n, s in enumerate(steps, 1)]
            return {"title": _clean(rec.get("name", title)), "text": "\n".join(parts)[:15000], "structured": True}
    body = re.sub(r"<(script|style|noscript|svg|header|footer|nav)[^>]*>.*?</\1>", " ", page, flags=re.S | re.I)
    text = _clean(body)
    desc = _meta(page, "og:description", "description")
    if desc and desc not in text:
        text = f"Seitenbeschreibung: {desc}\n{text}"
    if len(text) < 200:
        raise ValueError("Auf der Seite wurde kein Rezept gefunden. Rezepttext kopieren und unten bei „Rezepttext einfügen“ einfügen.")
    return {"title": title, "text": text[:15000], "structured": False}


class Handler(BaseHTTPRequestHandler):
    server_version = "Mahlzeit/1.0"

    def log_message(self, fmt, *args):
        if os.environ.get("DEBUG"):
            super().log_message(fmt, *args)

    def send_json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ValueError("Zu groß")
        data = json.loads(self.rfile.read(n) or b"{}")
        if not isinstance(data, dict):
            raise ValueError("Objekt erwartet")
        return data

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html", "/einkauf", "/einkauf/"):
            data = (WWW / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif url.path == "/api/config":
            o = load_options()
            self.send_json({
                "personen": o.get("personen", []),
                "tage": o.get("tage", "mo,di,mi,do"),
                "kinderportion": o.get("kinderportion", 0.6),
                "feste": o.get("feste_abende", []),
                "ki_hinweis": str(o.get("ki_hinweis") or "").strip()[:1000],
                "todo": bool(o.get("einkaufsliste")) and bool(TOKEN),
                "ki": bool(str(o.get("openrouter_key") or "").strip()),
                "user": self.headers.get("X-Remote-User-Display-Name") or self.headers.get("X-Remote-User-Name") or "",
            })
        elif url.path == "/api/state":
            q = parse_qs(url.query)
            since = q.get("since", [""])[0]
            with lock:
                if since == str(state["rev"]):
                    return self.send_json({"rev": state["rev"], "same": True})
                docs = state["docs"]
                weeks = [w for w in q.get("week", []) if re.fullmatch(r"\d{4}-W\d{2}", w)]
                out = {p: d for p, d in docs.items()
                       if p.startswith(("recipes/", "wishes/", "settings/")) or p == "shop/liste"
                       or any(p in (f"plans/{w}", f"shop/{w}") for w in weeks)}
                try:
                    usage = recipe_usage()
                except Exception as e:
                    print("Zählen der Rezepte fehlgeschlagen:", e, flush=True)
                    usage = {}
                self.send_json({"rev": state["rev"], "docs": out, "usage": usage})
        else:
            self.send_json({"error": "nicht gefunden"}, 404)

    def do_PUT(self):
        path = urlparse(self.path).path.removeprefix("/api/doc/")
        if not PATH_RE.match(path):
            return self.send_json({"error": "ungültiger Pfad"}, 400)
        try:
            data = self.body()
        except Exception as e:
            return self.send_json({"error": str(e)}, 400)
        with lock:
            state["docs"][path] = data
            state["rev"] += 1
            save_store(state)
            self.send_json({"rev": state["rev"]})

    def do_DELETE(self):
        path = urlparse(self.path).path.removeprefix("/api/doc/")
        if not PATH_RE.match(path):
            return self.send_json({"error": "ungültiger Pfad"}, 400)
        with lock:
            state["docs"].pop(path, None)
            state["rev"] += 1
            save_store(state)
            self.send_json({"rev": state["rev"]})

    def do_POST(self):
        path = urlparse(self.path).path
        o = load_options()
        try:
            body = self.body()
            if path == "/api/todo":
                entity = o.get("einkaufsliste")
                if not entity:
                    return self.send_json({"error": "Keine Einkaufsliste eingestellt"}, 400)
                items = [str(i)[:200] for i in body.get("items", []) if str(i).strip()][:100]
                return self.send_json({"added": add_todo(entity, items)})
            if path == "/api/link":
                return self.send_json(fetch_recipe(str(body.get("url", "")).strip()))
            if path == "/api/ki":
                imgs = body.get("images") or []
                if not isinstance(imgs, list) or len(imgs) > 6 or not all(
                        isinstance(i, str) and len(i) < 2_000_000 and IMG_RE.fullmatch(i) for i in imgs):
                    raise ValueError("Ungültige Bilder (höchstens 6 Screenshots)")
                return self.send_json({"text": openrouter(o, str(body.get("prompt", ""))[:20000], imgs)})
        except Exception as e:
            return self.send_json({"error": str(e)}, 502)
        self.send_json({"error": "nicht gefunden"}, 404)


if __name__ == "__main__":
    print(f"Mahlzeit-Planer läuft auf Port {PORT} (HA-Zugriff: {'ja' if TOKEN else 'nein'})", flush=True)
    threading.Thread(target=scheduler, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
