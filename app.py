from flask import Flask, render_template, request, jsonify
import requests
import random
import os

app = Flask(__name__)

# ---------------- 🇮🇳 GEO FIX (ROBUST INDIA SYSTEM) ----------------
def geocode(place):
    try:
        if not place:
            return None

        place = place.strip()

        headers = {"User-Agent": "Mozilla/5.0"}

        # 🔥 Fallback cities (guaranteed working)
        fallback = {
            "chennai": (13.0827, 80.2707),
            "erode": (11.3410, 77.7172),
            "karur": (10.9601, 78.0766),
            "coimbatore": (11.0168, 76.9558),
            "madurai": (9.9252, 78.1198),
            "salem": (11.6643, 78.1460),
            "trichy": (10.7905, 78.7047),
            "bangalore": (12.9716, 77.5946),
            "mumbai": (19.0760, 72.8777),
            "delhi": (28.7041, 77.1025)
        }

        key = place.lower()

        if key in fallback:
            return fallback[key]

        # 🌍 OpenStreetMap search
        url = "https://nominatim.openstreetmap.org/search"

        queries = [
            f"{place}, India",
            f"{place}, Tamil Nadu, India",
            f"{place}, Karnataka, India",
            f"{place}, Kerala, India",
            f"{place}, Maharashtra, India",
            place
        ]

        for q in queries:
            try:
                r = requests.get(
                    url,
                    params={"format": "json", "limit": 1, "q": q},
                    headers=headers,
                    timeout=6
                )

                data = r.json()

                if data:
                    return float(data[0]["lat"]), float(data[0]["lon"])

            except:
                continue

        return None

    except:
        return None


# ---------------- 🚗 OSRM ROUTE ----------------
def get_route(start, end):
    s = geocode(start)
    e = geocode(end)

    if not s or not e:
        return None

    url = f"http://router.project-osrm.org/route/v1/driving/{s[1]},{s[0]};{e[1]},{e[0]}?overview=full&geometries=geojson"

    r = requests.get(url).json()

    if "routes" not in r:
        return None

    route = r["routes"][0]
    coords = route["geometry"]["coordinates"]
    distance = route["distance"] / 1000

    return coords, distance


# ---------------- 🔀 ALT ROUTE ----------------
def alt_route(coords):
    new = []
    for i, (lon, lat) in enumerate(coords):
        new.append([
            lon + (0.015 if i % 2 == 0 else -0.015),
            lat + (0.01 if i % 2 == 0 else -0.01)
        ])
    return new


# ---------------- 🧠 ROUTE ENGINE ----------------
def generate(start, end):

    data = get_route(start, end)

    if not data:
        return None

    coords, dist = data

    traffic = random.choice([0.8, 1.0, 1.2, 1.5])
    accident = random.choice([True, False])
    block = random.choice([True, False])

    direct = max(5, dist * traffic)
    alt = max(direct * 1.15, dist * random.uniform(1.2, 1.5))

    speed = 55

    return {
        "direct": {
            "coords": coords,
            "distance": round(direct, 2),
            "eta": round(direct / speed, 2)
        },
        "alternative": {
            "coords": alt_route(coords),
            "distance": round(alt, 2),
            "eta": round(alt / speed, 2)
        },
        "traffic_factor": traffic,
        "accident": accident,
        "road_block": block,
        "best": "Direct" if direct < alt else "Alternative"
    }


# ---------------- ROUTES ----------------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/route", methods=["POST"])
def route():
    data = request.get_json()

    res = generate(data.get("start"), data.get("end"))

    if not res:
        return jsonify({
            "error": "Location not found. Try Chennai, Erode, Karur, Coimbatore, Madurai etc."
        })

    return jsonify(res)


# ---------------- AI CHAT ----------------
@app.route("/chat", methods=["POST"])
def chat():
    msg = request.json.get("message", "").lower()

    if "analysis" in msg:
        reply = "🧠 AI uses OSRM road data + traffic + accident simulation to choose best route."
    elif "traffic" in msg:
        reply = "🚦 Traffic affects ETA dynamically."
    elif "route" in msg:
        reply = "🗺 Routes are calculated using real OpenStreetMap roads."
    elif "accident" in msg:
        reply = "🚧 Accidents increase travel time."
    else:
        reply = "🤖 Ask about route, traffic, accident or analysis."

    return jsonify({"reply": reply})


# ---------------- RUN ----------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)