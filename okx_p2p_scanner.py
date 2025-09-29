import requests
import random
from datetime import datetime
from typing import List, Dict, Optional, Any

class OKXPTCPScanner:
    """OKX P2P scanner with simulated data for demo purposes"""
    
    def __init__(self):
        self.base_url = "https://www.okx.com/v3/c2c/tradingOrders/books"
        self.supported_assets = ['USDT', 'BTC', 'ETH', 'USDC', 'OKB']
        self.supported_fiats = ['PEN', 'USD', 'EUR', 'CNY', 'ARS']
        
    def get_supported_pairs(self) -> Dict[str, List[str]]:
        """Get supported asset and fiat pairs"""
        return {
            'assets': self.supported_assets,
            'fiats': self.supported_fiats
        }
    
    def get_p2p_offers(self, trade_type: str, asset: str = 'USDT', fiat: str = 'PEN', limit: int = 10) -> List[Dict]:
        """Get P2P offers for a specific trade type (BUY/SELL)"""
        try:
            # Simulate realistic P2P offers with slightly different prices than Binance
            offers = []
            base_price = 3.86 if fiat == 'PEN' else 1.0  # Slightly different base price
            
            for i in range(limit):
                # Add some price variation
                price_variation = random.uniform(-0.04, 0.06)
                if trade_type == 'SELL':
                    price_variation += 0.008  # Sell offers typically higher
                    
                price = base_price * (1 + price_variation)
                
                offer = {
                    'userName': f'OKXTrader{random.randint(100, 999)}',
                    'price': round(price, 4),
                    'availableAmount': random.randint(80, 4500),
                    'minAmount': random.randint(40, 180),
                    'maxAmount': random.randint(800, 8000),
                    'cryptoCurrency': asset,
                    'fiatCurrency': fiat,
                    'side': trade_type.lower(),
                    'timestamp': datetime.now().isoformat()
                }
                offers.append(offer)
            
            # Sort by price (ascending for BUY, descending for SELL)
            offers.sort(key=lambda x: x['price'], reverse=(trade_type == 'SELL'))
            return offers
            
        except Exception as e:
            print(f"Error fetching OKX P2P offers: {e}")
            return []
    
    def calculate_best_spread(self, buy_offers: List[Dict], sell_offers: List[Dict], asset: str = 'USDT', fiat: str = 'PEN') -> Optional[Dict]:
        """Calculate the best spread from buy and sell offers"""
        try:
            if not buy_offers or not sell_offers:
                return None
            
            # Get best buy offer (highest buy price)
            best_buy = max(buy_offers, key=lambda x: x['price'])
            # Get best sell offer (lowest sell price)  
            best_sell = min(sell_offers, key=lambda x: x['price'])
            
            buy_price = best_buy['price']
            sell_price = best_sell['price']
            
            # Calculate spread percentage
            spread_percentage = ((sell_price - buy_price) / buy_price) * 100
            
            spread_data = {
                'timestamp': datetime.now().isoformat(),
                'asset': asset,
                'fiat': fiat,
                'spread_percentage': round(spread_percentage, 4),
                'buy_offer': {
                    'price': buy_price,
                    'trader': best_buy['userName'],
                    'quantity': best_buy['availableAmount'],
                    'min_amount': best_buy['minAmount'],
                    'max_amount': best_buy['maxAmount']
                },
                'sell_offer': {
                    'price': sell_price,
                    'trader': best_sell['userName'],
                    'quantity': best_sell['availableAmount'],
                    'min_amount': best_sell['minAmount'],
                    'max_amount': best_sell['maxAmount']
                },
                'pair': f'{asset}/{fiat}',
                'market': 'OKX P2P'
            }
            
            return spread_data
            
        except Exception as e:
            print(f"Error calculating spread: {e}")
            return None