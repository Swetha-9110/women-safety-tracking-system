import logging, time
from datetime import datetime, timezone
from dotenv import load_dotenv  # optional convenience
from flask import Flask, jsonify, request
from alerts import dispatch_sos
from storage import store

try:
    load_dotenv()
except Exception:
    pass

logging.basicConfig(level=logging.INFO)
app = Flask(__name__)


@app.post("/api/contacts")
def add_contact():
    data = request.get_json(silent=True) or {}
    if not data.get("user_id") or not (data.get("phone") or data.get("push_token")):
        return jsonify(error="user_id and phone or push_token required"), 400
    store.add_contact(str(data["user_id"]), {"phone": data.get("phone"),
                                             "push_token": data.get("push_token")})
    return jsonify(ok=True), 201


@app.post("/api/location")
def update_location():
    data = request.get_json(silent=True) or {}
    try:
        user_id = str(data["user_id"])
        lat, lng = float(data["lat"]), float(data["lng"])
    except (KeyError, TypeError, ValueError):
        return jsonify(error="user_id, lat and lng are required"), 400
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return jsonify(error="coordinates out of range"), 400
    rec = {"lat": lat, "lng": lng, "updated_at": datetime.now(timezone.utc).isoformat()}
    store.save_location(user_id, rec)
    return jsonify(ok=True, location=rec)


@app.get("/api/location/<user_id>")
def get_location(user_id):
    rec = store.get_location(user_id)
    return (jsonify(rec), 200) if rec else (jsonify(error="unknown user"), 404)


@app.post("/api/sos")
def sos():
    data = request.get_json(silent=True) or {}
    if not data.get("user_id"):
        return jsonify(error="user_id required"), 400
    user_id = str(data["user_id"])
    start = time.perf_counter()
    loc = store.get_location(user_id) or {}
    contacts = store.get_contacts(user_id)
    msg = f"SOS from {user_id}. Last known location: {loc.get('lat')}, {loc.get('lng')}"
    results = dispatch_sos(contacts, msg)
    event_id = store.log_sos(user_id, loc, results)
    latency = round(time.perf_counter() - start, 3)
    logging.info("SOS %s dispatched in %.3fs", event_id, latency)
    return jsonify(ok=True, event_id=event_id, latency_seconds=latency, results=results), 202


@app.get("/health")
def health():
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
