#!/usr/bin/env python3
"""
Di Voice UI - Panel Web Interactivo de Texto a Voz (TTS)
Diseño Premium con soporte para Edge-TTS (324 voces) y Piper Local.
Permite escribir o pegar texto, seleccionar voz, velocidad y reproducirlo al instante.
"""

import os
import sys
import json
import hashlib
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT = 38090
HABLA_SCRIPT = "/home/dhamit/habla.sh"
HISTORY_FILE = os.path.expanduser("~/.di_speech_history.json")
AUDIO_CACHE_DIR = "/tmp/di_studio_cache"
os.makedirs(AUDIO_CACHE_DIR, exist_ok=True)

VOICE_MAP = {
    "colombia": "es-CO-SalomeNeural",
    "gonzalo": "es-CO-GonzaloNeural",
    "chile": "es-CL-CatalinaNeural",
    "lorenzo": "es-CL-LorenzoNeural",
    "mexico": "es-MX-DaliaNeural",
    "jorge": "es-MX-JorgeNeural",
    "argentina": "es-AR-ElenaNeural",
    "tomas": "es-AR-TomasNeural",
    "espana": "es-ES-ElviraNeural",
    "alvaro": "es-ES-AlvaroNeural",
    "usa": "en-US-JennyNeural",
    "guy": "en-US-GuyNeural"
}

def synthesize_text(text, voice_key, speed_val):
    clean_text = text.strip()
    text_hash = hashlib.md5(f"{clean_text}_{voice_key}_{speed_val}".encode("utf-8")).hexdigest()[:12]
    dest_wav = os.path.join(AUDIO_CACHE_DIR, f"speech_{text_hash}.wav")
    
    if os.path.exists(dest_wav) and os.path.getsize(dest_wav) > 0:
        return text_hash, dest_wav

    try:
        sp = float(speed_val)
        rate_pct = int((sp - 1.0) * 100)
        rate_str = f"+{rate_pct}%" if rate_pct >= 0 else f"{rate_pct}%"
    except Exception:
        rate_str = "+0%"

    if voice_key == "piper":
        piper_bin = "/home/dhamit/piper/piper/piper"
        piper_model = "/home/dhamit/piper/es_ES-sharvard-medium.onnx"
        env = os.environ.copy()
        env["LD_LIBRARY_PATH"] = os.path.dirname(piper_bin)
        p = subprocess.Popen(
            [piper_bin, "--model", piper_model, "--output_file", dest_wav],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env
        )
        p.communicate(clean_text.encode("utf-8"), timeout=25)
    else:
        edge_voice = VOICE_MAP.get(voice_key, "es-CO-SalomeNeural")
        subprocess.run([
            "edge-tts",
            "--voice", edge_voice,
            "--rate", rate_str,
            "--text", clean_text,
            "--write-media", dest_wav
        ], check=True, timeout=30)

    return text_hash, dest_wav

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(entry):
    hist = load_history()
    hist.insert(0, entry)
    hist = hist[:20]  # Mantener últimos 20
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(hist, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

HTML_PAGE = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Di Studio · Síntesis de Voz Neuronal</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-base: #090D16;
            --bg-card: rgba(18, 24, 38, 0.78);
            --border-card: rgba(255, 255, 255, 0.08);
            --border-hover: rgba(99, 102, 241, 0.45);
            --text-main: #F8FAFC;
            --text-muted: #94A3B8;
            --accent-purple: #8B5CF6;
            --accent-indigo: #6366F1;
            --accent-glow: rgba(99, 102, 241, 0.4);
            --green-active: #10B981;
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            background-color: var(--bg-base);
            background-image: 
                radial-gradient(circle at 15% 10%, rgba(139, 92, 246, 0.08), transparent 40%),
                radial-gradient(circle at 85% 90%, rgba(99, 102, 241, 0.06), transparent 45%);
            color: var(--text-main);
            font-family: 'Plus Jakarta Sans', sans-serif;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            padding: 32px 16px;
        }

        .main-wrapper {
            width: 100%;
            max-width: 900px;
            display: flex;
            flex-direction: column;
            gap: 24px;
        }

        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-bottom: 20px;
            border-bottom: 1px solid var(--border-card);
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .logo-icon {
            width: 44px;
            height: 44px;
            background: linear-gradient(135deg, var(--accent-purple), var(--accent-indigo));
            border-radius: 14px;
            display: flex;
            justify-content: center;
            align-items: center;
            font-size: 22px;
            box-shadow: 0 4px 18px var(--accent-glow);
        }

        .brand-text h1 {
            font-size: 22px;
            font-weight: 800;
            letter-spacing: -0.4px;
        }

        .brand-text p {
            color: var(--text-muted);
            font-size: 13px;
        }

        .status-badge {
            background: rgba(16, 185, 129, 0.12);
            color: var(--green-active);
            border: 1px solid rgba(16, 185, 129, 0.25);
            padding: 6px 14px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 700;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .status-pulse {
            width: 8px; height: 8px;
            border-radius: 50%;
            background: var(--green-active);
            box-shadow: 0 0 10px rgba(16, 185, 129, 0.8);
            animation: pulse 1.8s infinite;
        }

        @keyframes pulse {
            0% { transform: scale(0.9); opacity: 0.8; }
            50% { transform: scale(1.2); opacity: 1; }
            100% { transform: scale(0.9); opacity: 0.8; }
        }

        /* Bento Panel */
        .panel {
            background: var(--bg-card);
            border: 1px solid var(--border-card);
            border-radius: 20px;
            padding: 26px;
            backdrop-filter: blur(16px);
            display: flex;
            flex-direction: column;
            gap: 20px;
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
        }

        .textarea-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .textarea-header label {
            font-size: 13px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: var(--text-muted);
        }

        .char-counter {
            font-family: 'JetBrains Mono', monospace;
            font-size: 12px;
            color: var(--text-muted);
        }

        textarea {
            width: 100%;
            height: 180px;
            background: rgba(0, 0, 0, 0.35);
            border: 1px solid var(--border-card);
            border-radius: 14px;
            color: white;
            padding: 16px;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 15px;
            line-height: 1.6;
            resize: vertical;
            outline: none;
            transition: border-color 0.2s, box-shadow 0.2s;
        }

        textarea:focus {
            border-color: var(--accent-indigo);
            box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.2);
        }

        /* Controles */
        .controls-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 16px;
        }

        .control-group {
            display: flex;
            flex-direction: column;
            gap: 8px;
        }

        .control-group label {
            font-size: 12px;
            font-weight: 600;
            color: var(--text-muted);
            text-transform: uppercase;
        }

        select, input[type="range"] {
            background: rgba(0, 0, 0, 0.35);
            border: 1px solid var(--border-card);
            border-radius: 12px;
            color: white;
            padding: 11px 14px;
            font-size: 14px;
            font-family: 'Plus Jakarta Sans', sans-serif;
            outline: none;
            cursor: pointer;
        }

        select:focus {
            border-color: var(--accent-indigo);
        }

        .speed-val-display {
            font-family: 'JetBrains Mono', monospace;
            font-weight: 700;
            color: var(--accent-purple);
            font-size: 13px;
        }

        /* Chips de texto rápido */
        .chips-row {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }

        .chip {
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid var(--border-card);
            padding: 6px 12px;
            border-radius: 10px;
            font-size: 12px;
            color: #CBD5E1;
            cursor: pointer;
            transition: all 0.2s;
        }
        .chip:hover {
            background: rgba(255, 255, 255, 0.08);
            border-color: var(--accent-indigo);
            color: white;
            transform: translateY(-1px);
        }

        /* Botón de acción principal */
        .action-row {
            display: flex;
            gap: 14px;
            align-items: center;
        }

        .btn-speak {
            flex: 1;
            background: linear-gradient(135deg, #7C3AED, #4F46E5);
            color: white;
            padding: 14px 24px;
            border: none;
            border-radius: 14px;
            font-size: 16px;
            font-weight: 800;
            letter-spacing: -0.2px;
            cursor: pointer;
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 10px;
            box-shadow: 0 6px 24px var(--accent-glow);
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        }
        .btn-speak:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(124, 58, 237, 0.6);
        }
        .btn-speak:active {
            transform: scale(0.98);
        }

        .btn-secondary {
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid var(--border-card);
            color: var(--text-main);
            padding: 14px 18px;
            border-radius: 14px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
        }
        .btn-secondary:hover {
            background: rgba(255, 255, 255, 0.08);
            border-color: rgba(255, 255, 255, 0.2);
        }

        /* Historial */
        .history-section {
            display: flex;
            flex-direction: column;
            gap: 12px;
            margin-top: 8px;
        }

        .history-title {
            font-size: 14px;
            font-weight: 700;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .history-list {
            display: flex;
            flex-direction: column;
            gap: 10px;
        }

        .history-card {
            background: rgba(0, 0, 0, 0.25);
            border: 1px solid var(--border-card);
            padding: 12px 16px;
            border-radius: 12px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 14px;
            transition: all 0.2s;
        }
        .history-card:hover {
            border-color: var(--border-hover);
            background: rgba(0, 0, 0, 0.4);
        }

        .history-text {
            font-size: 13px;
            color: #E2E8F0;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
            max-width: 650px;
        }

        .history-meta {
            font-family: 'JetBrains Mono', monospace;
            font-size: 11px;
            color: var(--accent-purple);
            white-space: nowrap;
        }

        .history-play {
            background: rgba(139, 92, 246, 0.15);
            border: 1px solid rgba(139, 92, 246, 0.3);
            color: #C4B5FD;
            width: 32px;
            height: 32px;
            border-radius: 8px;
            display: flex;
            justify-content: center;
            align-items: center;
            cursor: pointer;
            font-size: 12px;
            transition: all 0.2s;
        }
        .history-play:hover {
            background: var(--accent-purple);
            color: white;
            transform: scale(1.05);
        }

        .toast {
            position: fixed;
            bottom: 24px;
            right: 24px;
            background: linear-gradient(135deg, var(--accent-purple), var(--accent-indigo));
            color: white;
            padding: 12px 20px;
            border-radius: 12px;
            font-weight: 600;
            box-shadow: 0 8px 24px rgba(0,0,0,0.5);
            display: none;
            z-index: 2000;
            animation: slideIn 0.3s ease;
        }
        @keyframes slideIn {
            from { transform: translateY(20px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }
    </style>
</head>
<body>
    <div class="main-wrapper">
        <header>
            <div class="brand">
                <div class="logo-icon">🎙️</div>
                <div class="brand-text">
                    <h1>Di Speech Studio</h1>
                    <p>Síntesis vocal neuronal inteligente con Edge-TTS y Piper</p>
                </div>
            </div>
            <div class="status-badge">
                <span class="status-pulse"></span>
                <span>Motor Di Conectado</span>
            </div>
        </header>

        <div class="panel">
            <div class="textarea-header">
                <label>Texto a Reproducir</label>
                <span class="char-counter" id="char-counter">0 caracteres</span>
            </div>

            <textarea id="tts-input" placeholder="Escribe o pega aquí cualquier texto para que el sistema lo lea en voz alta..."></textarea>

            <div class="chips-row">
                <span class="chip" onclick="setSample('Todo el sistema está operativo y en perfecto estado.')">🟢 Sistema operativo</span>
                <span class="chip" onclick="setSample('El proceso de auditoría y análisis ha finalizado exitosamente.')">📊 Auditoría completada</span>
                <span class="chip" onclick="setSample('Atención: se ha detectado una nueva oferta válida de práctica laboral.')">💼 Oferta detectada</span>
                <span class="chip" onclick="setSample('Manage S S H se encuentra activo con todos los servidores conectados.')">🌐 ManageSSH en línea</span>
            </div>

            <div class="controls-grid">
                <div class="control-group">
                    <label>Voz Neuronal</label>
                    <select id="voice-select">
                        <option value="colombia" selected>🇨🇴 Salomé (Colombia - Recomendada)</option>
                        <option value="gonzalo">🇨🇴 Gonzalo (Colombia - Hombre)</option>
                        <option value="chile">🇨🇱 Catalina (Chile - Femenina)</option>
                        <option value="lorenzo">🇨🇱 Lorenzo (Chile - Masculino)</option>
                        <option value="mexico">🇲🇽 Dalia (México - Femenina)</option>
                        <option value="jorge">🇲🇽 Jorge (México - Masculino)</option>
                        <option value="argentina">🇦🇷 Elena (Argentina)</option>
                        <option value="tomas">🇦🇷 Tomás (Argentina)</option>
                        <option value="espana">🇪🇸 Elvira (España)</option>
                        <option value="alvaro">🇪🇸 Álvaro (España)</option>
                        <option value="usa">🇺🇸 Jenny (Inglés USA)</option>
                        <option value="guy">🇺🇸 Guy (Inglés USA)</option>
                        <option value="piper">🤖 Piper Local (Offline)</option>
                    </select>
                </div>

                <div class="control-group">
                    <div style="display:flex; justify-content:space-between;">
                        <label>Velocidad</label>
                        <span class="speed-val-display" id="speed-display">1.65x</span>
                    </div>
                    <input type="range" id="speed-range" min="0.8" max="2.0" step="0.05" value="1.65" oninput="updateSpeed(this.value)">
                </div>
            </div>

            <div style="display: flex; gap: 20px; align-items: center; flex-wrap: wrap; padding: 12px 16px; background: rgba(0,0,0,0.25); border-radius: 12px; border: 1px solid var(--border-card);">
                <label style="display: flex; align-items: center; gap: 8px; cursor: pointer; font-size: 13px; font-weight: 600;">
                    <input type="checkbox" id="chk-browser" checked style="width:16px; height:16px; accent-color: var(--accent-indigo);">
                    <span>🌐 Sonar en este Navegador (Móvil / PC)</span>
                </label>
                <label style="display: flex; align-items: center; gap: 8px; cursor: pointer; font-size: 13px; font-weight: 600;">
                    <input type="checkbox" id="chk-laptop" checked style="width:16px; height:16px; accent-color: var(--accent-indigo);">
                    <span>💻 Sonar en Laptop (VLC al 45%)</span>
                </label>
            </div>

            <!-- Reproductor Web Dinámico -->
            <div id="player-container" style="display: none; background: rgba(15, 23, 42, 0.85); border: 1px solid var(--accent-indigo); padding: 12px 16px; border-radius: 14px; box-shadow: 0 4px 20px var(--accent-glow);">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <span style="font-size: 12px; font-weight: 700; color: #a7f3d0;" id="player-title">🔊 Reproduciendo Audio Local</span>
                    <a id="player-download" href="#" download="voz_di.wav" style="color: var(--accent-purple); font-size: 12px; text-decoration: none; font-weight: 600;">⬇️ Descargar WAV</a>
                </div>
                <audio id="audio-player" controls style="width: 100%; outline: none; height: 38px;"></audio>
            </div>

            <div class="action-row">
                <button class="btn-secondary" onclick="pasteClipboard()">📋 Pegar</button>
                <button class="btn-secondary" onclick="clearText()">🗑️ Limpiar</button>
                <button class="btn-speak" id="btn-speak" onclick="speakText()">
                    <span>🔊</span>
                    <span>Reproducir en Voz Alta</span>
                </button>
            </div>
        </div>

        <div class="panel history-section">
            <div class="history-title">Últimos Mensajes Leídos</div>
            <div class="history-list" id="history-container">
                <p style="color:var(--text-muted); font-size:13px;">No hay historial reciente.</p>
            </div>
        </div>
    </div>

    <div class="toast" id="toast">Audio generado</div>

    <script>
        const input = document.getElementById("tts-input");
        const counter = document.getElementById("char-counter");

        input.addEventListener("input", () => {
            counter.textContent = `${input.value.length} caracteres`;
        });

        function updateSpeed(val) {
            document.getElementById("speed-display").textContent = `${parseFloat(val).toFixed(2)}x`;
        }

        function setSample(txt) {
            input.value = txt;
            counter.textContent = `${txt.length} caracteres`;
            input.focus();
        }

        async function pasteClipboard() {
            try {
                const text = await navigator.clipboard.readText();
                input.value = text;
                counter.textContent = `${text.length} caracteres`;
                showToast("Texto pegado");
            } catch (err) {
                input.focus();
            }
        }

        function clearText() {
            input.value = "";
            counter.textContent = "0 caracteres";
        }

        async function speakText(customText = null, customVoice = null) {
            const textToSpeak = customText || input.value.trim();
            if (!textToSpeak) {
                alert("Por favor ingresa un texto para leer.");
                return;
            }

            const voice = customVoice || document.getElementById("voice-select").value;
            const speed = document.getElementById("speed-range").value;
            const playBrowser = document.getElementById("chk-browser").checked;
            const playLaptop = document.getElementById("chk-laptop").checked;
            const btn = document.getElementById("btn-speak");

            btn.style.opacity = "0.7";
            btn.innerHTML = "<span>⏳</span> <span>Sintetizando...</span>";

            try {
                const res = await fetch("/api/speak", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        text: textToSpeak,
                        voice: voice,
                        speed: speed,
                        play_laptop: playLaptop
                    })
                });

                if (res.ok) {
                    const data = await res.json();
                    if (data.audio_url && playBrowser) {
                        const audioPlayer = document.getElementById("audio-player");
                        const playerBox = document.getElementById("player-container");
                        const playerTitle = document.getElementById("player-title");
                        const playerDownload = document.getElementById("player-download");

                        playerBox.style.display = "block";
                        playerTitle.textContent = `🔊 ${voice} · ${speed}x`;
                        audioPlayer.src = data.audio_url;
                        playerDownload.href = data.audio_url;
                        audioPlayer.play().catch(e => console.log("Reproducción automática:", e));
                    }
                    showToast(playLaptop ? "🎙️ Reproduciendo en Laptop y Navegador" : "🎙️ Reproduciendo en Navegador");
                    loadHistory();
                } else {
                    alert("Error al sintetizar voz");
                }
            } catch (e) {
                console.error(e);
            } finally {
                btn.style.opacity = "1";
                btn.innerHTML = "<span>🔊</span> <span>Reproducir en Voz Alta</span>";
            }
        }

        function playAudioDirect(audioId, text, voice) {
            if (audioId) {
                const audioPlayer = document.getElementById("audio-player");
                const playerBox = document.getElementById("player-container");
                playerBox.style.display = "block";
                audioPlayer.src = `/api/audio?id=${audioId}`;
                audioPlayer.play().catch(e => console.log(e));
                showToast(`Reproduciendo: ${voice}`);
            } else {
                speakText(text, voice);
            }
        }

        async function loadHistory() {
            try {
                const res = await fetch("/api/history");
                const data = await res.json();
                const container = document.getElementById("history-container");
                if (data.length === 0) {
                    container.innerHTML = "<p style='color:var(--text-muted); font-size:13px;'>No hay historial reciente.</p>";
                    return;
                }
                container.innerHTML = "";
                data.forEach(item => {
                    const card = document.createElement("div");
                    card.className = "history-card";
                    card.innerHTML = `
                        <div class="history-text" title="${escapeHtml(item.text)}">${escapeHtml(item.text)}</div>
                        <div class="history-meta">${item.voice} · ${item.speed}x</div>
                        <button class="history-play" title="Reproducir audio" onclick="playAudioDirect('${item.id || ''}', '${escapeQuotes(item.text)}', '${item.voice}')">▶</button>
                    `;
                    container.appendChild(card);
                });
            } catch (e) {}
        }

        function showToast(msg) {
            const t = document.getElementById("toast");
            t.textContent = msg;
            t.style.display = "block";
            setTimeout(() => { t.style.display = "none"; }, 3000);
        }

        function escapeHtml(str) {
            return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
        }
        function escapeQuotes(str) {
            return str.replace(/'/g, "\\\\'").replace(/"/g, '&quot;');
        }

        loadHistory();
    </script>
</body>
</html>
"""

class DiUIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/" or url.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
        elif url.path == "/api/history":
            hist = load_history()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(hist).encode("utf-8"))
        elif url.path == "/api/audio":
            query = parse_qs(url.query)
            audio_id = query.get("id", [""])[0]
            target_file = os.path.join(AUDIO_CACHE_DIR, f"speech_{audio_id}.wav")
            if os.path.exists(target_file):
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(os.path.getsize(target_file)))
                self.send_header("Cache-Control", "public, max-age=3600")
                self.end_headers()
                with open(target_file, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        url = urlparse(self.path)
        if url.path == "/api/speak":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            try:
                data = json.loads(body)
                text = data.get("text", "").strip()
                voice = data.get("voice", "colombia")
                speed = str(data.get("speed", "1.65"))
                play_laptop = bool(data.get("play_laptop", True))

                if text:
                    audio_id, audio_file = synthesize_text(text, voice, speed)

                    if play_laptop and os.path.exists(audio_file):
                        try:
                            out = subprocess.check_output([
                                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=noprint_wrappers=1:nokey=1", audio_file
                            ], stderr=subprocess.DEVNULL).decode().strip()
                            dur = int(float(out)) + 1
                        except Exception:
                            dur = 15
                        
                        env = os.environ.copy()
                        env["DISPLAY"] = ":0.0"
                        subprocess.Popen(["/home/dhamit/play_vlc_managed.sh", audio_file, str(dur)], env=env)

                    save_history({
                        "id": audio_id,
                        "text": text,
                        "voice": voice,
                        "speed": speed
                    })

                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "success": True,
                        "audio_id": audio_id,
                        "audio_url": f"/api/audio?id={audio_id}"
                    }).encode("utf-8"))
                else:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "Texto vacío"}).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return

def run():
    server = HTTPServer(("0.0.0.0", PORT), DiUIHandler)
    print("=" * 60)
    print(f"🎙️ Di Speech Studio corriendo en:")
    print(f"   👉 URL: http://localhost:{PORT}")
    print("=" * 60)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
        server.server_close()

if __name__ == "__main__":
    run()
