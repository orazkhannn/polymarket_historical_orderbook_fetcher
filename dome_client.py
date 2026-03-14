# dome_client.py
import time
import asyncio
from datetime import datetime
from dome_api_sdk import DomeClient

class HistoricalOrderbookFetcher:
    MIN_API_TIMESTAMP_MS = 1590969600000
    ONE_YEAR_IN_MS = 365 * 24 * 60 * 60 * 1000
    MAX_SNAPSHOT_LIMIT_PER_CALL = 200
    API_CALL_DELAY_SECONDS = 0.5

    def __init__(self, dome_api_key):
        self.dome = DomeClient({"api_key": dome_api_key})

    async def fetch_all_historical_orderbooks(self, token_id):
        results = []
        curr_start = self.MIN_API_TIMESTAMP_MS
        final_end = int(time.time() * 1000)

        while curr_start < final_end:
            curr_end = min(curr_start + self.ONE_YEAR_IN_MS, final_end)
            while curr_start < curr_end:
                try:
                    response = self.dome.polymarket.markets.get_orderbooks({
                        "token_id": token_id,
                        "start_time": curr_start,
                        "end_time": curr_end,
                        "limit": self.MAX_SNAPSHOT_LIMIT_PER_CALL,
                        "order": "asc"
                    })
                    if not response.snapshots: break
                    results.extend([s.__dict__ for s in response.snapshots])
                    curr_start = max(s.timestamp for s in response.snapshots) + 1
                    if len(response.snapshots) < self.MAX_SNAPSHOT_LIMIT_PER_CALL: break
                except Exception: break
                await asyncio.sleep(self.API_CALL_DELAY_SECONDS)
            curr_start = curr_end + 1
        return results