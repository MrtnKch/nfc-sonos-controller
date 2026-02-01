#!/usr/bin/env python3
"""
NFC Sonos Favoriten Controller
Raspberry Pi Server für NFC-gesteuerte Musikwiedergabe über Sonos-Favoriten
Funktioniert mit Radio-Sendern über add_to_queue()
"""

from flask import Flask, request, jsonify
import soco
from soco import SoCo
from soco.music_library import MusicLibrary
import logging
import time

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# ===== KONFIGURATION =====
SONOS_ROOMS = {
    'buero': 'Büro',
    'bad': 'Bad',
    'kueche': 'Küche',
    'schlafzimmer': 'Schlafzimmer',
    'leni': 'Lenis Zimmer',
    'wohnzimmer': 'Wohnzimmer'
}

DISCOVERY_CACHE_TTL = 30  # Sekunden
_last_discovery = 0
_cached_speakers = {}

def _discover_speakers_cached():
    """Discover Sonos Speaker und cache Ergebnis kurzzeitig."""
    global _last_discovery, _cached_speakers

    now = time.time()
    if (now - _last_discovery) < DISCOVERY_CACHE_TTL and _cached_speakers:
        return _cached_speakers

    speakers = soco.discover(timeout=3)  # timeout ist wichtig auf wackligen Netzen
    found = {}

    if speakers:
        for s in speakers:
            # player_name ist der "Raumname" in der Sonos App
            found[s.player_name.strip().lower()] = s

    _cached_speakers = found
    _last_discovery = now
    return _cached_speakers


def get_sonos_speaker(room_name):
    """Gibt das Sonos-Speaker-Objekt für den Raum zurück (per Discovery, nicht per IP)."""
    if room_name not in SONOS_ROOMS:
        return None

    target_name = SONOS_ROOMS[room_name].strip().lower()

    try:
        speakers = _discover_speakers_cached()
        speaker = speakers.get(target_name)

        if not speaker:
            logging.error(f"Speaker '{target_name}' nicht gefunden. Gefunden: {list(speakers.keys())}")
            return None

        return speaker

    except Exception as e:
        logging.error(f"Fehler bei Sonos-Discovery für {room_name}: {e}")
        return None

def get_favorites(speaker):
    """Holt alle Sonos-Favoriten"""
    try:
        ml = MusicLibrary(speaker)
        favs = list(ml.get_sonos_favorites())
        return favs
    except Exception as e:
        logging.error(f"Fehler beim Laden der Favoriten: {e}")
        return []

@app.route('/')
def index():
    """Startseite mit Anleitung"""
    return """
    <html>
    <head>
        <title>NFC Sonos Favoriten Controller</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }
            code { background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }
            .example { background: #e8f4f8; padding: 15px; margin: 10px 0; border-radius: 5px; }
            .warning { background: #fff3cd; padding: 10px; border-left: 4px solid #ffc107; margin: 10px 0; }
        </style>
    </head>
    <body>
        <h1>🎵 NFC Sonos Favoriten Controller</h1>
        
        <div class="warning">
            <strong>⚠️ Wichtig:</strong> Füge Radio-Sender als Sonos-Favoriten hinzu!<br>
            In der Sonos-App: Sender suchen → lange drücken → "Zu Meine Sonos hinzufügen"
        </div>
        
        <h2>📋 URL-Format:</h2>
        
        <div class="example">
            <h3>Mit Favoriten-Index (empfohlen):</h3>
            <code>http://192.168.0.55:5000/play?room=buero&favorite=4</code>
            <p>Spielt den Favoriten mit Index 4 (z.B. SWR3) ab</p>
        </div>
        
        <div class="example">
            <h3>Mit Favoriten-Name:</h3>
            <code>http://192.168.0.55:5000/play?room=buero&name=SWR3</code>
            <p>Sucht nach dem Namen im Favoriten-Titel</p>
        </div>
        
        <div class="example">
            <h3>Mit Lautstärke:</h3>
            <code>http://192.168.0.55:5000/play?room=buero&favorite=4&volume=30</code>
            <p>Spielt mit Lautstärke 30</p>
        </div>
        
        <h2>📍 Verfügbare Räume:</h2>
        <ul>
            <li><strong>wohnzimmer</strong></li>
            <li><strong>kueche</strong></li>
            <li><strong>leni</strong></li>
            <li><strong>buero</strong></li>
            <li><strong>bad</strong></li>
            <li><strong>schlafzimmer</strong></li>
        </ul>
        
        <h2>🔧 Hilfreiche Endpoints:</h2>
        <ul>
            <li><a href="/favorites?room=buero">📋 Favoriten anzeigen (für einen Raum)</a></li>
            <li><a href="/discover">🔍 Sonos-Speaker suchen</a></li>
            <li><a href="/rooms">🏠 Konfigurierte Räume</a></li>
            <li><code>/current_track?room=RAUM</code> - Aktueller Track</li>
            <li><code>/stop?room=RAUM</code> - Wiedergabe stoppen</li>
            <li><code>/volume?room=RAUM&volume=50</code> - Lautstärke setzen</li>
        </ul>
        
        <h2>💡 Workflow für NFC-Tags:</h2>
        <ol>
            <li>Rufe <code>/favorites?room=buero</code> auf</li>
            <li>Notiere den Index der gewünschten Favoriten</li>
            <li>Installiere "NFC Tools" App auf deinem Handy</li>
            <li>Erstelle NFC-Tags mit URLs wie:<br>
                <code>http://192.168.0.55:5000/play?room=buero&favorite=4</code>
            </li>
            <li>Fertig! Tag scannen = Musik läuft! 🎉</li>
        </ol>
        
        <h2>📱 NFC-Tag Beispiele:</h2>
        <ul>
            <li><strong>SWR3 Büro:</strong> <code>?room=buero&favorite=4</code></li>
            <li><strong>90s Radio Küche:</strong> <code>?room=kueche&favorite=1</code></li>
            <li><strong>Sunshine Live Bad:</strong> <code>?room=bad&favorite=3&volume=25</code></li>
        </ul>
    </body>
    </html>
    """

@app.route('/play', methods=['GET'])
def play_music():
    """
    Spielt einen Sonos-Favoriten ab
    Parameter:
    - room: Name des Raums (z.B. 'buero')
    - favorite: Index des Favoriten (z.B. 0, 1, 2, 3, 4...)
    - name: Alternative - Suche nach Name im Favoriten-Titel
    - volume: Optional, Lautstärke 0-100
    """
    room = request.args.get('room')
    favorite_index = request.args.get('favorite')
    favorite_name = request.args.get('name')
    volume = request.args.get('volume', None)
    
    # Parameter validieren
    if not room:
        return jsonify({
            'error': 'Raum-Parameter fehlt',
            'usage': '/play?room=RAUM&favorite=INDEX',
            'available_rooms': list(SONOS_ROOMS.keys())
        }), 400
    
    if not favorite_index and not favorite_name:
        return jsonify({
            'error': 'Favoriten-Parameter fehlt',
            'usage': '/play?room=RAUM&favorite=INDEX oder /play?room=RAUM&name=NAME',
            'tip': 'Nutze /favorites?room=RAUM um alle Favoriten zu sehen'
        }), 400
    
    # Speaker holen
    speaker = get_sonos_speaker(room)
    if not speaker:
        return jsonify({
            'error': f'Raum "{room}" nicht gefunden',
            'available_rooms': list(SONOS_ROOMS.keys())
        }), 404
    
    try:
        # Lautstärke setzen (optional)
        if volume:
            vol = int(volume)
            if 0 <= vol <= 100:
                speaker.volume = vol
                logging.info(f"Lautstärke auf {vol} gesetzt")
            else:
                return jsonify({'error': 'Lautstärke muss 0-100 sein'}), 400
        
        # Favoriten laden
        favorites = get_favorites(speaker)
        
        if not favorites:
            return jsonify({
                'error': 'Keine Favoriten gefunden',
                'tip': 'Füge Radio-Sender als Sonos-Favoriten hinzu'
            }), 404
        
        # Favorit auswählen
        selected_fav = None
        
        if favorite_index is not None:
            # Per Index
            try:
                index = int(favorite_index)
            except ValueError:
                return jsonify({'error': 'Index muss eine Zahl sein'}), 400
            
            if 0 <= index < len(favorites):
                selected_fav = favorites[index]
            else:
                return jsonify({
                    'error': f'Favoriten-Index {index} nicht gefunden',
                    'available_count': len(favorites),
                    'tip': f'Nutze Index 0 bis {len(favorites)-1}'
                }), 404
        
        elif favorite_name:
            # Per Name suchen
            name_lower = favorite_name.lower()
            for fav in favorites:
                if name_lower in fav.title.lower():
                    selected_fav = fav
                    break
            
            if not selected_fav:
                return jsonify({
                    'error': f'Favorit mit Name "{favorite_name}" nicht gefunden',
                    'tip': 'Nutze /favorites?room=RAUM um alle Favoriten zu sehen'
                }), 404
        
        # Favorit abspielen
        fav_title = selected_fav.title
        logging.info(f"Spiele Favorit '{fav_title}' im Raum {room}")
        
        # WICHTIG: Nutze add_to_queue, NICHT play_uri!
        speaker.clear_queue()
        speaker.add_to_queue(selected_fav)
        speaker.play_from_queue(0)
        
        return jsonify({
            'status': 'success',
            'room': room,
            'favorite': fav_title,
            'volume': speaker.volume,
            'message': f'"{fav_title}" läuft auf {room}'
        })
        
    except Exception as e:
        logging.error(f"Fehler beim Abspielen: {e}")
        return jsonify({
            'error': str(e),
            'room': room,
            'tip': 'Prüfe ob der Favorit ein Radio-Sender ist (Spotify funktioniert nicht)'
        }), 500

@app.route('/favorites', methods=['GET'])
def list_favorites():
    """Zeigt alle Sonos-Favoriten für einen Raum"""
    room = request.args.get('room')
    
    if not room:
        return jsonify({
            'error': 'Raum-Parameter fehlt',
            'usage': '/favorites?room=RAUM'
        }), 400
    
    speaker = get_sonos_speaker(room)
    if not speaker:
        return jsonify({
            'error': f'Raum "{room}" nicht gefunden',
            'available_rooms': list(SONOS_ROOMS.keys())
        }), 404
    
    try:
        favorites = get_favorites(speaker)
        
        fav_list = []
        for i, fav in enumerate(favorites):
            fav_list.append({
                'index': i,
                'title': fav.title,
                'description': fav.description if hasattr(fav, 'description') else '',
                'url_example': f'http://192.168.0.55:5000/play?room={room}&favorite={i}'
            })
        
        return jsonify({
            'room': room,
            'count': len(fav_list),
            'favorites': fav_list,
            'tip': 'Radio-Sender funktionieren, Spotify-Playlists leider nicht'
        })
        
    except Exception as e:
        logging.error(f"Fehler beim Laden der Favoriten: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/current_track', methods=['GET'])
def current_track():
    """Zeigt aktuell spielenden Track"""
    room = request.args.get('room')
    
    if not room:
        return jsonify({'error': 'Raum-Parameter fehlt'}), 400
    
    speaker = get_sonos_speaker(room)
    if not speaker:
        return jsonify({'error': f'Raum "{room}" nicht gefunden'}), 404
    
    try:
        track = speaker.get_current_track_info()
        transport = speaker.get_current_transport_info()
        
        return jsonify({
            'room': room,
            'title': track.get('title', 'Unknown'),
            'artist': track.get('artist', 'Unknown'),
            'album': track.get('album', 'Unknown'),
            'state': transport.get('current_transport_state', 'Unknown'),
            'volume': speaker.volume
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/stop', methods=['GET'])
def stop_music():
    """Stoppt Wiedergabe"""
    room = request.args.get('room')
    
    if not room:
        return jsonify({'error': 'Raum-Parameter fehlt'}), 400
    
    speaker = get_sonos_speaker(room)
    if not speaker:
        return jsonify({'error': f'Raum "{room}" nicht gefunden'}), 404
    
    try:
        speaker.pause()
        return jsonify({
            'status': 'success',
            'message': f'Wiedergabe in {room} gestoppt'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/volume', methods=['GET'])
def set_volume():
    """Setzt Lautstärke"""
    room = request.args.get('room')
    volume = request.args.get('volume')
    
    if not room or not volume:
        return jsonify({'error': 'Parameter fehlen', 'usage': '/volume?room=RAUM&volume=50'}), 400
    
    speaker = get_sonos_speaker(room)
    if not speaker:
        return jsonify({'error': f'Raum "{room}" nicht gefunden'}), 404
    
    try:
        vol = int(volume)
        if 0 <= vol <= 100:
            speaker.volume = vol
            return jsonify({'status': 'success', 'room': room, 'volume': vol})
        else:
            return jsonify({'error': 'Lautstärke muss 0-100 sein'}), 400
    except ValueError:
        return jsonify({'error': 'Lautstärke muss eine Zahl sein'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/discover')
def discover():
    """Zeigt alle Sonos-Speaker im Netzwerk"""
    try:
        speakers = soco.discover(timeout=3)
        if speakers:
            speaker_list = [
                {'name': s.player_name, 'ip': s.ip_address, 'uid': s.uid}
                for s in speakers
            ]
            return jsonify({'speakers': speaker_list, 'count': len(speaker_list)})
        else:
            return jsonify({'message': 'Keine Sonos-Speaker gefunden'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/rooms')
def show_rooms():
    """Zeigt konfigurierte Räume"""
    return jsonify({
        'configured_rooms': SONOS_ROOMS,
        'tip': 'Mapping ist room_key -> Sonos player_name. Nutze /discover um Namen zu prüfen.'
    })

if __name__ == '__main__':
    logging.info("=" * 60)
    logging.info("🎵 NFC Sonos Favoriten Controller")
    logging.info("=" * 60)
    logging.info(f"🏠 Konfigurierte Räume: {', '.join(SONOS_ROOMS.keys())}")
    logging.info("🌐 Server erreichbar auf: http://192.168.0.55:5000")
    logging.info("📋 Favoriten anzeigen: http://192.168.0.55:5000/favorites?room=buero")
    logging.info("🎵 Musik abspielen: http://192.168.0.55:5000/play?room=buero&favorite=4")
    logging.info("=" * 60)
    logging.info("💡 Funktioniert mit Radio-Sendern als Sonos-Favoriten!")
    logging.info("⚠️  Spotify-Playlists funktionieren leider nicht über SoCo")
    logging.info("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True)