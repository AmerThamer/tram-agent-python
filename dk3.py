# dk3.py
from bkk_api import get_vehicle_position, get_trip_details

from bkk_api import API_KEY  # API kulcs

def run_DK3(vehicle_label: str) -> str:
    vehicle = get_vehicle_position(vehicle_label, API_KEY)
    if not vehicle:
        return "A jármű nem található vagy nem aktív."

    trip_id = vehicle.get("trip_id")
    if not trip_id:
        return "Nincs menetrendi adat (tripId hiányzik)."

    stop_times = get_trip_details(trip_id, API_KEY)
    if not stop_times:
        return "Nem található megálló adat a tripId alapján."

    for stop in stop_times:
        delay = stop.get("arrivalDelay") or stop.get("departureDelay")
        if delay is not None and abs(delay) > 60:
            return f"Késik ({delay // 60} perc)"
    return "Nem késik"

