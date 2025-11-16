# dk1.py
"""
DK1 – Járművek megjelenítése adott viszonylaton

A BKK FUTÁR / BKK GO vehicles-for-route végpontot hívja meg,
és visszaadja az adott viszonylaton közlekedő járművek
forgalmi számát és rendszámát szöveges formában.
"""

import requests
from typing import Optional

from bkk_api import API_KEY  # API kulcs innen jön

BASE_URL = "https://go.bkk.hu/api/query/v1/ws/otp/api/where"
REQUEST_TIMEOUT = 10  # másodperc


def _fetch_vehicles_for_route(route_id: str) -> Optional[dict]:
    """
    Meghívja a vehicles-for-route végpontot, és visszaadja a JSON választ dict-ként.
    Hiba esetén None-t ad vissza.
    """
    url = f"{BASE_URL}/vehicles-for-route"
    params = {
        "routeId": route_id,
        "key": API_KEY,
        "version": "2",
        "dialect": "otp",
        "includeReferences": "true",
    }

    try:
        response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as e:
        print("Hálózati hiba a vehicles-for-route lekérdezés során:", e)
        return None

    if response.status_code != 200:
        print("Hiba a vehicles-for-route lekérdezés során, státuszkód:", response.status_code)
        return None

    try:
        return response.json()
    except ValueError:
        print("Hiba: a válasz nem érvényes JSON.")
        return None


def run_DK1(route_id: str) -> str:
    """
    Fő belépési pont a DK1 funkcióhoz.
    Visszatérési érték: több soros szöveg, minden sor egy jármű (forgalmi szám + rendszám),
    vagy hibaüzenet, ha nincs adat.
    """
    if not route_id:
        return "Hiba: üres viszonylatszám."

    data = _fetch_vehicles_for_route(route_id)
    if data is None:
        return "Hiba történt a lekérdezés során. Próbáld meg később újra."

    data_block = data.get("data", {})
    vehicles = data_block.get("list", [])
    references = data_block.get("references", {})
    trips = references.get("trips", {})

    if not vehicles:
        return f"Nincs jármű a megadott viszonylathoz: {route_id}"

    lines = []
    for vehicle in vehicles:
        trip_id = vehicle.get("tripId")
        trip = trips.get(trip_id, {}) if trip_id else {}
        block_id = trip.get("blockId", "")

        # Eredeti logika: blockId pl. "BKK_XXXX_1234_..." → az utolsó előtti elem a forgalmi szám
        parts = block_id.split("_") if block_id else []
        forgalmi_szam = parts[-2] if len(parts) >= 3 else "Ismeretlen"

        palyaszam = vehicle.get("licensePlate") or "Nincs rendszám"

        lines.append(f"🚌 Forgalmi szám: {forgalmi_szam} | Pályaszám: {palyaszam}")

    return "\n".join(lines)
