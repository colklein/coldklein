from flask import Flask, render_template_string, jsonify
import requests
from datetime import datetime, timedelta
import os
import socket
from threading import Thread

app = Flask(__name__)

# === CONFIGURATION ===
API_KEY = os.environ.get("FOOTBALL_API_KEY", "a4c18526421041bfa3d68a9c2e9dadd8")
BASE_URL = "https://api.football-data.org/v4"
HEADERS = {"X-Auth-Token": API_KEY}

cache = {}

def get_data(endpoint, params=None, ttl=300):
    param_str = str(sorted(params.items())) if params else ""
    key = f"{endpoint}:{param_str}"
    now = datetime.now()
    
    if key in cache and (now - cache[key]["time"]) < timedelta(seconds=ttl):
        return cache[key]["data"]

    try:
        r = requests.get(f"{BASE_URL}/{endpoint}", headers=HEADERS, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        cache[key] = {"data": data, "time": now}
        return data
    except Exception as e:
        return cache.get(key, {}).get("data")

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

# ====================== PREMIUM UI TEMPLATE ======================
html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Calvin Creations | PL Hub</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700&display=swap');
        
        :root {
            --primary: #3d195b;
            --accent: #00ff85;
            --danger: #ff004e;
            --glass: rgba(255, 255, 255, 0.05);
            --border: rgba(255, 255, 255, 0.1);
        }

        body {
            font-family: 'Poppins', sans-serif;
            background: radial-gradient(circle at top, #1a0b2e 0%, #050505 100%);
            color: #fff;
            margin: 0;
            padding: 0;
            min-height: 100vh;
        }

        header {
            background: rgba(61, 25, 91, 0.8);
            backdrop-filter: blur(10px);
            padding: 1.5rem;
            text-align: center;
            border-bottom: 1px solid var(--accent);
            position: sticky;
            top: 0;
            z-index: 1000;
        }

        .logo { font-weight: 700; font-size: 1.8rem; letter-spacing: 1px; }
        .logo span { color: var(--accent); }

        .container {
            max-width: 1200px;
            margin: auto;
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 25px;
            padding: 25px;
        }

        .search-bar {
            grid-column: 1 / -1;
            padding: 12px 20px;
            border-radius: 30px;
            border: 1px solid var(--border);
            background: var(--glass);
            color: white;
            width: 100%;
            box-sizing: border-box;
            margin-bottom: 10px;
            font-size: 1rem;
        }

        .card {
            background: var(--glass);
            backdrop-filter: blur(5px);
            border: 1px solid var(--border);
            border-radius: 20px;
            padding: 20px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.3);
        }

        h2 { font-size: 1.2rem; color: var(--accent); margin-bottom: 20px; display: flex; align-items: center; gap: 10px; }

        .match-card {
            background: rgba(0,0,0,0.2);
            border-radius: 15px;
            padding: 15px;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            transition: transform 0.2s;
        }
        .match-card:hover { transform: translateY(-3px); background: rgba(255,255,255,0.05); }

        .team-info { display: flex; align-items: center; gap: 12px; width: 40%; }
        .team-info.away { justify-content: flex-end; text-align: right; }
        .crest { width: 35px; height: 35px; object-fit: contain; }

        .score-box {
            background: #000;
            padding: 8px 15px;
            border-radius: 10px;
            font-weight: 700;
            color: var(--accent);
            text-align: center;
            min-width: 60px;
        }

        .live-dot {
            height: 10px; width: 10px; background: var(--danger);
            border-radius: 50%; display: inline-block;
            box-shadow: 0 0 10px var(--danger);
            animation: pulse 1.5s infinite;
        }

        table { width: 100%; border-collapse: collapse; }
        th { text-align: left; font-size: 0.8rem; color: #888; padding: 10px; }
        td { padding: 12px 10px; border-bottom: 1px solid var(--border); font-size: 0.9rem; }
        .pos { color: var(--accent); font-weight: 700; }

        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.4; } 100% { opacity: 1; } }
        
        @media (max-width: 900px) {
            .container { grid-template-columns: 1fr; }
            .team-info span { display: none; }
            .team-info { width: auto; }
        }
    </style>
</head>
<body>
    <header><div class="logo">CALVIN <span>CREATIONS</span></div></header>

    <div class="container">
        <input type="text" id="teamSearch" class="search-bar" placeholder="Search for a team..." onkeyup="filterTeams()">
        <main>
            <div class="card">
                <h2><span class="live-dot"></span> LIVE ACTION</h2>
                <div id="live-list">Loading live scores...</div>
            </div>
            <div class="card">
                <h2>FIXTURES & RESULTS</h2>
                <div id="fixture-list">Loading matches...</div>
            </div>
        </main>

        <aside>
            <div class="card">
                <h2>LEAGUE TABLE</h2>
                <table id="standings-table">
                    <thead><tr><th>#</th><th>Team</th><th>GD</th><th>PTS</th></tr></thead>
                    <tbody id="standings-body"></tbody>
                </table>
            </div>
            <div class="card" style="margin-top:20px;">
                <h2>GOLDEN BOOT</h2>
                <div id="scorers-list"></div>
            </div>
        </aside>
    </div>

    <script>
        async function updateDashboard() {
            try {
                const [live, upcoming, recent, standings, scorers] = await Promise.all([
                    fetch('/api/live').then(r => r.json()),
                    fetch('/api/upcoming').then(r => r.json()),
                    fetch('/api/recent').then(r => r.json()),
                    fetch('/api/standings').then(r => r.json()),
                    fetch('/api/scorers').then(r => r.json())
                ]);

                document.getElementById('live-list').innerHTML = live.length ? live.map(m => matchTemplate(m, true)).join('') : '<p style="text-align:center; opacity:0.5;">No live games right now.</p>';
                document.getElementById('fixture-list').innerHTML = [...upcoming, ...recent].map(m => matchTemplate(m, false)).join('');
                document.getElementById('standings-body').innerHTML = standings.map(row => `
                    <tr class="table-row" data-team="${row.team.name.toLowerCase()}">
                        <td class="pos">${row.position}</td>
                        <td><img src="${row.team.crest}" class="crest" style="width:20px; height:20px; vertical-align:middle;"> ${row.team.shortName}</td>
                        <td>${row.goalDifference}</td>
                        <td><strong>${row.points}</strong></td>
                    </tr>`).join('');
                document.getElementById('scorers-list').innerHTML = scorers.slice(0, 5).map(s => `
                    <div style="display:flex; justify-content:space-between; padding:10px 0; border-bottom:1px solid var(--border);">
                        <span>${s.player.name}<br><small style="color:#888">${s.team.shortName}</small></span>
                        <span style="color:var(--accent); font-weight:700;">${s.goals}</span>
                    </div>`).join('');
            } catch (e) { console.error("Update failed", e); }
        }

        function matchTemplate(m, isLive) {
            return `<div class="match-card" data-teams="${m.homeTeam.name.toLowerCase()} ${m.awayTeam.name.toLowerCase()}">
                <div class="team-info"><img src="${m.homeTeam.crest}" class="crest"><span>${m.homeTeam.shortName}</span></div>
                <div style="text-align:center"><div class="score-box">${m.score.fullTime.home ?? 0} - ${m.score.fullTime.away ?? 0}</div>
                <small style="font-size:0.7rem; color:${isLive ? 'var(--danger)' : '#888'}">${isLive ? 'LIVE' : m.formattedTime}</small></div>
                <div class="team-info away"><span>${m.awayTeam.shortName}</span><img src="${m.awayTeam.crest}" class="crest"></div></div>`;
        }

        function filterTeams() {
            const query = document.getElementById('teamSearch').value.toLowerCase();
            document.querySelectorAll('.match-card').forEach(card => card.style.display = card.getAttribute('data-teams').includes(query) ? 'flex' : 'none');
            document.querySelectorAll('.table-row').forEach(row => row.style.display = row.getAttribute('data-team').includes(query) ? 'table-row' : 'none');
        }

        updateDashboard();
        setInterval(updateDashboard, 30000);
    </script>
</body>
</html>
"""

# ====================== API ROUTES ======================

@app.route("/")
def home():
    return render_template_string(html_template)

@app.route("/api/standings")
def api_standings():
    data = get_data("competitions/PL/standings")
    return jsonify(data["standings"][0]["table"] if data else [])

@app.route("/api/live")
def api_live():
    data = get_data("competitions/PL/matches", {"status": "IN_PLAY"})
    return jsonify(format_times(data.get("matches", []) if data else []))

@app.route("/api/upcoming")
def api_upcoming():
    data = get_data("competitions/PL/matches", {"status": "SCHEDULED", "limit": 10})
    return jsonify(format_times(data.get("matches", []) if data else []))

@app.route("/api/recent")
def api_recent():
    data = get_data("competitions/PL/matches", {"status": "FINISHED", "limit": 10})
    matches = data.get("matches", [])[::-1] if data else []
    return jsonify(format_times(matches))

@app.route("/api/scorers")
def api_scorers():
    data = get_data("competitions/PL/scorers")
    return jsonify(data.get("scorers", []) if data else [])

def format_times(matches):
    for m in matches:
        try:
            dt = datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00"))
            m["formattedTime"] = dt.strftime("%d %b • %H:%M")
        except: m["formattedTime"] = "TBD"
    return matches

if __name__ == "__main__":
    my_ip = get_local_ip()
    print("\n" + "★"*40)
    print("🚀 CALVIN CREATIONS HUB IS ONLINE")
    print("★"*40)
    print(f"➜ Computer:  http://localhost:5000")
    print(f"➜ WiFi User: http://{my_ip}:5000")
    print("★"*40 + "\n")
    
    # Use your ACTUAL IP here to let others connect
    app.run(host='192.168.100.45', port=5000)
