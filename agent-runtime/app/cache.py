from __future__ import annotations

import json
from typing import Any

from redis.asyncio import Redis


class CacheStore:
    def __init__(self, redis_url: str):
        self.redis = Redis.from_url(redis_url, decode_responses=True)

    async def close(self) -> None:
        await self.redis.aclose()

    async def get_json(self, key: str) -> dict[str, Any] | None:
        raw = await self.redis.get(key)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def set_json(self, key: str, payload: dict[str, Any], ttl_seconds: int) -> None:
        await self.redis.setex(key, ttl_seconds, json.dumps(payload))
