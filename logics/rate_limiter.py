from __future__ import annotations
from collections import deque
from typing import Dict, Deque
import asyncio
from fastapi import Request, HTTPException
from datetime import datetime, timedelta
import logging
logger = logging.getLogger(__name__)

class RateLimiter:
    def __init__(self, max_requests: int = 10, window_seconds: int = 60) -> None:
        self._buckets: Dict[str, Deque[datetime]] = {}
        self._lock = asyncio.Lock()
        self.max_requests = max_requests
        self.window = timedelta(seconds=window_seconds)

    async def check(self, client_ip: str):
        now = datetime.utcnow()
        async with self._lock:
            dq = self._buckets.setdefault(client_ip, deque())
            # remove stale
            while dq and (now - dq[0]) > self.window:
                dq.popleft()
            if len(dq) >= self.max_requests:
                # too many
                raise HTTPException(status_code=429, detail="Too many requests")
            dq.append(now)

async def rate_limit_dependency(request: Request, limiter: RateLimiter):
    client_ip = request.client.host if request.client else "unknown"
    await limiter.check(client_ip)