"""Process-local sliding-window limit for report photo uploads."""

from collections import deque
from math import ceil
from threading import Lock
from time import monotonic

WINDOW_SECONDS = 60
MAX_UPLOADS_PER_IP = 10

_requests_by_ip: dict[str, deque[float]] = {}
_lock = Lock()
_last_pruned_at = 0.0


def check_upload_rate_limit(client_ip: str) -> int | None:
    """Return Retry-After seconds when the IP has exceeded its upload allowance."""
    global _last_pruned_at
    now = monotonic()

    with _lock:
        if now - _last_pruned_at >= WINDOW_SECONDS:
            for ip, requests in list(_requests_by_ip.items()):
                while requests and now - requests[0] >= WINDOW_SECONDS:
                    requests.popleft()
                if not requests:
                    del _requests_by_ip[ip]
            _last_pruned_at = now

        requests = _requests_by_ip.setdefault(client_ip, deque())
        while requests and now - requests[0] >= WINDOW_SECONDS:
            requests.popleft()

        if len(requests) >= MAX_UPLOADS_PER_IP:
            return max(1, ceil(WINDOW_SECONDS - (now - requests[0])))

        requests.append(now)
        return None
