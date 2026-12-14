"""Storage layer. Uses Firebase Realtime Database when configured, otherwise in-memory."""
import os, threading, uuid
from datetime import datetime, timezone


class MemoryStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._locations, self._contacts, self._events = {}, {}, {}

    def save_location(self, user_id, rec):
        with self._lock:
            self._locations[user_id] = rec

    def get_location(self, user_id):
        return self._locations.get(user_id)

    def get_contacts(self, user_id):
        return self._contacts.get(user_id, [])

    def add_contact(self, user_id, contact):
        self._contacts.setdefault(user_id, []).append(contact)

    def log_sos(self, user_id, location, results):
        event_id = uuid.uuid4().hex
        self._events[event_id] = {"user_id": user_id, "location": location,
                                  "results": results,
                                  "created_at": datetime.now(timezone.utc).isoformat()}
        return event_id


class FirebaseStore(MemoryStore):
    """Mirrors writes to Firebase Realtime Database; reads fall back to memory cache."""
    def __init__(self, cred_path, db_url):
        super().__init__()
        import firebase_admin
        from firebase_admin import credentials, db
        firebase_admin.initialize_app(credentials.Certificate(cred_path), {"databaseURL": db_url})
        self._db = db

    def save_location(self, user_id, rec):
        super().save_location(user_id, rec)
        self._db.reference(f"locations/{user_id}").set(rec)

    def log_sos(self, user_id, location, results):
        event_id = super().log_sos(user_id, location, results)
        self._db.reference(f"sos_events/{event_id}").set(self._events[event_id])
        return event_id


def build_store():
    cred = os.getenv("FIREBASE_CREDENTIALS")
    db_url = os.getenv("FIREBASE_DATABASE_URL")
    if cred and db_url:
        return FirebaseStore(cred, db_url)
    return MemoryStore()


store = build_store()
