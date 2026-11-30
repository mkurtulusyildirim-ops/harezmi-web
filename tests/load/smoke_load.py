"""Hafif eşzamanlı yük duman testi (gerçek ağ değil, ASGI içi).

Kullanım:
    .\\venv\\Scripts\\python.exe tests\\load\\smoke_load.py
"""
from __future__ import annotations

import asyncio
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import httpx
from backend.app import storage, registry, bim
from backend.app.main import app

REQUESTS = 80
CONCURRENCY = 10
URLS = ["/api/health", "/api/web/catalog", "/api/web/schema/isi-kaybi", "/api/web/projects"]


async def main() -> int:
    with tempfile.TemporaryDirectory() as folder:
        storage.DB = Path(folder) / "load.sqlite3"
        storage.init()
        bim.init()
        registry.load()
        transport = httpx.ASGITransport(app=app)
        results: list[tuple[str, int, float]] = []
        async with httpx.AsyncClient(transport=transport, base_url="http://loadtest") as client:
            semaphore = asyncio.Semaphore(CONCURRENCY)

            async def one(index: int):
                url = URLS[index % len(URLS)]
                async with semaphore:
                    start = time.perf_counter()
                    try:
                        response = await client.get(url)
                        status = response.status_code
                    except Exception as exc:
                        status = -1
                        print("HATA", url, exc)
                    results.append((url, status, (time.perf_counter() - start) * 1000))

            started = time.perf_counter()
            await asyncio.gather(*(one(i) for i in range(REQUESTS)))
            elapsed = time.perf_counter() - started
        latencies = [row[2] for row in results if row[1] >= 0]
        failures = [row for row in results if row[1] < 200 or row[1] >= 400]
        p95 = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies, default=0)
        print(f"istek={len(results)} hata={len(failures)} süre={elapsed:.2f}s rps={len(results)/elapsed:.1f}")
        print(f"ortalama={statistics.mean(latencies):.1f}ms p95={p95:.1f}ms maks={max(latencies):.1f}ms")
        if failures:
            print("Başarısız:", failures[:10])
            return 1
        return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
