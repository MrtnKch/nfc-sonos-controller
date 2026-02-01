# ui.py
from flask import request, jsonify, render_template_string
import logging
import requests

def get_radio_logo(station_name):
    """
    Holt das Sender-Logo von der RadioBrowser API
    """
    try:
        # Bereinige den Namen (entferne Sonderzeichen, etc.)
        clean_name = station_name.strip().replace(' - ', ' ')
        
        # RadioBrowser API abfragen
        url = f"https://de1.api.radio-browser.info/json/stations/byname/{clean_name}"
        headers = {'User-Agent': 'SonosNFC/1.0'}
        response = requests.get(url, headers=headers, timeout=3)
        
        if response.status_code == 200:
            stations = response.json()
            if stations and len(stations) > 0:
                # Erstes Ergebnis nehmen
                favicon = stations[0].get('favicon', '')
                if favicon and favicon.startswith('http'):
                    logging.info(f"Logo gefunden für '{station_name}': {favicon}")
                    return favicon
        
        logging.warning(f"Kein Logo gefunden für '{station_name}'")
    except Exception as e:
        logging.error(f"Fehler beim Laden des Logos für '{station_name}': {e}")
    
    return None

PLAY_PAGE_TEMPLATE = """
<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>{{ room_display }} - Sonos</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        
        .container {
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            max-width: 500px;
            width: 100%;
            padding: 40px;
            animation: slideIn 0.5s ease;
        }
        
        @keyframes slideIn {
            from {
                opacity: 0;
                transform: translateY(30px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        
        .status {
            text-align: center;
            margin-bottom: 30px;
        }
        
        .status-icon {
            font-size: 60px;
            margin-bottom: 20px;
            animation: pulse 2s infinite;
        }
        
        .status-icon img {
            width: 120px;
            height: 120px;
            object-fit: contain;
            border-radius: 12px;
            background: white;
            padding: 10px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }
        
        @keyframes pulse {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.05); }
        }
        
        .room-name {
            font-size: 28px;
            font-weight: 700;
            color: #333;
            margin-bottom: 10px;
        }
        
        .favorite-name {
            font-size: 20px;
            color: #4facfe;
            font-weight: 600;
            margin-bottom: 20px;
        }
        
        .current-track {
            background: #f7f9fc;
            border-radius: 15px;
            padding: 25px;
            margin: 30px 0;
        }
        
        .now-playing-label {
            font-size: 12px;
            color: #999;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            font-weight: 600;
            margin-bottom: 15px;
            text-align: center;
        }
        
        .track-info {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
        }
        
        .track-details {
            width: 100%;
        }
        
        .track-title {
            font-size: 24px;
            font-weight: 700;
            color: #333;
            margin-bottom: 8px;
            line-height: 1.4;
            word-wrap: break-word;
            overflow-wrap: break-word;
        }
        
        .track-artist {
            font-size: 16px;
            color: #666;
            line-height: 1.3;
            word-wrap: break-word;
            overflow-wrap: break-word;
        }
        
        .volume-control {
            margin-top: 30px;
        }
        
        .volume-label {
            font-size: 14px;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 15px;
            font-weight: 600;
        }
        
        .volume-display {
            display: flex;
            align-items: center;
            gap: 15px;
            margin-bottom: 15px;
        }
        
        .volume-value {
            font-size: 48px;
            font-weight: 700;
            color: #4facfe;
            flex: 1;
            text-align: center;
        }
        
        .volume-buttons {
            display: flex;
            gap: 15px;
        }
        
        .volume-btn {
            flex: 1;
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            color: white;
            border: none;
            border-radius: 12px;
            padding: 18px;
            font-size: 24px;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(79, 172, 254, 0.4);
            touch-action: manipulation; /* Verhindert Double-Tap-Zoom */
            user-select: none; /* Verhindert Text-Selektion */
            -webkit-user-select: none;
            -webkit-tap-highlight-color: transparent; /* Entfernt Tap-Highlight auf iOS */
        }
        
        .volume-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(79, 172, 254, 0.6);
        }
        
        .volume-btn:active {
            transform: translateY(0);
        }
        
        .volume-btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        .stop-btn {
            width: 100%;
            background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
            color: white;
            border: none;
            border-radius: 12px;
            padding: 18px;
            font-size: 20px;
            font-weight: 700;
            cursor: pointer;
            margin-top: 15px;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(255, 107, 107, 0.4);
            touch-action: manipulation;
            user-select: none;
            -webkit-user-select: none;
            -webkit-tap-highlight-color: transparent;
        }
        
        .stop-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(255, 107, 107, 0.6);
        }
        
        .stop-btn:active {
            transform: translateY(0);
        }
        
        .status-message {
            text-align: center;
            padding: 15px;
            background: #e8f5e9;
            color: #2e7d32;
            border-radius: 12px;
            margin-bottom: 20px;
            font-weight: 600;
        }
        
        .error-message {
            text-align: center;
            padding: 15px;
            background: #ffebee;
            color: #c62828;
            border-radius: 12px;
            margin-bottom: 20px;
            font-weight: 600;
        }
        
        .loading {
            text-align: center;
            color: #666;
            margin: 20px 0;
        }
        
        .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #4facfe;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 20px auto;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        @media (max-width: 480px) {
            .container {
                padding: 25px;
            }
            
            .room-name {
                font-size: 24px;
            }
            
            .volume-value {
                font-size: 36px;
            }
            
            .volume-btn {
                padding: 15px;
                font-size: 20px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        {% if error %}
        <div class="error-message">
            ❌ {{ error }}
        </div>
        {% else %}
        <div class="status">
            <div class="status-icon">
                {% if logo_url %}
                <img src="{{ logo_url }}" alt="Sender Logo" onerror="this.style.display='none'; this.parentElement.innerHTML='📻';">
                {% else %}
                📻
                {% endif %}
            </div>
            <div class="room-name">{{ room_display }}</div>
            {% if favorite_name %}
            <div class="favorite-name">{{ favorite_name }}</div>
            {% endif %}
        </div>
        
        {% if status_message %}
        <div class="status-message">
            ✅ {{ status_message }}
        </div>
        {% endif %}
        
        <div class="current-track">
            <div class="now-playing-label">Jetzt läuft</div>
            <div class="track-info">
                <div class="track-details">
                    <div class="track-title" id="track-title">{{ track_title }}</div>
                    <div class="track-artist" id="track-artist">{{ track_artist }}</div>
                </div>
            </div>
        </div>
        
        <div class="volume-control">
            <div class="volume-label">Lautstärke</div>
            <div class="volume-display">
                <div class="volume-value" id="volume-display">{{ volume }}%</div>
            </div>
            <div class="volume-buttons">
                <button class="volume-btn" onclick="changeVolume(-2)" id="vol-down">
                    🔉 -2
                </button>
                <button class="volume-btn" onclick="changeVolume(2)" id="vol-up">
                    🔊 +2
                </button>
            </div>
            {% if show_stop %}
            <button class="stop-btn" onclick="stopPlayback()" id="stop-btn">
                ⏸ Stoppen
            </button>
            {% endif %}
        </div>
        {% endif %}
    </div>
    
    <script>
        const room = "{{ room }}";
        let currentVolume = {{ volume }};
        
        // Update track info every 5 seconds
        setInterval(updateTrackInfo, 5000);
        
        function updateTrackInfo() {
            fetch(`/current_track?room=${room}`)
                .then(res => res.json())
                .then(data => {
                    if (!data.error) {
                        document.getElementById('track-title').textContent = data.title || 'Unbekannt';
                        document.getElementById('track-artist').textContent = data.artist || '';
                        if (data.volume !== undefined) {
                            currentVolume = data.volume;
                            document.getElementById('volume-display').textContent = currentVolume + '%';
                        }
                    }
                })
                .catch(err => console.error('Update failed:', err));
        }
        
        function changeVolume(delta) {
            const newVolume = Math.max(0, Math.min(100, currentVolume + delta));
            
            // Disable buttons während request
            document.getElementById('vol-up').disabled = true;
            document.getElementById('vol-down').disabled = true;
            
            fetch(`/volume?room=${room}&volume=${newVolume}`)
                .then(res => res.json())
                .then(data => {
                    if (data.status === 'success') {
                        currentVolume = newVolume;
                        document.getElementById('volume-display').textContent = newVolume + '%';
                    }
                })
                .catch(err => console.error('Volume change failed:', err))
                .finally(() => {
                    document.getElementById('vol-up').disabled = false;
                    document.getElementById('vol-down').disabled = false;
                });
        }
        
        function stopPlayback() {
            const stopBtn = document.getElementById('stop-btn');
            if (stopBtn) {
                stopBtn.disabled = true;
                stopBtn.textContent = '⏳ Stoppe...';
            }
            
            fetch(`/stop?room=${room}`)
                .then(res => res.json())
                .then(data => {
                    if (data.status === 'success') {
                        // Seite neu laden um Status zu aktualisieren
                        window.location.reload();
                    }
                })
                .catch(err => {
                    console.error('Stop failed:', err);
                    if (stopBtn) {
                        stopBtn.disabled = false;
                        stopBtn.textContent = '⏸ Stoppen';
                    }
                });
        }
    </script>
</body>
</html>
"""

def register_routes(app, service, rooms):
    
    @app.route('/')
    def index():
        """Dashboard mit Übersicht aller Räume"""
        return """
        <!DOCTYPE html>
        <html lang="de">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
            <title>Sonos Dashboard</title>
            <style>
                * {
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }
                
                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                    min-height: 100vh;
                    padding: 20px;
                }
                
                .header {
                    text-align: center;
                    color: white;
                    margin-bottom: 40px;
                    animation: fadeIn 0.5s ease;
                }
                
                .header h1 {
                    font-size: 36px;
                    font-weight: 700;
                    margin-bottom: 10px;
                    text-shadow: 0 2px 10px rgba(0,0,0,0.2);
                }
                
                .header p {
                    font-size: 16px;
                    opacity: 0.9;
                }
                
                .rooms-grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                    gap: 20px;
                    max-width: 1200px;
                    margin: 0 auto;
                }
                
                .room-card {
                    background: white;
                    border-radius: 20px;
                    padding: 25px;
                    box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                    transition: all 0.3s ease;
                    animation: slideUp 0.5s ease;
                    cursor: pointer;
                }
                
                .room-card:hover {
                    transform: translateY(-5px);
                    box-shadow: 0 15px 40px rgba(0,0,0,0.3);
                }
                
                .room-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 20px;
                }
                
                .room-icon {
                    font-size: 40px;
                }
                
                .room-name {
                    font-size: 24px;
                    font-weight: 700;
                    color: #333;
                }
                
                .room-status {
                    display: inline-block;
                    padding: 5px 12px;
                    border-radius: 20px;
                    font-size: 12px;
                    font-weight: 600;
                    text-transform: uppercase;
                }
                
                .status-playing {
                    background: #e8f5e9;
                    color: #2e7d32;
                }
                
                .status-stopped {
                    background: #f5f5f5;
                    color: #999;
                }
                
                .status-loading {
                    background: #fff3e0;
                    color: #f57c00;
                }
                
                .now-playing {
                    margin-top: 15px;
                    padding-top: 15px;
                    border-top: 2px solid #f5f5f5;
                }
                
                .track-title {
                    font-size: 16px;
                    font-weight: 600;
                    color: #333;
                    margin-bottom: 5px;
                    overflow: hidden;
                    text-overflow: ellipsis;
                    white-space: nowrap;
                }
                
                .track-artist {
                    font-size: 14px;
                    color: #666;
                    overflow: hidden;
                    text-overflow: ellipsis;
                    white-space: nowrap;
                }
                
                .volume-info {
                    margin-top: 10px;
                    font-size: 14px;
                    color: #4facfe;
                    font-weight: 600;
                }
                
                .loading-spinner {
                    display: inline-block;
                    width: 20px;
                    height: 20px;
                    border: 3px solid #f3f3f3;
                    border-top: 3px solid #4facfe;
                    border-radius: 50%;
                    animation: spin 1s linear infinite;
                }
                
                .error-message {
                    text-align: center;
                    padding: 20px;
                    background: white;
                    border-radius: 15px;
                    color: #c62828;
                    max-width: 500px;
                    margin: 0 auto;
                }
                
                @keyframes fadeIn {
                    from { opacity: 0; }
                    to { opacity: 1; }
                }
                
                @keyframes slideUp {
                    from {
                        opacity: 0;
                        transform: translateY(20px);
                    }
                    to {
                        opacity: 1;
                        transform: translateY(0);
                    }
                }
                
                @keyframes spin {
                    0% { transform: rotate(0deg); }
                    100% { transform: rotate(360deg); }
                }
                
                @media (max-width: 768px) {
                    .rooms-grid {
                        grid-template-columns: 1fr;
                    }
                    
                    .header h1 {
                        font-size: 28px;
                    }
                }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🎵 Sonos Dashboard</h1>
                <p>Übersicht aller Räume</p>
            </div>
            
            <div class="rooms-grid" id="rooms-grid">
                <div class="error-message">
                    <div class="loading-spinner"></div>
                    <p style="margin-top: 10px;">Lade Räume...</p>
                </div>
            </div>
            
            <script>
                const rooms = {
                    'buero': { name: 'Büro', icon: '💼' },
                    'bad': { name: 'Bad', icon: '🛁' },
                    'kueche': { name: 'Küche', icon: '🍳' },
                    'schlafzimmer': { name: 'Schlafzimmer', icon: '🛏️' },
                    'leni': { name: 'Lenis Zimmer', icon: '🧸' },
                    'wohnzimmer': { name: 'Wohnzimmer', icon: '🛋️' }
                };
                
                async function loadRooms() {
                    const grid = document.getElementById('rooms-grid');
                    grid.innerHTML = '';
                    
                    for (const [roomKey, roomInfo] of Object.entries(rooms)) {
                        const card = createRoomCard(roomKey, roomInfo);
                        grid.appendChild(card);
                        loadRoomStatus(roomKey, card);
                    }
                }
                
                function createRoomCard(roomKey, roomInfo) {
                    const card = document.createElement('div');
                    card.className = 'room-card';
                    card.onclick = () => window.location.href = `/room/${roomKey}`;
                    
                    card.innerHTML = `
                        <div class="room-header">
                            <div>
                                <div class="room-icon">${roomInfo.icon}</div>
                                <div class="room-name">${roomInfo.name}</div>
                            </div>
                            <span class="room-status status-loading">
                                <div class="loading-spinner"></div>
                            </span>
                        </div>
                        <div class="now-playing" id="playing-${roomKey}" style="display: none;">
                            <div class="track-title" id="title-${roomKey}">-</div>
                            <div class="track-artist" id="artist-${roomKey}">-</div>
                            <div class="volume-info" id="volume-${roomKey}">🔊 -</div>
                        </div>
                    `;
                    
                    return card;
                }
                
                async function loadRoomStatus(roomKey, card) {
                    try {
                        const response = await fetch(`/current_track?room=${roomKey}`);
                        const data = await response.json();
                        
                        const statusBadge = card.querySelector('.room-status');
                        const nowPlaying = card.querySelector(`#playing-${roomKey}`);
                        const titleEl = card.querySelector(`#title-${roomKey}`);
                        const artistEl = card.querySelector(`#artist-${roomKey}`);
                        const volumeEl = card.querySelector(`#volume-${roomKey}`);
                        
                        if (!data.error && data.state === 'PLAYING') {
                            statusBadge.className = 'room-status status-playing';
                            statusBadge.textContent = '▶ Läuft';
                            
                            nowPlaying.style.display = 'block';
                            titleEl.textContent = data.title || 'Unbekannt';
                            artistEl.textContent = data.artist || '';
                            volumeEl.textContent = `🔊 ${data.volume}%`;
                        } else {
                            statusBadge.className = 'room-status status-stopped';
                            statusBadge.textContent = '⏸ Gestoppt';
                            nowPlaying.style.display = 'none';
                        }
                    } catch (error) {
                        console.error(`Fehler beim Laden von ${roomKey}:`, error);
                        const statusBadge = card.querySelector('.room-status');
                        statusBadge.className = 'room-status status-stopped';
                        statusBadge.textContent = '⚠ Offline';
                    }
                }
                
                // Initial laden
                loadRooms();
                
                // Auto-refresh alle 10 Sekunden
                setInterval(loadRooms, 10000);
            </script>
        </body>
        </html>
        """
    
    @app.route('/room/<room_key>')
    def room_detail(room_key):
        """Raum-Detail-Seite mit Steuerung (ohne erneutes Abspielen)"""
        if room_key not in rooms:
            return "Raum nicht gefunden", 404
        
        room_display = rooms[room_key]
        speaker = service.get_speaker(room_key)
        
        if not speaker:
            return render_template_string(PLAY_PAGE_TEMPLATE,
                error=f'Raum "{room_key}" nicht erreichbar',
                room=room_key,
                room_display=room_display,
                volume=0,
                track_title="Offline",
                track_artist="",
                logo_url=None,
                show_stop=False
            ), 503
        
        try:
            # Aktuellen Status holen (OHNE neu abzuspielen!)
            track = speaker.get_current_track_info()
            transport = speaker.get_current_transport_info()
            
            # Versuche Logo zu laden falls Track-Titel verfügbar
            logo_url = None
            track_title = track.get('title', 'Nichts')
            if track_title and track_title != 'Nichts':
                logo_url = get_radio_logo(track_title)
            
            is_playing = transport.get('current_transport_state') == 'PLAYING'
            
            return render_template_string(PLAY_PAGE_TEMPLATE,
                error=None,
                room=room_key,
                room_display=room_display,
                favorite_name=None,
                status_message=None,
                volume=speaker.volume,
                track_title=track_title,
                track_artist=track.get('artist', ''),
                logo_url=logo_url,
                show_stop=is_playing
            )
            
        except Exception as e:
            logging.error(f"Fehler beim Laden von Raum {room_key}: {e}")
            return render_template_string(PLAY_PAGE_TEMPLATE,
                error=str(e),
                room=room_key,
                room_display=room_display,
                volume=0,
                track_title="Fehler",
                track_artist="",
                logo_url=None,
                show_stop=False
            ), 500
    
    @app.route('/play', methods=['GET'])
    def play_music():
        """Spielt einen Favoriten und zeigt schöne UI"""
        room = request.args.get('room')
        favorite_index = request.args.get('favorite')
        favorite_name = request.args.get('name')
        volume_param = request.args.get('volume')
        
        # Für API-Calls (z.B. von NFC-Tags) JSON zurückgeben
        if request.headers.get('Accept') == 'application/json':
            return play_music_api()
        
        # Parameter validieren
        if not room or (not favorite_index and not favorite_name):
            return render_template_string(PLAY_PAGE_TEMPLATE,
                error="Fehlende Parameter: room und (favorite oder name) erforderlich",
                room="Fehler",
                room_display="Fehler",
                volume=0,
                track_title="",
                track_artist="",
                logo_url=None
            ), 400
        
        speaker = service.get_speaker(room)
        if not speaker:
            return render_template_string(PLAY_PAGE_TEMPLATE,
                error=f'Raum "{room}" nicht gefunden',
                room=room,
                room_display=rooms.get(room, room),
                volume=0,
                track_title="",
                track_artist="",
                logo_url=None
            ), 404
        
        try:
            # Lautstärke setzen
            if volume_param:
                vol = int(volume_param)
                if 0 <= vol <= 100:
                    speaker.volume = vol
            
            # Favoriten laden
            favorites = service.get_favorites(speaker)
            if not favorites:
                return render_template_string(PLAY_PAGE_TEMPLATE,
                    error="Keine Favoriten gefunden",
                    room=room,
                    room_display=rooms.get(room, room),
                    volume=speaker.volume,
                    track_title="",
                    track_artist=""
                ), 404
            
            # Favorit auswählen
            selected_fav = None
            if favorite_index is not None:
                index = int(favorite_index)
                if 0 <= index < len(favorites):
                    selected_fav = favorites[index]
            elif favorite_name:
                name_lower = favorite_name.lower()
                for fav in favorites:
                    if name_lower in fav.title.lower():
                        selected_fav = fav
                        break
            
            if not selected_fav:
                return render_template_string(PLAY_PAGE_TEMPLATE,
                    error="Favorit nicht gefunden",
                    room=room,
                    room_display=rooms.get(room, room),
                    volume=speaker.volume,
                    track_title="",
                    track_artist="",
                    logo_url=None
                ), 404
            
            # Musik abspielen
            fav_title = selected_fav.title
            logging.info(f"Spiele '{fav_title}' im Raum {room}")
            
            # Logo holen
            logo_url = get_radio_logo(fav_title)
            
            speaker.clear_queue()
            speaker.add_to_queue(selected_fav)
            speaker.play_from_queue(0)
            
            # Track-Info holen
            import time
            time.sleep(1)  # Kurz warten bis Wiedergabe startet
            track = speaker.get_current_track_info()
            
            return render_template_string(PLAY_PAGE_TEMPLATE,
                error=None,
                room=room,
                room_display=rooms.get(room, room),
                favorite_name=fav_title,
                status_message=f'"{fav_title}" wird abgespielt',
                volume=speaker.volume,
                track_title=track.get('title', fav_title),
                track_artist=track.get('artist', ''),
                logo_url=logo_url
            )
            
        except Exception as e:
            logging.error(f"Fehler beim Abspielen: {e}")
            return render_template_string(PLAY_PAGE_TEMPLATE,
                error=str(e),
                room=room,
                room_display=rooms.get(room, room),
                volume=speaker.volume if speaker else 0,
                track_title="",
                track_artist="",
                logo_url=None
            ), 500
    
    def play_music_api():
        """API-Version für JSON-Responses"""
        room = request.args.get('room')
        favorite_index = request.args.get('favorite')
        favorite_name = request.args.get('name')
        volume_param = request.args.get('volume')
        
        if not room or (not favorite_index and not favorite_name):
            return jsonify({'error': 'Fehlende Parameter'}), 400
        
        speaker = service.get_speaker(room)
        if not speaker:
            return jsonify({'error': f'Raum "{room}" nicht gefunden'}), 404
        
        try:
            if volume_param:
                speaker.volume = int(volume_param)
            
            favorites = service.get_favorites(speaker)
            if not favorites:
                return jsonify({'error': 'Keine Favoriten gefunden'}), 404
            
            selected_fav = None
            if favorite_index is not None:
                index = int(favorite_index)
                if 0 <= index < len(favorites):
                    selected_fav = favorites[index]
            elif favorite_name:
                name_lower = favorite_name.lower()
                for fav in favorites:
                    if name_lower in fav.title.lower():
                        selected_fav = fav
                        break
            
            if not selected_fav:
                return jsonify({'error': 'Favorit nicht gefunden'}), 404
            
            speaker.clear_queue()
            speaker.add_to_queue(selected_fav)
            speaker.play_from_queue(0)
            
            return jsonify({
                'status': 'success',
                'room': room,
                'favorite': selected_fav.title,
                'volume': speaker.volume
            })
            
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/favorites', methods=['GET'])
    def list_favorites():
        """Zeigt Favoriten für einen Raum"""
        room = request.args.get('room')
        if not room:
            return jsonify({'error': 'Raum-Parameter fehlt'}), 400
        
        speaker = service.get_speaker(room)
        if not speaker:
            return jsonify({'error': f'Raum nicht gefunden'}), 404
        
        try:
            favorites = service.get_favorites(speaker)
            fav_list = []
            for i, fav in enumerate(favorites):
                fav_list.append({
                    'index': i,
                    'title': fav.title,
                    'description': fav.description if hasattr(fav, 'description') else '',
                    'url_name': f'http://192.168.0.55:5000/play?room={room}&name={fav.title}',
                    'url_index': f'http://192.168.0.55:5000/play?room={room}&favorite={i}'
                })
            
            return jsonify({'room': room, 'count': len(fav_list), 'favorites': fav_list})
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/current_track', methods=['GET'])
    def current_track():
        """Zeigt aktuell spielenden Track"""
        room = request.args.get('room')
        if not room:
            return jsonify({'error': 'Raum-Parameter fehlt'}), 400
        
        speaker = service.get_speaker(room)
        if not speaker:
            return jsonify({'error': 'Raum nicht gefunden'}), 404
        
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
    
    @app.route('/volume', methods=['GET'])
    def set_volume():
        """Setzt Lautstärke"""
        room = request.args.get('room')
        volume = request.args.get('volume')
        
        if not room or not volume:
            return jsonify({'error': 'Parameter fehlen'}), 400
        
        speaker = service.get_speaker(room)
        if not speaker:
            return jsonify({'error': 'Raum nicht gefunden'}), 404
        
        try:
            vol = int(volume)
            if 0 <= vol <= 100:
                speaker.volume = vol
                return jsonify({'status': 'success', 'room': room, 'volume': vol})
            else:
                return jsonify({'error': 'Lautstärke muss 0-100 sein'}), 400
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/discover')
    def discover():
        """Zeigt alle Sonos-Speaker"""
        try:
            import soco
            speakers = soco.discover(timeout=3)
            if speakers:
                speaker_list = [
                    {'name': s.player_name, 'ip': s.ip_address}
                    for s in speakers
                ]
                return jsonify({'speakers': speaker_list, 'count': len(speaker_list)})
            return jsonify({'message': 'Keine Speaker gefunden'}), 404
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/stop', methods=['GET'])
    def stop_music():
        """Stoppt Wiedergabe"""
        room = request.args.get('room')
        if not room:
            return jsonify({'error': 'Raum-Parameter fehlt'}), 400
        
        speaker = service.get_speaker(room)
        if not speaker:
            return jsonify({'error': 'Raum nicht gefunden'}), 404
        
        try:
            speaker.pause()
            return jsonify({'status': 'success', 'message': f'Gestoppt in {room}'})
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/rooms')
    def show_rooms():
        """Zeigt konfigurierte Räume"""
        return jsonify({'configured_rooms': rooms})