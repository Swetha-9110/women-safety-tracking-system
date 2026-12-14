"""Multi-channel SOS dispatch (SMS via Twilio REST, push via FCM) run in parallel."""
import logging, os
from concurrent.futures import ThreadPoolExecutor
import requests

log = logging.getLogger("alerts")


def send_sms(phone, message):
    sid = os.getenv("TWILIO_ACCOUNT_SID")
    token = os.getenv("TWILIO_AUTH_TOKEN")
    sender = os.getenv("TWILIO_FROM_NUMBER")
    if not (sid and token and sender):
        log.info("SMS (log-only) to %s: %s", phone, message)
        return {"channel": "sms", "to": phone, "status": "logged"}
    resp = requests.post(
        f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
        data={"From": sender, "To": phone, "Body": message},
        auth=(sid, token), timeout=5)
    ok = resp.status_code in (200, 201)
    return {"channel": "sms", "to": phone, "status": "sent" if ok else f"failed:{resp.status_code}"}


def send_push(token, message):
    try:
        from firebase_admin import messaging
        messaging.send(messaging.Message(
            token=token, notification=messaging.Notification(title="SOS Alert", body=message)))
        return {"channel": "push", "to": token[:12], "status": "sent"}
    except Exception as exc:  # firebase not configured or token invalid
        log.info("Push (log-only) failed: %s", exc)
        return {"channel": "push", "to": token[:12], "status": "logged"}


def dispatch_sos(contacts, message):
    jobs = []
    with ThreadPoolExecutor(max_workers=max(4, len(contacts) * 2)) as pool:
        for c in contacts:
            if c.get("phone"):
                jobs.append(pool.submit(send_sms, c["phone"], message))
            if c.get("push_token"):
                jobs.append(pool.submit(send_push, c["push_token"], message))
        results = []
        for j in jobs:
            try:
                results.append(j.result(timeout=8))
            except Exception as exc:
                results.append({"status": f"error:{exc}"})
    return results
