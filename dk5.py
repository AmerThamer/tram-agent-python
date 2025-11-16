from datetime import datetime

from kivymd.app import MDApp
from kivymd.uix.scrollview import MDScrollView
from kivy.uix.label import Label
from kivy.core.window import Window

from bkk_api import (
    get_vehicle_position,
    get_trip_details,
    load_stops,
    format_timestamp,
    API_KEY,
)

STOPS_FILE = "gtfs_data/stops.txt"


def format_delay(seconds: int) -> str:
    """Késés formázása ±M:SS"""
    sign = "+" if seconds >= 0 else "-"
    seconds = abs(seconds)
    m = seconds // 60
    s = seconds % 60
    return f"{sign}{m}:{s:02d}"


def format_epoch_time(epoch_seconds: int) -> str:
    """UNIX idő (másodperc) → HH:MM:SS."""
    try:
        return datetime.fromtimestamp(epoch_seconds).strftime("%H:%M:%S")
    except Exception:
        return str(epoch_seconds)


def colorize_delay(delay_sec: int) -> str:
    """Késés szöveggé alakítva"""
    return format_delay(delay_sec)


def run_DK5(vehicle_label: str) -> str:
    """DK5: jármű adatok + megállók valós idejű és számolt előrejelzések."""
    result = []
    result.append("--- Nyomkövetés ---")

    vehicle = get_vehicle_position(vehicle_label, API_KEY)
    if not vehicle:
        return "A jármű nem található vagy nem aktív."

    result.append("Jármű adatai az API-ból")
    for key, value in vehicle.items():
        if key == "last_update_time":
            formatted_time = format_timestamp(value)
            result.append(f"{key}: {formatted_time if formatted_time else 'N/A'}")
        else:
            result.append(f"{key}: {value}")

    trip_id = vehicle.get("trip_id")
    if not trip_id:
        result.append("")
        result.append("Nincs elérhető menetrendi adat (tripId hiányzik).")
        return "\n".join(result)

    result.append("")
    result.append(f"Lekérdezés a tripId alapján: {trip_id}")

    stop_times = get_trip_details(trip_id, API_KEY)
    if not stop_times:
        return "\n".join(
            [
                *result,
                "",
                "Nincs elérhető valós idejű megállólista ehhez a tripId-hez.",
            ]
        )

    stops = load_stops(STOPS_FILE)

    now = datetime.now().timestamp()

    result.append("")
    result.append("Megállók és előrejelzések")
    for stop_time in stop_times:
        stop_id = stop_time.get("stopId", "").replace("BKK_", "")
        stop_info = next((s for s in stops if s["stop_id"] == stop_id), None)
        stop_name = stop_info["stop_name"] if stop_info else "ismeretlen megálló"

        scheduled = stop_time.get("arrivalTime")
        predicted = stop_time.get("predictedArrivalTime")
        delay_sec = stop_time.get("arrivalDelay")

        compare_time = predicted if isinstance(predicted, int) else scheduled

        result.append(f"- Megálló: {stop_name}")

        if isinstance(scheduled, int):
            result.append(f"  Menetrendi érkezés: {format_epoch_time(scheduled)}")
        else:
            result.append(f"  Menetrendi érkezés: {scheduled}")

        if isinstance(predicted, int):
            result.append(f"  Becsült érkezés: {format_epoch_time(predicted)}")
        else:
            result.append(f"  Becsült érkezés: {predicted}")

        if delay_sec is not None:
            result.append(f"  Eltérés (API): {colorize_delay(delay_sec)}")
        elif isinstance(scheduled, int) and isinstance(predicted, int):
            result.append(
                f"  Eltérés (számolt): {colorize_delay(predicted - scheduled)}"
            )
        else:
            result.append("  Eltérés: N/A")


        result.append("")

    return "\n".join(result)


class DK5App(MDApp):
    """Egyszerű KivyMD app a DK5 szöveges kimenet megjelenítésére."""

    def build(self):
        text_output = run_DK5("DK-5")

        label = Label(
            text=text_output,
            markup=False,
            halign="left",
            valign="top",
            size_hint_y=None,
            text_size=(Window.width - 20, None),
        )
        label.bind(
            texture_size=lambda instance, value: setattr(instance, "height", value[1])
        )

        scroll = MDScrollView()
        scroll.add_widget(label)
        return scroll


if __name__ == "__main__":
    DK5App().run()
