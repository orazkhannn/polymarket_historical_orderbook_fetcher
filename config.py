import os

DOME_API_KEY = "b94e8ede50ffab559067a888f7a98a7425cfba82"
COINS = ['btc', 'eth', 'sol', 'xrp']
COIN_FULL_NAMES = {
    'btc': 'bitcoin', 
    'eth': 'ethereum', 
    'sol': 'solana', 
    'xrp': 'xrp'
}
ET_OFFSET_SECONDS = 5 * 3600

# CSV Storage Configuration
DATA_DIR = "data"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)