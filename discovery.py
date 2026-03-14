import aiohttp
import json
import time
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from config import COINS, COIN_FULL_NAMES
from slug_helpers import get_5m_slug, get_15m_slug, get_4h_slug, get_hourly_slug, get_daily_slug

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def fetch_event_by_slug(session, slug):
    url = f"https://gamma-api.polymarket.com/events/slug/{slug}"
    async with session.get(url) as resp:
        return await resp.json() if resp.status == 200 else None

async def resolve_active_updown_markets():
    """
    Generates slugs for current and near-future windows and checks Gamma API.
    """
    all_markets = []
    now_ts = time.time()
    et_now = datetime.now(timezone.utc) - timedelta(hours=5)
    
    targets = []
    for coin in COINS:
        targets.append(get_5m_slug(coin, now_ts))
        targets.append(get_5m_slug(coin, now_ts + 300))
        targets.append(get_15m_slug(coin, now_ts))
        targets.append(get_15m_slug(coin, now_ts + 900))
        targets.append(get_hourly_slug(coin, et_now))
        targets.append(get_hourly_slug(coin, et_now + timedelta(hours=1)))
        targets.append(get_4h_slug(coin, now_ts))
        targets.append(get_4h_slug(coin, now_ts + 14400))
        targets.append(get_daily_slug(coin, et_now))

    async with aiohttp.ClientSession() as session:
        for slug in targets:
            event = await fetch_event_by_slug(session, slug)
            if event and 'markets' in event:
                for m in event['markets']:
                    clob_ids = m.get('clobTokenIds')
                    if isinstance(clob_ids, str): clob_ids = json.loads(clob_ids)
                    if clob_ids:
                        all_markets.append({
                            'question': m.get('question'),
                            'token_ids': clob_ids,
                            'slug': m.get('slug'),
                            'event_slug': slug
                        })
    return all_markets

async def resolve_all_updown_markets(on_batch_found=None, stop_after_batch=False):
    """
    Brute-force discovery: Iterates through time intervals to find all valid historical slugs.
    Calls on_batch_found callback every 200 unique markets found.
    If stop_after_batch=True, stops and returns after first batch of 200.
    """
    all_markets = []
    unique_seen = set()
    now_ts = int(time.time())
    
    async with aiohttp.ClientSession() as session:
        for coin in COINS:
            logger.info(f"Starting search for all-time history for {coin.upper()}")
            
            # Limit to last ~30 days for this example to avoid hitting rate limits,
            # but you can extend for full history.
            limit_ts = now_ts - (30 * 24 * 3600)
            
            # 1. Brute force 5m slugs (300s steps)
            curr = int(now_ts // 300) * 300
            logger.info(f"  Scanning 5m slugs for {coin.upper()}...")
            while curr > limit_ts:
                slug = get_5m_slug(coin, curr)
                event = await fetch_event_by_slug(session, slug)
                if event and 'markets' in event:
                    for m in event['markets']:
                        tids = m['clobTokenIds']
                        if isinstance(tids, str): tids = json.loads(tids)
                        if tids and tids[0] not in unique_seen:
                            unique_seen.add(tids[0])
                            all_markets.append({'question': m['question'], 'token_ids': tids})
                            if len(all_markets) % 200 == 0 and on_batch_found:
                                logger.info(f"    Progress: {len(all_markets)} unique markets found - Storing batch...")
                                should_continue = await on_batch_found(all_markets[-200:])
                                if should_continue is False:
                                    return all_markets
                curr -= 300
                await asyncio.sleep(0.01)
            logger.info(f"  5m scan complete for {coin.upper()} - Total: {len(all_markets)} unique markets")
            
            # 2. Brute force 15m slugs (900s steps)
            curr = int(now_ts // 900) * 900
            logger.info(f"  Scanning 15m slugs for {coin.upper()}...")
            while curr > limit_ts:
                slug = get_15m_slug(coin, curr)
                event = await fetch_event_by_slug(session, slug)
                if event and 'markets' in event:
                    for m in event['markets']:
                        tids = m['clobTokenIds']
                        if isinstance(tids, str): tids = json.loads(tids)
                        if tids and tids[0] not in unique_seen:
                            unique_seen.add(tids[0])
                            all_markets.append({'question': m['question'], 'token_ids': tids})
                            if len(all_markets) % 200 == 0 and on_batch_found:
                                logger.info(f"    Progress: {len(all_markets)} unique markets found - Storing batch...")
                                should_continue = await on_batch_found(all_markets[-200:])
                                if should_continue is False:
                                    return all_markets
                curr -= 900
                await asyncio.sleep(0.01)
            logger.info(f"  15m scan complete for {coin.upper()} - Total: {len(all_markets)} unique markets")
            
            # 3. Brute force hourly slugs
            curr_hour = datetime.now(timezone.utc) - timedelta(hours=5)
            limit_dt = datetime.fromtimestamp(limit_ts, tz=timezone.utc) - timedelta(hours=5)
            logger.info(f"  Scanning hourly slugs for {coin.upper()}...")
            while curr_hour > limit_dt:
                slug = get_hourly_slug(coin, curr_hour)
                event = await fetch_event_by_slug(session, slug)
                if event and 'markets' in event:
                    for m in event['markets']:
                        tids = m['clobTokenIds']
                        if isinstance(tids, str): tids = json.loads(tids)
                        if tids and tids[0] not in unique_seen:
                            unique_seen.add(tids[0])
                            all_markets.append({'question': m['question'], 'token_ids': tids})
                            if len(all_markets) % 200 == 0 and on_batch_found:
                                logger.info(f"    Progress: {len(all_markets)} unique markets found - Storing batch...")
                                should_continue = await on_batch_found(all_markets[-200:])
                                if should_continue is False:
                                    return all_markets
                curr_hour -= timedelta(hours=1)
                await asyncio.sleep(0.01)
            logger.info(f"  Hourly scan complete for {coin.upper()} - Total: {len(all_markets)} unique markets")

            # 4. Brute force 4h slugs (14400s steps)
            curr = int(now_ts // 14400) * 14400
            logger.info(f"  Scanning 4h slugs for {coin.upper()}...")
            while curr > limit_ts:
                slug = get_4h_slug(coin, curr)
                event = await fetch_event_by_slug(session, slug)
                if event and 'markets' in event:
                    for m in event['markets']:
                        tids = m['clobTokenIds']
                        if isinstance(tids, str): tids = json.loads(tids)
                        if tids and tids[0] not in unique_seen:
                            unique_seen.add(tids[0])
                            all_markets.append({'question': m['question'], 'token_ids': tids})
                            if len(all_markets) % 200 == 0 and on_batch_found:
                                logger.info(f"    Progress: {len(all_markets)} unique markets found - Storing batch...")
                                should_continue = await on_batch_found(all_markets[-200:])
                                if should_continue is False:
                                    return all_markets
                curr -= 14400
                await asyncio.sleep(0.01)
            logger.info(f"  4h scan complete for {coin.upper()} - Total: {len(all_markets)} unique markets")
            logger.info(f"Completed search for {coin.upper()}")

    # Store any remaining markets (if not multiple of 200)
    remaining = len(all_markets) % 200
    if remaining > 0 and on_batch_found:
        logger.info(f"Storing final batch of {remaining} markets...")
        await on_batch_found(all_markets[-remaining:])
            
    logger.info(f"Found {len(all_markets)} unique historical markets via brute-force.")
    return all_markets