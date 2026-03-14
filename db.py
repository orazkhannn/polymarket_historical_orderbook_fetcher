# db.py
import duckdb
import os
import logging
import json
import ast
from datetime import datetime

logger = logging.getLogger(__name__)

DB_PATH = "data/polymarket.duckdb"

def get_db_connection():
    """Get or create DuckDB connection."""
    os.makedirs("data", exist_ok=True)
    conn = duckdb.connect(DB_PATH)
    return conn

def init_db():
    """Initialize DuckDB schema."""
    conn = get_db_connection()
    
    # Create sequence for snapshot IDs first
    try:
        conn.execute("CREATE SEQUENCE seq_orderbook_id START 1")
    except:
        pass
    
    # Markets table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS markets (
            market_id INTEGER PRIMARY KEY,
            question VARCHAR,
            token_ids VARCHAR[],
            slug VARCHAR,
            fetched BOOLEAN DEFAULT FALSE,
            first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Orderbook snapshots table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orderbook_snapshots (
            id INTEGER PRIMARY KEY DEFAULT nextval('seq_orderbook_id'),
            market_id INTEGER,
            token_id VARCHAR,
            question VARCHAR,
            snapshot_data VARCHAR,
            timestamp BIGINT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (market_id) REFERENCES markets(market_id)
        )
    """)
    
    conn.commit()
    conn.close()

def insert_markets(markets):
    """Insert or update markets into DuckDB."""
    conn = get_db_connection()
    
    # Get the max market_id to continue from
    max_id_result = conn.execute("SELECT MAX(market_id) FROM markets").fetchall()
    max_id = max_id_result[0][0] if max_id_result[0][0] else 0
    
    for idx, market in enumerate(markets, max_id + 1):
        token_ids_json = json.dumps(market['token_ids'])
        question = market['question']
        slug = market.get('slug', '')
        
        conn.execute("""
            INSERT INTO markets (market_id, question, token_ids, slug)
            VALUES (?, ?, ?, ?)
        """, [idx, question, token_ids_json, slug])
    
    conn.commit()
    conn.close()
    logger.info(f"Inserted {len(markets)} markets into DuckDB")

def get_all_markets():
    """Retrieve all markets from DuckDB."""
    conn = get_db_connection()
    result = conn.execute("SELECT market_id, question, token_ids, slug FROM markets").fetchall()
    conn.close()
    
    markets = []
    for row in result:
        market_id, question, token_ids, slug = row
        
        # token_ids is already a list from DuckDB
        if isinstance(token_ids, list):
            # Ensure all elements are strings
            token_ids = [str(tid) for tid in token_ids]
            markets.append({
                'market_id': market_id,
                'question': question,
                'token_ids': token_ids,
                'slug': slug
            })
        else:
            logger.debug(f"Unexpected token_ids type for market {market_id}: {type(token_ids)}")
    
    return markets

def get_unfetched_markets():
    """Retrieve only unfetched markets from DuckDB."""
    conn = get_db_connection()
    result = conn.execute("SELECT market_id, question, token_ids, slug FROM markets WHERE fetched = FALSE").fetchall()
    conn.close()
    
    markets = []
    for row in result:
        market_id, question, token_ids, slug = row
        
        if isinstance(token_ids, list):
            token_ids = [str(tid) for tid in token_ids]
            markets.append({
                'market_id': market_id,
                'question': question,
                'token_ids': token_ids,
                'slug': slug
            })
    
    return markets

def mark_market_as_fetched(market_id):
    """Mark a market as fetched."""
    conn = get_db_connection()
    conn.execute("UPDATE markets SET fetched = TRUE WHERE market_id = ?", [market_id])
    conn.commit()
    conn.close()

def insert_orderbook_snapshot(market_id, token_id, question, snapshot_dict):
    """Insert an orderbook snapshot into DuckDB."""
    conn = get_db_connection()
    import json
    
    snapshot_json = json.dumps(snapshot_dict)
    timestamp = snapshot_dict.get('timestamp', 0)
    
    conn.execute("""
        INSERT INTO orderbook_snapshots (market_id, token_id, question, snapshot_data, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, [market_id, token_id, question, snapshot_json, timestamp])
    
    conn.commit()
    conn.close()

def get_market_snapshots(market_id):
    """Retrieve all orderbook snapshots for a market."""
    conn = get_db_connection()
    result = conn.execute("""
        SELECT snapshot_data FROM orderbook_snapshots 
        WHERE market_id = ? 
        ORDER BY timestamp ASC
    """, [market_id]).fetchall()
    conn.close()
    
    import json
    snapshots = [json.loads(row[0]) for row in result]
    return snapshots

def export_market_to_jsonl(market_id, output_path):
    """Export market snapshots to JSONL file."""
    import json
    snapshots = get_market_snapshots(market_id)
    
    with open(output_path, 'w') as f:
        for snapshot in snapshots:
            f.write(json.dumps(snapshot) + '\n')
    
    print(f"Exported {len(snapshots)} snapshots to {output_path}")
