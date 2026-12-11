"""Defensive login aggregation, record authentication and sensor agreement rules."""
from collections import defaultdict, deque
import hashlib
import hmac
import json
import math


class LoginWindow:
    def __init__(self, window, limit):
        self.window, self.limit = window, limit
        self.failures = defaultdict(deque)
        self.seen = set()

    def add(self, record):
        rid, user, t = record["id"], record["user"], float(record["time_s"])
        if not math.isfinite(t) or not isinstance(user,str) or not user:
            raise ValueError("Invalid authentication record")
        if rid in self.seen:
            return False
        self.seen.add(rid)
        q = self.failures[user]
        while q and q[0] < t-self.window:
            q.popleft()
        if record["result"] == "success":
            q.clear()
            return False
        if record["result"] != "failure":
            raise ValueError("Unknown authentication outcome")
        q.append(t)
        return len(q) == self.limit


def record_tag(record, key):
    encoded = json.dumps(record, sort_keys=True, separators=(",",":"), allow_nan=False).encode()
    return hmac.new(key, encoded, hashlib.sha256).hexdigest()


def authentic(record, tag, key):
    return hmac.compare_digest(record_tag(record, key), tag)


def sensor_disagreement(altitude, barometer, threshold=4.0):
    return abs(altitude-barometer) > threshold
