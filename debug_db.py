#!/usr/bin/env python3
import duckdb
import json
import ast

conn = duckdb.connect('data/polymarket.duckdb')

# Check how many markets are in the database
count = conn.execute("SELECT COUNT(*) FROM markets").fetchall()
print(f"Total markets in DB: {count[0][0]}")

# Get first 5 markets to see the format
result = conn.execute("SELECT market_id, token_ids FROM markets LIMIT 5").fetchall()

print("\nFirst 5 markets and their token_ids format:")
for market_id, token_ids_str in result:
    print(f"\nMarket {market_id}:")
    print(f"  Type: {type(token_ids_str)}")
    print(f"  Value: {repr(token_ids_str[:100])}")
    
    # Try parsing
    try:
        parsed = ast.literal_eval(token_ids_str)
        print(f"  ✓ ast.literal_eval SUCCESS: {parsed}")
    except Exception as e:
        print(f"  ✗ ast.literal_eval FAILED: {e}")
    
    try:
        parsed = json.loads(token_ids_str)
        print(f"  ✓ json.loads SUCCESS: {parsed}")
    except Exception as e:
        print(f"  ✗ json.loads FAILED: {e}")

conn.close()
