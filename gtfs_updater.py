import requests
import zipfile
import os

def update_gtfs_files():
    url = "https://go.bkk.hu/api/static/v1/public-gtfs/budapest_gtfs.zip"
    zip_path = "budapest_gtfs.zip"
    extract_path = "gtfs_data"

    try:
        r = requests.get(url)
        r.raise_for_status()

        with open(zip_path, "wb") as f:
            f.write(r.content)

        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_path)

        os.remove(zip_path)
        return "✅ GTFS frissítés sikeres."

    except Exception as e:
        return f"❌ Hiba történt a GTFS frissítés során: {e}"
