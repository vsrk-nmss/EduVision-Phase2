
from functools import wraps
from flask import request, jsonify
from time import monotonic
from threading import Lock

requests = {}
request_lock = Lock()


def rate_limit(max_requests, window_seconds=60):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            ip = request.remote_addr or "unknown"
            key = (function.__name__, ip)
            now = monotonic()

            with request_lock:
                timestamps = requests.get(key, [])
                timestamps = [
                    timestamp for timestamp in timestamps
                    if now - timestamp < window_seconds
                ]

                if len(timestamps) >= max_requests:
                    requests[key] = timestamps
                    return jsonify({
                        "error": "Too many requests. Please try again later."
                    }), 429

                timestamps.append(now)
                requests[key] = timestamps

            return function(*args, **kwargs)

        return wrapper
    return decorator
