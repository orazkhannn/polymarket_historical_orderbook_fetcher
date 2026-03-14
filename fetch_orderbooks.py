# fetch_orderbooks.py
import asyncio
import logging
from config import DOME_API_KEY
from dome_client import HistoricalOrderbookFetcher
from db import get_unfetched_markets, insert_orderbook_snapshot, mark_market_as_fetched

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Suppress HTTP request logging from all libraries
logging.getLogger('aiohttp').setLevel(logging.CRITICAL)
logging.getLogger('requests').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)
logging.getLogger('httpx').setLevel(logging.CRITICAL)
logging.getLogger('httpcore').setLevel(logging.CRITICAL)
logging.getLogger('dome_api_sdk').setLevel(logging.CRITICAL)

async def main():
    """Fetch orderbooks for all unfetched markets and store in DuckDB."""
    logger.info("Loading unfetched markets from DuckDB...")
    markets = get_unfetched_markets()
    
    if not markets:
        logger.info("✓ All markets have been fetched!")
        return
    
    logger.info(f"Found {len(markets)} unfetched markets. Starting fetch...\n")
    
    fetcher = HistoricalOrderbookFetcher(DOME_API_KEY)
    
    successful_markets = 0
    failed_markets = 0
    
    for idx, market in enumerate(markets, 1):
        market_id = market['market_id']
        question = market['question']
        token_id = market['token_ids'][0]
        
        logger.info(f"[{idx}/{len(markets)}] Fetching: {question}")
        
        try:
            snapshots = await fetcher.fetch_all_historical_orderbooks(token_id)
            
            if snapshots:
                for snapshot in snapshots:
                    insert_orderbook_snapshot(market_id, token_id, question, snapshot)
                
                mark_market_as_fetched(market_id)
                successful_markets += 1
                logger.info(f"  ✓ Success - {len(snapshots)} snapshots stored\n")
            else:
                mark_market_as_fetched(market_id)
                logger.info(f"  ⚠ No snapshots found\n")
        except Exception as e:
            failed_markets += 1
            logger.error(f"  ✗ Failed: {str(e)}\n")
    
    logger.info(f"Fetch Complete! Successful: {successful_markets}, Failed: {failed_markets}")

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except RuntimeError:
        import nest_asyncio
        nest_asyncio.apply()
        asyncio.get_event_loop().run_until_complete(main())
