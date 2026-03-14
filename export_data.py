# export_data.py
import os
from db import get_all_markets, export_market_to_jsonl

def main():
    """Export all markets' orderbook data to JSONL files."""
    print("Loading markets from DuckDB...")
    markets = get_all_markets()
    
    if not markets:
        print("No markets found in DuckDB.")
        return
    
    os.makedirs("data", exist_ok=True)
    
    print(f"Exporting {len(markets)} markets to JSONL format...\n")
    
    for market in markets:
        market_id = market['market_id']
        question = market['question']
        
        # Slugify filename
        import re
        filename = re.sub(r'[^\w\s-]', '', question).strip().lower().replace(' ', '_')
        output_path = f"data/{filename}.jsonl"
        
        try:
            export_market_to_jsonl(market_id, output_path)
        except Exception as e:
            print(f"  ✗ Error exporting {question}: {e}")
    
    print("\n✓ Export complete!")

if __name__ == '__main__':
    main()
