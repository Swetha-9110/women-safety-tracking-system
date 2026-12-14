# Women Safety Tracking System

Real-time GPS tracking with one-tap SOS dispatch. When an SOS is triggered, the system sends alerts to all registered contacts over SMS (Twilio) and push (Firebase Cloud Messaging) in parallel.

## Features
- REST API for live location updates and lookup
- Trusted-contact registration (phone and/or push token)
- Parallel multi-channel SOS dispatch with per-channel delivery status
- Latency reported on every SOS event
- Optional Firebase Realtime Database persistence
- Log-only mode when credentials are missing, so it runs out of the box

## Architecture
```
Client app --POST /api/location--> Flask API --> Storage (memory / Firebase)
Client app --POST /api/sos------> Flask API --> dispatch_sos()
                                                 |-- Twilio SMS
                                                 `-- FCM push
```

## Setup
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # fill in credentials if you have them
python app.py
```

## API
| Method | Endpoint | Body | Purpose |
|---|---|---|---|
| POST | `/api/contacts` | `{user_id, phone?, push_token?}` | Add a trusted contact |
| POST | `/api/location` | `{user_id, lat, lng}` | Update live location |
| GET | `/api/location/<user_id>` | — | Get last known location |
| POST | `/api/sos` | `{user_id}` | Trigger SOS dispatch (returns 202) |
| GET | `/health` | — | Health check |

Example:
```bash
curl -X POST localhost:5000/api/sos -H "Content-Type: application/json" -d '{"user_id":"u1"}'
```

## Tests
```bash
pytest -q
```

## Notes
- Uptime and latency figures should be measured in your own deployment before quoting them.
- Never commit `serviceAccountKey.json` or `.env`.
