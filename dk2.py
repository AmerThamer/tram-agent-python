# dk2.py
"""
DK2 – Valós idejű zavarok (GTFS-RT Alerts)

A BKK GO GTFS-RT Alerts feedet (Alerts.pb) tölti le, majd:
- kiszűri a villamos-vonalakra vonatkozó zavarokat (BKK_3...)
- a BKK-s routeId-kat villamos viszonylatszámra alakítja
- a leírásból megpróbál helyeket kinyerni (<i>, <em> tagekből)
- az aktív időszakot (start–end) emberi dátummá formázza

A fő belépési pont: run_DK2(), ami egy több soros szöveget ad vissza.
"""

import re
from datetime import datetime

import requests
from google.transit import gtfs_realtime_pb2

from bkk_api import API_KEY  # API kulcs innen jön

ALERTS_URL = "https://go.bkk.hu/api/query/v1/ws/gtfs-rt/full/Alerts.pb"
REQUEST_TIMEOUT = 10  # másodperc


def route_id_to_tram(route_id: str) -> str:
    """
    Villamos viszonylatszám konverzió BKK routeId-ból.

    A Kotlin Dk2.routeIdToTram függvénnyel ekvivalens:
      - csak a 'BKK_3...' kezdetű routeId-kat alakítja át
      - a belső kódot numerikusan kezeli és eltolással számol

    Ha a formátum nem értelmezhető, az eredeti routeId-t adja vissza.
    """
    if not route_id.startswith("BKK_3"):
        return route_id

    core = route_id.removeprefix("BKK_")  # pl. "3370"
    if len(core) < 2:
        return route_id

    main = core[:-1]   # minden az utolsó számjegy előtt
    suffix = core[-1]  # utolsó számjegy

    try:
        num = int(main) - 320
    except ValueError:
        return route_id

    base = num + 20
    return str(base) if suffix == "0" else f"{base}A"


def _fmt_timestamp(ts: int | None) -> str:
    """
    UNIX timestamp (másodperc) → 'YYYY.MM.DD HH:MM', vagy 'Ismeretlen'.
    A Kotlin fmt() függvény megfelelője.
    """
    if ts is None or ts <= 0:
        return "Ismeretlen"
    try:
        return datetime.fromtimestamp(int(ts)).strftime("%Y.%m.%d %H:%M")
    except Exception:
        return "Ismeretlen"


def run_DK2() -> str:
    """
    Fő belépési pont a DK2 funkcióhoz.

    Visszatérési érték:
      - egy több soros szöveg, soronként:
        [VONALAK] | CÍM | HELYEK | 🕒 KEZDŐIDŐ → VÉGIDŐ
      - vagy hibaüzenet / "nincs zavar" üzenet.
    """
    url = f"{ALERTS_URL}?key={API_KEY}"

    # 1) HTTP lekérés
    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as e:
        return f"❌ Hiba történt: {e}"

    if resp.status_code != 200:
        return f"❌ Hiba történt: HTTP {resp.status_code}"

    # 2) GTFS-RT feed feldolgozása
    try:
        feed = gtfs_realtime_pb2.FeedMessage()
        feed.ParseFromString(resp.content)
    except Exception as e:
        return f"❌ Hiba történt a feed feldolgozásakor: {e}"

    if not feed.entity:
        return "✅ Jelenleg nincs aktív zavar."

    lines: list[str] = []

    for entity in feed.entity:
        alert = entity.alert
        if not alert:
            continue

        # --- Csak villamos-vonalak (BKK_3...) ---
        tram_routes = sorted(
            {
                route_id_to_tram(ie.route_id)
                for ie in alert.informed_entity
                if ie.route_id and ie.route_id.startswith("BKK_3")
            }
        )

        if not tram_routes:
            # ha nincs villamos-vonal a zavarhoz, ugrunk
            continue

        # --- Cím (headerText) ---
        if alert.header_text.translation:
            title = alert.header_text.translation[0].text or "Ismeretlen zavar"
        else:
            title = "Ismeretlen zavar"

        # --- Leírás (descriptionText) ---
        if alert.description_text.translation:
            desc = alert.description_text.translation[0].text or ""
        else:
            desc = ""

        # --- Helyek kinyerése <i> és <em> tagekből ---
        # Kotlin:
        # Regex("<i>(.*?)</i>|<em>(.*?)</em>")
        matches = re.findall(r"<i>(.*?)</i>|<em>(.*?)</em>", desc, flags=re.IGNORECASE | re.DOTALL)
        places: list[str] = []
        for m in matches:
            for group in m:
                if group and group.strip():
                    places.append(group.strip())

        # --- Aktív időszak (active_period) ---
        ap = alert.active_period[0] if alert.active_period else None
        start = ap.start if ap is not None and ap.start > 0 else None
        end = ap.end if ap is not None and ap.end > 0 else None

        place_str = "Ismeretlen hely" if not places else ", ".join(places)
        line = f"[{', '.join(tram_routes)}] | {title} | {place_str} | 🕒 {_fmt_timestamp(start)} → {_fmt_timestamp(end)}"
        lines.append(line)

    if not lines:
        # Ha volt feed, de egy zavar sem érint villamost
        return "✅ Jelenleg nincs aktív villamoszavar."

    return "\n".join(lines)
