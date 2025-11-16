# dk4.py – Jármű pozíció megjelenítése térképen (MapView)
import requests
from kivy_garden.mapview import MapView, MapMarker
from kivymd.uix.screen import MDScreen
from kivymd.uix.button import MDRaisedButton
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock

from bkk_api import API_KEY  # API kulcs


def run_DK4(vehicle_label, go_back):
    """DK4: egy megadott jármű pozícióját jeleníti meg a térképen."""

    # Jármű pozíció lekérése
    url = "https://futar.bkk.hu/api/query/v1/ws/otp/api/where/vehicles-for-location"
    params = {
        "key": API_KEY,
        "version": 2,
        "appVersion": "1.0",
        "query": vehicle_label,      # pályaszám vagy rendszám
        "includeReferences": "true"
    }

    response = requests.get(url, params=params)
    data = response.json()

    # A "list" tartalmazza a járműveket; ha nincs aktív találat, nincs mit mutatni
    vehicles = data.get("data", {}).get("list", [])
    if not vehicles or "location" not in vehicles[0]:
        return None

    # Jármű aktuális koordinátái
    lat = vehicles[0]["location"]["lat"]
    lon = vehicles[0]["location"]["lon"]

    # KivyMD screen és layout
    screen = MDScreen(name="dk4_map")
    layout = BoxLayout(orientation="vertical", padding=10, spacing=10)

    # MapView létrehozása
    mapview = MapView(zoom=15)
    layout.add_widget(mapview)

    # Marker elhelyezése késleltetéssel
    # A MapView csak akkor beállítható biztosan, ha már felépült → Clock.schedule_once
    def add_marker(dt):
        mapview.center_on(lat, lon)     # térkép középpontja a jármű pozíciója
        marker = MapMarker(lat=lat, lon=lon)
        mapview.add_marker(marker)

    Clock.schedule_once(add_marker, 0.1)

    #Vissza gomb
    back_button = MDRaisedButton(
        text="Vissza",
        pos_hint={"center_x": 0.5},
        on_release=go_back
    )
    layout.add_widget(back_button)

    screen.add_widget(layout)
    return screen
