import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import hashlib

class OfferTracker:
    """Smart offer tracking to prevent duplicate alerts for identical offers"""
    
    def __init__(self):
        self.tracked_offers_file = "tracked_offers.json"
        self.tracked_offers = {}
        self.offer_history = []
        self.load_tracked_offers()
        
    def load_tracked_offers(self):
        """Load tracked offers from file"""
        try:
            if os.path.exists(self.tracked_offers_file):
                with open(self.tracked_offers_file, 'r') as f:
                    data = json.load(f)
                    self.tracked_offers = data.get('tracked_offers', {})
                    self.offer_history = data.get('offer_history', [])
        except Exception as e:
            print(f"Error loading tracked offers: {e}")
            self.tracked_offers = {}
            self.offer_history = []
    
    def save_tracked_offers(self):
        """Save tracked offers to file"""
        try:
            # Clean old entries first
            self.cleanup_old_offers()
            
            data = {
                'tracked_offers': self.tracked_offers,
                'offer_history': self.offer_history[-1000:],  # Keep last 1000 records
                'last_updated': datetime.now().isoformat()
            }
            
            with open(self.tracked_offers_file, 'w') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            print(f"Error saving tracked offers: {e}")
    
    def create_offer_signature(self, spread_data: Dict) -> str:
        """Create a unique signature for an offer combination"""
        try:
            # Extract key components
            buy_offer = spread_data.get('buy_offer', {})
            sell_offer = spread_data.get('sell_offer', {})
            
            buy_trader = buy_offer.get('trader', '')
            sell_trader = sell_offer.get('trader', '')
            buy_price = buy_offer.get('price', 0)
            sell_price = sell_offer.get('price', 0)
            market = spread_data.get('market', '')
            asset = spread_data.get('asset', '')
            fiat = spread_data.get('fiat', '')
            
            # Create signature string
            signature_string = f"{market}_{asset}_{fiat}_{buy_trader}_{sell_trader}_{buy_price:.4f}_{sell_price:.4f}"
            
            # Create hash for consistency
            signature_hash = hashlib.md5(signature_string.encode()).hexdigest()
            
            return signature_hash
            
        except Exception as e:
            print(f"Error creating offer signature: {e}")
            return f"error_{datetime.now().timestamp()}"
    
    def is_duplicate_offer(self, signature: str, threshold_minutes: int = 30) -> bool:
        """Check if this offer combination was already seen recently"""
        try:
            if signature not in self.tracked_offers:
                return False
            
            last_seen = datetime.fromisoformat(self.tracked_offers[signature]['last_seen'])
            time_diff = datetime.now() - last_seen
            
            return time_diff < timedelta(minutes=threshold_minutes)
            
        except Exception as e:
            print(f"Error checking duplicate offer: {e}")
            return False
    
    def record_offer(self, signature: str, spread_data: Dict):
        """Record a new offer or update existing one"""
        try:
            current_time = datetime.now()
            
            offer_record = {
                'signature': signature,
                'last_seen': current_time.isoformat(),
                'spread_percentage': spread_data.get('spread_percentage', 0),
                'market': spread_data.get('market', ''),
                'asset': spread_data.get('asset', ''),
                'fiat': spread_data.get('fiat', ''),
                'buy_trader': spread_data.get('buy_offer', {}).get('trader', ''),
                'sell_trader': spread_data.get('sell_offer', {}).get('trader', ''),
                'buy_price': spread_data.get('buy_offer', {}).get('price', 0),
                'sell_price': spread_data.get('sell_offer', {}).get('price', 0),
                'times_seen': 1
            }
            
            # Update or create record
            if signature in self.tracked_offers:
                self.tracked_offers[signature]['last_seen'] = current_time.isoformat()
                self.tracked_offers[signature]['times_seen'] += 1
                self.tracked_offers[signature]['spread_percentage'] = spread_data.get('spread_percentage', 0)
            else:
                self.tracked_offers[signature] = offer_record
            
            # Add to history
            history_record = {
                'timestamp': current_time.isoformat(),
                'signature': signature,
                'action': 'recorded',
                'spread_percentage': spread_data.get('spread_percentage', 0),
                'market': spread_data.get('market', ''),
                'is_duplicate': signature in self.tracked_offers and self.tracked_offers[signature]['times_seen'] > 1
            }
            
            self.offer_history.append(history_record)
            self.save_tracked_offers()
            
        except Exception as e:
            print(f"Error recording offer: {e}")
    
    def cleanup_old_offers(self, hours: int = 24):
        """Remove offers older than specified hours"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            # Clean tracked offers
            old_signatures = []
            for signature, data in self.tracked_offers.items():
                try:
                    last_seen = datetime.fromisoformat(data['last_seen'])
                    if last_seen < cutoff_time:
                        old_signatures.append(signature)
                except:
                    old_signatures.append(signature)  # Remove invalid entries
            
            for signature in old_signatures:
                del self.tracked_offers[signature]
            
            # Clean offer history
            self.offer_history = [
                record for record in self.offer_history
                if datetime.fromisoformat(record.get('timestamp', '')) > cutoff_time
            ]
            
            print(f"Cleaned {len(old_signatures)} old offer signatures")
            
        except Exception as e:
            print(f"Error cleaning old offers: {e}")
    
    def get_offer_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Get statistics about tracked offers"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            # Recent offers
            recent_records = [
                record for record in self.offer_history
                if datetime.fromisoformat(record.get('timestamp', '')) > cutoff_time
            ]
            
            # Count duplicates
            total_offers = len(recent_records)
            duplicate_offers = len([r for r in recent_records if r.get('is_duplicate', False)])
            unique_offers = total_offers - duplicate_offers
            
            # Market breakdown
            market_stats = {}
            for record in recent_records:
                market = record.get('market', 'Unknown')
                if market not in market_stats:
                    market_stats[market] = {'total': 0, 'duplicates': 0}
                market_stats[market]['total'] += 1
                if record.get('is_duplicate', False):
                    market_stats[market]['duplicates'] += 1
            
            # Calculate efficiency
            duplicate_prevention_rate = 0
            if total_offers > 0:
                duplicate_prevention_rate = (duplicate_offers / total_offers) * 100
            
            return {
                'timeframe_hours': hours,
                'total_offers_seen': total_offers,
                'unique_offers': unique_offers,
                'duplicate_offers_prevented': duplicate_offers,
                'duplicate_prevention_rate': duplicate_prevention_rate,
                'market_breakdown': market_stats,
                'active_signatures': len(self.tracked_offers),
                'efficiency_score': max(0, 100 - duplicate_prevention_rate)  # Higher is better
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def get_recent_offers(self, limit: int = 10) -> List[Dict]:
        """Get recent offer records"""
        try:
            recent_offers = sorted(
                self.offer_history,
                key=lambda x: x.get('timestamp', ''),
                reverse=True
            )[:limit]
            
            return recent_offers
            
        except Exception as e:
            return []
    
    def reset_tracking(self) -> Dict[str, Any]:
        """Reset all offer tracking data"""
        try:
            original_count = len(self.tracked_offers)
            self.tracked_offers = {}
            self.offer_history = []
            self.save_tracked_offers()
            
            return {
                'success': True,
                'message': f'Reset tracking data for {original_count} offers'
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_offer_details(self, signature: str) -> Optional[Dict]:
        """Get detailed information about a specific offer signature"""
        try:
            if signature in self.tracked_offers:
                offer_data = self.tracked_offers[signature].copy()
                
                # Add related history
                related_history = [
                    record for record in self.offer_history
                    if record.get('signature') == signature
                ]
                
                offer_data['history'] = related_history
                return offer_data
            
            return None
            
        except Exception as e:
            print(f"Error getting offer details: {e}")
            return None
    
    def analyze_offer_patterns(self) -> Dict[str, Any]:
        """Analyze patterns in offer tracking"""
        try:
            if not self.tracked_offers:
                return {'message': 'No offer data to analyze'}
            
            # Trader frequency analysis
            trader_frequency = {}
            spread_distribution = []
            market_activity = {}
            
            for signature, data in self.tracked_offers.items():
                # Trader analysis
                buy_trader = data.get('buy_trader', '')
                sell_trader = data.get('sell_trader', '')
                
                trader_frequency[buy_trader] = trader_frequency.get(buy_trader, 0) + 1
                trader_frequency[sell_trader] = trader_frequency.get(sell_trader, 0) + 1
                
                # Spread analysis
                spread_distribution.append(data.get('spread_percentage', 0))
                
                # Market analysis
                market = data.get('market', 'Unknown')
                market_activity[market] = market_activity.get(market, 0) + 1
            
            # Top traders
            top_traders = sorted(
                trader_frequency.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
            
            # Spread statistics
            avg_spread = sum(spread_distribution) / len(spread_distribution) if spread_distribution else 0
            max_spread = max(spread_distribution) if spread_distribution else 0
            min_spread = min(spread_distribution) if spread_distribution else 0
            
            return {
                'analysis_timestamp': datetime.now().isoformat(),
                'total_unique_offers': len(self.tracked_offers),
                'top_traders': top_traders,
                'spread_statistics': {
                    'average': avg_spread,
                    'maximum': max_spread,
                    'minimum': min_spread,
                    'distribution_count': len(spread_distribution)
                },
                'market_activity': market_activity,
                'patterns_detected': self._detect_patterns()
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def _detect_patterns(self) -> List[str]:
        """Detect patterns in offer data"""
        patterns = []
        
        try:
            if not self.tracked_offers:
                return patterns
            
            # Pattern: High-frequency traders
            trader_counts = {}
            for data in self.tracked_offers.values():
                buy_trader = data.get('buy_trader', '')
                sell_trader = data.get('sell_trader', '')
                trader_counts[buy_trader] = trader_counts.get(buy_trader, 0) + 1
                trader_counts[sell_trader] = trader_counts.get(sell_trader, 0) + 1
            
            high_freq_traders = [trader for trader, count in trader_counts.items() if count > 5]
            if high_freq_traders:
                patterns.append(f"High-frequency traders detected: {len(high_freq_traders)} traders with >5 offers")
            
            # Pattern: Market concentration
            market_counts = {}
            for data in self.tracked_offers.values():
                market = data.get('market', 'Unknown')
                market_counts[market] = market_counts.get(market, 0) + 1
            
            if len(market_counts) > 0:
                dominant_market = max(market_counts, key=market_counts.get)
                dominance_pct = (market_counts[dominant_market] / len(self.tracked_offers)) * 100
                if dominance_pct > 70:
                    patterns.append(f"Market concentration: {dominant_market} dominates with {dominance_pct:.1f}% of offers")
            
            # Pattern: Spread concentration
            spreads = [data.get('spread_percentage', 0) for data in self.tracked_offers.values()]
            high_spread_count = len([s for s in spreads if s > 2.0])
            if high_spread_count > len(spreads) * 0.3:
                patterns.append(f"High-spread concentration: {high_spread_count} offers (>{(high_spread_count/len(spreads)*100):.1f}%) with >2% spread")
            
        except Exception as e:
            patterns.append(f"Pattern detection error: {str(e)}")
        
        return patterns
