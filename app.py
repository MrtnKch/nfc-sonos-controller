#!/usr/bin/env python3
import logging
from flask import Flask
from sonos_service import SonosService
from ui import register_routes

logging.basicConfig(level=logging.INFO)

SONOS_ROOMS = {
    "buero": "Büro",
    "bad": "Bad",
    "kueche": "Küche",
    "schlafzimmer": "Schlafzimmer",
    "leni": "Lenis Zimmer",
    "wohnzimmer": "Wohnzimmer",
}

def create_app():
    app = Flask(__name__)
    service = SonosService(rooms=SONOS_ROOMS, cache_ttl=30)
    register_routes(app, service, SONOS_ROOMS)
    return app

if __name__ == "__main__":
    app = create_app()
    logging.info("🌐 http://192.168.0.55:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
