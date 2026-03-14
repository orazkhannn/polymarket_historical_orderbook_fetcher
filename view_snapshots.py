#!/usr/bin/env python3
import duckdb
import json

conn = duckdb.connect('data/polymarket.duckdb')

# Get total count of snapshots
count = conn.execute("SELECT COUNT(*) FROM orderbook_snapshots").fetchall()
print(f"Total snapshots in DB: {count[0][0]}\n")

# Get snapshots by market
market_stats = conn.execute("""
    SELECT market_id, question, COUNT(*) as snapshot_count
    FROM orderbook_snapshots
    GROUP BY market_id, question
    ORDER BY snapshot_count DESC
    LIMIT 10
""").fetchall()

print("Top 10 markets by snapshot count:")
print("=" * 80)
for market_id, question, count in market_stats:
    print(f"Market {market_id}: {question}")
    print(f"  Snapshots: {count}\n")

# View sample snapshots from first market
print("\n" + "=" * 80)
print("Sample snapshots from first market with data:")
first_market = conn.execute("""
    SELECT DISTINCT market_id FROM orderbook_snapshots LIMIT 1
""").fetchall()

if first_market:
    market_id = first_market[0][0]
    samples = conn.execute("""
        SELECT timestamp, snapshot_data FROM orderbook_snapshots
        WHERE market_id = ?
        LIMIT 3
    """, [market_id]).fetchall()
    
    for timestamp, snapshot_json in samples:
        print(f"\nTimestamp: {timestamp}")
        snapshot_data = json.loads(snapshot_json)
        print(f"Data: {json.dumps(snapshot_data, indent=2)[:200]}...")

conn.close()
