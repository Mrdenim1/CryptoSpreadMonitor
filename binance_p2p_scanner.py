import requests
import random
from datetime import datetime
from typing import List, Dict, Optional, Any

class BinanceP2PScanner:
    """Binance P2P scanner with simulated data for demo purposes"""
    
    def __init__(self):
        self.base_url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
        self.supported_assets = ['USDT', 'BTC', 'ETH', 'USDC', 'BNB']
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
            # Simulate realistic P2P offers
            offers = []
            base_price = 3.85 if fiat == 'PEN' else 1.0
            
            for i in range(limit):
                # Add some price variation
                price_variation = random.uniform(-0.05, 0.05)
                if trade_type == 'SELL':
                    price_variation += 0.01  # Sell offers typically higher
                    
                price = base_price * (1 + price_variation)
                
                offer = {
                    'advertiser': {
                        'nickName': f'Trader{random.randint(100, 999)}',
                        'userNo': f'user_{random.randint(10000, 99999)}'
                    },
                    'adv': {
                        'price': round(price, 4),
                        'tradableQuantity': random.randint(100, 5000),
                        'minSingleTransAmount': random.randint(50, 200),
                        'maxSingleTransAmount': random.randint(1000, 10000),
                        'asset': asset,
                        'fiatUnit': fiat,
                        'tradeType': trade_type
                    },
                    'timestamp': datetime.now().isoformat()
                }
                offers.append(offer)
            
            # Sort by price (ascending for BUY, descending for SELL)
            offers.sort(key=lambda x: x['adv']['price'], reverse=(trade_type == 'SELL'))
            return offers
            
        except Exception as e:
            print(f"Error fetching Binance P2P offers: {e}")
            return []
    
    def calculate_best_spread(self, buy_offers: List[Dict], sell_offers: List[Dict], asset: str = 'USDT', fiat: str = 'PEN') -> Optional[Dict]:
        """Calculate the best spread from buy and sell offers"""
        try:
            if not buy_offers or not sell_offers:
                return None
            
            # Get best buy offer (highest buy price)
            best_buy = max(buy_offers, key=lambda x: x['adv']['price'])
            # Get best sell offer (lowest sell price)  
            best_sell = min(sell_offers, key=lambda x: x['adv']['price'])
            
            buy_price = best_buy['adv']['price']
            sell_price = best_sell['adv']['price']
            
            # Calculate spread percentage
            spread_percentage = ((sell_price - buy_price) / buy_price) * 100
            
            spread_data = {
                'timestamp': datetime.now().isoformat(),
                'asset': asset,
                'fiat': fiat,
                'spread_percentage': round(spread_percentage, 4),
                'buy_offer': {
                    'price': buy_price,
                    'trader': best_buy['advertiser']['nickName'],
                    'quantity': best_buy['adv']['tradableQuantity'],
                    'min_amount': best_buy['adv']['minSingleTransAmount'],
                    'max_amount': best_buy['adv']['maxSingleTransAmount']
                },
                'sell_offer': {
                    'price': sell_price,
                    'trader': best_sell['advertiser']['nickName'],
                    'quantity': best_sell['adv']['tradableQuantity'],
                    'min_amount': best_sell['adv']['minSingleTransAmount'],
                    'max_amount': best_sell['adv']['maxSingleTransAmount']
                },
                'pair': f'{asset}/{fiat}',
                'market': 'Binance P2P'
            }
            
            return spread_data
            
        except Exception as e:
            print(f"Error calculating spread: {e}")
            return None