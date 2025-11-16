"""
gui_main.py
-----------
A KivyMD alapú fő GUI alkalmazás.
Frissítve, hogy az újonnan összevont dk3 és dk4 modulokat használja.
"""

from kivymd.app import MDApp
from kivymd.uix.screen import Screen
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.label import MDLabel
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.toolbar import MDTopAppBar
from kivy.uix.screenmanager import ScreenManager
from kivy.metrics import dp
from kivy.uix.widget import Widget

from dk1 import run_DK1
from dk2 import run_DK2
from dk3 import run_DK3
from dk4 import run_DK4
from dk5 import run_DK5
from gtfs_updater import update_gtfs_files


class BKKApp(MDApp):
    def build(self):
        # Alapszínek beállítása
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.theme_style = "Light"

        # Képernyőkezelő
        self.screen_manager = ScreenManager()
        self.main_screen = Screen(name="main")

        root_layout = MDBoxLayout(orientation="vertical", spacing=10)

        # Felső címsor
        top_bar = MDTopAppBar(
            title=" TRAM AGENT",
            elevation=4,
            pos_hint={"top": 1}
        )
        root_layout.add_widget(top_bar)

        # Gombok és eredmények layout
        scroll = MDScrollView()
        content_layout = MDBoxLayout(orientation="vertical", padding=10, spacing=10, size_hint_y=None)
        content_layout.bind(minimum_height=content_layout.setter("height"))

        # Menü gombok
        buttons = [
            ("Pályaszám (viszonylat)", lambda x: self.show_input_dialog(run_DK1, ["Viszonylat"])),
            ("Aktív zavarok", lambda x: self.show_result(run_DK2())),
            ("Késik-e? (pályaszám)", lambda x: self.show_input_dialog(run_DK3, ["Pályaszám"])),
            ("Pozíció térképen", lambda x: self.show_input_dialog(self.run_DK4_wrapper, ["Pályaszám"])),
            ("Nyomkövetés", lambda x: self.show_input_dialog(run_DK5, ["Pályaszám"])),
            ("GTF Frissítés", lambda x: self.run_gtfs_update())
        ]

        for label, callback in buttons:
            btn = MDRaisedButton(
                text=label,
                size_hint=(1, None),
                height=50,
                on_release=callback
            )
            content_layout.add_widget(btn)

        # Eredmények kijelző
        self.result_layout = MDBoxLayout(orientation="vertical", spacing=5, size_hint_y=None, padding=(5, 10))
        self.result_layout.bind(minimum_height=self.result_layout.setter("height"))
        content_layout.add_widget(self.result_layout)

        scroll.add_widget(content_layout)
        root_layout.add_widget(scroll)

        self.main_screen.add_widget(root_layout)
        self.screen_manager.add_widget(self.main_screen)

        return self.screen_manager

    # === Bemeneti dialógus kezelése ===
    def show_input_dialog(self, func, field_labels):
        content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(5),
            padding=(dp(10), dp(10)),
            size_hint_y=None,
        )
        content.bind(minimum_height=content.setter("height"))
        fields = []

        # Cím
        content.add_widget(
            MDLabel(
                text="Adatok megadása",
                theme_text_color="Primary",
                font_style="Subtitle1",
                halign="left",
                size_hint_y=None,
                height=dp(24)
            )
        )

        content.add_widget(Widget(size_hint_y=None, height=dp(4)))

        for label in field_labels:
            field = MDTextField(hint_text=label)
            content.add_widget(field)
            fields.append(field)

        def on_ok(*args):
            values = [f.text.strip() for f in fields]
            if any(not v for v in values):
                self.show_dialog("Hiba", "Kérlek tölts ki minden mezőt.")
                return

            try:
                if func == self.run_DK4_wrapper:
                    func(*values)
                else:
                    result = func(*values)
                    self.show_result(result)
            except Exception as e:
                self.show_dialog("Hiba", str(e))

            dialog.dismiss()

        dialog = MDDialog(
            type="custom",
            content_cls=content,
            buttons=[
                MDRaisedButton(text="Mégse", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(text="OK", on_release=on_ok)
            ]
        )
        dialog.open()

    # === DK4 térkép megjelenítés kezelése ===
    def run_DK4_wrapper(self, vehicle_id):
        screen = run_DK4(vehicle_id, self.go_back_to_main)
        if screen:
            self.screen_manager.add_widget(screen)
            self.screen_manager.current = "dk4_map"
        else:
            self.show_dialog("Hiba", "Nem található pozíció.")

    def go_back_to_main(self, btn):
        self.screen_manager.current = "main"
        if self.screen_manager.has_screen("dk4_map"):
            self.screen_manager.remove_widget(self.screen_manager.get_screen("dk4_map"))

    # === Eredmények megjelenítése ===
    def show_result(self, text):
        self.result_layout.clear_widgets()
        for line in text.splitlines():
            lbl = MDLabel(text=line, size_hint_y=None, height=30)
            self.result_layout.add_widget(lbl)

    # === Hibadialógus ===
    def show_dialog(self, title, text):
        if hasattr(self, "dialog") and self.dialog:
            self.dialog.dismiss()
        self.dialog = MDDialog(title=title, text=text, size_hint=(0.8, None))
        self.dialog.open()

    # === GTFS frissítés ===
    def run_gtfs_update(self):
        result = update_gtfs_files()
        self.show_result(result)


if __name__ == '__main__':
    BKKApp().run()
