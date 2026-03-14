# scan_markets.py
import asyncio
import logging
from discovery import resolve_all_updown_markets
from db import init_db, insert_markets

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def batch_insert_callback(batch):
    """Callback to insert a batch of markets into DuckDB."""
    insert_markets(batch)

async def main():
    """Scan all markets and store them in DuckDB."""
    logger.info("Initializing DuckDB...")
    init_db()
    
    logger.info("Scanning markets from Polymarket...")
    markets = await resolve_all_updown_markets(on_batch_found=batch_insert_callback)
    
    logger.info(f"✓ Scanning complete! Total {len(markets)} markets stored in DuckDB.")

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except RuntimeError:
        import nest_asyncio
        nest_asyncio.apply()
        asyncio.get_event_loop().run_until_complete(main())
