"""
bkk_api.py
-----------
BKK FUTÁR API-hoz való hozzáférés, GTFS állományok betöltése,
és segédfüggvények a jármű pozíciók és menetrendi adatok feldolgozásához.
"""

import requests
import csv
import math
from datetime import datetime, timezone

API_KEY="BKK_API_KEY_PLACEHOLDER"
def get_trip_details(trip_id, api_key):
    """
    Lekéri a megállók listáját valós idejű előrejelzésekkel a tripId alapján.
    Várható BKK FUTÁR endpoint formátumát használja.
    """
    url = "https://futar.bkk.hu/api/query/v1/ws/otp/api/where/trip-details"
    params = {
        "key": api_key,
        "version": 2,
        "appVersion": "1.0",
        "tripId": trip_id
    }

    response = requests.get(url, params=params)
    if response.status_code != 200:
        print("Hiba a trip-details lekérdezés során:", response.status_code)
        return None

    data = response.json()
    entry = data.get("data", {}).get("entry", {})
    return entry.get("stopTimes", [])

def haversine(lat1, lon1, lat2, lon2):
    """
    Két koordináta (szélesség, hosszúság) közti távolság méterben.
    """
    R = 6371e3  # Föld sugara méterben
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def load_stops(file_path):
    """
    Megállóadatok betöltése CSV ből.
    """
    stops = []
    with open(file_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            stops.append({
                "stop_id": row["stop_id"],
                "stop_name": row["stop_name"],
                "lat": float(row["stop_lat"]),
                "lon": float(row["stop_lon"])
            })
    return stops


def load_stop_times(file_path):
    """
    Stop_times CSv betöltése.
    """
    stop_times = []
    with open(file_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            stop_times.append(row)
    return stop_times


def get_vehicle_position(vehicle_label, api_key):
    """
    Lekérdezi a jármű aktuális pozícióját a BKK FUTÁR API-ból.
    """
    url = "https://futar.bkk.hu/api/query/v1/ws/otp/api/where/vehicles-for-location"
    params = {
        "key": api_key,
        "version": 2,
        "appVersion": "1.0",
        "query": vehicle_label,
        "includeReferences": "true"
    }
    response = requests.get(url, params=params)
    if response.status_code != 200:
        print("Hiba a lekérdezés során, státusz:", response.status_code)
        return None

    data = response.json()
    vehicles = data.get("data", {}).get("list", [])
    if not vehicles:
        return None

    v = vehicles[0]
    if "location" not in v:
        return None

    return {
        "lat": v["location"]["lat"],
        "lon": v["location"]["lon"],
        "route_id": v.get("routeId"),
        "trip_id": v.get("tripId"),
        "last_update_time": v.get("lastUpdateTime")
    }


def get_scheduled_times_for_trip(stop_times, trip_id):
    """
    Egy adott trip_id-hez tartozó megállók és időpontok szűrése és sorrendezése.
    """

    def clean_id(id_str):
        if id_str.startswith("BKK_"):
            return id_str[4:]
        return id_str

    trip_id = clean_id(trip_id)
    filtered = [st for st in stop_times if clean_id(st["trip_id"]) == trip_id]
    filtered.sort(key=lambda x: int(x["stop_sequence"]))
    return filtered


def find_last_passed_stop(vehicle_lat, vehicle_lon, stops_for_trip, stops):
    """
    Megkeresi az utolsó megállót a megállólistából, ahol a jármű már elhaladhatott.
    200 méternél közelebbi megállókat vesz figyelembe.
    """
    last_passed_stop = None
    min_distance = float('inf')

    for stop_time in stops_for_trip:
        stop_id = stop_time["stop_id"]
        stop_info = next((s for s in stops if s["stop_id"] == stop_id), None)
        if not stop_info:
            continue

        stop_lat = stop_info["lat"]
        stop_lon = stop_info["lon"]
        dist = haversine(vehicle_lat, vehicle_lon, stop_lat, stop_lon)

        if dist < 200:
            if last_passed_stop is None:
                last_passed_stop = stop_time
                min_distance = dist
            else:
                current_seq = int(stop_time["stop_sequence"])
                last_seq = int(last_passed_stop["stop_sequence"])
                if current_seq > last_seq:
                    last_passed_stop = stop_time
                    min_distance = dist

    return last_passed_stop, min_distance


def format_timestamp(millis):
    """
    UNIX időbélyeg (ezredmásodperc) átalakítása olvasható UTC dátum-idő formára.
    """
    if millis is None:
        return None
    try:
        dt = datetime.fromtimestamp(millis / 1000, tz=timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return None
