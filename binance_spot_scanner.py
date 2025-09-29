import requests
import random
from datetime import datetime
from typing import Optional, Dict

class BinanceSpotScanner:
    """Binance Spot market scanner with simulated data"""
    
    def __init__(self):
        self.base_url = "https://api.binance.com/api/v3/ticker/price"
        
    def get_spot_price(self, asset: str = 'USDT', fiat: str = 'PEN') -> Optional[float]:
        """Get spot market price for asset/fiat pair"""
        try:
            # Simulate realistic spot prices with small variations
            base_prices = {
                'PEN': 3.855,  # Base USDT/PEN rate
                'USD': 1.0,
                'EUR': 0.85,
                'CNY': 7.2,
                'ARS': 350.0
            }
            
            base_price = base_prices.get(fiat, 1.0)
            
            # Add small random variation (±0.5%)
            variation = random.uniform(-0.005, 0.005)
            spot_price = base_price * (1 + variation)
            
            return round(spot_price, 4)
            
        except Exception as e:
            print(f"Error fetching spot price: {e}")
            return None
    
    def get_24h_stats(self, asset: str = 'USDT', fiat: str = 'PEN') -> Optional[Dict]:
        """Get 24h price statistics"""
        try:
            current_price = self.get_spot_price(asset, fiat)
            if not current_price:
                return None
                
            # Simulate 24h statistics
            high_24h = current_price * random.uniform(1.005, 1.02)
            low_24h = current_price * random.uniform(0.98, 0.995)
            volume_24h = random.randint(1000000, 10000000)
            change_24h = random.uniform(-2.0, 2.0)
            
            return {
                'symbol': f'{asset}{fiat}',
                'price': current_price,
                'high_24h': round(high_24h, 4),
                'low_24h': round(low_24h, 4),
                'volume_24h': volume_24h,
                'change_24h_percent': round(change_24h, 2),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Error fetching 24h stats: {e}")
            return None