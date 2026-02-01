# sonos_service.py
import time
import logging
import soco
from soco.music_library import MusicLibrary

class SonosService:
    def __init__(self, rooms: dict, cache_ttl: int = 30):
        self.rooms = rooms
        self.cache_ttl = cache_ttl
        self._last_discovery = 0
        self._cached_speakers = {}

    def _discover_speakers_cached(self):
        now = time.time()
        if (now - self._last_discovery) < self.cache_ttl and self._cached_speakers:
            return self._cached_speakers

        speakers = soco.discover(timeout=3)
        found = {}
        if speakers:
            for s in speakers:
                found[s.player_name.strip().lower()] = s

        self._cached_speakers = found
        self._last_discovery = now
        return self._cached_speakers

    def get_speaker(self, room_key: str):
        if room_key not in self.rooms:
            return None
        target_name = self.rooms[room_key].strip().lower()

        try:
            speakers = self._discover_speakers_cached()
            sp = speakers.get(target_name)
            if not sp:
                logging.error(f"Speaker '{target_name}' nicht gefunden. Gefunden: {list(speakers.keys())}")
            return sp
        except Exception as e:
            logging.error(f"Fehler bei Sonos-Discovery für {room_key}: {e}")
            return None

    def get_favorites(self, speaker):
        try:
            ml = MusicLibrary(speaker)
            return list(ml.get_sonos_favorites())
        except Exception as e:
            logging.error(f"Fehler beim Laden der Favoriten: {e}")
            return []
