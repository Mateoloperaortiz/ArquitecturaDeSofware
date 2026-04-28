"""Cache JSON ligera sobre Redis para integraciones y fallback."""

from __future__ import annotations

import json
from typing import Any

from django.conf import settings
from redis import Redis
from redis.exceptions import RedisError


def get_redis_client() -> Redis:
    return Redis.from_url(settings.REDIS_URL, decode_responses=True)


def cache_get_json(key: str) -> Any | None:
    try:
        raw = get_redis_client().get(key)
    except RedisError:
        return None
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def cache_set_json(key: str, payload: Any, ttl: int) -> bool:
    try:
        get_redis_client().setex(key, ttl, json.dumps(payload))
        return True
    except (TypeError, RedisError):
        return False
