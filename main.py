"""
Batch processing orchestration:
- Scan markets (automatic 200-market batches with insert callback)
- Fetch all unfetched markets in parallel
- Repeat if more markets to scan
"""
import asyncio
import logging
from discovery import resolve_all_updown_markets
from dome_client import HistoricalOrderbookFetcher
from db import (
    init_db, 
    insert_markets, 
    get_unfetched_markets, 
    insert_orderbook_snapshot, 
    mark_market_as_fetched
)
from config import DOME_API_KEY

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Suppress HTTP logging
logging.getLogger('aiohttp').setLevel(logging.CRITICAL)
logging.getLogger('requests').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)
logging.getLogger('httpx').setLevel(logging.CRITICAL)
logging.getLogger('httpcore').setLevel(logging.CRITICAL)
logging.getLogger('dome_api_sdk').setLevel(logging.CRITICAL)

async def batch_insert_callback(batch):
    """Callback to insert a batch of 200 markets into DuckDB. Returns False to pause scanning."""
    insert_markets(batch)
    return False  # Pause scanning after each batch to allow fetching

async def fetch_market_orderbooks(market, fetcher):
    """Fetch orderbooks for a single market."""
    market_id = market['market_id']
    question = market['question']
    token_id = market['token_ids'][0]
    
    logger.info(f"Fetching: {question}")
    
    try:
        snapshots = await fetcher.fetch_all_historical_orderbooks(token_id)
        
        if snapshots:
            for snapshot in snapshots:
                insert_orderbook_snapshot(market_id, token_id, question, snapshot)
            
            mark_market_as_fetched(market_id)
            logger.info(f"  ✓ Success - {len(snapshots)} snapshots stored")
            return True
        else:
            mark_market_as_fetched(market_id)
            logger.info(f"  ⚠ No snapshots found")
            return True
    except Exception as e:
        logger.error(f"  ✗ Failed: {str(e)}")
        return False

async def fetch_batch_parallel(markets, fetcher, max_concurrent=5):
    """Fetch multiple markets in parallel with concurrency limit."""
    semaphore = asyncio.Semaphore(max_concurrent)
    
    async def limited_fetch(market):
        async with semaphore:
            return await fetch_market_orderbooks(market, fetcher)
    
    tasks = [limited_fetch(market) for market in markets]
    results = await asyncio.gather(*tasks)
    return sum(results)

async def main():
    """Main batch processing orchestration."""
    logger.info("Initializing DuckDB...")
    init_db()
    
    fetcher = HistoricalOrderbookFetcher(DOME_API_KEY)
    batch_num = 1
    total_fetched = 0
    
    while True:
        logger.info(f"\n{'='*60}")
        logger.info(f"BATCH {batch_num}: Scanning for markets...")
        logger.info(f"{'='*60}\n")
        
        # Get unfetched count before scanning
        unfetched_before = len(get_unfetched_markets())
        
        # Scan with callback to insert every 200 markets
        await resolve_all_updown_markets(on_batch_found=batch_insert_callback)
        
        # Get unfetched count after scanning
        unfetched_after = len(get_unfetched_markets())
        
        new_markets = unfetched_after - unfetched_before
        
        if new_markets == 0:
            logger.info("No new markets found. Scanning complete!")
            break
        
        logger.info(f"\n✓ Scanned and inserted {new_markets} new markets")
        
        # Fetch all unfetched markets in parallel batches of 200
        logger.info(f"\nFetching {unfetched_after} unfetched markets in parallel batches...\n")
        
        unfetched = get_unfetched_markets()
        
        batch_fetch_num = 1
        for i in range(0, len(unfetched), 200):
            batch = unfetched[i:i+200]
            logger.info(f"Batch {batch_fetch_num}: Fetching {len(batch)} markets in parallel...\n")
            successful = await fetch_batch_parallel(batch, fetcher, max_concurrent=5)
            total_fetched += successful
            logger.info(f"\n✓ Batch {batch_fetch_num} complete ({successful}/{len(batch)} successful)\n")
            batch_fetch_num += 1
        
        batch_num += 1
    
    logger.info(f"\n{'='*60}")
    logger.info(f"COMPLETE!")
    logger.info(f"  Total markets fetched: {total_fetched}")
    logger.info(f"{'='*60}")

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except RuntimeError:
        import nest_asyncio
        nest_asyncio.apply()
        asyncio.get_event_loop().run_until_complete(main())