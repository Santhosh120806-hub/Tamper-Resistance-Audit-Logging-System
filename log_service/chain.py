import hashlib
import json

GENESIS_HASH = "0" * 64


def compute_hash(prev_hash, timestamp, actor, action):
    data = json.dumps([prev_hash, timestamp, actor, action])
    return hashlib.sha256(data.encode("utf-8")).hexdigest()