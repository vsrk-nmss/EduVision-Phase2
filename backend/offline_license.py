import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

LICENSE_DIR = Path(__file__).resolve().parent / "data" / "licenses"


def _get_secret():
    secret = (
        os.environ.get("OFFLINE_LICENSE_SECRET")
        or os.environ.get("FLASK_SECRET_KEY")
    )
    if not secret:
        raise RuntimeError("Offline licence signing secret is not configured.")
    return secret.encode("utf-8")


def _license_path(student_id, device_id):
    identity = f"{student_id}:{device_id}".encode("utf-8")
    filename = hashlib.sha256(identity).hexdigest() + ".json"
    return LICENSE_DIR / filename


def _signature(payload):
    message = json.dumps(
        payload, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hmac.new(_get_secret(), message, hashlib.sha256).hexdigest()


def create_license(student_id, device_id, days=7):
    if not isinstance(student_id, str) or not student_id.strip():
        raise ValueError("A valid student ID is required.")

    if not isinstance(device_id, str) or not device_id.strip():
        raise ValueError("A device ID is required.")

    if days != 7:
        raise ValueError("Offline licences must be valid for 7 days.")

    now = datetime.now(timezone.utc)
    payload = {
        "student_id": student_id,
        "device_id": device_id,
        "issued_at": now.isoformat(),
        "expiry_date": (now + timedelta(days=7)).isoformat(),
    }

    license_data = {
        **payload,
        "signature": _signature(payload),
    }

    LICENSE_DIR.mkdir(parents=True, exist_ok=True)
    path = _license_path(student_id, device_id)
    path.write_text(json.dumps(license_data, indent=2), encoding="utf-8")

    return license_data


def verify_license(license_data, student_id, device_id):
    if not isinstance(license_data, dict):
        return False

    payload = {
        "student_id": license_data.get("student_id"),
        "device_id": license_data.get("device_id"),
        "issued_at": license_data.get("issued_at"),
        "expiry_date": license_data.get("expiry_date"),
    }

    try:
        expected = _signature(payload)
        supplied = license_data.get("signature", "")
        if not hmac.compare_digest(expected, supplied):
            return False

        if payload["student_id"] != student_id:
            return False

        if payload["device_id"] != device_id:
            return False

        expiry = datetime.fromisoformat(payload["expiry_date"])
        if datetime.now(timezone.utc) >= expiry:
            return False

        return True
    except (TypeError, ValueError, KeyError):
        return False


def load_license(student_id, device_id):
    path = _license_path(student_id, device_id)
    if not path.exists():
        return None

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
